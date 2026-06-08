# Teammate Review Summary — Top 5 Impactful Results

_Purpose: a quick, evidence-backed brief for teammate review before pushing the analysis branch.
Authority: `./analysis_outputs/reanalysis/`. Every number here is traceable to the listed source files.
Framing is cautious — associations **in this dataset**, no causal claims._

## The 5 results at a glance

| # | Result | Headline metric | Confidence |
|---|--------|-----------------|------------|
| 1 | Observation lag differs substantially by region | Coinbase median 0 → 85 ms across 6 regions; 3.73M trades (99.7%) matched | High |
| 2 | aws-us-east-1 dominant earliest observer, stable over time | Win rate 0.93 (CB) / 0.98 (KR); fastest in 99.7% of 1-min windows; 28/10,073 flips | High |
| 3 | RTT-only explanation is weak | Spearman(RTT, lag) = −0.03 (p=0.96); RTT-only MAE 32.7 ms ≈ naive 31.9 ms | High |
| 4 | Topology-aware improves lag-magnitude explanation | MAE: topology 8.1 < geography 10.0 ≪ RTT 32.7 ms (Coinbase) | Medium |
| 5 | Cloudflare anycast; DNS/ASN/geo don't explain differences | ASN 13335 all regions; 1 DNS set (share 1.0); same IP → 0/10/80 ms lag | High |

## What these five establish together

In this dataset, geo-distributed observers receive the same exchange updates at materially different times (Result 1),
with a single region (aws-us-east-1) consistently first and a stable ordering (Result 2). The simplest network
explanation — RTT proximity — does not hold (Result 3), partly because the endpoints are Cloudflare anycast, which
makes DNS, endpoint ASN, and endpoint geolocation identical across regions and therefore non-explanatory (Result 5).
A topology-aware view that combines geography with cloud provider and path features is associated with the lowest
lag-prediction error (Result 4). This chain is a coherent, evidence-backed answer to the research question.

## Final self-check (for reviewers)

**1. The final top 5 results:** (1) lag differs by region; (2) aws-us-east-1 dominant and stable earliest observer;
(3) RTT-only is weak; (4) topology-aware improves lag-magnitude explanation over RTT-only and modestly over
geography-only; (5) Cloudflare anycast means DNS/ASN/geo do not by themselves explain the differences.

**2. The strongest single result:** Result 1 (lag differs substantially by region). It is the direct answer to the
research question, has the strongest numerical backing (3.73M matched Coinbase trades, 99.7% coverage, clear ordering),
is reproducible from `matched_message_lag_stats.csv`, and carries the least interpretive risk.

**3. The weakest of the top 5 and why it is still included:** Result 4 (topology-aware improvement), rated Medium. Its
edge over geography-only is modest (~19% MAE) and, for naming the single earliest observer, topology-aware ties the
US-East-origin geography heuristic (both ~99%) because the winner is near-constant. It is still included because it is
the explicit head-to-head baseline comparison the research question asks for, and its advantage over RTT-only is large
(~75% lower MAE) and robust.

**4. Which result best supports the project hypothesis:** Results 3 and 4 together. The hypothesis is that
topology-aware evidence should outperform geography-only and RTT-only baselines; Result 3 shows RTT-only is weak and
Result 4 shows the topology-aware model has the lowest lag-prediction error — jointly the strongest support, with the
honest caveat that geography already captures the coarse ordering.

**5. Whether these files are safe to include in the analysis branch:** Yes. The four deliverables in
`impact_results/` (this summary, `top_5_impactful_results.md`, `top_5_impactful_results.docx`,
`top_5_results_table.csv`) contain no new or unsupported claims, no causal language, and every metric traces to an
authoritative file under `./analysis_outputs/reanalysis/`. No files under `./Data/` or `./scripts/` were modified and
no collection/deployment scripts were run.

## Results we should NOT highlight (and why)

- **Geo-distance-to-endpoint correlation (Spearman +0.43, p=0.40):** weak, not significant, and based on distance to
  the misleading anycast endpoint.
- **Absolute latency as a cross-exchange comparison:** Kraken's baseline (~44 ms) and Coinbase's (~6.5 ms) differ by
  exchange-internal event-time semantics; use relative lag instead.
- **ASN-path-change counts as standalone proof of an instability effect:** consistent-with only, with n=6 regions.
- **Single-winner prediction accuracy as a topology-vs-geography differentiator:** topology and geography tie at ~99%
  (near-constant winner); redundant with Result 2.
- **gcp-us-east1 network statistics in isolation:** truncated probe coverage (~1/6) and no chrony → low confidence.

## Caveats to repeat in the report

- Single 7-day window, one symbol (BTC-USD), two exchanges — no generalization claimed.
- Clock sync is microsecond-scale; millisecond differences are sound, sub-100-µs ordering is not. gcp-us-east1 has no
  chrony file.
- Kraken covers 4 of 6 regions (no East-Asia Kraken). 
- RTT/traceroute reach the Cloudflare anycast edge, not the data origin.
- All statements are associations in this dataset; we do not infer causation.
