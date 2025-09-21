@echo off
echo Starting Travel AI - Full Application
echo.

REM Set window title
title Travel AI - Full Application Startup

REM Check if both Python and Node.js are installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js is not installed or not in PATH
    echo Please install Node.js 16+ and try again
    pause
    exit /b 1
)

echo Prerequisites check passed!
echo.

REM Start backend in a new window
echo Starting backend server...
start "Travel AI Backend" cmd /k "cd /d "%~dp0" && start_backend.bat"

REM Wait a bit for backend to start
echo Waiting for backend to initialize...
timeout /t 10 /nobreak >nul

REM Start frontend in a new window
echo Starting frontend server...
start "Travel AI Frontend" cmd /k "cd /d "%~dp0" && start_frontend.bat"

echo.
echo Both servers are starting...
echo.
echo Backend will be available at: http://localhost:8000
echo Frontend will be available at: http://localhost:3000
echo.
echo Check the opened windows for server status
echo Close this window when you're done
echo.

pause
