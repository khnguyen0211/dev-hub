# Stops the dev server, web and database. Data is kept; reset removes it.
param([switch]$NoPopup)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
Invoke-Guarded {
    $PidFile = Join-Path $Root ".local\dev\pids.txt"
    if (Test-Path $PidFile) {
        foreach ($id in Get-Content $PidFile) {
            if (Get-Process -Id $id -ErrorAction SilentlyContinue) { taskkill /T /F /PID $id | Out-Null }
        }
        Remove-Item $PidFile
    }
    Invoke-Native { docker compose -f (Join-Path $Root "deploy\compose.dev.yaml") stop } "Could not stop the dev database. Is Docker Desktop running?"
    Show-Popup "dev-hub dev stopped. Data is kept." | Out-Null
} "docker compose -f deploy/compose.dev.yaml logs" "Stop"
