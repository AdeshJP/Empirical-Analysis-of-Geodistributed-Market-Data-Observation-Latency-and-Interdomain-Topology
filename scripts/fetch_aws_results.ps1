param(
    [string]$ManifestPath = "aws_state\last_run.json",
    [string]$Bucket = "",
    [string]$RunId = "",
    [string]$OutDir = "",
    [switch]$Analyze
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
if (-not [System.IO.Path]::IsPathRooted($ManifestPath)) {
    $ManifestPath = Join-Path $Root $ManifestPath
}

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

if ((-not $Bucket -or -not $RunId) -and (Test-Path $ManifestPath)) {
    $Manifest = Get-Content -Raw $ManifestPath | ConvertFrom-Json
    if (-not $Bucket) { $Bucket = $Manifest.bucket }
    if (-not $RunId) { $RunId = $Manifest.run_id }
}

if (-not $Bucket -or -not $RunId) {
    throw "Bucket and RunId are required, or provide a valid manifest."
}

if (-not $OutDir) {
    $OutDir = Join-Path $Root "runs\$RunId"
} elseif (-not [System.IO.Path]::IsPathRooted($OutDir)) {
    $OutDir = Join-Path $Root $OutDir
}
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

& $Aws s3 sync "s3://$Bucket/runs/$RunId/" $OutDir
if ($LASTEXITCODE -ne 0) {
    throw "Failed to sync s3://$Bucket/runs/$RunId/ to $OutDir"
}

Write-Host "Fetched results to $OutDir"

if ($Analyze) {
    python (Join-Path $Root "scripts\analyze_study_run.py") --input-root $OutDir --outdir (Join-Path $Root "reports")
}
