$ErrorActionPreference = "Stop"

Write-Host "Starting Flask App..." -ForegroundColor Cyan

# Activate
$env:FLASK_APP = "app"
$env:FLASK_DEBUG = "1"

# Run
& "..\.venv\Scripts\flask" run --host 127.0.0.1 --port 5000
