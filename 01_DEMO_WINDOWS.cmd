@echo off
cd /d "%~dp0"
call "00_SETUP_WINDOWS.cmd"
if errorlevel 1 goto failed
set "DEMO_FILE=outputs\demo_%RANDOM%_%RANDOM%.csv"
".venv\Scripts\python.exe" run.py --output "%DEMO_FILE%"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" report.py "%DEMO_FILE%" --out outputs\demo_report
if errorlevel 1 goto failed
echo Demo finished. Open outputs\demo_report\summary.csv and plots.
pause
exit /b 0
:failed
echo Setup or simulation failed. Read the error above.
pause
exit /b 1
