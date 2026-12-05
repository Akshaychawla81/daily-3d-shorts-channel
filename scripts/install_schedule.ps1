# Register a daily Windows Task Scheduler job ("Daily3DShorts") at 2:30 PM IST
# so your local GPU renders --quality 1 3D Shorts and schedules them for 6:30 PM IST.
$ErrorActionPreference = "Stop"
$Repo = Split-Path -Parent $PSScriptRoot
$Script = Join-Path $Repo "scripts\run_local_daily.ps1"
$TaskName = "Daily3DShorts"

$Action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`""
$Trigger = New-ScheduledTaskTrigger -Daily -At "2:30PM"
$Settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger -Settings $Settings -Description "Daily 3D Shorts Generator & YouTube Uploader (GPU)" -Force | Out-Null
Write-Output "Registered Windows Scheduled Task '$TaskName' -> runs daily at 2:30 PM (schedules YouTube publishAt 6:30 PM IST)."
