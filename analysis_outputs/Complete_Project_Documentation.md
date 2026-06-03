# Complete Project Documentation

## Empirical Analysis of Geodistributed Market-Data Observation Latency and Interdomain Topology

Run ID: `final-week-20260522-164156`

Course: ECS 252 Computer Networks

Primary artifact folder: `analysis_outputs/`

Raw final data folder on the collection machine: `runs/final-week-20260522-164156`

This document is a consolidated explanation of the full project: the research
motivation, data collected, collector design, cloud deployment, validation
process, analysis methodology, empirical findings, claims, limitations, and
reproducibility notes.

## 1. Project Overview

This project studies whether cloud observers in different geographic regions
receive the same centralized-exchange market-data updates at measurably
different times. The study focuses on public cryptocurrency exchange WebSocket
feeds from Coinbase and Kraken.

The central idea is simple: if six observers subscribe to the same exchange
feed, the same trade message may arrive at slightly different times in each
region. Those differences can be measured and then compared with network
features such as DNS answers, RTT, TCP/TLS connection setup time, traceroute
paths, endpoint ASN, and endpoint geolocation.

The project is not trying to measure pure one-way Internet latency. Instead, it
measures externally observed market-data freshness: how long after the
exchange's stated event timestamp a cloud observer receives the WebSocket
message.

## 2. Research Question

The guiding research question is:

> To what extent does geographic location influence the speed at which
> market-data updates from major cryptocurrency exchanges are observed, and how
> can discrepancies in observation time be explained by measurable network
> characteristics such as RTT, DNS endpoint selection, traceroute-derived path
> variation, endpoint geolocation, and ASN topology?

Operationally, the study asks:

- Which observer receives the same market-data update first?
- Are the fastest observers stable over time?
- Does low RTT to the exchange endpoint predict early market-data observation?
- Do DNS endpoint choices, Cloudflare anycast behavior, traceroute paths, and
  ASN paths explain the observed lag better than geography alone?
- Is there evidence of a general AWS-vs-GCP advantage?

## 3. Hypothesis

The original hypothesis was that geodistributed cloud observers would often see
identical exchange updates at different times. Geographic proximity and RTT
were expected to explain some variation, but not all of it. The project
expected that topology-aware evidence, including DNS answers, traceroute paths,
endpoint ASN/geolocation, RTT, and TCP/TLS setup time, would explain observed
market-data freshness better than a geography-only or RTT-only view.

The final analysis mostly supports the first part of this hypothesis: strong
geographic differences exist. However, it also shows that RTT to the local
Cloudflare edge does not predict market-data observation latency. The key
topological finding is that both exchanges are fronted by Cloudflare anycast,
so local edge RTT is small everywhere while feed delivery from the exchange
origin to regional Cloudflare edges differs strongly by region.

## 4. Core Metrics

### 4.1 Observation latency

The main analysis metric is:

```text
observation_latency_ms =
    (arrival_time_unix_ns - exchange_event_time_ns) / 1,000,000
```

where:

- `arrival_time_unix_ns` is the local Unix timestamp recorded by the observer
  process when a WebSocket message is received.
- `exchange_event_time_ns` is the exchange-provided event timestamp converted
  to nanoseconds.

This metric measures how long after the exchange's stated event timestamp the
observer received the message.

Observation latency includes:

- exchange-side event publication delay,
- exchange WebSocket fan-out behavior,
- Cloudflare internal or backbone transport,
- network transit to the observer,
- TLS/WebSocket/application processing overhead at receipt.

It does not isolate pure network transit.

### 4.2 Relative observation lag

The project's original theoretical metric was relative observation lag:

```text
L(m, v) = arrival_time(m, v) - min_arrival_time(m)
```

where `m` is a matched message and `v` is an observer. This tells how far behind
the earliest observer a particular observer was for the same message.

The pushed analysis uses two related approaches:

- full-week per-region observation-latency distributions against
  `exchange_event_time`, and
- a matched 30-minute Coinbase trade window where identical `trade_id` values
  are compared directly across all six observers.

### 4.3 First-observer share

For matched trades, the first observer is the region with the minimum
`arrival_time_unix_ns` for a given `trade_id`. First-observer share is the
percentage of matched trades for which each region was earliest.

### 4.4 Network features

The network probe records:

- DNS answers,
- TCP/TLS connect time to the hostname,
- TCP/TLS connect time to each resolved IP,
- ICMP ping RTT and packet loss,
- traceroute hops,
- endpoint ASN,
- endpoint geolocation,
- traceroute ASN path.

These features are used as explanatory evidence, not as proof of causality.

## 5. Final Cloud Deployment

The final collection used six cloud observers.

| Observer | Cloud | Region or zone | Instance type |
|---|---|---|---|
| `aws-us-east-1` | AWS | `us-east-1` | `t3.micro` |
| `aws-us-west-2` | AWS | `us-west-2` | `t3.micro` |
| `aws-ap-northeast-1` | AWS | `ap-northeast-1` | `t3.micro` |
| `gcp-us-east1` | GCP | `us-east1-b` | `e2-small` |
| `gcp-us-west1` | GCP | `us-west1-b` | `e2-small` |
| `gcp-asia-northeast1` | GCP | `asia-northeast1-b` | `e2-small` |

Final run configuration:

| Setting | Value |
|---|---|
| Run ID | `final-week-20260522-164156` |
| Duration | 10,080 minutes, about 168 hours |
| Market symbol | Coinbase `BTC-USD`; Kraken normalized to `BTC/USD` |
| Exchanges | Coinbase and Kraken |
| Network probe interval | 60 seconds |
| Providers | AWS and GCP |
| Local observer | Not used in final run |

The final run started on 2026-05-22 UTC and ended around 2026-05-29 UTC. The
instances were later fetched and stopped. AWS final instances were stopped, and
GCP final instances were in TERMINATED state after fetch.

## 6. Data Collection Stack

The data collection stack has four main parts:

1. Cloud deployment scripts launch observers.
2. A systemd service runs the observer shell script.
3. WebSocket collectors write market-data CSVs.
4. A network probe writes JSONL telemetry.

### 6.1 Deployment scripts

AWS deployment:

```text
scripts/deploy_aws_observers_ssh.ps1
```

GCP deployment:

```text
scripts/deploy_gcp_observers_ssh.ps1
```

These scripts create cloud VMs, install required packages, copy the collector
scripts, create a systemd service, and write local manifests:

```text
aws_state/last_run_ssh.json
gcp_state/last_run_gcp_ssh.json
```

### 6.2 Observer runner

The remote observer runner is:

```text
scripts/run_observer.sh
```

It starts:

- one network probe process,
- one Coinbase market-data collector,
- one Kraken market-data collector,
- chrony tracking at start and end.

### 6.3 Market-data collector

Market collection script:

```text
scripts/marketdata_collector.py
```

It supports:

- Coinbase WebSocket feed: `wss://ws-feed.exchange.coinbase.com`
- Kraken WebSocket feed: `wss://ws.kraken.com/v2`

Market data is event-driven. A row is written when a WebSocket message arrives.
It is not sampled every fixed number of seconds.

Important market-data columns:

| Column | Meaning |
|---|---|
| `observer` | Logical observer name |
| `observer_type` | `aws`, `gcp`, or `local` |
| `cloud_provider` | Cloud provider label |
| `region` | Region label |
| `availability_zone` | AZ or zone when available |
| `instance_id` | Instance identifier |
| `exchange` | `coinbase` or `kraken` |
| `symbol` | Market symbol |
| `channel` | Coinbase `matches` or Kraken `trade` |
| `message_id` | Normalized event or trade identifier |
| `trade_id` | Trade identifier when available |
| `exchange_event_time` | Exchange-provided event timestamp |
| `arrival_time_unix_ns` | Local receive timestamp |
| `arrival_time_monotonic_ns` | Local monotonic timestamp |
| `payload_hash` | Normalized payload hash |
| `price` | Trade price when available |
| `raw_size_bytes` | Raw message size |
| `endpoint_hostname` | WebSocket hostname |
| `endpoint_dns_answers` | DNS answers seen by collector |
| `peer_ip` | Connected peer IP |
| `peer_port` | Connected peer port |

### 6.4 Network probe

Network probe script:

```text
scripts/network_probe.py
```

The final run used a 60-second probe interval. Each minute, each observer
probed these endpoints:

```text
ws-feed.exchange.coinbase.com:443
api.exchange.coinbase.com:443
ws.kraken.com:443
```

Network records are written to:

```text
network_probe.jsonl
```

Each JSON line has a `record_type` such as:

- `dns`
- `tcp_connect_hostname`
- `tcp_connect_ip`
- `ping`
- `traceroute`
- `endpoint_geolocation`
- `origin_asn`

### 6.5 Clock synchronization

Each cloud observer ran chrony. The observer script saved chrony tracking
snapshots at run start and run end:

```text
chrony_tracking.txt
```

Clock data is used to verify that millisecond-scale comparisons are not
artifacts of unsynchronized clocks.

## 7. Data Inventory

Each observer directory is expected to contain:

```text
coinbase_marketdata.csv
kraken_marketdata.csv
network_probe.jsonl
network_probe.asn_cache.json
network_probe.geolocation_cache.json
chrony_tracking.txt
metadata.json
*_stdout.log
*_stderr.log
```

The final raw fetch validation on the collection machine found:

| Check | Result |
|---|---:|
| Observer folders | 6 |
| Total market-data rows | 24,521,560 |
| Total network-probe rows | 3,083,562 |
| Missing required market-data rows | 0 |
| Duplicate observer message keys | 0 |
| Payload-hash conflicts | 0 |
| Bad network JSON rows | 0 |
| Traceroute records with ASN paths | 181,386 |

Per-observer final raw validation:

| Observer | Market rows | Network rows | Missing files | Missing network record types |
|---|---:|---:|---:|---:|
| `aws-ap-northeast-1` | 4,084,324 | 513,774 | 0 | 0 |
| `aws-us-east-1` | 4,088,024 | 513,774 | 0 | 0 |
| `aws-us-west-2` | 4,085,842 | 513,774 | 0 | 0 |
| `gcp-asia-northeast1` | 4,085,911 | 514,080 | 0 | 0 |
| `gcp-us-east1` | 4,089,473 | 514,080 | 0 | 0 |
| `gcp-us-west1` | 4,087,986 | 514,080 | 0 | 0 |

This raw validation is stored in:

```text
reports/final-week-20260522-164156_validation_summary.json
```

## 8. Data Used By The Pushed Analysis

The pushed `analysis_outputs/` folder contains a self-contained analysis
staging area with result JSONs, reports, plots, and scripts. The analysis
reports were generated from the analysis staging data referenced by those
scripts and outputs.

Important distinction:

- The raw final fetch validation says the local final run folder contains all
  expected files for all six observers.
- The pushed `analysis_outputs` reports document a narrower staged analysis
  view in which Kraken is available for four regions, and `gcp-us-east1`
  auxiliary instrumentation is incomplete.

For final written claims, use the scope stated in `analysis_outputs/claims.md`
and `analysis_outputs/reverification_audit.md`, because those files describe
the data that the pushed analysis actually used.

This distinction prevents overclaiming. The raw logs may contain more complete
files than the staged analysis copy, but the published figures and claims should
only assert what the analysis artifacts themselves verified.

## 9. Analysis Artifacts

Main analysis files:

```text
analysis_outputs/market_latency.py
analysis_outputs/network_probe.py
analysis_outputs/matched_pairs.py
analysis_outputs/make_csv.py
analysis_outputs/plot_all.py
```

Machine-readable results:

```text
analysis_outputs/market_latency_results.json
analysis_outputs/network_probe_results.json
analysis_outputs/matched_pairs_results.json
analysis_outputs/region_comparison.csv
```

Human-readable reports:

```text
analysis_outputs/Final_Executive_Summary.md
analysis_outputs/Final_Complete_Report.md
analysis_outputs/Final_Data_Quality_Report.md
analysis_outputs/Final_Methodology_and_Limitations.md
analysis_outputs/Final_Empirical_Claims.md
analysis_outputs/claims.md
analysis_outputs/reverification_audit.md
```

Plots:

```text
analysis_outputs/plots/fig1_coinbase_median_p95_by_region.png
analysis_outputs/plots/fig2_coinbase_latency_cdf.png
analysis_outputs/plots/fig3_kraken_median_p95_by_region.png
analysis_outputs/plots/fig4_aws_vs_gcp_by_locality.png
analysis_outputs/plots/fig5_edgeRTT_vs_obslatency.png
analysis_outputs/plots/fig6_first_observer_share.png
analysis_outputs/plots/fig7_tcp_tls_connect_by_region.png
analysis_outputs/plots/fig8_coinbase_boxplot.png
```

Presentation:

```text
analysis_outputs/Final_Project_Presentation.pptx
```

## 10. Analysis Methodology

### 10.1 Market latency analysis

The market latency analysis streams each market CSV and computes:

- row counts,
- parse failures,
- negative-latency rows,
- min, p1, p25, median, mean, p75, p95, p99, p99.9, max, and standard
  deviation of observation latency,
- duration coverage,
- peer IP distribution.

The key formula is:

```text
latency_ms = (arrival_time_unix_ns - exchange_event_time_ns) / 1,000,000
```

The analysis reports all percentiles over the full population for each file,
not over a statistical sample.

### 10.2 Network probe analysis

The network probe analysis parses `network_probe.jsonl` files and summarizes:

- record counts by type,
- probe time coverage,
- ICMP RTT distributions,
- packet loss,
- TCP/TLS connect distributions,
- traceroute hop counts,
- dominant ASN paths,
- endpoint ASN,
- endpoint geolocation.

The network analysis is used to explain why observation latency differs across
regions.

### 10.3 Matched-trade analysis

The matched-pair analysis uses a 30-minute Coinbase window:

```text
2026-05-23T00:00:00Z to 2026-05-23T00:30:00Z
```

For each `trade_id` present in all six regions, the analysis identifies the
earliest observer by comparing `arrival_time_unix_ns`.

The matched window contained 18,566 Coinbase trades observed by all six
regions.

### 10.4 Reverification

The file `analysis_outputs/reverification_audit.md` rechecks the empirical
claims against the machine-readable outputs and identifies wording changes
needed to avoid overclaiming.

Important audit notes:

- Coinbase count spread should be described as within 0.2%, not 0.1%.
- The Tokyo AWS/GCP pair should be called effectively tied, not a statistical
  tie unless a formal test is added.
- The TCP/TLS setup claim should be strongest for the Tokyo pair, where ICMP
  RTTs are genuinely similar.
- "Prove" should be avoided for geolocation or topology inferences; use
  "strongly indicate" or "consistent with."

## 11. Data Quality Findings

### 11.1 Coinbase

Coinbase data is the strongest part of the study.

The staged analysis reports six full-week Coinbase feeds:

| Region | Coinbase rows | Median latency (ms) | Duration |
|---|---:|---:|---:|
| `aws-us-east-1` | 3,735,768 | 6.489 | about 168 h |
| `gcp-us-east1` | 3,737,031 | 16.758 | about 168 h |
| `aws-us-west-2` | 3,733,735 | 45.130 | about 168 h |
| `gcp-us-west1` | 3,735,695 | 59.777 | about 168 h |
| `gcp-asia-northeast1` | 3,733,798 | 89.967 | about 168 h |
| `aws-ap-northeast-1` | 3,732,301 | 91.713 | about 168 h |

Coinbase quality summary:

- all six regions present,
- counts within about 0.2%,
- no parse failures,
- no negative-latency rows,
- full 168-hour coverage.

### 11.2 Kraken

In the pushed analysis staging view, Kraken data is present for four regions:

| Region | Kraken rows | Median latency (ms) |
|---|---:|---:|
| `aws-us-east-1` | 352,256 | 44.045 |
| `aws-us-west-2` | 352,107 | 81.213 |
| `gcp-us-west1` | 352,291 | 89.529 |
| `aws-ap-northeast-1` | 352,023 | 116.727 |

Kraken is not claimed for all six regions in the pushed analysis. Claims about
Kraken must be limited to the four regions above.

### 11.3 Clock quality

End-of-run chrony RMS offsets in the analysis audit:

| Region | End RMS offset |
|---|---:|
| `aws-ap-northeast-1` | 1.35 microseconds |
| `aws-us-east-1` | 7.02 microseconds |
| `aws-us-west-2` | 3.63 microseconds |
| `gcp-asia-northeast1` | 11.06 microseconds |
| `gcp-us-west1` | 97.26 microseconds |
| `gcp-us-east1` | no chrony file in staged analysis |

For the five regions with clock data, sub-millisecond clock offsets are far
smaller than the 10-90 ms effects being analyzed. This supports millisecond
cross-region comparisons.

### 11.4 Reconnects and logs

The analysis reports that market-data feeds were stable:

- roughly 10-14 reconnects per feed over seven days,
- no Python crashes in stderr logs,
- reconnects were upstream or benign WebSocket events,
- packet loss medians were 0%.

Rare long-tail latency values are consistent with reconnect windows.

## 12. Main Findings

### 12.1 Coinbase region ranking

Coinbase observation latency ranks as:

```text
aws-us-east-1
gcp-us-east1
aws-us-west-2
gcp-us-west1
gcp-asia-northeast1
aws-ap-northeast-1
```

Numerically:

| Rank | Region | Cloud | Median (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---:|---:|---:|
| 1 | `aws-us-east-1` | AWS | 6.489 | 47.632 | 184.797 |
| 2 | `gcp-us-east1` | GCP | 16.758 | 66.498 | 258.778 |
| 3 | `aws-us-west-2` | AWS | 45.130 | 86.782 | 186.422 |
| 4 | `gcp-us-west1` | GCP | 59.777 | 102.881 | 205.005 |
| 5 | `gcp-asia-northeast1` | GCP | 89.967 | 149.173 | 300.178 |
| 6 | `aws-ap-northeast-1` | AWS | 91.713 | 156.613 | 296.621 |

This ranking holds at median, p95, and p99.

### 12.2 Earliest observer

In the matched 30-minute Coinbase test:

| Region | First-observer count | Share |
|---|---:|---:|
| `aws-us-east-1` | 17,888 | 96.348% |
| `gcp-us-east1` | 659 | 3.549% |
| `gcp-us-west1` | 19 | 0.102% |
| `aws-us-west-2` | 0 | 0% |
| `gcp-asia-northeast1` | 0 | 0% |
| `aws-ap-northeast-1` | 0 | 0% |

This strongly supports the claim that `aws-us-east-1` saw Coinbase trades first
in that matched window.

### 12.3 US regions earlier than Asia regions

All four US-region Coinbase medians are lower than both Asia-region medians:

```text
max US median = 59.777 ms
min Asia median = 89.967 ms
gap = 30.190 ms
```

This should be interpreted as a US-origin exchange proximity effect, not as a
claim that US cloud infrastructure is generally better.

### 12.4 RTT does not predict observation latency

Median ICMP RTT to the Coinbase Cloudflare edge:

| Region | Edge RTT median (ms) | Coinbase median latency (ms) |
|---|---:|---:|
| `aws-us-east-1` | 1.485 | 6.489 |
| `gcp-asia-northeast1` | 2.198 | 89.967 |
| `aws-ap-northeast-1` | 2.346 | 91.713 |
| `aws-us-west-2` | 5.350 | 45.130 |
| `gcp-us-west1` | 7.602 | 59.777 |
| `gcp-us-east1` | 11.052 | 16.758 |

The ordering by RTT is not the ordering by observation latency. This is the
main topology insight: Cloudflare anycast edge RTT is local and small, while
market-data feed delivery depends on how the live exchange feed reaches each
regional edge.

### 12.5 Cloudflare-centric topology

Traceroute and ASN data show that both exchanges are fronted by Cloudflare
AS13335. Dominant paths are:

```text
AWS AS16509 -> Cloudflare AS13335
GCP AS15169 -> Cloudflare AS13335
```

No dominant third-party transit AS appears. This supports the interpretation
that the observed differences are not caused by arbitrary transit-provider path
diversity.

### 12.6 No blanket AWS-vs-GCP winner

Approximate Coinbase provider pair comparisons:

| Pair | AWS median (ms) | GCP median (ms) | Interpretation |
|---|---:|---:|---|
| US-East | 6.489 | 16.758 | AWS earlier |
| US-West | 45.130 | 59.777 | AWS earlier over full week |
| Tokyo | 91.713 | 89.967 | Effectively tied; GCP slightly earlier |

The US-West pair reversed in the 30-minute matched window. Therefore, the data
does not support "AWS is faster than GCP" as a general conclusion.

### 12.7 Kraken results

Kraken showed the same broad geographic direction in the four regions with
data:

```text
aws-us-east-1 < aws-us-west-2 < gcp-us-west1 < aws-ap-northeast-1
```

But Kraken claims are lower confidence because only four of six regions are
available in the pushed analysis.

### 12.8 IP geolocation is unreliable for Cloudflare anycast

Endpoint geolocation records report Cloudflare IPs as San Francisco, US for all
regions. That is the anycast prefix registration location, not the actual
serving location.

Example: Tokyo observers had about 2.2 ms RTT to Cloudflare IPs that geolocate
to San Francisco. A real Tokyo-to-San-Francisco RTT would be far larger. The
low RTT strongly indicates regional serving.

## 13. Verified Claims

The pushed `claims.md` and `reverification_audit.md` support 13 claims. The
safe, final wording is summarized below.

### C1. Coinbase observation-latency ranking

For Coinbase BTC-USD, `aws-us-east-1` is fastest by median, followed by
`gcp-us-east1`, `aws-us-west-2`, `gcp-us-west1`, `gcp-asia-northeast1`, and
`aws-ap-northeast-1`. This ranking holds at median, p95, and p99.

Confidence: High.

### C2. `aws-us-east-1` is earliest in a matched per-trade test

In the 30-minute matched Coinbase window, `aws-us-east-1` observed 96.348% of
matched trades first.

Confidence: High for the tested window.

### C3. Tokyo observers are slowest for Coinbase

Both Tokyo observers have the highest Coinbase median observation latency,
about 13-14 times the median of `aws-us-east-1`.

Confidence: High, but do not over-rank the two Tokyo regions against each
other because their medians differ by only about 1.7 ms.

### C4. Kraken ranking is available for four regions

For Kraken in the four analyzed regions:

```text
aws-us-east-1 < aws-us-west-2 < gcp-us-west1 < aws-ap-northeast-1
```

Confidence: Medium because two GCP regions are missing in the staged analysis.

### C5. US observers see Coinbase earlier than Asia observers

All US-region medians are lower than both Asia-region medians. This reflects
proximity to US-origin exchanges, not a general infrastructure claim.

Confidence: High for these exchanges.

### C6. No blanket AWS-vs-GCP provider advantage

AWS leads in two full-week approximate pairs, but the Tokyo pair is effectively
tied and the US-West pair reverses in the matched window. No provider-wide
advantage is supported.

Confidence: Medium.

### C7. Edge RTT does not predict observation latency

RTT to Cloudflare edge is small everywhere and effectively uncorrelated with
observation latency. This supports the conclusion that local edge RTT is not
the dominant latency component.

Confidence: High.

### C8. Interdomain path is cloud provider AS to Cloudflare AS13335

The dominant ASN path is AWS AS16509 or GCP AS15169 followed by Cloudflare
AS13335. No third-party transit AS dominates.

Confidence: High.

### C9. Clock sync is sufficient for millisecond comparison

End-of-run clock offsets are sub-millisecond for all five regions with chrony
data. This is much smaller than the observed 10-90 ms differences.

Confidence: High, with `gcp-us-east1` clock quality unverified in the staged
analysis.

### C10. Coinbase completeness is high; some auxiliary data is scoped

All six Coinbase feeds are complete in the staged analysis. `gcp-us-east1`
auxiliary data is incomplete there, so network/topology/clock claims about
that region are scoped.

Confidence: High.

### C11. GCP TCP/TLS setup is higher than AWS, especially in Tokyo

Median TCP/TLS setup time is 17-24 ms for AWS and 57-82 ms for GCP. The Tokyo
pair is the cleanest comparison because ICMP RTT is similarly low for both
providers there.

Confidence: Medium.

### C12. Feeds were stable

Reconnect counts were low, stderr logs were clean, and packet loss medians were
0%.

Confidence: High.

### C13. Endpoint geolocation is not reliable for Cloudflare anycast

All Cloudflare endpoint IPs geolocate to San Francisco, but low local RTTs show
that this is not the actual serving location. Geolocation is not used for
physical-distance claims.

Confidence: High.

## 14. Claims That Should Not Be Made

The project should not claim:

- AWS is generally faster than GCP.
- US cloud infrastructure is generally faster than Asian cloud infrastructure.
- The measured latency gap is purely caused by Cloudflare backhaul.
- The metric is pure one-way network latency.
- The Kraken result is a full six-region comparison.
- `gcp-us-east1` has full-week network/topology/clock evidence in the staged
  analysis.
- Sub-millisecond region rankings are meaningful.

These statements either overgeneralize, infer causality, or exceed the data
coverage.

## 15. Figures And Tables

The key figures are:

| Figure | File | Purpose |
|---|---|---|
| Fig. 1 | `fig1_coinbase_median_p95_by_region.png` | Coinbase median and p95 by region |
| Fig. 2 | `fig2_coinbase_latency_cdf.png` | Coinbase latency distributions |
| Fig. 3 | `fig3_kraken_median_p95_by_region.png` | Kraken medians and p95 for four regions |
| Fig. 4 | `fig4_aws_vs_gcp_by_locality.png` | AWS/GCP approximate pair comparison |
| Fig. 5 | `fig5_edgeRTT_vs_obslatency.png` | Edge RTT vs observation latency |
| Fig. 6 | `fig6_first_observer_share.png` | Matched-trade first-observer share |
| Fig. 7 | `fig7_tcp_tls_connect_by_region.png` | TCP/TLS setup time by region |
| Fig. 8 | `fig8_coinbase_boxplot.png` | Coinbase latency distribution by region |

The most important figures for the final story are Fig. 1, Fig. 2, Fig. 5, and
Fig. 6.

## 16. Interpretation

The central result is that observation latency is not determined by the
observer's RTT to the nearby Cloudflare edge. Instead, market-data freshness
appears governed by how quickly the exchange's live feed reaches each regional
Cloudflare edge before being delivered to each observer.

This explains the otherwise surprising pattern:

- Tokyo has very low RTT to Cloudflare, about 2.2 ms.
- Tokyo still receives Coinbase events about 90 ms after the exchange event
  timestamp.
- `aws-us-east-1` has low RTT and low observation latency.
- The feed appears to originate near the US exchange origin and is delivered
  outward through Cloudflare's anycast/backbone infrastructure.

The project therefore supports a topology-aware interpretation: endpoint
fronting infrastructure and feed backhaul matter, while last-mile RTT alone is
not a sufficient predictor.

## 17. Limitations

### 17.1 Observation latency is not pure network latency

The metric includes exchange-side processing, WebSocket publication, Cloudflare
transport, network transit, and observer-side processing. These components
cannot be separated from the available data.

### 17.2 The exchanges are US-origin

The US-region advantage is specific to the exchanges studied. An Asia-origin
exchange could produce the opposite ranking.

### 17.3 Kraken coverage is incomplete in the staged analysis

Kraken claims are limited to four regions.

### 17.4 `gcp-us-east1` auxiliary coverage is incomplete in the staged analysis

Coinbase market data is full-week, but network/topology/clock information is
limited in the pushed analysis artifacts.

### 17.5 Clock snapshots are sparse

Chrony data is start/end only. Intra-week drift is not measured.

### 17.6 No formal statistical tests

Confidence levels are based on effect size, consistency, and data quality, not
on p-values.

### 17.7 Matched-pair analysis covers one 30-minute window

The matched first-observer test is strong for the selected window, but it is
not a full-week matched-pair result.

### 17.8 Co-located cloud pairs are approximate

AWS and GCP region labels do not imply identical physical facilities. Provider
comparisons are partly confounded by geography.

## 18. Reproducibility

The code used for collection is in:

```text
scripts/
```

The code used for pushed analysis is in:

```text
analysis_outputs/
```

Recommended read order:

```text
README.md
analysis_outputs/Final_Executive_Summary.md
analysis_outputs/claims.md
analysis_outputs/reverification_audit.md
analysis_outputs/Final_Methodology_and_Limitations.md
analysis_outputs/Final_Data_Quality_Report.md
analysis_outputs/Final_Complete_Report.md
```

To reproduce smoke runs, use:

```text
scripts/run_local_observer.ps1
scripts/deploy_aws_observers_ssh.ps1
scripts/deploy_gcp_observers_ssh.ps1
scripts/fetch_aws_results_ssh.ps1
scripts/fetch_gcp_results_ssh.ps1
```

To reproduce analysis outputs, use:

```text
analysis_outputs/market_latency.py
analysis_outputs/network_probe.py
analysis_outputs/matched_pairs.py
analysis_outputs/make_csv.py
analysis_outputs/plot_all.py
```

## 19. Security And Cost Notes

Do not publish:

- AWS private SSH keys,
- cloud account IDs if they should remain private,
- live public IP allowlists,
- raw state files with sensitive details.

Cloud instances should be stopped or deleted after collection. Stopped compute
does not keep charging as running compute, but attached disks may continue to
incur storage cost.

The final collection compute was stopped after fetch:

- AWS final instances: stopped.
- GCP final instances: TERMINATED.

## 20. Final Conclusion

The project successfully collected and analyzed a week of geodistributed
market-data observation data across AWS and GCP. The strongest empirical result
is that Coinbase observation latency varies sharply by region, from about 6.5
ms median in `aws-us-east-1` to about 90 ms in Tokyo, even though RTT to the
Cloudflare edge is small in all regions. This shows that last-mile RTT to the
fronting edge is not enough to explain market-data freshness.

The topology evidence shows that both exchange endpoints are fronted by
Cloudflare AS13335. The measured pattern is consistent with a live feed that
originates near the US exchange infrastructure and is then delivered through
Cloudflare's anycast/backbone infrastructure to regional edges. `aws-us-east-1`
was the earliest observer for 96.348% of matched Coinbase trades in the tested
30-minute window.

The project does not support a general AWS-vs-GCP claim or a general
US-vs-Asia infrastructure claim. The correct conclusion is narrower and more
useful: for these US-origin exchanges and this measurement period, observer
location relative to the exchange/fronting topology strongly affects when
market-data updates become visible to external clients, and topology-aware
features are necessary to interpret the results.

