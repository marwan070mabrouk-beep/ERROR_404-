@echo off
cd /d "%~dp0"
python -c "import numpy, PIL" 2>nul || python -m pip install numpy pillow
python repeat.py
if errorlevel 1 pause
