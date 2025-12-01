#!/usr/bin/env pwsh
# Run tests locally (PowerShell)
cd backend
if (-not (Test-Path -Path ".venv")) {
    Write-Host "Creating virtualenv .venv..."
    python -m venv .venv
}
Write-Host "Activating virtual environment..."
. .\.venv\Scripts\Activate.ps1
Write-Host "Installing requirements..."
pip install -r requirements.txt
Write-Host "Initializing database..."
python scripts\init_db.py
Write-Host "Running pytest..."
pytest -q
