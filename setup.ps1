#!/usr/bin/env powershell
<#
.SYNOPSIS
    Travel AI - Initial Setup (PowerShell Version)
.DESCRIPTION
    Sets up the Travel AI application with all dependencies and configurations
#>

Write-Host "Travel AI - Initial Setup" -ForegroundColor Green
Write-Host "========================" -ForegroundColor Green
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..." -ForegroundColor Yellow

# Check Python
try {
    $pythonVersion = python --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Python is installed: $pythonVersion" -ForegroundColor Green
    } else {
        throw "Python not found"
    }
} catch {
    Write-Host "[ERROR] Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://python.org" -ForegroundColor Red
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

# Check Node.js
try {
    $nodeVersion = node --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Node.js is installed: $nodeVersion" -ForegroundColor Green
    } else {
        throw "Node.js not found"
    }
} catch {
    Write-Host "[ERROR] Node.js is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Node.js 16+ from https://nodejs.org" -ForegroundColor Red
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

# Check npm
try {
    $npmVersion = npm --version 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] npm is available: $npmVersion" -ForegroundColor Green
    } else {
        throw "npm not found"
    }
} catch {
    Write-Host "[ERROR] npm is not available" -ForegroundColor Red
    Write-Host "Please reinstall Node.js" -ForegroundColor Red
    Write-Host ""
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "Prerequisites check completed!" -ForegroundColor Green
Write-Host ""

# Create directory structure
Write-Host "Creating directory structure..." -ForegroundColor Yellow

$directories = @(
    "backend\data\normalized",
    "backend\data\sessions", 
    "backend\data\user_csvs",
    "backend\tmp",
    "data\normalized",
    "data\sessions",
    "data\user_csvs",
    "tmp"
)

foreach ($dir in $directories) {
    if (!(Test-Path $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
}

Write-Host "[OK] Directory structure created" -ForegroundColor Green

# Copy CSV files to user_csvs directory
Write-Host ""
Write-Host "Copying CSV files to data directories..." -ForegroundColor Yellow

$csvFiles = Get-ChildItem -Filter "*.csv" -ErrorAction SilentlyContinue

if ($csvFiles.Count -gt 0) {
    foreach ($file in $csvFiles) {
        Copy-Item $file.FullName "data\user_csvs\" -Force -ErrorAction SilentlyContinue
        Copy-Item $file.FullName "backend\data\user_csvs\" -Force -ErrorAction SilentlyContinue
    }
    Write-Host "[OK] CSV files copied to data directories" -ForegroundColor Green
} else {
    Write-Host "[INFO] No CSV files found in root directory" -ForegroundColor Yellow
    Write-Host "You can manually copy your CSV files to data\user_csvs\ later" -ForegroundColor Yellow
}

# Setup backend
Write-Host ""
Write-Host "Setting up backend..." -ForegroundColor Yellow
Push-Location backend

# Create virtual environment if it doesn't exist
if (!(Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Virtual environment created" -ForegroundColor Green
    } else {
        Write-Host "[ERROR] Failed to create virtual environment" -ForegroundColor Red
        Pop-Location
        Read-Host "Press Enter to exit"
        exit 1
    }
}

# Activate virtual environment and install dependencies
Write-Host "Activating virtual environment and installing dependencies..." -ForegroundColor Yellow

& "venv\Scripts\Activate.ps1"
pip install -r requirements.txt *>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Python dependencies installed" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Failed to install Python dependencies" -ForegroundColor Red
    Write-Host "Please check your internet connection and try again" -ForegroundColor Red
    Pop-Location
    Read-Host "Press Enter to exit"
    exit 1
}

# Create .env file if it doesn't exist
if (!(Test-Path ".env")) {
    Write-Host "Creating .env file from template..." -ForegroundColor Yellow
    Copy-Item ".env.template" ".env"
    Write-Host "[OK] .env file created" -ForegroundColor Green
    Write-Host ""
    Write-Host "IMPORTANT: Please edit backend\.env and add your OPENAI_API_KEY" -ForegroundColor Red
    Write-Host "You can get an API key from https://platform.openai.com/api-keys" -ForegroundColor Yellow
    Write-Host ""
}

Pop-Location

# Setup frontend
Write-Host "Setting up frontend..." -ForegroundColor Yellow
Push-Location frontend

Write-Host "Installing Node.js dependencies..." -ForegroundColor Yellow
npm install *>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Node.js dependencies installed" -ForegroundColor Green
} else {
    Write-Host "[ERROR] Failed to install Node.js dependencies" -ForegroundColor Red
    Write-Host "Please check your internet connection and try again" -ForegroundColor Red
    Pop-Location
    Read-Host "Press Enter to exit"
    exit 1
}

Pop-Location

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Setup completed successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Edit backend\.env and add your OPENAI_API_KEY" -ForegroundColor White
Write-Host "2. Place your CSV files in the data\user_csvs\ directory" -ForegroundColor White
Write-Host "3. Run '.\start_full_app.bat' to start both servers" -ForegroundColor White
Write-Host ""
Write-Host "Your CSV files should follow these naming patterns:" -ForegroundColor Yellow
Write-Host "- vehicles_details.csv (or similar with 'vehicle' in name)" -ForegroundColor White
Write-Host "- hotels_booking.csv (or similar with 'hotel' in name)" -ForegroundColor White
Write-Host "- hotels_availability.csv (or similar with 'availability' in name)" -ForegroundColor White
Write-Host "- tourism_spot.csv (or similar with 'tourism' or 'spot' in name)" -ForegroundColor White
Write-Host ""
Write-Host "For more information, see README.md" -ForegroundColor Yellow
Write-Host ""
Read-Host "Press Enter to continue"
