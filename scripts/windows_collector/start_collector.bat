@echo off
setlocal
cd /d "%~dp0"

if not exist "collector.env" (
  echo [WARN] collector.env not found. Create it from collector.env.example first.
  echo Running without X-N8N-Secret enforcement if unset.
)

echo Starting RightFit Windows Outbox Collector on port 8787...
if not exist "data" mkdir data
python collector.py >> data\collector.log 2>&1
pause
