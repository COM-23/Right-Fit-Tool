/**
 * Learn Overseas - Right Fit AI Network Tunnel & LAN Supervisor
 * 
 * Provides unified Network Access across:
 * 1. Local Machine: http://localhost:8000
 * 2. Local Wi-Fi / LAN: http://<LAN_IP>:8000 (accessible on mobile/laptops on same Wi-Fi)
 * 3. Live Cloudflare Network: https://<tunnel>.trycloudflare.com (accessible globally over the internet)
 */

const { spawn, execSync } = require('child_process');
const http = require('http');
const https = require('https');
const fs = require('fs');
const path = require('path');
const os = require('os');

const PORT = process.env.PORT || 8000;
const STATUS_FILE = path.resolve(__dirname, '..', '.network-tunnel.json');
const ROOT_DIR = path.resolve(__dirname, '..');

let backendProcess = null;
let tunnelProcess = null;
let activeTunnelUrl = null;
let isShuttingDown = false;

// 1. Detect active LAN IP
function getLanIp() {
  try {
    const stdout = execSync('ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null', { encoding: 'utf8' }).trim();
    if (stdout && stdout.match(/^\d+\.\d+\.\d+\.\d+$/)) {
      return stdout;
    }
  } catch (e) {}

  const interfaces = os.networkInterfaces();
  for (const name of Object.keys(interfaces)) {
    for (const iface of interfaces[name]) {
      if (iface.family === 'IPv4' && !iface.internal) {
        return iface.address;
      }
    }
  }
  return '127.0.0.1';
}

// 2. Locate cloudflared binary
function findCloudflared() {
  const candidates = [
    '/opt/homebrew/bin/cloudflared',
    '/usr/local/bin/cloudflared',
    '/usr/bin/cloudflared',
    'cloudflared',
    'C:\\Program Files\\cloudflared\\cloudflared.exe',
    'C:\\ProgramData\\chocolatey\\bin\\cloudflared.exe'
  ];

  for (const bin of candidates) {
    try {
      execSync(`"${bin}" --version`, { stdio: 'ignore' });
      return bin;
    } catch (e) {}
  }
  return null;
}

// 3. Check if FastAPI backend is healthy on port 8000
function checkBackendHealth() {
  return new Promise((resolve) => {
    const req = http.get(`http://127.0.0.1:${PORT}/health`, (res) => {
      resolve(res.statusCode === 200);
    });
    req.on('error', () => resolve(false));
    req.setTimeout(1500, () => {
      req.destroy();
      resolve(false);
    });
  });
}

// 4. Start FastAPI backend on 0.0.0.0:8000
async function ensureBackendRunning() {
  const isHealthy = await checkBackendHealth();
  if (isHealthy) {
    console.log(`[Backend] FastAPI server is already active and healthy on port ${PORT}.`);
    return;
  }

  console.log(`[Backend] Starting FastAPI server on 0.0.0.0:${PORT}...`);
  const pythonBin = fs.existsSync(path.join(ROOT_DIR, 'backend', '.venv', 'bin', 'python'))
    ? path.join(ROOT_DIR, 'backend', '.venv', 'bin', 'python')
    : (fs.existsSync(path.join(ROOT_DIR, '.venv', 'bin', 'python'))
      ? path.join(ROOT_DIR, '.venv', 'bin', 'python')
      : 'python3');

  backendProcess = spawn(
    pythonBin,
    ['-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', String(PORT)],
    {
      cwd: ROOT_DIR,
      env: {
        ...process.env,
        PYTHONPATH: path.join(ROOT_DIR, 'backend')
      },
      stdio: 'inherit'
    }
  );

  backendProcess.on('exit', (code, signal) => {
    if (!isShuttingDown) {
      console.error(`[Backend] Process exited with code ${code} / signal ${signal}`);
    }
  });

  // Wait for health check
  for (let i = 0; i < 30; i++) {
    await new Promise((r) => setTimeout(r, 500));
    if (await checkBackendHealth()) {
      console.log(`[Backend] Server successfully started and responding on port ${PORT}.`);
      return;
    }
  }
  console.warn(`[Backend] Server took longer than expected to initialize. Continuing...`);
}

// 5. Launch Cloudflare Network Tunnel
function startTunnel() {
  const cloudflaredBin = findCloudflared();
  if (!cloudflaredBin) {
    console.error('[Tunnel] cloudflared binary not found. Install via: brew install cloudflared');
    printLanInfo();
    return;
  }

  console.log(`[Tunnel] Launching Cloudflare Tunnel for http://127.0.0.1:${PORT}...`);
  tunnelProcess = spawn(
    cloudflaredBin,
    ['tunnel', '--url', `http://127.0.0.1:${PORT}`],
    { stdio: ['ignore', 'pipe', 'pipe'] }
  );

  let bannerPrinted = false;

  const handleTunnelOutput = (data) => {
    const text = data.toString();
    const match = text.match(/https:\/\/[a-zA-Z0-9-]+\.trycloudflare\.com/);
    if (match && !bannerPrinted) {
      activeTunnelUrl = match[0];
      bannerPrinted = true;
      printLiveNetworkStatus(activeTunnelUrl);
      saveStatus(activeTunnelUrl);
    }
  };

  tunnelProcess.stdout.on('data', handleTunnelOutput);
  tunnelProcess.stderr.on('data', handleTunnelOutput);

  tunnelProcess.on('exit', (code, signal) => {
    if (!isShuttingDown) {
      console.warn(`[Tunnel] Tunnel process exited. Re-establishing in 5s...`);
      setTimeout(startTunnel, 5000);
    }
  });
}

function printLiveNetworkStatus(tunnelUrl) {
  const lanIp = getLanIp();
  console.log('\n================================================================');
  console.log('  LEARN OVERSEAS - RIGHT FIT AI (NETWORK PORTAL ACTIVE)');
  console.log('================================================================');
  console.log(`  1. Local Machine:    http://localhost:${PORT}`);
  console.log(`  2. Wi-Fi / Local IP: http://${lanIp}:${PORT}`);
  console.log(`     (Share with any mobile phone, tablet, or laptop on this Wi-Fi)`);
  if (tunnelUrl) {
    console.log(`  3. Live Cloud URL:   ${tunnelUrl}`);
    console.log(`     (Globally accessible over cellular / any internet connection)`);
  }
  console.log('================================================================\n');
}

function printLanInfo() {
  const lanIp = getLanIp();
  console.log('\n================================================================');
  console.log('  LEARN OVERSEAS - RIGHT FIT AI (LOCAL NETWORK ACTIVE)');
  console.log('================================================================');
  console.log(`  1. Local Machine:    http://localhost:${PORT}`);
  console.log(`  2. Wi-Fi / Local IP: http://${lanIp}:${PORT}`);
  console.log('================================================================\n');
}

function saveStatus(tunnelUrl) {
  try {
    const lanIp = getLanIp();
    const data = {
      status: 'online',
      local_url: `http://localhost:${PORT}`,
      lan_url: `http://${lanIp}:${PORT}`,
      cloud_tunnel_url: tunnelUrl,
      last_updated: new Date().toISOString()
    };
    fs.writeFileSync(STATUS_FILE, JSON.stringify(data, null, 2));
  } catch (e) {}
}

// 6. Graceful cleanup on shutdown
function cleanup() {
  if (isShuttingDown) return;
  isShuttingDown = true;
  console.log('\n[Shutdown] Terminating processes...');
  if (tunnelProcess) {
    try { tunnelProcess.kill('SIGTERM'); } catch (e) {}
  }
  if (backendProcess) {
    try { backendProcess.kill('SIGTERM'); } catch (e) {}
  }
  if (fs.existsSync(STATUS_FILE)) {
    try { fs.unlinkSync(STATUS_FILE); } catch (e) {}
  }
  process.exit(0);
}

process.on('SIGINT', cleanup);
process.on('SIGTERM', cleanup);
process.on('exit', cleanup);

// Main execution
(async () => {
  await ensureBackendRunning();
  startTunnel();
})();
