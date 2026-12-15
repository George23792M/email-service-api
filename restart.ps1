# Restart Email Service API
Write-Host "Stopping email service api..." -ForegroundColor Yellow

Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
  Where-Object { $_.CommandLine -like "*email-service-api*" -and ($_.CommandLine -like "*uvicorn*" -or $_.CommandLine -like "*app.main*") } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

Start-Sleep -Seconds 2

Write-Host "Starting Email service api..." -ForegroundColor Green

$env:ENVIRONMENT = "local"
uv run --project $PSScriptRoot python -m app.main