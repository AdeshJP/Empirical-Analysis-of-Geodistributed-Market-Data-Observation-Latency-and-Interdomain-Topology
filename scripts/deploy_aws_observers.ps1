param(
    [string]$ProjectName = "ecs252-market-latency",
    [string[]]$Regions = @("us-east-1", "us-west-2", "ap-northeast-1", "eu-central-1"),
    [string]$BucketRegion = "us-east-1",
    [string]$InstanceType = "t3.micro",
    [int]$DurationMinutes = 60,
    [int]$ProbeIntervalSec = 60,
    [string]$AllowedCidr = "",
    [string]$KeyName = "",
    [string]$RunId = (Get-Date -Format "yyyyMMdd-HHmmss")
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$StateDir = Join-Path $Root "aws_state"
$KeyDir = Join-Path $StateDir "keys"
$UserDataDir = Join-Path $StateDir "user_data"
New-Item -ItemType Directory -Force -Path $StateDir, $KeyDir, $UserDataDir | Out-Null

$AwsCommand = Get-Command aws -ErrorAction SilentlyContinue
if (-not $AwsCommand) {
    $FallbackAws = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
    if (Test-Path $FallbackAws) {
        $Aws = $FallbackAws
    } else {
        throw "AWS CLI was not found on PATH or at $FallbackAws"
    }
} else {
    $Aws = $AwsCommand.Source
}

function Invoke-Aws {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [switch]$IgnoreErrors
    )
    $PreviousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $Output = & $Aws @Arguments 2>&1
    $ExitCode = $LASTEXITCODE
    $ErrorActionPreference = $PreviousErrorActionPreference
    if ($ExitCode -ne 0 -and -not $IgnoreErrors) {
        throw "aws $($Arguments -join ' ') failed:`n$Output"
    }
    $global:LASTEXITCODE = $ExitCode
    return $Output
}

function Get-AwsText {
    param([string[]]$Arguments)
    return ((Invoke-Aws -Arguments $Arguments) | Out-String).Trim()
}

if (-not $KeyName) {
    $KeyName = "$ProjectName-key"
}

if (-not $AllowedCidr) {
    try {
        $AllowedCidr = ((Invoke-RestMethod -Uri "https://checkip.amazonaws.com" -TimeoutSec 10).Trim() + "/32")
    } catch {
        Write-Warning "Could not detect public IP. SSH ingress will not be opened."
        $AllowedCidr = ""
    }
}

$Identity = (Invoke-Aws -Arguments @("sts", "get-caller-identity", "--output", "json") | Out-String | ConvertFrom-Json)
$AccountId = $Identity.Account
$Bucket = "$ProjectName-$AccountId-$RunId".ToLower()
$RoleName = "$ProjectName-ec2-role"
$PolicyName = "$ProjectName-s3-policy"
$InstanceProfileName = "$ProjectName-instance-profile"
$S3Prefix = "runs/$RunId"
$DurationSec = $DurationMinutes * 60

Write-Host "Using AWS account $AccountId"
Write-Host "Run ID: $RunId"
Write-Host "Result bucket: s3://$Bucket/$S3Prefix/"

if ($BucketRegion -eq "us-east-1") {
    Invoke-Aws -Arguments @("s3api", "create-bucket", "--bucket", $Bucket, "--region", $BucketRegion) | Out-Null
} else {
    Invoke-Aws -Arguments @("s3api", "create-bucket", "--bucket", $Bucket, "--region", $BucketRegion, "--create-bucket-configuration", "LocationConstraint=$BucketRegion") | Out-Null
}
Invoke-Aws -Arguments @("s3api", "put-public-access-block", "--bucket", $Bucket, "--public-access-block-configuration", "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true") | Out-Null
Invoke-Aws -Arguments @("s3api", "put-bucket-encryption", "--bucket", $Bucket, "--server-side-encryption-configuration", '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}') | Out-Null

Invoke-Aws -Arguments @("s3", "cp", (Join-Path $Root "scripts\marketdata_collector.py"), "s3://$Bucket/bootstrap/marketdata_collector.py") | Out-Null
Invoke-Aws -Arguments @("s3", "cp", (Join-Path $Root "scripts\network_probe.py"), "s3://$Bucket/bootstrap/network_probe.py") | Out-Null
Invoke-Aws -Arguments @("s3", "cp", (Join-Path $Root "scripts\run_observer.sh"), "s3://$Bucket/bootstrap/run_observer.sh") | Out-Null

$TrustPath = Join-Path $StateDir "ec2-trust-policy.json"
@'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {"Service": "ec2.amazonaws.com"},
      "Action": "sts:AssumeRole"
    }
  ]
}
'@ | Set-Content -Path $TrustPath -Encoding ascii

Invoke-Aws -Arguments @("iam", "get-role", "--role-name", $RoleName) -IgnoreErrors | Out-Null
if ($LASTEXITCODE -ne 0) {
    Invoke-Aws -Arguments @("iam", "create-role", "--role-name", $RoleName, "--assume-role-policy-document", "file://$TrustPath") | Out-Null
}

$PolicyPath = Join-Path $StateDir "s3-instance-policy.json"
$Policy = @{
    Version = "2012-10-17"
    Statement = @(
        @{
            Effect = "Allow"
            Action = @("s3:GetObject", "s3:PutObject", "s3:AbortMultipartUpload")
            Resource = @("arn:aws:s3:::$Bucket/*")
        },
        @{
            Effect = "Allow"
            Action = @("s3:ListBucket")
            Resource = @("arn:aws:s3:::$Bucket")
        }
    )
} | ConvertTo-Json -Depth 8
$Policy | Set-Content -Path $PolicyPath -Encoding ascii
Invoke-Aws -Arguments @("iam", "put-role-policy", "--role-name", $RoleName, "--policy-name", $PolicyName, "--policy-document", "file://$PolicyPath") | Out-Null

Invoke-Aws -Arguments @("iam", "get-instance-profile", "--instance-profile-name", $InstanceProfileName) -IgnoreErrors | Out-Null
if ($LASTEXITCODE -ne 0) {
    Invoke-Aws -Arguments @("iam", "create-instance-profile", "--instance-profile-name", $InstanceProfileName) | Out-Null
}
Invoke-Aws -Arguments @("iam", "add-role-to-instance-profile", "--instance-profile-name", $InstanceProfileName, "--role-name", $RoleName) -IgnoreErrors | Out-Null
Start-Sleep -Seconds 12

$Launched = @()
foreach ($Region in $Regions) {
    $Observer = "aws-$Region"
    Write-Host "Preparing $Observer"

    $VpcId = Get-AwsText @("ec2", "describe-vpcs", "--region", $Region, "--filters", "Name=isDefault,Values=true", "--query", "Vpcs[0].VpcId", "--output", "text")
    if (-not $VpcId -or $VpcId -eq "None") {
        throw "No default VPC found in $Region. Create/select a VPC first or edit the deployment script to use a specific subnet."
    }

    $SgName = "$ProjectName-sg"
    $SgId = Get-AwsText @("ec2", "describe-security-groups", "--region", $Region, "--filters", "Name=group-name,Values=$SgName", "Name=vpc-id,Values=$VpcId", "--query", "SecurityGroups[0].GroupId", "--output", "text")
    if (-not $SgId -or $SgId -eq "None") {
        $SgId = Get-AwsText @("ec2", "create-security-group", "--region", $Region, "--group-name", $SgName, "--description", "ECS252 market latency observers", "--vpc-id", $VpcId, "--query", "GroupId", "--output", "text")
    }
    if ($AllowedCidr) {
        Invoke-Aws -Arguments @("ec2", "authorize-security-group-ingress", "--region", $Region, "--group-id", $SgId, "--ip-permissions", "IpProtocol=tcp,FromPort=22,ToPort=22,IpRanges=[{CidrIp=$AllowedCidr,Description=SSH from current workstation}]") -IgnoreErrors | Out-Null
    }

    $KeyFile = Join-Path $KeyDir "$Region-$KeyName.pem"
    Invoke-Aws -Arguments @("ec2", "describe-key-pairs", "--region", $Region, "--key-names", $KeyName, "--output", "json") -IgnoreErrors | Out-Null
    if ($LASTEXITCODE -ne 0) {
        $KeyMaterial = Get-AwsText @("ec2", "create-key-pair", "--region", $Region, "--key-name", $KeyName, "--query", "KeyMaterial", "--output", "text")
        $KeyMaterial | Set-Content -Path $KeyFile -Encoding ascii
        Write-Host "Saved SSH key to $KeyFile"
    } elseif (-not (Test-Path $KeyFile)) {
        Write-Warning "Key pair $KeyName already exists in $Region, but $KeyFile is not present. S3 upload still works; SSH may not."
    }

    $AmiId = Get-AwsText @("ssm", "get-parameter", "--region", $Region, "--name", "/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64", "--query", "Parameter.Value", "--output", "text")
    $UserDataPath = Join-Path $UserDataDir "$Observer-user-data.sh"
    $UserData = @'
#!/bin/bash
set -euxo pipefail

if command -v dnf >/dev/null 2>&1; then
  dnf install -y python3 python3-pip chrony traceroute mtr bind-utils iputils awscli
else
  yum install -y python3 python3-pip chrony traceroute mtr bind-utils iputils awscli
fi

systemctl enable --now chronyd || true
python3 -m pip install --break-system-packages websockets || python3 -m pip install websockets

mkdir -p /opt/ecs252 /var/log/ecs252
aws s3 cp s3://__S3_BUCKET__/bootstrap/marketdata_collector.py /opt/ecs252/marketdata_collector.py
aws s3 cp s3://__S3_BUCKET__/bootstrap/network_probe.py /opt/ecs252/network_probe.py
aws s3 cp s3://__S3_BUCKET__/bootstrap/run_observer.sh /opt/ecs252/run_observer.sh
chmod +x /opt/ecs252/run_observer.sh

cat >/etc/systemd/system/ecs252-observer.service <<'UNIT'
[Unit]
Description=ECS252 market-data latency observer
After=network-online.target chronyd.service
Wants=network-online.target

[Service]
Type=simple
Environment="OBSERVER=__OBSERVER__"
Environment="RUN_ID=__RUN_ID__"
Environment="S3_BUCKET=__S3_BUCKET__"
Environment="S3_PREFIX=__S3_PREFIX__"
Environment="AWS_REGION=__AWS_REGION__"
Environment="DURATION_SEC=__DURATION_SEC__"
Environment="PROBE_INTERVAL_SEC=__PROBE_INTERVAL_SEC__"
Environment="STOP_AFTER_RUN=1"
ExecStart=/opt/ecs252/run_observer.sh
Restart=no

[Install]
WantedBy=multi-user.target
UNIT

systemctl daemon-reload
systemctl enable --now ecs252-observer.service
'@
    $UserData = $UserData.Replace("__S3_BUCKET__", $Bucket).
        Replace("__OBSERVER__", $Observer).
        Replace("__RUN_ID__", $RunId).
        Replace("__S3_PREFIX__", $S3Prefix).
        Replace("__AWS_REGION__", $Region).
        Replace("__DURATION_SEC__", [string]$DurationSec).
        Replace("__PROBE_INTERVAL_SEC__", [string]$ProbeIntervalSec)
    $UserData | Set-Content -Path $UserDataPath -Encoding ascii

    $TagSpec = "ResourceType=instance,Tags=[{Key=Project,Value=$ProjectName},{Key=RunId,Value=$RunId},{Key=Observer,Value=$Observer}]"
    $InstanceJson = (Invoke-Aws -Arguments @(
            "ec2", "run-instances",
            "--region", $Region,
            "--image-id", $AmiId,
            "--instance-type", $InstanceType,
            "--count", "1",
            "--iam-instance-profile", "Name=$InstanceProfileName",
            "--security-group-ids", $SgId,
            "--key-name", $KeyName,
            "--metadata-options", "HttpTokens=required,HttpEndpoint=enabled",
            "--user-data", "file://$UserDataPath",
            "--tag-specifications", $TagSpec,
            "--output", "json"
        ) | Out-String | ConvertFrom-Json)

    $InstanceId = $InstanceJson.Instances[0].InstanceId
    Write-Host "Launched $Observer as $InstanceId"
    $Launched += [pscustomobject]@{
        observer = $Observer
        region = $Region
        instance_id = $InstanceId
        security_group_id = $SgId
        ami_id = $AmiId
        key_name = $KeyName
    }
}

$Manifest = [pscustomobject]@{
    project = $ProjectName
    run_id = $RunId
    account_id = $AccountId
    bucket = $Bucket
    s3_prefix = $S3Prefix
    duration_minutes = $DurationMinutes
    probe_interval_sec = $ProbeIntervalSec
    regions = $Regions
    allowed_cidr = $AllowedCidr
    launched = $Launched
    created_utc = (Get-Date).ToUniversalTime().ToString("o")
}
$ManifestPath = Join-Path $StateDir "last_run.json"
$Manifest | ConvertTo-Json -Depth 8 | Set-Content -Path $ManifestPath -Encoding ascii
Write-Host "Deployment manifest written to $ManifestPath"
Write-Host "After the run finishes, fetch results with:"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\fetch_aws_results.ps1 -ManifestPath aws_state\last_run.json"
