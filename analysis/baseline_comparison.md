# Baseline Comparison: Geography-only vs RTT-only vs Topology-aware

Source: `baseline_prediction_results.csv` (models trained with a **time-based split**: first 70% of 1-minute windows = train, last 30% = test). Target B = per-region mean relative lag per window; Ridge regression for lag, rule-based + ridge-argmin for earliest observer.

## Task A — relative-lag prediction error (MAE, ms; lower is better)

| Model | Coinbase MAE | Coinbase MedAE | Kraken MAE | Kraken MedAE |
|---|---|---|---|---|
| naive mean (reference) | 31.89 | 35.11 | 22.22 | 26.93 |
| RTT-only | 32.75 | 30.69 | 20.81 | 27.07 |
| geography-only (3 categories) | 10.03 | 6.45 | 5.18 | 1.56 |
| topology-aware (geo+provider+RTT+hops) | 8.14 | 4.02 | 4.51 | 1.37 |

**Reading:** RTT-only barely beats (or matches) the naive-mean baseline — RTT carries almost no information about lag here. Geography-only captures the continent-scale structure. Topology-aware (adding cloud provider and path/hop features on top of geography) gives the lowest error. See `plots/baseline_accuracy_comparison.png`.

## Task B — earliest-observer prediction accuracy (test windows)

| Model | Coinbase accuracy | Kraken accuracy |
|---|---|---|
| geography (nearest to measured SF endpoint) | 0.0% | 0.0% |
| geography (assume US-East origin → us-east-1) | 99.1% | 98.7% |
| RTT-only (min RTT per window) | 73.4% | 52.2% |
| topology-aware (ridge argmin lag) | 99.1% | 98.6% |

**Reading:** A geography model that trusts the **measured endpoint geolocation** (San Francisco, Cloudflare anycast) predicts a US-West region and is **0% correct** — a concrete demonstration that anycast geolocation is misleading. A geography model that assumes the US exchange's data originates near **US-East** is ~99% correct, matching the topology-aware model, because the winner is near-constant. RTT-only is correct 52-73% of the time. Topology-aware is the only model that is both accurate on the winner *and* lowest-error on lag magnitude.

## Verdict

In this dataset, **topology-aware evidence outperforms RTT-only outright and improves on geography-only** for lag-magnitude prediction; for identifying the single earliest observer, geography (with the correct US-East origin assumption) and topology-aware are tied and both far ahead of RTT-only and endpoint-geolocation geography. This supports the proposal's hypothesis while being explicit about where geography already suffices.
