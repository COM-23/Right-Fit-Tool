#!/bin/bash
# ==============================================================================
# Learn Overseas - Set Ollama Tailscale Endpoint in PP
# Usage: ./scripts/set-tailscale-endpoint.sh <TAILSCALE_IP>
# Example: ./scripts/set-tailscale-endpoint.sh 100.115.92.40
# ==============================================================================
set -e

IP="$1"
if [ -z "$IP" ]; then
    echo "Usage: $0 <TAILSCALE_IP>"
    exit 1
fi

ENDPOINT="http://${IP}:11434"
echo "Setting AI Host to Tailscale Endpoint: ${ENDPOINT}..."

cd "$(dirname "$0")/.."
./backend/.venv/bin/python -c "
import sys
sys.path.insert(0, 'backend')
from app.services.ollama_service import OllamaService
OllamaService.save_config('${ENDPOINT}', 'phi4:latest')
print('Successfully saved endpoint across system_settings.json and .env!')
"

echo "Done! The application is now bound permanently to the Linux server via Tailscale."
