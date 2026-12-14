# One command for the whole S.H.I.E.L.D. pipeline: ingest -> dbt build -> forecast -> dashboard -> Power BI data.
# Run from anywhere: .\run_all.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
$py  = ".\.venv\Scripts\python.exe"
$dbt = ".\.venv\Scripts\dbt.exe"

function Invoke-Step($name, [scriptblock]$cmd) {
    Write-Host "`n== $name ==" -ForegroundColor Red
    & $cmd
    if ($LASTEXITCODE -ne 0) { throw "$name failed (exit $LASTEXITCODE)" }
}

Invoke-Step "1/5 Bronze ingest"  { & $py ingest\load_bronze.py }
# dbt fails the step when a test fails; the dashboard is still rebuilt so the lost stone shows.
Write-Host "`n== 2/5 dbt build (silver, gold, Infinity Stone tests) ==" -ForegroundColor Red
& $dbt build --project-dir shield_dbt --profiles-dir shield_dbt
$dbtExit = $LASTEXITCODE
Invoke-Step "3/5 Forecast"       { & $py analysis\forecast.py }
Invoke-Step "4/5 Dashboard"      { & $py export\model_diagram.py; if ($LASTEXITCODE -eq 0) { & $py export\to_json.py } }
Invoke-Step "5/5 Power BI data" { & $py export\to_parquet.py }
if ($dbtExit -ne 0) { Write-Warning "dbt reported failures: the TVA has logged Nexus Events."; exit $dbtExit }
Write-Host "`nAll stones stable. Earth is as ready as it will ever be." -ForegroundColor Green
