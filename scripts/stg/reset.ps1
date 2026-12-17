# Removes the staging stack and its volumes (database, files, Caddy data) and the saved login.
param([switch]$NoPopup, [switch]$Yes)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
if (-not $Yes -and (Show-Popup "Delete all staging data (database, files, login)?" "dev-hub reset" "Warning" "YesNo") -ne "Yes") { exit 0 }
Invoke-Guarded {
    Set-Location $Root
    $env:POSTGRES_PASSWORD = "unused-for-reset"
    Invoke-Native { docker compose -p devhub-stg down -v } "Could not remove the staging stack. Is Docker Desktop running?"
    $Local = Join-Path $Root ".local\stg"
    if (Test-Path $Local) { Remove-Item -Recurse -Force $Local }
    Show-Popup "Staging data deleted. The next start begins fresh." | Out-Null
} "docker compose -p devhub-stg logs" "Reset"
