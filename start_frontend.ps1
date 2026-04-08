# Start FinRAG frontend (run from repo root)
# Usage: powershell -File start_frontend.ps1

Set-Location "$PSScriptRoot\frontend"

if (-not (Test-Path "node_modules")) {
    Write-Host "Installing npm dependencies..."
    npm install
}

Write-Host "`nStarting FinRAG frontend on http://localhost:3000`n"
npm run dev
