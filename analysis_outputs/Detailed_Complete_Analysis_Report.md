# Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

## Detailed Empirical Analysis Report

**Dataset:** End-of-Day Geodistributed Market Data Observation Study
**Run identifier:** `final-week-20260522-164156`
**Data collection window:** 2026-05-22 23:45 UTC – 2026-05-29 23:52 UTC (~168 hours / 7 days)
**Date generated:** 2026-06-02
**Exchanges monitored:** Coinbase Advanced Trade (BTC-USD), Kraken (BTC/USD, where available)
**Observer count:** 6 cloud instances (3 AWS, 3 GCP)

> **Note on wording:** In accordance with the reverification audit (`reverification_audit.md`), this report uses cautious, evidence-based language throughout. Phrases such as "is consistent with," "we observe," "in this dataset," and "the evidence suggests" are used deliberately. Causal claims are explicitly avoided. All numerical values are traceable to `market_latency_results.json`, `network_probe_results.json`, `matched_pairs_results.json`, and `region_comparison.csv` inside `./analysis_outputs/`.

---

## 1. Executive Summary

This study measures *observation latency* — the elapsed time between an exchange's stated event timestamp and a geographically distributed cloud observer's receipt of the corresponding WebSocket message — across six cloud instances deployed simultaneously in Tokyo, US-East, and US-West on both AWS and GCP over a continuous seven-day window. The primary instrument is the per-row difference `arrival_time_unix_ns − exchange_event_time` computed over the complete Coinbase and (where available) Kraken market-data CSV files.

The headline finding is a strong geographic pattern: in this dataset, Coinbase observation latency increases monotonically from US-East (aws-us-east-1, median 6.49 ms) through US-West (aws-us-west-2 45.13 ms, gcp-us-west1 59.78 ms) to Asia (gcp-asia-northeast1 89.97 ms, aws-ap-northeast-1 91.71 ms) — a spread of approximately 14× from fastest to slowest. A matched-trade test confirms that aws-us-east-1 was the first-arriving observer for 96.35% of 18,566 identical trades in a 30-minute window, leading Tokyo-region observers by a median of approximately 89 ms per trade.

A key structural finding is that this latency pattern is *not* explained by the observer's local network: ICMP round-trip time from each observer to the Cloudflare edge serving the exchanges is small in every region (1.49–11.05 ms) and is effectively uncorrelated with observation latency (Spearman ρ ≈ −0.03). Traceroute evidence establishes that both exchanges' websocket endpoints sit entirely behind Cloudflare (AS13335), with no third-party transit between the observer's cloud AS and Cloudflare. The dominant latency component is consistent with the feed's delivery path from the US-based exchange origin to each Cloudflare regional edge — the "backhaul" leg — rather than the observer's last mile.

The dataset does not support a blanket claim that AWS outperforms GCP or that US cloud infrastructure is inherently superior to Asian infrastructure. Results are specific to US-origin exchanges and to the collection window studied.

**Main limitations:** Observation latency is not pure network transit time (it includes exchange-side publish time); Kraken data is absent for two of six regions; gcp-us-east1's auxiliary instrumentation covers only ~29 hours; no formal statistical tests were performed; and matched-trade testing was performed over one 30-minute window only.

---

## 2. Study Objective

### 2.1 What the Experiment Measures

Financial exchanges publish market events — such as trade executions — via WebSocket feeds. Observers at different geographic locations receive those events with different delays. The quantity of interest, *observation latency*, is defined as:

```
observation_latency_ms = (arrival_time_unix_ns − exchange_event_time_ns) / 1,000,000
```

where `exchange_event_time` is the timestamp embedded in the exchange's own message payload, and `arrival_time_unix_ns` is the local Unix timestamp recorded by the observer's process at the moment of receipt.

This metric captures the total end-to-end delay from the exchange's stated event time to the observer's application-layer receipt of the corresponding message. It encompasses exchange-side processing and publication time, any fronting network infrastructure, internet transit, and the observer's network stack. These individual components cannot be isolated from each other using this dataset alone.

### 2.2 Why Geodistributed Observation Latency Matters

In electronic financial markets, information advantage is time-sensitive. An observer who receives a market event earlier has, in principle, a temporal advantage over observers who receive the same event later. Understanding *which* geographic vantage points systematically observe events earlier, and *why*, is relevant to both market microstructure research and the design of trading infrastructure. Empirical measurement across simultaneously deployed observers avoids reliance on theoretical network models and captures real conditions including exchange-side behaviour, cloud provider routing, and any fronting CDN infrastructure.

### 2.3 Research Questions

This study addresses the following empirical questions:

1. How does Coinbase BTC-USD observation latency vary across six geographically distributed cloud observers over a seven-day continuous window?
2. Is the same geographic ordering observed for Kraken BTC/USD (where data is available)?
3. Does the observer's local network round-trip time to the exchange endpoint predict its observation latency?
4. What is the interdomain routing topology from each observer to the exchange endpoints?
5. How robust are these measurements — in terms of data completeness, clock synchronization, and feed stability?

---

## 3. Dataset Overview

### 3.1 Collection Infrastructure

Six cloud virtual machine instances were deployed simultaneously and ran identical collector software for approximately seven days. The run was identified by the label `final-week-20260522-164156`. Each instance independently established WebSocket connections to the exchange endpoints and recorded each received message with a nanosecond-resolution arrival timestamp.

### 3.2 Observer Regions

| Region label | Cloud provider | Geographic location | Cloud region identifier |
|---|---|---|---|
| aws-ap-northeast-1 | AWS | Tokyo, Japan | ap-northeast-1 (AZ: ap-northeast-1c) |
| aws-us-east-1 | AWS | N. Virginia, USA | us-east-1 (AZ: us-east-1a) |
| aws-us-west-2 | AWS | Oregon, USA | us-west-2 (AZ: us-west-2a) |
| gcp-asia-northeast1 | GCP | Tokyo, Japan | asia-northeast1 (AZ: asia-northeast1-b) |
| gcp-us-east1 | GCP | South Carolina, USA | us-east1 (AZ: us-east1-b) |
| gcp-us-west1 | GCP | Oregon, USA | us-west1 (AZ: us-west1-b) |

Note: "Co-located" AWS/GCP pairs share the same geographic region label but occupy different physical data centres. aws-us-east-1 (N. Virginia, ~38.9°N) and gcp-us-east1 (South Carolina, ~33.4°N) are approximately 600 km apart. This geographic inexactness is a limitation for any provider-level comparison.

### 3.3 Exchanges and Symbols

| Exchange | Symbol | WebSocket endpoint |
|---|---|---|
| Coinbase Advanced Trade | BTC-USD | wss://ws-feed.exchange.coinbase.com (matches channel) |
| Kraken | BTC/USD | wss://ws.kraken.com (trade channel) |

### 3.4 File Types Collected Per Observer

Each observer produced the following files (subject to completeness, detailed in §10):

| File | Description |
|---|---|
| `coinbase_marketdata.csv` | One row per WebSocket message: observer metadata, event time, arrival time, trade ID, peer IP, payload hash, price |
| `kraken_marketdata.csv` | Same schema as Coinbase CSV |
| `network_probe.jsonl` | Periodic network probe records: ICMP ping, TCP+TLS connect, DNS, traceroute, ASN lookup, IP geolocation |
| `metadata.json` | Observer configuration: region, instance ID, start time, duration, exchanges, symbol |
| `chrony_tracking.txt` | Two NTP synchronisation snapshots: one at run start, one at run end |
| `coinbase_marketdata_stdout.log` | Collector standard output: reconnect notices |
| `coinbase_marketdata_stderr.log` | Collector standard error: errors (all 0 bytes in this run) |
| `kraken_marketdata_stdout.log` | Same as above for Kraken |
| `kraken_marketdata_stderr.log` | Same as above for Kraken |
| `network_probe.asn_cache.json` | Cached ASN lookups for observed IPs |
| `network_probe.geolocation_cache.json` | Cached IP geolocation results |

### 3.5 Region and File Coverage Table

| Region | Coinbase CSV | Kraken CSV | probe.jsonl | metadata | chrony | stdout logs | ASN/geo cache |
|---|---|---|---|---|---|---|---|
| aws-ap-northeast-1 | ✓ 3,732,301 rows | ✓ 352,023 rows | ✓ ~168 h | ✓ | ✓ | ✓ | ✓ |
| aws-us-east-1 | ✓ 3,735,768 rows | ✓ 352,256 rows | ✓ ~168 h | ✓ | ✓ | ✓ | ✓ |
| aws-us-west-2 | ✓ 3,733,735 rows | ✓ 352,107 rows | ✓ ~168 h | ✓ | ✓ | ✓ | ✓ |
| gcp-asia-northeast1 | ✓ 3,733,798 rows | ✗ Missing | ✓ ~168 h | ✓ | ✓ | ✓ (no Kraken CSV) | ✓ |
| gcp-us-east1 | ✓ 3,737,031 rows | ✗ Missing | ⚠ ~29 h only | ✗ Missing | ✗ Missing | ✗ Missing | ✗ Missing |
| gcp-us-west1 | ✓ 3,735,695 rows | ✓ 352,291 rows | ✓ ~168 h | ✓ | ✓ | ✓ | ✓ |

**Key data gaps:**
- Kraken CSV is missing for gcp-asia-northeast1 and gcp-us-east1. All Kraken comparisons are limited to four of six regions.
- gcp-us-east1 is substantially under-instrumented for auxiliary data. Its Coinbase market-data CSV is complete and reliable; all other files are either absent or cover only the first ~29 hours of the run. Clock quality for gcp-us-east1 cannot be verified.

---

## 4. Methodology

### 4.1 Observation Latency: Definition and Scope

The primary metric is:

```
observation_latency_ms = (arrival_time_unix_ns − exchange_event_time_ns) / 1,000,000
```

`arrival_time_unix_ns` is recorded by the collector process at the moment a WebSocket message is received, using the observer's system clock (nanosecond resolution). `exchange_event_time` is the UTC timestamp field in the exchange's own message payload, converted to nanoseconds.

**Why this is not pure network transit time.** Observation latency is an end-to-end measure that includes:

- Exchange-side processing: time from the trade occurring internally to the message being placed on the outbound WebSocket queue
- Exchange-side publication delay: time to serialise and transmit the WebSocket frame
- Any internal buffering within Cloudflare's network between the exchange's origin server and the regional edge
- Network transit from the Cloudflare regional edge to the observer
- TLS decryption and application-layer WebSocket parsing at the observer

None of these components can be individually separated from the total using the available data. The metric is appropriate for comparing *which observer receives events earlier*, but not for attributing the delay to any specific segment of the path.

### 4.2 Why Cross-Region Comparison Is Valid

The key enabling property is that `exchange_event_time` is set by the exchange and is identical for a given `trade_id` regardless of which observer receives it. Therefore, if the same trade is received by two observers at times T₁ and T₂ on their respective clocks, the difference T₂ − T₁ equals the difference in observation latency, provided the clocks agree. Clock synchronisation is audited separately (§4.6) and confirmed to be sub-millisecond on all nodes with chrony data.

### 4.3 Summary Statistics and Robust Measures

For each region and exchange, the following statistics are computed over the complete population of rows (not samples):

- **Count (n):** Total number of rows, used to verify data completeness
- **Median:** The 50th percentile; preferred over the mean because it is insensitive to rare extreme values (e.g., reconnect-window observations)
- **p95:** The 95th percentile; characterises typical high-latency episodes
- **p99:** The 99th percentile; sensitive to the tail of the distribution
- **Max:** The single largest value; often dominated by reconnect windows and should not be interpreted as typical
- **Mean and standard deviation:** Reported but not used as primary summary statistics, as they are heavily influenced by extreme right-tail values

The median is the primary comparison metric throughout this report.

### 4.4 Matched-Trade Cross-Region Alignment

To construct a direct paired comparison, a 30-minute window (2026-05-23T00:00–00:30 UTC) was analysed as follows:

1. For each region, extract all rows with `exchange_event_time` falling within the window.
2. For each `trade_id`, record the minimum `arrival_time_unix_ns` at each observer.
3. Take the intersection of `trade_id` values present in all six regions simultaneously.
4. For each matched trade, identify the region with the earliest arrival time as the "first observer."
5. Count first-observer occurrences per region and compute per-trade lead times.

This design eliminates confounding from differing trade sets: because all 18,566 matched trades appear in all six regions, the comparison is a true within-trade paired test. The window was chosen as the first half-hour of the run, during which all observers (including gcp-us-east1, which started at 23:45Z the night before) were active.

**Scope limitation:** This matched-trade test covers one 30-minute window. The full-week medians in §6 are consistent with the matched-window results, but the matched-pair design was not applied to the complete seven-day dataset.

### 4.5 Network Probe Methodology

A parallel network-probe process ran concurrently on each observer, executing periodic measurements toward the exchange endpoints. The following record types are available in `network_probe.jsonl`:

| Record type | Measurement |
|---|---|
| `ping` | ICMP echo: min/avg/max/mdev RTT, packet loss |
| `tcp_connect_ip` | TCP+TLS connection-setup time to each resolved IP |
| `tcp_connect_hostname` | TCP+TLS connection-setup time via hostname (DNS-resolved) |
| `dns` | DNS resolution results for the endpoint |
| `traceroute` | AS-level hop sequence to the endpoint |
| `origin_asn` | ASN registration of each resolved endpoint IP |
| `endpoint_geolocation` | IP geolocation from the ipinfo provider |

Full-week probe data (~514,000 records each) is available for five of six regions. gcp-us-east1's probe covers only the first ~29 hours (~89,000 records).

### 4.6 Clock Synchronisation

Each observer ran the `chronyd` NTP client. Two snapshots of the chrony tracking output are available per node: one captured shortly after startup and one near the end of the run. GCP nodes' start-of-run snapshots show pre-convergence states (root dispersion ~27–29 s, skew 1×10⁶ ppm) and are not meaningful; only the end-of-run snapshot is used.

End-of-run NTP RMS offsets (verified directly from `Data/*/chrony_tracking.txt`):

| Region | NTP reference (stratum) | End-of-run RMS offset |
|---|---|---|
| aws-ap-northeast-1 | AWS Time Sync 169.254.169.123 (stratum 4) | 1.35 µs |
| aws-us-east-1 | AWS Time Sync 169.254.169.123 (stratum 4) | 7.02 µs |
| aws-us-west-2 | AWS Time Sync 169.254.169.123 (stratum 4) | 3.63 µs |
| gcp-asia-northeast1 | Linode NTP server (stratum 3) | 11.06 µs |
| gcp-us-west1 | sensei.ruselabs.com (stratum 3) | 97.26 µs |
| gcp-us-east1 | No chrony file — unverifiable | — |

All five verifiable nodes achieve sub-millisecond NTP synchronisation at end-of-run. The worst-case offset is 97.26 µs (gcp-us-west1), which is negligible compared to the 10–90 ms latency differences analysed. The absence of any negative-latency rows across all nine market-data files (zero rows with arrival before exchange event time, across ~22 million total rows) provides corroborating evidence against gross clock reversal.

**Caveats:** Chrony provides only two snapshots; intra-week drift is unobserved. gcp-us-east1's clock quality cannot be assessed. Comparisons of differences smaller than ~1 ms should be treated with caution.

### 4.7 Data Quality Checks

The following automated checks were applied to each CSV file:

- **Parse failures:** Count of rows where `exchange_event_time` could not be parsed or `arrival_time_unix_ns` was non-integer. Result: 0 in all nine files.
- **Negative latencies:** Count of rows where computed observation latency < 0. Result: 0 in all nine files.
- **Duration:** Inferred from `arrival_unix_ns_min` to `arrival_unix_ns_max`. All six Coinbase files span 167.999–168.000 hours.
- **Reconnect counts:** Line counts in `*_stdout.log` files, each line corresponding to one reconnect event.
- **Stderr inspection:** All `*_stderr.log` files are 0 bytes, indicating no collector errors.

### 4.8 Why Causal Claims Are Avoided

This study is observational. Six observers were deployed simultaneously to collect data from the same exchange feeds. No experimental manipulation was performed — no routing paths were altered, no exchange-side parameters were changed, and no cloud provider configurations were modified. Observed differences between regions are consistent with multiple explanatory mechanisms (exchange-to-edge backhaul distance, Cloudflare's internal routing policy, cloud provider egress path, etc.), but no individual cause can be confirmed without a controlled intervention. This report uses language such as "is consistent with," "suggests," "we observe," and "in this dataset" to reflect the observational nature of all findings.

---

## 5. Coinbase Observation Latency Analysis

### 5.1 Full Region Comparison

The following table presents Coinbase BTC-USD observation-latency statistics for all six regions over the full seven-day run. All values are computed from the complete population of rows (not from samples). The median is the primary comparison statistic.

**Table 5.1 — Coinbase BTC-USD Observation Latency by Region (Full Week)**

| Rank | Region | Provider | n | Median (ms) | p95 (ms) | p99 (ms) | Max (ms) | Duration (h) |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 (earliest) | aws-us-east-1 | AWS | 3,735,768 | 6.489 | 47.632 | 184.797 | 24,342 | 168.00 |
| 2 | gcp-us-east1 | GCP | 3,737,031 | 16.758 | 66.498 | 258.778 | 21,440 | 168.00 |
| 3 | aws-us-west-2 | AWS | 3,733,735 | 45.130 | 86.782 | 186.422 | 12,129 | 168.00 |
| 4 | gcp-us-west1 | GCP | 3,735,695 | 59.777 | 102.881 | 205.005 | 21,499 | 168.00 |
| 5 | gcp-asia-northeast1 | GCP | 3,733,798 | 89.967 | 149.173 | 300.178 | 12,373 | 168.00 |
| 6 (slowest) | aws-ap-northeast-1 | AWS | 3,732,301 | 91.713 | 156.613 | 296.621 | 27,935 | 168.00 |

Source: `market_latency_results.json` (coinbase → latency_ms). Count spread: 3,732,301–3,737,031, a range of 0.127% from minimum — within 0.2% across all six regions.

The rank ordering is identical at the median, p95, and p99 levels simultaneously. This consistency across percentile levels indicates that the observed latency hierarchy is a distributional property, not an artefact of any particular summary statistic.

Note on maximum values: The maximum observations (12,000–27,000 ms) reflect reconnect windows — brief periods during which no WebSocket messages arrive. These extreme values do not represent typical or steady-state latency. The median and p95 are not materially affected.

### 5.2 Latency Distribution Shape

The distribution shapes differ between regions:

- **aws-us-east-1** has the tightest distribution: median 6.49 ms, IQR approximately 4.5 ms (p25: 5.33 ms, p75: 9.83 ms), and p95 at 47.6 ms. The bulk of observations are tightly clustered near the median.
- **Asia-region observers** (gcp-asia-northeast1, aws-ap-northeast-1) have wider distributions: higher medians, higher p95 and p99, and greater variability consistent with occasional longer-duration delays beyond the median baseline.
- **gcp-us-east1** is notable for a high p99 (258.78 ms) and p99.9 (3,420 ms) relative to its median (16.76 ms), suggesting occasional large outliers beyond the typical distribution. This observation is noted but not attributed to a specific cause.

### 5.3 Geographic Pattern

In this dataset, Coinbase observation latency increases monotonically from US-East through US-West to Asia:

- **US-East pair** (aws-us-east-1 6.49 ms, gcp-us-east1 16.76 ms): both below 20 ms median
- **US-West pair** (aws-us-west-2 45.13 ms, gcp-us-west1 59.78 ms): both in the 45–60 ms range
- **Asia pair** (gcp-asia-northeast1 89.97 ms, aws-ap-northeast-1 91.71 ms): both near 90 ms

The slowest US-region observer (gcp-us-west1, 59.78 ms) is approximately 30.2 ms below the fastest Asia-region observer (gcp-asia-northeast1, 89.97 ms), with no overlap between US and Asia medians. This pattern is consistent with the exchanges being US-based: observers located closer to the US exchange origin (in terms of feed delivery path) receive events earlier. This should not be generalised to a claim about US cloud infrastructure quality; the finding is specific to US-origin exchanges.

### 5.4 Matched-Trade First-Observer Analysis

**Table 5.2 — Matched-Trade First-Observer Results (30-minute window, n = 18,566 trades)**

| Region | First-observer count | Share (%) | Median per-trade lead vs aws-us-east-1 (ms) |
|---|---:|---:|---:|
| aws-us-east-1 | 17,888 | 96.35 | 0.00 (reference) |
| gcp-us-east1 | 659 | 3.55 | +10.30 |
| gcp-us-west1 | 19 | 0.10 | +52.87 |
| aws-us-west-2 | 0 | 0.00 | +53.91 |
| aws-ap-northeast-1 | 0 | 0.00 | +88.86 |
| gcp-asia-northeast1 | 0 | 0.00 | +89.12 |

Source: `matched_pairs_results.json`. Window: 2026-05-23T00:00–00:30 UTC. All 18,566 trades were present in all six regions; the comparison is a true within-trade paired test.

aws-us-east-1 was the first-arriving observer for 96.35% of matched trades. gcp-us-east1 was first for 3.55%. Neither Tokyo-region observer was first for any trade in this window. aws-us-east-1 led the Tokyo observers by a median of approximately 88.9–89.1 ms per trade.

**Limitation:** This test covers one 30-minute window at the start of the run. Full-week medians (Table 5.1) are consistent with this ordering but the matched-pair design was not applied to the complete dataset.

### 5.5 Tokyo-Region Observers

Both Asia-region observers show the highest observation latency in the dataset: gcp-asia-northeast1 at 89.97 ms and aws-ap-northeast-1 at 91.71 ms median. Their medians are approximately 13.9–14.1× the median of aws-us-east-1. Neither was the first observer for any trade in the matched-window test.

The gap between the two Tokyo-region medians is 1.746 ms. This is above the clock-sync uncertainty level (~97 µs worst case) but small relative to the broader ranking. The relative ordering of the two Tokyo regions should not be over-interpreted. No formal statistical test was performed to determine whether this 1.746 ms difference is robustly reproducible.

---

## 6. Kraken Observation Latency Analysis

### 6.1 Data Availability

Kraken BTC/USD market-data CSVs are present for four of six observer regions. The data is **absent** for:

- **gcp-asia-northeast1:** The Kraken collector ran (a stdout log is present containing reconnect notices), but no Kraken CSV was produced or retrieved. The cause is unknown.
- **gcp-us-east1:** No Kraken CSV and no Kraken stdout/stderr log. The collector may not have run, or its output was not retrieved.

Every Kraken claim in this section applies exclusively to the four regions with data. No cross-region inference is made about the missing two regions.

### 6.2 Four-Region Kraken Comparison

**Table 6.1 — Kraken BTC/USD Observation Latency by Region (Full Week)**

| Rank | Region | Provider | n | Median (ms) | p95 (ms) | p99 (ms) | Max (ms) |
|---|---|---|---:|---:|---:|---:|---:|
| 1 (earliest) | aws-us-east-1 | AWS | 352,256 | 44.045 | 73.359 | 125.128 | 4,110 |
| 2 | aws-us-west-2 | AWS | 352,107 | 81.213 | 107.707 | 135.582 | 4,133 |
| 3 | gcp-us-west1 | GCP | 352,291 | 89.529 | 112.897 | 146.669 | 8,454 |
| 4 (slowest) | aws-ap-northeast-1 | AWS | 352,023 | 116.727 | 142.514 | 171.357 | 4,195 |

Source: `market_latency_results.json` (kraken → latency_ms). Row counts are consistent across the four regions (spread within 0.1%).

### 6.3 Observations

In this dataset, the same US-East < US-West < Asia geographic ordering observed for Coinbase is also present for Kraken in the four available regions. aws-us-east-1 observes Kraken trades earliest (44.05 ms median), followed by the US-West observers (81.21 ms and 89.53 ms), and aws-ap-northeast-1 latest (116.73 ms).

Kraken absolute latencies are consistently higher than Coinbase latencies in every shared region. For example, at aws-us-east-1, Kraken median is 44.05 ms versus 6.49 ms for Coinbase. This difference may reflect different exchange-side publish delays, different Cloudflare internal routing for Kraken's origin, or differences in the `exchange_event_time` field definition between exchanges. Cross-exchange absolute comparison is not made beyond this observation.

The aws-us-west-2 vs gcp-us-west1 Kraken gap (81.21 vs 89.53 ms, difference 8.32 ms) is above clock-sync uncertainty but is noted to be a weaker basis for a provider comparison than the Coinbase data, given that the Kraken dataset covers only four regions. No GCP-Asia Kraken comparison is possible.

**Confidence:** Medium, due to the four-region limitation.

---

## 7. Cross-Cloud and Cross-Region Comparison

### 7.1 AWS vs GCP — Coinbase

Comparing approximately co-located AWS and GCP region pairs for Coinbase median observation latency:

**Table 7.1 — AWS vs GCP Co-located Pair Comparison (Coinbase Median Observation Latency)**

| Pair | AWS Region | AWS Median (ms) | GCP Region | GCP Median (ms) | Difference (ms) | Direction (full week) |
|---|---|---:|---|---:|---:|---|
| US-East | aws-us-east-1 | 6.489 | gcp-us-east1 | 16.758 | +10.27 | AWS faster |
| US-West | aws-us-west-2 | 45.130 | gcp-us-west1 | 59.777 | +14.65 | AWS faster (full week) |
| Tokyo | aws-ap-northeast-1 | 91.713 | gcp-asia-northeast1 | 89.967 | −1.75 | Effectively tied |

Source: `market_latency_results.json`.

The matched-trade window (Table 5.2) shows the US-West pair reversing: gcp-us-west1 median 59.241 ms vs aws-us-west-2 median 59.887 ms — GCP marginally faster in that window. The Tokyo pair difference (−1.746 ms) is small.

**Interpretation:** AWS appears faster than GCP in two of three pairs by full-week medians. However, the US-West pair is not robustly separated (it reverses in a short matched window), and the Tokyo pair difference is ~1.7 ms. No formal statistical tests were performed. The dataset does not support a general claim that AWS observes market data earlier than GCP, or vice versa.

An additional caveat: the "co-located" pairs are not identically located. aws-us-east-1 (N. Virginia) and gcp-us-east1 (South Carolina) are approximately 600 km apart. Part of any observed difference may reflect geographic separation rather than a provider-level routing property.

### 7.2 US vs Asia — Coinbase

In this dataset, all four US-region observers have lower Coinbase observation latency medians than both Asia-region observers, with no overlap:

- US medians: 6.49, 16.76, 45.13, 59.78 ms (maximum = 59.78 ms)
- Asia medians: 89.97, 91.71 ms (minimum = 89.97 ms)
- Separation gap: 89.97 − 59.78 = 30.19 ms

This is a clean distributional separation at the median level. It is consistent with the exchanges being US-based: observers closer to the exchange origin (in terms of feed delivery path through Cloudflare's backbone) receive events earlier.

**This finding must not be generalised.** It does not establish that US cloud infrastructure is inherently superior to Asian cloud infrastructure, nor that US locations will always observe market events earlier. Both exchanges studied here (Coinbase, Kraken) are US-based and their traffic originates from US data centres. For exchanges based in Asia, the ordering would be expected to reverse. The finding is specific to this dataset, these exchanges, and this collection window.

### 7.3 AWS vs GCP — Kraken

With Kraken data available for only four regions (three AWS, one GCP), a direct provider comparison is severely limited. The only available GCP-vs-AWS Kraken pair in the same geography is the US-West pair: aws-us-west-2 81.21 ms vs gcp-us-west1 89.53 ms (AWS faster by 8.32 ms). No GCP-Asia Kraken comparison is possible. No provider conclusion is drawn from this single-pair observation.

---

## 8. Network and Topology Analysis

### 8.1 Edge RTT Does Not Predict Observation Latency

**Table 8.1 — ICMP RTT to Coinbase Edge vs Coinbase Observation Latency**

| Region | Edge Ping RTT Median (ms) | Observation Latency Median (ms) |
|---|---:|---:|
| aws-us-east-1 | 1.485 | 6.489 |
| gcp-asia-northeast1 | 2.198 | 89.967 |
| aws-ap-northeast-1 | 2.346 | 91.713 |
| aws-us-west-2 | 5.350 | 45.130 |
| gcp-us-west1 | 7.602 | 59.777 |
| gcp-us-east1 | 11.052 | 16.758 |

Source: `network_probe_results.json` (ping_rtt_avg_ms for ws-feed.exchange.coinbase.com:443).

The ordering of regions by edge ICMP RTT is completely different from the ordering by observation latency. The Spearman rank correlation between edge RTT and observation latency across the six regions is −0.029, which is effectively zero — confirming the absence of a monotonic relationship. The two most striking examples are:

- **Tokyo observers** (gcp-asia-northeast1, aws-ap-northeast-1): edge RTTs of 2.198 ms and 2.346 ms respectively — among the lowest in the table — yet observation latencies of ~90 ms — the highest in the table.
- **gcp-us-east1**: edge RTT of 11.052 ms — the highest in the table — yet observation latency of 16.76 ms — the second lowest in the table.

ICMP packet loss to the exchange edges was 0% median in all regions. The rare non-zero mean values observed in aws-us-east-1 and gcp-us-west1 are artefacts of truncated ping stdout parsing, not real packet loss.

**Interpretation:** The Cloudflare anycast edge is apparently nearby in every region, as evidenced by the consistently low ICMP RTTs. The serving PoP responds to ICMP locally. However, the live WebSocket feed originates from the US-based exchange and must be transported by Cloudflare's internal backbone to each regional PoP before delivery. This backhaul leg — not the observer's last-mile hop to the local PoP — is consistent with being the dominant component of observation latency. This interpretation is inferred from the RTT decoupling and the flat interdomain topology (§8.2); it is not directly measured.

**Figure reference:** Figure 5 (`plots/fig5_edgeRTT_vs_obslatency.png`) visualises this decoupling as a scatter plot.

### 8.2 Interdomain Topology: Cloud AS → Cloudflare AS13335

Traceroute data from all six observers is consistent with a two-hop AS-level path to both exchange endpoints:

```
AWS observer (AS16509) → Cloudflare AS13335 → Exchange WebSocket endpoint
GCP observer (AS15169) → Cloudflare AS13335 → Exchange WebSocket endpoint
```

**Table 8.2 — Dominant Observed ASN Paths to Coinbase Endpoint**

| Region | Dominant ASN path | Occurrence count |
|---|---|---:|
| aws-ap-northeast-1 | 16509 > 13335 > 13335 | 3,500 |
| aws-us-east-1 | 16509 > 16509 > 13335 > 13335 | 6,897 |
| aws-us-west-2 | 16509 > 13335 > 13335 | 10,065 |
| gcp-asia-northeast1 | 15169 > 15169 > 13335 > 13335 > 13335 | 7,368 |
| gcp-us-west1 | 15169 > 13335 > 13335 > 13335 | 4,966 |
| gcp-us-east1 | 15169 > 15169 > 13335 > 13335 | 322 (~29 h only) |

Source: `network_probe_results.json` (asn_paths). All ASNs in the dominant paths are exclusively the cloud provider's own AS (AWS 16509 or GCP 15169) and Cloudflare AS13335. No third-party transit AS appears in any dominant path.

All Coinbase and Kraken endpoint IPs return "AS13335 Cloudflare, Inc." in origin ASN lookups. Both exchanges' WebSocket front-ends are fully fronted by Cloudflare. Cross-region observation-latency differences are therefore consistent with arising within Cloudflare's internal delivery from the exchange origin to each regional edge, not from diverse routing through multiple transit providers.

Traceroute hop counts to the Coinbase edge (median values): aws-us-east-1: 13 hops, aws-us-west-2: 9 hops, aws-ap-northeast-1: 9 hops, gcp-asia-northeast1: 5 hops, gcp-us-east1: 4 hops (29 h), gcp-us-west1: 4 hops. Note that internal cloud-provider hops appear as RFC6598 addresses with empty ASN fields, so hop counts undercount actual network depth inside the cloud provider's fabric.

**Limitation:** gcp-us-east1 topology data covers only the first ~29 hours. The observed pattern is consistent with GCP's general pattern (AS15169 → AS13335) but cannot be confirmed for the full week.

### 8.3 TCP+TLS Connection Setup Time

**Table 8.3 — Median TCP+TLS Connection-Setup Time to Coinbase Edge**

| Region | Provider | Edge RTT Median (ms) | TCP+TLS Connect Median (ms) |
|---|---|---:|---:|
| aws-ap-northeast-1 | AWS | 2.346 | 17.279 |
| aws-us-east-1 | AWS | 1.485 | 17.582 |
| aws-us-west-2 | AWS | 5.350 | 24.136 |
| gcp-asia-northeast1 | GCP | 2.198 | 57.453 |
| gcp-us-east1 | GCP | 11.052 | 75.814 (29 h only) |
| gcp-us-west1 | GCP | 7.602 | 81.654 |

Source: `network_probe_results.json` (tcp_tls_connect_ms).

AWS regions exhibit TCP+TLS setup times of 17–24 ms. GCP regions exhibit 57–82 ms. In the Tokyo pair — where ICMP edge RTTs are genuinely similar (~2.2–2.3 ms for both providers) — the GCP TCP+TLS setup time is approximately 3.3× higher than AWS (57 ms vs 17 ms). This suggests that for GCP, the TLS-terminating endpoint is reached via a longer or different path than the ICMP-responding node. For US pairs the ICMP RTTs differ substantially between providers, making the comparison less direct.

**Important context:** TCP+TLS setup time is a connection-setup cost, not a steady-state latency. Each WebSocket connection incurs this cost once per session. Market-data collectors reconnected approximately 10–14 times over the seven-day run, so this cost is paid only rarely. It does not contribute to the steady-state observation latency figures in §5 and §6.

### 8.4 IP Geolocation Is Unreliable for Cloudflare Anycast

All Cloudflare endpoint IPs for both exchanges return city = "San Francisco", country = "US" from the ipinfo geolocation provider, across all six observer regions. However, ICMP RTTs from Tokyo observers to those same IPs are approximately 2.2–2.3 ms. A round-trip from Tokyo to San Francisco would typically be 90–100 ms or more; a 2.2 ms RTT strongly indicates that the actual serving point-of-presence is in or near Tokyo, not in San Francisco. The geolocation record reflects the anycast prefix registration location, not the serving PoP. Geolocation data was not used for any physical-distance inference in this report.

---

## 9. Data Quality Audit

### 9.1 Market-Data Parse Integrity

Across all nine present market-data CSV files (6 Coinbase + 3 Kraken with data, noting gcp-asia-northeast1 and gcp-us-east1 have no Kraken):

- **Parse failures:** 0 in every file (all rows have a parseable `exchange_event_time` and integer `arrival_time_unix_ns`)
- **Negative latencies:** 0 in every file (no row has arrival before exchange event time)
- **Duration:** 167.999–168.000 hours for all six Coinbase feeds

The Coinbase row counts (3,732,301–3,737,031) differ by at most 0.127% from the minimum, consistent with minor reconnect-window gaps and not materially affecting cross-region comparison.

### 9.2 Region-by-Region Data Quality Summary

**Table 9.1 — Data Quality Summary by Region**

| Region | Coinbase rows | Parse failures | Neg. latencies | Reconnects (CB/KR) | Clock (end RMS) | Probe coverage |
|---|---:|---:|---:|---|---|---|
| aws-ap-northeast-1 | 3,732,301 | 0 | 0 | 14 / 12 | 1.35 µs | ~168 h |
| aws-us-east-1 | 3,735,768 | 0 | 0 | 14 / 13 | 7.02 µs | ~168 h |
| aws-us-west-2 | 3,733,735 | 0 | 0 | 10 / 13 | 3.63 µs | ~168 h |
| gcp-asia-northeast1 | 3,733,798 | 0 | 0 | 13 / 12† | 11.06 µs | ~168 h |
| gcp-us-east1 | 3,737,031 | 0 | 0 | (no log) | Unverifiable | ~29 h only |
| gcp-us-west1 | 3,735,695 | 0 | 0 | 13 / 14 | 97.26 µs | ~168 h |

† gcp-asia-northeast1 Kraken collector ran (stdout log present) but produced no CSV.

### 9.3 Reconnect Events

All reconnect causes observed in stdout logs are upstream and benign:

- **WebSocket 1001 "going away"** — Cloudflare WebSocket proxy restart
- **WebSocket 1012 "service restart"** — Kraken server-initiated restart
- **"no close frame received or sent"** — TCP connection dropped without WebSocket close handshake
- One **HTTP 503** was logged at gcp-asia-northeast1 Kraken before reconnecting

These events explain the extreme right tails in observation-latency distributions. When a WebSocket reconnect occurs, no messages arrive for the duration of the reconnect process; any trade that occurs during this gap will be received late (if at all), producing very high observation-latency values. These affect the maximum and p99.9 statistics but not the median or p95.

### 9.4 Network Probe Quality

- Five of six regions have full-week probe data (~514,000 records each)
- gcp-us-east1 probe: ~89,000 records, truncated at 2026-05-24T04:47Z (~29 h)
- **Packet loss:** Median = 0% in all regions. Non-zero mean values in aws-us-east-1 and gcp-us-west1 are artefacts of truncated ping stdout parsing, not real packet loss
- **TCP connect failures:** ~20,000 per Coinbase endpoint per region, all targeting IPv6 addresses from IPv4-only observers. Benign; IPv4 connections succeed normally
- **IP geolocation:** Unreliable for anycast endpoints (see §8.4); not used for distance claims

### 9.5 gcp-us-east1 — Specific Limitations

gcp-us-east1's Coinbase market-data CSV is complete and reliable (3,737,031 rows, 168 hours, zero failures). However:

- No `metadata.json`: observer configuration unknown
- No `chrony_tracking.txt`: clock quality cannot be verified
- No `coinbase_marketdata_stdout.log` or `*_stderr.log`: reconnect behaviour unknown
- No Kraken CSV
- No ASN/geolocation caches
- `network_probe.jsonl` covers only the first ~29 hours (ended 2026-05-24T04:47Z)

**Consequence:** Coinbase latency statistics for gcp-us-east1 (median 16.76 ms, etc.) are full-week and reliable. Network, topology, and clock inferences for gcp-us-east1 are limited to its first ~29 hours and should be treated accordingly.

---

## 10. Figures

### Figure 1 — Coinbase Observation Latency: Median and p95 by Region

![Coinbase Observation Latency by Region](plots/fig1_coinbase_median_p95_by_region.png)

**Figure 1.** Coinbase BTC-USD observation latency (median and 95th percentile) by region over the full seven-day run (n ≈ 3.73 million rows per region). Regions are sorted by ascending median latency. Orange bars = AWS; blue bars = GCP. Values are annotated on each bar. The monotonic increase from US-East to Asia is consistent at both the median and p95 level.

**Supports:** C1, C3. **Do not over-interpret:** The two Tokyo bars differ by ~1.7 ms at the median; their relative ordering should not be emphasised.

---

### Figure 2 — Coinbase Observation Latency: Empirical CDF by Region

![Coinbase Latency CDF](plots/fig2_coinbase_latency_cdf.png)

**Figure 2.** Empirical cumulative distribution functions of Coinbase BTC-USD observation latency by region (0–250 ms range shown; extreme tail truncated for visual clarity). Lines are sorted by their 50th percentile. US-region CDFs are entirely below Asia-region CDFs across the displayed range, confirming the separation observed in Figure 1 extends throughout the bulk of the distribution.

**Supports:** C1, C5. **Do not over-interpret:** The two Asia-region CDFs nearly overlap; their relative order in this figure should not be stated as a definitive ranking.

---

### Figure 3 — Kraken Observation Latency: Median and p95 by Region (4 Regions)

![Kraken Observation Latency by Region](plots/fig3_kraken_median_p95_by_region.png)

**Figure 3.** Kraken BTC/USD observation latency (median and 95th percentile) for the four of six regions where Kraken data was collected. gcp-asia-northeast1 and gcp-us-east1 are absent. The geographic ordering (US-East < US-West < Asia) mirrors the Coinbase pattern.

**Supports:** C4. **Do not over-interpret:** Two regions are absent; no conclusion about full six-region Kraken ranking can be drawn.

---

### Figure 4 — AWS vs GCP: Co-located Pair Comparison

![AWS vs GCP by Locality](plots/fig4_aws_vs_gcp_by_locality.png)

**Figure 4.** Coinbase median observation latency for approximately co-located AWS/GCP region pairs. AWS leads in the US-East and US-West pairs by full-week medians; the Tokyo pair is effectively tied. The dataset does not support a general AWS-faster-than-GCP conclusion.

**Supports:** C6. **Do not over-interpret:** The US-West pair reverses in the matched-trade window; pairs are geographically approximate; no formal statistical test was performed.

---

### Figure 5 — Edge RTT vs Observation Latency: The Decoupling

![Edge RTT vs Observation Latency](plots/fig5_edgeRTT_vs_obslatency.png)

**Figure 5.** Scatter plot of median ICMP RTT to the Coinbase Cloudflare edge (x-axis) versus median Coinbase observation latency (y-axis), one point per region. The Spearman rank correlation is −0.029 (effectively zero). Tokyo observers have the lowest edge RTTs (~2.2–2.3 ms) but the highest observation latencies (~90 ms). gcp-us-east1 has the highest edge RTT (11.05 ms) but the second-lowest observation latency (16.76 ms).

**Supports:** C7 (headline topology finding). **Do not over-interpret:** The near-zero correlation indicates RTT does not predict latency; it does not imply that higher RTT causes lower latency.

---

### Figure 6 — Matched-Trade First-Observer Share

![First Observer Share](plots/fig6_first_observer_share.png)

**Figure 6.** Share of 18,566 matched Coinbase trades for which each region was the first observer, in a 30-minute window. aws-us-east-1 was first for 96.35% of trades.

**Supports:** C2. **Do not over-interpret:** This covers one 30-minute window at the start of the run; it is a paired confirmation of C1, not a full-week matched-pair result.

---

### Figure 7 — TCP+TLS Connection-Setup Time by Region

![TCP/TLS Connect Time](plots/fig7_tcp_tls_connect_by_region.png)

**Figure 7.** Median TCP+TLS connection-setup time to the Coinbase Cloudflare edge by region. AWS regions require 17–24 ms; GCP regions require 57–82 ms. This is a reconnect-time cost only, not a steady-state observation-latency component.

**Supports:** C11. **Do not over-interpret:** TCP setup time does not drive the latency differences in §5. gcp-us-east1 value is from ~29 hours of probe data only.

---

### Figure 8 — Coinbase Observation Latency Distribution: Box Plots

![Coinbase Box Plots](plots/fig8_coinbase_boxplot.png)

**Figure 8.** Box plots of Coinbase BTC-USD observation latency by region (IQR box; p5–p95 whiskers; values above 300 ms excluded for display). US-region distributions are lower and narrower; Asia-region distributions are higher and wider.

**Supports:** C1, C3. **Do not over-interpret:** Observations above 300 ms (dominated by reconnect windows) are not displayed; true p99 values range from 185 ms (aws-us-east-1) to 300 ms (gcp-asia-northeast1).

---

## 11. Final Empirical Claims

All claims below use final wording from `reverification_audit.md`. Claims that required revision in the audit are presented in their corrected form. No claims were removed.

---

### C1 — Coinbase Observation-Latency Ranking Across All Six Regions

**Claim:** For Coinbase BTC-USD observation latency over the full seven-day run, regions rank by median as: aws-us-east-1 (6.49 ms) < gcp-us-east1 (16.76 ms) < aws-us-west-2 (45.13 ms) < gcp-us-west1 (59.78 ms) < gcp-asia-northeast1 (89.97 ms) < aws-ap-northeast-1 (91.71 ms). This ordering holds at the median, p95, and p99 simultaneously.

**Evidence:** Market-latency_results.json (coinbase → latency_ms); region_comparison.csv. See Table 5.1.

**Files used:** `market_latency_results.json`, `region_comparison.csv`, Figures 1, 2, 8.

**Metric computation:** Full-population percentiles computed by streaming each complete CSV; `exchange_event_time` parsed to nanoseconds; latency = `arrival_time_unix_ns − exchange_event_time_ns`.

**Interpretation:** The monotonic geographic ordering is consistent with increasing feed-delivery distance from the US-based exchange origin to each Cloudflare regional edge. The pattern persists across all three percentile levels, indicating it is a distributional property rather than an artefact of the choice of summary statistic.

**Confidence:** High.

**Limitation:** Row counts differ by at most 0.2% across regions (not 0.1% as originally stated; corrected per audit). The two Tokyo-region medians differ by only ~1.7 ms and their relative rank should not be over-emphasised. Observation latency includes exchange-side publish time and is not pure network transit.

---

### C2 — aws-us-east-1 Is the Earliest Observer in a Matched Per-Trade Test

**Claim:** In a matched-trade comparison in which all six regions received the identical set of 18,566 Coinbase trades during a 30-minute window, aws-us-east-1 was the first observer for 96.35% of trades. gcp-us-east1 was first for 3.55%. Neither Tokyo observer was first for any trade in this window.

**Evidence:** `matched_pairs_results.json`: window 2026-05-23T00:00–00:30Z; 18,566 matched trades; aws-us-east-1 first 17,888 times; gcp-us-east1 659 times; gcp-us-west1 19 times; others 0. See Table 5.2.

**Files used:** `matched_pairs_results.json`, Figure 6.

**Metric computation:** For each `trade_id` present in all six regions, `arrival_time_unix_ns` compared across regions; region with the minimum value counted as first observer.

**Interpretation:** The matched-pair design controls for `exchange_event_time` (identical for a given trade_id across regions) and for trade selection (same 18,566 trades in all observers). The result is consistent with the full-week median ranking in C1.

**Confidence:** High (within the tested window).

**Limitation:** One 30-minute window only. Cannot be extrapolated to prove an identical rank for every trade across the full seven-day run, though full-week medians corroborate the ordering.

---

### C3 — Tokyo-Region Observers Show the Highest Coinbase Observation Latency

**Claim:** Both Tokyo-region observers (gcp-asia-northeast1 at 89.97 ms, aws-ap-northeast-1 at 91.71 ms) have the highest median Coinbase observation latency — approximately 13–14× the median of aws-us-east-1. Both were first observer for zero trades in the matched-trade window.

**Evidence:** Medians from `market_latency_results.json`; ratios 89.967/6.489 = 13.86×, 91.713/6.489 = 14.13×; zero first-observer counts from `matched_pairs_results.json`.

**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, Figures 1, 2, 8.

**Interpretation:** Consistent with Tokyo being farthest from the US-based exchange origin in terms of feed delivery path.

**Confidence:** High.

**Limitation:** The ~1.7 ms gap between the two Tokyo-region medians is small; their relative ranking should not be over-interpreted. No formal statistical test was performed. The multiplier "13–14×" replaces the original "~14×" to accurately cover both regions (corrected per audit).

---

### C4 — Kraken Observation-Latency Ranking (Four Regions with Data)

**Claim:** For Kraken BTC/USD, in the four regions where data was collected: aws-us-east-1 (44.05 ms) < aws-us-west-2 (81.21 ms) < gcp-us-west1 (89.53 ms) < aws-ap-northeast-1 (116.73 ms). The same US-East < US-West < Asia direction is observed as for Coinbase.

**Evidence:** `market_latency_results.json` (kraken → latency_ms). See Table 6.1.

**Files used:** `market_latency_results.json`, Figure 3.

**Interpretation:** Geographic ordering consistent with Coinbase. Kraken absolute latencies are higher in every shared region.

**Confidence:** Medium — limited to four of six regions.

**Limitation:** Kraken data is absent for gcp-asia-northeast1 and gcp-us-east1. Every Kraken claim applies only to the four regions with data.

---

### C5 — All US-Region Observers See Coinbase Events Earlier Than All Asia-Region Observers

**Claim:** The four US-region observers (median 6.49–59.78 ms) all have lower Coinbase observation latency than both Asia-region observers (89.97 ms, 91.71 ms). The slowest US region is approximately 30 ms below the fastest Asia region, with no overlap at the median level.

**Evidence:** US medians max = 59.777 ms; Asia medians min = 89.967 ms; gap = 30.19 ms. From `market_latency_results.json`.

**Files used:** `market_latency_results.json`, `region_comparison.csv`.

**Interpretation:** Consistent with the exchanges being US-based. This is a statement about observer proximity to the exchange origin, not about US cloud infrastructure quality.

**Confidence:** High (for these specific US-origin exchanges).

**Limitation:** Both exchanges studied are US-based. This finding would be expected to reverse for exchanges based in Asia. Do not generalise to "US cloud regions are faster."

---

### C6 — No Blanket AWS vs GCP Provider Advantage

**Claim:** Comparing approximately co-located AWS and GCP region pairs for Coinbase median latency: US-East (AWS 6.49 ms vs GCP 16.76 ms, AWS faster by ~10.3 ms); US-West (AWS 45.13 ms vs GCP 59.78 ms, AWS faster by ~14.6 ms full week, but reversed in a 30-minute matched window); Tokyo (AWS 91.71 ms vs GCP 89.97 ms, effectively tied at ~1.7 ms difference). The dataset does not support a general claim that either provider observes market data earlier.

**Evidence:** Full-week medians from `market_latency_results.json`; matched-window US-West medians from `matched_pairs_results.json` (gcp-us-west1 59.241 vs aws-us-west-2 59.887). See Table 7.1.

**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, Figure 4.

**Interpretation:** AWS appears faster in two of three pairs by full-week medians, but the US-West pair reverses in a short window and the Tokyo pair difference is small. "Co-located" pairs are geographic approximations. No formal statistical tests were performed.

**Confidence:** Medium.

**Limitation:** Geographic inexactness of co-located pairs; US-West pair not robustly separated; Tokyo pair difference small (~1.7 ms); no formal statistical test. Original wording "statistical tie" replaced with "effectively tied" per audit.

---

### C7 — Last-Mile Edge RTT Does Not Predict Observation Latency

**Claim:** Median ICMP RTT from each observer to the Coinbase Cloudflare edge is small in every region (1.49–11.05 ms) and is effectively uncorrelated with observation latency (Spearman ρ ≈ −0.03). The region ordering by edge RTT is completely different from the ordering by observation latency. The Cloudflare anycast edge appears to be nearby in every region (evidenced by low ICMP RTT); the dominant latency component is consistent with the feed's delivery path from the exchange origin to each regional edge.

**Evidence:** Edge RTT medians from `network_probe_results.json` (ping_rtt_avg_ms). Spearman ρ computed across six regions = −0.029. See Table 8.1 and Figure 5.

**Files used:** `network_probe_results.json`, `market_latency_results.json`, Figure 5.

**Interpretation:** The anycast edge serves ICMP locally, but the live feed must traverse Cloudflare's internal backbone from the US exchange origin to each regional edge before delivery to the observer. This is inferred from the decoupling; it is not directly measured.

**Confidence:** High.

**Limitation:** The backhaul interpretation is inferential. Observation latency includes exchange-side publish time. Original wording "physically near" replaced with "apparently nearby, based on low ICMP RTT" per audit.

---

### C8 — Interdomain Path Is Two-Hop: Cloud Provider AS → Cloudflare AS13335

**Claim:** Traceroutes from all six observers terminate in Cloudflare AS13335. AWS paths traverse AS16509 → AS13335; GCP paths traverse AS15169 → AS13335. No third-party transit AS appears in any dominant path. Both exchanges' websocket endpoints are fully fronted by Cloudflare.

**Evidence:** `network_probe_results.json` (asn_paths, origin_asn, geolocation). See Table 8.2.

**Files used:** `network_probe_results.json`.

**Interpretation:** Cross-region observation-latency differences are consistent with arising within Cloudflare's internal delivery from the exchange origin to each regional edge, not from diverse third-party transit routing.

**Confidence:** High.

**Limitation:** Internal cloud-provider hops are anonymised (RFC6598 addresses, empty ASN fields); intra-cloud topology is partially opaque. gcp-us-east1 topology data covers only the first ~29 hours (added per audit).

---

### C9 — Clock Synchronisation Is Sufficient for Millisecond-Level Comparison

**Claim:** End-of-run NTP RMS offsets on the five regions with chrony data are 1.35–97.26 µs — well below the 10–90 ms latency differences analysed. Zero negative-latency rows corroborate the absence of gross clock errors.

**Evidence:** `Data/*/chrony_tracking.txt` (end-of-run snapshot); `market_latency_results.json` (negative_latency_count = 0).

**Files used:** `Data/*/chrony_tracking.txt`, `market_latency_results.json`.

**Interpretation:** Clock error is negligible for millisecond-level cross-region comparison.

**Confidence:** High.

**Limitation:** Only two chrony snapshots per node; intra-week drift is unobserved. GCP start-of-run snapshots show pre-convergence artefacts and are unreliable. gcp-us-east1 clock quality is unverifiable (no chrony file). The phrase "every node" was corrected to "5 of 6 nodes with clock data" per audit.

---

### C10 — Coinbase Data Is Complete; gcp-us-east1 Auxiliary Data Is Incomplete

**Claim:** All six Coinbase feeds are complete: row counts 3,732,301–3,737,031 (within 0.2% of each other), every feed spans approximately 168 hours, zero parse failures, zero negative-latency rows. gcp-us-east1 is missing Kraken CSV, metadata, chrony, stdout logs, and caches; its network probe covers only the first ~29 hours.

**Evidence:** `market_latency_results.json` (count, duration_hours, parse_failures, negative_latency_count); `network_probe_results.json` (t_min, t_max for gcp-us-east1).

**Files used:** `market_latency_results.json`, `network_probe_results.json`.

**Interpretation:** Coinbase cross-region analysis has a clean, near-identical sample in all six regions. gcp-us-east1 Coinbase latency statistics are full-week and reliable; its auxiliary instrumentation is not.

**Confidence:** High.

**Limitation:** "Within 0.1%" corrected to "within 0.2%" per audit (actual spread 0.127% from minimum).

---

### C11 — GCP TCP+TLS Connection-Setup Time Is Higher Than AWS

**Claim:** Median TCP+TLS connection-setup time to the Coinbase edge is 17–24 ms for AWS regions and 57–82 ms for GCP regions. In the Tokyo pair, where ICMP edge RTTs are similar (~2.2–2.3 ms for both providers), GCP setup time is approximately 3.3× higher (~57 ms vs ~17 ms), suggesting GCP traffic reaches the TLS endpoint via a longer or different path. This is a connection-setup cost only, not steady-state observation latency.

**Evidence:** `network_probe_results.json` (tcp_tls_connect_ms, ping_rtt_avg_ms). See Table 8.3.

**Files used:** `network_probe_results.json`, Figure 7.

**Interpretation:** Connection setup is incurred at each reconnect (~10–14 per feed per week) and does not affect the steady-state latency distributions reported in §5 and §6.

**Confidence:** Medium.

**Limitation:** Observational; underlying routing difference not directly measured. gcp-us-east1 value from ~29 hours only. Original "despite similar ICMP edge RTTs" revised to qualify the Tokyo pair per audit.

---

### C12 — Market-Data Feeds Were Stable Throughout the Run

**Claim:** Each feed reconnected approximately 10–14 times over seven days, from benign upstream events. ICMP packet loss to exchange edges is effectively zero (median = 0% in all regions). All stderr logs are 0 bytes.

**Evidence:** Stdout line counts from `Data/*/coinbase_marketdata_stdout.log`; `network_probe_results.json` (ping_loss_pct); stderr file sizes.

**Files used:** Stdout/stderr logs, `network_probe_results.json`.

**Interpretation:** No evidence of systematic capture failure. Reconnect gaps explain extreme maximum observation-latency values but do not affect median or p95.

**Confidence:** High.

**Limitation:** gcp-us-east1 has no log files; its reconnect behaviour is unknown. Rare anomalous packet-loss values (e.g., "3333%") are stdout parsing artefacts, not real loss.

---

### C13 — IP Geolocation Is Unreliable for Cloudflare Anycast Endpoints

**Claim:** All Cloudflare endpoint IPs return city = "San Francisco, US" from the ipinfo geolocation provider across all six regions, reflecting the anycast prefix registration rather than the actual serving location. Tokyo observers measure ~2.2–2.3 ms ICMP RTT to those same IPs, strongly indicating that the serving edge is regional. IP geolocation was therefore not used for any physical-distance claim.

**Evidence:** `network_probe_results.json` (geolocation); `Data/*/network_probe.geolocation_cache.json`; Tokyo ping RTTs from Table 8.1.

**Files used:** `network_probe_results.json`, geolocation cache files.

**Interpretation:** IP geolocation is not a reliable indicator of Cloudflare PoP location for anycast prefixes.

**Confidence:** High (negative claim: geolocation unreliable for these endpoints).

**Limitation:** The inference that traffic is served locally is based on RTT, not direct measurement. Original "prove" replaced with "strongly indicate" per audit.

---

## 12. Claims That Cannot Be Made from This Dataset

The following claims are not supported by the collected data and must not appear in any derivative of this report:

**"AWS is generally faster than GCP for market-data observation."**
Two of three co-located pairs show AWS faster by full-week medians, but the US-West pair reverses in a 30-minute matched window, and the Tokyo pair difference is ~1.7 ms. The evidence does not consistently support a blanket provider advantage. (C6)

**"US cloud infrastructure is inherently faster than Asian cloud infrastructure."**
The US < Asia ordering in this dataset reflects the US-based location of both exchanges studied. This finding is specific to US-origin exchanges and would be expected to reverse for Asia-origin exchanges. It should not be stated as a property of cloud infrastructure quality. (C5)

**"Network RTT causes observation latency differences."**
All findings are observational. No controlled experiment was performed. The decoupling between edge RTT and observation latency is consistent with a backhaul explanation, but the causal mechanism is not directly established. (C7)

**A full six-region Kraken comparison.**
Kraken data is absent for gcp-asia-northeast1 and gcp-us-east1. No Kraken ranking covering all six regions is possible. (C4)

**Sub-millisecond region rankings.**
Clock sync uncertainty (up to ~97 µs) and the absence of formal statistical tests make differences below ~1 ms unreliable for ranking. (C9)

**Full-week network, topology, or clock behaviour of gcp-us-east1.**
Probe data covers only ~29 hours. Clock quality is unverifiable. (C10)

**Pure one-way network transit latency.**
Observation latency cannot be decomposed into network and exchange-side components using the available data. (§4.1)

**Generalisation beyond this collection window.**
Results apply to the specific seven-day window (2026-05-22 – 2026-05-29) and to BTC-USD/BTC-USDs trades on Coinbase and Kraken. Conditions may differ in other time periods.

---

## 13. Limitations

A consolidated list of all known limitations:

1. **Observation latency ≠ pure network transit.** The metric includes exchange-side processing and publication time, Cloudflare-internal transport, and application-layer overhead. Individual components cannot be isolated.

2. **Exchange-origin effect.** Both Coinbase and Kraken are US-based exchanges. The US-before-Asia pattern in observation latency is specific to this exchange geography and should not be generalised.

3. **Kraken data is incomplete.** Kraken CSVs are absent for gcp-asia-northeast1 (collector ran, no output) and gcp-us-east1 (no collector activity recorded). All Kraken claims are limited to four of six regions.

4. **gcp-us-east1 auxiliary instrumentation covers only ~29 hours.** Its Coinbase market data is full-week and reliable. Network, topology, and clock conclusions for this region are not generalisable to the full week.

5. **Clock snapshots are sparse.** Each node provides only two chrony snapshots (start and end of run). Intra-week clock drift is not observable. GCP nodes' start-of-run snapshots show pre-convergence artefacts and should not be used.

6. **No formal statistical tests.** Confidence levels are based on effect size and distributional separation, not p-values. Statements such as "AWS leads in two of three pairs" are descriptive, not statistically tested conclusions.

7. **Matched-trade test covers one 30-minute window.** The full-week median ordering is consistent with the matched-window result, but the paired test was not applied to the complete seven-day dataset.

8. **"Co-located" cloud pairs are geographic approximations.** aws-us-east-1 (N. Virginia) and gcp-us-east1 (South Carolina) are approximately 600 km apart. Observed provider differences may partly reflect location rather than routing.

9. **ASN path evidence is inferential.** Middle hops inside cloud provider networks appear as anonymised RFC6598 addresses; intra-cloud topology is partially opaque. gcp-us-east1 ASN data covers only ~29 hours.

10. **Results are specific to this collection window.** Market conditions, exchange infrastructure, and cloud routing are subject to change. Findings should not be assumed to hold outside this seven-day period.

---

## 14. Conclusion

This study empirically measures Coinbase and Kraken market-data observation latency across six simultaneously deployed cloud observers over a seven-day continuous window. The principal findings are:

**What the study shows:**

- In this dataset, Coinbase BTC-USD observation latency varies substantially by geographic region, from 6.49 ms median at aws-us-east-1 to 91.71 ms at aws-ap-northeast-1 — approximately a 14× spread.
- The geographic ordering (US-East < US-West < Asia) holds consistently across the median, p95, and p99, and is confirmed by a matched-trade per-trade test in which aws-us-east-1 was the first-arriving observer for 96.35% of 18,566 matched trades in a 30-minute window.
- This pattern is consistent with the US-based exchanges' feeds requiring longer delivery through Cloudflare's backbone to reach regional edges in Asia versus the US.
- The local ICMP RTT to the Cloudflare edge (1.49–11.05 ms across regions) is effectively uncorrelated with observation latency (Spearman ρ ≈ −0.03), indicating that the observer's last mile is not the bottleneck.
- Both exchanges are fully fronted by Cloudflare AS13335, with flat two-hop interdomain paths from each cloud provider to the exchange endpoints.
- Data quality is high: all six Coinbase feeds are complete and consistent, clock synchronisation is sub-millisecond on five of six nodes, and feeds were stable throughout the run.

**What the study does not show:**

- It does not establish that AWS is generally faster than GCP: two of three pairs show AWS faster, but results are mixed and the dataset does not support a blanket provider claim.
- It does not establish that US cloud infrastructure is inherently superior to Asian infrastructure: the geographic pattern is specific to US-origin exchanges.
- It does not establish causal mechanisms: the backhaul interpretation is consistent with the evidence but is not directly measured.
- It does not provide a complete Kraken picture: data is absent for two of six regions.
- It does not speak to observation latency outside this specific seven-day window or for other exchange–symbol–region combinations.

These findings provide an empirical baseline for understanding how geographic placement of market-data observers affects observation timing for US-origin, Cloudflare-fronted exchanges, and demonstrate that the local last-mile network is not the governing factor in this context.

---

## 15. Appendix

### A. File Inventory Used in This Analysis

| File | Location | Purpose |
|---|---|---|
| `market_latency_results.json` | `analysis_outputs/` | Full-population latency statistics per region/exchange |
| `network_probe_results.json` | `analysis_outputs/` | Ping RTT, TCP/TLS, traceroute, geolocation per region |
| `matched_pairs_results.json` | `analysis_outputs/` | Matched-trade first-observer test results |
| `region_comparison.csv` | `analysis_outputs/` | Consolidated per-region comparison table |
| `reverification_audit.md` | `analysis_outputs/` | Authority for claim wording and corrections |
| `Final_Empirical_Claims.md` | `analysis_outputs/` | Detailed per-claim evidence documentation |
| `Final_Data_Quality_Report.md` | `analysis_outputs/` | Data quality audit by region |
| `Final_Methodology_and_Limitations.md` | `analysis_outputs/` | Methodology detail |
| `chrony_tracking.txt` | `Data/*/` | NTP synchronisation snapshots (read-only) |
| `fig1–fig8 PNG files` | `analysis_outputs/plots/` | Visualisations embedded in this report |

### B. Claims Evidence Summary

| Claim ID | Description | Verdict | Confidence | Revision from audit |
|---|---|---|---|---|
| C1 | Coinbase regional ranking | Verified | High | "within 0.1%" → "within 0.2%" |
| C2 | aws-us-east-1 first observer (96.35%) | Verified | High | None |
| C3 | Tokyo regions slowest (~13–14×) | Verified | High | "~14×" → "approximately 13–14×" |
| C4 | Kraken ranking (4 regions) | Verified | Medium | None (4-region caveat required) |
| C5 | US before Asia for Coinbase | Verified | High | None |
| C6 | No blanket AWS vs GCP winner | Verified | Medium | "statistical tie" → "effectively tied" |
| C7 | Edge RTT ≠ predictor of latency | Verified | High | "physically near" → "apparently nearby" |
| C8 | Flat two-hop AS path via Cloudflare | Verified | High | Add gcp-us-east1 29 h caveat |
| C9 | Sub-ms clock sync (5 of 6 nodes) | Verified | High | "every node" → "5 of 6 nodes" |
| C10 | Coinbase complete; gcp-us-east1 partial | Verified | High | "within 0.1%" → "within 0.2%" |
| C11 | GCP TCP/TLS setup slower than AWS | Verified (weakened) | Medium | Qualify Tokyo pair; drop "similar RTTs" |
| C12 | Feeds stable, ~10–14 reconnects/week | Verified | High | None |
| C13 | Geolocation unreliable for anycast | Verified | High | "prove" → "strongly indicate" |

**Total: 13 claims. 13 kept. 0 removed. 6 revised (wording weakened per audit).**

### C. Region Comparison Table (Machine-Readable Reference)

Data from `region_comparison.csv`:

| Region | Cloud | CB Median (ms) | CB p95 (ms) | CB p99 (ms) | KR Median (ms) | Edge RTT CB (ms) | TCP/TLS CB (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| aws-ap-northeast-1 | AWS | 91.713 | 156.613 | 296.621 | 116.727 | 2.346 | 17.279 |
| aws-us-east-1 | AWS | 6.489 | 47.632 | 184.797 | 44.045 | 1.485 | 17.582 |
| aws-us-west-2 | AWS | 45.130 | 86.782 | 186.422 | 81.213 | 5.350 | 24.136 |
| gcp-asia-northeast1 | GCP | 89.967 | 149.173 | 300.178 | N/A | 2.198 | 57.453 |
| gcp-us-east1 | GCP | 16.758 | 66.498 | 258.778 | N/A | 11.052* | 75.814* |
| gcp-us-west1 | GCP | 59.777 | 102.881 | 205.005 | 89.529 | 7.602 | 81.654 |

CB = Coinbase. KR = Kraken. N/A = no Kraken data. * = based on ~29 h probe data only.

### D. Reverification Audit Summary

The `reverification_audit.md` document in `analysis_outputs/` contains a structured per-claim audit of every numerical claim against source JSON/CSV files. Key findings of the audit:

- All 13 claims are evidentially supportable
- 6 claims required wording revisions (weaker, not stronger)
- 0 claims were removed
- The most significant revision: "statistical tie" (C6) corrected to "effectively tied" since no formal statistical test was performed
- Spread of Coinbase row counts corrected from "within 0.1%" to "within 0.2%" throughout
- C3 multiplier broadened from "~14×" to "approximately 13–14×" to accurately cover both Tokyo regions
- The final documents are considered safe to upload

### E. Plot Reference

| Figure | File | Primary claim |
|---|---|---|
| Figure 1 | `plots/fig1_coinbase_median_p95_by_region.png` | C1, C3 |
| Figure 2 | `plots/fig2_coinbase_latency_cdf.png` | C1, C5 |
| Figure 3 | `plots/fig3_kraken_median_p95_by_region.png` | C4 |
| Figure 4 | `plots/fig4_aws_vs_gcp_by_locality.png` | C6 |
| Figure 5 | `plots/fig5_edgeRTT_vs_obslatency.png` | C7 |
| Figure 6 | `plots/fig6_first_observer_share.png` | C2 |
| Figure 7 | `plots/fig7_tcp_tls_connect_by_region.png` | C11 |
| Figure 8 | `plots/fig8_coinbase_boxplot.png` | C1, C3 |

---

*All numerical values in this report are traceable to the JSON and CSV files in `analysis_outputs/`. Raw data in `Data/` and collection scripts in `scripts/` were not modified. The reverification audit (`reverification_audit.md`) is the authoritative source for claim wording and approved revisions.*
