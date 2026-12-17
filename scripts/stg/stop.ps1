# Stops the staging stack (devhub-stg). Data is kept in its volumes; reset removes them.
param([switch]$NoPopup)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
Invoke-Guarded {
    Set-Location $Root
    $env:POSTGRES_PASSWORD = "unused-for-stop"
    Invoke-Native { docker compose -p devhub-stg stop } "Could not stop the staging stack. Is Docker Desktop running?"
    Show-Popup "dev-hub staging stopped. Data is kept." | Out-Null
} "docker compose -p devhub-stg logs" "Stop"
