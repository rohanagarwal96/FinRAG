# Start FinRAG backend (run from repo root)
# Usage: powershell -File start_backend.ps1

Set-Location "$PSScriptRoot\backend"

if (-not (Test-Path ".env")) {
    Write-Warning ".env not found — copying from .env.example. Fill in your Azure OpenAI credentials!"
    Copy-Item ".env.example" ".env"
}

Write-Host "Installing/verifying dependencies..."
# Use --user and --only-binary :all: to avoid needing C++ build tools
pip install -r requirements.txt --user --only-binary chromadb -q

Write-Host "`nStarting FinRAG backend on http://localhost:8000`n"
python main.py
