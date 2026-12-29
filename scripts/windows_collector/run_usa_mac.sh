#!/usr/bin/env bash
set -euo pipefail

# RightFit USA-only MacBook scraper launcher.
# Runs isolated inside scripts/windows_collector/data_usa/ so it never collides
# with Windows collector state. Fully resumable via worker_state.json.
# Keep MacBook lid OPEN and plugged in while running (caffeinate prevents idle sleep).
#
# Usage:
#   ./scripts/windows_collector/run_usa_mac.sh              # all pending USA cities + unis + uni-tuition
#   ./scripts/windows_collector/run_usa_mac.sh --limit 25   # test/chunk of 25 per mode
#   MODE=city-pbsa ./scripts/windows_collector/run_usa_mac.sh

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
export COLLECTOR_DATA_DIR="$SCRIPT_DIR/data_usa"
TARGETS_DIR="$COLLECTOR_DATA_DIR/targets"
CSV_OUT="$COLLECTOR_DATA_DIR/usa_manager_report.csv"
DB_PATH="$REPO_ROOT/rightfit.db"
MODE="${MODE:-usa-full}"
OLLAMA_URL="${OLLAMA_BASE_URL:-http://127.0.0.1:11434}"
COLLECTOR_URL="${RIGHTFIT_API_BASE:-http://127.0.0.1:8000}"

mkdir -p "$TARGETS_DIR"

echo "[USA-MAC] Exporting fresh USA-only targets from rightfit.db -> $TARGETS_DIR"
python3 - "$SCRIPT_DIR" "$DB_PATH" "$TARGETS_DIR" <<'PY'
import json
import sys
from pathlib import Path

script_dir, db_path, targets_dir = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
sys.path.insert(0, str(script_dir))
from pull_from_windows import _export_targets_from_db

snapshots = _export_targets_from_db(db_path)
for key in ("universities", "cities", "courses"):
    rows = [
        r for r in snapshots[key][key]
        if str(r.get("country") or "").strip().lower() == "united states"
    ]
    out_file = targets_dir / f"{key}.json"
    out_file.write_text(json.dumps({key: rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  {key}: {len(rows)} USA rows -> {out_file.name}")
PY

ARGS=(
    --country "United States"
    --mode "$MODE"
    --ollama-url "$OLLAMA_URL"
    --collector-url "$COLLECTOR_URL"
    --export-csv "$CSV_OUT"
)
if [ "${POST_TO_API:-0}" != "1" ]; then
    ARGS+=(--no-post)
fi

echo "[USA-MAC] Starting worker (mode=$MODE, csv=$CSV_OUT, post=${POST_TO_API:-0})"
echo "[USA-MAC] Logs: $COLLECTOR_DATA_DIR/worker.log"
echo "[USA-MAC] Resume state: $COLLECTOR_DATA_DIR/worker_state.json"

exec caffeinate -i python3 "$SCRIPT_DIR/windows_worker.py" "${ARGS[@]}" "$@"
