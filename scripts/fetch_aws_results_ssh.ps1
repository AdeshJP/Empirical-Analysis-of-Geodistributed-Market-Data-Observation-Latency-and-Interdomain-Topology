param(
    [string]$ManifestPath = "aws_state\last_run_ssh.json",
    [string]$OutDir = "",
    [switch]$Analyze,
    [switch]$StopAfterFetch,
    [switch]$TerminateAfterFetch
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not [System.IO.Path]::IsPathRooted($ManifestPath)) {
    $ManifestPath = Join-Path $Root $ManifestPath
}
$Manifest = Get-Content -Raw $ManifestPath | ConvertFrom-Json
if (-not $OutDir) {
    $OutDir = Join-Path $Root "runs\$($Manifest.run_id)"
} elseif (-not [System.IO.Path]::IsPathRooted($OutDir)) {
    $OutDir = Join-Path $Root $OutDir
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

foreach ($Instance in $Manifest.launched) {
    $TargetDir = Join-Path $OutDir $Instance.observer
    New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
    $Remote = "ec2-user@$($Instance.public_ip):/var/log/ecs252/*"
    & scp -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -i $Instance.key_file $Remote $TargetDir
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "scp failed for $($Instance.observer); the instance may still be running or SSH may be unavailable."
    } else {
        Write-Host "Fetched $($Instance.observer) to $TargetDir"
    }
}

if ($Analyze) {
    python (Join-Path $Root "scripts\analyze_study_run.py") --input-root $OutDir --outdir (Join-Path $Root "reports")
}

if ($StopAfterFetch -or $TerminateAfterFetch) {
    $AwsCommand = Get-Command aws -ErrorAction SilentlyContinue
    if (-not $AwsCommand) {
        $FallbackAws = "C:\Program Files\Amazon\AWSCLIV2\aws.exe"
        if (Test-Path $FallbackAws) { $Aws = $FallbackAws } else { throw "AWS CLI was not found." }
    } else {
        $Aws = $AwsCommand.Source
    }
    foreach ($Instance in $Manifest.launched) {
        if ($TerminateAfterFetch) {
            & $Aws ec2 terminate-instances --region $Instance.region --instance-ids $Instance.instance_id | Out-Null
            Write-Host "Terminate requested for $($Instance.observer)"
        } else {
            & $Aws ec2 stop-instances --region $Instance.region --instance-ids $Instance.instance_id | Out-Null
            Write-Host "Stop requested for $($Instance.observer)"
        }
    }
}
