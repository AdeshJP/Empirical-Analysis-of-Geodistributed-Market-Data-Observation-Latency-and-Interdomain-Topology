import argparse
import json
import os
import platform
import socket
import ssl
import subprocess
import time
from datetime import datetime, timezone
from ipaddress import ip_address
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


DEFAULT_ENDPOINTS = [
    "ws-feed.exchange.coinbase.com:443",
    "api.exchange.coinbase.com:443",
    "ws.kraken.com:443",
]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_command(command: List[str], timeout: int = 15) -> Dict[str, Any]:
    start = time.perf_counter()
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return {
            "command": command,
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "duration_ms": round((time.perf_counter() - start) * 1000, 3),
        }
    except Exception as exc:
        return {
            "command": command,
            "returncode": None,
            "stdout": "",
            "stderr": str(exc),
            "duration_ms": round((time.perf_counter() - start) * 1000, 3),
        }


def parse_endpoint(endpoint: str) -> tuple[str, int]:
    if ":" not in endpoint:
        return endpoint, 443
    host, port = endpoint.rsplit(":", 1)
    return host, int(port)


def resolve(host: str, port: int) -> List[str]:
    answers = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return sorted({item[4][0] for item in answers})


def tcp_connect(host: str, port: int, ip: Optional[str] = None) -> Dict[str, Any]:
    target = ip or host
    start = time.perf_counter()
    try:
        with socket.create_connection((target, port), timeout=5) as sock:
            with ssl.create_default_context().wrap_socket(sock, server_hostname=host) as wrapped:
                peer = wrapped.getpeername()
                tls_version = wrapped.version()
        return {
            "ok": True,
            "target": target,
            "peer_ip": str(peer[0]),
            "peer_port": peer[1],
            "tls_version": tls_version,
            "tcp_tls_connect_ms": round((time.perf_counter() - start) * 1000, 3),
            "error": "",
        }
    except Exception as exc:
        return {
            "ok": False,
            "target": target,
            "peer_ip": "",
            "peer_port": "",
            "tls_version": "",
            "tcp_tls_connect_ms": round((time.perf_counter() - start) * 1000, 3),
            "error": str(exc),
        }


def ping_command(host: str) -> List[str]:
    if platform.system().lower().startswith("win"):
        return ["ping", "-n", "3", host]
    return ["ping", "-c", "3", "-W", "1", host]


def traceroute_command(host: str) -> List[str]:
    if platform.system().lower().startswith("win"):
        return ["tracert", "-d", "-w", "1000", "-h", "24", host]
    return ["traceroute", "-n", "-w", "1", "-q", "1", "-m", "24", host]


def build_cymru_query(ip: str) -> str:
    addr = ip_address(ip)
    if addr.version == 4:
        return ".".join(reversed(ip.split("."))) + ".origin.asn.cymru.com"
    nibbles = addr.exploded.replace(":", "")
    return ".".join(reversed(nibbles)) + ".origin6.asn.cymru.com"


def parse_cymru_txt(stdout: str) -> Dict[str, Any]:
    text = stdout.strip().strip('"')
    parts = [part.strip().strip('"') for part in text.split("|")]
    if len(parts) < 5:
        return {
            "asn": "",
            "prefix": "",
            "country": "",
            "registry": "",
            "allocated": "",
            "raw": stdout.strip(),
        }
    return {
        "asn": parts[0],
        "prefix": parts[1],
        "country": parts[2],
        "registry": parts[3],
        "allocated": parts[4],
        "raw": stdout.strip(),
    }


def origin_asn(ip: str, cache: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if cache is not None and ip in cache:
        return dict(cache[ip])
    query = build_cymru_query(ip)
    dig = run_command(["dig", "+short", "TXT", query], timeout=8)
    parsed = parse_cymru_txt(dig.get("stdout", ""))
    record = {"ip": ip, "query": query, "dig": dig}
    record.update(parsed)
    if cache is not None:
        cache[ip] = record
    return record


def hop_asn_path(hops: List[str], cache: Dict[str, Any]) -> List[Dict[str, Any]]:
    enriched = []
    for index, hop_ip in enumerate(hops, start=1):
        record = origin_asn(hop_ip, cache)
        enriched.append(
            {
                "hop_index": index,
                "ip": hop_ip,
                "asn": record.get("asn", ""),
                "prefix": record.get("prefix", ""),
                "country": record.get("country", ""),
                "registry": record.get("registry", ""),
            }
        )
    return enriched


def load_json_cache(path: Optional[Path]) -> Dict[str, Any]:
    if path is None or not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_json_cache(path: Optional[Path], cache: Dict[str, Any]) -> None:
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cache, sort_keys=True, indent=2), encoding="utf-8")


def endpoint_geolocation(ip: str, cache: Dict[str, Any]) -> Dict[str, Any]:
    if ip in cache:
        return dict(cache[ip])

    token = os.environ.get("IPINFO_TOKEN", "")
    query = {"token": token} if token else {}
    url = f"https://ipinfo.io/{quote(ip, safe='')}/json"
    if query:
        url += "?" + urlencode(query)

    started = time.perf_counter()
    try:
        request = Request(url, headers={"User-Agent": "ecs252-market-latency/1.0"})
        with urlopen(request, timeout=4) as response:
            payload = json.loads(response.read().decode("utf-8"))
        loc = str(payload.get("loc", ""))
        latitude, longitude = "", ""
        if "," in loc:
            latitude, longitude = loc.split(",", 1)
        record = {
            "ok": True,
            "ip": ip,
            "provider": "ipinfo",
            "city": payload.get("city", ""),
            "region_name": payload.get("region", ""),
            "country": payload.get("country", ""),
            "latitude": latitude,
            "longitude": longitude,
            "postal": payload.get("postal", ""),
            "timezone": payload.get("timezone", ""),
            "org": payload.get("org", ""),
            "hostname": payload.get("hostname", ""),
            "error": "",
            "duration_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        record = {
            "ok": False,
            "ip": ip,
            "provider": "ipinfo",
            "city": "",
            "region_name": "",
            "country": "",
            "latitude": "",
            "longitude": "",
            "postal": "",
            "timezone": "",
            "org": "",
            "hostname": "",
            "error": str(exc),
            "duration_ms": round((time.perf_counter() - started) * 1000, 3),
        }
    cache[ip] = record
    return dict(record)


def hop_ips_from_traceroute(raw: str) -> List[str]:
    found = []
    for line in raw.splitlines():
        stripped = line.strip()
        if not stripped or not stripped[0].isdigit():
            continue
        for token in stripped.replace("[", " ").replace("]", " ").split():
            candidate = token.strip("(),")
            try:
                found.append(str(ip_address(candidate)))
            except ValueError:
                continue
    return list(dict.fromkeys(found))


def emit(handle: Any, base: Dict[str, Any], record_type: str, payload: Dict[str, Any]) -> None:
    row = dict(base)
    row.update({"timestamp_utc": now_iso(), "record_type": record_type})
    row.update(payload)
    handle.write(json.dumps(row, sort_keys=True) + "\n")
    handle.flush()


def probe_once(
    args: argparse.Namespace,
    handle: Any,
    endpoint: str,
    geo_cache: Dict[str, Any],
    geo_cache_path: Optional[Path],
    asn_cache: Dict[str, Any],
    asn_cache_path: Optional[Path],
) -> None:
    host, port = parse_endpoint(endpoint)
    base = {
        "observer": args.observer,
        "observer_type": args.observer_type,
        "cloud_provider": args.cloud_provider,
        "region": args.region,
        "availability_zone": args.availability_zone,
        "instance_id": args.instance_id,
        "host_name": socket.gethostname(),
        "endpoint": endpoint,
        "endpoint_hostname": host,
        "endpoint_port": port,
    }

    try:
        ips = resolve(host, port)
        emit(handle, base, "dns", {"ok": True, "ips": ips, "error": ""})
    except Exception as exc:
        ips = []
        emit(handle, base, "dns", {"ok": False, "ips": [], "error": str(exc)})

    emit(handle, base, "tcp_connect_hostname", tcp_connect(host, port))
    for ip in ips:
        emit(handle, base, "tcp_connect_ip", tcp_connect(host, port, ip=ip))
        if not platform.system().lower().startswith("win"):
            before = dict(asn_cache)
            emit(handle, base, "origin_asn", origin_asn(ip, asn_cache))
            if asn_cache != before:
                save_json_cache(asn_cache_path, asn_cache)
        if not args.disable_geolocation:
            before = dict(geo_cache)
            emit(handle, base, "endpoint_geolocation", endpoint_geolocation(ip, geo_cache))
            if geo_cache != before:
                save_json_cache(geo_cache_path, geo_cache)

    emit(handle, base, "ping", run_command(ping_command(host), timeout=12))
    trace = run_command(traceroute_command(host), timeout=30)
    hop_ips = hop_ips_from_traceroute(trace.get("stdout", ""))
    hop_asns: List[Dict[str, Any]] = []
    if not platform.system().lower().startswith("win") and not args.disable_hop_asn:
        before = dict(asn_cache)
        hop_asns = hop_asn_path(hop_ips, asn_cache)
        if asn_cache != before:
            save_json_cache(asn_cache_path, asn_cache)
    emit(
        handle,
        base,
        "traceroute",
        {
            "trace": trace,
            "hop_ips": hop_ips,
            "hop_asns": hop_asns,
            "asn_path": [hop.get("asn", "") for hop in hop_asns],
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Collect DNS, RTT/TCP, ASN, and traceroute telemetry.")
    parser.add_argument("--observer", required=True)
    parser.add_argument("--observer-type", default="aws")
    parser.add_argument("--cloud-provider", default="aws")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "unknown"))
    parser.add_argument("--availability-zone", default=os.environ.get("AWS_AVAILABILITY_ZONE", ""))
    parser.add_argument("--instance-id", default=os.environ.get("AWS_INSTANCE_ID", ""))
    parser.add_argument("--duration-sec", type=float, default=3600)
    parser.add_argument("--interval-sec", type=float, default=60)
    parser.add_argument("--endpoint", action="append", dest="endpoints")
    parser.add_argument("--out", default="network_probe.jsonl")
    parser.add_argument("--geolocation-cache", default="")
    parser.add_argument("--asn-cache", default="")
    parser.add_argument("--disable-geolocation", action="store_true")
    parser.add_argument("--disable-hop-asn", action="store_true")
    args = parser.parse_args()

    endpoints = args.endpoints or DEFAULT_ENDPOINTS
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    geo_cache_path = (
        Path(args.geolocation_cache)
        if args.geolocation_cache
        else out_path.with_suffix(".geolocation_cache.json")
    )
    asn_cache_path = (
        Path(args.asn_cache)
        if args.asn_cache
        else out_path.with_suffix(".asn_cache.json")
    )
    geo_cache = load_json_cache(None if args.disable_geolocation else geo_cache_path)
    asn_cache = load_json_cache(asn_cache_path)
    stop_at = time.monotonic() + args.duration_sec
    with out_path.open("a", encoding="utf-8") as handle:
        while time.monotonic() < stop_at:
            cycle_start = time.monotonic()
            for endpoint in endpoints:
                probe_once(
                    args,
                    handle,
                    endpoint,
                    geo_cache,
                    geo_cache_path,
                    asn_cache,
                    asn_cache_path,
                )
            sleep_for = min(args.interval_sec, max(0.0, stop_at - time.monotonic()))
            sleep_for = min(sleep_for, max(0.0, args.interval_sec - (time.monotonic() - cycle_start)))
            if sleep_for > 0:
                time.sleep(sleep_for)


if __name__ == "__main__":
    main()
