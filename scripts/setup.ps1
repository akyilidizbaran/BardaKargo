$ErrorActionPreference = "Stop"

Write-Host ">>> Smart Cargo System Setup <<<" -ForegroundColor Cyan

# 1. Check Python
if (-not (Get-Command "python" -ErrorAction SilentlyContinue)) {
    Write-Error "Python is not installed or not in PATH."
}

# 2. Check/Create Venv
if (-not (Test-Path "..\.venv")) {
    Write-Host "Creating venv..."
    python -m venv ..\.venv
}

# 3. Activate & Install
Write-Host "Installing dependencies..."
& "..\.venv\Scripts\python.exe" -m pip install -r ..\requirements.txt

# 4. .env Setup
if (-not (Test-Path "..\.env")) {
    Write-Host "Creating .env (Please edit DB_PASSWORD if needed)..." -ForegroundColor Yellow
    Copy-Item "..\.env.example" "..\.env"
}

# 5. MySQL Setup check
Write-Host "Checking MySQL..."
try {
    $service = Get-Service *mysql* -ErrorAction SilentlyContinue
    if ($service) {
        Write-Host "MySQL Service found: $($service.Name) ($($service.Status))" -ForegroundColor Green
    } else {
        Write-Warning "MySQL Service not found via Get-Service. Please ensure MySQL is running."
    }
} catch {
    Write-Warning "Could not check services (Permissions?)"
}

# 6. Database Init (Try CLI)
if (Get-Command "mysql" -ErrorAction SilentlyContinue) {
    Write-Host "Attempting Database Creation (root, no password fallback)..."
    
    # Try no password first
    try {
        mysql -u root -e "CREATE DATABASE IF NOT EXISTS kargo_db;" 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "Database kargo_db created/exists." -ForegroundColor Green
            Write-Host "Importing Schema..."
            mysql -u root kargo_db < ..\db\schema.sql
        } else {
            throw "Need Password"
        }
    } catch {
        Write-Warning "Could not connect without password. Trying to read from .env..."
    }
} else {
    Write-Warning "mysql CLI not found in PATH. Please crate 'kargo_db' and source 'db/schema.sql' manually if not done."
}

# 7. Seed Data
Write-Host "Seeding Data (This may take a moment)..."
try {
    $env:PYTHONPATH = ".."
    & "..\.venv\Scripts\python.exe" -m app.seed
    Write-Host "Seeding Completed!" -ForegroundColor Green
} catch {
    Write-Error "Seeding failed. Ensure Database exists and .env is correct."
}

Write-Host "Setup Completed." -ForegroundColor Green
