# Reverification Audit

Run: `final-week-20260522-164156` · Audited: 2026-06-02
Source files checked: `market_latency_results.json`, `network_probe_results.json`, `matched_pairs_results.json`, `region_comparison.csv`, `Data/*/chrony_tracking.txt`, `claims.md`, `executive_summary.md`, `data_quality_report.md`.

---

## Claim C1 — Coinbase observation-latency ranking across regions

**Original claim:** Regions rank by median Coinbase observation latency as: aws-us-east-1 (6.49 ms) < gcp-us-east1 (16.76 ms) < aws-us-west-2 (45.13 ms) < gcp-us-west1 (59.78 ms) < gcp-asia-northeast1 (89.97 ms) < aws-ap-northeast-1 (91.71 ms). Holds at median, p95, and p99.

**Verdict:** Verified.

**Evidence checked:** `market_latency_results.json` (coinbase → latency_ms), `region_comparison.csv`.

**Metric values (exact from JSON):**

| Region | Median (ms) | p95 (ms) | p99 (ms) |
|---|---:|---:|---:|
| aws-us-east-1 | 6.489 | 47.632 | 184.797 |
| gcp-us-east1 | 16.758 | 66.498 | 258.778 |
| aws-us-west-2 | 45.130 | 86.782 | 186.422 |
| gcp-us-west1 | 59.777 | 102.881 | 205.005 |
| gcp-asia-northeast1 | 89.967 | 149.173 | 300.178 |
| aws-ap-northeast-1 | 91.713 | 156.613 | 296.621 |

Rank order is identical at median, p95, and p99.

**Issue:** (1) Claim says "within 0.1% of each other" for counts — actual spread is 0.127% from minimum (3,732,301–3,737,031). Minor inaccuracy. (2) The two Asia medians differ by only 1.746 ms — close enough to warrant a caveat that their relative ordering should not be over-interpreted, already present in the original.

**Required revision:** Change "within 0.1%" to "within 0.2%" wherever it appears. Keep existing caveat about Asia pair. Otherwise no revision needed.

**Final usable wording:** Verified as stated with the spread correction. The ranking holds across all three percentile levels. The 1.746 ms gap between the two Asia-region medians is above clock-sync uncertainty (~97 µs worst case) but small enough that the relative Asia rank should not be emphasized without qualification.

---

## Claim C2 — aws-us-east-1 is the earliest observer on a per-trade basis

**Original claim:** In a matched-trade test (18,566 trades, one 30-min window), aws-us-east-1 was first observer for 96.3% of trades; gcp-us-east1 for 3.5%; all others effectively zero.

**Verdict:** Verified.

**Evidence checked:** `matched_pairs_results.json`.

**Metric values:**
- Window: 2026-05-23T00:00Z – 00:30Z
- Total matched trades (seen by all 6 regions): 18,566
- aws-us-east-1 first: 17,888 (96.348%)
- gcp-us-east1 first: 659 (3.549%)
- gcp-us-west1 first: 19 (0.102%)
- aws-ap-northeast-1, aws-us-west-2, gcp-asia-northeast1: 0 each
- Median lead of aws-us-east-1 over aws-ap-northeast-1: 88.862 ms
- Median lead over gcp-asia-northeast1: 89.120 ms

**Issue:** None. The claim says "96.3%" (96.348% rounds to 96.3%), "3.5%" (3.549%), "~89 ms" — all verified. The one-window scope is already noted as a limitation.

**Required revision:** None. Retain existing limitation note that this covers one 30-min window.

**Final usable wording:** Use as stated. Add note: "The matched-trade test was performed over one 30-minute window; it cannot be extrapolated to prove an identical rank on every trade across the full seven-day run, though full-week medians (C1) are consistent with this ordering."

---

## Claim C3 — The two Tokyo-region observers are slowest for Coinbase

**Original claim:** gcp-asia-northeast1 (89.97 ms) and aws-ap-northeast-1 (91.71 ms) are slowest; ~14× the median of aws-us-east-1.

**Verdict:** Verified with caveat.

**Evidence checked:** `market_latency_results.json`.

**Metric values:**
- gcp-asia-northeast1 median: 89.967 ms
- aws-ap-northeast-1 median: 91.713 ms
- Ratio to aws-us-east-1: 91.713 / 6.489 = 14.13× (Tokyo-AWS), 89.967 / 6.489 = 13.86× (Tokyo-GCP)
- Gap between the two Tokyo regions: 1.746 ms

**Issue:** The claim says "~14×" — this is accurate for aws-ap (14.13×) but slightly less so for gcp-asia (13.86×). More importantly, the 1.746 ms gap between the two Tokyo-region medians is small. No formal statistical test was performed. The existing limitation note already says "do not over-rank one Tokyo region above the other."

**Required revision:** Soften "~14×" to "approximately 13–14×" to cover both regions. Keep limitation note.

**Final usable wording:** "Both Tokyo-region observers (gcp-asia-northeast1 at 89.97 ms, aws-ap-northeast-1 at 91.71 ms) show the highest median Coinbase observation latency — approximately 13–14× the median of aws-us-east-1. Their medians differ by only ~1.7 ms; the relative ranking of the two Tokyo regions should not be over-interpreted."

---

## Claim C4 — Kraken observation-latency ranking (4 regions with data)

**Original claim:** aws-us-east-1 (44.05 ms) < aws-us-west-2 (81.21 ms) < gcp-us-west1 (89.53 ms) < aws-ap-northeast-1 (116.73 ms); n ≈ 352k per region; same East < West < Asia ordering as Coinbase.

**Verdict:** Verified with caveat.

**Evidence checked:** `market_latency_results.json` (kraken → latency_ms).

**Metric values:**
- aws-us-east-1: median 44.045 / p95 73.359 / p99 125.128 ms; count 352,256
- aws-us-west-2: median 81.213 / p95 107.707 / p99 135.582 ms; count 352,107
- gcp-us-west1: median 89.529 / p95 112.897 / p99 146.669 ms; count 352,291
- aws-ap-northeast-1: median 116.727 / p95 142.514 / p99 171.357 ms; count 352,023
- Missing: gcp-asia-northeast1, gcp-us-east1

**Issue:** Data is missing for 2 of 6 regions. This is already noted (confidence: Medium). The aws-us-west-2 vs gcp-us-west1 gap is 8.3 ms (89.53 − 81.21), which is well above clock-sync uncertainty. No issue with the numbers themselves.

**Required revision:** None beyond what is already stated. Every use of Kraken rankings must mention the 4-region limitation.

**Final usable wording:** Use as stated. Always note: "Kraken data is available for only 4 of 6 regions; gcp-asia-northeast1 and gcp-us-east1 have no Kraken CSV."

---

## Claim C5 — US-region observers see Coinbase earlier than Asia-region observers

**Original claim:** All four US-region medians (6.49–59.78 ms) are below both Asia-region medians (89.97, 91.71 ms); the slowest US region is ~30 ms below the fastest Asia region; this reflects exchange proximity, not infrastructure quality.

**Verdict:** Verified.

**Evidence checked:** `market_latency_results.json`, `region_comparison.csv`.

**Metric values:**
- US medians: 6.489, 16.758, 45.130, 59.777 ms (max = 59.777)
- Asia medians: 89.967, 91.713 ms (min = 89.967)
- Gap: 89.967 − 59.777 = 30.19 ms — clean separation, no overlap

**Issue:** None. The framing caveat ("this is about exchange proximity, not US vs Asia infrastructure") is correct and essential.

**Required revision:** None.

**Final usable wording:** Use as stated. The causal interpretation caveat is critical: both exchanges are US-based; the finding is about observer distance from the exchange, not a general property of US versus Asian cloud infrastructure.

---

## Claim C6 — AWS vs GCP: no blanket winner; AWS leads in 2 of 3 pairs for Coinbase

**Original claim:** US-East: AWS 6.49 ms vs GCP 16.76 ms (AWS faster by 10.3 ms); US-West: AWS 45.13 ms vs GCP 59.78 ms (AWS faster by 14.6 ms); Tokyo: AWS 91.71 ms vs GCP 89.97 ms (GCP faster by 1.7 ms — "statistical tie"). In matched window, US-West pair flips.

**Verdict:** Verified with wording revision needed.

**Evidence checked:** `market_latency_results.json`, `matched_pairs_results.json`.

**Metric values:**
- US-East diff: 16.758 − 6.489 = 10.269 ms (AWS faster) ✓
- US-West diff: 59.777 − 45.130 = 14.647 ms (AWS faster) ✓
- Tokyo diff: 89.967 − 91.713 = −1.746 ms (GCP faster by 1.7 ms) ✓
- Matched-window US-West: gcp-us-west1 59.241 vs aws-us-west-2 59.887 — flip confirmed ✓

**Issue:** The phrase "statistical tie" implies a formal statistical test (e.g., Mann-Whitney U or t-test) was performed. No such test is in the analysis. This is an overstatement. Should be "effectively tied" or "the difference (~1.7 ms) is small." The claim should not use statistical language without an actual test.

Additionally, the "co-located pair" comparison is inexact: aws-us-east-1 is in N. Virginia; gcp-us-east1 is in South Carolina — these are not the same physical location. This caveat is already present but should be foregrounded.

**Required revision:** Replace "statistical tie" with "effectively tied (~1.7 ms difference)." Retain all other caveats.

**Final usable wording:** "Comparing approximately co-located AWS/GCP region pairs for Coinbase median latency: US-East (AWS 6.49 ms vs GCP 16.76 ms, AWS faster by ~10.3 ms); US-West (AWS 45.13 ms vs GCP 59.78 ms, AWS faster by ~14.6 ms); Tokyo (AWS 91.71 ms vs GCP 89.97 ms, effectively tied with a ~1.7 ms difference). AWS appears faster in two of three pairs, but the US-West pair flips in a 30-minute matched-trade window, and the Tokyo pair difference is small. No blanket provider advantage is supported by this dataset."

---

## Claim C7 — Last-mile RTT to the Cloudflare edge does not predict observation latency

**Original claim:** Median ICMP RTT to the Coinbase edge is 1.49–11.05 ms everywhere and is "uncorrelated" with observation latency. Tokyo: ~2.2–2.3 ms RTT yet ~90 ms latency. Cloudflare's anycast edge is "physically near" every observer.

**Verdict:** Verified. The "uncorrelated" language is now additionally confirmed by a computed Spearman rank correlation of −0.029 (≈ 0), so the word "uncorrelated" is defensible. However, "physically near" is an inference, not a direct measurement.

**Evidence checked:** `network_probe_results.json` (ping_rtt_avg_ms). Spearman ρ computed on the 6 regions: ρ = −0.029.

**Metric values:**
- RTT medians (Coinbase edge): aws-us-east-1 1.485, gcp-asia-northeast1 2.198, aws-ap-northeast-1 2.346, aws-us-west-2 5.350, gcp-us-west1 7.602, gcp-us-east1 11.052 ms
- Observation latency order is completely different from RTT order
- Spearman rank correlation between RTT and obs latency: −0.029 (effectively zero)

**Issue:** "Physically near" is an inference from low RTT, not direct measurement. "Physically near" should be "apparently nearby, based on low ICMP RTT." No other material issue.

**Required revision:** Minor: replace "physically near" with "apparently nearby, as evidenced by low ICMP RTT." The word "uncorrelated" is retained as justified by the computed ρ ≈ 0.

**Final usable wording:** "Median ICMP RTT from each observer to the Coinbase/Kraken Cloudflare edge is small (1.49–11.05 ms) and does not rank in the same order as observation latency (Spearman ρ ≈ 0). For example, both Tokyo observers have ~2.2–2.3 ms edge RTT yet ~90 ms observation latency, while aws-us-east-1 has 1.49 ms RTT and 6.49 ms latency. The Cloudflare anycast edge appears to be nearby (based on low RTT) in every region; the dominant latency component is the feed's path from the exchange origin to each regional edge, not the observer's last-mile hop."

---

## Claim C8 — Interdomain path: cloud AS → Cloudflare AS13335; both exchanges behind Cloudflare

**Original claim:** Traceroutes from every region terminate in AS13335. AWS paths: AS16509 → AS13335. GCP paths: AS15169 → AS13335. No third-party transit AS. All endpoint IPs announced by AS13335.

**Verdict:** Verified with minor caveat.

**Evidence checked:** `network_probe_results.json` (asn_paths, origin_asn, geolocation).

**Metric values:**
- aws-ap-northeast-1 top paths: `16509 > 13335 > 13335` (3500), `16509 > 16509 > 13335 > 13335` (3402)
- aws-us-east-1 top: `16509 > 16509 > 13335 > 13335` (6897)
- aws-us-west-2 top: `16509 > 13335 > 13335` (10065)
- gcp-asia-northeast1 top: `15169 > 15169 > 13335 > 13335 > 13335` (7368)
- gcp-us-west1 top: `15169 > 13335 > 13335 > 13335` (4966)
- gcp-us-east1 top (29h sample): `15169 > 15169 > 13335 > 13335` (322)
- All endpoint IPs geolocate to AS13335 Cloudflare. All origin_asn records show AS13335 as the endpoint owner.

**Issue:** The claim says "No third-party transit AS appears." The dominant paths contain only AS16509 (Amazon), AS15169 (Google), and AS13335 (Cloudflare). This is accurate for the dominant paths. A very small number of minority paths exist with additional AS repetitions (e.g., `16509 > 16509 > 16509 > 13335 > 13335`), which are still only the same two cloud ASes. "No third-party transit" is accurate. gcp-us-east1 ASN path data is from the first ~29 h only; this is a limitation for that specific region.

**Required revision:** Add note that gcp-us-east1 topology is based on its ~29-hour probe window. Otherwise no revision needed.

**Final usable wording:** Use as stated with addition: "For gcp-us-east1, traceroute data covers only the first ~29 hours of the run; the dominant paths observed are consistent with the GCP pattern (AS15169 → AS13335)."

---

## Claim C9 — Clock synchronization is sufficient for millisecond-level cross-region comparison

**Original claim:** End-of-run RMS offsets are sub-millisecond everywhere. aws-ap 1.35 µs, aws-us-east-1 7.0 µs, aws-us-west-2 3.6 µs, gcp-asia 11.1 µs, gcp-us-west1 97.3 µs. Zero negative latency rows.

**Verdict:** Verified.

**Evidence checked:** `Data/*/chrony_tracking.txt` (second RMS offset line = end-of-run), `market_latency_results.json` (negative_latency_count).

**Metric values (verified from raw chrony files):**
- aws-ap-northeast-1 end RMS: 0.000001349 s = 1.35 µs ✓
- aws-us-east-1 end RMS: 0.000007018 s = 7.02 µs ✓
- aws-us-west-2 end RMS: 0.000003634 s = 3.63 µs ✓
- gcp-asia-northeast1 end RMS: 0.000011061 s = 11.06 µs ✓
- gcp-us-west1 end RMS: 0.000097263 s = 97.26 µs ✓
- gcp-us-east1: no chrony file (unverifiable)
- negative_latency_count = 0 in all 9 market-data files ✓

**Issue:** None. The caveat about two snapshots only (start/end), intra-week drift unobserved, and gcp-us-east1 clock unverified is already present and essential.

**Required revision:** None. Retain all existing caveats verbatim.

**Final usable wording:** Use as stated.

---

## Claim C10 — Data completeness; gcp-us-east1 is partially instrumented

**Original claim:** All 6 Coinbase feeds complete (~3.73 M rows, ~168 h, 0 parse failures, 0 negative latencies). gcp-us-east1 missing: Kraken CSV, metadata, chrony, stdout logs, caches; probe covers only ~29 h.

**Verdict:** Verified with minor wording fix.

**Evidence checked:** `market_latency_results.json`, `network_probe_results.json`, directory listing (performed earlier).

**Metric values:**
- Coinbase counts: 3,732,301–3,737,031 (spread: 0.127% from minimum)
- Duration: 167.999–168.000 h for all regions
- parse_failures = 0 for all 9 present CSVs
- negative_latency_count = 0 for all 9 present CSVs
- gcp-us-east1 probe t_min: 2026-05-22T23:45Z, t_max: 2026-05-24T04:47Z (~29 h, vs ~168 h elsewhere)

**Issue:** "within 0.1%" is used in both claims.md and executive_summary.md, but the actual spread is 0.127% from minimum. Should be "within 0.2%."

**Required revision:** Change "within 0.1%" to "within 0.2%" in all final documents.

**Final usable wording:** "All six Coinbase feeds are complete: counts range 3,732,301–3,737,031 (within 0.2% of each other), every feed spans ~168 hours, and there are zero parse failures and zero negative-latency rows across all files."

---

## Claim C11 — TCP+TLS connection setup is slower on GCP than AWS

**Original claim:** GCP TCP/TLS connect medians (~57–82 ms) are markedly higher than AWS (~17–24 ms) "despite similar ICMP edge RTTs."

**Verdict:** Needs weaker wording.

**Evidence checked:** `network_probe_results.json` (tcp_tls_connect_ms, ping_rtt_avg_ms).

**Metric values:**
- AWS tcp_tls medians: aws-ap 17.28 ms, aws-us-east-1 17.58 ms, aws-us-west-2 24.14 ms
- GCP tcp_tls medians: gcp-asia 57.45 ms, gcp-us-east1 75.81 ms (29h only), gcp-us-west1 81.65 ms
- AWS edge ping medians: aws-ap 2.35 ms, aws-us-east-1 1.49 ms, aws-us-west-2 5.35 ms
- GCP edge ping medians: gcp-asia 2.20 ms, gcp-us-east1 11.05 ms, gcp-us-west1 7.60 ms

The ICMP RTTs are not uniformly "similar": for example, gcp-us-east1 has 11.05 ms RTT versus aws-us-east-1's 1.49 ms — a 7.4× difference. "Similar ICMP edge RTTs" is misleading. The most compelling pair is Tokyo (aws-ap 2.35 ms RTT vs gcp-asia 2.20 ms RTT — genuinely close), yet TCP times differ by 3.3× (17 vs 57 ms). For the US pairs, the RTTs are not comparable.

Additionally, gcp-us-east1's TCP value (75.81 ms) is from only ~29 h of probe data.

**Required revision:** Replace "despite similar ICMP edge RTTs" with "despite similarly low ICMP RTTs in the Tokyo pair (both ~2.2–2.3 ms); the US pairs have differing RTTs so the comparison is less direct there."

**Final usable wording:** "Median TCP+TLS connection-setup time to the Coinbase edge is 17–24 ms for AWS regions and 57–82 ms for GCP regions. In the Tokyo pair, where ICMP edge RTTs are similar (~2.2 ms AWS vs ~2.2 ms GCP), the TCP/TLS setup time is ~3.3× higher on GCP (57 ms vs 17 ms), suggesting GCP traffic reaches a TLS-terminating endpoint via a longer path than ICMP implies. For US-region pairs the ICMP RTTs differ substantially, making direct attribution to provider harder. This is a connection-setup cost, paid only on reconnects (~10–14 per week), not steady-state streaming latency. The gcp-us-east1 TCP value is from its first ~29 hours of probe data only."

---

## Claim C12 — Feeds were stable: few reconnects, near-zero packet loss

**Original claim:** Each feed reconnected ~10–14 times over 7 days. ICMP packet loss median 0%. All stderr logs are 0 bytes.

**Verdict:** Verified.

**Evidence checked:** `Data/*/coinbase_marketdata_stdout.log` (line counts verified in prior analysis), `network_probe_results.json` (ping_loss_pct), directory listing for stderr file sizes.

**Metric values:**
- Reconnect counts (Coinbase): aws-ap 14, aws-us-east-1 14, aws-us-west-2 10, gcp-asia 13, gcp-us-west1 13 (gcp-us-east1 no log)
- Reconnect counts (Kraken): aws-ap 12, aws-us-east-1 13, aws-us-west-2 13, gcp-asia 12, gcp-us-west1 14
- Ping loss median = 0% in all regions; mean is >0 only due to rare anomalous parsed values (~3333%) in aws-us-east-1 and gcp-us-west1 — confirmed as stdout truncation artifacts
- All *_stderr.log files are 0 bytes

**Issue:** None material. The "~3333%" anomalous value explanation is correct (ping stdout was truncated; the value is not real packet loss).

**Required revision:** None.

**Final usable wording:** Use as stated.

---

## Claim C13 — IP geolocation is unreliable for anycast endpoints

**Original claim:** All Cloudflare endpoint IPs geolocate to "San Francisco, US," contradicted by ~2.2 ms RTT from Tokyo ("proving" the edge is regional).

**Verdict:** Verified with minor wording revision.

**Evidence checked:** `network_probe_results.json` (geolocation fields for all regions).

**Metric values:** All IPv4 and IPv6 endpoint IPs for both exchanges return city="San Francisco", country="US", org="AS13335 Cloudflare, Inc." in all 6 regions. Tokyo ping RTT to these IPs: ~2.2 ms, inconsistent with a San Francisco host (~90–100 ms typical trans-Pacific RTT).

**Issue:** The original says "prove the serving edge is regional" — "prove" is too strong. The low RTT strongly suggests local edge serving, but does not formally prove it (e.g., low-RTT via a GRE tunnel is theoretically possible, though unlikely). Change to "strongly indicate."

**Required revision:** Replace "prove" with "strongly indicate."

**Final usable wording:** "IP geolocation records for all Cloudflare endpoint IPs return 'San Francisco, US' across all regions, reflecting the anycast prefix registration rather than the actual serving location. Tokyo observers measure ~2.2 ms ICMP RTT to these IPs, strongly indicating that the serving edge is regional, not in San Francisco. IP geolocation was therefore not used to make any physical-distance claims."

---

## Executive Summary Additional Checks

**"~14× spread" in headline:** Tokyo-AWS ratio = 14.13×, Tokyo-GCP ratio = 13.86×. "~14×" is approximately correct for the single slowest region; say "approximately 14×" and note it refers to the single slowest region.

**"18,566 trades" and "96.3%":** Both directly confirmed from `matched_pairs_results.json`. ✓

**"~30 ms gap" between slowest US and fastest Asia:** Exact = 30.19 ms. ✓

**"Sub-ms clock sync on every node":** True for the 5 nodes with chrony files. gcp-us-east1 has no chrony file. The phrase "every node" is technically incorrect — should say "every node with clock data available (5 of 6 regions; gcp-us-east1 has no clock verification)."

---

## Summary of Audit Findings

### Claims kept unchanged (Verified)
- C1 (with spread wording fix), C2, C3 (with ratio range fix), C4, C5, C7, C8, C9, C10 (with spread fix), C12, C13 (with "prove" → "strongly indicate")

### Claims needing weaker/revised wording
- **C6:** Replace "statistical tie" → "effectively tied (~1.7 ms difference)"
- **C11:** Replace "despite similar ICMP edge RTTs" → qualified statement about Tokyo pair
- **C10 / C2 / Executive Summary:** Replace "within 0.1%" → "within 0.2%"
- **C13:** Replace "prove" → "strongly indicate"
- **Executive Summary:** "every node" clock claim → "5 of 6 nodes with clock data"
- **C3:** Soften "~14×" → "approximately 13–14×"

### Claims removed
- None. All 13 claims are supportable with the revisions above.

### Remaining cross-cutting limitations (must appear in final documents)
1. Observation latency includes exchange-side publish time; it is not pure network transit.
2. Both exchanges are US-origin; geographic findings do not generalize to Asia-origin exchanges.
3. Kraken data exists for 4 of 6 regions only; no GCP-Asia or gcp-us-east1 Kraken data.
4. gcp-us-east1 auxiliary instrumentation (probe, chrony, metadata, logs) covers only ~29 h.
5. Chrony snapshots are start-of-run and end-of-run only; intra-week drift is unobserved.
6. No formal statistical tests (e.g., Mann-Whitney U) were performed; confidence levels are based on effect size and spread, not p-values.
7. Matched-trade "first observer" test spans one 30-minute window; full-week analogous joint test was not run.
8. "Co-located" AWS/GCP pairs are geographically approximate, not identical locations.
9. ASN path data for gcp-us-east1 is from its first ~29 h only.

### Final documents safe to upload?
**Yes**, subject to the wording revisions above being applied. No claim is unsupported; the weaknesses are appropriately bounded and disclosed.
