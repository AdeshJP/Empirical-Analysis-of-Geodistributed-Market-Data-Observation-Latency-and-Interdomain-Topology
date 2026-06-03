# ECS 252 Market-Data Observation Latency Study

This repository contains the collection and analysis code for an ECS 252
network-measurement study of geodistributed cryptocurrency market-data
observation latency. The project measures when identical live Coinbase and
Kraken market-data messages are observed from different AWS and GCP regions,
then relates the observed timing differences to DNS, RTT, TCP connect time,
traceroute paths, endpoint geolocation, and ASN information.

## Research Question

To what extent does geographic location influence the speed at which
market-data updates from major cryptocurrency exchanges are observed, and how
can discrepancies in observation time be explained by measurable network
features such as RTT, DNS endpoint selection, traceroute-derived paths,
endpoint geolocation, and ASN topology?

The core metric is relative observation lag:

```text
L(m, v) = arrival_time(m, v) - min_arrival_time(m)
```

where `m` is a matched market-data message and `v` is an observer. This avoids
claiming absolute exchange-to-client one-way delay while directly measuring how
far behind the earliest observer each region was for the same message.

## Current Status

The final one-week AWS plus GCP data collection has completed.

Final run ID:

```text
final-week-20260522-164156
```

Final data folder:

```text
runs/final-week-20260522-164156
```

Validation summary:

```text
reports/final-week-20260522-164156_validation_summary.json
```

Cloud compute status after fetch:

- AWS final instances: stopped
- GCP final instances: TERMINATED
- Temporary AWS SSH ingress rule used for fetch: removed

Important cost note: stopped/terminated instances may still have attached boot
disks. Delete old smoke/final instances and disks only after confirming that
the local data has been backed up.

## Final Run Topology

The final run used six observers: three AWS regions and three GCP zones.

| Observer | Cloud | Region/zone | Instance type |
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
| Duration | `10080` minutes, one week |
| Market symbol | `BTC-USD` for Coinbase, normalized to `BTC/USD` for Kraken |
| Exchanges | Coinbase, Kraken |
| Network probe interval | `60` seconds |
| Transport for fetch/deploy | SSH / `scp` / `gcloud compute ssh` |

## Data Cadence

Market data and network telemetry use different collection cadences.

Market-data CSVs are event-driven. Coinbase and Kraken are WebSocket feeds, so
rows are written whenever live exchange messages arrive. They are not sampled
every fixed number of seconds.

Network telemetry is fixed-interval. For the final run, `probe_interval_sec`
was `60`, so every observer ran the network probe cycle once per minute.

Each network probe cycle measured these endpoints:

```text
ws-feed.exchange.coinbase.com:443
api.exchange.coinbase.com:443
ws.kraken.com:443
```

Chrony clock status was recorded at observer start and observer end, not every
minute.

## Final Data Validation

The final downloaded data passed the local validation checks.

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

Per-observer row counts:

| Observer | Market rows | Network rows | Missing files | Missing network record types |
|---|---:|---:|---:|---:|
| `aws-ap-northeast-1` | 4,084,324 | 513,774 | 0 | 0 |
| `aws-us-east-1` | 4,088,024 | 513,774 | 0 | 0 |
| `aws-us-west-2` | 4,085,842 | 513,774 | 0 | 0 |
| `gcp-asia-northeast1` | 4,085,911 | 514,080 | 0 | 0 |
| `gcp-us-east1` | 4,089,473 | 514,080 | 0 | 0 |
| `gcp-us-west1` | 4,087,986 | 514,080 | 0 | 0 |

The network logs include all required record types:

- `dns`
- `tcp_connect_hostname`
- `tcp_connect_ip`
- `ping`
- `traceroute`
- `endpoint_geolocation`
- `origin_asn`

Chrony snapshots were present for every observer, with sub-millisecond offsets
in the saved tracking output.

## Repository Layout

```text
.
|-- finalAbstract.tex
|-- README.md
|-- scripts/
|   |-- marketdata_collector.py
|   |-- network_probe.py
|   |-- run_observer.sh
|   |-- run_local_observer.ps1
|   |-- deploy_aws_observers_ssh.ps1
|   |-- fetch_aws_results_ssh.ps1
|   |-- deploy_gcp_observers_ssh.ps1
|   |-- fetch_gcp_results_ssh.ps1
|   |-- analyze_study_run.py
|   |-- analyze_observation_lag.py
|   `-- stop_aws_observers.ps1
|-- reports/
|   |-- analysis_plan_one_page.md
|   |-- final-week-20260522-164156_validation_summary.json
|   `-- smoke-run analysis outputs
|-- runs/
|   |-- final-week-20260522-164156/
|   |-- aws-3region-smoke-*/
|   |-- gcp-3region-smoke-*/
|   `-- local smoke runs
|-- aws_state/
|   |-- last_run_ssh.json
|   `-- keys/
`-- gcp_state/
    `-- last_run_gcp_ssh.json
```

Do not publish `aws_state/keys/` or any cloud state files that contain private
keys, account details, instance IDs, or public IPs.

## Requirements

Local machine:

- Windows PowerShell
- Python 3.11 or compatible Python 3
- Python packages used by scripts:
  - `websockets`
  - `pandas`
  - `matplotlib`
- OpenSSH client with `ssh` and `scp`
- `tar`
- AWS CLI v2, authenticated with permission to create, describe, stop, and
  terminate EC2 instances
- Google Cloud SDK, authenticated with permission to create, SSH into, stop,
  and delete Compute Engine instances

Remote observers install their own runtime packages during deployment. AWS uses
Amazon Linux 2023 packages such as Python, chrony, traceroute, mtr, bind-utils,
and iputils. GCP uses Debian 12 packages such as Python, chrony, traceroute,
mtr-tiny, dnsutils, and iputils-ping.

## Scripts

### Market-data Collector

`scripts/marketdata_collector.py` subscribes to one exchange feed and writes a
CSV file.

Supported exchanges:

- Coinbase WebSocket: `wss://ws-feed.exchange.coinbase.com`
- Kraken WebSocket v2: `wss://ws.kraken.com/v2`

Important market CSV columns:

| Column | Meaning |
|---|---|
| `observer` | Logical observer name, such as `aws-us-east-1` |
| `observer_type` | Observer type, such as `aws`, `gcp`, or `local` |
| `cloud_provider` | Cloud provider label |
| `region` | Region label |
| `availability_zone` | Cloud zone/AZ when available |
| `instance_id` | Cloud instance identifier |
| `exchange` | `coinbase` or `kraken` |
| `symbol` | Market symbol |
| `channel` | Exchange channel, such as `matches` or `trade` |
| `message_id` | Normalized message/trade identifier |
| `trade_id` | Trade identifier when available |
| `exchange_event_time` | Timestamp supplied by the exchange |
| `arrival_time_unix_ns` | Local receive time in Unix nanoseconds |
| `arrival_time_monotonic_ns` | Local monotonic timestamp |
| `payload_hash` | Normalized hash for cross-observer consistency checks |
| `price` | Trade/match price when present |
| `raw_size_bytes` | Raw message size |
| `endpoint_hostname` | Feed hostname |
| `endpoint_dns_answers` | DNS answers observed by the collector |
| `peer_ip` | Connected peer IP |
| `peer_port` | Connected peer port |

### Network Probe

`scripts/network_probe.py` writes JSON Lines records to `network_probe.jsonl`.

It records:

- DNS resolution
- TCP connect by hostname
- TCP connect by resolved IP
- ICMP ping / RTT where available
- traceroute hops
- endpoint geolocation
- origin ASN lookup
- traceroute ASN paths

Each line is one JSON object with a `record_type` field.

### Observer Runner

`scripts/run_observer.sh` is installed on each cloud VM. It starts:

- one network probe process
- one Coinbase market collector
- one Kraken market collector
- chrony tracking before and after the run

The cloud deploy scripts write a systemd unit called `ecs252-observer.service`
that runs this script.

## Running A Local Smoke Test

From the repository root:

```powershell
cd "C:\ECS 252"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

& .\scripts\run_local_observer.ps1 `
  -RunId local-test `
  -Observer local-test `
  -DurationSec 600 `
  -ProbeIntervalSec 60 `
  -Exchanges @("coinbase","kraken")
```

Output is written to:

```text
runs/local-test/local-test
```

## Running A 3-Region AWS Smoke Test

This launches exactly three AWS observers for 10 minutes.

```powershell
cd "C:\ECS 252"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$RunId = "aws-3region-smoke-$(Get-Date -Format yyyyMMdd-HHmmss)"

& .\scripts\deploy_aws_observers_ssh.ps1 `
  -Regions @("us-east-1","us-west-2","ap-northeast-1") `
  -DurationMinutes 10 `
  -ProbeIntervalSec 60 `
  -Exchanges @("coinbase","kraken") `
  -RunId $RunId
```

Fetch, analyze, and stop after the smoke:

```powershell
& .\scripts\fetch_aws_results_ssh.ps1 `
  -ManifestPath aws_state\last_run_ssh.json `
  -Analyze `
  -StopAfterFetch
```

## Running A 3-Region GCP Smoke Test

This launches exactly three GCP observers for 10 minutes.

```powershell
cd "C:\ECS 252"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$RunId = "gcp-3region-smoke-$(Get-Date -Format yyyyMMdd-HHmmss)"

& .\scripts\deploy_gcp_observers_ssh.ps1 `
  -Zones @("us-east1-b","us-west1-b","asia-northeast1-b") `
  -DurationMinutes 10 `
  -ProbeIntervalSec 60 `
  -Exchanges @("coinbase","kraken") `
  -RunId $RunId
```

Fetch, analyze, and stop after the smoke:

```powershell
& .\scripts\fetch_gcp_results_ssh.ps1 `
  -ManifestPath gcp_state\last_run_gcp_ssh.json `
  -Analyze `
  -StopAfterFetch
```

## Running The Final AWS Plus GCP Collection

Use one shared run ID for both clouds so both fetch scripts write into the same
run folder.

```powershell
cd "C:\ECS 252"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force

$RunId = "final-week-$(Get-Date -Format yyyyMMdd-HHmmss)"

& .\scripts\deploy_aws_observers_ssh.ps1 `
  -Regions @("us-east-1","us-west-2","ap-northeast-1") `
  -DurationMinutes 10080 `
  -ProbeIntervalSec 60 `
  -Exchanges @("coinbase","kraken") `
  -RunId $RunId

& .\scripts\deploy_gcp_observers_ssh.ps1 `
  -Zones @("us-east1-b","us-west1-b","asia-northeast1-b") `
  -DurationMinutes 10080 `
  -ProbeIntervalSec 60 `
  -Exchanges @("coinbase","kraken") `
  -RunId $RunId
```

After the duration completes, fetch both providers into the same output folder
and stop compute. Fetch before stopping whenever possible so public IP changes
do not break SSH.

```powershell
& .\scripts\fetch_aws_results_ssh.ps1 `
  -ManifestPath aws_state\last_run_ssh.json `
  -OutDir runs\$RunId `
  -StopAfterFetch

& .\scripts\fetch_gcp_results_ssh.ps1 `
  -ManifestPath gcp_state\last_run_gcp_ssh.json `
  -OutDir runs\$RunId `
  -StopAfterFetch
```

If the local AWS public IP changed between launch and fetch, update the AWS
security group ingress for SSH or fetch from the original IP. If AWS CLI
credentials expire, refresh with:

```powershell
aws login
```

## Analysis Workflow

For smoke runs and smaller datasets:

```powershell
python scripts\analyze_study_run.py `
  --input-root runs\aws-3region-smoke-20260522-140945 `
  --outdir reports
```

The analyzer produces:

- `<run_id>_observation_lag_summary.csv`
- `<run_id>_pairwise_skew_summary.csv`
- `<run_id>_matched_observations.csv`
- `<run_id>_observation_lag_cdf.png`
- `<run_id>_network_feature_summary.csv`
- `<run_id>_traceroute_path_summary.csv`

Important memory note: `scripts/analyze_study_run.py` uses pandas and loads all
market-data CSVs at once. It works for smoke runs, but the final dataset has
24.5 million market rows and is too large for an 8 GB laptop without a
memory-safe rewrite or a larger analysis machine.

Recommended next step for final analysis:

- Run the existing analyzer on a machine with substantially more RAM, or
- rewrite the matching and aggregation steps with a streaming approach, DuckDB,
  SQLite, Polars lazy scans, or chunked pandas.

The final validation summary already confirms that the final raw dataset is
complete and internally consistent.

## Data Quality Checks

The final validator checks:

- every observer folder has Coinbase, Kraken, network probe, caches, metadata,
  and chrony files
- required market-data columns exist
- required market-data fields are non-empty
- no duplicate `(observer, exchange, symbol, message_id)` keys
- no payload hash conflicts for matched global message keys
- `network_probe.jsonl` has valid JSON
- all required network record types are present
- traceroute records include ASN path data
- chrony tracking files exist

The validation artifact is:

```text
reports/final-week-20260522-164156_validation_summary.json
```

## Interpretation Notes

- Market-data arrival time is measured at the observer process, not at the
  exchange.
- The project analyzes relative observation lag, not absolute one-way network
  delay.
- Exchange-side batching, fan-out, and WebSocket infrastructure can influence
  observed timings.
- DNS and traceroute are explanatory evidence, not proof of causality.
- Endpoint geolocation can be imperfect and should be treated as supporting
  evidence.
- Cloud-provider routing policy and private backbone paths can make geography
  alone misleading.

## Cloud Cleanup

List AWS study instances:

```powershell
$regions = @("us-east-1","us-west-2","ap-northeast-1")
foreach ($r in $regions) {
  aws ec2 describe-instances `
    --region $r `
    --filters "Name=tag:Project,Values=ecs252-market-latency" `
    --query "Reservations[].Instances[].{Id:InstanceId,State:State.Name,RunId:Tags[?Key=='RunId']|[0].Value}" `
    --output table
}
```

List GCP study instances:

```powershell
gcloud compute instances list `
  --filter="labels.project=ecs252-market-latency OR name~ecs252" `
  --format="table(name,zone,status,machineType.basename(),labels.run_id)"
```

Stopping instances stops compute charges, but attached disks may still be
billed. After confirming the local data is complete and backed up, old smoke
instances and their disks can be deleted through the AWS and GCP consoles or
the corresponding CLI commands.

## Security Notes

- Do not commit private SSH keys from `aws_state/keys/`.
- Do not publish raw manifests if account IDs, instance IDs, public IPs, or
  local IP allowlists should remain private.
- Keep cloud instances stopped or deleted when not collecting.
- Avoid leaving broad SSH ingress rules open.

## Known Limitations

- Final analysis outputs for the full week are not yet generated because the
  current pandas analyzer is memory-heavy for the full dataset.
- The final run used six cloud observers and no local observer.
- The network probe interval was 60 seconds, not 5 seconds.
- Traceroute behavior varies by endpoint and cloud network; missing private-hop
  ASN labels are expected for internal cloud hops.
- Geolocation data is cached and coarse.

## Key Project Files

| File | Purpose |
|---|---|
| `finalAbstract.tex` | Paper abstract, research question, hypothesis, method |
| `reports/analysis_plan_one_page.md` | Original analysis plan |
| `scripts/marketdata_collector.py` | Coinbase/Kraken WebSocket collector |
| `scripts/network_probe.py` | DNS, RTT, TCP, traceroute, geo, ASN probe |
| `scripts/run_observer.sh` | Remote observer runner used by systemd |
| `scripts/deploy_aws_observers_ssh.ps1` | AWS SSH deployment |
| `scripts/fetch_aws_results_ssh.ps1` | AWS result fetch and stop |
| `scripts/deploy_gcp_observers_ssh.ps1` | GCP SSH deployment |
| `scripts/fetch_gcp_results_ssh.ps1` | GCP result fetch and stop |
| `scripts/analyze_study_run.py` | Smoke/small-run analysis pipeline |
| `reports/final-week-20260522-164156_validation_summary.json` | Final-run validation summary |
