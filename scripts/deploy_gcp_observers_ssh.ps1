param(
    [string]$ProjectName = "ecs252-market-latency",
    [string]$ProjectId = "",
    [string[]]$Zones = @("us-east1-b", "us-west1-b", "asia-northeast1-b"),
    [string]$MachineType = "e2-small",
    [int]$DurationMinutes = 10,
    [int]$ProbeIntervalSec = 60,
    [string[]]$Exchanges = @("coinbase", "kraken"),
    [string]$Symbol = "BTC-USD",
    [string]$AllowedCidr = "",
    [string]$RunId = ("gcp-3region-smoke-" + (Get-Date -Format "yyyyMMdd-HHmmss")),
    [string]$GcloudPath = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$StateDir = Join-Path $Root "gcp_state"
$RemoteDir = Join-Path $StateDir "remote_start"
New-Item -ItemType Directory -Force -Path $StateDir, $RemoteDir | Out-Null

function Resolve-Gcloud {
    param([string]$RequestedPath)
    if ($RequestedPath -and (Test-Path $RequestedPath)) { return $RequestedPath }
    $Command = Get-Command gcloud -ErrorAction SilentlyContinue
    if ($Command) { return $Command.Source }
    $Local = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (Test-Path $Local) { return $Local }
    throw "gcloud was not found. Install Google Cloud SDK and authenticate first."
}

$Gcloud = Resolve-Gcloud -RequestedPath $GcloudPath

function Invoke-Gcloud {
    param([Parameter(Mandatory = $true)][string[]]$Arguments, [switch]$IgnoreErrors)
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $Output = & $Gcloud @Arguments 2>&1
    $ExitCode = $LASTEXITCODE
    $ErrorActionPreference = $PreviousErrorActionPreference
    $global:LASTEXITCODE = $ExitCode
    if ($ExitCode -ne 0 -and -not $IgnoreErrors) {
        throw "gcloud $($Arguments -join ' ') failed:`n$Output"
    }
    return $Output
}

function Get-GcloudText {
    param([string[]]$Arguments)
    return ((Invoke-Gcloud -Arguments $Arguments) | Out-String).Trim()
}

function Get-RegionFromZone {
    param([string]$Zone)
    return ($Zone -replace "-[a-z]$", "")
}

function Get-SafeLabel {
    param([string]$Value)
    $Safe = ($Value.ToLowerInvariant() -replace "[^a-z0-9_-]", "-")
    if ($Safe.Length -gt 63) { return $Safe.Substring(0, 63) }
    return $Safe
}

if (-not $ProjectId) {
    $ProjectId = Get-GcloudText @("config", "get-value", "project", "--quiet")
}
if (-not $ProjectId -or $ProjectId -eq "(unset)") {
    throw "No GCP project is configured. Run 'gcloud config set project PROJECT_ID' or pass -ProjectId."
}

if (-not $AllowedCidr) {
    try {
        $AllowedCidr = ((Invoke-RestMethod -Uri "https://checkip.amazonaws.com" -TimeoutSec 10).Trim() + "/32")
    } catch {
        throw "Could not detect public IP. Pass -AllowedCidr x.x.x.x/32."
    }
}

$DurationSec = $DurationMinutes * 60
$ExchangeList = $Exchanges -join ","
$NetworkTag = "ecs252-market-latency"
$FirewallName = "ecs252-market-latency-ssh"
$Launched = @()

Write-Host "Using GCP project $ProjectId"
Write-Host "Run ID: $RunId"
Write-Host "SSH allowed from $AllowedCidr"

Invoke-Gcloud -Arguments @("services", "enable", "compute.googleapis.com", "--project", $ProjectId, "--quiet") | Out-Null

Invoke-Gcloud -Arguments @("compute", "firewall-rules", "describe", $FirewallName, "--project", $ProjectId, "--format", "json") -IgnoreErrors | Out-Null
if ($LASTEXITCODE -ne 0) {
    Invoke-Gcloud -Arguments @(
        "compute", "firewall-rules", "create", $FirewallName,
        "--project", $ProjectId,
        "--direction", "INGRESS",
        "--priority", "1000",
        "--network", "default",
        "--action", "ALLOW",
        "--rules", "tcp:22",
        "--source-ranges", $AllowedCidr,
        "--target-tags", $NetworkTag,
        "--quiet"
    ) | Out-Null
} else {
    Invoke-Gcloud -Arguments @(
        "compute", "firewall-rules", "update", $FirewallName,
        "--project", $ProjectId,
        "--source-ranges", $AllowedCidr,
        "--target-tags", $NetworkTag,
        "--quiet"
    ) | Out-Null
}

foreach ($Zone in $Zones) {
    $Region = Get-RegionFromZone -Zone $Zone
    $Observer = "gcp-$Region"
    $InstanceName = Get-SafeLabel -Value "ecs252-$Region-$RunId"
    Write-Host "Preparing $Observer in $Zone"

    $BootstrapPath = Join-Path $RemoteDir "$Observer-bootstrap.sh"
    @'
#!/bin/bash
set -euxo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y python3 python3-pip python3-websockets chrony traceroute mtr-tiny dnsutils iputils-ping
systemctl enable --now chrony || true
python3 -m pip install --break-system-packages websockets || python3 -m pip install websockets
python3 -c "import websockets"
mkdir -p /opt/ecs252 /var/log/ecs252
date -u +%Y-%m-%dT%H:%M:%SZ > /var/log/ecs252/bootstrap_done.txt
'@ | Set-Content -Path $BootstrapPath -Encoding ascii

    Invoke-Gcloud -Arguments @(
        "compute", "instances", "create", $InstanceName,
        "--project", $ProjectId,
        "--zone", $Zone,
        "--machine-type", $MachineType,
        "--image-family", "debian-12",
        "--image-project", "debian-cloud",
        "--tags", $NetworkTag,
        "--labels", "project=ecs252-market-latency,run_id=$(Get-SafeLabel -Value $RunId),observer=$(Get-SafeLabel -Value $Observer)",
        "--metadata-from-file", "startup-script=$BootstrapPath",
        "--quiet"
    ) | Out-Null

    for ($i = 1; $i -le 40; $i++) {
        Invoke-Gcloud -Arguments @("compute", "ssh", $InstanceName, "--project", $ProjectId, "--zone", $Zone, "--quiet", "--command", "echo ready") -IgnoreErrors | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 10
        if ($i -eq 40) { throw "SSH did not become ready for $Observer in $Zone" }
    }

    for ($i = 1; $i -le 60; $i++) {
        Invoke-Gcloud -Arguments @("compute", "ssh", $InstanceName, "--project", $ProjectId, "--zone", $Zone, "--quiet", "--command", "test -f /var/log/ecs252/bootstrap_done.txt && python3 -c 'import websockets'") -IgnoreErrors | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 10
        if ($i -eq 60) { throw "Bootstrap did not finish cleanly for $Observer in $Zone" }
    }

    Invoke-Gcloud -Arguments @("compute", "ssh", $InstanceName, "--project", $ProjectId, "--zone", $Zone, "--quiet", "--command", "mkdir -p /tmp/ecs252") | Out-Null
    Invoke-Gcloud -Arguments @(
        "compute", "scp",
        (Join-Path $Root "scripts\marketdata_collector.py"),
        (Join-Path $Root "scripts\network_probe.py"),
        (Join-Path $Root "scripts\run_observer.sh"),
        "${InstanceName}:/tmp/ecs252/",
        "--project", $ProjectId,
        "--zone", $Zone,
        "--quiet"
    ) | Out-Null

    $StartPath = Join-Path $RemoteDir "$Observer-start.sh"
    $StartScript = @'
#!/bin/bash
set -euxo pipefail
sudo mkdir -p /opt/ecs252 /var/log/ecs252
sudo cp /tmp/ecs252/marketdata_collector.py /opt/ecs252/
sudo cp /tmp/ecs252/network_probe.py /opt/ecs252/
sudo cp /tmp/ecs252/run_observer.sh /opt/ecs252/
sudo chmod +x /opt/ecs252/run_observer.sh
sudo tee /etc/systemd/system/ecs252-observer.service >/dev/null <<'UNIT'
[Unit]
Description=ECS252 GCP market-data latency observer
After=network-online.target chrony.service
Wants=network-online.target

[Service]
Type=simple
Environment="OBSERVER=__OBSERVER__"
Environment="RUN_ID=__RUN_ID__"
Environment="OBSERVER_TYPE=gcp"
Environment="CLOUD_PROVIDER=gcp"
Environment="REGION=__REGION__"
Environment="AVAILABILITY_ZONE=__ZONE__"
Environment="INSTANCE_ID=__INSTANCE_NAME__"
Environment="DURATION_SEC=__DURATION_SEC__"
Environment="PROBE_INTERVAL_SEC=__PROBE_INTERVAL_SEC__"
Environment="EXCHANGES=__EXCHANGES__"
Environment="SYMBOL=__SYMBOL__"
Environment="STOP_AFTER_RUN=0"
ExecStart=/opt/ecs252/run_observer.sh
Restart=no

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl start ecs252-observer.service
'@
    $StartScript = $StartScript.Replace("__OBSERVER__", $Observer).
        Replace("__RUN_ID__", $RunId).
        Replace("__REGION__", $Region).
        Replace("__ZONE__", $Zone).
        Replace("__INSTANCE_NAME__", $InstanceName).
        Replace("__DURATION_SEC__", [string]$DurationSec).
        Replace("__PROBE_INTERVAL_SEC__", [string]$ProbeIntervalSec).
        Replace("__EXCHANGES__", $ExchangeList).
        Replace("__SYMBOL__", $Symbol)
    [System.IO.File]::WriteAllText($StartPath, (($StartScript -replace "`r`n", "`n").TrimEnd() + "`n"))

    Invoke-Gcloud -Arguments @("compute", "scp", $StartPath, "${InstanceName}:/tmp/ecs252/start_observer.sh", "--project", $ProjectId, "--zone", $Zone, "--quiet") | Out-Null
    Invoke-Gcloud -Arguments @("compute", "ssh", $InstanceName, "--project", $ProjectId, "--zone", $Zone, "--quiet", "--command", "bash /tmp/ecs252/start_observer.sh") | Out-Null

    $PublicIp = Get-GcloudText @("compute", "instances", "describe", $InstanceName, "--project", $ProjectId, "--zone", $Zone, "--format", "value(networkInterfaces[0].accessConfigs[0].natIP)")
    $Launched += [pscustomobject]@{
        observer = $Observer
        cloud_provider = "gcp"
        project_id = $ProjectId
        region = $Region
        zone = $Zone
        instance_name = $InstanceName
        public_ip = $PublicIp
        machine_type = $MachineType
    }
    Write-Host "Started collector on $Observer as $InstanceName at $PublicIp"
}

$Manifest = [pscustomobject]@{
    project = $ProjectName
    transport = "gcloud-ssh"
    run_id = $RunId
    project_id = $ProjectId
    duration_minutes = $DurationMinutes
    probe_interval_sec = $ProbeIntervalSec
    exchanges = $Exchanges
    symbol = $Symbol
    allowed_cidr = $AllowedCidr
    launched = $Launched
    created_utc = (Get-Date).ToUniversalTime().ToString("o")
}
$ManifestPath = Join-Path $StateDir "last_run_gcp_ssh.json"
$Manifest | ConvertTo-Json -Depth 8 | Set-Content -Path $ManifestPath -Encoding ascii
Write-Host "GCP deployment manifest written to $ManifestPath"
Write-Host "Fetch results after the duration with:"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\fetch_gcp_results_ssh.ps1 -ManifestPath gcp_state\last_run_gcp_ssh.json -Analyze -StopAfterFetch"
