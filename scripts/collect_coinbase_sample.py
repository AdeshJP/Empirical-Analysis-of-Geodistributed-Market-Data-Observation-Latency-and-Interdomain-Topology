import argparse
import asyncio
import csv
import hashlib
import json
import time
from pathlib import Path

import websockets


URI = "wss://ws-feed.exchange.coinbase.com"
EXCHANGE = "coinbase"
SYMBOL = "BTC-USD"
DEFAULT_CHANNEL = "matches"


def expected_message_type(channel: str) -> str:
    return "match" if channel == "matches" else channel


def payload_hash(message: dict) -> str:
    encoded = json.dumps(message, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()[:16]


async def collect_observer(
    observer: str, stop_at: float, rows: list[dict], channel: str
) -> None:
    async with websockets.connect(URI, ping_interval=20, close_timeout=5) as ws:
        await ws.send(
            json.dumps(
                {
                    "type": "subscribe",
                    "product_ids": [SYMBOL],
                    "channels": [channel],
                }
            )
        )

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
                message.get("type") != expected_message_type(channel)
                or message.get("product_id") != SYMBOL
            ):
                continue
            sequence = message.get("sequence")
            trade_id = message.get("trade_id")
            if sequence is None:
                continue

            rows.append(
                {
                    "observer": observer,
                    "observer_type": "local_pilot",
                    "exchange": EXCHANGE,
                    "symbol": SYMBOL,
                    "channel": channel,
                    "message_id": str(sequence),
                    "trade_id": "" if trade_id is None else str(trade_id),
                    "exchange_event_time": message.get("time", ""),
                    "arrival_time_unix_ns": arrival_unix_ns,
                    "arrival_time_monotonic_ns": arrival_monotonic_ns,
                    "payload_hash": payload_hash(message),
                    "price": message.get("price", ""),
                    "best_bid": message.get("best_bid", ""),
                    "best_ask": message.get("best_ask", ""),
                }
            )


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Collect a local multi-observer pilot sample from Coinbase public WebSocket."
    )
    parser.add_argument("--seconds", type=float, default=20.0)
    parser.add_argument("--observers", type=int, default=3)
    parser.add_argument("--channel", default=DEFAULT_CHANNEL)
    parser.add_argument("--out", default="sample_data/local_coinbase_btcusd_ws_sample.csv")
    args = parser.parse_args()

    rows: list[dict] = []
    stop_at = time.monotonic() + args.seconds
    observer_names = [f"local_{chr(ord('a') + i)}" for i in range(args.observers)]
    await asyncio.gather(
        *(collect_observer(name, stop_at, rows, args.channel) for name in observer_names)
    )

    rows.sort(key=lambda row: (row["message_id"], row["observer"]))
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "observer",
        "observer_type",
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
    ]
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    unique_messages = len({row["message_id"] for row in rows})
    print(f"Wrote {len(rows)} observations for {unique_messages} unique messages to {out_path}")


if __name__ == "__main__":
    asyncio.run(main())
