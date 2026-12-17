# Stops dev and deletes its data (database volume, uploaded files, saved login). The next start seeds again.
param([switch]$NoPopup, [switch]$Yes)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
if (-not $Yes -and (Show-Popup "Delete all dev data (database, files, login)?" "dev-hub reset" "Warning" "YesNo") -ne "Yes") { exit 0 }
& (Join-Path $PSScriptRoot "stop.ps1") -NoPopup
docker compose -f (Join-Path $Root "deploy\compose.dev.yaml") down -v
$Local = Join-Path $Root ".local\dev"
if (Test-Path $Local) { Remove-Item -Recurse -Force $Local }
Show-Popup "Dev data deleted. The next start begins fresh." | Out-Null
