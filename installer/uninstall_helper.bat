@echo off
echo Cleaning up ConvertX Arabic...
echo Stopping any running instances...
taskkill /f /im "ConvertX Arabic.exe" 2>nul
taskkill /f /im "convertx-server.exe" 2>nul
timeout /t 2 /nobreak >nul
echo Cleanup complete.
