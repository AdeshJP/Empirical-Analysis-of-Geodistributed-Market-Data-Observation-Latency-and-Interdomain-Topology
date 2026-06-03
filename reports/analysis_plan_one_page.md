# Analysis Plan: Geodistributed Market-Data Observation Latency

**Project question.** We will measure whether cloud observers in different regions receive the same centralized-exchange market-data update at different times, and whether topology-aware network evidence explains the differences better than simple geography-only or RTT-only explanations.

**Data to gather.** Each observer will run the same collector and probe stack. For every exchange WebSocket message we will log observer region/provider, exchange, symbol, channel, sequence/update id or trade id, exchange event time when present, local receive timestamp in ns, payload hash, reconnect state, and clock-offset metadata. In parallel, each observer will periodically log DNS answers for exchange endpoints, endpoint IP/ASN/geolocation, RTT samples, jitter, traceroute/MTR paths, and probe timestamps. Initial target exchanges/symbols: Coinbase BTC-USD and Kraken XBT/USD; initial target observer regions: local workstation plus AWS `us-east-1`, `us-west-2`, `ap-northeast-1` (Tokyo), and `eu-central-1` (Frankfurt), with GCP added only if cross-cloud comparison remains feasible.

| Measure | How we will measure it | Comparisons we will perform |
|---|---|---|
| **1. Relative observation lag** | Match the same message across observers using `(exchange, symbol, sequence/update id)` plus payload hash checks. For each matched message `m`, compute `L(m,v) = arrival_time(m,v) - min_arrival_time(m)`. Report median, p95, p99, max, and CDF by observer. | Compare regions, exchanges, symbols, and time windows. Compare pairwise regional skew such as `us-east minus us-west`. This directly tests which observer sees the same update first. |
| **2. Earliest-observer win rate and stability** | For each matched message, mark the observer with the minimum arrival timestamp. Aggregate wins over 1-minute and 5-minute windows, and record when the fastest observer changes. | Compare win rates by region and exchange. Test whether the fastest observer is stable or changes during DNS/path events. Compare observed winners against nearest-region and lowest-RTT predictions. |
| **3. RTT and jitter to exchange endpoints** | From every observer, run periodic ICMP where available plus TCP/TLS connect probes to the WebSocket/REST endpoint IPs. Store min/median/p95 RTT and jitter per endpoint and time window. | Compare relative lag against RTT using correlation and an RTT-only baseline. Evaluate whether lowest RTT predicts the earliest observer and compute mean absolute error for lag prediction. |
| **4. DNS endpoint selection and endpoint location** | Resolve exchange hostnames every 60 seconds from each observer. Log CNAMEs, A/AAAA records, TTLs, endpoint IPs, ASNs, and coarse geolocation. | Compare lag when observers resolve to the same vs different endpoint IP/ASN. Check whether DNS changes precede fastest-observer changes. Compare endpoint geography with actual fastest region. |
| **5. Traceroute/topology variation** | Run traceroute or MTR to the resolved endpoint IP every 5 minutes. Parse hop count, responding hop IPs, ASNs, and path signatures; flag route changes using hop/ASN edit distance. | Compare lag before and after route changes. Test a topology-aware model using RTT, jitter, DNS, endpoint ASN/location, hop count, and path-change flags against geography-only and RTT-only baselines. |

**Sample data and analysis work completed.** To validate the data format and analysis code before cloud deployment, I collected a live local pilot from Coinbase's public BTC-USD `matches` feed using three simultaneous local observers. This is not the final geodistributed result; it is a schema/code validation sample of the same message-matching workflow.

Sample artifacts:

- Raw sample data: `sample_data/local_coinbase_btcusd_ws_sample.csv`
- Collector: `scripts/collect_coinbase_sample.py`
- Analyzer: `scripts/analyze_observation_lag.py`
- Output summaries: `reports/sample_observation_lag_summary.csv`, `reports/sample_pairwise_skew_summary.csv`
- CDF plot: `reports/sample_observation_lag_cdf.png`

Pilot result: 459 observations covered 153 unique Coinbase BTC-USD match messages; all 153 had identical payload hashes across the three local collectors. The analyzer computed relative lag per observer. Example summary: `local_a` median lag 6.545 ms, p95 11.962 ms, earliest win rate 2.6%; `local_b` median 0.000 ms, p95 0.998 ms, earliest win rate 94.1%; `local_c` median 0.000 ms, p95 3.947 ms, earliest win rate 69.3%. In the final study, these same scripts will run per cloud region, and the analysis will add RTT, DNS, and traceroute features for the baseline and topology-aware comparisons.
