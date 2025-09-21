@echo off
echo Travel AI - Initial Setup
echo ========================
echo.

REM Check prerequisites
echo Checking prerequisites...

python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    echo.
    pause
    exit /b 1
) else (
    echo [OK] Python is installed
)

node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 16+ from https://nodejs.org
    echo.
    pause
    exit /b 1
) else (
    echo [OK] Node.js is installed
)

npm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm is not available
    echo Please reinstall Node.js
    echo.
    pause
    exit /b 1
) else (
    echo [OK] npm is available
)

echo.
echo Prerequisites check completed!
echo.

REM Create directory structure
echo Creating directory structure...
if not exist "backend\data\normalized" mkdir backend\data\normalized
if not exist "backend\data\sessions" mkdir backend\data\sessions
if not exist "backend\data\user_csvs" mkdir backend\data\user_csvs
if not exist "backend\tmp" mkdir backend\tmp
if not exist "data\normalized" mkdir data\normalized
if not exist "data\sessions" mkdir data\sessions
if not exist "data\user_csvs" mkdir data\user_csvs
if not exist "tmp" mkdir tmp
echo [OK] Directory structure created

REM Copy CSV files to user_csvs directory
echo.
echo Copying CSV files to data directories...
if exist "*.csv" (
    copy "*.csv" "data\user_csvs\" >nul 2>&1
    copy "*.csv" "backend\data\user_csvs\" >nul 2>&1
    echo [OK] CSV files copied to data directories
) else (
    echo [INFO] No CSV files found in root directory
    echo You can manually copy your CSV files to data\user_csvs\ later
)

REM Setup backend
echo.
echo Setting up backend...
cd backend

if not exist "venv" (
    echo Creating Python virtual environment...
    python -m venv venv
    echo [OK] Virtual environment created
)

echo Activating virtual environment...
call venv\Scripts\activate.bat

echo Installing Python dependencies...
pip install -r requirements.txt >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to install Python dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
) else (
    echo [OK] Python dependencies installed
)

REM Create .env file if it doesn't exist
if not exist ".env" (
    echo Creating .env file from template...
    copy ".env.template" ".env" >nul 2>&1
    echo [OK] .env file created
    echo.
    echo IMPORTANT: Please edit backend\.env and add your OPENAI_API_KEY
    echo You can get an API key from https://platform.openai.com/api-keys
    echo.
)

cd ..

REM Setup frontend
echo Setting up frontend...
cd frontend

echo Installing Node.js dependencies...
npm install >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Failed to install Node.js dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
) else (
    echo [OK] Node.js dependencies installed
)

cd ..

echo.
echo ========================================
echo Setup completed successfully!
echo ========================================
echo.
echo Next steps:
echo 1. Edit backend\.env and add your OPENAI_API_KEY
echo 2. Place your CSV files in the data\user_csvs\ directory
echo 3. Run 'start_full_app.bat' to start both servers
echo.
echo Your CSV files should follow these naming patterns:
echo - vehicles_details.csv (or similar with 'vehicle' in name)
echo - hotels_booking.csv (or similar with 'hotel' in name)  
echo - hotels_availability.csv (or similar with 'availability' in name)
echo - tourism_spot.csv (or similar with 'tourism' or 'spot' in name)
echo.
echo For more information, see README.md
echo.
pause
