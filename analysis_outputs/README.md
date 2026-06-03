# analysis_outputs/

Evidence-backed analysis of the `final-week-20260522-164156` 7-day, 6-region market-data observation experiment. Raw data in `../Data/` and collection code in `../scripts/` were **not modified**; this folder is self-contained.

## Read in this order
1. **`executive_summary.md`** — headline findings, region ranking, what can/cannot be claimed.
2. **`claims.md`** — 13 claims, each as Claim / Evidence / Files / Interpretation / Confidence / Limitation, plus "claims that cannot be made."
3. **`data_quality_report.md`** — completeness, clock sync, logs, probe quality, limitations.
4. **`suggested_figures.md`** — figure list with captions, mapped to claims.
5. **`region_comparison.csv`** — one row per region: latency percentiles (Coinbase & Kraken), edge RTT, TCP/TLS setup, hop count, probe coverage.

## Figures — `plots/`
| File | Shows |
|---|---|
| fig1_coinbase_median_p95_by_region.png | Coinbase median+p95 per region |
| fig2_coinbase_latency_cdf.png | Coinbase latency CDFs per region |
| fig3_kraken_median_p95_by_region.png | Kraken median+p95 (4 regions) |
| fig4_aws_vs_gcp_by_locality.png | AWS vs GCP by co-located pair |
| fig5_edgeRTT_vs_obslatency.png | edge RTT vs observation latency (decoupling) |
| fig6_first_observer_share.png | matched-trade first-observer share |
| fig7_tcp_tls_connect_by_region.png | TCP+TLS setup time per region |
| fig8_coinbase_boxplot.png | Coinbase latency distribution per region |

## Machine-readable results
- `market_latency_results.json` — per region/exchange: count, latency percentiles, coverage, peer-IP mix.
- `network_probe_results.json` — per region: ping RTT, TCP/TLS, loss, ASN paths, hop counts, geolocation, origin ASN.
- `matched_pairs_results.json` — matched-trade first-observer test (30-min window).

## Scripts (analysis only; safe to re-run, read-only over ../Data)
- `market_latency.py` — streams CSVs, computes latency stats + `sample_*.npy` for plots.
- `network_probe.py` — parses `network_probe.jsonl`.
- `matched_pairs.py` — cross-region matched-trade alignment.
- `make_csv.py` — builds `region_comparison.csv`.
- `plot_all.py` — builds all PNGs.

Run order: `market_latency.py` → `network_probe.py` → `matched_pairs.py` → `make_csv.py` → `plot_all.py`.

## Key result in one line
Observation latency is set by proximity to the (US-origin, Cloudflare-fronted) exchange — aws-us-east-1 6.5 ms median (first observer 96.3% of matched trades) up to Tokyo ~92 ms — while local edge RTT (1.5–11 ms) is decoupled from it. No blanket AWS-vs-GCP or US-vs-Asia infrastructure claim is supported.
