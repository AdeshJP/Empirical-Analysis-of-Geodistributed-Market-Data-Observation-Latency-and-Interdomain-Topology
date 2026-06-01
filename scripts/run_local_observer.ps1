param(
    [string]$RunId = (Get-Date -Format "yyyyMMdd-HHmmss"),
    [int]$DurationSec = 600,
    [int]$ProbeIntervalSec = 60,
    [string]$Observer = "local",
    [string[]]$Exchanges = @("coinbase", "kraken"),
    [string]$Symbol = "BTC-USD"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$RunDir = Join-Path $Root "runs\$RunId\$Observer"
New-Item -ItemType Directory -Force -Path $RunDir | Out-Null

function Join-ArgumentList {
    param([Parameter(Mandatory = $true)][object[]]$Arguments)
    return (($Arguments | ForEach-Object {
        $Arg = [string]$_
        if ($Arg -match '[\s"]') {
            '"' + ($Arg -replace '"', '\"') + '"'
        } else {
            $Arg
        }
    }) -join " ")
}

$NetworkJsonl = Join-Path $RunDir "network_probe.jsonl"

$ProbeArgs = @(
    (Join-Path $Root "scripts\network_probe.py"),
    "--observer", $Observer,
    "--observer-type", "local",
    "--cloud-provider", "local",
    "--region", "local",
    "--duration-sec", $DurationSec,
    "--interval-sec", $ProbeIntervalSec,
    "--out", $NetworkJsonl
)

$Markets = @()
foreach ($Exchange in $Exchanges) {
    $Channel = "matches"
    if ($Exchange -eq "kraken") {
        $Channel = "trade"
    }
    $MarketCsv = Join-Path $RunDir "$($Exchange)_marketdata.csv"
    $MarketArgs = @(
        (Join-Path $Root "scripts\marketdata_collector.py"),
        "--observer", $Observer,
        "--observer-type", "local",
        "--cloud-provider", "local",
        "--region", "local",
        "--exchange", $Exchange,
        "--symbol", $Symbol,
        "--channel", $Channel,
        "--duration-sec", $DurationSec,
        "--out", $MarketCsv
    )
    $Markets += Start-Process -FilePath "python" -ArgumentList (Join-ArgumentList $MarketArgs) -NoNewWindow -PassThru `
        -RedirectStandardOutput (Join-Path $RunDir "$($Exchange)_marketdata_stdout.log") `
        -RedirectStandardError (Join-Path $RunDir "$($Exchange)_marketdata_stderr.log")
}
$Probe = Start-Process -FilePath "python" -ArgumentList (Join-ArgumentList $ProbeArgs) -NoNewWindow -PassThru `
    -RedirectStandardOutput (Join-Path $RunDir "network_probe_stdout.log") `
    -RedirectStandardError (Join-Path $RunDir "network_probe_stderr.log")

foreach ($Market in $Markets) {
    $Market.WaitForExit()
    $Market.Refresh()
    if ($null -ne $Market.ExitCode -and $Market.ExitCode -ne 0) {
        Write-Warning "Market collector process $($Market.Id) exited with code $($Market.ExitCode). Check logs in $RunDir."
    }
}
$Probe.WaitForExit()
$Probe.Refresh()
if ($null -ne $Probe.ExitCode -and $Probe.ExitCode -ne 0) {
    Write-Warning "Network probe process $($Probe.Id) exited with code $($Probe.ExitCode). Check logs in $RunDir."
}

Write-Host "Local observer data written to $RunDir"
