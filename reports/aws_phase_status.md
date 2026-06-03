# AWS Phase Status

## What is ready

- Multi-observer market-data collector: `scripts/marketdata_collector.py`
- DNS/TCP/ping/traceroute/ASN probe: `scripts/network_probe.py`
- Local observer runner: `scripts/run_local_observer.ps1`
- Combined-run analyzer: `scripts/analyze_study_run.py`
- S3-based AWS deployment path: `scripts/deploy_aws_observers.ps1`
- No-S3 SSH/SCP AWS deployment path: `scripts/deploy_aws_observers_ssh.ps1`
- SSH/SCP result fetcher: `scripts/fetch_aws_results_ssh.ps1`

## Local validation completed

The collector, probe, and analyzer were tested locally under `runs/local-smoke`. The local collector produced Coinbase BTC-USD `matches` rows, and the probe recorded DNS answers, TCP/TLS connect times, ping output, and traceroute output.

## AWS smoke run completed

The AWS SSH deployment path has successfully launched and fetched a 30-minute AWS smoke run:

- Run ID: `aws-3region-20260521-165236`
- Regions: `us-east-1`, `us-west-2`, `ap-northeast-1`
- Market-data feed collected: Coinbase `BTC-USD` `matches`
- Network telemetry collected: Coinbase WebSocket/API and Kraken WebSocket DNS, TCP/TLS connect, ping, traceroute, and origin-ASN probes
- Clock sync: chrony reported normal leap status and sub-millisecond offsets on all three instances

Basic data-quality checks passed for the smoke run: no missing required market-data fields, no duplicate Coinbase message IDs per observer, and no payload-hash disagreements for matched updates. The main limitation of this run is that instance starts were staggered: `us-east-1` began about 12 minutes before `us-west-2` and `ap-northeast-1`, so the all-three-observer overlap is smaller than the nominal 30-minute duration.

The runner now supports collecting both Coinbase and Kraken concurrently by setting `EXCHANGES=coinbase,kraken`, and the analyzer now loads multiple `*marketdata*.csv` files per observer.

Endpoint geolocation, per-hop ASN enrichment, and network-feature summaries are now ready. The probe emits cached `endpoint_geolocation` records for resolved endpoint IPs and cached ASN lookups for traceroute hops on Linux observers. The analyzer writes:

- `<run_id>_network_feature_summary.csv`: DNS answer sets, TCP/TLS connect timing, ping RTT/jitter, traceroute hop/path-change counts, ASN-path change counts, origin ASNs, and endpoint geolocation rollups
- `<run_id>_traceroute_path_summary.csv`: per-observer/per-endpoint IP-path and ASN-path signatures with first/last seen timestamps

## Next command for final week-long AWS run

The default observer set is AWS `us-east-1`, `us-west-2`, `ap-northeast-1` Tokyo, and `eu-central-1` Frankfurt. This command runs for 7 days:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\deploy_aws_observers_ssh.ps1 -DurationMinutes 10080 -ProbeIntervalSec 60 -Exchanges coinbase,kraken
```

Then fetch and analyze after the run duration:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\fetch_aws_results_ssh.ps1 -ManifestPath aws_state\last_run_ssh.json -Analyze -StopAfterFetch
```

For a simultaneous local observer, use the same `run_id` shown in `aws_state\last_run_ssh.json`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\run_local_observer.ps1 -RunId <run_id_from_manifest> -DurationSec 604800 -ProbeIntervalSec 60 -Observer local -Exchanges coinbase,kraken
```

## Measurement limitation to report honestly

The study can collect forward-path evidence from each observer to the exchange-facing endpoint: DNS answers, selected peer IP, endpoint ASN/origin prefix, TCP/TLS connect time, ping RTT, and traceroute/MTR hop path. It cannot directly observe the reverse path from Coinbase/Cloudflare back to the observer, and Coinbase's true origin server is likely hidden behind Cloudflare. Public BGP data can support the explanation, but it is control-plane evidence, not proof of the exact data-plane path used by a WebSocket message.
