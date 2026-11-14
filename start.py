import subprocess
import sys
import os

os.chdir(r"D:\new pr 1\convertx-arabic\backend")

# Run the server
subprocess.run([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000", "--reload"])