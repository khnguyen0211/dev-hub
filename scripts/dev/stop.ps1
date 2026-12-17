# Stops the dev server, web and database. Data is kept; reset removes it.
param([switch]$NoPopup)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
$PidFile = Join-Path $Root ".local\dev\pids.txt"
if (Test-Path $PidFile) {
    foreach ($id in Get-Content $PidFile) {
        if (Get-Process -Id $id -ErrorAction SilentlyContinue) { taskkill /T /F /PID $id | Out-Null }
    }
    Remove-Item $PidFile
}
docker compose -f (Join-Path $Root "deploy\compose.dev.yaml") stop
Show-Popup "dev-hub dev stopped. Data is kept." | Out-Null
