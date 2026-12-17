<#
.SYNOPSIS
  Run a list of Atomic Red Team tests on this endpoint and write the ground truth (ADR 0001).

.DESCRIPTION
  For each row of -Tests whose endpoint equals -Endpoint, in file order: record start_utc,
  run the test, record end_utc, wait -GapSeconds, run -Cleanup, append one row to
  ground-truth.csv (columns from docs/lab-build-guide.md 6.3). Times come from this script's
  own UTC clock. The Invoke-AtomicTest execution log is kept as atomic-execution-log.csv,
  minus its "IP Address" column (lab IPs never go into git).

  Optional column input_args: a JSON object passed as -InputArgs to the test and its cleanup,
  e.g. to point a test that downloads its script at a local copy (passes run offline).

  Runs under PowerShell 7 on Kali and Windows PowerShell 5.1 or 7 on Windows. Needs Invoke-AtomicRedTeam and the atomics
  folder installed (lab/atomic/README.md).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File run_atomic.ps1 -Tests w5-checkpoint.csv -RunId w5-checkpoint-proto -Endpoint win
#>
param(
    [Parameter(Mandatory)] [string] $Tests,          # CSV: technique,test_guid,endpoint,set[,input_args]
    [Parameter(Mandatory)] [string] $RunId,
    [Parameter(Mandatory)] [ValidateSet('win', 'lin')] [string] $Endpoint,
    [string] $OutDir = (Join-Path (Get-Location) "results/$RunId"),
    [int] $GapSeconds = 300,
    [int] $TimeoutSeconds = 120
)
$ErrorActionPreference = 'Stop'
Import-Module invoke-atomicredteam

function UtcNow { (Get-Date).ToUniversalTime().ToString("yyyy-MM-dd'T'HH:mm:ss.fff'Z'") }

$rows = @(Import-Csv $Tests | Where-Object endpoint -eq $Endpoint)
if ($rows.Count -eq 0) { throw "No tests for endpoint '$Endpoint' in $Tests" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$groundTruth = Join-Path $OutDir 'ground-truth.csv'
if (Test-Path $groundTruth) { throw "$groundTruth exists: never re-run into a kept run, use a new RunId" }
$rawLog = Join-Path ([IO.Path]::GetTempPath()) "atomic-$RunId.csv"   # has the VM IP, stays off git
Remove-Item -ErrorAction SilentlyContinue $rawLog

$i = 0
foreach ($t in $rows) {
    $i++
    Write-Host "[$i/$($rows.Count)] $($t.technique) $($t.test_guid)"
    $inputArgs = @{}
    if ($t.input_args) { ($t.input_args | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $inputArgs[$_.Name] = $_.Value } }
    $start = UtcNow
    try {
        Invoke-AtomicTest $t.technique -TestGuids $t.test_guid -ExecutionLogPath $rawLog `
            -TimeoutSeconds $TimeoutSeconds -InputArgs $inputArgs
    } catch {
        Write-Warning "Test failed to start: $_"
    }
    $end = UtcNow
    $last = if (Test-Path $rawLog) { Import-Csv $rawLog | Where-Object GUID -eq $t.test_guid | Select-Object -Last 1 }
    $exitCode = if ($last) { $last.ExitCode } else { '' }   # empty = the test never ran

    Start-Sleep -Seconds $GapSeconds
    $cleanupOk = $true
    try {
        Invoke-AtomicTest $t.technique -TestGuids $t.test_guid -Cleanup -TimeoutSeconds $TimeoutSeconds `
            -InputArgs $inputArgs
    } catch {
        $cleanupOk = $false
        Write-Warning "Cleanup failed: $_"
    }

    [PSCustomObject][ordered]@{
        run_id = $RunId; technique = $t.technique; test_guid = $t.test_guid; endpoint = $Endpoint
        set = $t.set; start_utc = $start; end_utc = $end; exit_code = $exitCode
        cleanup_ok = $cleanupOk.ToString().ToLower()
    } | Export-Csv -Path $groundTruth -NoTypeInformation -Append
}

if (Test-Path $rawLog) {
    Import-Csv $rawLog | Select-Object * -ExcludeProperty 'IP Address' |
        Export-Csv (Join-Path $OutDir 'atomic-execution-log.csv') -NoTypeInformation
    Remove-Item $rawLog
}
Write-Host "Done: $groundTruth"
