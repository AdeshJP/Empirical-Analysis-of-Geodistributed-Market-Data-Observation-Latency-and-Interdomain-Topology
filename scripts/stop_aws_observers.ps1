param(
    [string]$ManifestPath = "aws_state\last_run.json",
    [switch]$Terminate
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not [System.IO.Path]::IsPathRooted($ManifestPath)) {
    $ManifestPath = Join-Path $Root $ManifestPath
}
$Manifest = Get-Content -Raw $ManifestPath | ConvertFrom-Json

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

foreach ($Instance in $Manifest.launched) {
    $Action = if ($Terminate) { "terminate-instances" } else { "stop-instances" }
    & $Aws ec2 $Action --region $Instance.region --instance-ids $Instance.instance_id | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Failed to $Action $($Instance.instance_id) in $($Instance.region)"
    }
    Write-Host "$Action requested for $($Instance.observer) / $($Instance.instance_id)"
}
