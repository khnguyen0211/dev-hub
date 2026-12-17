# Stops the staging stack (devhub-stg). Data is kept in its volumes; reset removes them.
param([switch]$NoPopup)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
Set-Location $Root
$env:POSTGRES_PASSWORD = "unused-for-stop"
docker compose -p devhub-stg stop
Show-Popup "dev-hub staging stopped. Data is kept." | Out-Null
