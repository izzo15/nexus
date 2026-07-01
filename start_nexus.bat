@echo off
cd /d C:\Users\izzo\Documents\nexus
echo Starting Nexus AI System...

:: Start FastAPI
start "Nexus-API" /min cmd /c "C:\Users\izzo\Documents\nexus\venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 >nul

:: Start Task Runner (auto-restart wrapper)
start "Nexus-Runner" /min cmd /c "C:\Users\izzo\Documents\nexus\venv\Scripts\python.exe C:\Users\izzo\Documents\nexus\run_forever.py task_runner"
timeout /t 2 >nul

:: Start Scheduler (auto-restart wrapper)
start "Nexus-Scheduler" /min cmd /c "C:\Users\izzo\Documents\nexus\venv\Scripts\python.exe C:\Users\izzo\Documents\nexus\run_forever.py scheduler"
timeout /t 2 >nul

echo Nexus started. All components running.
exit
