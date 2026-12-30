#!/usr/bin/env python3
"""
In-house zero-dependency Bearer-auth reverse proxy for Ollama on Linux (loai).
Listens on 127.0.0.1:11435 and forwards ONLY allowlisted Ollama endpoints to 127.0.0.1:11434.
Designed to sit behind Tailscale Funnel (`tailscale funnel --bg 11435`).

Uses Python 3 standard library only — zero third-party packages.
"""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
import argparse
import hmac
import http.client
import json
import os
import sys
import time
from typing import Dict, Optional, Set, Tuple

# Strict allowlist: blocks /api/pull, /api/delete, /api/create, /api/push, /api/copy
ALLOWED_ROUTES: Set[Tuple[str, str]] = {
    ("GET", "/api/tags"),
    ("POST", "/api/generate"),
    ("POST", "/api/chat"),
}

HOP_BY_HOP_HEADERS: Set[str] = {
    "connection",
    "keep-alive",
    "proxy-authenticate",
    "proxy-authorization",
    "te",
    "trailers",
    "transfer-encoding",
    "upgrade",
    "host",
    "authorization",
}

MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB
MIN_SECRET_LEN = 24


def load_env_file(path: str) -> None:
    if not path or not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as fh:
        for raw_line in fh:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = val


class OllamaAuthProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    # Populated before server starts
    expected_token: str = ""
    upstream_host: str = "127.0.0.1"
    upstream_port: int = 11434
    upstream_timeout: float = 180.0

    def log_message(self, fmt: str, *args) -> None:
        # Suppress default noisy request logging; emit compact structured log lines instead.
        return

    def _emit_log(self, method: str, path: str, status: int, latency_ms: int) -> None:
        # Never log Authorization headers, tokens, or prompt payloads.
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        client_ip = self.client_address[0] if self.client_address else "-"
        print(
            f"{ts} client={client_ip} method={method} path={path} status={status} latency_ms={latency_ms}",
            flush=True,
        )

    def _send_json(self, status: int, payload: Dict[str, str], started: float, path: str) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
        self._emit_log(self.command, path, status, int((time.perf_counter() - started) * 1000))

    def _is_authorized(self) -> bool:
        auth_header = (self.headers.get("Authorization") or "").strip()
        if not auth_header.startswith("Bearer "):
            return False
        provided = auth_header[7:].strip()
        if not provided:
            return False
        return hmac.compare_digest(provided, self.expected_token)

    def _handle_proxy(self) -> None:
        started = time.perf_counter()
        path = urlsplit(self.path).path

        if not self._is_authorized():
            self._send_json(401, {"error": "Unauthorized"}, started, path)
            return

        if (self.command, path) not in ALLOWED_ROUTES:
            self._send_json(403, {"error": "Endpoint not allowed"}, started, path)
            return

        body: Optional[bytes] = None
        if self.command == "POST":
            raw_len = self.headers.get("Content-Length")
            if raw_len is None:
                self._send_json(411, {"error": "Content-Length required"}, started, path)
                return
            try:
                content_length = int(raw_len)
            except ValueError:
                self._send_json(400, {"error": "Invalid Content-Length"}, started, path)
                return
            if content_length < 0 or content_length > MAX_BODY_BYTES:
                self._send_json(413, {"error": "Request body too large"}, started, path)
                return
            body = self.rfile.read(content_length) if content_length > 0 else b""

        fwd_headers: Dict[str, str] = {}
        for k, v in self.headers.items():
            if k.lower() in HOP_BY_HOP_HEADERS:
                continue
            fwd_headers[k] = v
        if body is not None:
            fwd_headers["Content-Length"] = str(len(body))
        fwd_headers["Connection"] = "close"

        conn: Optional[http.client.HTTPConnection] = None
        try:
            conn = http.client.HTTPConnection(
                self.upstream_host,
                self.upstream_port,
                timeout=self.upstream_timeout,
            )
            conn.request(self.command, path, body=body, headers=fwd_headers)
            resp = conn.getresponse()

            resp_body = resp.read()
            self.send_response(resp.status, resp.reason)
            for k, v in resp.getheaders():
                kl = k.lower()
                if kl in HOP_BY_HOP_HEADERS or kl == "content-length":
                    continue
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(resp_body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(resp_body)
            self._emit_log(self.command, path, resp.status, int((time.perf_counter() - started) * 1000))
        except TimeoutError:
            self._send_json(504, {"error": "Upstream Ollama timeout"}, started, path)
        except OSError:
            self._send_json(502, {"error": "Upstream Ollama unreachable"}, started, path)
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def do_GET(self) -> None:
        self._handle_proxy()

    def do_POST(self) -> None:
        self._handle_proxy()

    def do_PUT(self) -> None:
        self._send_json(403, {"error": "Method not allowed"}, time.perf_counter(), urlsplit(self.path).path)

    def do_DELETE(self) -> None:
        self._send_json(403, {"error": "Method not allowed"}, time.perf_counter(), urlsplit(self.path).path)

    def do_PATCH(self) -> None:
        self._send_json(403, {"error": "Method not allowed"}, time.perf_counter(), urlsplit(self.path).path)


def main() -> int:
    parser = argparse.ArgumentParser(description="In-house Bearer-auth proxy for Ollama.")
    parser.add_argument("--env-file", default=os.environ.get("PROXY_ENV_FILE", ""), help="Optional env file path")
    parser.add_argument("--host", default=None, help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=None, help="Bind port (default 11435)")
    parser.add_argument("--upstream-host", default=None, help="Ollama host (default 127.0.0.1)")
    parser.add_argument("--upstream-port", type=int, default=None, help="Ollama port (default 11434)")
    parser.add_argument("--timeout", type=float, default=None, help="Upstream timeout seconds (default 180)")
    args = parser.parse_args()

    if args.env_file:
        load_env_file(args.env_file)

    token = (os.environ.get("OLLAMA_API_KEY") or "").strip()
    if len(token) < MIN_SECRET_LEN:
        print(
            f"ERROR: OLLAMA_API_KEY is required and must be at least {MIN_SECRET_LEN} characters long.",
            file=sys.stderr,
        )
        return 1

    bind_host = args.host or os.environ.get("PROXY_HOST", "127.0.0.1")
    bind_port = args.port or int(os.environ.get("PROXY_PORT", "11435"))
    upstream_host = args.upstream_host or os.environ.get("OLLAMA_UPSTREAM_HOST", "127.0.0.1")
    upstream_port = args.upstream_port or int(os.environ.get("OLLAMA_UPSTREAM_PORT", "11434"))
    upstream_timeout = args.timeout or float(os.environ.get("PROXY_TIMEOUT", "180"))

    if bind_host not in ("127.0.0.1", "localhost", "::1"):
        print(
            f"WARNING: Binding to {bind_host} instead of 127.0.0.1. Tailscale Funnel only needs loopback.",
            file=sys.stderr,
        )

    OllamaAuthProxyHandler.expected_token = token
    OllamaAuthProxyHandler.upstream_host = upstream_host
    OllamaAuthProxyHandler.upstream_port = upstream_port
    OllamaAuthProxyHandler.upstream_timeout = upstream_timeout

    server = ThreadingHTTPServer((bind_host, bind_port), OllamaAuthProxyHandler)
    print(
        f"Ollama Auth Proxy listening on http://{bind_host}:{bind_port} -> "
        f"http://{upstream_host}:{upstream_port} (allowlist={len(ALLOWED_ROUTES)} routes, timeout={upstream_timeout:.0f}s)",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down Ollama Auth Proxy.", flush=True)
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
