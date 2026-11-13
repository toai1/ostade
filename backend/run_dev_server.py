import sys, os

BASE = r'C:\Users\User\Desktop\convertx-arabic\backend'
os.chdir(BASE)
sys.path.insert(0, BASE)

# Debug
sys.stderr.write(f'BASE={BASE}\n')
sys.stderr.write(f'CWD={os.getcwd()}\n')
sys.stderr.write(f'sys.path[0]={sys.path[0]}\n')
sys.stderr.write(f'app.exists={os.path.isdir(os.path.join(BASE, "app"))}\n')
sys.stderr.write(f'main.exists={os.path.isfile(os.path.join(BASE, "app", "main.py"))}\n')
sys.stderr.flush()

os.environ['IS_DESKTOP'] = 'true'
os.environ['FRONTEND_DIR'] = os.path.join(BASE, '..', 'frontend', 'out')
os.environ['POPPLER_PATH'] = os.path.join(BASE, 'poppler_temp', 'poppler-24.08.0', 'Library', 'bin')
os.environ['TESSERACT_PATH'] = 'C:\\Program Files\\Tesseract-OCR\\tesseract.exe'

from main import app
import uvicorn
uvicorn.run(app, host='127.0.0.1', port=9876, log_level='info')
