@echo off
echo ===============================
echo Starting LiverSWEApp Backend...
echo ===============================

cd /d C:\LiverSWEApp\backend

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Start Uvicorn on port 8010 (change if needed)
uvicorn main:app --host 127.0.0.1 --port 8010

pause
