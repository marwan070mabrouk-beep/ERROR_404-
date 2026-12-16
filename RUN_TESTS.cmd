@echo off
cd /d "%~dp0"
python -c "import numpy, PIL, matplotlib" 2>nul || python -m pip install -r requirements.txt
python test_simulation.py
pause
