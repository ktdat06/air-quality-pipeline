# Đăng ký (hoặc cập nhật) task chạy pipeline hằng ngày.
$Root = Split-Path -Parent $PSScriptRoot
$Script = Join-Path $PSScriptRoot "run_pipeline.ps1"
$TaskName = "AirWeatherPipeline"

$Action = New-ScheduledTaskAction `
    -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$Script`"" `
    -WorkingDirectory $Root

$Trigger = New-ScheduledTaskTrigger -Daily -At "19:30"

$Settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 30) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries

Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger $Trigger `
    -Settings $Settings -Description "Extract -> load -> quality check (Open-Meteo air + weather)" `
    -Force