# Final Figures and Tables Guide
## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

All PNG files are in `analysis_outputs/plots/`. Figures are ordered by recommended priority for a final report.

Color convention: **orange = AWS, blue = GCP.**

---

## Priority A — Core narrative (recommended for inclusion)

### Figure 1 — `fig1_coinbase_median_p95_by_region.png`

**What it shows:** Bar chart of Coinbase BTC-USD observation-latency median (solid) and p95 (lighter) per region, sorted by ascending median. Values annotated on bars.

**Claims supported:** C1, C3.

**Suggested caption:** "Coinbase BTC-USD observation latency (median and 95th percentile) by region over a seven-day run (n ≈ 3.73 million rows per region). Regions are sorted by ascending median latency. Orange bars represent AWS instances; blue bars represent GCP instances. The monotonic increase from US-East to Asia is consistent across both summary statistics."

**Interpretation note:** The ranking holds at both the median and p95 level simultaneously, making it robust across the distribution. The two Tokyo-region bars (rightmost) differ by approximately 1.7 ms at the median; this small gap should not be over-emphasized in the caption.

---

### Figure 2 — `fig2_coinbase_latency_cdf.png`

**What it shows:** Empirical CDF of Coinbase observation latency per region, plotted from 0 to 250 ms (cropping the extreme right tail for visual clarity). Line styles vary by region.

**Claims supported:** C1, C5.

**Suggested caption:** "Empirical cumulative distribution functions of Coinbase BTC-USD observation latency by region (0–250 ms range shown). CDFs are clearly separated and grouped geographically: all four US-region curves lie below both Asia-region curves across the entire displayed range. The two Tokyo-region CDFs nearly overlap."

**Interpretation note:** The CDF view confirms that the median ranking in Figure 1 is not an artifact of distribution shape — the stochastic ordering holds across the bulk of the distribution.

---

### Figure 5 — `fig5_edgeRTT_vs_obslatency.png` ★ Headline topology figure

**What it shows:** Scatter plot with one point per region. X-axis: median ICMP RTT to the Coinbase Cloudflare edge (ms). Y-axis: median Coinbase observation latency (ms). Points are labeled by region name.

**Claims supported:** C7.

**Suggested caption:** "Median ICMP round-trip time to the Coinbase Cloudflare edge versus median Coinbase observation latency, for each of six observer regions. Edge RTT is small in every region (1.49–11.05 ms) and is uncorrelated with observation latency (Spearman ρ ≈ 0). The two Tokyo observers have among the lowest edge RTTs (~2.2–2.3 ms) but the highest observation latencies (~90 ms), while gcp-us-east1 has the highest edge RTT (11.05 ms) but the second-lowest observation latency (16.76 ms). This decoupling indicates that the dominant latency component is the feed's path from the exchange origin to each regional Cloudflare edge, not the observer's local last-mile hop."

**Interpretation note:** This is the key topological finding. The figure should not be interpreted as evidence that lower edge RTT causes higher observation latency — the near-zero Spearman correlation simply means RTT provides no information about observation latency rank.

---

### Figure 6 — `fig6_first_observer_share.png`

**What it shows:** Bar chart of the percentage of matched Coinbase trades for which each region was the first observer, within a 30-minute window (n = 18,566 trades seen by all six regions).

**Claims supported:** C2.

**Suggested caption:** "Share of matched Coinbase BTC-USD trades observed first by each region, over a 30-minute window (2026-05-23T00:00–00:30 UTC; n = 18,566 trades, each observed by all six regions). aws-us-east-1 was the first observer for 96.35% of trades; gcp-us-east1 for 3.55%. Both Tokyo-region observers were first for zero trades in this window."

**Interpretation note:** This is a matched-pair result for one window only. It confirms the full-week ranking (Figure 1) in a controlled way but cannot be generalized to every trade across the full seven-day run.

---

## Priority B — Supporting comparisons

### Figure 4 — `fig4_aws_vs_gcp_by_locality.png`

**What it shows:** Grouped bar chart with three cluster groups (US-East, US-West, Tokyo), each showing the AWS and GCP median observation latency for the approximately co-located region pair.

**Claims supported:** C6.

**Suggested caption:** "Coinbase median observation latency for approximately co-located AWS (orange) and GCP (blue) region pairs. AWS leads in the US-East pair (~10.3 ms difference) and US-West pair (~14.6 ms, full week); the Tokyo pair is effectively tied (~1.7 ms, with GCP marginally faster). The dataset does not support a general claim of provider-level advantage for either AWS or GCP. Note that pairs are geographically approximate, not co-located."

**Interpretation note:** Do not use this figure to conclude "AWS is faster than GCP." The US-West pair reverses in a 30-minute matched window, and the Tokyo difference is small. The US-East difference is the most robust finding.

---

### Figure 3 — `fig3_kraken_median_p95_by_region.png`

**What it shows:** Bar chart of Kraken BTC/USD observation-latency median and p95 per region, for the four regions with Kraken data, sorted by ascending median.

**Claims supported:** C4.

**Suggested caption:** "Kraken BTC/USD observation latency (median and 95th percentile) by region, for the four of six regions where Kraken data was collected (n ≈ 352,000 rows per region). gcp-asia-northeast1 and gcp-us-east1 have no Kraken data. The geographic ordering mirrors Coinbase: US-East < US-West < Asia."

**Interpretation note:** This figure is inherently incomplete — two regions are absent. The caption must note the missing regions. The aws-us-west-2 vs gcp-us-west1 gap (~8.3 ms) cannot be used for an AWS-vs-GCP conclusion in isolation.

---

### Figure 8 — `fig8_coinbase_boxplot.png`

**What it shows:** Box plots of Coinbase observation latency per region (IQR box, p5–p95 whiskers), capped at 300 ms for readability.

**Claims supported:** C1, C3.

**Suggested caption:** "Box plots of Coinbase BTC-USD observation latency by region (boxes show interquartile range; whiskers show 5th–95th percentile; values above 300 ms excluded for scale). US-region distributions are lower and narrower; Asia-region distributions are higher and wider, reflecting greater variability alongside higher latency."

**Interpretation note:** The right-tail truncation (above 300 ms) removes reconnect-window artifacts for display purposes. The true p99 values range from 184 ms (aws-us-east-1) to 300 ms (gcp-asia-northeast1); the true maximum values are 12–28 seconds (reconnect windows).

---

### Figure 7 — `fig7_tcp_tls_connect_by_region.png`

**What it shows:** Bar chart of median TCP+TLS connection-setup time to the Coinbase edge per region, sorted by ascending value.

**Claims supported:** C11.

**Suggested caption:** "Median TCP+TLS connection-setup time to the Coinbase Cloudflare edge by region. AWS regions (orange) require 17–24 ms; GCP regions (blue) require 57–82 ms. In the Tokyo pair, where ICMP edge RTTs are comparable (~2.2–2.3 ms for both), the GCP setup time is approximately 3.3× longer. This is a connection-setup cost only — it is incurred at each reconnect (~10–14 per week) and does not affect steady-state observation latency. The gcp-us-east1 value is based on approximately 29 hours of probe data."

**Interpretation note:** This figure should not be cited as evidence for observation-latency differences. TCP/TLS setup time and steady-state streaming latency are separate phenomena.

---

## Recommended Additional Figure (not generated automatically)

### Figure T — Interdomain Topology Diagram

A simple AS-level diagram showing the routing structure observed via traceroute, based on the dominant ASN paths in `network_probe_results.json`:

```
AWS observer (AS16509) ──► Cloudflare AS13335 ──► Coinbase / Kraken WS endpoint
GCP observer (AS15169) ──► Cloudflare AS13335 ──► Coinbase / Kraken WS endpoint
```

Annotate each arrow with:
- Median hop count (AWS: 9–13 hops; GCP: 4–5 hops for full-week regions)
- Representative ASN path strings (e.g., "16509 > 13335 > 13335")

**Claims supported:** C8.

**Suggested caption:** "AS-level interdomain topology observed via traceroute from all six observer regions. Both exchanges' WebSocket endpoints are fully fronted by Cloudflare AS13335. All paths traverse only the cloud provider's own AS (AWS AS16509 or GCP AS15169) before entering Cloudflare's network. No third-party transit ASes appear in any dominant path. Cross-region latency differences arise within Cloudflare's anycast delivery from the exchange origin to each regional edge, not from diverse third-party routing."

**Construction:** Can be built from `network_probe_results.json` → `asn_paths` field. Use top path per region for annotation.

---

## Region Comparison Table

The file `region_comparison.csv` contains a consolidated per-region table suitable for direct use in a report. Key columns:

| Column | Description |
|---|---|
| `coinbase_median_ms` | Median Coinbase observation latency |
| `coinbase_p95_ms` | 95th percentile |
| `coinbase_p99_ms` | 99th percentile |
| `kraken_median_ms` | Median Kraken latency (blank if missing) |
| `edge_ping_rtt_median_ms_coinbase` | Median ICMP RTT to Coinbase edge |
| `tcp_tls_connect_median_ms_coinbase` | Median TCP+TLS connect time |
| `traceroute_hop_count_median` | Median hop count to Coinbase edge |
| `coinbase_duration_hours` | Feed coverage duration |

Note for tables: All Kraken cells for gcp-asia-northeast1 and gcp-us-east1 are empty (no data). The `probe_t_max` for gcp-us-east1 (2026-05-24T04:47Z) shows its probe is ~29 h, unlike the ~168 h of other regions.
