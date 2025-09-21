#!/usr/bin/env powershell
<#
.SYNOPSIS
    Start Travel AI Frontend (PowerShell Version)
#>

Write-Host "Starting Travel AI Frontend..." -ForegroundColor Green
Write-Host ""

# Check if Node.js is installed
try {
    node --version | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Node.js not found"
    }
} catch {
    Write-Host "Error: Node.js is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Node.js 16+ and try again" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Navigate to frontend directory
Push-Location frontend

# Check if node_modules exists
if (!(Test-Path "node_modules")) {
    Write-Host "Installing dependencies..." -ForegroundColor Yellow
    npm install
} else {
    Write-Host "Dependencies already installed" -ForegroundColor Green
}

Write-Host ""
Write-Host "Starting frontend development server on http://localhost:3000" -ForegroundColor Green
Write-Host "The page will open automatically in your browser" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

# Start the development server
try {
    npm start
} catch {
    Write-Host "Error starting frontend: $($_.Exception.Message)" -ForegroundColor Red
} finally {
    Pop-Location
    Read-Host "Press Enter to exit"
}
