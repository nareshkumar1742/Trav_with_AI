# Cleanup script for Travel AI project before GitHub upload
Write-Host "🧹 Cleaning up Travel AI project..." -ForegroundColor Green

# Remove Python cache files
Get-ChildItem -Path "." -Recurse -Name "__pycache__" | ForEach-Object { 
    Write-Host "Removing: $_" -ForegroundColor Yellow
    Remove-Item $_ -Recurse -Force -ErrorAction SilentlyContinue
}

# Remove Python compiled files
Get-ChildItem -Path "." -Recurse -Name "*.pyc" | ForEach-Object { 
    Write-Host "Removing: $_" -ForegroundColor Yellow
    Remove-Item $_ -Force -ErrorAction SilentlyContinue
}

# Remove virtual environment (will be recreated)
if (Test-Path "backend\venv") {
    Write-Host "Removing: backend\venv" -ForegroundColor Yellow
    Remove-Item "backend\venv" -Recurse -Force -ErrorAction SilentlyContinue
}

# Remove node_modules (will be recreated with npm install)
if (Test-Path "frontend\node_modules") {
    Write-Host "Removing: frontend\node_modules" -ForegroundColor Yellow
    Remove-Item "frontend\node_modules" -Recurse -Force -ErrorAction SilentlyContinue
}

# Remove frontend build (will be recreated with npm run build)
if (Test-Path "frontend\build") {
    Write-Host "Removing: frontend\build" -ForegroundColor Yellow
    Remove-Item "frontend\build" -Recurse -Force -ErrorAction SilentlyContinue
}

# Remove temporary session files
if (Test-Path "backend\data\sessions") {
    Write-Host "Clearing: backend\data\sessions" -ForegroundColor Yellow
    Get-ChildItem "backend\data\sessions\*" | Remove-Item -Force -ErrorAction SilentlyContinue
}

# Remove temporary normalized data
if (Test-Path "backend\data\normalized") {
    Write-Host "Clearing: backend\data\normalized" -ForegroundColor Yellow
    Get-ChildItem "backend\data\normalized\*" | Remove-Item -Force -ErrorAction SilentlyContinue
}

# Remove log files
Get-ChildItem -Path "." -Recurse -Name "*.log" | ForEach-Object { 
    Write-Host "Removing: $_" -ForegroundColor Yellow
    Remove-Item $_ -Force -ErrorAction SilentlyContinue
}

Write-Host "✅ Cleanup completed!" -ForegroundColor Green
Write-Host "📋 Project is ready for GitHub!" -ForegroundColor Cyan
