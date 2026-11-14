@echo off
echo Starting ConvertX Backend Server...
cd /d "D:\new pr 1\convertx-arabic\backend"
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
pause