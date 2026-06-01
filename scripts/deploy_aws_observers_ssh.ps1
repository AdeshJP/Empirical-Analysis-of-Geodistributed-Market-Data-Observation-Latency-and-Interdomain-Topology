param(
    [string]$ProjectName = "ecs252-market-latency",
    [string[]]$Regions = @("us-east-1", "us-west-2", "ap-northeast-1", "eu-central-1"),
    [string]$InstanceType = "t3.micro",
    [int]$DurationMinutes = 60,
    [int]$ProbeIntervalSec = 60,
    [string[]]$Exchanges = @("coinbase", "kraken"),
    [string]$Symbol = "BTC-USD",
    [string]$AllowedCidr = "",
    [string]$KeyName = "",
    [string]$RunId = (Get-Date -Format "yyyyMMdd-HHmmss")
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$StateDir = Join-Path $Root "aws_state"
$KeyDir = Join-Path $StateDir "keys"
$RemoteDir = Join-Path $StateDir "remote_start"
New-Item -ItemType Directory -Force -Path $StateDir, $KeyDir, $RemoteDir | Out-Null

$AwsCommand = Get-Command aws -ErrorAction SilentlyContinue
if (-not $AwsCommand) {
    $FallbackAws = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
    if (Test-Path $FallbackAws) { $Aws = $FallbackAws } else { throw "AWS CLI was not found." }
} else {
    $Aws = $AwsCommand.Source
}

function Invoke-Aws {
    param([Parameter(Mandatory = $true)][string[]]$Arguments, [switch]$IgnoreErrors)
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $Output = & $Aws @Arguments 2>&1
    $ExitCode = $LASTEXITCODE
    $ErrorActionPreference = $PreviousErrorActionPreference
    $global:LASTEXITCODE = $ExitCode
    if ($ExitCode -ne 0 -and -not $IgnoreErrors) {
        throw "aws $($Arguments -join ' ') failed:`n$Output"
    }
    return $Output
}

function Get-AwsText {
    param([string[]]$Arguments)
    return ((Invoke-Aws -Arguments $Arguments) | Out-String).Trim()
}

function Protect-SshKeyFile {
    param([Parameter(Mandatory = $true)][string]$Path)
    if (-not (Test-Path $Path)) { return }
    icacls $Path /inheritance:r | Out-Null
    icacls $Path /grant:r "$($env:USERNAME):(R)" | Out-Null
}

if (-not $KeyName) { $KeyName = "$ProjectName-key" }
if (-not $AllowedCidr) {
    try {
        $AllowedCidr = ((Invoke-RestMethod -Uri "https://checkip.amazonaws.com" -TimeoutSec 10).Trim() + "/32")
    } catch {
        throw "Could not detect public IP. Pass -AllowedCidr x.x.x.x/32."
    }
}

$Identity = (Invoke-Aws -Arguments @("sts", "get-caller-identity", "--output", "json") | Out-String | ConvertFrom-Json)
$DurationSec = $DurationMinutes * 60
$ExchangeList = $Exchanges -join ","
$Launched = @()

Write-Host "Using AWS account $($Identity.Account)"
Write-Host "Run ID: $RunId"
Write-Host "SSH allowed from $AllowedCidr"

foreach ($Region in $Regions) {
    $Observer = "aws-$Region"
    Write-Host "Preparing $Observer"

    $VpcId = Get-AwsText @("ec2", "describe-vpcs", "--region", $Region, "--filters", "Name=isDefault,Values=true", "--query", "Vpcs[0].VpcId", "--output", "text")
    if (-not $VpcId -or $VpcId -eq "None") {
        throw "No default VPC found in $Region. Create/select a VPC first or edit this script to use a specific subnet."
    }

    $SgName = "$ProjectName-ssh-sg"
    $SgId = Get-AwsText @("ec2", "describe-security-groups", "--region", $Region, "--filters", "Name=group-name,Values=$SgName", "Name=vpc-id,Values=$VpcId", "--query", "SecurityGroups[0].GroupId", "--output", "text")
    if (-not $SgId -or $SgId -eq "None") {
        $SgId = Get-AwsText @("ec2", "create-security-group", "--region", $Region, "--group-name", $SgName, "--description", "ECS252 SSH observers", "--vpc-id", $VpcId, "--query", "GroupId", "--output", "text")
    }
    Invoke-Aws -Arguments @("ec2", "authorize-security-group-ingress", "--region", $Region, "--group-id", $SgId, "--ip-permissions", "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=$AllowedCidr,Description=SSH from current workstation}]") -IgnoreErrors | Out-Null

    $KeyFile = Join-Path $KeyDir "$Region-$KeyName.pem"
    Invoke-Aws -Arguments @("ec2", "describe-key-pairs", "--region", $Region, "--key-names", $KeyName, "--output", "json") -IgnoreErrors | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $KeyMaterial = Get-AwsText @("ec2", "create-key-pair", "--region", $Region, "--key-name", $KeyName, "--query", "KeyMaterial", "--output", "text")
        $KeyMaterial | Set-Content -Path $KeyFile -Encoding ascii
        Protect-SshKeyFile -Path $KeyFile
        Write-Host "Saved SSH key to $KeyFile"
    } elseif (-not (Test-Path $KeyFile)) {
        throw "Key pair $KeyName already exists in $Region, but $KeyFile is missing. Use a new -KeyName or provide the private key."
    } else {
        Protect-SshKeyFile -Path $KeyFile
    }

    $AmiId = Get-AwsText @("ssm", "get-parameter", "--region", $Region, "--name", "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64", "--query", "Parameter.Value", "--output", "text")
    $BootstrapPath = Join-Path $RemoteDir "$Observer-bootstrap.sh"
    @'
#!/bin/bash
set -euxo pipefail
if command -v dnf >/dev/null 2>&1; then
  dnf install -y python3 python3-pip chrony traceroute mtr bind-utils iputils
else
  yum install -y python3 python3-pip chrony traceroute mtr bind-utils iputils
fi
systemctl enable --now chronyd || true
python3 -m pip install --break-system-packages websockets || python3 -m pip install websockets
mkdir -p /opt/ecs252 /var/log/ecs252
chown -R ec2-user:ec2-user /home/ec2-user
'@ | Set-Content -Path $BootstrapPath -Encoding ascii

    $InstanceJson = (Invoke-Aws -Arguments @(
            "ec2", "run-instances",
            "--region", $Region,
            "--image-id", $AmiId,
            "--instance-type", $InstanceType,
            "--count", "1",
            "--security-group-ids", $SgId,
            "--key-name", $KeyName,
            "--metadata-options", "HttpTokens=required,HttpEndpoint=enabled",
            "--user-data", "file://$BootstrapPath",
            "--tag-specifications", "ResourceType=instance,Tags=[{Key=Project,Value=$ProjectName},{Key=RunId,Value=$RunId},{Key=Observer,Value=$Observer}]",
            "--output", "json"
        ) | Out-String | ConvertFrom-Json)

    $InstanceId = $InstanceJson.Instances[0].InstanceId
    Write-Host "Launched $Observer as $InstanceId; waiting for status checks"
    Invoke-Aws -Arguments @("ec2", "wait", "instance-status-ok", "--region", $Region, "--instance-ids", $InstanceId) | Out-Null
    $PublicIp = Get-AwsText @("ec2", "describe-instances", "--region", $Region, "--instance-ids", $InstanceId, "--query", "Reservations[0].Instances[0].PublicIpAddress", "--output", "text")

    $ScpTarget = "ec2-user@${PublicIp}:/home/ec2-user/ecs252/"
    for ($i = 1; $i -le 30; $i++) {
        & ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=8 -i $KeyFile "ec2-user@$PublicIp" "echo ready" | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
        Start-Sleep -Seconds 10
        if ($i -eq 30) { throw "SSH did not become ready for $Observer at $PublicIp" }
    }

    & ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i $KeyFile "ec2-user@$PublicIp" "mkdir -p /home/ec2-user/ecs252" | Out-Null
    & scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i $KeyFile `
        (Join-Path $Root "scripts\marketdata_collector.py") `
        (Join-Path $Root "scripts\network_probe.py") `
        (Join-Path $Root "scripts\run_observer.sh") `
        $ScpTarget | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "scp failed for $Observer" }

    $StartPath = Join-Path $RemoteDir "$Observer-start.sh"
    $StartScript = @'
#!/bin/bash
set -euxo pipefail
sudo mkdir -p /opt/ecs252 /var/log/ecs252
sudo cp /home/ec2-user/ecs252/marketdata_collector.py /opt/ecs252/
sudo cp /home/ec2-user/ecs252/network_probe.py /opt/ecs252/
sudo cp /home/ec2-user/ecs252/run_observer.sh /opt/ecs252/
sudo chmod +x /opt/ecs252/run_observer.sh
sudo tee /etc/systemd/system/ecs252-observer.service >/dev/null <<'UNIT'
[Unit]
Description=ECS252 market-data latency observer
After=network-online.target chronyd.service
Wants=network-online.target

[Service]
Type=simple
Environment="OBSERVER=__OBSERVER__"
Environment="RUN_ID=__RUN_ID__"
Environment="AWS_REGION=__AWS_REGION__"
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
        Replace("__AWS_REGION__", $Region).
        Replace("__DURATION_SEC__", [string]$DurationSec).
        Replace("__PROBE_INTERVAL_SEC__", [string]$ProbeIntervalSec).
        Replace("__EXCHANGES__", $ExchangeList).
        Replace("__SYMBOL__", $Symbol)
    $UnixStartScript = ($StartScript -replace "`r`n", "`n").TrimEnd() + "`n"
    [System.IO.File]::WriteAllText($StartPath, $UnixStartScript)
    & scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i $KeyFile $StartPath "ec2-user@${PublicIp}:/home/ec2-user/ecs252/start_observer.sh" | Out-Null
    & ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i $KeyFile "ec2-user@$PublicIp" "bash /home/ec2-user/ecs252/start_observer.sh" | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "remote start failed for $Observer" }

    $Launched += [pscustomobject]@{
        observer = $Observer
        region = $Region
        instance_id = $InstanceId
        public_ip = $PublicIp
        key_file = $KeyFile
        security_group_id = $SgId
        ami_id = $AmiId
    }
    Write-Host "Started collector on $Observer at $PublicIp"
}

$Manifest = [pscustomobject]@{
    project = $ProjectName
    transport = "ssh"
    run_id = $RunId
    account_id = $Identity.Account
    duration_minutes = $DurationMinutes
    probe_interval_sec = $ProbeIntervalSec
    exchanges = $Exchanges
    symbol = $Symbol
    allowed_cidr = $AllowedCidr
    launched = $Launched
    created_utc = (Get-Date).ToUniversalTime().ToString("o")
}
$ManifestPath = Join-Path $StateDir "last_run_ssh.json"
$Manifest | ConvertTo-Json -Depth 8 | Set-Content -Path $ManifestPath -Encoding ascii
Write-Host "SSH deployment manifest written to $ManifestPath"
Write-Host "Fetch results after the duration with:"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\fetch_aws_results_ssh.ps1 -ManifestPath aws_state\last_run_ssh.json -Analyze -StopAfterFetch"
