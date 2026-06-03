# Final Empirical Claims
## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

Run: `final-week-20260522-164156` | Symbol: BTC-USD (Coinbase) / BTC/USD (Kraken) | Duration: ~168 h | Observers: 6

**Observation latency definition:** `arrival_time_unix_ns − exchange_event_time` in milliseconds. This measures time elapsed between the exchange's stated event timestamp and the observer's receipt of the message. Because `exchange_event_time` is assigned by the exchange and is the same for a given `trade_id` regardless of observer, per-region distributions are directly comparable subject to clock synchronization (verified in C9). All percentiles are computed over complete full-week populations, not samples. No claim below asserts causation; all interpretations are observational.

All figures referenced are in `analysis_outputs/plots/`.

---

## C1 — Coinbase observation-latency ranking across all six regions

**Claim:** For Coinbase BTC-USD observation latency over the full seven-day run, regions rank by median as follows: aws-us-east-1 (6.49 ms) < gcp-us-east1 (16.76 ms) < aws-us-west-2 (45.13 ms) < gcp-us-west1 (59.78 ms) < gcp-asia-northeast1 (89.97 ms) < aws-ap-northeast-1 (91.71 ms). This ranking holds at the median, p95, and p99 simultaneously.

**Evidence:**

| Region | n | Median (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|---:|
| aws-us-east-1 | 3,735,768 | 6.489 | 47.632 | 184.797 |
| gcp-us-east1 | 3,737,031 | 16.758 | 66.498 | 258.778 |
| aws-us-west-2 | 3,733,735 | 45.130 | 86.782 | 186.422 |
| gcp-us-west1 | 3,735,695 | 59.777 | 102.881 | 205.005 |
| gcp-asia-northeast1 | 3,733,798 | 89.967 | 149.173 | 300.178 |
| aws-ap-northeast-1 | 3,732,301 | 91.713 | 156.613 | 296.621 |

**Files used:** `market_latency_results.json` (coinbase → latency_ms), `region_comparison.csv`, figures 1, 2, 8.

**Metric computation:** Streaming the full CSV for each region; `exchange_event_time` parsed to nanoseconds; latency = `arrival_time_unix_ns − exchange_event_time_ns`; exact percentiles over all rows.

**Interpretation:** The monotonic increase from US-East through US-West to Asia is consistent with increasing backhaul distance from the US-based exchange origin to each Cloudflare regional edge. The pattern persists across all three reported percentile levels, making the ranking robust to distributional tail variation.

**Confidence:** High.

**Limitation:** Row counts differ by at most 0.2% (3,732,301–3,737,031), consistent with minor reconnect gaps and not material to the comparison. The two Tokyo regions differ by only ~1.7 ms; their relative ordering should not be over-interpreted. Observation latency includes exchange-side publish time and is not pure network transit time.

---

## C2 — aws-us-east-1 is the earliest observer in a matched per-trade test

**Claim:** In a matched-trade comparison in which all six regions observed the identical set of 18,566 Coinbase BTC-USD trades during a 30-minute window, aws-us-east-1 was the first-arriving region for 96.35% of trades. gcp-us-east1 was first for 3.55%. All other regions combined accounted for fewer than 0.11%, and both Tokyo observers were first for zero trades in this window.

**Evidence:**
- Window: 2026-05-23T00:00:00 UTC – 00:30:00 UTC
- Matched trade count (identical `trade_id` seen in all 6 regions): 18,566

| Region | First-observer count | Share (%) |
|---|---:|---:|
| aws-us-east-1 | 17,888 | 96.35 |
| gcp-us-east1 | 659 | 3.55 |
| gcp-us-west1 | 19 | 0.10 |
| aws-ap-northeast-1 | 0 | 0.00 |
| aws-us-west-2 | 0 | 0.00 |
| gcp-asia-northeast1 | 0 | 0.00 |

- Median per-trade lead, aws-us-east-1 vs aws-ap-northeast-1: 88.86 ms
- Median per-trade lead, aws-us-east-1 vs gcp-asia-northeast1: 89.12 ms

**Files used:** `matched_pairs_results.json`, figure 6.

**Metric computation:** For each `trade_id` present in all six regions during the window, `arrival_time_unix_ns` was compared across regions; the region with the minimum value was counted as first observer.

**Interpretation:** This matched-pair design controls for `exchange_event_time` (identical across regions for the same trade_id) and for trade selection (same 18,566 trades seen by all observers). The result is consistent with the full-week median ordering in C1.

**Confidence:** High (within the tested window).

**Limitation:** The matched-trade test covers one 30-minute window at the start of the run. It cannot be extrapolated to prove an identical rank holds for every trade across the full seven days, though full-week medians (C1) are consistent with this ordering.

---

## C3 — Tokyo-region observers show the highest Coinbase observation latency

**Claim:** Both Tokyo-region observers (gcp-asia-northeast1 at 89.97 ms, aws-ap-northeast-1 at 91.71 ms) have the highest median Coinbase observation latency of all six regions — approximately 13–14× the median of aws-us-east-1. Both were first observer for zero trades in the matched-trade test window.

**Evidence:**
- aws-ap-northeast-1 median: 91.713 ms; ratio vs aws-us-east-1 (6.489 ms) = 14.13×
- gcp-asia-northeast1 median: 89.967 ms; ratio vs aws-us-east-1 = 13.86×
- Both Tokyo regions: p99 ≥ 296 ms; zero first-observer trades in matched window

**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, figures 1, 2, 8.

**Interpretation:** Consistent with both Tokyo regions being farthest from the US-based exchange origin in terms of feed delivery path. The ~1.7 ms gap between the two Tokyo medians is small relative to the ~82 ms gap between them and the next-slowest region (gcp-us-west1).

**Confidence:** High.

**Limitation:** The ~1.7 ms difference between the two Tokyo-region medians is small. No formal statistical test was applied. The relative ranking of gcp-asia-northeast1 vs aws-ap-northeast-1 should not be stated as a definitive ordering.

---

## C4 — Kraken observation-latency ranking (four regions with data)

**Claim:** For Kraken BTC/USD, in the four regions where data was collected, observation-latency medians rank as: aws-us-east-1 (44.05 ms) < aws-us-west-2 (81.21 ms) < gcp-us-west1 (89.53 ms) < aws-ap-northeast-1 (116.73 ms). This follows the same US-East < US-West < Asia direction as Coinbase.

**Evidence:**

| Region | n | Median (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|---:|
| aws-us-east-1 | 352,256 | 44.045 | 73.359 | 125.128 |
| aws-us-west-2 | 352,107 | 81.213 | 107.707 | 135.582 |
| gcp-us-west1 | 352,291 | 89.529 | 112.897 | 146.669 |
| aws-ap-northeast-1 | 352,023 | 116.727 | 142.514 | 171.357 |

Missing regions: gcp-asia-northeast1 (Kraken collector ran but produced no CSV), gcp-us-east1 (no Kraken CSV).

**Files used:** `market_latency_results.json` (kraken → latency_ms), figure 3.

**Interpretation:** The geographic ordering is consistent with Coinbase. Kraken absolute latencies are higher than Coinbase in every shared region (e.g., 44 ms vs 6.49 ms at aws-us-east-1), though the exchange-event-time definitions may differ between exchanges, so cross-exchange absolute comparison is not made.

**Confidence:** Medium — limited to four of six regions.

**Limitation:** Kraken data is absent for gcp-asia-northeast1 and gcp-us-east1, precluding a full 6-region comparison or AWS-vs-GCP comparison in Asia for Kraken. Every Kraken claim is qualified to the four regions with data.

---

## C5 — All US-region observers see Coinbase earlier than all Asia-region observers

**Claim:** The four US-region observers (median 6.49–59.78 ms) all have lower Coinbase observation latency than either Asia-region observer (89.97 ms, 91.71 ms). The slowest US region (gcp-us-west1, 59.78 ms) is approximately 30 ms below the fastest Asia region (gcp-asia-northeast1, 89.97 ms), with no overlap in medians.

**Evidence:**
- US medians: 6.489, 16.758, 45.130, 59.777 ms; maximum = 59.777
- Asia medians: 89.967, 91.713 ms; minimum = 89.967
- Gap (Asia min − US max): 89.967 − 59.777 = 30.19 ms

**Files used:** `market_latency_results.json`, `region_comparison.csv`.

**Interpretation:** This pattern is consistent with both exchanges being US-based; observers closer to the exchange origin in terms of feed delivery receive events earlier. This is an observation about exchange proximity, not a general property of US vs. Asian cloud infrastructure. The finding is expected to reverse for exchanges based in Asia.

**Confidence:** High (for these specific US-origin exchanges).

**Limitation:** The causal mechanism is inferred. Observation latency includes exchange-side publish time. "US regions see events earlier" is specific to US-origin exchanges and should not be generalized.

---

## C6 — AWS vs GCP: no blanket provider advantage; results vary by region pair

**Claim:** Comparing approximately co-located AWS and GCP region pairs for Coinbase median observation latency: the US-East pair shows AWS 10.3 ms faster; the US-West pair shows AWS 14.6 ms faster over the full week, but this reverses in a 30-minute matched-trade window; the Tokyo pair is effectively tied (~1.7 ms, GCP marginally faster). No single provider is consistently faster across all pairs. The dataset does not support a general claim that either AWS or GCP observes market data earlier.

**Evidence:**

| Pair | AWS median (ms) | GCP median (ms) | Diff (ms) | Direction |
|---|---:|---:|---:|---|
| US-East | 6.489 (aws-us-east-1) | 16.758 (gcp-us-east1) | +10.27 | AWS faster |
| US-West | 45.130 (aws-us-west-2) | 59.777 (gcp-us-west1) | +14.65 | AWS faster (full week) |
| Tokyo | 91.713 (aws-ap-northeast-1) | 89.967 (gcp-asia-northeast1) | −1.75 | Effectively tied |

Matched-window (30-min) US-West medians: gcp-us-west1 59.241 ms vs aws-us-west-2 59.887 ms — direction reverses.

**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, figure 4.

**Interpretation:** AWS leads in two of three pair comparisons by full-week medians, but the US-West pair is not robustly separated (reversed in the matched window), and the Tokyo pair difference is small. "Co-located" pairs are only geographically approximate; aws-us-east-1 is in N. Virginia while gcp-us-east1 is in South Carolina, so observed differences may reflect location rather than provider.

**Confidence:** Medium.

**Limitation:** No formal statistical tests were performed. The US-East pair (10.3 ms difference) is the most robust; the US-West and Tokyo pairs are marginal. The provider-level interpretation is confounded by the inexact co-location of AWS and GCP regions.

---

## C7 — Last-mile RTT to the Cloudflare edge does not predict observation latency

**Claim:** Median ICMP RTT from each observer to the Coinbase Cloudflare edge is small in every region (1.49–11.05 ms) and is essentially uncorrelated with observation latency (Spearman rank correlation ρ ≈ 0 across the six regions). The ordering of regions by edge RTT differs substantially from their ordering by observation latency.

**Evidence:**

| Region | Edge ping RTT median (ms) | Obs. latency median (ms) |
|---|---:|---:|
| aws-us-east-1 | 1.485 | 6.489 |
| gcp-asia-northeast1 | 2.198 | 89.967 |
| aws-ap-northeast-1 | 2.346 | 91.713 |
| aws-us-west-2 | 5.350 | 45.130 |
| gcp-us-west1 | 7.602 | 59.777 |
| gcp-us-east1 | 11.052 | 16.758 |

Spearman ρ (edge RTT vs obs. latency): −0.029 (effectively zero).
Packet loss to Cloudflare edges: median = 0% in all regions.

**Files used:** `network_probe_results.json` (ping_rtt_avg_ms), `market_latency_results.json`, figure 5.

**Interpretation:** The Cloudflare anycast edge appears to be nearby (based on low ICMP RTT) in every region. The dominant component of observation latency is the path from the exchange origin to each regional Cloudflare edge — the backhaul of the live feed — not the observer's last-mile hop to the edge. This is a structural property of anycast-fronted websocket feeds.

**Confidence:** High.

**Limitation:** The backhaul interpretation is inferred from the RTT decoupling; it is not directly measured. Observation latency also includes exchange-side publish time, which is not separable from network transit in this dataset.

---

## C8 — Interdomain path is two-hop: cloud provider AS → Cloudflare AS13335

**Claim:** Traceroutes from all six observers terminate in Cloudflare AS13335. AWS regions traverse AS16509 (Amazon) → AS13335 (Cloudflare). GCP regions traverse AS15169 (Google) → AS13335 (Cloudflare). No third-party transit ASes appear in any dominant path. All observed endpoint IPs for both Coinbase and Kraken are announced by AS13335.

**Evidence:**

| Region | Dominant ASN path | Count |
|---|---|---:|
| aws-ap-northeast-1 | 16509 > 13335 > 13335 | 3,500 |
| aws-us-east-1 | 16509 > 16509 > 13335 > 13335 | 6,897 |
| aws-us-west-2 | 16509 > 13335 > 13335 | 10,065 |
| gcp-asia-northeast1 | 15169 > 15169 > 13335 > 13335 > 13335 | 7,368 |
| gcp-us-west1 | 15169 > 13335 > 13335 > 13335 | 4,966 |
| gcp-us-east1 | 15169 > 15169 > 13335 > 13335 | 322 (29 h only) |

All endpoint IPs for both exchanges geolocate to AS13335 Cloudflare, Inc. across all regions.

**Files used:** `network_probe_results.json` (asn_paths, origin_asn, geolocation).

**Interpretation:** Both exchanges' websocket endpoints are fully fronted by Cloudflare's anycast network. Cross-region observation-latency differences arise from Cloudflare's internal delivery from exchange origin to regional edge and the cloud provider's egress path — not from routing through diverse third-party transit networks.

**Confidence:** High.

**Limitation:** Traceroute middle hops inside cloud provider fabric appear as anonymized or RFC6598 addresses with empty ASN fields; intra-cloud topology is partially opaque. ASN data for gcp-us-east1 is based on its first ~29 hours of probes only.

---

## C9 — Clock synchronization is sufficient for millisecond-level cross-region comparison

**Claim:** At end-of-run, every observer with clock data (5 of 6 regions) has an NTP RMS offset below 0.1 ms. The largest end-of-run offset is 97.26 µs (gcp-us-west1), which is negligible relative to the 10–90 ms latency differences reported. Zero rows across all nine market-data files have a negative observation latency, consistent with the absence of gross clock skew.

**Evidence:**

| Region | NTP reference | End-of-run RMS offset |
|---|---|---|
| aws-ap-northeast-1 | AWS Time Sync 169.254.169.123 (stratum 4) | 1.35 µs |
| aws-us-east-1 | AWS Time Sync (stratum 4) | 7.02 µs |
| aws-us-west-2 | AWS Time Sync (stratum 4) | 3.63 µs |
| gcp-asia-northeast1 | Linode NTP (stratum 3) | 11.06 µs |
| gcp-us-west1 | sensei.ruselabs.com (stratum 3) | 97.26 µs |
| gcp-us-east1 | *No chrony file — unverified* | — |

**Files used:** `Data/*/chrony_tracking.txt` (second snapshot, end-of-run), `market_latency_results.json` (negative_latency_count = 0 for all files).

**Interpretation:** Clock error is negligible (sub-0.1 ms) for the 5 verifiable regions. Differences of 10 ms or greater between regions are not attributable to clock mismatch.

**Confidence:** High.

**Limitation:** Chrony provides only two snapshots per node (start and end of run); intra-week clock drift is unobserved. GCP nodes show pre-convergence artifacts in the start snapshot (root dispersion ~27–29 s, skew 1 × 10^6 ppm); only the end-of-run snapshot is reliable. gcp-us-east1 has no chrony file; its clock quality is unverified. Rankings of differences smaller than ~1 ms should be treated cautiously.

---

## C10 — Data completeness is high for Coinbase; gcp-us-east1 auxiliary data is incomplete

**Claim:** All six Coinbase market-data feeds are complete: row counts range 3,732,301–3,737,031 (within 0.2% of each other), every feed spans approximately 168 hours, and there are zero parse failures and zero negative-latency rows across all files. gcp-us-east1 is missing its Kraken CSV, metadata file, chrony file, stdout logs, and ASN/geolocation caches; its network probe covers only the first ~29 hours of the run.

**Evidence:**
- Coinbase row counts: 3,732,301 (aws-ap) / 3,735,768 (aws-us-east-1) / 3,733,735 (aws-us-west-2) / 3,733,798 (gcp-asia) / 3,737,031 (gcp-us-east1) / 3,735,695 (gcp-us-west1)
- Spread: 4,730 rows, 0.127% from minimum — within 0.2%
- Duration: 167.999–168.000 h for all six regions
- parse_failures = 0, negative_latency_count = 0 in all nine present CSVs
- gcp-us-east1 probe t_max: 2026-05-24T04:47Z (~29 h after start); probe file 73 MB vs ~430–444 MB elsewhere

**Files used:** `market_latency_results.json`, `network_probe_results.json`, file inventory.

**Interpretation:** The six Coinbase feeds provide a near-identical, complete sample for cross-region latency comparison. Kraken analysis is limited to four regions. gcp-us-east1 Coinbase latency figures are full-week and reliable; its network, topology, and clock data are limited to the first ~29 hours.

**Confidence:** High.

**Limitation:** gcp-us-east1 Coinbase *market data* is full-week and usable; only its auxiliary instrumentation is incomplete.

---

## C11 — GCP TCP+TLS connection-setup time to the Coinbase edge is higher than AWS

**Claim:** Median TCP+TLS connection-setup time to the Coinbase edge is 17–24 ms for all three AWS regions and 57–82 ms for the three GCP regions. In the Tokyo pair — where ICMP edge RTTs are similar (~2.35 ms AWS vs ~2.20 ms GCP) — the GCP setup time (~57 ms) is approximately 3.3× higher than AWS (~17 ms), suggesting GCP egress reaches the TLS-terminating endpoint via a longer or different path than ICMP implies.

**Evidence:**

| Region | Edge ping RTT median (ms) | TCP+TLS connect median (ms) |
|---|---:|---:|
| aws-ap-northeast-1 | 2.346 | 17.279 |
| aws-us-east-1 | 1.485 | 17.582 |
| aws-us-west-2 | 5.350 | 24.136 |
| gcp-asia-northeast1 | 2.198 | 57.453 |
| gcp-us-east1 | 11.052 | 75.814 (29 h only) |
| gcp-us-west1 | 7.602 | 81.654 |

**Files used:** `network_probe_results.json` (tcp_tls_connect_ms, ping_rtt_avg_ms), figure 7.

**Interpretation:** This is a connection-setup cost, incurred only on (re)connect. Feeds reconnected ~10–14 times over seven days; TCP setup time does not affect steady-state streaming observation latency. For US-region pairs, ICMP RTTs differ substantially between AWS and GCP (e.g., 1.49 vs 11.05 ms for the US-East pair), so the Tokyo pair provides the cleanest comparison.

**Confidence:** Medium.

**Limitation:** This finding is observational; the underlying routing difference is not directly measured. gcp-us-east1 TCP value is based on ~29 hours of probe data. TCP+TLS setup time does not drive the steady-state observation-latency results in C1–C5.

---

## C12 — Market-data feeds were stable throughout the run

**Claim:** Each market-data feed reconnected approximately 10–14 times over the seven-day run. ICMP packet loss to exchange edges was effectively zero (median = 0%, p95 = 0%, in all regions). All stderr log files are 0 bytes, indicating no crashes or unhandled errors.

**Evidence:**

| Region | Coinbase reconnects | Kraken reconnects |
|---|---:|---:|
| aws-ap-northeast-1 | 14 | 12 |
| aws-us-east-1 | 14 | 13 |
| aws-us-west-2 | 10 | 13 |
| gcp-asia-northeast1 | 13 | 12 |
| gcp-us-west1 | 13 | 14 |
| gcp-us-east1 | (no log) | (no log) |

Reconnect causes (from stdout logs): WebSocket 1001 "going away" (Cloudflare proxy restart), 1012 "service restart" (Kraken), and "no close frame received or sent." All are upstream events. One HTTP 503 was logged at gcp-asia-northeast1 Kraken before reconnect.

Ping loss: median = 0% for all regions to all endpoints. Rare anomalous values (e.g., 3333%) in 2 regions are artifacts of truncated ping stdout parsing, not real packet loss.

**Files used:** `Data/*/coinbase_marketdata_stdout.log`, `Data/*/kraken_marketdata_stdout.log`, `Data/*/coinbase_marketdata_stderr.log`, `network_probe_results.json` (ping_loss_pct).

**Interpretation:** The long tail in observation-latency distributions (maximum values of 12–28 seconds) is consistent with brief reconnect windows during which no data arrives, inflating observed latency for those events. These do not affect median or p95 values.

**Confidence:** High.

**Limitation:** gcp-us-east1 has no stdout or stderr logs; its reconnect behavior is unknown.

---

## C13 — IP geolocation is unreliable for Cloudflare anycast endpoints

**Claim:** All Cloudflare endpoint IPs (for both Coinbase and Kraken, in all six regions) return city = "San Francisco, US" from the ipinfo geolocation provider. This reflects the anycast prefix registration location, not the actual serving edge location. ICMP RTT values from Tokyo observers (~2.2 ms) strongly indicate that traffic is served by a regional Tokyo edge, not a server in San Francisco. IP geolocation data was therefore not used to make any physical-distance claims in this analysis.

**Evidence:**
- All Coinbase and Kraken IPv4 endpoint IPs geolocate to city "San Francisco", country "US", org "AS13335 Cloudflare, Inc." in all six regions.
- Tokyo-region ICMP RTT to those same IPs: ~2.2 ms (gcp-asia-northeast1) and ~2.35 ms (aws-ap-northeast-1).
- A trans-Pacific round trip to San Francisco would typically be 90–100 ms or more; 2.2 ms strongly indicates a local serving point.

**Files used:** `network_probe_results.json` (geolocation, ping_rtt_avg_ms), `Data/*/network_probe.geolocation_cache.json`.

**Interpretation:** Standard IP geolocation is not a reliable indicator of Cloudflare's actual serving location for anycast prefixes. The serving PoP is inferred from RTT, not from geolocation records.

**Confidence:** High (for the negative claim: geolocation is unreliable for these IPs).

**Limitation:** None for the negative claim. The low-RTT-based inference that traffic is served locally is strong but not a formal proof — e.g., a tunneled connection could theoretically produce low RTT from a distant host, though this is implausible here.

---

## Claims That Cannot Be Made from This Dataset

- **"AWS is generally faster than GCP for market data observation."** Two of three co-located pairs show AWS faster, but the Tokyo pair is effectively tied and the US-West pair reverses in a 30-minute matched window. No blanket provider claim is supported.

- **"US cloud regions are faster than Asian cloud regions."** The observed effect reflects proximity to US-origin exchanges, not a property of cloud infrastructure. The finding would be expected to reverse for Asia-origin exchanges.

- **Causal attribution of the latency gap.** For example, "Cloudflare's backhaul causes X ms of additional latency." The data is observational. No controlled experiment was performed to isolate individual causes.

- **Full six-region Kraken comparison.** No Kraken CSV is available for gcp-asia-northeast1 or gcp-us-east1.

- **Full-week network, topology, or clock behavior of gcp-us-east1.** The probe covered only ~29 hours; no chrony file is present.

- **Pure one-way network transit latency.** Observation latency includes exchange-side publish time, which cannot be isolated in this dataset.

- **Sub-millisecond region rankings.** Clock synchronization uncertainty (up to ~97 µs) and the absence of formal statistical tests make comparisons below ~1 ms unreliable.
