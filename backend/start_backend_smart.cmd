@echo off
setlocal enabledelayedexpansion
echo ===============================
echo Starting LiverSWEApp Backend...
echo ===============================

cd /d C:\LiverSWEApp\backend

REM 1) Activate venv
if not exist "venv\Scripts\activate.bat" (
  echo ERROR: venv not found at venv\Scripts\activate.bat
  echo Create it with: python -m venv venv && venv\Scripts\activate.bat && pip install -r requirements.txt
  pause
  exit /b 1
)
call venv\Scripts\activate.bat

REM 2) Try a short list of known-good ports first
set "CANDIDATES=8010 8020 8030 8040 55001 55011 55021"

for %%P in (%CANDIDATES%) do (
  powershell -NoProfile -Command ^
    "$c=Get-NetTCPConnection -State Listen -LocalPort %%P -ErrorAction SilentlyContinue; if(-not $c){exit 0}else{exit 1}"
  if !ERRORLEVEL! EQU 0 (
    set "PORT=%%P"
    goto :RUN
  )
)

REM 3) Pick a random free high port (avoid excluded ranges)
for /L %%I in (1,1,50) do (
  for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command ^
    "$base=Get-Random -Minimum 49152 -Maximum 65535; ^
     for($i=0;$i -lt 50;$i++){ $p=$base+$i; $inuse=Get-NetTCPConnection -State Listen -LocalPort $p -ErrorAction SilentlyContinue; ^
       if(-not $inuse){ Write-Output $p; break } }"`) do (
    set "PORT=%%P"
    if defined PORT goto :RUN
  )
)

echo ERROR: Could not find a free port.
pause
exit /b 1

:RUN
echo Using port %PORT%
echo Open: http://127.0.0.1:%PORT%/health
echo (Set this in frontend src\App.jsx:  const apiBase = "http://127.0.0.1:%PORT%";)
echo.
REM IMPORTANT: avoid --reload on Windows to prevent ghost processes
uvicorn main:app --host 127.0.0.1 --port %PORT%
