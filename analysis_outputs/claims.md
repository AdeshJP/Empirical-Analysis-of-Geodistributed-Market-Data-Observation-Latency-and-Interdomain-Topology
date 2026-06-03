# Empirical Claims — Geodistributed Market-Data Observation Latency

Run: `final-week-20260522-164156` · Symbol: **BTC-USD / BTC/USD** · Window: 2026-05-22T23:46Z → 2026-05-29T23:52Z (~168 h / 7 days) · 6 observers (3 AWS, 3 GCP).

**Definition used throughout:** *observation latency* = `arrival_time_unix_ns − exchange_event_time`, i.e. how long after the exchange's own stated event timestamp the observer received the message. Because `exchange_event_time` is set by the exchange and is identical for a given `trade_id` across all regions, per-region latency distributions are directly comparable (clock sync audited in C9). All percentiles are exact (computed over every row, not sampled).

Every metric below is reproducible from `market_latency_results.json`, `network_probe_results.json`, `matched_pairs_results.json`, and `region_comparison.csv` in this folder.

---

## C1 — Coinbase observation-latency ranking across regions
**Claim:** For Coinbase BTC-USD, regions rank by median observation latency as: aws-us-east-1 (6.49 ms) < gcp-us-east1 (16.76 ms) < aws-us-west-2 (45.13 ms) < gcp-us-west1 (59.78 ms) < gcp-asia-northeast1 (89.97 ms) < aws-ap-northeast-1 (91.71 ms).
**Evidence:** Median / p95 / p99 ms — aws-us-east-1: 6.49 / 47.63 / 184.80; gcp-us-east1: 16.76 / 66.50 / 258.78; aws-us-west-2: 45.13 / 86.78 / 186.42; gcp-us-west1: 59.78 / 102.88 / 205.01; gcp-asia-northeast1: 89.97 / 149.17 / 300.18; aws-ap-northeast-1: 91.71 / 156.61 / 296.62. Each region n ≈ 3.73 M rows (within 0.1% of each other).
**Files used:** `market_latency_results.json`, `region_comparison.csv`, `plots/fig1_coinbase_median_p95_by_region.png`, `plots/fig2_coinbase_latency_cdf.png`.
**Interpretation:** The ordering is monotonic from US-East → US-West → Asia, consistent with increasing network/backhaul distance from the Coinbase origin (served via Cloudflare; see C7/C8). The ranking holds at the median, p95, and p99 simultaneously.
**Confidence:** High.
**Limitation:** Ranks are medians of full distributions; the two US-West regions and the two Asia regions are close enough that their *relative* order can swap in short windows (see C6). Latency includes exchange-side publish time, not pure network transit.

## C2 — aws-us-east-1 is the earliest observer on a per-trade basis
**Claim:** In a matched-trade test, aws-us-east-1 observed the same Coinbase trade first for **96.3%** of trades; gcp-us-east1 was first for 3.5%; all other regions essentially never first.
**Evidence:** 30-min window 2026-05-23T00:00–00:30Z; **all 6 regions captured the identical 18,566 trades**; first-observer counts: aws-us-east-1 17,888 (96.35%), gcp-us-east1 659 (3.55%), gcp-us-west1 19 (0.10%), aws-ap / aws-us-west-2 / gcp-asia 0. Median per-trade lead of aws-us-east-1 over Asia regions ≈ 89 ms.
**Files used:** `matched_pairs_results.json`, `plots/fig6_first_observer_share.png`.
**Interpretation:** Confirms C1 with a true paired test (same `trade_id`, so identical event time). Because every region saw all 18,566 trades, the comparison is not confounded by differing trade sets.
**Confidence:** High (within the tested window).
**Limitation:** Tested on one 30-min window, not the full week. The full-week medians (C1) agree with this ordering.

## C3 — The two Tokyo-region observers are the slowest for Coinbase
**Claim:** gcp-asia-northeast1 (median 89.97 ms) and aws-ap-northeast-1 (median 91.71 ms) are the slowest-observing regions for Coinbase, ~14× the median of aws-us-east-1.
**Evidence:** Medians above; both also have the highest p95 (149.17 / 156.61 ms) and p99 (300.18 / 296.62 ms). Both never observed a matched trade first (C2).
**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, `plots/fig1...png`.
**Interpretation:** Consistent with Tokyo being farthest (by feed backhaul) from the US-resident Coinbase origin.
**Confidence:** High.
**Limitation:** The two Tokyo regions are statistically very close (≈1.7 ms median apart); see C6 — do not over-rank one Tokyo region above the other.

## C4 — Kraken observation-latency ranking (4 regions with data)
**Claim:** For Kraken BTC/USD, of the 4 regions that collected it: aws-us-east-1 (median 44.05 ms) < aws-us-west-2 (81.21 ms) < gcp-us-west1 (89.53 ms) < aws-ap-northeast-1 (116.73 ms).
**Evidence:** Median / p95 / p99 ms — aws-us-east-1: 44.05 / 73.36 / 125.13; aws-us-west-2: 81.21 / 107.71 / 135.58; gcp-us-west1: 89.53 / 112.90 / 146.67; aws-ap-northeast-1: 116.73 / 142.51 / 171.36. Each n ≈ 352 k rows (within 0.1%).
**Files used:** `market_latency_results.json`, `plots/fig3_kraken_median_p95_by_region.png`.
**Interpretation:** Same geographic ordering as Coinbase (East < West < Asia). Kraken's absolute latencies are higher than Coinbase's in every shared region.
**Confidence:** Medium — only 4 of 6 regions have Kraken data (gcp-asia-northeast1 and gcp-us-east1 have **no Kraken CSV**), so no GCP-Asia point and no full AWS-vs-GCP Asia comparison for Kraken.
**Limitation:** Missing Kraken in 2 regions; Kraken event-time semantics may differ from Coinbase, so cross-exchange absolute comparison is not made here beyond noting it.

## C5 — US-region observers see Coinbase earlier than Asia-region observers
**Claim:** All four US-region observers have lower median Coinbase observation latency (6.49–59.78 ms) than both Asia-region observers (89.97, 91.71 ms); the slowest US region is still ~30 ms below the fastest Asia region.
**Evidence:** US medians {6.49, 16.76, 45.13, 59.78}; Asia medians {89.97, 91.71}. max(US)=59.78 ms < min(Asia)=89.97 ms — clean separation with no overlap. Same direction for Kraken where data exists (aws-us-east-1 44.05 / aws-us-west-2 81.21 vs aws-ap 116.73).
**Files used:** `market_latency_results.json`, `region_comparison.csv`.
**Interpretation:** Reflects proximity to the (US-resident) exchange origin behind Cloudflare, **not** an intrinsic property of "US cloud infrastructure." This is a statement about where the *exchange* lives relative to the observer.
**Confidence:** High (for these specific exchanges, which are US-origin).
**Limitation:** Both exchanges studied are US-origin; the finding would likely invert for an Asia-origin exchange. Do not generalize to "US data centers are faster."

## C6 — AWS vs GCP: no blanket winner; AWS leads in 2 of 3 co-located pairs for Coinbase
**Claim:** Comparing co-located region pairs for Coinbase median latency: US-East AWS 6.49 ms vs GCP 16.76 ms (AWS faster by 10.3 ms); US-West AWS 45.13 ms vs GCP 59.78 ms (AWS faster by 14.6 ms); Tokyo AWS 91.71 ms vs GCP 89.97 ms (GCP faster by 1.7 ms — effectively tied). AWS is faster in 2 of 3 pairs; the Asia pair is a statistical tie.
**Evidence:** Medians above (`region_comparison.csv`, `plots/fig4_aws_vs_gcp_by_locality.png`). In the matched 30-min window the US-West pair actually flips (gcp-us-west1 59.24 ms ≤ aws-us-west-2 59.89 ms), showing the West pair is not robustly separated.
**Files used:** `market_latency_results.json`, `matched_pairs_results.json`, `plots/fig4...png`.
**Interpretation:** A provider-level latency advantage is **not** supported overall; differences are dominated by region placement and per-pair routing, and at least one pair is a tie/flip.
**Confidence:** Medium.
**Limitation:** "Co-located" pairs are only approximately co-located (e.g. AWS us-east-1 N. Virginia vs GCP us-east1 S. Carolina), so part of any gap is geography, not provider. Explicitly: **the data does NOT support "AWS is faster than GCP."**

## C7 — Last-mile RTT to the Cloudflare edge does not predict observation latency
**Claim:** Median ICMP RTT from each observer to the Coinbase Cloudflare edge is small everywhere (1.49–11.05 ms) and is uncorrelated with observation latency; e.g. Tokyo observers have ~2.2–2.3 ms edge RTT yet ~90 ms observation latency, while aws-us-east-1 has 1.49 ms RTT and 6.49 ms latency.
**Evidence:** Edge ping medians (Coinbase): aws-us-east-1 1.49, gcp-asia-northeast1 2.20, aws-ap-northeast-1 2.35, aws-us-west-2 5.35, gcp-us-west1 7.60, gcp-us-east1 11.05 ms — this ordering differs from the latency ordering in C1. Packet loss median 0% in all regions.
**Files used:** `network_probe_results.json`, `plots/fig5_edgeRTT_vs_obslatency.png`.
**Interpretation:** Cloudflare's anycast edge is physically near every observer, so the dominant latency component is the **exchange-origin → regional-edge backhaul of the live feed**, not the observer's last mile. This is the central topological finding.
**Confidence:** High.
**Limitation:** The exact origin→edge path/distance is inferred, not directly measured; observation latency also includes exchange-side publish time.

## C8 — Interdomain path is flat: cloud AS → Cloudflare AS13335; both exchanges sit entirely behind Cloudflare
**Claim:** Traceroutes from every region terminate in Cloudflare AS13335; AWS regions show paths `AS16509 (Amazon) → AS13335`, GCP regions show `AS15169 (Google) → AS13335`. No third-party transit AS appears, and all endpoint IPs for both Coinbase and Kraken are announced by AS13335.
**Evidence:** Dominant `asn_path`s — aws-us-east-1: `16509 > 16509 > 13335 > 13335`; aws-us-west-2: `16509 > 13335 > 13335`; gcp-asia-northeast1: `15169 > 15169 > 13335 > 13335 > 13335`; gcp-us-west1: `15169 > 13335 > 13335 > 13335`. All `endpoint_geolocation` and `origin_asn` records report `AS13335 Cloudflare, Inc.` Median traceroute hop counts 4–13 depending on region.
**Files used:** `network_probe_results.json` (`asn_paths`, `origin_asn`, `geolocation`).
**Interpretation:** Both exchanges' websocket front-ends are fronted by Cloudflare, so cross-region differences are governed by Cloudflare's internal/backbone transport to each regional edge plus the observer cloud's egress — not by diverse third-party transit.
**Confidence:** High.
**Limitation:** Traceroute middle hops are largely RFC6598/anonymized inside the cloud fabric (empty ASNs), so intra-cloud topology is partially opaque; ASN inference comes from the probe's own cache.

## C9 — Clock synchronization is good enough for millisecond cross-region comparison
**Claim:** At end-of-run, every observer's chrony RMS offset is sub-millisecond (≤ ~0.1 ms), so the ms-scale latency differences in C1–C6 are not clock artifacts.
**Evidence:** End-of-run RMS offset — aws-ap-northeast-1 1.35 µs, aws-us-east-1 7.0 µs, aws-us-west-2 3.6 µs, gcp-asia-northeast1 11.1 µs, gcp-us-west1 97.3 µs. AWS observers use the AWS Time Sync service (ref 169.254.169.123, stratum 4); GCP observers use external stratum-3 NTP. Zero rows across all 12 market-data files have negative observation latency (would indicate gross clock skew).
**Files used:** `chrony_tracking.txt` (per region), `market_latency_results.json` (`negative_latency_count`=0 everywhere).
**Interpretation:** Sub-ms sync vs latency differences of 10–90 ms ⇒ clock error is negligible for the cross-region claims.
**Confidence:** High.
**Limitation:** chrony_tracking.txt captures only two snapshots (start, end). At start, the GCP nodes had not yet converged (root dispersion ~28 s, skew 1e6 ppm) — only the end snapshot is trustworthy; intra-week drift between snapshots is unobserved. gcp-us-east1 has **no chrony file at all** (see C10), so its clock quality is unverified.

## C10 — Data completeness is high for Coinbase; gcp-us-east1 is partially instrumented
**Claim:** All 6 Coinbase feeds are complete (≈3.73 M rows each, full ~168 h, 0 parse failures, 0 negative latencies). However gcp-us-east1 is missing its Kraken CSV, metadata.json, chrony_tracking.txt, ASN/geolocation caches, stdout logs, and its `network_probe.jsonl` stops after ~29 h.
**Evidence:** Coinbase counts {3.73 M ±0.1%}; `duration_hours` ≈ 168.0 for all; `parse_failures`=0 and `negative_latency_count`=0 for all 9 present CSVs. gcp-us-east1 probe `t_min`=2026-05-22T23:45Z, `t_max`=2026-05-24T04:47Z (~29 h) vs ~168 h elsewhere; Kraken CSV absent in gcp-us-east1 **and** gcp-asia-northeast1.
**Files used:** `market_latency_results.json`, `network_probe_results.json`, directory listing, `data_quality_report.md`.
**Interpretation:** Coinbase cross-region analysis rests on a clean, near-identical sample in all 6 regions. Kraken analysis is limited to 4 regions; gcp-us-east1's network/topology and clock claims are limited to its first ~29 h.
**Confidence:** High.
**Limitation:** gcp-us-east1 Coinbase *market data* is full-week and usable; only its auxiliary instrumentation is short.

## C11 — TCP+TLS connection setup is markedly slower on GCP than AWS
**Claim:** Median TCP+TLS connect time to the Coinbase edge is ~17–24 ms on AWS regions but ~57–82 ms on GCP regions, despite similar ICMP edge RTTs.
**Evidence:** Median tcp_tls_connect_ms (Coinbase) — aws-ap 17.28, aws-us-east-1 17.58, aws-us-west-2 24.14; gcp-asia 57.45, gcp-us-east1 75.81, gcp-us-west1 81.65.
**Files used:** `network_probe_results.json`, `plots/fig7_tcp_tls_connect_by_region.png`.
**Interpretation:** GCP egress to the Cloudflare TLS-terminating edge appears to traverse a longer/different path than ICMP suggests (TLS handshake = multiple RTTs to a possibly farther edge than the ping target). This is a connection-setup property and does not directly drive steady-state streaming latency (the websocket stays open).
**Confidence:** Medium.
**Limitation:** Setup cost is paid only on (re)connect, of which there were ~10–14 per week (C12-adjacent); it is not the steady-state observation latency. gcp-us-east1 value is from its first ~29 h only.

## C12 — Feeds were stable: few reconnects, near-zero packet loss
**Claim:** Each market-data feed reconnected only ~10–14 times over the 7-day run, and ICMP packet loss to exchange edges was ~0% (median, p95, p99 all 0%).
**Evidence:** Reconnect line counts (stdout) — Coinbase 10–14, Kraken 12–14 per region; causes are benign upstream events ("Cloudflare WebSocket proxy restarting" 1001, "Kraken websockets restarting" 1012, "no close frame"). All `*_stderr.log` files are 0 bytes. Ping loss median 0% in every region.
**Files used:** `*_marketdata_stdout.log`, `*_stderr.log` (sizes), `network_probe_results.json` (`ping_loss_pct`).
**Interpretation:** No evidence of systematic capture failure or network instability; reconnect gaps are short and rare and explain the long right tail (max observation latencies 12–28 s correspond to reconnect windows).
**Confidence:** High.
**Limitation:** A handful of anomalous `packet loss` values (e.g. "3333%") appear in the parsed ping output — these are rare (≈1 in 10,074) artifacts of truncated ping stdout, not real loss; loss is effectively zero.

## C13 — IP-geolocation of exchange endpoints is unreliable (anycast) and must not be used for physical location
**Claim:** Every Cloudflare endpoint IP geolocates to "San Francisco, US" in the cache, contradicted by the low local RTTs (e.g. 2.2 ms from Tokyo) which prove the serving edge is regional, not in San Francisco.
**Evidence:** `endpoint_geolocation` reports city "San Francisco" / "AS13335 Cloudflare" for all IPs in all regions; yet Tokyo observers measure ~2.2 ms RTT to those same IPs (physically impossible if the host were in San Francisco).
**Files used:** `network_probe_results.json` (`geolocation`), `*.geolocation_cache.json`.
**Interpretation:** ipinfo returns the anycast prefix's registration location, not the serving PoP. Geolocation cache was therefore **not** used to make any physical-distance claim.
**Confidence:** High.
**Limitation:** None for the negative claim; it simply bounds what the geo cache can be used for.

---

### Claims that CANNOT be made from this data
- **"AWS is faster than GCP" (general):** Not supported — GCP ties/edges AWS in the Tokyo pair and the US-West pair flips in-window (C6).
- **"US infrastructure is faster than Asian infrastructure":** Not supported as stated — the effect is proximity to the *US-origin exchanges*, not a property of the regions themselves (C5).
- **Causal attribution of the latency gap** (e.g. "Cloudflare backhaul causes X ms"): correlation/inference only; no controlled manipulation (C1, C7).
- **Kraken AWS-vs-GCP in Asia, or any full 6-region Kraken comparison:** no Kraken data in gcp-asia-northeast1 or gcp-us-east1 (C4, C10).
- **Full-week network/topology or clock behavior for gcp-us-east1:** probe truncated at ~29 h; no chrony file (C9, C10).
- **Pure one-way network transit latency:** observation latency includes exchange-side publish/serialization time and cannot be cleanly separated from network transit here.
- **Sub-millisecond region rankings:** clock sync is sub-ms but not sub-100µs uniformly (gcp-us-west1 ~97 µs), so differences below ~1 ms should not be ranked.
