$ErrorActionPreference = "Stop"

$AppName = "Ravensbjorn Android Control Center"
$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\Ravensbjorn-Android-Control-Center"
$Source = Join-Path $PSScriptRoot "ravensbjorn-auto.py"

if (!(Test-Path $Source)) {
    Write-Host "Application source not found." -ForegroundColor Red
    exit 1
}

$Python = Get-Command py -ErrorAction SilentlyContinue
if ($Python) {
    & py -3 -m venv "$InstallDir\.venv"
} else {
    $Python = Get-Command python -ErrorAction SilentlyContinue
    if (!$Python) {
        Write-Host "Python 3 is required." -ForegroundColor Red
        exit 1
    }
    & python -m venv "$InstallDir\.venv"
}

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$VenvPython = Join-Path $InstallDir ".venv\Scripts\python.exe"

& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install windows-curses

Copy-Item $Source (Join-Path $InstallDir "ravensbjorn-auto.py") -Force

$Launcher = Join-Path $InstallDir "Ravensbjorn.cmd"
@"
@echo off
"$VenvPython" "$InstallDir\ravensbjorn-auto.py"
"@ | Set-Content $Launcher

Write-Host "Installation complete." -ForegroundColor Green
Write-Host "Launcher: $Launcher"
Write-Host "Ensure adb and fastboot are installed and available in PATH."
