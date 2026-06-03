# Final Data Quality Report
## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

Run: `final-week-20260522-164156` | Target duration: 604,800 seconds (~168 h / 7 days)
Audited sources: `coinbase_marketdata.csv`, `kraken_marketdata.csv`, `network_probe.jsonl`, `metadata.json`, `chrony_tracking.txt`, `*_stdout.log`, `*_stderr.log`, ASN/geolocation cache files.

---

## 1. File Inventory and Completeness

| Region | Coinbase CSV | Kraken CSV | probe.jsonl | metadata.json | chrony | stdout logs | ASN/geo cache |
|---|---|---|---|---|---|---|---|
| aws-ap-northeast-1 | ✅ 3,732,301 rows | ✅ 352,023 rows | ✅ ~168 h | ✅ | ✅ | ✅ | ✅ |
| aws-us-east-1 | ✅ 3,735,768 rows | ✅ 352,256 rows | ✅ ~168 h | ✅ | ✅ | ✅ | ✅ |
| aws-us-west-2 | ✅ 3,733,735 rows | ✅ 352,107 rows | ✅ ~168 h | ✅ | ✅ | ✅ | ✅ |
| gcp-asia-northeast1 | ✅ 3,733,798 rows | ❌ Missing | ✅ ~168 h | ✅ | ✅ | ✅ | ✅ |
| gcp-us-east1 | ✅ 3,737,031 rows | ❌ Missing | ⚠️ ~29 h only | ❌ Missing | ❌ Missing | ❌ Missing | ❌ Missing |
| gcp-us-west1 | ✅ 3,735,695 rows | ✅ 352,291 rows | ✅ ~168 h | ✅ | ✅ | ✅ | ✅ |

### Coinbase feeds — complete and consistent across all six regions

All six Coinbase CSV files are fully present. Row counts range from 3,732,301 to 3,737,031 — a spread of 4,730 rows, or approximately 0.13% relative to the mean. Each file spans approximately 168 hours, consistent with the 604,800-second (`duration_sec`) target in `metadata.json`. The near-identical sampling across all regions is the primary basis for valid cross-region comparison.

### Kraken feeds — present in four of six regions only

Kraken CSVs are available for aws-ap-northeast-1, aws-us-east-1, aws-us-west-2, and gcp-us-west1. Row counts are consistent (352,023–352,291 rows, within 0.1%) across these four regions.

- **gcp-asia-northeast1:** The Kraken collector ran (stdout log is present and contains reconnect notices), but no Kraken CSV was produced or retrieved. The cause is unknown; the data loss is confirmed.
- **gcp-us-east1:** No Kraken CSV and no Kraken stdout/stderr log. The Kraken collector may not have run, or its output was not retrieved.

**Impact:** All Kraken claims are limited to the four regions with data. No GCP-Asia or gcp-us-east1 Kraken analysis is possible.

### gcp-us-east1 — partially instrumented

gcp-us-east1's Coinbase CSV is full-week (3,737,031 rows, ~168 h) and is reliable for all market-latency claims. However, its auxiliary instrumentation is substantially incomplete:

- `metadata.json`: missing
- `chrony_tracking.txt`: missing (clock quality unverified)
- `coinbase_marketdata_stdout.log`, `coinbase_marketdata_stderr.log`: missing
- `kraken_marketdata.csv`, logs: missing
- `network_probe.jsonl`: truncated — probe ran from 2026-05-22T23:45Z to 2026-05-24T04:47Z, approximately 29 hours (file size ~73 MB vs ~430–444 MB for complete-week regions)
- ASN/geolocation cache files: missing

**Impact:** Coinbase market-data latency results for gcp-us-east1 are full-week and reliable. Network/topology and clock inferences are based on the first ~29 hours only. Clock quality is unverifiable.

---

## 2. Parse Integrity

For all nine present CSV files (6 Coinbase + 3 Kraken — noting gcp-asia-northeast1 and gcp-us-east1 have no Kraken):

- **parse_failures = 0** in every file. Every row had a parseable `exchange_event_time` ISO timestamp and an integer `arrival_time_unix_ns` value.
- **negative_latency_count = 0** in every file. No row has `arrival_time_unix_ns < exchange_event_time_ns`. This is a strong indicator that there is no gross clock misalignment or column confusion.
- The CSV schema is identical across all files (24 columns). The `peer_ip` column confirms all feeds came from Cloudflare IP ranges: Coinbase IPs are 104.18.36.178 and 172.64.151.78; Kraken IPs are 104.17.185.205–104.17.189.205 (varying by region).

---

## 3. Clock Synchronization

Chrony snapshots are available at two time points per region: shortly after startup (start snapshot) and near the end of the run (end snapshot). GCP nodes' start snapshots show pre-convergence states (root dispersion ~27–29 seconds, skew 1 × 10^6 ppm) and should be disregarded. The end-of-run snapshot is the operationally relevant measurement.

| Region | NTP reference (stratum) | End-of-run RMS offset | Assessment |
|---|---|---|---|
| aws-ap-northeast-1 | AWS Time Sync 169.254.169.123 (4) | 1.35 µs | Excellent |
| aws-us-east-1 | AWS Time Sync 169.254.169.123 (4) | 7.02 µs | Excellent |
| aws-us-west-2 | AWS Time Sync 169.254.169.123 (4) | 3.63 µs | Excellent |
| gcp-asia-northeast1 | Linode NTP, stratum 3 | 11.06 µs | Good |
| gcp-us-west1 | sensei.ruselabs.com, stratum 3 | 97.26 µs | Good (largest offset) |
| gcp-us-east1 | *No chrony file* | — | Unverified |

All five verifiable regions achieve sub-millisecond NTP synchronization by end-of-run. The worst-case offset (97.26 µs at gcp-us-west1) is negligible relative to the observation-latency differences being analyzed (10–90 ms). Millisecond-level cross-region comparisons are not materially affected by clock error.

**Caveats:**
- Chrony data covers only two points in the run. Intra-week clock drift is unobserved.
- gcp-us-east1's clock quality cannot be assessed.
- Comparisons of differences smaller than ~1 ms should be treated with caution.
- The zero-negative-latency observation across all 3,737,031+ rows per region provides additional evidence against gross clock error.

---

## 4. Logs: Errors, Reconnects, and Dropped Connections

### Standard error logs (stderr)

All `*_marketdata_stderr.log` files are 0 bytes across every region. No crashes, Python exceptions, or unhandled errors were recorded during the run.

### Standard output logs (stdout) — reconnect notices

The stdout logs contain collector reconnect messages only. Counts over the full seven-day run:

| Region | Coinbase reconnects | Kraken reconnects |
|---|---:|---:|
| aws-ap-northeast-1 | 14 | 12 |
| aws-us-east-1 | 14 | 13 |
| aws-us-west-2 | 10 | 13 |
| gcp-asia-northeast1 | 13 | 12 (Kraken CSV absent despite collector running) |
| gcp-us-west1 | 13 | 14 |
| gcp-us-east1 | No log available | No log available |

Reconnect causes are all upstream and benign:
- WebSocket 1001 "going away" — Cloudflare proxy restart
- WebSocket 1012 "service restart" — Kraken server restart
- "no close frame received or sent" — TCP connection dropped without WebSocket close handshake
- One HTTP 503 at gcp-asia-northeast1 Kraken (connection refused before reconnect)

These events are not systematic failures. Brief reconnect windows explain the extreme right tails in observation-latency distributions (maximum values 12–28 seconds), since no messages arrive during a reconnect. They do not affect median or p95 latency values.

---

## 5. Network Probe Quality

Five of six regions have complete week-long probe data (~513,774–514,080 records each). gcp-us-east1 has ~88,854 records covering only the first ~29 hours.

### ICMP packet loss

Median packet loss = 0% to all exchange endpoints in all regions. Anomalous high-percentage values (e.g., 3333%) appear in parsed ping data for aws-us-east-1 and gcp-us-west1, each approximately once in 10,074 measurements. These are artifacts of truncated ping stdout (the script parsed a partial stdout string lacking the packet-loss line) and do not represent real packet loss. Actual packet loss is effectively zero.

### TCP connect failures

Approximately 20,148 TCP connection failures per Coinbase endpoint appear per full-week region (3,486 for gcp-us-east1, proportional to its shorter probe window). All failures target IPv6 addresses (2a06:98c1::/48 prefixes) and return error `[Errno 101] Network is unreachable`. The observers are IPv4-only; Cloudflare DNS returns two IPv4 and two IPv6 addresses, and the probe attempts all of them. IPv6 failures are expected and benign. IPv4 connections to the same endpoints succeed. Kraken endpoints have no such failures (DNS returns IPv4 only).

### Endpoint geolocation

All Cloudflare IP addresses (both exchanges, all regions) return city = "San Francisco", country = "US" from the ipinfo provider. This is the anycast prefix registration location, not the serving PoP. The geolocation data was not used for any physical-distance claims. ICMP RTT values (e.g., ~2.2 ms from Tokyo) indicate regional serving.

### ASN and path data

All endpoint IPs are registered to AS13335 (Cloudflare, Inc.). Traceroute-derived ASN paths show cloud-provider AS → Cloudflare AS13335 as the consistent pattern, with no third-party transit ASes. Internal cloud-provider hops are anonymized (RFC6598 addresses, empty ASN fields).

---

## 6. Summary: What Results Are Reliable and What Are Limited

### Fully reliable (all six regions, full week)
- Coinbase observation-latency statistics (median, mean, percentiles, count, duration)
- Cross-region latency ranking for Coinbase
- Coinbase matched-trade first-observer test (30-minute window)

### Reliable but limited in coverage (four of six regions)
- Kraken observation-latency statistics and ranking
- Any Kraken-based cross-region comparison

### Reliable but scope-limited (gcp-us-east1)
- gcp-us-east1 Coinbase latency statistics: **full-week, reliable**
- gcp-us-east1 network/topology data: first ~29 hours only
- gcp-us-east1 clock quality: unverifiable (no chrony file)

### Requiring caveats in all uses
- The two Tokyo regions' relative rank (~1.7 ms gap) should not be overstated
- AWS vs GCP comparisons are observational, based on approximate co-location, and without formal statistical tests
- Observation latency cannot be decomposed into network vs. exchange-side components
- Intra-week clock drift is unobserved for all regions
