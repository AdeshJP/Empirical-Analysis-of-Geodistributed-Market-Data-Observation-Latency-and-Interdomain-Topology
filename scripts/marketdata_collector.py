import argparse
import asyncio
import csv
import hashlib
import json
import os
import socket
import time
from pathlib import Path
from typing import Any, Dict, Iterable, Optional

import websockets


COINBASE_URI = "wss://ws-feed.exchange.coinbase.com"
KRAKEN_URI = "wss://ws.kraken.com/v2"


def stable_hash(value: Dict[str, Any]) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()[:16]


def unique_dns_answers(hostname: str) -> str:
    try:
        answers = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
    except OSError:
        return ""
    ips = sorted({item[4][0] for item in answers})
    return ";".join(ips)


def ws_peer(ws: Any) -> tuple[str, str]:
    peer = ws.transport.get_extra_info("peername")
    if not peer:
        return "", ""
    return str(peer[0]), str(peer[1])


def base_row(args: argparse.Namespace, hostname: str, ws: Any) -> Dict[str, Any]:
    peer_ip, peer_port = ws_peer(ws)
    return {
        "observer": args.observer,
        "observer_type": args.observer_type,
        "cloud_provider": args.cloud_provider,
        "region": args.region,
        "availability_zone": args.availability_zone,
        "instance_id": args.instance_id,
        "host_name": socket.gethostname(),
        "endpoint_hostname": hostname,
        "endpoint_dns_answers": unique_dns_answers(hostname),
        "peer_ip": peer_ip,
        "peer_port": peer_port,
    }


def coinbase_message_id(message: Dict[str, Any]) -> Optional[str]:
    if message.get("sequence") is not None:
        return str(message["sequence"])
    if message.get("trade_id") is not None:
        return str(message["trade_id"])
    return None


async def collect_coinbase(args: argparse.Namespace, writer: csv.DictWriter) -> None:
    hostname = "ws-feed.exchange.coinbase.com"
    expected_type = "match" if args.channel == "matches" else args.channel
    subscribe = {
        "type": "subscribe",
        "product_ids": [args.symbol],
        "channels": [args.channel],
    }

    stop_at = time.monotonic() + args.duration_sec
    while time.monotonic() < stop_at:
        try:
            async with websockets.connect(COINBASE_URI, ping_interval=20, close_timeout=5) as ws:
                await ws.send(json.dumps(subscribe))
                connection_base = base_row(args, hostname, ws)
                while time.monotonic() < stop_at:
                    timeout = max(0.1, stop_at - time.monotonic())
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
                    except asyncio.TimeoutError:
                        break

                    arrival_unix_ns = time.time_ns()
                    arrival_monotonic_ns = time.perf_counter_ns()
                    message = json.loads(raw)
                    if (
                        message.get("type") != expected_type
                        or message.get("product_id") != args.symbol
                    ):
                        continue
                    message_id = coinbase_message_id(message)
                    if message_id is None:
                        continue

                    row = dict(connection_base)
                    row.update(
                        {
                            "exchange": "coinbase",
                            "symbol": args.symbol,
                            "channel": args.channel,
                            "message_id": message_id,
                            "trade_id": "" if message.get("trade_id") is None else message["trade_id"],
                            "exchange_event_time": message.get("time", ""),
                            "arrival_time_unix_ns": arrival_unix_ns,
                            "arrival_time_monotonic_ns": arrival_monotonic_ns,
                            "payload_hash": stable_hash(message),
                            "price": message.get("price", ""),
                            "best_bid": message.get("best_bid", ""),
                            "best_ask": message.get("best_ask", ""),
                            "raw_size_bytes": len(raw),
                        }
                    )
                    writer.writerow(row)
        except Exception as exc:
            print(f"collector reconnect after error: {exc}", flush=True)
            await asyncio.sleep(min(args.reconnect_sleep_sec, max(0.0, stop_at - time.monotonic())))


def normalize_kraken_symbol(symbol: str) -> str:
    if "/" in symbol:
        return symbol
    if symbol.upper() == "BTC-USD":
        return "BTC/USD"
    return symbol.replace("-", "/")


def kraken_rows(message: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    if message.get("channel") != "trade":
        return []
    rows = []
    for item in message.get("data", []):
        rows.append(item)
    return rows


async def collect_kraken(args: argparse.Namespace, writer: csv.DictWriter) -> None:
    hostname = "ws.kraken.com"
    kraken_symbol = normalize_kraken_symbol(args.symbol)
    subscribe = {
        "method": "subscribe",
        "params": {"channel": "trade", "symbol": [kraken_symbol]},
    }

    stop_at = time.monotonic() + args.duration_sec
    while time.monotonic() < stop_at:
        try:
            async with websockets.connect(KRAKEN_URI, ping_interval=20, close_timeout=5) as ws:
                await ws.send(json.dumps(subscribe))
                connection_base = base_row(args, hostname, ws)
                while time.monotonic() < stop_at:
                    timeout = max(0.1, stop_at - time.monotonic())
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
                    except asyncio.TimeoutError:
                        break
                    arrival_unix_ns = time.time_ns()
                    arrival_monotonic_ns = time.perf_counter_ns()
                    message = json.loads(raw)
                    for trade in kraken_rows(message):
                        message_id = str(
                            trade.get("trade_id")
                            or f"{trade.get('symbol')}:{trade.get('timestamp')}:{trade.get('price')}:{trade.get('qty')}"
                        )
                        row = dict(connection_base)
                        row.update(
                            {
                                "exchange": "kraken",
                                "symbol": trade.get("symbol", kraken_symbol),
                                "channel": "trade",
                                "message_id": message_id,
                                "trade_id": trade.get("trade_id", ""),
                                "exchange_event_time": trade.get("timestamp", ""),
                                "arrival_time_unix_ns": arrival_unix_ns,
                                "arrival_time_monotonic_ns": arrival_monotonic_ns,
                                "payload_hash": stable_hash(trade),
                                "price": trade.get("price", ""),
                                "best_bid": "",
                                "best_ask": "",
                                "raw_size_bytes": len(raw),
                            }
                        )
                        writer.writerow(row)
        except Exception as exc:
            print(f"collector reconnect after error: {exc}", flush=True)
            await asyncio.sleep(min(args.reconnect_sleep_sec, max(0.0, stop_at - time.monotonic())))


async def main() -> None:
    parser = argparse.ArgumentParser(description="Collect exchange market-data arrival timestamps.")
    parser.add_argument("--observer", required=True)
    parser.add_argument("--observer-type", default="aws")
    parser.add_argument("--cloud-provider", default="aws")
    parser.add_argument("--region", default=os.environ.get("AWS_REGION", "unknown"))
    parser.add_argument("--availability-zone", default=os.environ.get("AWS_AVAILABILITY_ZONE", ""))
    parser.add_argument("--instance-id", default=os.environ.get("AWS_INSTANCE_ID", ""))
    parser.add_argument("--exchange", choices=["coinbase", "kraken"], default="coinbase")
    parser.add_argument("--symbol", default="BTC-USD")
    parser.add_argument("--channel", default="matches")
    parser.add_argument("--duration-sec", type=float, default=3600)
    parser.add_argument("--reconnect-sleep-sec", type=float, default=3)
    parser.add_argument("--out", default="marketdata.csv")
    args = parser.parse_args()

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "observer",
        "observer_type",
        "cloud_provider",
        "region",
        "availability_zone",
        "instance_id",
        "host_name",
        "exchange",
        "symbol",
        "channel",
        "message_id",
        "trade_id",
        "exchange_event_time",
        "arrival_time_unix_ns",
        "arrival_time_monotonic_ns",
        "payload_hash",
        "price",
        "best_bid",
        "best_ask",
        "raw_size_bytes",
        "endpoint_hostname",
        "endpoint_dns_answers",
        "peer_ip",
        "peer_port",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        if args.exchange == "coinbase":
            await collect_coinbase(args, writer)
        else:
            await collect_kraken(args, writer)


if __name__ == "__main__":
    asyncio.run(main())
