# Removes the staging stack and its volumes (database, files, Caddy data) and the saved login.
param([switch]$NoPopup, [switch]$Yes)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
if (-not $Yes -and (Show-Popup "Delete all staging data (database, files, login)?" "dev-hub reset" "Warning" "YesNo") -ne "Yes") { exit 0 }
Set-Location $Root
$env:POSTGRES_PASSWORD = "unused-for-reset"
docker compose -p devhub-stg down -v
$Local = Join-Path $Root ".local\stg"
if (Test-Path $Local) { Remove-Item -Recurse -Force $Local }
Show-Popup "Staging data deleted. The next start begins fresh." | Out-Null
