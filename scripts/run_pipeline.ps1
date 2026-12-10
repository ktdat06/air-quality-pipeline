# Chạy pipeline từ thư mục gốc, ghi log, xóa log cũ hơn 30 ngày.
$ErrorActionPreference = "Continue"

$Root = Split-Path -Parent $PSScriptRoot

$env:PYTHONUTF8 = "1"          # print tiếng Việt không lỗi khi ghi ra file
$env:PYTHONUNBUFFERED = "1"    # log ghi theo thứ tự thực tế
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8   # PowerShell đọc output Python đúng UTF-8

$LogDir = Join-Path $Root "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$LogFile = Join-Path $LogDir ("pipeline_{0}.log" -f (Get-Date -Format "yyyyMMdd_HHmmss"))

$Python = Join-Path $Root ".venv\Scripts\python.exe"

& $Python -m src.run_pipeline *>&1 | Out-File -FilePath $LogFile -Encoding utf8
$ExitCode = $LASTEXITCODE

Get-ChildItem $LogDir -Filter "pipeline_*.log" |
    Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } |
    Remove-Item

exit $ExitCode