# Strengthened Empirical Claims

Each claim lists evidence, metric computation, source files, correlation/baseline result, interpretation, confidence, limitation, and whether it is safe for the final report. Language is deliberately cautious ("is associated with", "is consistent with", "explains more variation in this dataset"). We do not claim causation.

## C1. Relative observation lag differs substantially by observer region for Coinbase.
- **Evidence:** Median relative lag spans 0.0–85.4 ms across 6 regions; 3,729,023 trades (99.7%) seen by all.
- **Metric computation:** L(m,v)=arrival_ns(m,v)-min_arrival_ns(m), matched on trade_id, all-region subset; median per region.
- **Files used:** matched_message_lag_stats.csv; matched_analysis_summary.json
- **Correlation/baseline result:** n/a (descriptive)
- **Interpretation:** Observers in different regions see the same updates at materially different times.
- **Confidence:** High
- **Limitation:** Single 7-day window; one symbol (BTC-USD).
- **Can use in final report?** Yes

## C2. aws-us-east-1 was the earliest observer most often, for both exchanges.
- **Evidence:** Tie-inclusive win rate Coinbase 93.0%, Kraken 98.0%; dominant in 99.7% of Coinbase 1-min windows.
- **Metric computation:** winner=argmin arrival per matched trade; tie-inclusive credits all min-holders; window winner=max wins.
- **Files used:** earliest_observer_win_rates.csv; matched_analysis_summary.json
- **Correlation/baseline result:** n/a
- **Interpretation:** A single region (US-East AWS) is consistently first.
- **Confidence:** High
- **Limitation:** Cannot generalize beyond this run/period.
- **Can use in final report?** Yes

## C3. The fastest observer is stable over time, not rotating.
- **Evidence:** 28 flips / 10,073 Coinbase 1-min windows; 4 / 2,015 at 5-min.
- **Metric computation:** window winner per 1-min/5-min; count adjacent-window winner changes.
- **Files used:** earliest_observer_win_rates.csv; intermediate/fastest_observer_timeline.csv
- **Correlation/baseline result:** n/a
- **Interpretation:** Ordering is a stable structural property, not noise.
- **Confidence:** High
- **Limitation:** Transient flips exist but are rare.
- **Can use in final report?** Yes

## C4. Geography explains the coarse (continent-scale) ordering but is incomplete.
- **Evidence:** Geography-only lag MAE 10.0 ms (Coinbase). Within US-East, AWS=0.0 vs GCP=10.4 ms; within US-West, AWS=38.3 vs GCP=52.8 ms.
- **Metric computation:** Ridge on 3-level geo category; compare to per-provider medians.
- **Files used:** baseline_prediction_results.csv; revised_region_comparison.csv
- **Correlation/baseline result:** geo-distance Spearman +0.43 (ns)
- **Interpretation:** Geography sets the broad order; cannot resolve within-continent differences.
- **Confidence:** High
- **Limitation:** Geo category, not precise distance, is the useful form.
- **Can use in final report?** Yes

## C5. RTT to the endpoint alone does not explain observation lag.
- **Evidence:** Region Spearman(RTT,lag)=-0.029 (p=0.96); window-pooled -0.083; RTT-only lag MAE 32.7 ms ≈ naive 31.9 ms.
- **Metric computation:** Spearman/Pearson(RTT, lag); Ridge on RTT vs intercept-only.
- **Files used:** rtt_correlation_results.csv; baseline_prediction_results.csv
- **Correlation/baseline result:** Spearman ≈ 0 (non-monotonic)
- **Interpretation:** ICMP RTT to the anycast edge is not equivalent to data-arrival latency.
- **Confidence:** High
- **Limitation:** RTT measured to anycast endpoint, not origin.
- **Can use in final report?** Yes

## C6. Topology-aware features improve lag prediction over geography-only and RTT-only.
- **Evidence:** Coinbase lag MAE topology-aware 8.1 ms < geography 10.0 ms ≪ RTT 32.7 ms; Kraken 4.5 vs 5.2 vs 20.8 ms.
- **Metric computation:** Ridge regression, time-based 70/30 split, MAE on test windows.
- **Files used:** baseline_prediction_results.csv
- **Correlation/baseline result:** see baselines
- **Interpretation:** Adding provider + path on top of geography reduces lag error; consistent with the hypothesis.
- **Confidence:** Medium
- **Limitation:** Improvement over geography is modest (~19%); 6 regions limit model richness.
- **Can use in final report?** Yes

## C7. Endpoints are Cloudflare anycast (AS13335); DNS endpoint selection is identical across regions and stable.
- **Evidence:** All regions resolve the same Cloudflare IP set; n_distinct_answer_sets=1, share=1.0; endpoint ASN 13335; ipinfo geo = San Francisco.
- **Metric computation:** distinct DNS answer sets per region; traceroute endpoint_asn; geolocation cache.
- **Files used:** dns_endpoint_comparison.csv; topology_dns_summary.json
- **Correlation/baseline result:** n/a
- **Interpretation:** DNS/ASN/geo cannot be the source of inter-region differences here; they explain why RTT/geo mislead.
- **Confidence:** High
- **Limitation:** Specific to Cloudflare-fronted exchanges.
- **Can use in final report?** Yes

## C8. Fastest-observer changes do NOT consistently coincide with DNS/path/RTT changes.
- **Evidence:** Coinbase 28 flips: 1 near a path change, 4 RTT crossovers; DNS 0 changes.
- **Metric computation:** flip detection on 1-min winner series; ±1-window path-change & RTT crossover check.
- **Files used:** dns_path_event_analysis.csv; topology_dns_summary.json
- **Correlation/baseline result:** n/a
- **Interpretation:** Flips are mostly transient near-ties, not driven by topology events in this dataset.
- **Confidence:** Medium
- **Limitation:** Few events; ±1-window window is coarse.
- **Can use in final report?** Yes

## C9. No blanket AWS-vs-GCP or US-vs-Asia 'winner'; effects are region/geography-specific.
- **Evidence:** AWS beats GCP within each US geography here, but Asian AWS (aws-ap) is the slowest overall; ordering depends on geography AND provider jointly.
- **Metric computation:** per-region medians by provider×geo.
- **Files used:** revised_region_comparison.csv
- **Correlation/baseline result:** n/a
- **Interpretation:** Avoid universal provider/continent claims; report joint structure.
- **Confidence:** High
- **Limitation:** One symbol, one window.
- **Can use in final report?** Yes

## C10. Kraken coverage is incomplete, limiting Kraken claims to 4 regions.
- **Evidence:** Kraken market data present only in aws-ap-northeast-1, aws-us-east-1, aws-us-west-2, gcp-us-west1; missing in gcp-asia (HTTP 503) and gcp-us-east1.
- **Metric computation:** file presence + row counts.
- **Files used:** data_quality_reaudit.md; data_coverage_matrix.csv
- **Correlation/baseline result:** n/a
- **Interpretation:** No 6-region Kraken claims; Coinbase and Kraken patterns compared only where data exists.
- **Confidence:** High
- **Limitation:** Kraken East-Asia behavior unobserved.
- **Can use in final report?** Yes

## C11. Clock sync (chrony) is microsecond-scale, so ms-level lag claims are sound but sub-100µs claims are not.
- **Evidence:** chrony RMS offsets in the single-to-hundreds of µs; gcp-us-east1 has no chrony file.
- **Metric computation:** parse chrony_tracking.txt RMS/last offset.
- **Files used:** data_quality_reaudit.md; data_quality_summary.json
- **Correlation/baseline result:** n/a
- **Interpretation:** Relative-lag differences of ms are well above clock error.
- **Confidence:** High
- **Limitation:** gcp-us-east1 clock undocumented.
- **Can use in final report?** Yes

## C12. Absolute and relative latency differ between exchanges (Kraken has a higher baseline).
- **Evidence:** Coinbase abs latency at us-east-1 median 6.5 ms vs Kraken 44.0 ms.
- **Metric computation:** absolute latency = arrival_ns - exchange_event_ns, median per region.
- **Files used:** matched_message_lag_stats.csv; matched_analysis_summary.json
- **Correlation/baseline result:** n/a
- **Interpretation:** Exchange event-time semantics differ; analyze exchanges separately.
- **Confidence:** Medium
- **Limitation:** Exchange event-time definitions are exchange-internal.
- **Can use in final report?** Yes

## Claims we CANNOT make from this dataset

- AWS is universally faster than GCP (only true within the US geographies here; aws-ap is the slowest region).
- US infrastructure is inherently faster than Asia (true for *this* US-fronted feed/origin only; not a property of the regions).
- RTT causes observation latency (RTT to the anycast edge is ~uncorrelated with lag; no causal claim).
- DNS or path changes caused the fastest-observer changes (DNS never changed; path changes rarely coincide).
- Kraken behaves the same as Coinbase everywhere (Kraken has only 4 regions; East-Asia Kraken unobserved; Kraken baseline latency differs).
- Results generalize beyond this 7-day window, this symbol (BTC-USD), or these two exchanges.
- Sub-millisecond ordering is reliable (chrony offsets are µs-scale; gcp-us-east1 lacks chrony).
