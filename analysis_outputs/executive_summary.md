# Executive Summary — Geodistributed Market-Data Observation Latency & Interdomain Topology

**Run:** `final-week-20260522-164156` · **Symbol:** BTC-USD (Coinbase) / BTC/USD (Kraken) · **Duration:** ~168 h (7 days), 2026-05-22 → 2026-05-29 UTC · **Observers:** 6 (AWS: ap-northeast-1, us-east-1, us-west-2; GCP: asia-northeast1, us-east1, us-west1).

**Metric:** *observation latency* = `arrival_time_unix_ns − exchange_event_time` (ms) — time from the exchange's own event timestamp to local receipt. Reported with median / p95 / p99 (exact, full-population), never mean alone. Cross-region comparison is valid because (a) `exchange_event_time` is a common reference per `trade_id`, and (b) end-of-run clock sync is sub-millisecond on every node.

---

## What the data shows (headline)

1. **Observation latency is governed by proximity to the exchange origin, not by the local network.**
   Coinbase median latency ranges from **6.5 ms (aws-us-east-1)** to **91.7 ms (aws-ap-northeast-1)** — a ~14× spread — and increases monotonically US-East → US-West → Asia. Yet the ICMP RTT from each observer to the serving Cloudflare edge is tiny everywhere (1.5–11 ms) and does **not** track that ordering. The dominant cost is the exchange-origin→regional-edge backhaul of the live feed.

2. **aws-us-east-1 is the earliest observer.** In a matched-trade test where all 6 regions captured the identical 18,566 trades, aws-us-east-1 saw the trade first **96.3%** of the time, leading the Tokyo regions by ~89 ms median.

3. **The two Tokyo regions are slowest** (~90 ms median) for Coinbase; **US regions are uniformly faster than Asia regions** (slowest US 59.8 ms < fastest Asia 90.0 ms, no overlap). Kraken shows the same East < West < Asia ordering in the 4 regions that collected it.

4. **The interdomain topology is flat and Cloudflare-centric.** Both exchanges' websocket front-ends sit entirely behind **Cloudflare AS13335**; paths are simply `cloud AS (AWS 16509 / GCP 15169) → Cloudflare 13335` with no third-party transit.

5. **Data quality is high for the core analysis.** All 6 Coinbase feeds are complete (~3.73 M rows each, within 0.1%; 0 parse failures; 0 negative latencies), clocks are sub-ms synced, feeds were stable (~10–14 reconnects/week, ~0% packet loss).

---

## Region ranking (Coinbase, median observation latency)

| Rank | Region | Cloud | Median (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---:|---:|---:|
| 1 (earliest) | aws-us-east-1 | AWS | 6.49 | 47.6 | 184.8 |
| 2 | gcp-us-east1 | GCP | 16.76 | 66.5 | 258.8 |
| 3 | aws-us-west-2 | AWS | 45.13 | 86.8 | 186.4 |
| 4 | gcp-us-west1 | GCP | 59.78 | 102.9 | 205.0 |
| 5 | gcp-asia-northeast1 | GCP | 89.97 | 149.2 | 300.2 |
| 6 (slowest) | aws-ap-northeast-1 | AWS | 91.71 | 156.6 | 296.6 |

Kraken (4 regions): aws-us-east-1 44.0 ms < aws-us-west-2 81.2 ms < gcp-us-west1 89.5 ms < aws-ap-northeast-1 116.7 ms.

---

## 1. Strongest supported claims (High confidence)
- **C1** Coinbase region ranking (above) — holds at median, p95, and p99.
- **C2** aws-us-east-1 is the per-trade earliest observer (96.3% of 18,566 matched trades).
- **C3** Tokyo regions (aws-ap-northeast-1, gcp-asia-northeast1) are slowest for Coinbase.
- **C5** US regions observe Coinbase earlier than Asia regions (clean, non-overlapping separation) — *because the exchanges are US-origin*.
- **C7** Last-mile edge RTT does not predict observation latency (the key topology insight).
- **C8** Flat interdomain path: cloud AS → Cloudflare AS13335; both exchanges fully behind Cloudflare.
- **C9** Sub-ms clock sync ⇒ ms-scale cross-region differences are real, not clock artifacts.
- **C10/C12** Coinbase data complete and stable in all 6 regions.

## 2. Weak / uncertain claims (Medium–Low confidence)
- **C4** Kraken ranking — only 4 of 6 regions have Kraken data (Medium).
- **C6** AWS vs GCP — AWS leads 2 of 3 co-located pairs for Coinbase, but the Tokyo pair is a tie and the US-West pair flips in-window; **no blanket provider winner** (Medium).
- **C11** GCP TCP+TLS setup slower than AWS (~57–82 ms vs 17–24 ms) — real but only paid on (re)connect, not steady-state (Medium).
- gcp-us-east1 network/topology/clock conclusions — limited to its first ~29 h of probes (Low for full-week generalization).

## 3. Claims that CANNOT be made
- "AWS is faster than GCP" overall — **not supported** (Tokyo tie, West flip).
- "US infrastructure is faster than Asia" — mis-framed; the effect is exchange proximity, not regional infra; would likely invert for an Asia-origin exchange.
- Any **causal** attribution of the latency gap (observational data only).
- Full 6-region Kraken comparison, or Kraken AWS-vs-GCP in Asia (no data in 2 GCP regions).
- Full-week network/clock behavior for gcp-us-east1 (probe truncated; no chrony file).
- Pure one-way **network** transit latency (observation latency includes exchange-side publish time).

## 4. Suggested final-report figures
See `suggested_figures.md`. Priority: **Fig 1** (region medians/p95), **Fig 2** (latency CDFs), **Fig 5** (edge-RTT vs observation latency — the headline decoupling), **Fig 6** (first-observer share), **Fig 4** (AWS vs GCP by locality), plus an ASN-path/topology diagram derived from C8.

---
*All numbers reproducible from the JSON/CSV artifacts and `*.py` scripts in `analysis_outputs/`. Raw data in `Data/` and collection code in `scripts/` were not modified.*
