#!/usr/bin/env powershell
<#
.SYNOPSIS
    Start Travel AI - Full Application (PowerShell Version)
#>

Write-Host "Starting Travel AI - Full Application" -ForegroundColor Green
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..." -ForegroundColor Yellow

try {
    python --version | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Python not found"
    }
    Write-Host "[OK] Python is available" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ and try again" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

try {
    node --version | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Node.js not found"
    }
    Write-Host "[OK] Node.js is available" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Node.js is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Node.js 16+ and try again" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Prerequisites check passed!" -ForegroundColor Green
Write-Host ""

# Start backend in a new PowerShell window
Write-Host "Starting backend server..." -ForegroundColor Yellow
$backendProcess = Start-Process powershell -ArgumentList "-NoExit", "-File", "start_backend.ps1" -PassThru -WindowStyle Normal

# Wait a bit for backend to start
Write-Host "Waiting for backend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Start frontend in a new PowerShell window
Write-Host "Starting frontend server..." -ForegroundColor Yellow
$frontendProcess = Start-Process powershell -ArgumentList "-NoExit", "-File", "start_frontend.ps1" -PassThru -WindowStyle Normal

Write-Host ""
Write-Host "Both servers are starting..." -ForegroundColor Green
Write-Host ""
Write-Host "Backend will be available at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "Frontend will be available at: http://localhost:3000" -ForegroundColor Cyan
Write-Host ""
Write-Host "Check the opened windows for server status" -ForegroundColor Yellow
Write-Host ""
Write-Host "To stop the application:" -ForegroundColor Yellow
Write-Host "1. Close both server windows, or" -ForegroundColor White
Write-Host "2. Press Ctrl+C in each server window" -ForegroundColor White
Write-Host ""

# Wait for user input before closing
Read-Host "Press Enter to close this window (servers will continue running)"

# Optional: Ask if user wants to stop the servers
$stopServers = Read-Host "Do you want to stop the servers now? (y/N)"
if ($stopServers -eq 'y' -or $stopServers -eq 'Y') {
    Write-Host "Stopping servers..." -ForegroundColor Yellow
    
    if ($backendProcess -and !$backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    
    if ($frontendProcess -and !$frontendProcess.HasExited) {
        Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue
    }
    
    Write-Host "Servers stopped." -ForegroundColor Green
}
