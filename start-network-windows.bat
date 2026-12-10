@echo off
setlocal
cd /d "%~dp0"

echo ================================================================
echo   LEARN OVERSEAS - RIGHT FIT AI (WINDOWS NETWORK PORTAL)
echo ================================================================

for /f "tokens=4" %%a in ('route print ^| findstr 0.0.0.0 ^| findstr /v "Persistent"') do (
    set LAN_IP=%%a
    goto :found_ip
)
:found_ip

echo.
echo Access URLs:
echo   Local Browser: http://localhost:8000
echo   Wi-Fi Network: http://%LAN_IP%:8000
echo.
echo Open 'http://%LAN_IP%:8000' on your mobile or another PC on this Wi-Fi.
echo ================================================================
echo.

set PYTHONPATH=backend
if exist "backend\.venv\Scripts\python.exe" (
    start "" http://localhost:8000
    backend\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
) else (
    start "" http://localhost:8000
    python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
)

pause
