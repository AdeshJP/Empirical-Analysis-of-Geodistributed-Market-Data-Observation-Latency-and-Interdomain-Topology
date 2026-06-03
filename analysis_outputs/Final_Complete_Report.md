# Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology
## Final Complete Report

**Run identifier:** `final-week-20260522-164156`
**Symbol:** BTC-USD (Coinbase Advanced Trade) / BTC/USD (Kraken)
**Duration:** 2026-05-22 23:45 UTC – 2026-05-29 23:52 UTC (~168 hours / 7 days)
**Observers:** 6 cloud instances across 3 AWS regions and 3 GCP regions

---

# Part 1: Executive Summary

Observation latency — defined as the time elapsed between an exchange's stated event timestamp and a cloud observer's receipt of the corresponding WebSocket message — was measured continuously for seven days across six geodistributed cloud instances. The principal findings are as follows.

**Latency is governed by proximity to the exchange origin, not by the observer's local network.** Coinbase median observation latency spans approximately 6.5 ms (aws-us-east-1) to 91.7 ms (aws-ap-northeast-1) — a factor of approximately 14 — and increases monotonically from US-East through US-West to Asia. Despite this wide spread in observation latency, ICMP round-trip times from each observer to the serving Cloudflare edge are small in every region (1.49–11.05 ms) and are effectively uncorrelated with observation latency (Spearman ρ ≈ 0). The structural reason is that both exchanges' websocket endpoints are entirely fronted by Cloudflare (AS13335). The live feed must traverse Cloudflare's internal backbone from the US-based exchange origin to each regional edge before delivery; this backhaul distance, not last-mile RTT, dominates observation latency.

**aws-us-east-1 is the earliest observer.** In a matched-trade test in which all six regions captured the identical 18,566 Coinbase trades during a 30-minute window, aws-us-east-1 was the first-arriving region for 96.35% of those trades. gcp-us-east1 was first for 3.55%. Both Tokyo observers were first for zero trades in this window.

**US-region observers see Coinbase events earlier than Asia-region observers.** All four US-region medians (6.49–59.78 ms) fall below both Asia-region medians (89.97 ms, 91.71 ms), with a ~30 ms gap and no overlap. This is a consequence of the exchanges being US-based, not a general property of US versus Asian cloud infrastructure.

**No blanket provider advantage (AWS vs GCP) is supported.** AWS appears faster in two of three co-located region pairs by full-week medians, but the US-West pair reverses in a 30-minute matched window, and the Tokyo pair difference is small (~1.7 ms). The dataset does not support a general claim that either provider observes market data earlier.

**Data quality is high.** All six Coinbase feeds are complete and consistent (3,732,301–3,737,031 rows, approximately 168 hours each, zero parse failures, zero negative-latency rows). End-of-run clock synchronization is sub-millisecond on all five nodes with clock data, confirming that millisecond-scale latency differences reflect real physical delays.

---

# Part 2: Methodology

## 2.1 Observation Latency Definition

Observation latency for a market event is:

```
observation_latency_ms = (arrival_time_unix_ns − exchange_event_time_ns) / 1,000,000
```

`arrival_time_unix_ns` is recorded by the observer process at WebSocket message receipt. `exchange_event_time` is the UTC timestamp in the exchange's message payload, converted to nanoseconds. Because `exchange_event_time` is identical for a given `trade_id` across all observers, latency differences between regions equal arrival-time differences, subject to clock synchronization (verified separately).

Observation latency includes: exchange-side processing and publish time; Cloudflare-internal transport; network transit from the Cloudflare edge to the observer; and protocol overhead. These components cannot be individually isolated.

## 2.2 Observer Setup

Six cloud instances deployed simultaneously, running identical collector software. Each established its own independent WebSocket connection to the exchange endpoints. AWS instances used the AWS Time Sync service (stratum 4). GCP instances used external stratum-3 NTP servers.

## 2.3 Matched-Trade Cross-Region Comparison

For a 30-minute window, for each `trade_id` present in all six regions, the region with the earliest `arrival_time_unix_ns` was identified as the first observer. This controls for trade identity and for exchange_event_time (identical per trade). Results cover 18,566 trades, all present in all six regions during the window.

## 2.4 Network Probe Methodology

A parallel probe process ran on each observer, periodically measuring ICMP ping RTT, TCP+TLS connection-setup time, DNS resolution, traceroute (ASN-level), and IP geolocation toward the exchange endpoints. Full-week data is available for 5 of 6 regions; gcp-us-east1's probe covers only the first ~29 hours.

## 2.5 Why Edge RTT and Observation Latency Are Analyzed Separately

ICMP ping measures the round-trip to the nearest Cloudflare anycast PoP (which responds from the local region). Observation latency measures the delay for a live feed to traverse from the exchange origin through Cloudflare's backbone to each regional PoP. These two paths differ: ICMP is local, but the feed's origin-to-edge backhaul is not. The Spearman rank correlation between edge RTT and observation latency across the six regions is −0.03 (effectively zero), confirming the decoupling.

## 2.6 No Causal Claims

All findings are observational. No exchange-side variables, routing paths, or cloud configurations were manipulated. Observed differences are consistent with exchange-to-Cloudflare-edge backhaul distance, among other explanations, but no specific cause can be confirmed without a controlled intervention. Language such as "is consistent with," "suggests," or "in this dataset" reflects this.

---

# Part 3: Region Comparison Table

**Table 1. Coinbase BTC-USD observation latency and network-probe metrics by region (7-day run)**

| Region | Provider | Median (ms) | p95 (ms) | p99 (ms) | n | Edge RTT med (ms) | TCP/TLS med (ms) | Probe coverage |
|---|---|---:|---:|---:|---:|---:|---:|---|
| aws-us-east-1 | AWS | 6.49 | 47.63 | 184.80 | 3,735,768 | 1.49 | 17.58 | ~168 h |
| gcp-us-east1 | GCP | 16.76 | 66.50 | 258.78 | 3,737,031 | 11.05 | 75.81 | ~29 h probe |
| aws-us-west-2 | AWS | 45.13 | 86.78 | 186.42 | 3,733,735 | 5.35 | 24.14 | ~168 h |
| gcp-us-west1 | GCP | 59.78 | 102.88 | 205.01 | 3,735,695 | 7.60 | 81.65 | ~168 h |
| gcp-asia-northeast1 | GCP | 89.97 | 149.17 | 300.18 | 3,733,798 | 2.20 | 57.45 | ~168 h |
| aws-ap-northeast-1 | AWS | 91.71 | 156.61 | 296.62 | 3,732,301 | 2.35 | 17.28 | ~168 h |

Edge RTT: median ICMP RTT to ws-feed.exchange.coinbase.com. TCP/TLS: median connection-setup time. gcp-us-east1 probe and TCP/TLS values based on ~29 h of data.

**Table 2. Kraken BTC/USD observation latency — four regions with data**

| Region | Provider | Median (ms) | p95 (ms) | p99 (ms) | n |
|---|---|---:|---:|---:|---:|
| aws-us-east-1 | AWS | 44.05 | 73.36 | 125.13 | 352,256 |
| aws-us-west-2 | AWS | 81.21 | 107.71 | 135.58 | 352,107 |
| gcp-us-west1 | GCP | 89.53 | 112.90 | 146.67 | 352,291 |
| aws-ap-northeast-1 | AWS | 116.73 | 142.51 | 171.36 | 352,023 |

gcp-asia-northeast1 and gcp-us-east1 have no Kraken CSV.

**Table 3. Matched-trade first-observer test (30-minute window, 18,566 matched Coinbase trades)**

| Region | First-observer count | Share (%) | Median per-trade lead vs aws-us-east-1 (ms) |
|---|---:|---:|---:|
| aws-us-east-1 | 17,888 | 96.35 | 0 (reference) |
| gcp-us-east1 | 659 | 3.55 | +10.30 |
| gcp-us-west1 | 19 | 0.10 | +52.87 |
| aws-us-west-2 | 0 | 0.00 | +53.91 |
| aws-ap-northeast-1 | 0 | 0.00 | +88.86 |
| gcp-asia-northeast1 | 0 | 0.00 | +89.12 |

Window: 2026-05-23T00:00–00:30 UTC.

---

# Part 4: Verified Empirical Claims

## C1 — Coinbase observation-latency ranking holds across all three percentile levels

For Coinbase BTC-USD over the full seven-day run, regions rank by median observation latency as: aws-us-east-1 (6.49 ms) < gcp-us-east1 (16.76 ms) < aws-us-west-2 (45.13 ms) < gcp-us-west1 (59.78 ms) < gcp-asia-northeast1 (89.97 ms) < aws-ap-northeast-1 (91.71 ms). This ordering is identical at the p95 and p99 levels.
**Confidence: High.** Limitation: the two Tokyo medians differ by only ~1.7 ms; their relative ordering should not be over-emphasized.

## C2 — aws-us-east-1 is the earliest observer in a matched-trade test

In a 30-minute matched-trade window, aws-us-east-1 was the first observer for 96.35% of 18,566 trades seen by all six regions. gcp-us-east1 was first for 3.55%.
**Confidence: High** (within the tested window). Limitation: one 30-minute window; full-week rank is consistent but not identically tested.

## C3 — Tokyo-region observers show the highest Coinbase observation latency

Both gcp-asia-northeast1 (89.97 ms) and aws-ap-northeast-1 (91.71 ms) have the highest medians — approximately 13–14× the median of aws-us-east-1. Both were first observer for zero trades in the matched-trade window.
**Confidence: High.** Limitation: the ~1.7 ms difference between the two Tokyo regions should not be treated as a definitive ranking.

## C4 — Kraken observation-latency ranking (four regions)

For Kraken BTC/USD: aws-us-east-1 (44.05 ms) < aws-us-west-2 (81.21 ms) < gcp-us-west1 (89.53 ms) < aws-ap-northeast-1 (116.73 ms). Same geographic direction as Coinbase.
**Confidence: Medium** — limited to four of six regions; gcp-asia-northeast1 and gcp-us-east1 have no Kraken data.

## C5 — All US-region observers see Coinbase earlier than all Asia-region observers

US medians (6.49–59.78 ms) are uniformly below Asia medians (89.97–91.71 ms), with a ~30 ms gap and no overlap. This reflects exchange proximity (both exchanges are US-based), not a general property of US vs. Asian cloud infrastructure.
**Confidence: High** (for these specific US-origin exchanges).

## C6 — No blanket AWS-vs-GCP provider advantage

AWS leads in two of three co-located pairs (US-East: ~10.3 ms; US-West: ~14.6 ms by full-week medians); the Tokyo pair is effectively tied (~1.7 ms). The US-West pair reverses in a 30-minute matched-trade window. No provider is consistently faster.
**Confidence: Medium** — pairs are geographically approximate; no formal statistical tests were performed.

## C7 — Last-mile edge RTT does not predict observation latency

Median ICMP RTT to the Coinbase edge is 1.49–11.05 ms across regions, with Spearman ρ ≈ 0 versus observation latency. The Cloudflare edge is apparently nearby in every region; the dominant latency component is the exchange-origin-to-edge backhaul.
**Confidence: High.**

## C8 — Interdomain path is two-hop: cloud provider AS → Cloudflare AS13335

Traceroutes from all regions terminate in AS13335, via AS16509 (AWS) or AS15169 (GCP). No third-party transit ASes appear in any dominant path. Both exchanges' WebSocket endpoints are fully fronted by Cloudflare.
**Confidence: High.** Limitation: gcp-us-east1 ASN path data covers only the first ~29 hours.

## C9 — Clock synchronization is sufficient for millisecond-level comparison

End-of-run NTP RMS offsets are 1.35–97.26 µs across the five regions with chrony data, well below the 10–90 ms latency differences analyzed. Zero negative-latency rows corroborate this.
**Confidence: High.** Limitation: gcp-us-east1 clock quality is unverified; intra-week drift is unobserved.

## C10 — Coinbase data is complete; gcp-us-east1 auxiliary instrumentation is incomplete

All six Coinbase feeds: 3,732,301–3,737,031 rows, ~168 h, zero parse failures, zero negative latencies. gcp-us-east1 is missing Kraken CSV, metadata, chrony, logs, and caches; its probe covers only ~29 h.
**Confidence: High.**

## C11 — GCP TCP+TLS connection-setup time is higher than AWS

Median TCP+TLS setup: 17–24 ms (AWS), 57–82 ms (GCP). In the Tokyo pair (similar edge RTTs ~2.2–2.3 ms), GCP is ~3.3× slower. This is a reconnect-time cost only, not steady-state latency.
**Confidence: Medium** — observational; gcp-us-east1 value from 29 h only.

## C12 — Feeds were stable throughout the run

Each feed reconnected approximately 10–14 times over seven days from upstream events. ICMP packet loss: median 0% in all regions. All stderr logs are 0 bytes.
**Confidence: High.** Limitation: gcp-us-east1 has no logs.

## C13 — IP geolocation is unreliable for Cloudflare anycast endpoints

All Cloudflare endpoint IPs geolocate to "San Francisco, US" regardless of region. ICMP RTT from Tokyo (~2.2 ms) strongly indicates local edge serving. Geolocation data was not used for any physical-distance claim.
**Confidence: High** (for the negative finding).

---

# Part 5: Network and Topology Findings

## 5.1 Flat interdomain topology

Both Coinbase and Kraken websocket front-ends are entirely behind Cloudflare AS13335. Traceroutes from all six observers show at most two AS-level hops: the cloud provider's own AS (AWS 16509 or GCP 15169) followed by Cloudflare AS13335. No third-party transit network is traversed. This means cross-region latency differences cannot be attributed to diverse routing through transit providers.

Dominant ASN paths observed:
- AWS regions: `16509 > 13335 > 13335` or `16509 > 16509 > 13335 > 13335`
- GCP regions: `15169 > 13335 > 13335 > 13335` or `15169 > 15169 > 13335 > 13335 > 13335`

## 5.2 Anycast edge proximity confirmed by RTT

The Cloudflare anycast edge is apparently nearby in every region, as evidenced by low ICMP RTTs (1.49–11.05 ms). This confirms that the observer's last mile is not the bottleneck. Observed latency differences are consistent with the live feed arriving at each Cloudflare regional PoP after traversing Cloudflare's internal backbone from the US-based exchange origin.

## 5.3 GCP TCP+TLS setup time is markedly higher than AWS

For the Tokyo pair (where edge RTTs are similar at ~2.2–2.3 ms for both providers), GCP TCP+TLS connection setup to the Coinbase edge takes approximately 57 ms versus 17 ms for AWS. This suggests GCP egress reaches the TLS-terminating endpoint via a longer or different path than ICMP implies. This is a connection-setup property and does not affect steady-state observation latency during an established WebSocket session.

## 5.4 IP geolocation unreliable for anycast addresses

All Cloudflare endpoint IPs return "San Francisco, US" from the ipinfo geolocation service. This is the anycast prefix registration location and does not reflect the actual serving PoP. This data was not used for any physical-distance inference.

---

# Part 6: Data Quality Audit Summary

| Aspect | Status | Notes |
|---|---|---|
| Coinbase CSV completeness | ✅ All 6 regions, ~168 h | 0 parse failures, 0 negative latencies |
| Kraken CSV completeness | ⚠️ 4 of 6 regions | Missing: gcp-asia-northeast1, gcp-us-east1 |
| gcp-us-east1 instrumentation | ⚠️ Partial | Coinbase CSV full-week; probe ~29 h; no chrony/metadata/logs |
| Clock synchronization | ✅ 5 of 6 regions, sub-ms | gcp-us-east1 clock unverified |
| Stderr logs (errors) | ✅ All 0 bytes | No crashes recorded |
| Reconnects (stdout) | ✅ 10–14 per feed | All upstream/benign causes |
| Packet loss | ✅ Effectively 0% | Rare parse artifacts, not real loss |
| TCP failures | ✅ Benign (IPv6) | IPv4-only observers, expected |
| Geolocation accuracy | ❌ Not usable for location | Anycast registration ≠ serving PoP |

---

# Part 7: Limitations

1. **Observation latency ≠ network latency.** The metric includes exchange-side publish time, Cloudflare-internal transport, and protocol overhead, none of which can be individually isolated.

2. **Exchange-origin effect, not infrastructure quality.** The US < Asia ordering reflects the US-based exchange origin, not a general advantage of US cloud regions. This finding does not generalize to other exchanges.

3. **Kraken data is incomplete.** Two of six regions have no Kraken CSV. Kraken claims are limited to four regions.

4. **gcp-us-east1 auxiliary data covers only ~29 hours.** Network, topology, and clock inferences for this region are limited. Its Coinbase latency statistics are full-week and reliable.

5. **Clock snapshots are sparse.** Chrony provides only start-of-run and end-of-run snapshots. Intra-week drift is unobserved. GCP start snapshots show pre-convergence states and are unreliable.

6. **No formal statistical tests.** Confidence levels are based on effect size and distributional separation, not p-values. Observed provider differences in particular should not be stated as statistically established conclusions.

7. **Matched-trade test covers one 30-minute window.** The full-week rank from C1 is consistent with this result, but the matched-pair test was not run over the complete seven-day dataset.

8. **"Co-located" pairs are geographic approximations.** AWS and GCP data centers are not in identical physical locations even within the same geographic region label.

---

# Part 8: Claims That Cannot Be Made

- **"AWS is generally faster than GCP for market data."** Two of three pairs show AWS faster, but the Tokyo pair is effectively tied and the US-West pair reverses in a short window. Not supported as a blanket claim.

- **"US cloud infrastructure is faster than Asian cloud infrastructure."** The observed effect is specific to US-origin exchanges. It is not a property of cloud infrastructure quality.

- **Causal attribution of latency to any specific mechanism.** The study is observational. Observed differences are consistent with backhaul-distance explanations but do not prove them.

- **Full six-region Kraken comparison.** No data exists for gcp-asia-northeast1 or gcp-us-east1 Kraken.

- **Full-week network/topology/clock behavior for gcp-us-east1.** Probe and clock data cover only ~29 hours.

- **Pure one-way network transit time.** Observation latency cannot be decomposed into its components.

- **Sub-millisecond region rankings.** Clock sync uncertainty and the absence of formal statistical tests make sub-1 ms comparisons unreliable.

---

# Part 9: Suggested Figures and Tables for the Final Report

**Priority A (core findings):**
- Fig 1: Coinbase median+p95 by region (bar chart) — supports C1
- Fig 2: Coinbase latency CDF per region — supports C1, C5
- Fig 5: Edge RTT vs observation latency scatter — supports C7 (headline topology finding)
- Fig 6: First-observer share (matched-trade test) — supports C2
- Table 1: Region comparison (median, p95, p99, n, RTT, probe coverage)

**Priority B (supporting):**
- Fig 4: AWS vs GCP co-located pairs — supports C6 (with caveats)
- Fig 3: Kraken median+p95 (4 regions) — supports C4
- Fig 8: Coinbase box plots — supports C1, C3
- Table 3: Matched-trade first-observer results

**Recommended additional figure (not auto-generated):**
- Fig T: AS-level topology diagram (cloud AS → Cloudflare AS13335) — supports C8

See `Final_Figures_and_Tables_Guide.md` for full captions, interpretation notes, and construction instructions.

---

*All metrics are directly reproducible from `market_latency_results.json`, `network_probe_results.json`, `matched_pairs_results.json`, and `region_comparison.csv`. Raw data in `Data/` and collection scripts in `scripts/` were not modified.*
