# Top 5 Most Impactful Results

_Source of truth: `./analysis_outputs/reanalysis/`. All metrics below were verified against the
listed CSV/JSON/Markdown outputs. Language is deliberately cautious: findings describe associations
**in this dataset** (one 7-day run, BTC-USD, Coinbase + Kraken) and do not assert causation._

**Best result for opening the report:**
In this dataset, cloud observers in different regions received the same exchange market-data updates at
substantially different times — a median of 0 ms at aws-us-east-1 versus ~85 ms at the slowest region for
Coinbase — and a topology-aware explanation (geography category plus cloud provider and path features) is
associated with lower lag-prediction error than either a geography-only or an RTT-only explanation.

---

## Result 1 — Observation lag differs substantially by observer region

**Result title:** Matched-message observation lag differs substantially across regions (Coinbase and Kraken).

**One-sentence takeaway:** For the same exchange update, regions observe it tens of milliseconds apart, with a
clear and repeatable ordering in this dataset.

**Why it matters:** This is the direct empirical answer to the research question — it establishes that
geo-distributed observers do *not* receive centralized-exchange updates simultaneously, which is the premise the
rest of the analysis explains.

**Evidence:** Matching identical updates by exchange `trade_id`, 3,729,023 Coinbase trades (99.7% of unique trades)
were seen by all 6 regions and 351,677 Kraken trades (99.8%) by all 4 available regions. Relative lag is measured
against the earliest observer of each update, so it is a within-update comparison.

**Metrics:** Coinbase median relative lag (ms): aws-us-east-1 0.0, gcp-us-east1 10.4, aws-us-west-2 38.3,
gcp-us-west1 52.8, gcp-asia-northeast1 80.1, aws-ap-northeast-1 85.4 (p95 6.5–117 ms). Kraken median relative lag (ms):
aws-us-east-1 0.0, aws-us-west-2 37.4, gcp-us-west1 44.6, aws-ap-northeast-1 72.9.

**Files used:** `matched_message_lag_stats.csv`, `revised_region_comparison.csv`,
`matched_analysis_summary.json`, `plots/relative_lag_cdf_by_region.png`,
`plots/relative_lag_boxplot_by_region.png`.

**How it answers the research question:** It confirms the core phenomenon — regional observers see the same updates
at different times — and quantifies the spread, giving the dependent variable that the explanation models target.

**Confidence:** High.

**Limitation:** One 7-day window, one symbol (BTC-USD), two exchanges; clock sync (chrony) is microsecond-scale so
millisecond differences are reliable but sub-100-µs ordering is not. Kraken covers only 4 regions.

**Safe report wording:** "In this dataset we observe that relative observation lag differs substantially by region,
spanning roughly 0 to 85 ms (Coinbase median) across observers for the same matched update."

**What NOT to claim:** Do not claim these magnitudes generalize to other symbols, exchanges, or time periods, or
that any region is "always" faster.

---

## Result 2 — aws-us-east-1 is the dominant earliest observer, and the ordering is stable over time

**Result title:** aws-us-east-1 was the earliest observer for the large majority of updates, with a stable fastest observer across time windows.

**One-sentence takeaway:** One region (aws-us-east-1) is first for the vast majority of updates throughout the run,
and the fastest observer rarely changes.

**Why it matters:** Stability means the lag ordering is a structural property of the measurement setup, not random
noise — which justifies modeling it with network/topology features rather than treating it as jitter.

**Evidence:** aws-us-east-1 has the earliest arrival for the large majority of matched updates and dominates almost
all time windows; fastest-observer changes between adjacent windows are rare.

**Metrics:** Tie-inclusive earliest-observer win rate: Coinbase 0.930, Kraken 0.980. Share of 1-minute windows won by
aws-us-east-1: Coinbase 0.997, Kraken 0.995 (5-minute: 0.9985 / 0.9950). Fastest-observer changes: Coinbase 28 of
10,073 one-minute windows (4 of 2,015 five-minute windows); Kraken 52 of 10,068 (8 of 2,015).

**Files used:** `earliest_observer_win_rates.csv`, `matched_analysis_summary.json`,
`plots/earliest_observer_win_rate.png`, `plots/dns_or_path_change_timeline.png`.

**How it answers the research question:** It shows the "who observes first" answer is consistent and stable, so the
remaining question — *why* this region leads — is well-posed and worth explaining with topology evidence.

**Confidence:** High.

**Limitation:** Stability is specific to this run; rare transient flips do occur. The dominance of one region also
makes single-winner prediction an easy target (see Result 4).

**Safe report wording:** "In this dataset, aws-us-east-1 was the earliest observer for ~93% (Coinbase) and ~98%
(Kraken) of matched updates and was fastest in ~99.7% of one-minute windows, indicating a stable ordering."

**What NOT to claim:** Do not claim aws-us-east-1 is inherently or universally fastest; this reflects this feed's
origin and this collection window.

---

## Result 3 — RTT to the endpoint is a weak, near-zero predictor of observation lag

**Result title:** RTT-only explanation is weak and not equivalent to market-data observation latency.

**One-sentence takeaway:** Round-trip time to the measured endpoint is essentially uncorrelated with observation lag,
and an RTT-only model is no better than predicting the mean.

**Why it matters:** It refutes the simplest competing explanation (RTT proximity) and motivates a topology-aware view;
it also explains a counter-intuitive pattern that a naive RTT reading would get backwards.

**Evidence:** Across regions, RTT rank does not track lag rank; the relationship is non-monotonic. The clearest case:
the East-Asia regions have among the *lowest* RTT to the endpoint (~2.2–2.3 ms) yet the *highest* observation lag
(~80–85 ms), because the endpoints are Cloudflare anycast and ICMP reaches a nearby edge rather than the data origin.

**Metrics:** Spearman(RTT median, relative lag) = −0.029 (p = 0.96, n = 6 regions, Coinbase); window-pooled Spearman
= −0.083 (n = 60,438). RTT-only lag-prediction MAE = 32.7 ms versus naive-mean baseline 31.9 ms (Coinbase, time-split
test). RTT-only earliest-observer accuracy = 73.4% (Coinbase), 52.3% (Kraken).

**Files used:** `rtt_correlation_results.csv`, `baseline_prediction_results.csv`,
`revised_region_comparison.csv`, `plots/rtt_vs_relative_lag_scatter.png`.

**How it answers the research question:** It directly tests the RTT-only hypothesis and shows RTT alone does not
explain the observed lag, distinguishing it from the topology-aware explanation.

**Confidence:** High.

**Limitation:** RTT was measured by ICMP/ping to the anycast endpoint, not to the (hidden) data origin; with 6 regions
the region-level correlation has low statistical power, though the window-pooled correlation (n≈60k) agrees.

**Safe report wording:** "In this dataset, RTT to the endpoint is essentially uncorrelated with observation lag
(Spearman ≈ −0.03) and an RTT-only model performs no better than predicting the mean; RTT is not equivalent to
market-data observation latency here."

**What NOT to claim:** Do not claim RTT "causes" or "does not cause" latency; report only the weak association and the
anycast confounder.

---

## Result 4 — Topology-aware features improve lag-magnitude explanation over RTT-only and modestly over geography-only

**Result title:** A topology-aware explanation outperforms RTT-only outright and improves on geography-only for lag magnitude.

**One-sentence takeaway:** Adding cloud provider and path/hop features on top of geography yields the lowest
lag-prediction error, while RTT-only lags far behind.

**Why it matters:** This is the central test of the project hypothesis — that topology-aware evidence explains more
variation than geography-only or RTT-only baselines.

**Evidence:** Using a time-based 70/30 train/test split, three baselines were compared for predicting per-region,
per-window relative lag. The topology-aware model (geography category + provider + window RTT + hop count) has the
lowest error; RTT-only is close to the naive baseline. Within a single geography, cloud provider separates the
ordering (US-East: AWS 0.0 ms vs GCP 10.4 ms; US-West: AWS 38.3 ms vs GCP 52.8 ms), which geography-only cannot resolve.

**Metrics:** Coinbase lag-prediction MAE (ms): topology-aware 8.1 < geography-only 10.0 ≪ RTT-only 32.7 ≈ naive-mean
31.9. Kraken MAE (ms): topology-aware 4.5 < geography-only 5.2 ≪ RTT-only 20.8. Improvement of topology-aware over
geography-only ≈ 19% (Coinbase); over RTT-only ≈ 75%.

**Files used:** `baseline_prediction_results.csv`, `baseline_comparison.md`,
`revised_region_comparison.csv`, `plots/baseline_accuracy_comparison.png`,
`plots/geography_vs_lag_summary.png`.

**How it answers the research question:** It is the head-to-head comparison the question asks for and supports the
hypothesis that a topology-aware explanation explains more lag variation in this dataset.

**Confidence:** Medium.

**Limitation:** The improvement over geography-only is modest (~19% MAE); with only 6 regions the feature set is
small, so the topology-aware gain is meaningful but not dramatic. For identifying the single earliest observer,
topology-aware (99.1%) ties the US-East-origin geography heuristic (99.1%) because the winner is near-constant — the
clear separation is in lag *magnitude*, not in naming the winner.

**Safe report wording:** "In this dataset, a topology-aware model is associated with lower relative-lag prediction
error (Coinbase MAE 8.1 ms) than geography-only (10.0 ms) and substantially lower than RTT-only (32.7 ms), consistent
with the hypothesis that topology-aware evidence explains more of the lag variation."

**What NOT to claim:** Do not claim topology features "cause" lower latency or that the topology-aware model is
decisively better than geography-only for every task — for winner identification they are tied.

---

## Result 5 — Endpoints are Cloudflare anycast; DNS/endpoint ASN/geolocation do not by themselves explain the differences

**Result title:** Cloudflare-anycast endpoints mean DNS, endpoint ASN, and endpoint geolocation are identical across regions and do not explain the lag differences.

**One-sentence takeaway:** Every region resolves the same Cloudflare anycast endpoints, so DNS endpoint selection and
endpoint ASN/geolocation are constant and cannot account for the regional lag spread.

**Why it matters:** It removes a tempting but incorrect explanation (different endpoints / different ASNs) and explains
*why* RTT and endpoint geolocation are misleading here — both describe the nearest anycast edge, not the data origin.

**Evidence:** All regions resolve the market-data hostnames to the same Cloudflare IP set with a single distinct DNS
answer set per region (dominant share 1.0) that does not change during the run; the endpoint ASN is AS13335
(Cloudflare) for every region. The connected IP differs between two Cloudflare addresses but is uncorrelated with lag
(e.g., 172.64.151.78 is the dominant peer IP for aws-us-east-1 at 0 ms, gcp-us-east1 at 10.4 ms, and
gcp-asia-northeast1 at 80.1 ms). Fastest-observer changes rarely coincide with path changes, and DNS never changed.

**Metrics:** `dns_dominant_share` = 1.0 and `dns_stability_distinct_sets` = 1 for all regions; `endpoint_asn` = 13335
for all regions. Fastest-observer change events: Coinbase 28 (1 near a path change, 4 with an RTT crossover); Kraken 52
(0 near a path change, 26 with an RTT crossover); DNS answer sets: 0 changes across the run.

**Files used:** `dns_endpoint_comparison.csv`, `dns_path_event_analysis.csv`,
`topology_dns_analysis.md`, `topology_dns_summary.json`, `revised_region_comparison.csv`.

**How it answers the research question:** It rules out DNS/endpoint-ASN/geolocation as the source of the differences,
sharpening the explanation toward access-path/provider/topology factors and clarifying why simpler signals mislead.

**Confidence:** High (for the anycast/DNS-identical finding); Medium (for the fastest-observer-change association,
which rests on few events).

**Limitation:** Traceroutes terminate at the Cloudflare anycast edge, so the origin-side path is unobserved; the
fastest-observer-change cross-referencing uses a coarse ±1-window check with only 28/52 events.

**Safe report wording:** "In this dataset, all regions resolved the same Cloudflare anycast endpoints (AS13335) with a
stable, identical DNS answer set, so DNS endpoint selection and endpoint ASN/geolocation do not by themselves explain
the observed regional lag differences, and fastest-observer changes are not consistently associated with DNS or path
changes."

**What NOT to claim:** Do not claim DNS or path changes "caused" (or prevented) fastest-observer changes, and do not
treat endpoint geolocation (San Francisco) as the true data origin.

---

## Results we should NOT highlight

- **Geo-distance-to-endpoint correlation with lag (Spearman +0.43, p = 0.40, n = 6).** Weak, not statistically
  significant, and based on distance to the *anycast* endpoint (San Francisco), which is itself misleading. The useful
  geography signal is the 3-level category, not this distance — highlighting the raw correlation would confuse readers.
- **Absolute observation latency magnitudes as a cross-exchange comparison.** Kraken's absolute latency baseline
  (~44 ms at aws-us-east-1) differs from Coinbase's (~6.5 ms) due to exchange-internal event-time semantics, so
  absolute numbers are not comparable across exchanges; relative lag is the metric to feature.
- **Per-region ASN-path-change counts as a standalone "instability explains lag" result.** aws-ap-northeast-1 shows
  high path churn (3,027 events) and is also slowest, but with 6 regions this is consistent-with, not evidence-of, a
  path-instability effect — too caveated to headline.
- **Earliest-observer single-winner prediction accuracy as a topology-vs-geography differentiator.** Topology-aware and
  the US-East-origin geography heuristic tie at ~99% because the winner is near-constant; this is redundant with the
  stability result and does not distinguish the explanations.
- **gcp-us-east1 RTT/topology statistics in isolation.** Its probe collection is truncated (~1/6 coverage) and it has
  no chrony file, so its network-feature numbers are low-confidence and should not be highlighted on their own.
