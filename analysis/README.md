# Geo-Distributed Market-Data Observation Latency & Inter-domain Topology — Analysis Deliverables

This folder contains the **finalized, teammate-reviewable analysis deliverables** for the study of whether
cloud observers in different regions receive the same centralized-exchange (Coinbase, Kraken) BTC-USD market-data
updates at different times, and whether **topology-aware** network evidence explains those differences better than
geography-only or RTT-only explanations.

All metrics are derived from a single 7-day, six-observer collection run and trace to the CSV/JSON evidence in this
folder. Findings are stated as **associations in this dataset**; no causal claims are made.

## What this folder contains

- **Reports (Markdown + DOCX):** the detailed analysis report, the top-5 impactful results, baseline/correlation/
  topology write-ups, the strengthened empirical claims, and a data-quality audit.
- **Evidence tables (CSV):** per-region comparison, matched-message lag statistics, earliest-observer win rates,
  pairwise skew, RTT correlations, baseline prediction results, DNS/endpoint comparison, path-change events, data
  coverage, and the claims evidence table.
- **`plots/`:** final figures (PNG only).

## Top 5 results (summary)

1. **Observation lag differs substantially by region.** For the same matched update, Coinbase median relative lag
   ranges from 0 ms (aws-us-east-1) to ~85 ms (aws-ap-northeast-1); 3,729,023 trades (99.7%) were matched across all
   6 regions.
2. **aws-us-east-1 is the dominant, stable earliest observer.** Tie-inclusive win rate 0.93 (Coinbase) / 0.98
   (Kraken); fastest in ~99.7% of 1-minute windows, with only 28/10,073 fastest-observer changes.
3. **RTT-only is a weak explanation.** RTT to the endpoint is essentially uncorrelated with lag (Spearman −0.03,
   p=0.96); an RTT-only model is no better than predicting the mean (MAE 32.7 ms vs 31.9 ms).
4. **Topology-aware features explain lag magnitude best.** Lag-prediction MAE: topology-aware 8.1 ms < geography-only
   10.0 ms ≪ RTT-only 32.7 ms (Coinbase) — better than RTT-only by ~75% and geography-only by ~19%.
5. **Endpoints are Cloudflare anycast (AS13335).** DNS answer sets are identical and stable across regions, so DNS
   endpoint selection and endpoint ASN/geolocation do not by themselves explain the regional lag differences.

See `top_5_impactful_results.md` and `teammate_review_summary.md` for the full evidence-backed write-up.

## ⚠️ Not included (by design)

- **Raw data is NOT included.** The multi-gigabyte raw market-data CSVs and network-probe captures (`Data/`) are not
  part of this branch.
- **Scripts are NOT included.** Collection/deployment scripts (`scripts/`) and the analysis Python scripts are not
  part of this branch. This folder holds only final outputs.
- Also excluded: virtual environments, caches, and intermediate arrays.

## Key files

| File | Description |
|------|-------------|
| `Detailed_Analysis_Report.md` / `.docx` | Full 19-section analysis report with figures |
| `top_5_impactful_results.md` / `.docx` | The five most impactful results (evidence-backed) |
| `top_5_results_table.csv` | Tabular summary of the top-5 results |
| `teammate_review_summary.md` | Quick review brief + self-check |
| `strengthened_empirical_claims.md` | Claims with evidence, confidence, and limitations |
| `baseline_comparison.md` | Geography-only vs RTT-only vs topology-aware comparison |
| `correlation_analysis.md` | RTT/geography vs lag correlation analysis |
| `topology_dns_analysis.md` | DNS / ASN / traceroute / path-change analysis |
| `data_quality_audit.md` | Coverage, clock-sync, reconnects, missing data |
| `region_comparison.csv` | Per-region lag + RTT + topology features |
| `matched_message_lag_stats.csv` | Relative & absolute latency stats per region |
| `earliest_observer_win_rates.csv` | Earliest-observer win rates and window shares |
| `pairwise_skew_matrix.csv` | Pairwise inter-region arrival skew (ms) |
| `rtt_correlation_results.csv` | Spearman/Pearson RTT-vs-lag correlations |
| `baseline_prediction_results.csv` | Baseline model MAE and earliest-observer accuracy |
| `dns_endpoint_comparison.csv` | Resolved endpoint IPs/ASN/geo per region |
| `dns_path_event_analysis.csv` | Fastest-observer change events vs path/RTT changes |
| `data_coverage_matrix.csv` | File coverage per region |
| `claims_evidence_table.csv` | Full claims-to-evidence mapping |
| `plots/*.png` | Final figures |
