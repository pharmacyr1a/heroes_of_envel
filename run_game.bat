@echo off
cd /d "%~dp0"
python main.py
if errorlevel 1 (
    echo.
    echo [Heroes of Envel] Failed to launch. Make sure Python and pygame-ce are installed:
    echo   pip install -r requirements.txt
    pause
)
