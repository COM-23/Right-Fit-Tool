#!/bin/bash
cd "$(dirname "$0")"

echo "================================================================"
echo "  LEARN OVERSEAS - RIGHT FIT AI (LOCAL WI-FI NETWORK PORTAL)"
echo "================================================================"

# 1. Detect LAN IP
LAN_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "127.0.0.1")

echo "Current Directory: $(pwd)"
echo ""
echo "Access URLs:"
echo "  Local Browser: http://localhost:8000"
echo "  Wi-Fi Network: http://${LAN_IP}:8000"
echo ""
echo "Open 'http://${LAN_IP}:8000' on your mobile phone or any laptop"
echo "connected to the same Wi-Fi network."
echo "================================================================"
echo ""

# Open local browser after 1.5 seconds in background
(sleep 2 && open "http://localhost:8000") &

# Start Uvicorn bound to 0.0.0.0 (all network interfaces)
PYTHONPATH=backend backend/.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
