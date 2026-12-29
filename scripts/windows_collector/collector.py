#!/usr/bin/env python3
"""
RightFit Windows Outbox Collector (Store-and-Pull).

Zero external dependencies (Python 3 stdlib only).
Receives POST payloads from local n8n workflows using the exact same paths
as the Mac FastAPI server, stores them durably in append-only JSONL files,
and serves incremental pulls to your Mac over Tailscale.
"""

from __future__ import annotations

import hmac
import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Tuple
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.environ.get("COLLECTOR_DATA_DIR", BASE_DIR / "data"))
OUTBOX_DIR = DATA_DIR / "outbox"
TARGETS_DIR = DATA_DIR / "targets"

OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
TARGETS_DIR.mkdir(parents=True, exist_ok=True)

HOST = os.environ.get("COLLECTOR_HOST", "0.0.0.0")
PORT = int(os.environ.get("COLLECTOR_PORT", "8787"))
SECRET = (os.environ.get("RIGHTFIT_N8N_SECRET") or "").strip()

QUEUE_PATHS: Dict[str, str] = {
    "/api/v1/universities/n8n-ingest": "official_fees",
    "/api/v1/universities/n8n-accommodation-ingest": "university_accommodation",
    "/api/v1/settings/city-living-benchmarks/ingest": "city_pbsa",
}

VALID_QUEUES = frozenset(QUEUE_PATHS.values())
VALID_TARGETS = frozenset({"universities", "cities", "courses"})

_LOCK = threading.Lock()


def _load_env_file() -> None:
    """Load simple KEY=VALUE pairs from collector.env if present."""
    env_file = BASE_DIR / "collector.env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def _queue_file(queue_name: str) -> Path:
    return OUTBOX_DIR / f"{queue_name}.jsonl"


def _target_file(target_name: str) -> Path:
    return TARGETS_DIR / f"{target_name}.json"


def _count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open("r", encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip())


def _append_items(queue_name: str, items: List[Dict[str, Any]], source_path: str) -> int:
    if not items:
        return 0
    now_iso = datetime.now(timezone.utc).isoformat()
    qfile = _queue_file(queue_name)
    with _LOCK:
        with qfile.open("a", encoding="utf-8") as fh:
            for item in items:
                record = {
                    "received_at": now_iso,
                    "queue": queue_name,
                    "source_path": source_path,
                    "item": item,
                }
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
            fh.flush()
    return len(items)


def _read_slice(queue_name: str, offset: int, limit: int) -> Tuple[List[Dict[str, Any]], int, int]:
    qfile = _queue_file(queue_name)
    if not qfile.exists():
        return [], 0, 0
    records: List[Dict[str, Any]] = []
    total = 0
    with _LOCK:
        with qfile.open("r", encoding="utf-8") as fh:
            for raw in fh:
                line = raw.strip()
                if not line:
                    continue
                if total >= offset and len(records) < limit:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        records.append({"error": "corrupt_jsonl_line", "line_index": total})
                total += 1
    next_offset = offset + len(records)
    return records, next_offset, total


class CollectorHandler(BaseHTTPRequestHandler):
    server_version = "RightFitOutboxCollector/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{ts}] {self.address_string()} - {fmt % args}", flush=True)

    def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self) -> bool:
        expected = (os.environ.get("RIGHTFIT_N8N_SECRET") or SECRET).strip()
        if not expected:
            return True
        provided = (self.headers.get("X-N8N-Secret") or "").strip()
        return hmac.compare_digest(provided, expected)

    def _read_json_body(self) -> Any:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError:
            raise ValueError("Invalid Content-Length")
        if length <= 0:
            return {}
        if length > 50 * 1024 * 1024:
            raise ValueError("Payload exceeds 50 MB limit")
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        qs = parse_qs(parsed.query)

        if path == "/health":
            counts = {q: _count_lines(_queue_file(q)) for q in sorted(VALID_QUEUES)}
            targets = {t: _target_file(t).exists() for t in sorted(VALID_TARGETS)}
            self._send_json(
                200,
                {
                    "status": "ok",
                    "auth_enabled": bool((os.environ.get("RIGHTFIT_N8N_SECRET") or SECRET).strip()),
                    "queues": counts,
                    "targets_present": targets,
                    "time_utc": datetime.now(timezone.utc).isoformat(),
                },
            )
            return

        if not self._authorized():
            self._send_json(401, {"detail": "Invalid X-N8N-Secret header"})
            return

        if path == "/outbox/pull":
            queue = (qs.get("queue") or [""])[0].strip()
            if queue not in VALID_QUEUES:
                self._send_json(400, {"detail": f"Invalid queue. Choose one of: {sorted(VALID_QUEUES)}"})
                return
            try:
                offset = max(0, int((qs.get("offset") or ["0"])[0]))
                limit = max(1, min(1000, int((qs.get("limit") or ["200"])[0])))
            except ValueError:
                self._send_json(400, {"detail": "offset and limit must be integers"})
                return
            records, next_offset, total = _read_slice(queue, offset, limit)
            self._send_json(
                200,
                {
                    "queue": queue,
                    "offset": offset,
                    "next_offset": next_offset,
                    "total": total,
                    "has_more": next_offset < total,
                    "records": records,
                },
            )
            return

        if path == "/api/v1/universities/n8n-accommodation-batch":
            tfile = _target_file("universities")
            if not tfile.exists():
                self._send_json(200, {"universities": []})
                return
            try:
                limit = max(1, min(2000, int((qs.get("limit") or ["100"])[0])))
            except ValueError:
                limit = 100
            country = ((qs.get("country") or [""])[0]).strip().lower()
            data = json.loads(tfile.read_text(encoding="utf-8"))
            rows = data.get("universities", data if isinstance(data, list) else [])
            if country:
                rows = [r for r in rows if str(r.get("country") or "").strip().lower() == country]
            self._send_json(200, {"universities": rows[:limit]})
            return

        if path.startswith("/targets/"):
            tname = path.split("/", 2)[2].strip()
            if tname not in VALID_TARGETS:
                self._send_json(404, {"detail": f"Unknown target: {tname}"})
                return
            tfile = _target_file(tname)
            if not tfile.exists():
                self._send_json(404, {"detail": f"Target snapshot '{tname}' not uploaded yet"})
                return
            self._send_json(200, json.loads(tfile.read_text(encoding="utf-8")))
            return

        self._send_json(404, {"detail": f"Not found: {path}"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")

        if not self._authorized():
            self._send_json(401, {"detail": "Invalid X-N8N-Secret header"})
            return

        try:
            body = self._read_json_body()
        except Exception as exc:
            self._send_json(400, {"detail": f"Invalid JSON payload: {exc}"})
            return

        if path in QUEUE_PATHS:
            queue_name = QUEUE_PATHS[path]
            raw_items = body.get("items") if isinstance(body, dict) else body
            if isinstance(raw_items, dict):
                items = [raw_items]
            elif isinstance(raw_items, list):
                items = [x for x in raw_items if isinstance(x, dict)]
            else:
                self._send_json(400, {"detail": "Expected {'items': [...]} JSON payload"})
                return
            added = _append_items(queue_name, items, path)
            self._send_json(
                200,
                {
                    "status": "queued",
                    "queue": queue_name,
                    "accepted": added,
                    "total_in_queue": _count_lines(_queue_file(queue_name)),
                },
            )
            return

        if path.startswith("/targets/"):
            tname = path.split("/", 2)[2].strip()
            if tname not in VALID_TARGETS:
                self._send_json(400, {"detail": f"Invalid target. Choose one of: {sorted(VALID_TARGETS)}"})
                return
            tfile = _target_file(tname)
            with _LOCK:
                tmp = tfile.with_suffix(".json.tmp")
                tmp.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
                tmp.replace(tfile)
            self._send_json(200, {"status": "saved", "target": tname})
            return

        self._send_json(404, {"detail": f"Not found: {path}"})


class HighBacklogHTTPServer(ThreadingHTTPServer):
    request_queue_size = 128
    # On Windows, SO_REUSEADDR allows two processes to bind the same port silently.
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def main() -> None:
    _load_env_file()
    global SECRET, HOST, PORT
    HOST = os.environ.get("COLLECTOR_HOST", HOST)
    PORT = int(os.environ.get("COLLECTOR_PORT", str(PORT)))
    SECRET = (os.environ.get("RIGHTFIT_N8N_SECRET") or "").strip()

    server = HighBacklogHTTPServer((HOST, PORT), CollectorHandler)
    print(f"RightFit Outbox Collector listening on http://{HOST}:{PORT}", flush=True)
    print(f"Data directory: {DATA_DIR}", flush=True)
    print(f"X-N8N-Secret enforced: {bool(SECRET)}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down collector.", flush=True)
        server.server_close()


if __name__ == "__main__":
    main()
