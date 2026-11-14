# ConvertX Arabic Desktop Launcher
# Starts the backend server and opens the app in the default browser

param(
    [int]$Port = 9876,
    [switch]$NoBrowser,
    [switch]$Minimized
)

$ScriptPath = Split-Path -Parent $PSCommandPath
$RootDir = Split-Path -Parent (Split-Path -Parent $ScriptPath)
$BackendExe = Join-Path $RootDir "backend-dist\convertx-server.exe"
$FrontendDir = Join-Path $RootDir "frontend-out"
$DataDir = Join-Path $env:LOCALAPPDATA "ConvertX Arabic"

$Host.UI.RawUI.WindowTitle = "ConvertX Arabic Server"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  ConvertX Arabic Desktop v1.0.0" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Create data directories
if (-not (Test-Path $DataDir)) { New-Item -ItemType Directory -Path $DataDir -Force | Out-Null }
$UploadsDir = Join-Path $DataDir "uploads"
$ProcessedDir = Join-Path $DataDir "processed"
if (-not (Test-Path $UploadsDir)) { New-Item -ItemType Directory -Path $UploadsDir -Force | Out-Null }
if (-not (Test-Path $ProcessedDir)) { New-Item -ItemType Directory -Path $ProcessedDir -Force | Out-Null }

# Check if backend exists
if (-not (Test-Path $BackendExe)) {
    Write-Host "ERROR: Backend executable not found!" -ForegroundColor Red
    Write-Host "Expected at: $BackendExe" -ForegroundColor Red
    Write-Host ""
    Write-Host "Please build the backend first:" -ForegroundColor Yellow
    Write-Host "  cd backend && pyinstaller --onefile --noconsole main.py" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
    exit 1
}

Write-Host "Starting backend server on port $Port..." -ForegroundColor Green
Write-Host "  Backend: $BackendExe" -ForegroundColor Gray
Write-Host "  Uploads: $UploadsDir" -ForegroundColor Gray
Write-Host "  Data:    $DataDir" -ForegroundColor Gray
Write-Host ""

$env:IS_DESKTOP = "true"
$env:PORT = "$Port"
$env:UPLOAD_DIR = $UploadsDir
$env:PROCESSED_DIR = $ProcessedDir
$env:FRONTEND_DIR = $FrontendDir
$env:DATABASE_URL = "sqlite+aiosqlite:///$DataDir\convertx.db"
$env:SECRET_KEY = "convertx-desktop-secret-key"

$process = Start-Process -FilePath $BackendExe -NoNewWindow -PassThru -Environment @{
    "IS_DESKTOP" = "true"
    "PORT" = "$Port"
    "UPLOAD_DIR" = $UploadsDir
    "PROCESSED_DIR" = $ProcessedDir
    "FRONTEND_DIR" = $FrontendDir
    "DATABASE_URL" = "sqlite+aiosqlite:///$DataDir\convertx.db"
    "SECRET_KEY" = "convertx-desktop-secret-key"
}

# Wait for server to be ready
$url = "http://localhost:$Port/health"
$ready = $false
Write-Host "Waiting for server..." -ForegroundColor Yellow
for ($i = 0; $i -lt 60; $i++) {
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 1
        if ($response.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {}
    Start-Sleep -Milliseconds 500
}

if (-not $ready) {
    Write-Host "ERROR: Server failed to start within 30 seconds." -ForegroundColor Red
    exit 1
}

Write-Host "Server is ready!" -ForegroundColor Green
Write-Host ""

$appUrl = "http://localhost:$Port"
Write-Host "App is running at: $appUrl" -ForegroundColor Cyan
Write-Host ""

if (-not $NoBrowser) {
    Start-Process $appUrl
}

Write-Host "Press Ctrl+C to stop the server." -ForegroundColor Gray
Write-Host ""

try {
    $process.WaitForExit()
} catch {
    Write-Host "Shutting down..." -ForegroundColor Yellow
    $process.Kill()
}
