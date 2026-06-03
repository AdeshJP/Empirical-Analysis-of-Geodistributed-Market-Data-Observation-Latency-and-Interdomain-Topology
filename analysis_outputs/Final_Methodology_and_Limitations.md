# Final Methodology and Limitations
## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

---

## 1. Observation Latency — Definition and Rationale

**Observation latency** for a market event is defined as:

```
observation_latency = arrival_time_unix_ns − exchange_event_time_ns
```

where:
- `arrival_time_unix_ns` is the Unix timestamp (nanoseconds) recorded by the observer's process at the moment the WebSocket message was received.
- `exchange_event_time` is the ISO 8601 UTC timestamp embedded in the exchange's own message payload (the exchange's stated time of the event), converted to nanoseconds.

This quantity measures the elapsed time between when the exchange considers the event to have occurred and when a given observer's process received the corresponding message. It encompasses all delays in the path from event creation at the exchange through the exchange's WebSocket server, any fronting infrastructure (Cloudflare, in this study), the internet, and the observer's network stack up to the application-layer receipt.

**Why this metric enables cross-region comparison:** The `exchange_event_time` value is set by the exchange and is identical for a given `trade_id` regardless of which region receives it. Consequently, when the same trade is observed by multiple regions, differences in observation latency are equal to differences in arrival time (subject to clock synchronization accuracy). This allows direct cross-region latency comparison without needing a common external reference clock, provided each observer's clock is well-synchronized.

**What this metric does not measure:** Observation latency is not pure network transit time. It includes:
- Exchange-side processing and publish delay (the time from the event occurring internally at the exchange to the message appearing on the WebSocket feed)
- Any exchange-side or Cloudflare-side batching or buffering
- Network transit time from the exchange origin to Cloudflare's regional edge
- Network transit time from the Cloudflare edge to the observer
- Protocol overhead (WebSocket framing, TLS decryption, application parsing)

These components cannot be individually isolated with the available data.

---

## 2. Data Collection and Observer Setup

Six cloud instances were deployed simultaneously, each running identical collection software:

| Region label | Cloud | Physical location (approximate) | Exchange feeds collected |
|---|---|---|---|
| aws-ap-northeast-1 | AWS | Tokyo, Japan | Coinbase, Kraken |
| aws-us-east-1 | AWS | N. Virginia, USA | Coinbase, Kraken |
| aws-us-west-2 | AWS | Oregon, USA | Coinbase, Kraken |
| gcp-asia-northeast1 | GCP | Tokyo, Japan | Coinbase only (Kraken CSV absent) |
| gcp-us-east1 | GCP | South Carolina, USA | Coinbase only (Kraken CSV absent) |
| gcp-us-west1 | GCP | Oregon, USA | Coinbase, Kraken |

All observers connected to the same exchange WebSocket endpoints:
- **Coinbase:** `wss://ws-feed.exchange.coinbase.com` (subscribing to BTC-USD matches channel)
- **Kraken:** `wss://ws.kraken.com` (subscribing to BTC/USD trade channel)

Each observer independently established its own WebSocket connection. There was no shared connection or data relay between observers.

---

## 3. Matched-Trade Cross-Region Comparison

To perform a paired comparison that controls for trade identity, a 30-minute window (2026-05-23T00:00–00:30 UTC) was analyzed as follows:

1. For each observer, load all rows within the window from `coinbase_marketdata.csv`, keyed by `trade_id`.
2. For each `trade_id`, retain the minimum `arrival_time_unix_ns` across all rows for that trade at that observer (since some trades may appear in multiple WebSocket messages or batched packets).
3. Compute the intersection of `trade_id` values present in all six regions.
4. For each `trade_id` in the intersection, identify which region had the earliest `arrival_time_unix_ns` value (the "first observer").
5. Count first-observer occurrences by region and compute the per-trade lead of the fastest region over each other region.

**Why this is valid:** Because `exchange_event_time` is identical across regions for the same `trade_id`, differences in `arrival_time_unix_ns` between regions reflect differences in observation latency — provided clock synchronization is good (verified to sub-millisecond in the five regions with clock data). The 18,566 trades in the window appeared in all six regions' data, confirming complete capture for that period. The matched design eliminates any confounding from differing trade sets.

**Scope:** This test was performed for one 30-minute window. It provides a direct paired comparison for that window; full-week medians (C1) are consistent with its ordering but cover a different, higher-aggregate view.

---

## 4. Network Probe Methodology

A separate network probe process ran concurrently on each observer throughout the week, periodically executing the following measurements toward the exchange endpoints (`ws-feed.exchange.coinbase.com:443`, `api.exchange.coinbase.com:443`, `ws.kraken.com:443`):

| Record type | What it measures |
|---|---|
| `dns` | DNS resolution of the endpoint hostname → returned IP addresses |
| `tcp_connect_hostname` | TCP+TLS connect time to the hostname (DNS may resolve to any IP) |
| `tcp_connect_ip` | TCP+TLS connect time to each resolved IP individually |
| `ping` | ICMP ping RTT (min/avg/max/mdev, packet loss) to the endpoint |
| `traceroute` | AS-level path to the endpoint |
| `origin_asn` | ASN registration lookup for each resolved IP |
| `endpoint_geolocation` | IP geolocation via ipinfo for each resolved IP |

Probe results are stored in `network_probe.jsonl` per region. For full-week regions, total record counts are approximately 514,000. For gcp-us-east1, the probe ran for only the first ~29 hours, yielding ~89,000 records.

---

## 5. Why Edge RTT and Market-Data Observation Latency Are Analyzed Separately

Edge RTT (ICMP ping to the exchange endpoint IP) and observation latency (WebSocket message receipt delay) measure fundamentally different things:

- **ICMP RTT** measures the round-trip time of a small, best-effort ICMP packet to the nearest responding node on the Cloudflare anycast network. Because Cloudflare responds to ICMP from the closest regional PoP, this predominantly measures the observer's local path to that PoP.

- **Observation latency** measures the delay from when the exchange generates a market event to when the observer receives the corresponding WebSocket message. This includes the full path: exchange internal processing → Cloudflare-internal transport from origin to regional edge → last-mile delivery to the observer.

The two metrics diverge because Cloudflare's anycast network routes ICMP from each observer to a nearby PoP, but the live market-data feed originates at a US-based exchange and is transported through Cloudflare's backbone to all regional PoPs before being delivered to observers. Regions geographically close to the exchange origin receive the feed earlier regardless of their ICMP RTT to the local edge.

This is confirmed empirically: the Spearman rank correlation between edge ping RTT and observation latency across the six regions is approximately −0.03, effectively zero.

---

## 6. Why Causation Is Not Claimed

All findings in this study are observational. The six observers were deployed simultaneously and collected data from the same exchange feeds, but no controlled experiment was conducted. Specifically:

- No exchange-side variables were manipulated.
- No routing paths were altered.
- No cloud provider configurations were changed.
- Observers could not be placed in identical physical locations across providers.

Observed latency differences between regions are consistent with various explanations (exchange-to-Cloudflare-edge backhaul distance, Cloudflare's internal routing policies, cloud-provider egress paths, etc.) but none of these explanations can be confirmed as the specific cause without a controlled intervention. Interpretations in this report use language such as "is consistent with," "suggests," or "in this dataset" to reflect the observational nature of the findings.

---

## 7. Clock Synchronization — Methodology and Limitations

Each observer ran `chronyd` (the NTP client) throughout the run. Clock quality is assessed using two chrony tracking snapshots captured per observer: one shortly after startup and one near the end of the run.

**How synchronization is used:** `arrival_time_unix_ns` is recorded using the observer's system clock via `time.time_ns()` or equivalent. If two observers' system clocks differ by δ ms, then a true latency difference of X ms would appear as X + δ ms in the data. With end-of-run RMS offsets of at most ~97 µs (gcp-us-west1), the maximum cross-region clock bias that could affect results is on the order of 0.1–0.2 ms (accounting for two nodes' offsets in opposite directions). This is negligible relative to observed latency differences of 10–90 ms.

**Limitations:**
- Only two snapshots per node are available. Between the start and end of the run, clock behavior is unobserved. A clock correction or step during the week would be undetected.
- The GCP nodes' start-of-run snapshots show very large root dispersion (~27–29 s) and skew (1 × 10^6 ppm) because chrony had not yet converged. Only the end-of-run snapshot is meaningful.
- gcp-us-east1 has no chrony file at all; its clock quality cannot be assessed.
- The zero-negative-latency observation across all files (0 rows with arrival before exchange event time in all ~22 million rows combined) is corroborating evidence that no systematic clock reversal occurred.
- Comparisons of latency differences smaller than approximately 1 ms should be treated with caution.

---

## 8. Additional Methodological Caveats

### Exchange event-time semantics

The `exchange_event_time` field is interpreted as the exchange's stated timestamp for the event. Coinbase and Kraken may define this field differently (e.g., time of trade matching, time of message generation, or time of first publication). Cross-exchange absolute latency comparisons are not made in this study.

### Reconnects and right-tail behavior

During a WebSocket reconnect, the observer receives no messages. Events occurring during a reconnect window may arrive later in a burst or not at all for that reconnect period, producing very high observation latencies (up to ~28 seconds) for those rows. This inflates the distribution's right tail and the maximum value. The median and p95 are not materially affected by these rare events (approximately 10–14 per feed per week).

### IPv6 failures in TCP probes

The network probe attempts TCP connections to all DNS-resolved IPs, including IPv6 addresses. All observers are IPv4-only; IPv6 connections fail with "Network is unreachable." These failures (~20,000 per endpoint per region) are benign and are not included in TCP/TLS timing statistics, which cover only successful IPv4 connections.

### "Co-located" pair approximation

AWS and GCP do not have data centers in identical locations. The closest pairs in this study are:
- US-East: aws-us-east-1 (N. Virginia, ~38.9°N 77.5°W) vs gcp-us-east1 (South Carolina, ~33.4°N 79.0°W) — approximately 600 km apart
- US-West: aws-us-west-2 (Oregon) vs gcp-us-west1 (Oregon) — same state, different facilities
- Tokyo: aws-ap-northeast-1 vs gcp-asia-northeast1 — both in the greater Tokyo metropolitan area

Observed differences between AWS and GCP pairs may partly reflect physical location differences rather than provider-level routing differences.
