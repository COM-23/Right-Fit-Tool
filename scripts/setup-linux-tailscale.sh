#!/bin/bash
# ==============================================================================
# Learn Overseas - Tailscale Setup & Ollama Binding for Linux Server
# Run this directly on the Linux server (192.168.0.66)
# ==============================================================================
set -e

echo "=== 1. Installing Tailscale on Linux Server ==="
curl -fsSL https://tailscale.com/install.sh | sh

echo ""
echo "=== 2. Authenticating Tailscale ==="
echo "Follow the link below in your browser to authenticate this device:"
sudo tailscale up

echo ""
echo "=== 3. Configuring Ollama to Listen Across Tailscale ==="
sudo mkdir -p /etc/systemd/system/ollama.service.d
cat << 'EOF' | sudo tee /etc/systemd/system/ollama.service.d/environment.conf
[Service]
Environment="OLLAMA_HOST=0.0.0.0:11434"
Environment="OLLAMA_ORIGINS=*"
EOF

sudo systemctl daemon-reload
sudo systemctl restart ollama

echo ""
echo "=== 4. Allowing Port 11434 on Firewall (if UFW active) ==="
if command -v ufw >/dev/null 2>&1; then
    sudo ufw allow in on tailscale0 to any port 11434 proto tcp || true
    sudo ufw allow 11434/tcp || true
fi

echo ""
echo "=============================================================================="
echo "  TAILSCALE INSTALLATION COMPLETE!"
echo "=============================================================================="
TAILSCALE_IP=$(tailscale ip -4)
echo "  Permanent Tailscale IP: ${TAILSCALE_IP}"
echo "  Ollama Endpoint:        http://${TAILSCALE_IP}:11434"
echo "=============================================================================="
