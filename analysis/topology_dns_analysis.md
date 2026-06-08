# DNS, ASN, and Topology Analysis

Sources: `dns_endpoint_comparison.csv`, `dns_path_event_analysis.csv`, `revised_region_comparison.csv`, `topology_dns_summary.json` (from `intermediate/dns_samples.csv`, `traceroute_samples.csv`, `rtt_samples.csv`, and market-data `peer_ip`).

## 1. Endpoint identity (DNS / ASN / geolocation)

- Every region resolves the market-data hostnames to the **same Cloudflare anycast IP set** (Coinbase `ws-feed.exchange.coinbase.com` → {104.18.36.178, 172.64.151.78, …}; Kraken `ws.kraken.com` → 104.17.185-189.205). The resolved set is **identical across regions and never changes** during the run (`n_distinct_answer_sets = 1`, dominant share = 1.0 for all).
- The endpoint ASN is **AS13335 (Cloudflare)** for all regions (traceroute `endpoint_asn`, origin_asn cache). ipinfo geolocates all these IPs to **San Francisco, US**.
- Because DNS/ASN/geo are identical across regions, **DNS endpoint selection and endpoint ASN/geolocation cannot explain the observed lag differences.** This is the key reason RTT and geolocation mislead: ICMP/RTT and ipinfo describe the nearest *anycast edge*, not the actual data origin.

## 2. Did connected endpoint IP track lag? (no)

Regions split between two Coinbase IPs (104.18.36.178 vs 172.64.151.78), but both are the same ASN/geo and IP choice is uncorrelated with lag: e.g. aws-us-east-1 (172.64.151.78) lag 0 ms, gcp-asia (172.64.151.78) lag 80 ms, gcp-us-east1 (172.64.151.78) lag 10 ms. See `dns_endpoint_comparison.csv`.

## 3. Path / hop structure and path stability

| Exchange | Region | hop count (median) | distinct ASN-path sigs | ASN-path change events | endpoint ASN |
|---|---|---|---|---|---|
| coinbase | aws-us-east-1 | 13 | 3 | 22 | 13335 |
| coinbase | gcp-us-east1 | 4 | 1 | 0 | 13335 |
| coinbase | aws-us-west-2 | 9 | 1 | 0 | 13335 |
| coinbase | gcp-us-west1 | 4 | 2 | 134 | 13335 |
| coinbase | gcp-asia-northeast1 | 5 | 2 | 60 | 13335 |
| coinbase | aws-ap-northeast-1 | 9 | 2 | 3027 | 13335 |
| kraken | aws-us-east-1 | 13 | 2 | 30 | 13335 |
| kraken | aws-us-west-2 | 9 | 1 | 0 | 13335 |
| kraken | gcp-us-west1 | 4 | 2 | 138 | 13335 |
| kraken | aws-ap-northeast-1 | 9 | 2 | 2552 | 13335 |

Path stability varies a lot: **aws-ap-northeast-1** shows very high ASN-path churn (3027 Coinbase / 2552 Kraken change events) while aws-us-east-1 is stable (22). The high-churn region is also the slowest, but with only 6 regions we treat this as **consistent-with** (not proof of) a path-instability effect. Traceroutes terminate at the Cloudflare anycast edge, so they characterize the access path, not the hidden origin path.

## 4. Do fastest-observer changes coincide with DNS/path/RTT changes?

- Coinbase: **28** fastest-observer flips over 10,073 1-min windows (rate 0.00278). 1 near a path change; 4 with an RTT crossover. DNS: 0 changes all run.
- Kraken: **52** flips over 10,068 windows; 0 near a path change; 26 with an RTT crossover.
- Interpretation: fastest-observer changes are **rare and mostly transient near-ties**; they are **not** consistently associated with DNS or path changes in this dataset. See `dns_path_event_analysis.csv` and `plots/dns_or_path_change_timeline.png`.
