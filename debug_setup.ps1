#!/usr/bin/env powershell
<#
.SYNOPSIS
    Debug setup script for Travel AI
#>

Write-Host "Travel AI - Debug Setup" -ForegroundColor Green
Write-Host "======================" -ForegroundColor Green
Write-Host ""

# Navigate to backend
Push-Location backend

Write-Host "Python version:" -ForegroundColor Yellow
python --version

Write-Host "`nPip version:" -ForegroundColor Yellow
python -m pip --version

Write-Host "`nChecking virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "Virtual environment exists" -ForegroundColor Green
} else {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

Write-Host "`nTrying to install minimal requirements..." -ForegroundColor Yellow
Write-Host "Installing: fastapi uvicorn pydantic" -ForegroundColor Cyan

$packages = @("fastapi==0.104.1", "uvicorn==0.24.0", "pydantic==2.5.0")

foreach ($package in $packages) {
    Write-Host "Installing $package..." -ForegroundColor Yellow
    pip install $package
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install $package" -ForegroundColor Red
        Write-Host "Trying with trusted hosts..." -ForegroundColor Yellow
        pip install $package --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org
        if ($LASTEXITCODE -ne 0) {
            Write-Host "Still failed. Skipping $package" -ForegroundColor Red
        }
    }
}

Write-Host "`nInstalling remaining packages..." -ForegroundColor Yellow
$otherPackages = @(
    "python-multipart==0.0.6",
    "python-dotenv==1.0.0",
    "pandas==2.1.3",
    "python-dateutil==2.8.2"
)

foreach ($package in $otherPackages) {
    Write-Host "Installing $package..." -ForegroundColor Yellow
    pip install $package --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install $package" -ForegroundColor Red
    }
}

Write-Host "`nOptional packages (will skip if they fail)..." -ForegroundColor Yellow
$optionalPackages = @(
    "openai==1.3.7",
    "sqlalchemy==2.0.23",
    "psycopg2-binary==2.9.7",
    "httpx==0.25.2",
    "aiofiles==23.2.1"
)

foreach ($package in $optionalPackages) {
    Write-Host "Installing $package..." -ForegroundColor Yellow
    pip install $package --trusted-host pypi.org --trusted-host pypi.python.org --trusted-host files.pythonhosted.org
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install $package - will continue without it" -ForegroundColor Yellow
    }
}

Write-Host "`nChecking installed packages..." -ForegroundColor Yellow
pip list

Pop-Location

Write-Host "`nDebug setup completed!" -ForegroundColor Green
Read-Host "Press Enter to continue"
