@echo off
echo Video Analyzer GUI - Starting...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ from python.org
    echo.
    pause
    exit /b 1
)

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: pip is not available
    echo Please ensure Python was installed with pip
    echo.
    pause
    exit /b 1
)

REM Install dependencies if needed
echo Installing/checking dependencies...
pip install -r requirements.txt --quiet

REM Start the application
echo Starting Video Analyzer GUI...
python video_analyzer_gui.py

pause
