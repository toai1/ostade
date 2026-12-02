# ============================================================================
#  Ostade - build the desktop app and compile the Windows installer
#
#  Usage (from this folder):
#      powershell -ExecutionPolicy Bypass -File build-installer.ps1
#
#  Options:
#      -SkipBuild   only recompile the installer from an existing build
#      -SkipCompile only build the app, do not create the installer
# ============================================================================

param(
    [switch]$SkipBuild,
    [switch]$SkipCompile
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$electronDir = Join-Path $root 'electron'
$appDir = Join-Path $root 'build\electron-dist\win-unpacked'
$appExe = Join-Path $appDir 'Ostade.exe'
$issFile = Join-Path $root 'installer\ostade-setup.iss'
$outputDir = Join-Path $root 'installer\Output'

function Write-Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }

# ---------------------------------------------------------------------------
# 1. Locate Inno Setup's command-line compiler
# ---------------------------------------------------------------------------
function Find-ISCC {
    $candidates = @(
        'C:\Program Files (x86)\Inno Setup 6\ISCC.exe',
        'C:\Program Files\Inno Setup 6\ISCC.exe',
        (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
        (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
    )
    foreach ($c in $candidates) {
        if ($c -and (Test-Path $c)) { return $c }
    }
    $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

# ---------------------------------------------------------------------------
# 2. Build the Electron app (electron-builder "dir" target)
# ---------------------------------------------------------------------------
if (-not $SkipBuild) {
    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
        throw "Node.js was not found in PATH. Install it from https://nodejs.org/ and try again."
    }

    foreach ($required in @('backend-dist', 'frontend-out')) {
        $p = Join-Path $root $required
        if (-not (Test-Path $p)) {
            throw "Missing '$required' folder in $root.`nCopy the built backend (ostade-server.exe) and frontend into it, or add them to electron\package.json > build.extraResources."
        }
    }

    if (-not (Test-Path (Join-Path $electronDir 'node_modules'))) {
        Write-Step 'Installing npm dependencies'
        Push-Location $electronDir
        try { & npm.cmd install; if ($LASTEXITCODE -ne 0) { throw 'npm install failed.' } }
        finally { Pop-Location }
    }

    Write-Step 'Building the desktop app with electron-builder'
    Push-Location $electronDir
    try {
        & npx.cmd electron-builder --win dir --x64
        if ($LASTEXITCODE -ne 0) { throw 'electron-builder failed.' }
    }
    finally { Pop-Location }
}

if (-not (Test-Path $appExe)) {
    throw "Packaged app not found at $appExe.`nRun without -SkipBuild, or check electron\package.json > build.directories.output."
}

# ---------------------------------------------------------------------------
# 3. Compile the installer
# ---------------------------------------------------------------------------
if (-not $SkipCompile) {
    $iscc = Find-ISCC
    if (-not $iscc) {
        throw "Inno Setup 6 was not found. Install it from https://jrsoftware.org/isdl.php and try again."
    }

    Write-Step "Compiling installer with $iscc"
    & $iscc $issFile
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed.' }

    $setup = Get-ChildItem $outputDir -Filter 'Ostade-Setup-*.exe' |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($setup) {
        Write-Host "`nDone: $($setup.FullName)" -ForegroundColor Green
        Write-Host ("Size: {0:N1} MB" -f ($setup.Length / 1MB))
    }
}
