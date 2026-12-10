#!/bin/bash
cd "$(dirname "$0")"

echo "================================================================"
echo "  LEARN OVERSEAS - RIGHT FIT AI (LINUX NETWORK SERVER)"
echo "================================================================"

LAN_IP=$(hostname -I 2>/dev/null | awk '{print $1}' || echo "127.0.0.1")

echo "Local URL:   http://localhost:8000"
echo "Network URL: http://${LAN_IP}:8000"
echo "================================================================"

PYTHON_BIN="backend/.venv/bin/python"
if [ ! -f "$PYTHON_BIN" ]; then
  PYTHON_BIN="python3"
fi

PYTHONPATH=backend $PYTHON_BIN -m uvicorn app.main:app --host 0.0.0.0 --port 8000
