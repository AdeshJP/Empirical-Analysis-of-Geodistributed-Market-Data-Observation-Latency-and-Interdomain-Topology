# Correlation and Explanation-Quality Analysis

All correlations computed with `scipy.stats`. Source: `rtt_correlation_results.csv` (from `intermediate/rtt_samples.csv`, `intermediate/region_window_lag.csv`, `matched_analysis_summary.json`).

Cautious framing: these are **associations** in this dataset; we **cannot infer causality**.

## Correlation table

| Exchange | Level | n | Predictor | Target | Spearman ρ | p | Pearson r | p |
|---|---|---|---|---|---|---|---|---|
| coinbase | region | 6 | rtt_median | rel_lag_median_ms | -0.029 | 0.957 | -0.360 | 0.483 |
| coinbase | region | 6 | geo_dist_to_endpoint | rel_lag_median_ms | +0.429 | 0.397 | +0.566 | 0.242 |
| coinbase | window_pooled | 60438 | rtt_window_ms | mean_lag_ms | -0.083 | 0 | -0.085 | 0 |
| kraken | region | 4 | rtt_median | rel_lag_median_ms | -0.200 | 0.8 | +0.113 | 0.887 |
| kraken | region | 4 | geo_dist_to_endpoint | rel_lag_median_ms | +0.200 | 0.8 | +0.435 | 0.565 |
| kraken | window_pooled | 40272 | rtt_window_ms | mean_lag_ms | +0.081 | 0 | +0.133 | 0 |

## Explicit answers to the required questions

**How strongly does geography correlate with relative lag?** Region-level Spearman(distance-to-endpoint, lag) = +0.429 (p=0.40). This is *weak and not significant*, and it is based on distance to the **anycast** endpoint (San Francisco per ipinfo), which is itself misleading. Geography is better expressed as a 3-level **category** (US-East / US-West / East-Asia): as a categorical predictor it captures the coarse order well (see baselines).

**How strongly does RTT correlate with relative lag?** Essentially **no positive correlation**: region-level Spearman = -0.029 (p=0.96); window-pooled Spearman = -0.083 (n=60,438). The relationship is non-monotonic — see `plots/rtt_vs_relative_lag_scatter.png`.

**Does lowest RTT correctly predict the earliest observer?** Only partly. The lowest-RTT region per window matches the actual fastest observer **73%** (Coinbase) and **52%** (Kraken) of the time. It is right mainly because aws-us-east-1 happens to have both the lowest RTT and the earliest data; it is wrong whenever a low-RTT *anycast* region (e.g. Asia) is not actually early.

**Does topology-aware evidence improve explanation/prediction?** Yes for lag magnitude: Coinbase lag MAE 8.1 ms (topology-aware) vs 10.0 ms (geography-only) vs 32.7 ms (RTT-only). For identifying the single earliest observer, a US-East-origin geography assumption already reaches ~99% because the winner is near-constant.

**Are fastest-observer changes associated with DNS/path/RTT changes?** Largely **no**. DNS never changed. Of 28 Coinbase fastest-observer flips, 1 occurred near a traceroute path change and 4 coincided with an RTT crossover; the rest are transient sub-ms ties. See `dns_path_event_analysis.csv`.

**Which factor is most explanatory / which is misleading?** Most explanatory: geography category + cloud provider/path. Misleading: RTT-to-endpoint and endpoint geolocation (anycast artifacts).
