# Suggested Figures for the Final Report

Generated PNGs are in `analysis_outputs/plots/`. Each is listed with the claim it supports and how to caption it. Figures are ranked by recommended priority for the paper.

Color convention in all plots: **orange = AWS, blue = GCP.**

## Priority A — core narrative (include these)

### Fig 1 — `fig1_coinbase_median_p95_by_region.png`
Coinbase observation latency (median & p95) per region, sorted ascending.
- **Supports:** C1, C3. **Caption:** "Coinbase BTC-USD observation latency by region over 7 days (n≈3.73 M/region). Median spans 6.5 ms (aws-us-east-1) to 91.7 ms (aws-ap-northeast-1); ordering is US-East < US-West < Asia."

### Fig 2 — `fig2_coinbase_latency_cdf.png`
Empirical CDF of observation latency per region (0–250 ms).
- **Supports:** C1, C5. **Caption:** "Per-region latency CDFs are cleanly separated and grouped by geography; US curves dominate Asia curves across the whole distribution."

### Fig 5 — `fig5_edgeRTT_vs_obslatency.png`  ★ headline topology figure
Scatter: median ICMP RTT to the Cloudflare edge (x) vs median observation latency (y), one point per region.
- **Supports:** C7. **Caption:** "Last-mile RTT to the serving Cloudflare edge (1.5–11 ms) does not predict observation latency (6–92 ms): Tokyo has ~2 ms edge RTT yet ~90 ms latency. The bottleneck is exchange-origin→edge backhaul, not the observer's last mile."

### Fig 6 — `fig6_first_observer_share.png`
Share of matched trades each region observed first (30-min window, n=18,566 trades seen by all 6 regions).
- **Supports:** C2. **Caption:** "Matched-trade test: aws-us-east-1 observes 96.3% of trades first; gcp-us-east1 3.5%; Tokyo regions never first."

## Priority B — supporting comparisons

### Fig 4 — `fig4_aws_vs_gcp_by_locality.png`
Grouped bars: AWS vs GCP Coinbase median latency for each co-located region pair (US-East, US-West, Tokyo).
- **Supports:** C6. **Caption:** "AWS leads in US-East and US-West, but the Tokyo pair is a tie — no blanket provider advantage. Pairs are only approximately co-located."

### Fig 3 — `fig3_kraken_median_p95_by_region.png`
Kraken median & p95 per region (4 regions with data).
- **Supports:** C4. **Caption:** "Kraken BTC/USD latency follows the same East < West < Asia ordering; only 4 regions collected Kraken (no GCP-Asia / gcp-us-east1)."

### Fig 8 — `fig8_coinbase_boxplot.png`
Box plot (IQR box, p5–p95 whiskers, <300 ms) of Coinbase latency per region.
- **Supports:** C1, C3. **Caption:** "Distribution shape per region: US regions are both lower and tighter; Asia regions are higher and wider."

### Fig 7 — `fig7_tcp_tls_connect_by_region.png`
Median TCP+TLS connection-setup time to the Coinbase edge per region.
- **Supports:** C11. **Caption:** "Connection setup is ~3–4× slower on GCP (57–82 ms) than AWS (17–24 ms) despite similar ICMP RTT — a (re)connect-time cost, not steady-state latency."

## Recommended additional figure to build for the paper (not auto-generated)

### Fig T — Interdomain topology / ASN-path diagram (from C8)
A simple AS-level diagram derived from `network_probe_results.json[*].asn_paths`:
```
AWS observers:  AS16509 (Amazon) ──▶ AS13335 (Cloudflare) ──▶ Coinbase/Kraken WS edge
GCP observers:  AS15169 (Google) ──▶ AS13335 (Cloudflare) ──▶ Coinbase/Kraken WS edge
```
- **Supports:** C8. **Caption:** "Both exchanges' websocket front-ends sit entirely behind Cloudflare (AS13335); the interdomain path is just cloud-AS → Cloudflare, with no third-party transit. Cross-region latency differences therefore arise inside Cloudflare's anycast transport, not from path diversity."
- Optionally annotate each arrow with median hop count (AWS us-east-1 ≈13 hops; GCP regions ≈4–5 hops) from `hop_counts`.

## Optional time-series figure (requires a second pass over the CSVs)
A latency-vs-time line (hourly median per region) would show diurnal patterns and reconnect spikes; not produced here because it needs an extra full scan of the 9 GB of CSVs. The right tail (reconnect gaps, max 12–28 s) and the ~10–14 reconnects/week (data_quality_report §4) would be visible as occasional spikes.

---
**Reproduce all figures:** `python3 analysis_outputs/plot_all.py` (reads the JSON artifacts and `sample_*.npy` files in this folder).
