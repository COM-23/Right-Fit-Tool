# Windows Store-and-Pull Collector Setup

Your Mac sleeps after 6 PM. This setup lets the Windows server run n8n 24/7, save scraped items into local JSONL outbox files, and lets your Mac pull and validate them whenever it wakes up — without touching `rightfit.db`.

## 1. Install Prerequisites on the Windows Server (PowerShell)

Check if Node.js and Python 3 are already installed:
```powershell
node -v
python --version
tailscale ip -4
```

If `node` or `python` is missing, install both in one step via `winget`:
```powershell
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
```
Close and reopen PowerShell after installing, then verify `node -v` and `python --version`.

Allow port `8787` through Windows Firewall (Tailscale interface / private network):
```powershell
New-NetFirewallRule -DisplayName "RightFit Outbox Collector 8787" -Direction Inbound -Protocol TCP -LocalPort 8787 -Action Allow -Profile Any
```
Note the Windows Tailscale IP printed by `tailscale ip -4` (for example `100.x.y.z`).

## 2. Generate One Shared Secret

On your Mac (or Windows PowerShell):
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(24))"
```
Put that exact same string in:
1. Mac RightFit Settings -> n8n -> `Auth Secret` (and click Save)
2. Windows `collector.env` (`RIGHTFIT_N8N_SECRET=...`)
3. Windows n8n environment variable `RIGHTFIT_N8N_SECRET`

## 3. Start the Outbox Collector on Windows

Copy this `windows_collector/` folder to Windows (for example `C:\rightfit-collector\`), copy `collector.env.example` to `collector.env`, fill in `RIGHTFIT_N8N_SECRET`, and double-click `start_collector.bat` (or run `python collector.py`).

Verify from Windows:
```powershell
curl http://127.0.0.1:8787/health
```
Verify from your Mac over Tailscale:
```bash
curl http://<WINDOWS_TAILSCALE_IP>:8787/health
```

## 4. Install & Start n8n on Windows

In PowerShell on Windows:
```powershell
npm install -g n8n
$env:OLLAMA_BASE_URL="http://100.108.167.89:11434"
$env:RIGHTFIT_API_BASE="http://127.0.0.1:8787"
$env:RIGHTFIT_N8N_SECRET="YOUR_SHARED_SECRET"
n8n start
```
Then open `http://localhost:5678` on Windows and import the 3 workflows from `n8n/`:
- `rightfit-official-fees-workflow.json`
- `rightfit-accommodation-fees-workflow.json`
- `rightfit-city-pbsa-workflow.json`

Verify Windows can reach the Linux Ollama server over Tailscale:
```powershell
curl http://100.108.167.89:11434/api/tags
```

## 5. Pull Updates From Windows to Your Mac

Keep your Mac backend running (`http://127.0.0.1:8000`). Push target snapshots once (and whenever your university catalog changes), then pull whenever you wake your Mac:
```bash
python3 scripts/windows_collector/pull_from_windows.py \
  --windows-url http://<WINDOWS_TAILSCALE_IP>:8787 \
  --secret "YOUR_SHARED_SECRET" \
  --push-targets
```
Add `--dry-run` first if you want to preview without writing to the Mac staging queue. Cursor state is saved at `~/.rightfit_windows_pull_state.json`, so re-running only pulls new items.
