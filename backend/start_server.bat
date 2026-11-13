@echo off
set IS_DESKTOP=true
set FRONTEND_DIR=C:\Users\User\Desktop\convertx-arabic\desktop\frontend-out
cd /d C:\Users\User\Desktop\convertx-arabic\backend
start /B C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe main.py > server_out.log 2> server_err.log
