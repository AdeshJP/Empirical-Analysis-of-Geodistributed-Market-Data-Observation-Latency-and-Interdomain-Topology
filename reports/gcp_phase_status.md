# GCP Phase Status

## What is ready

- GCP SSH deployment path: `scripts/deploy_gcp_observers_ssh.ps1`
- GCP SSH result fetcher: `scripts/fetch_gcp_results_ssh.ps1`
- Shared observer runner: `scripts/run_observer.sh`
- Shared analyzer: `scripts/analyze_study_run.py`

## GCP smoke run completed

The GCP deployment path successfully launched, fetched, analyzed, and stopped a 10-minute smoke run:

- Run ID: `gcp-3region-smoke-20260522-153835`
- Project: `encoded-density-497121-n4`
- Zones: `us-east1-b`, `us-west1-b`, `asia-northeast1-b`
- Observers: `gcp-us-east1`, `gcp-us-west1`, `gcp-asia-northeast1`
- Machine type: `e2-small`
- Market-data feeds: Coinbase `BTC-USD` and Kraken `BTC/USD`
- Network telemetry: DNS, TCP/TLS connect, ping, traceroute, endpoint geolocation, endpoint origin ASN, and per-hop ASN paths

Basic data-quality checks passed: all required files were present, no required market-data fields were missing, no duplicate message IDs appeared per observer, and no payload-hash conflicts appeared for matched messages. Chrony reported normal leap status on all three instances.

## Smoke result summary

- Market rows: `16024`
- Coinbase rows: `13880`
- Kraken rows: `2144`
- Messages matched by at least two observers: `5726`
- Messages matched by all three observers: `2656`
- Network probe rows: `1530`
- Traceroute records with ASN paths: `90/90`
- Endpoint geolocation successes: `390/390`

Generated reports:

- `reports/gcp-3region-smoke-20260522-153835_observation_lag_summary.csv`
- `reports/gcp-3region-smoke-20260522-153835_pairwise_skew_summary.csv`
- `reports/gcp-3region-smoke-20260522-153835_matched_observations.csv`
- `reports/gcp-3region-smoke-20260522-153835_network_feature_summary.csv`
- `reports/gcp-3region-smoke-20260522-153835_traceroute_path_summary.csv`

## Notes

The first GCP smoke exposed a bootstrap race: the observer service could start before the Python `websockets` dependency was installed. The deployer now waits for a bootstrap completion marker and verifies `python3 -c "import websockets"` before starting the observer service.

The successful smoke instances are stopped, not deleted, so remote logs remain recoverable. Stopped GCP instances can still incur persistent-disk charges.
