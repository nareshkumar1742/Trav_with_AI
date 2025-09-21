# GitHub Setup Script for Travel AI
Write-Host "🚀 Setting up Travel AI for GitHub..." -ForegroundColor Green

# Step 1: Clean up project
Write-Host "🧹 Cleaning up project..." -ForegroundColor Yellow
& .\cleanup.ps1

# Step 2: Initialize Git repository
Write-Host "📂 Initializing Git repository..." -ForegroundColor Yellow
git init

# Step 3: Add all files
Write-Host "📝 Adding files to Git..." -ForegroundColor Yellow
git add .

# Step 4: Create initial commit
Write-Host "💾 Creating initial commit..." -ForegroundColor Yellow
$commitMessage = @"
Initial commit: Travel AI application with Gemini integration

Features:
• AI-powered travel planning with Google Gemini
• CSV data processing and normalization  
• React frontend with chat interface
• FastAPI backend with session management
• Docker and GCP deployment ready
• Admin panel for data management
"@

git commit -m $commitMessage

# Step 5: Instructions for GitHub
Write-Host ""
Write-Host "✅ Git repository initialized!" -ForegroundColor Green
Write-Host "📋 Next steps:" -ForegroundColor Cyan
Write-Host "1. Create a new repository on GitHub.com" -ForegroundColor White
Write-Host "2. Copy the repository URL" -ForegroundColor White  
Write-Host "3. Run these commands:" -ForegroundColor White
Write-Host "   git remote add origin https://github.com/your-username/Travel_AI.git" -ForegroundColor Gray
Write-Host "   git branch -M main" -ForegroundColor Gray
Write-Host "   git push -u origin main" -ForegroundColor Gray
Write-Host ""
Write-Host "🔒 Remember: Your API keys are safely excluded via .gitignore" -ForegroundColor Green
