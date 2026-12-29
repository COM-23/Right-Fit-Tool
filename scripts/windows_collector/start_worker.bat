@echo off
setlocal
cd /d "%~dp0"

echo Starting RightFit Windows Overnight Worker (zero-n8n)...
echo Logs: data\worker.log
python windows_worker.py --mode all
pause
