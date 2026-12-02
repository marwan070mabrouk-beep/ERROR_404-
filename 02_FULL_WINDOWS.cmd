@echo off
cd /d "%~dp0"
call "00_SETUP_WINDOWS.cmd"
if errorlevel 1 goto failed
if exist outputs\full.csv (
  ".venv\Scripts\python.exe" run.py --full --restart
) else (
  ".venv\Scripts\python.exe" run.py --full
)
if errorlevel 1 goto failed
".venv\Scripts\python.exe" report.py outputs\full.csv
if errorlevel 1 goto failed
echo Full experiment finished. Open outputs\full_report\summary.csv.
pause
exit /b 0
:failed
echo Setup or simulation failed. Read the error above.
pause
exit /b 1
