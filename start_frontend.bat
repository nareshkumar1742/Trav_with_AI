@echo off
echo Starting Travel AI Frontend...
echo.

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo Error: Node.js is not installed or not in PATH
    echo Please install Node.js 16+ and try again
    pause
    exit /b 1
)

REM Navigate to frontend directory
cd /d "%~dp0frontend"

REM Check if node_modules exists
if not exist "node_modules" (
    echo Installing dependencies...
    npm install
) else (
    echo Dependencies already installed
)

echo.
echo Starting frontend development server on http://localhost:3000
echo The page will open automatically in your browser
echo Press Ctrl+C to stop the server
echo.

REM Start the development server
npm start

pause
