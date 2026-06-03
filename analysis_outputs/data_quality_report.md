# Data Quality Report

Run `final-week-20260522-164156`, 6 observers, target ~168 h (`duration_sec`=604800). Sources audited: `coinbase_marketdata.csv`, `kraken_marketdata.csv`, `network_probe.jsonl`, `metadata.json`, `chrony_tracking.txt`, `*_stdout.log`, `*_stderr.log`, ASN/geolocation caches.

## 1. File inventory & completeness

| Region | Coinbase CSV | Kraken CSV | probe.jsonl | metadata | chrony | stdout logs | ASN/geo cache |
|---|---|---|---|---|---|---|---|
| aws-ap-northeast-1 | ✅ 3,732,301 | ✅ 352,023 | ✅ 168 h | ✅ | ✅ | ✅ | ✅ |
| aws-us-east-1 | ✅ 3,735,768 | ✅ 352,256 | ✅ 168 h | ✅ | ✅ | ✅ | ✅ |
| aws-us-west-2 | ✅ 3,733,735 | ✅ 352,107 | ✅ 168 h | ✅ | ✅ | ✅ | ✅ |
| gcp-asia-northeast1 | ✅ 3,733,798 | ❌ **missing** | ✅ 168 h | ✅ | ✅ | ✅ (kraken stdout present but no CSV) | ✅ |
| gcp-us-east1 | ✅ 3,737,031 | ❌ **missing** | ⚠️ **~29 h only** | ❌ **missing** | ❌ **missing** | ❌ **missing** | ❌ **missing** |
| gcp-us-west1 | ✅ 3,735,695 | ✅ 352,291 | ✅ 168 h | ✅ | ✅ | ✅ | ✅ |

**Coinbase:** complete in all 6 regions — counts within 0.1% of each other (3,732,301–3,737,031), every file spans 167.999–168.000 h. This near-identical sampling across regions is the basis for valid cross-region comparison.

**Kraken:** present in only **4 regions** (≈352 k rows each, within 0.1%). **Missing entirely in gcp-asia-northeast1 and gcp-us-east1.** Note gcp-asia-northeast1 *has* a `kraken_marketdata_stdout.log` (collector ran and logged reconnects) but produced **no CSV** — the Kraken output for that region was not captured/retrieved. Limit all Kraken claims to the 4 regions with data.

**gcp-us-east1 is partially instrumented:** its Coinbase CSV is full-week and clean, but it is missing `kraken_marketdata.csv`, `metadata.json`, `chrony_tracking.txt`, both stdout logs, and the ASN/geolocation caches; its `network_probe.jsonl` covers only **2026-05-22T23:45Z → 2026-05-24T04:47Z (~29 h)** and is ~73 MB vs ~430 MB elsewhere. Treat gcp-us-east1 network/topology/clock results as a ~29 h sample; its Coinbase latency results are full-week and trustworthy.

## 2. Parse integrity (market data)
- `parse_failures = 0` for all 9 present CSVs (every row had a parseable `exchange_event_time` and integer `arrival_time_unix_ns`).
- `negative_latency_count = 0` everywhere — no arrival precedes its exchange event time, a strong sign there is no gross clock skew or column misalignment.
- Schema is identical across all CSVs (24 columns); `peer_ip` confirms feeds came from Cloudflare ranges (Coinbase 104.18.36.178 / 172.64.151.78; Kraken 104.17.185–189.205).

## 3. Clock synchronization (chrony)
End-of-run snapshot is what matters (start snapshot precedes NTP convergence on GCP). All end-of-run RMS offsets are sub-millisecond:

| Region | NTP source (stratum) | End RMS offset | Notes |
|---|---|---|---|
| aws-ap-northeast-1 | AWS Time Sync 169.254.169.123 (4) | 1.35 µs | excellent |
| aws-us-east-1 | AWS Time Sync (4) | 7.0 µs | excellent |
| aws-us-west-2 | AWS Time Sync (4) | 3.6 µs | excellent |
| gcp-asia-northeast1 | external Linode NTP (3) | 11.1 µs | good (start: unconverged, root disp ~28 s) |
| gcp-us-west1 | external `sensei.ruselabs.com` (3) | 97.3 µs | good; largest offset, still ≪ latency signal |
| gcp-us-east1 | **no chrony file** | — | clock quality unverified |

Implication: differences ≥ ~1 ms between regions are real. Differences below ~1 ms (e.g. ranking the two Tokyo regions, ~1.7 ms apart, is borderline) should be treated cautiously. AWS nodes are better synced than GCP nodes (microseconds vs tens of microseconds), but both are far below the 10–90 ms latency signal.

⚠️ chrony provides only 2 snapshots/node (start, end); intra-week drift is unobserved. GCP start snapshots show pre-convergence artifacts (skew 1e6 ppm, root dispersion ~27–29 s) — ignore the start snapshot, use the end.

## 4. Logs: errors, reconnects, dropped connections
- **All `*_stderr.log` files are 0 bytes** in every region — no crashes or error output.
- **stdout** contains only benign reconnect notices. Reconnect counts over the whole 7 days:

| Region | Coinbase reconnects | Kraken reconnects |
|---|---:|---:|
| aws-ap-northeast-1 | 14 | 12 |
| aws-us-east-1 | 14 | 13 |
| aws-us-west-2 | 10 | 13 |
| gcp-asia-northeast1 | 13 | 12 |
| gcp-us-west1 | 13 | 14 |
| gcp-us-east1 | (no log) | (no log) |

Reconnect causes are all upstream/benign: `1001 going away (Cloudflare WebSocket proxy restarting)`, `1012 service restart (Kraken websockets restarting)`, and `no close frame received or sent`. gcp-asia-northeast1 Kraken additionally logged one `HTTP 503` before reconnecting. These few short gaps explain the heavy right tail of the latency distributions (max observation latency 12–28 s coincides with reconnect windows); they do not affect the median/p95.

## 5. Network probe quality
- Record types per full-week region (~514 k records): `dns`, `tcp_connect_hostname`, `tcp_connect_ip`, `origin_asn`, `endpoint_geolocation`, `ping`, `traceroute` — consistent counts across the 5 complete regions. gcp-us-east1 has ~89 k records (truncated, see §1).
- **ICMP packet loss ≈ 0%** (median/p95/p99 = 0 in all regions). A few anomalous parsed values (e.g. "3333%") occur ~1 in 10,074 pings and are artifacts of truncated ping stdout, not real loss.
- **TCP connect failures (~20,148 per coinbase endpoint per region) are benign:** they are IPv6 targets (`2a06:98c1:...`) returning `[Errno 101] Network is unreachable` from IPv4-only observers. Coinbase DNS returns 2 IPv4 + 2 IPv6; the probe attempts all, so IPv6 always fails. Kraken (IPv4-only DNS) shows no such failures. Not a data-quality problem.
- **IP geolocation is unreliable for these endpoints** and was not used for distance claims: all Cloudflare IPs geolocate to "San Francisco, US" (anycast registration), contradicted by ~2 ms RTT from Tokyo. ASN attribution (AS13335 Cloudflare, AS16509 Amazon, AS15169 Google) is consistent and usable.

## 6. Known limitations carried into the analysis
1. Kraken limited to 4 regions; no GCP-Asia Kraken.
2. gcp-us-east1 auxiliary data (network/clock/metadata) limited to ~29 h; its Coinbase market data is full-week.
3. Observation latency conflates exchange-side publish time with network transit — it is not pure network latency.
4. Clock sampled only at start/end; sub-ms ranking (<1 ms) not warranted.
5. Both exchanges are US-origin behind Cloudflare; geographic findings reflect exchange location, not regional infrastructure quality.
6. The matched-trade "first observer" test (C2) covers one 30-min window; full-week medians corroborate it but a full-week matched join was not run.
