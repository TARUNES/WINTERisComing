# ShopFloor Voice tasks for Windows PowerShell:  .\tasks.ps1 <task> [-Db path] [-Port 8000] [-HostName 127.0.0.1]
param(
  [string]$Task = "help",
  [string]$Db = "",
  [int]$Port = 8000,
  [string]$HostName = "127.0.0.1"
)
$ErrorActionPreference = "Stop"
$Py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$Var = Join-Path $PSScriptRoot "var"

function Start-Serve([string]$DbPath) {
  New-Item -ItemType Directory -Force -Path $Var | Out-Null
  $script = Join-Path $PSScriptRoot "scripts\serve.ps1"
  $argList = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", $script,
    "-Db", $DbPath, "-Port", $Port, "-HostName", $HostName)
  Start-Process -FilePath "powershell.exe" -ArgumentList $argList -WindowStyle Hidden `
    -WorkingDirectory $PSScriptRoot | Out-Null
  "Server starting on http://${HostName}:$Port (db: $DbPath)"
  "Log: $(Join-Path $Var 'server.log')"
  "PID: $(Join-Path $Var 'server.pid')"
}

function Stop-Serve {
  # Stop the supervised server (server.pid) and anything else listening on $Port.
  try {
    $pidFile = Join-Path $Var "server.pid"
    if (Test-Path $pidFile) {
      $old = 0
      [void][int]::TryParse(([string](Get-Content $pidFile -ErrorAction SilentlyContinue | Select-Object -First 1)).Trim(), [ref]$old)
      if ($old -gt 0 -and $old -ne $PID) { Stop-Process -Id $old -Force -ErrorAction SilentlyContinue }
      Remove-Item $pidFile -ErrorAction SilentlyContinue
    }
  } catch { }
  try {
    $owners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue |
      Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($o in $owners) {
      if ($o -and $o -ne $PID -and $o -ne 0) { Stop-Process -Id $o -Force -ErrorAction SilentlyContinue }
    }
  } catch { }
  Start-Sleep -Milliseconds 500
}
function Wait-Health([int]$Seconds = 45) {
  $deadline = (Get-Date).AddSeconds($Seconds)
  while ((Get-Date) -lt $deadline) {
    try {
      $r = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:$Port/health" -TimeoutSec 2
      if ($r.StatusCode -eq 200) { return $true }
    } catch { }
    Start-Sleep -Milliseconds 750
  }
  return $false
}
switch ($Task) {
  "install"    { python -m venv .venv; & $Py -m pip install -r requirements.txt }
  "run"        { & $Py -m uvicorn app.main:app --reload }
  "test"       { & $Py -m pytest -q }
  "lint"       { & $Py -m ruff check app tests scripts }
  "eval"       { & $Py -m app.eval --by-language --out var/eval.json }
  "smoke"      { & $Py scripts/live_smoke.py }
  "live-check" { & $Py scripts/live_call_check.py --lang ta }
  "docker"     { docker compose up --build }
  "reset"      { Remove-Item -ErrorAction SilentlyContinue shopfloor.db, var\shopfloor.db }
  "ci"         { & $Py -m ruff check app tests scripts; & $Py -m pytest -q; & $Py -m app.eval --by-language }
  "serve" {
    $target = if ($Db) { $Db } elseif ($env:SHOPFLOOR_DB) { $env:SHOPFLOOR_DB } else { "var/final_demo.db" }
    Stop-Serve
    Start-Serve $target
    return
  }
  "manuals" {
    # Download the maker manuals (Haas, Grundfos, Bucher, Laxmi, AWET) into var\manuals,
    # verify each sha256, then check every curated highlight is on its page.
    & $Py -m app.manuals fetch
    if ($LASTEXITCODE -ne 0) { "Some manuals failed; the app still shows steps and page numbers." }
    & $Py -m app.manuals check
    return
  }
  "demo" {
    New-Item -ItemType Directory -Force -Path $Var | Out-Null
    # Manuals are only downloaded once; fetch skips files already verified.
    & $Py -m app.manuals fetch
    Stop-Serve  # release var/demo.db before rebuilding it
    & $Py -m app.demo_seed --db var/demo.db
    if ($LASTEXITCODE -ne 0) { throw "demo_seed failed (exit $LASTEXITCODE)" }
    Start-Serve "var/demo.db"
    if (-not (Wait-Health 45)) { throw "Server did not report healthy on /health within 45 s. See var\server.log" }
    try {
      $ev = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:$Port/eval/run" -TimeoutSec 90
      "Eval: saved (see /eval/last)"
    } catch { "Eval: FAILED ($($_.Exception.Message)); continuing" }
    "Preflight: http://127.0.0.1:$Port/health"
    Start-Process "http://127.0.0.1:$Port/"
    Start-Process "http://127.0.0.1:$Port/console"
    return
  }
  "phone" {
    $cf = Get-Command cloudflared -ErrorAction SilentlyContinue
    if (-not $cf) {
      "cloudflared is not installed. Install it, then reopen this terminal:"
      "  winget install Cloudflare.cloudflared"
      exit 1
    }
    New-Item -ItemType Directory -Force -Path $Var | Out-Null
    $outLog = Join-Path $Var "cloudflared.out.log"
    $errLog = Join-Path $Var "cloudflared.err.log"
    Remove-Item -ErrorAction SilentlyContinue $outLog, $errLog
    $proc = Start-Process -FilePath $cf.Source -ArgumentList @("tunnel", "--url", "http://127.0.0.1:$Port") `
      -WindowStyle Hidden -RedirectStandardOutput $outLog -RedirectStandardError $errLog -PassThru
    $url = $null
    $deadline = (Get-Date).AddSeconds(45)
    while (-not $url -and (Get-Date) -lt $deadline) {
      Start-Sleep -Milliseconds 750
      foreach ($f in @($outLog, $errLog)) {
        if (Test-Path $f) {
          $m = Select-String -Path $f -Pattern 'https://[A-Za-z0-9-]+\.trycloudflare\.com' -ErrorAction SilentlyContinue |
            Select-Object -First 1
          if ($m) { $url = $m.Matches[0].Value; break }
        }
      }
      if ($proc.HasExited) { break }
    }
    if (-not $url) {
      "No tunnel URL after 45 s (cloudflared exited: $($proc.HasExited)). See $outLog and $errLog."
      exit 1
    }
    Set-Content -Path (Join-Path $Var "phone_url.txt") -Value $url
    "Phone URL: $url   (saved to var\phone_url.txt)"
    "Paste it in the console: Start > Phone QR > Base URL, and set PUBLIC_BASE_URL=$url in .env."
    "The tunnel keeps running (PID $($proc.Id)). Stop it with: Stop-Process -Id $($proc.Id)"
    return
  }
  default      { "Tasks: install run test lint eval smoke live-check docker reset ci serve demo phone manuals" }
}
