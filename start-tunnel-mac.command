#!/bin/bash
cd "$(dirname "$0")"

echo "================================================================"
echo "  LEARN OVERSEAS - RIGHT FIT AI (GLOBAL CLOUD NETWORK TUNNEL)"
echo "================================================================"
echo "Starting FastAPI Server + Cloudflare Global Tunnel..."
echo ""

node scripts/network-tunnel.js
