# Helpers shared by scripts/dev and scripts/stg (dot-sourced). Windows PowerShell 5.1 compatible.
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$OwnerEmail = "owner@example.com"

function Invoke-Native([scriptblock]$Command, [string]$Failure) {
    # Runs a native command (docker, uv, npm, python) and judges it by its exit code only. Under "Stop", Windows
    # PowerShell 5.1 turns each stderr line of a native command into a terminating error when a PowerShell caller
    # redirects the script's streams (`& start.ps1 2>&1`, `*> log`), and docker compose and npm write progress
    # and warnings to stderr. A missing executable still throws.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try { & $Command 2>&1 | ForEach-Object { "$_" } | Out-Host } finally { $ErrorActionPreference = $previous }
    if ($LASTEXITCODE -ne 0) { throw $Failure }
}

function Get-NativeOutput([scriptblock]$Command, [string]$Failure) {
    # Like Invoke-Native, but returns stdout (stderr lines go to the host).
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    try {
        $out = & $Command 2>&1 | ForEach-Object {
            if ($_ -is [System.Management.Automation.ErrorRecord]) { Out-Host -InputObject "$_" } else { $_ }
        }
    } finally { $ErrorActionPreference = $previous }
    if ($LASTEXITCODE -ne 0) { throw $Failure }
    return $out
}

function Write-Step([string]$Text) { Write-Host "==> $Text" -ForegroundColor Cyan }

function Assert-Tool([string]$Name, [string]$Hint) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) { throw "$Name not found. $Hint" }
}

function Assert-PortFree([int]$Port, [string]$What) {
    $used = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($used) {
        $proc = Get-Process -Id $used.OwningProcess -ErrorAction SilentlyContinue
        throw "Port $Port ($What) is used by $($proc.ProcessName) (PID $($used.OwningProcess)). Stop it, or run stop first."
    }
}

function Wait-Ready([string]$Base, [int]$Seconds = 120) {
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $r = Invoke-WebRequest -UseBasicParsing -Uri "$Base/api/ready" -TimeoutSec 5
            if ($r.StatusCode -eq 200) { return }
        } catch { Start-Sleep -Seconds 1 }
    }
    throw "$Base/api/ready did not answer 200 within $Seconds s. Look at the server window or log."
}

function New-LocalPassword {
    # Random, local only: it never leaves this machine and is never committed (.local/ is gitignored).
    $bytes = New-Object byte[] 18
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    return "rv-" + ([Convert]::ToBase64String($bytes) -replace '[+/=]', 'x')
}

function Invoke-SeedData([string]$Base, [string]$OwnerCommand, [string]$LoginFile) {
    # First start only: create the owner and fill project sample-project with the e2e scenarios S1-S12
    # (two machines, files, a build, a run with errors, refusals), so every page has data to review.
    $password = New-LocalPassword
    $env:DEVHUB_E2E_OWNER_PASSWORD = $password
    Write-Step "Seeding sample data (owner, sample-project, builds, runs)"
    Invoke-Native { & python (Join-Path $Root "scripts\e2e.py") --url $Base --owner-command $OwnerCommand --no-browser } `
        "Seeding failed (see above). Run reset, then start again."
    New-Item -ItemType Directory -Force (Split-Path $LoginFile) | Out-Null
    Set-Content -Encoding utf8 -Path $LoginFile -Value "email: $OwnerEmail`r`npassword: $password"
}

function Invoke-OwnerOnly([scriptblock]$CreateOwner, [string]$LoginFile) {
    # First start with -Empty: only the owner account, no project, machine or file, to try the app from scratch.
    $password = New-LocalPassword
    $env:DEVHUB_OWNER_PASSWORD = $password
    Write-Step "Creating the owner only (no sample data)"
    try { Invoke-Native $CreateOwner "Creating the owner failed (see above). Run reset, then start again." }
    finally { Remove-Item Env:DEVHUB_OWNER_PASSWORD -ErrorAction SilentlyContinue }
    New-Item -ItemType Directory -Force (Split-Path $LoginFile) | Out-Null
    Set-Content -Encoding utf8 -Path $LoginFile -Value "email: $OwnerEmail`r`npassword: $password"
}

# Popups replace the console when a script runs hidden (start.cmd). -NoPopup (tests, terminals) skips them.
$script:Popups = $true

function Show-Popup([string]$Text, [string]$Title = "dev-hub", [string]$Kind = "Information", [string]$Buttons = "OK") {
    Write-Host "[$Title] $Text"
    if (-not $script:Popups) { return "OK" }
    Add-Type -AssemblyName System.Windows.Forms
    return [string][System.Windows.Forms.MessageBox]::Show($Text, $Title, $Buttons, $Kind)
}

function Show-Notice([string]$Text, [int]$Seconds = 4) {
    # A short notice that closes by itself, so a long start does not look like nothing happened.
    Write-Host $Text
    if (-not $script:Popups) { return }
    try { (New-Object -ComObject WScript.Shell).Popup($Text, $Seconds, "dev-hub", 64) | Out-Null } catch { }
}

function Start-Hidden([string]$File, [string[]]$ArgList, [string]$Dir, [string]$LogDir, [string]$Name) {
    # No window: output goes to <LogDir>/<Name>.out.log and .err.log.
    New-Item -ItemType Directory -Force $LogDir | Out-Null
    return Start-Process -FilePath $File -ArgumentList $ArgList -WorkingDirectory $Dir -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $LogDir "$Name.out.log") -RedirectStandardError (Join-Path $LogDir "$Name.err.log")
}

function Invoke-Guarded([scriptblock]$Body, [string]$LogDir, [string]$Action = "Start") {
    # Runs a start, stop or reset script; any failure becomes a popup (the .cmd launchers run hidden) that says
    # what failed and where the logs are, and the exit code is 1.
    try { & $Body }
    catch { Show-Popup "$Action failed: $($_.Exception.Message)`n`nLogs: $LogDir" "dev-hub" "Error" | Out-Null; exit 1 }
}

function Show-Login([string]$Url, [string]$LoginFile, [bool]$FirstTime) {
    Start-Process $Url
    $login = if (Test-Path $LoginFile) { (Get-Content $LoginFile) -join "`n" } else { "" }
    $text = "dev-hub is running: $Url`n`n$login`n`n(saved in $LoginFile)"
    if ($FirstTime) { Show-Popup $text | Out-Null } else { Write-Host $text }
}
