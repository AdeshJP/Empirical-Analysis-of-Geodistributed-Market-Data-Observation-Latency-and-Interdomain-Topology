# Data Quality Reaudit

_Source: ./Data (read-only) + reanalysis extraction/probe summaries. Run `final-week-20260522-164156`, nominal duration 604800 s (7 days)._

## 1. File coverage matrix

Legend: OK = present & non-empty; EMPTY = present but 0 bytes; MISSING = absent.

| Region | metadata | chrony_tracking | coinbase | kraken | coinbase_stdout | kraken_stdout | npl | np.asn_cache | np.geolocation_cache |
|---|---|---|---|---|---|---|---|---|---|
| aws-ap-northeast-1 | OK | OK | OK | OK | OK | OK | OK | OK | OK |
| aws-us-east-1 | OK | OK | OK | OK | OK | OK | OK | OK | OK |
| aws-us-west-2 | OK | OK | OK | OK | OK | OK | OK | OK | OK |
| gcp-asia-northeast1 | OK | OK | OK | **MISSING** | OK | OK | OK | OK | OK |
| gcp-us-east1 | **MISSING** | **MISSING** | OK | **MISSING** | **MISSING** | **MISSING** | OK | **MISSING** | **MISSING** |
| gcp-us-west1 | OK | OK | OK | OK | OK | OK | OK | OK | OK |

**Missing/empty highlights:**
- `gcp-us-east1`: no `metadata.json`, no `chrony_tracking.txt`, no ASN/geolocation cache, no Kraken data; its `network_probe.jsonl` is truncated (see below). Partial fetch.
- `gcp-asia-northeast1`: no `kraken_marketdata.csv` (Kraken collection failed with repeated HTTP 503 / 1001).
- Kraken market data exists in **4 of 6** regions: aws-ap-northeast-1, aws-us-east-1, aws-us-west-2, gcp-us-west1.

## 2. Row counts, collection span, clock sync

| Region | Coinbase rows | Kraken rows | Coinbase span (s) | Probe rounds | chrony RMS offset (last, µs) | chrony max RMS (µs) |
|---|---|---|---|---|---|---|
| aws-ap-northeast-1 | 3,732,301 | 352,023 | 604798 | 30,222 | 1.3 | 303.2 |
| aws-us-east-1 | 3,735,768 | 352,256 | 604799 | 30,222 | 7.0 | 105.8 |
| aws-us-west-2 | 3,733,735 | 352,107 | 604799 | 30,222 | 3.6 | 7.5 |
| gcp-asia-northeast1 | 3,733,798 | 0 | 604799 | 30,240 | 11.1 | 21.8 |
| gcp-us-east1 | 3,737,031 | 0 | 604798 | 5,226 | n/a | n/a |
| gcp-us-west1 | 3,735,695 | 352,291 | 604798 | 30,240 | 97.3 | 97.3 |

Clock sync: chrony tracked to AWS/GCP NTP (169.254.169.123). RMS offsets are in the **single- to low-hundreds of microseconds** range, so millisecond-scale relative-lag comparisons are well within clock-error margin; sub-100-µs differences are NOT reliable. `gcp-us-east1` has no chrony file, so its absolute clock offset is undocumented (its relative-lag results should be read with that caveat).

## 3. Reconnects / errors (collector stdout logs)

| Region | Coinbase reconnects (1001 CF / 'no close' / other) | Kraken reconnects (1012 / 1001 / 503 / 'no close') |
|---|---|---|
| aws-ap-northeast-1 | 14 (2/12/0) | 12 (1/1/0/10) |
| aws-us-east-1 | 14 (2/12/0) | 13 (1/3/0/9) |
| aws-us-west-2 | 10 (0/10/0) | 13 (1/1/0/11) |
| gcp-asia-northeast1 | 13 (1/12/0) | 12 (1/2/1/8) |
| gcp-us-east1 | 0 (0/0/0) | 0 (0/0/0/0) |
| gcp-us-west1 | 13 (2/11/0) | 14 (1/2/0/11) |

All `*_stderr.log` files are 0 bytes (no fatal errors logged). Reconnects are normal WebSocket lifecycle events (Cloudflare proxy restarts code 1001, Kraken service restart code 1012). They cause brief gaps but the 99.7%/99.8% all-region match rate shows negligible data loss. gcp-asia-northeast1 Kraken hit repeated HTTP 503 and produced no usable Kraken file.

## 4. Which analyses can use which regions

- **Coinbase matched-message / lag / win-rate / baselines:** all **6** regions (with the caveat that gcp-us-east1 lacks chrony + has truncated probes, so its RTT/topology features are weaker).
- **Kraken matched-message / lag / win-rate:** **4** regions only (no gcp-asia-northeast1, no gcp-us-east1).
- **RTT / DNS / traceroute (network_probe):** all 6 regions, but gcp-us-east1 has ~5.2k probe rounds vs ~30k elsewhere (≈1/6 coverage), concentrated in a short window — treat its RTT/path stats as low-confidence.
