# Staging on this machine: the production images (compose.yaml: Postgres, server, Caddy + built web) as
# compose project devhub-stg with its own volumes, http://localhost:8088 by default (-Port to change).
# Runs hidden; first start seeds sample data. Same images as the VPS; only environment values differ.
param([int]$Port = 8088, [switch]$NoPopup)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
$Local = Join-Path $Root ".local\stg"
$LoginFile = Join-Path $Local "login.txt"
$DbPasswordFile = Join-Path $Local "db-password.txt"

Invoke-Guarded {
    Assert-Tool docker "Install Docker Desktop and start it."
    New-Item -ItemType Directory -Force $Local | Out-Null
    $first = -not (Test-Path $LoginFile)
    if ($first) {
        # Never seeded (or reset): start from empty volumes with a new local database password.
        Set-Content -Encoding ascii -Path $DbPasswordFile -Value (New-LocalPassword)
    }
    $env:POSTGRES_PASSWORD = (Get-Content $DbPasswordFile -Raw).Trim()
    $env:DEVHUB_HTTP_PORT = "$Port"
    $env:DEVHUB_PUBLIC_URL = "http://localhost:$Port"
    $env:DEVHUB_ENVIRONMENT = "stg"  # remote objects under <prefix>/stg/ (one bucket for every environment)
    if ($first) {
        # The sample data of the first start invites made-up @example.com addresses: no real mail (plan 008). A single
        # space beats the value in .env (an empty value would not: PowerShell removes the variable); the server ignores
        # it. The next start, without this line, brings the .env settings back and compose recreates the server.
        $env:DEVHUB_MAIL_PROVIDER = " "
    }
    Set-Location $Root
    Show-Notice "dev-hub staging is starting (a first build takes a few minutes); the browser opens when it is ready."

    if ($first) { Invoke-Native { docker compose -p devhub-stg down -v } "Could not remove the old staging stack" }
    $running = Get-NativeOutput { docker compose -p devhub-stg ps --status running -q proxy } "docker compose ps failed. Is Docker Desktop running?"
    if (-not $running) { Assert-PortFree $Port "staging web" }
    Write-Step "Building and starting the stack"
    Invoke-Native { docker compose -p devhub-stg up -d --build --wait } "The stack did not become healthy: docker compose -p devhub-stg logs"

    $base = "http://localhost:$Port"
    Wait-Ready $base
    if ($first) {
        Invoke-SeedData $base "docker compose -p devhub-stg exec -T -e DEVHUB_OWNER_PASSWORD server python -m app.cli create-owner --email $OwnerEmail --name `"$OwnerName`"" $LoginFile
    }
    Show-Login $base $LoginFile $first
} "docker compose -p devhub-stg logs"
