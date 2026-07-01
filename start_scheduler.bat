@echo off
:loop
cd C:\Users\izzo\Documents\nexus
call .\venv\Scripts\activate.bat
python -m app.self_improvement.scheduler
echo Scheduler stopped at %date% %time% ? restarting in 10 seconds...
timeout /t 10
goto loop
