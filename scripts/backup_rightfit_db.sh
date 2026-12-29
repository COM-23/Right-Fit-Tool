#!/usr/bin/env bash
set -euo pipefail

# Online SQLite backup + system_settings.json snapshot with 14-day retention.
# Safe to run while uvicorn is live (uses SQLite .backup API).

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${BACKUP_DIR:-$REPO_ROOT/backups}"
DB_PATH="${DB_PATH:-$REPO_ROOT/rightfit.db}"
SETTINGS_PATH="${SETTINGS_PATH:-$REPO_ROOT/backend/app/data/system_settings.json}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$BACKUP_DIR"

if [[ -f "$DB_PATH" ]]; then
  python3 -c '
import sqlite3, sys
src, dst = sys.argv[1], sys.argv[2]
with sqlite3.connect(src) as s_conn, sqlite3.connect(dst) as d_conn:
    s_conn.backup(d_conn)
' "$DB_PATH" "$BACKUP_DIR/rightfit_$TS.db"
  echo "[OK] DB backup written: $BACKUP_DIR/rightfit_$TS.db"
else
  echo "[WARN] DB not found at $DB_PATH" >&2
fi

if [[ -f "$SETTINGS_PATH" ]]; then
  cp "$SETTINGS_PATH" "$BACKUP_DIR/system_settings_$TS.json"
  echo "[OK] Settings backup written: $BACKUP_DIR/system_settings_$TS.json"
fi

# Retain last 14 days
find "$BACKUP_DIR" -type f \( -name 'rightfit_*.db' -o -name 'system_settings_*.json' \) -mtime +14 -delete
echo "[OK] Pruned backups older than 14 days in $BACKUP_DIR"
