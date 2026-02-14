Write-Host "--- SkillMind AI Setup ---" -ForegroundColor Cyan

# 1. Create Virtual Environment
if (!(Test-Path ".venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv .venv
} else {
    Write-Host "Virtual environment already exists." -ForegroundColor Green
}

# 2. Install Dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
& ".\.venv\Scripts\pip.exe" install -r requirements.txt

# 3. Create .env from .env.example
if (!(Test-Path ".env")) {
    Write-Host "Creating .env file from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "DONE: Please update .env with your OpenAI API key." -ForegroundColor Cyan
} else {
    Write-Host ".env file already exists." -ForegroundColor Green
}

Write-Host "--- Setup Complete ---" -ForegroundColor Green
Write-Host "To run the app, use: .\.venv\Scripts\python.exe app.py" -ForegroundColor Cyan
