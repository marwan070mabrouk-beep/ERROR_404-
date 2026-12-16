@echo off
cd /d "%~dp0"
python -c "import numpy, PIL, tkinter" 2>nul || python -m pip install numpy pillow
python demo.py
if errorlevel 1 pause
