import argparse
import hashlib
import re
from itertools import combinations
from pathlib import Path
from typing import Any, Dict, List

import matplotlib.pyplot as plt
import pandas as pd


KEY_COLS = ["exchange", "symbol", "message_id"]


def load_marketdata(input_root: Path) -> pd.DataFrame:
    files = sorted(input_root.rglob("*marketdata*.csv"))
    if not files:
        raise SystemExit(f"No marketdata CSV files found under {input_root}")
    frames = []
    for file in files:
        frame = pd.read_csv(file, dtype={"message_id": str})
        frame["source_file"] = str(file)
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def percentile(series: pd.Series, q: float) -> float:
    if series.empty:
        return float("nan")
    return float(series.quantile(q))


def load_network_probe(input_root: Path) -> pd.DataFrame:
    files = sorted(input_root.rglob("network_probe.jsonl"))
    frames = []
    for file in files:
        try:
            frame = pd.read_json(file, lines=True)
        except ValueError:
            continue
        frame["source_file"] = str(file)
        frames.append(frame)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)


def as_list(value: Any) -> List[Any]:
    if isinstance(value, list):
        return value
    return []


def as_dict(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return value
    return {}


def first_nonempty(series: pd.Series) -> str:
    for value in series.dropna():
        text = str(value)
        if text:
            return text
    return ""


def join_unique(values: List[Any]) -> str:
    unique = sorted({str(value) for value in values if str(value)})
    return ";".join(unique)


def bool_rate(series: pd.Series) -> float:
    if series.empty:
        return float("nan")
    return float(series.eq(True).mean())


def parse_ping_metrics(row: pd.Series) -> Dict[str, float]:
    stdout = str(row.get("stdout", ""))
    linux = re.search(r"=\s*([0-9.]+)/([0-9.]+)/([0-9.]+)/([0-9.]+)\s*ms", stdout)
    if linux:
        return {
            "ping_min_ms": float(linux.group(1)),
            "ping_avg_ms": float(linux.group(2)),
            "ping_max_ms": float(linux.group(3)),
            "ping_mdev_ms": float(linux.group(4)),
        }
    windows = re.search(
        r"Minimum\s*=\s*(\d+)ms,\s*Maximum\s*=\s*(\d+)ms,\s*Average\s*=\s*(\d+)ms",
        stdout,
    )
    if windows:
        return {
            "ping_min_ms": float(windows.group(1)),
            "ping_avg_ms": float(windows.group(3)),
            "ping_max_ms": float(windows.group(2)),
            "ping_mdev_ms": float("nan"),
        }
    return {
        "ping_min_ms": float("nan"),
        "ping_avg_ms": float("nan"),
        "ping_max_ms": float("nan"),
        "ping_mdev_ms": float("nan"),
    }


def parse_origin_asn(row: pd.Series) -> str:
    dig = as_dict(row.get("dig"))
    stdout = str(dig.get("stdout", ""))
    match = re.search(r'"?(\d+)\s*\|', stdout)
    return match.group(1) if match else ""


def path_signature(hops: List[Any]) -> str:
    return " > ".join(str(hop) for hop in hops if str(hop))


def asn_path_from_row(row: pd.Series) -> List[str]:
    asn_path = as_list(row.get("asn_path"))
    if asn_path:
        return [str(asn) for asn in asn_path if str(asn)]
    hop_asns = as_list(row.get("hop_asns"))
    return [str(as_dict(hop).get("asn", "")) for hop in hop_asns if str(as_dict(hop).get("asn", ""))]


def path_hash(signature: str) -> str:
    if not signature:
        return ""
    return hashlib.sha256(signature.encode("utf-8")).hexdigest()[:16]


def summarize_network_features(network: pd.DataFrame, outdir: Path, run_name: str) -> None:
    if network.empty or "record_type" not in network.columns:
        return

    rows = []
    path_rows = []
    group_cols = ["observer", "endpoint"]
    for (observer, endpoint), group in network.groupby(group_cols, dropna=False):
        group = group.sort_values("timestamp_utc", kind="stable")
        record: Dict[str, Any] = {
            "observer": observer,
            "cloud_provider": first_nonempty(group.get("cloud_provider", pd.Series(dtype=str))),
            "region": first_nonempty(group.get("region", pd.Series(dtype=str))),
            "endpoint": endpoint,
            "endpoint_hostname": first_nonempty(group.get("endpoint_hostname", pd.Series(dtype=str))),
            "first_probe_utc": first_nonempty(group["timestamp_utc"].head(1)),
            "last_probe_utc": first_nonempty(group["timestamp_utc"].tail(1)),
        }

        dns = group[group["record_type"].eq("dns")].copy()
        if not dns.empty:
            dns["ipset"] = dns["ips"].apply(lambda value: ";".join(str(ip) for ip in as_list(value)))
            dns_ips = [ip for ips in dns["ips"].apply(as_list) for ip in ips]
            record.update(
                {
                    "dns_records": len(dns),
                    "dns_ok_rate": bool_rate(dns["ok"]) if "ok" in dns.columns else float("nan"),
                    "distinct_dns_answer_sets": dns["ipset"].nunique(),
                    "unique_dns_ips": join_unique(dns_ips),
                    "latest_dns_answers": str(dns["ipset"].iloc[-1]),
                }
            )

        tcp_hostname = group[group["record_type"].eq("tcp_connect_hostname")]
        if not tcp_hostname.empty:
            tcp_ms = pd.to_numeric(tcp_hostname["tcp_tls_connect_ms"], errors="coerce")
            record.update(
                {
                    "tcp_hostname_samples": len(tcp_hostname),
                    "tcp_hostname_success_rate": bool_rate(tcp_hostname["ok"]),
                    "median_tcp_hostname_ms": tcp_ms.median(),
                    "p95_tcp_hostname_ms": tcp_ms.quantile(0.95),
                }
            )

        tcp_ip = group[group["record_type"].eq("tcp_connect_ip")]
        if not tcp_ip.empty:
            tcp_ms = pd.to_numeric(tcp_ip["tcp_tls_connect_ms"], errors="coerce")
            record.update(
                {
                    "tcp_ip_samples": len(tcp_ip),
                    "tcp_ip_success_rate": bool_rate(tcp_ip["ok"]),
                    "median_tcp_ip_ms": tcp_ms.median(),
                    "p95_tcp_ip_ms": tcp_ms.quantile(0.95),
                }
            )

        ping = group[group["record_type"].eq("ping")].copy()
        if not ping.empty:
            metrics = pd.DataFrame([parse_ping_metrics(row) for _, row in ping.iterrows()])
            returncodes = pd.to_numeric(ping["returncode"], errors="coerce")
            record.update(
                {
                    "ping_samples": len(ping),
                    "ping_success_rate": float(returncodes.eq(0).mean()),
                    "median_ping_avg_ms": metrics["ping_avg_ms"].median(),
                    "p95_ping_avg_ms": metrics["ping_avg_ms"].quantile(0.95),
                    "ping_avg_jitter_ms": metrics["ping_avg_ms"].std(),
                    "median_ping_mdev_ms": metrics["ping_mdev_ms"].median(),
                }
            )

        traceroute = group[group["record_type"].eq("traceroute")].copy()
        if not traceroute.empty:
            traceroute["hop_list"] = traceroute["hop_ips"].apply(as_list)
            traceroute["asn_list"] = traceroute.apply(asn_path_from_row, axis=1)
            traceroute["hop_count"] = traceroute["hop_list"].apply(len)
            traceroute["path_signature"] = traceroute["hop_list"].apply(path_signature)
            traceroute["path_hash"] = traceroute["path_signature"].apply(path_hash)
            traceroute["asn_path_signature"] = traceroute["asn_list"].apply(path_signature)
            traceroute["asn_path_hash"] = traceroute["asn_path_signature"].apply(path_hash)
            traceroute["returncode"] = traceroute["trace"].apply(lambda value: as_dict(value).get("returncode"))
            signatures = traceroute["path_hash"].tolist()
            path_changes = sum(
                1 for previous, current in zip(signatures, signatures[1:]) if previous != current
            )
            asn_signatures = traceroute["asn_path_hash"].tolist()
            asn_path_changes = sum(
                1
                for previous, current in zip(asn_signatures, asn_signatures[1:])
                if previous and current and previous != current
            )
            nonempty_asn_paths = traceroute[traceroute["asn_path_hash"].ne("")]
            latest_asn_path_hash = ""
            latest_asn_path_signature = ""
            if not nonempty_asn_paths.empty:
                latest_asn_path_hash = nonempty_asn_paths["asn_path_hash"].iloc[-1]
                latest_asn_path_signature = nonempty_asn_paths["asn_path_signature"].iloc[-1]
            record.update(
                {
                    "traceroute_samples": len(traceroute),
                    "traceroute_success_rate": float(pd.Series(traceroute["returncode"]).eq(0).mean()),
                    "distinct_path_signatures": traceroute["path_hash"].nunique(),
                    "path_change_count": path_changes,
                    "distinct_asn_path_signatures": nonempty_asn_paths["asn_path_hash"].nunique(),
                    "asn_path_change_count": asn_path_changes,
                    "median_hop_count": traceroute["hop_count"].median(),
                    "latest_hop_count": int(traceroute["hop_count"].iloc[-1]),
                    "latest_path_hash": traceroute["path_hash"].iloc[-1],
                    "latest_path_signature": traceroute["path_signature"].iloc[-1],
                    "latest_asn_path_hash": latest_asn_path_hash,
                    "latest_asn_path_signature": latest_asn_path_signature,
                }
            )
            for (signature_hash, signature), path_group in traceroute.groupby(
                ["path_hash", "path_signature"], dropna=False
            ):
                path_rows.append(
                    {
                        "observer": observer,
                        "endpoint": endpoint,
                        "path_hash": signature_hash,
                        "path_signature": signature,
                        "path_type": "ip",
                        "samples": len(path_group),
                        "first_seen_utc": path_group["timestamp_utc"].iloc[0],
                        "last_seen_utc": path_group["timestamp_utc"].iloc[-1],
                        "median_hop_count": path_group["hop_count"].median(),
                    }
                )
            for (signature_hash, signature), path_group in nonempty_asn_paths.groupby(
                ["asn_path_hash", "asn_path_signature"], dropna=False
            ):
                path_rows.append(
                    {
                        "observer": observer,
                        "endpoint": endpoint,
                        "path_hash": signature_hash,
                        "path_signature": signature,
                        "path_type": "asn",
                        "samples": len(path_group),
                        "first_seen_utc": path_group["timestamp_utc"].iloc[0],
                        "last_seen_utc": path_group["timestamp_utc"].iloc[-1],
                        "median_hop_count": path_group["hop_count"].median(),
                    }
                )

        origin_asn = group[group["record_type"].eq("origin_asn")]
        if not origin_asn.empty:
            asns = [parse_origin_asn(row) for _, row in origin_asn.iterrows()]
            record["origin_asns"] = join_unique(asns)

        geolocation = group[group["record_type"].eq("endpoint_geolocation")]
        if not geolocation.empty:
            record.update(
                {
                    "endpoint_geo_records": len(geolocation),
                    "endpoint_geo_ok_rate": bool_rate(geolocation["ok"]),
                    "endpoint_geo_ips": join_unique(geolocation.get("ip", pd.Series(dtype=str)).tolist()),
                    "endpoint_geo_countries": join_unique(
                        geolocation.get("country", pd.Series(dtype=str)).tolist()
                    ),
                    "endpoint_geo_regions": join_unique(
                        geolocation.get("region_name", pd.Series(dtype=str)).tolist()
                    ),
                    "endpoint_geo_cities": join_unique(
                        geolocation.get("city", pd.Series(dtype=str)).tolist()
                    ),
                    "endpoint_geo_orgs": join_unique(
                        geolocation.get("org", pd.Series(dtype=str)).tolist()
                    ),
                }
            )

        rows.append(record)

    pd.DataFrame(rows).to_csv(outdir / f"{run_name}_network_feature_summary.csv", index=False)
    pd.DataFrame(path_rows).to_csv(outdir / f"{run_name}_traceroute_path_summary.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze a multi-observer AWS/local study run.")
    parser.add_argument("--input-root", required=True)
    parser.add_argument("--outdir", default="reports")
    parser.add_argument("--min-observers", type=int, default=2)
    args = parser.parse_args()

    input_root = Path(args.input_root)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    run_name = input_root.name

    data = load_marketdata(input_root)
    data["arrival_time_unix_ns"] = pd.to_numeric(data["arrival_time_unix_ns"])
    data = data.dropna(subset=["arrival_time_unix_ns", "message_id", "observer"])

    seen_counts = data.groupby(KEY_COLS)["observer"].nunique().rename("observer_count")
    matched_keys = seen_counts[seen_counts >= args.min_observers].reset_index()[KEY_COLS]
    matched = data.merge(matched_keys, on=KEY_COLS, how="inner").copy()

    earliest = matched.groupby(KEY_COLS)["arrival_time_unix_ns"].transform("min")
    matched["relative_lag_ms"] = (matched["arrival_time_unix_ns"] - earliest) / 1_000_000
    matched["is_earliest"] = matched["relative_lag_ms"].eq(0)

    summary = (
        matched.groupby(["observer", "cloud_provider", "region"], dropna=False)
        .agg(
            observations=("message_id", "count"),
            matched_messages=("message_id", "nunique"),
            median_lag_ms=("relative_lag_ms", "median"),
            p95_lag_ms=("relative_lag_ms", lambda s: percentile(s, 0.95)),
            p99_lag_ms=("relative_lag_ms", lambda s: percentile(s, 0.99)),
            max_lag_ms=("relative_lag_ms", "max"),
            earliest_win_rate=("is_earliest", "mean"),
        )
        .reset_index()
        .sort_values(["observer"], kind="stable")
    )
    summary.to_csv(outdir / f"{run_name}_observation_lag_summary.csv", index=False)

    pivot = matched.pivot_table(
        index=KEY_COLS, columns="observer", values="arrival_time_unix_ns", aggfunc="min"
    )
    pair_rows = []
    for left, right in combinations(pivot.columns, 2):
        both = pivot[[left, right]].dropna()
        skew_ms = (both[left] - both[right]) / 1_000_000
        pair_rows.append(
            {
                "observer_pair": f"{left} minus {right}",
                "matched_messages": len(both),
                "median_skew_ms": skew_ms.median(),
                "p95_abs_skew_ms": skew_ms.abs().quantile(0.95),
                "max_abs_skew_ms": skew_ms.abs().max(),
            }
        )
    pairwise = pd.DataFrame(pair_rows)
    pairwise.to_csv(outdir / f"{run_name}_pairwise_skew_summary.csv", index=False)

    matched.to_csv(outdir / f"{run_name}_matched_observations.csv", index=False)

    plt.figure(figsize=(7, 4))
    for observer, group in matched.groupby("observer"):
        values = group["relative_lag_ms"].sort_values().reset_index(drop=True)
        if values.empty:
            continue
        y = (values.index + 1) / len(values)
        plt.plot(values, y, label=observer)
    plt.xlabel("Relative observation lag (ms)")
    plt.ylabel("CDF")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig(outdir / f"{run_name}_observation_lag_cdf.png", dpi=180)

    print(f"Input root: {input_root}")
    print(f"Marketdata rows: {len(data)}")
    print(f"Matched messages: {matched[KEY_COLS].drop_duplicates().shape[0]}")
    print(summary.round(4).to_string(index=False))
    if not pairwise.empty:
        print(pairwise.round(4).to_string(index=False))

    network = load_network_probe(input_root)
    if not network.empty:
        summarize_network_features(network, outdir, run_name)
        print(f"Network probe rows: {len(network)}")
        print(f"Network feature summary: {outdir / f'{run_name}_network_feature_summary.csv'}")


if __name__ == "__main__":
    main()
