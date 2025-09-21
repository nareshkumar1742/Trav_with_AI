@echo off
echo Starting Travel AI Backend Server...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Navigate to backend directory
cd /d "%~dp0backend"

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/upgrade dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Check if .env file exists
if not exist ".env" (
    echo.
    echo Warning: .env file not found!
    echo Please copy .env.template to .env and configure your settings
    echo Especially add your OPENAI_API_KEY
    echo.
    pause
)

REM Create necessary directories
if not exist "data\normalized" mkdir data\normalized
if not exist "data\sessions" mkdir data\sessions
if not exist "data\user_csvs" mkdir data\user_csvs
if not exist "tmp" mkdir tmp

echo.
echo Starting backend server on http://localhost:8000
echo Press Ctrl+C to stop the server
echo.

REM Start the server
python -m app.main

pause
