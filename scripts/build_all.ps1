# Ostade desktop build (Windows wrapper).
#
# The real orchestrator is scripts/build_desktop.py so the exact same steps run
# on Windows, macOS and Linux. This wrapper keeps the old PowerShell entry point
# working for existing documentation and shortcuts.
#
#   powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1 -WithModel -WithWhisper
#   powershell -ExecutionPolicy Bypass -File scripts\build_all.ps1 -Arch arm64

param(
    [ValidateSet("auto", "win", "macos", "linux")]
    [string]$Target = "auto",
    [ValidateSet("auto", "x64", "arm64")]
    [string]$Arch = "auto",
    [switch]$SkipBackend,
    [switch]$SkipFrontend,
    [switch]$SkipElectron,
    [switch]$SkipLlama,
    [switch]$WithModel,
    [Path]$ModelPath,
    [switch]$WithWhisper
)

$ErrorActionPreference = "Stop"
$rootDir = Split-Path -Parent $PSScriptRoot

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
    if (-not $python) {
        throw "Python 3.11 or 3.12 is required (3.13 is not supported by the pinned native dependencies). Install it from https://www.python.org/downloads/"
    }
    $pythonArgs = @("-3")
} else {
    $pythonArgs = @()
}

$arguments = @(
    (Join-Path $PSScriptRoot "build_desktop.py"),
    "--target", $Target,
    "--arch", $Arch
)

if ($SkipBackend) { $arguments += "--skip-backend" }
if ($SkipFrontend) { $arguments += "--skip-frontend" }
if ($SkipElectron) { $arguments += "--skip-electron" }
if ($SkipLlama) { $arguments += "--skip-llama" }
if ($WithModel) { $arguments += "--with-model" }
if ($ModelPath) { $arguments += @("--model-path", $ModelPath) }
if ($WithWhisper) { $arguments += "--with-whisper" }

Write-Host "=== Ostade desktop build ===" -ForegroundColor Cyan
& $python.Source @pythonArgs @arguments
if ($LASTEXITCODE -ne 0) {
    throw "Build failed with exit code $LASTEXITCODE"
}

Set-Location -LiteralPath $rootDir
Write-Host "`nInstallers: $rootDir\build\electron-dist" -ForegroundColor Green
