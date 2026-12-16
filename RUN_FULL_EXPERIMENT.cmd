@echo off
cd /d "%~dp0"
python -c "import numpy, PIL, matplotlib" 2>nul || python -m pip install -r requirements.txt
echo This takes about 50 minutes on 8 cores. Results go to results\trials.csv
python experiments.py && python figures.py
pause
