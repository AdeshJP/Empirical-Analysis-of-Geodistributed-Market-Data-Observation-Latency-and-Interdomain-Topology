# Final Executive Summary
## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

**Run identifier:** `final-week-20260522-164156`
**Symbol observed:** BTC-USD (Coinbase Advanced Trade) / BTC/USD (Kraken)
**Observation window:** 2026-05-22 23:46 UTC – 2026-05-29 23:52 UTC (~168 hours / 7 days)
**Observers:** 6 cloud instances — AWS: ap-northeast-1 (Tokyo), us-east-1 (N. Virginia), us-west-2 (Oregon); GCP: asia-northeast1 (Tokyo), us-east1 (South Carolina), us-west1 (Oregon)

---

## Metric Definition

**Observation latency** = `arrival_time_unix_ns − exchange_event_time` (milliseconds).
This measures how long after the exchange's own stated event timestamp the observer's process received the message. Because `exchange_event_time` is assigned by the exchange and is identical for a given `trade_id` regardless of which observer receives it, per-region distributions are directly comparable, subject to clock synchronization (audited separately; see §4).

All percentiles (median, p95, p99) are computed over every row in the full-week CSV, not from samples.

---

## Key Findings

### 1. Observation latency is governed by proximity to the exchange origin, not by local network conditions

Coinbase median observation latency ranges from **6.49 ms** (aws-us-east-1) to **91.71 ms** (aws-ap-northeast-1) — approximately 14× — and increases monotonically from US-East through US-West to Asia. Yet the ICMP round-trip time from each observer to the serving Cloudflare edge is small in every region (1.49–11.05 ms) and is essentially uncorrelated with observation latency (Spearman ρ ≈ 0). The dominant latency component is the path from the exchange origin to each regional Cloudflare edge, not the observer's last-mile hop. This finding is consistent with both exchanges' websocket endpoints sitting entirely behind Cloudflare's anycast infrastructure (AS13335).

### 2. aws-us-east-1 observes Coinbase trades earliest

In a matched-trade test over one 30-minute window (2026-05-23T00:00–00:30 UTC), all 6 regions captured the identical set of 18,566 Coinbase trades. aws-us-east-1 was the first observer for 96.35% of those trades. gcp-us-east1 was first for 3.55%. All other regions were first for fewer than 0.11% of trades combined, and both Tokyo-region observers were never first in this window. aws-us-east-1 led the Tokyo regions by a median of approximately 89 ms per trade. This result is consistent with the full-week median ranking (Claim C1).

### 3. US-region observers consistently see Coinbase earlier than Asia-region observers

All four US-region observers (6.49–59.78 ms) have lower median Coinbase observation latency than both Asia-region observers (89.97, 91.71 ms), with a ~30 ms clean separation and no overlap. This is consistent with the exchanges being US-based; it is not a statement about US versus Asian cloud infrastructure quality. The finding would be expected to invert for an exchange hosted in Asia.

### 4. The interdomain path is flat and Cloudflare-centric

Traceroutes from all six regions terminate exclusively in Cloudflare AS13335, with paths of the form AWS AS16509 → Cloudflare AS13335 or GCP AS15169 → Cloudflare AS13335. No third-party transit ASes appear. Both Coinbase and Kraken websocket front-ends are fully fronted by Cloudflare. Cross-region latency differences therefore arise within Cloudflare's anycast/backbone delivery from the exchange origin to each regional edge, not from diverse third-party routing paths.

### 5. No blanket AWS-vs-GCP provider advantage is supported

Comparing approximately co-located AWS/GCP pairs: AWS leads in two of three pairs (US-East by ~10.3 ms, US-West by ~14.6 ms), while the Tokyo pair is effectively tied (~1.7 ms difference, GCP marginally faster). The US-West pair reverses in a 30-minute matched-trade window. No formal statistical tests were performed. The dataset does not support a general claim that one provider observes market data earlier than the other.

### 6. Data quality is high for the core Coinbase analysis

All six Coinbase feeds are complete: row counts range 3,732,301–3,737,031 (within 0.2% of each other), every feed spans approximately 168 hours, and there are zero parse failures and zero negative-latency rows across all files. End-of-run clock synchronization is sub-millisecond on the five regions with chrony data (1.35–97.26 µs RMS offset), confirming that millisecond-scale cross-region differences are not clock artifacts.

---

## Region Ranking — Coinbase Observation Latency (Full Week)

| Rank | Region | Provider | Median (ms) | p95 (ms) | p99 (ms) | Row count |
|---|---|---|---:|---:|---:|---:|
| 1 (earliest) | aws-us-east-1 | AWS | 6.49 | 47.63 | 184.80 | 3,735,768 |
| 2 | gcp-us-east1 | GCP | 16.76 | 66.50 | 258.78 | 3,737,031 |
| 3 | aws-us-west-2 | AWS | 45.13 | 86.78 | 186.42 | 3,733,735 |
| 4 | gcp-us-west1 | GCP | 59.78 | 102.88 | 205.01 | 3,735,695 |
| 5 | gcp-asia-northeast1 | GCP | 89.97 | 149.17 | 300.18 | 3,733,798 |
| 6 (slowest) | aws-ap-northeast-1 | AWS | 91.71 | 156.61 | 296.62 | 3,732,301 |

Note: The two Tokyo-region medians differ by only ~1.7 ms; their relative rank should not be over-emphasized.

**Kraken — 4 regions with data** (gcp-asia-northeast1 and gcp-us-east1 have no Kraken CSV):

| Region | Provider | Median (ms) | p95 (ms) | Row count |
|---|---|---:|---:|---:|
| aws-us-east-1 | AWS | 44.05 | 73.36 | 352,256 |
| aws-us-west-2 | AWS | 81.21 | 107.71 | 352,107 |
| gcp-us-west1 | GCP | 89.53 | 112.90 | 352,291 |
| aws-ap-northeast-1 | AWS | 116.73 | 142.51 | 352,023 |

---

## Confidence Summary

| Finding | Confidence | Key Caveat |
|---|---|---|
| Coinbase region ranking (C1) | High | Relative rank of two Tokyo regions (~1.7 ms apart) is borderline |
| aws-us-east-1 earliest observer (C2) | High | Tested in one 30-min window only |
| US regions earlier than Asia regions (C5) | High | Specific to US-origin exchanges |
| Edge RTT does not predict obs. latency (C7) | High | Mechanism is inferred, not directly measured |
| Flat AS path to Cloudflare (C8) | High | Middle hops inside cloud fabric are partially opaque |
| Clock sync sufficient for ms-level comparison (C9) | High | gcp-us-east1 clock quality unverified |
| Kraken ranking (C4) | Medium | Only 4 of 6 regions |
| AWS vs GCP comparison (C6) | Medium | Not robustly separated in all pairs; no statistical tests |
| GCP TCP+TLS setup slower than AWS (C11) | Medium | Connection-setup only; gcp-us-east1 based on 29 h |

---

## Key Limitations

1. **Observation latency is not pure network transit.** It includes exchange-side publish time, serialization, and any internal exchange queuing. The network portion cannot be isolated from this measure.

2. **Exchange origin matters more than region.** Both exchanges are US-based. The US < Asia ordering is expected to invert for Asia-origin exchanges. This is an observation about exchange proximity, not about cloud infrastructure quality.

3. **Kraken data is incomplete.** Kraken CSVs are present for 4 of 6 regions. gcp-asia-northeast1 and gcp-us-east1 have no Kraken data, precluding full 6-region Kraken comparisons.

4. **gcp-us-east1 auxiliary data covers only ~29 hours.** Its Coinbase market data is full-week and reliable. However, its `network_probe.jsonl`, metadata, chrony, and stdout logs cover only the first ~29 hours. Network and clock inferences for gcp-us-east1 are therefore limited.

5. **Clock sync is based on two snapshots.** Chrony data exists only at the start and end of the run. Intra-week drift is unobserved. The end-of-run snapshot is the relevant one; start snapshots show pre-convergence artifacts on GCP nodes.

6. **No formal statistical tests.** Confidence levels are based on effect size and distributional separation, not p-values. "AWS leads in 2 of 3 pairs" is a descriptive observation, not a statistically tested conclusion.

7. **"Co-located" pairs are geographic approximations.** aws-us-east-1 (N. Virginia) and gcp-us-east1 (South Carolina) are different physical locations; aws-us-west-2 (Oregon) and gcp-us-west1 (Oregon) are in the same state but different data centers.

---

*All metrics are reproducible from `market_latency_results.json`, `network_probe_results.json`, `matched_pairs_results.json`, and `region_comparison.csv` in this analysis folder. Raw data in `Data/` and collection scripts in `scripts/` were not modified.*
