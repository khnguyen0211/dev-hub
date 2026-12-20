# Development: Postgres in Docker, server (uvicorn --reload) and web (Vite) hidden on the host, hot reload.
# Web http://localhost:5173, API http://127.0.0.1:8765. Logs: .local/dev/logs/. First start seeds sample data;
# with -Empty it creates only the admin (start-empty.cmd), to try the app from scratch.
param([switch]$NoPopup, [switch]$Empty)
. (Join-Path $PSScriptRoot "..\shared\review-common.ps1")
$script:Popups = -not $NoPopup
$Local = Join-Path $Root ".local\dev"
$Logs = Join-Path $Local "logs"
$LoginFile = Join-Path $Local "login.txt"
$PidFile = Join-Path $Local "pids.txt"

Invoke-Guarded {
    Assert-Tool docker "Install Docker Desktop and start it."
    Assert-Tool uv "Install uv: https://docs.astral.sh/uv/"
    Assert-Tool npm "Install Node.js 24."
    Assert-PortFree 8765 "dev server"
    Assert-PortFree 5173 "dev web"
    New-Item -ItemType Directory -Force (Join-Path $Local "data"), $Logs | Out-Null
    $first = -not (Test-Path $LoginFile)
    Show-Notice ("dev-hub dev is starting" + $(if ($first) { $(if ($Empty) { " (first start creates the admin only)" } else { " (first start also seeds sample data)" }) } else { "" }) + "; the browser opens when it is ready.")

    Write-Step "Database (deploy/compose.dev.yaml, port 55433)"
    Invoke-Native { docker compose -f (Join-Path $Root "deploy\compose.dev.yaml") up -d --wait } "The dev database did not start. Is Docker Desktop running?"

    $env:DEVHUB_DATABASE_URL = "postgresql+asyncpg://devhub:devhub-dev-only@127.0.0.1:55433/devhub_dev"
    $env:DEVHUB_DATA_DIR = Join-Path $Local "data"
    $env:DEVHUB_PUBLIC_URL = "http://localhost:5173"  # what a client connects to: Vite proxies the backend paths
    $env:DEVHUB_ENVIRONMENT = "dev"  # remote objects under <prefix>/dev/ when DEVHUB_STORAGE_REMOTE is set
    $env:DEVHUB_DEV_API = "http://127.0.0.1:8765"
    # Mail (plan 008): the dev server runs on the host and reads no .env file; copy only the mail names, never print a value.
    # Not on the first start: the sample data of that start invites @example.com addresses and must not send real mail.
    $dotEnv = Join-Path $Root ".env"
    if ($first) {
        Write-Step "Mail stays off on this first start (the sample data invites made-up addresses); start again to use .env"
    } elseif (Test-Path $dotEnv) {
        foreach ($line in Get-Content $dotEnv) {
            if ($line -match '^\s*(DEVHUB_MAIL_PROVIDER|DEVHUB_MAIL_FROM|DEVHUB_RESEND_API_KEY|DEVHUB_RESEND_API_URL)\s*=\s*(.*?)\s*$') {
                Set-Item -Path ("Env:" + $Matches[1]) -Value $Matches[2].Trim([char]34, [char]39)
            }
        }
    }

    Write-Step "Dependencies and migrations"
    Push-Location (Join-Path $Root "server")
    try {
        Invoke-Native { uv sync --quiet } "uv sync failed"
        Invoke-Native { uv run alembic upgrade head } "Migrations failed"
    } finally { Pop-Location }
    if (-not (Test-Path (Join-Path $Root "web\node_modules"))) {
        Push-Location (Join-Path $Root "web"); try { Invoke-Native { npm ci } "npm ci failed" } finally { Pop-Location }
    }

    Write-Step "Server and web in the background (logs in $Logs)"
    $uv = (Get-Command uv).Source
    $server = Start-Hidden $uv @("run", "uvicorn", "app.main:create_app", "--factory", "--host", "127.0.0.1",
        "--port", "8765", "--reload", "--timeout-graceful-shutdown", "3") (Join-Path $Root "server") $Logs "server"
    # A reload waits for open connections to close; the Vite proxy keeps the MCP clients' connections open, so without
    # a limit a reload hangs and every call waits (owner's local test, 2026-12-18: /mcp calls of 34 s and 140 s).
    $web = Start-Hidden "cmd.exe" @("/c", "npm", "run", "dev", "--", "--strictPort") (Join-Path $Root "web") $Logs "web"
    Set-Content -Path $PidFile -Value @($server.Id, $web.Id)

    Wait-Ready "http://127.0.0.1:8765"
    if ($first -and $Empty) {
        $serverDir = Join-Path $Root "server"
        Invoke-OwnerOnly { uv run --directory $serverDir python -m app.cli create-owner --email $OwnerEmail --name $OwnerName } $LoginFile
    } elseif ($first) {
        Invoke-SeedData "http://localhost:5173" "uv run --directory `"$($Root -replace '\\', '/')/server`" python -m app.cli create-owner --email $OwnerEmail --name `"$OwnerName`"" $LoginFile
    }
    Show-Login "http://localhost:5173" $LoginFile $first
} $Logs
