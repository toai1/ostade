@echo off
REM Use non-Store Python to avoid AppContainer sandbox restrictions
set IS_DESKTOP=true
set FRONTEND_DIR=C:\Users\User\Desktop\convertx-arabic\frontend\out
set UPLOAD_DIR=C:\Users\User\Desktop\convertx-arabic\backend\uploads
set PROCESSED_DIR=C:\Users\User\Desktop\convertx-arabic\backend\processed
set POPPLER_PATH=C:\Users\User\Desktop\convertx-arabic\backend\poppler_temp\poppler-24.08.0\Library\bin
set TESSERACT_PATH=C:\Program Files\Tesseract-OCR\tesseract.exe

C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe -c "import sys; sys.path.insert(0, '.'); from app.main import app; import uvicorn; uvicorn.run(app, host='127.0.0.1', port=9876, log_level='info')" 2>server_err.log
