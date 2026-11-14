@echo off
title ConvertX Arabic Desktop
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0ConvertX-Launcher.ps1" %*
pause
