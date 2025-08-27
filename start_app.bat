@echo off
set PORT=55001
REM --- Kill any process holding the port ---
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :%PORT% ^| findstr LISTENING') do set PID=%%a
if defined PID (
  echo Port %PORT% busy by PID %PID% — killing...
  taskkill /F /PID %PID% >nul 2>&1
  timeout /t 1 >nul
)

REM --- Start backend ---
start "LiverSWE Backend" cmd /k ^
  "cd /d C:\LiverSWEApp\backend && call venv\Scripts\activate && uvicorn main:app --host 127.0.0.1 --port %PORT%"

REM --- Start frontend ---
start "LiverSWE Frontend" cmd /k ^
  "cd /d C:\LiverSWEApp\frontend && npm run dev"
