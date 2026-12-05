# Windows Task Scheduler daily runner (uses your local GPU for full quality 3D rendering + upload)
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
Set-Location $Repo

$EnvFile = Join-Path $Repo ".env"
if (Test-Path $EnvFile) {
  Get-Content $EnvFile | ForEach-Object {
    if ($_ -match '^\s*([^#=]+)=(.*)$') {
      [System.Environment]::SetEnvironmentVariable($Matches[1].Trim(), $Matches[2].Trim(), "Process")
    }
  }
}

$env:YT_MADE_FOR_KIDS = "false"
$env:YT_PUBLISH_AT_UTC = "13:00"   # 6:30 PM IST
$env:RENDER_QUALITY = "1"
$env:RENDER_CONCURRENCY = "1"

$Py = Join-Path $env:USERPROFILE ".faceless-shorts\venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { $Py = "python" }

& $Py scripts\run_daily.py
& $Py scripts\update_dashboard.py
