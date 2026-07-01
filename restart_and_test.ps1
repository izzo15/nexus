<#
.SYNOPSIS
Stops existing Python/Redis processes, restarts all Nexus services, and runs the real-world test suite.
#>

$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = "C:\Users\izzo\Documents\nexus"
$VenvPython = "$ProjectRoot\venv\Scripts\python.exe"
$RedisCli = "C:\Redis\redis-cli.exe"

Write-Host "
=== Shutting down existing services ===" -ForegroundColor Yellow

# Stop task runner / scheduler / uvicorn
Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match "(app\.workers\.task_runner|app\.self_improvement\.scheduler|uvicorn app\.main)" } | Stop-Process -Force

# Flush Redis queues and test keys
& $RedisCli -p 6379 FLUSHALL
Start-Sleep -Seconds 2

Write-Host "
=== Starting Redis ===" -ForegroundColor Cyan
Start-Process -NoNewWindow -FilePath "C:\Redis\redis-server.exe" -ArgumentList "--protected-mode no"
Start-Sleep -Seconds 3

Write-Host "
=== Starting FastAPI ===" -ForegroundColor Cyan
Start-Process -NoNewWindow -FilePath $VenvPython -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"
Start-Sleep -Seconds 4

Write-Host "
=== Starting Task Runner ===" -ForegroundColor Cyan
Start-Process -NoNewWindow -FilePath $VenvPython -ArgumentList "-m", "app.workers.task_runner"

Write-Host "
=== Starting Scheduler ===" -ForegroundColor Cyan
Start-Process -NoNewWindow -FilePath $VenvPython -ArgumentList "-m", "app.self_improvement.scheduler"

Write-Host "
=== Waiting 10s for services to stabilise ===" -ForegroundColor Gray
Start-Sleep -Seconds 10

Write-Host "
=== Running real-world test suite ===" -ForegroundColor Green
& $VenvPython test_real_world.py

Write-Host "
Done. Check real_world_test_report.json for results." -ForegroundColor Green
