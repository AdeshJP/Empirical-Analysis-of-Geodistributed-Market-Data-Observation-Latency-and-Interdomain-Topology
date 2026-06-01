param(
    [string]$ManifestPath = "gcp_state\last_run_gcp_ssh.json",
    [string]$OutDir = "",
    [switch]$Analyze,
    [switch]$StopAfterFetch,
    [switch]$TerminateAfterFetch,
    [string]$GcloudPath = ""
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

function Resolve-Gcloud {
    param([string]$RequestedPath)
    if ($RequestedPath -and (Test-Path $RequestedPath)) { return $RequestedPath }
    $Command = Get-Command gcloud -ErrorAction SilentlyContinue
    if ($Command) { return $Command.Source }
    $Local = Join-Path $env:LOCALAPPDATA "Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd"
    if (Test-Path $Local) { return $Local }
    throw "gcloud was not found."
}

$Gcloud = Resolve-Gcloud -RequestedPath $GcloudPath

foreach ($Instance in $Manifest.launched) {
    $TargetDir = Join-Path $OutDir $Instance.observer
    New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
    $ArchivePath = Join-Path $TargetDir "ecs252-results.tgz"
    & $Gcloud compute ssh $Instance.instance_name --project $Instance.project_id --zone $Instance.zone --quiet --command "sudo tar -C /var/log/ecs252 -czf /tmp/ecs252-results.tgz . && sudo chmod 644 /tmp/ecs252-results.tgz"
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "remote archive failed for $($Instance.observer); the instance may still be running or SSH may be unavailable."
        continue
    }
    & $Gcloud compute scp "$($Instance.instance_name):/tmp/ecs252-results.tgz" $ArchivePath --project $Instance.project_id --zone $Instance.zone --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "scp failed for $($Instance.observer); the instance may still be running or SSH may be unavailable."
        continue
    }
    tar -xzf $ArchivePath -C $TargetDir
    Remove-Item -LiteralPath $ArchivePath -Force
    Write-Host "Fetched $($Instance.observer) to $TargetDir"
}

if ($Analyze) {
    python (Join-Path $Root "scripts\analyze_study_run.py") --input-root $OutDir --outdir (Join-Path $Root "reports")
}

if ($StopAfterFetch -or $TerminateAfterFetch) {
    foreach ($Instance in $Manifest.launched) {
        if ($TerminateAfterFetch) {
            & $Gcloud compute instances delete $Instance.instance_name --project $Instance.project_id --zone $Instance.zone --quiet | Out-Null
            Write-Host "Delete requested for $($Instance.observer)"
        } else {
            & $Gcloud compute instances stop $Instance.instance_name --project $Instance.project_id --zone $Instance.zone --quiet | Out-Null
            Write-Host "Stop requested for $($Instance.observer)"
        }
    }
}
