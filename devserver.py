"""Tiny standard-library web server for Divine Planet (replaces the old flask.py shim).

Named devserver.py so it can never shadow the real Flask package. Suitable for local use only.
"""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import local
from urllib.parse import parse_qs, urlsplit

_state = local()
MAX_BODY = 256 * 1024


class _Request:
    def get_json(self, force=False, silent=False):
        try:
            return self._get_json()
        except ValueError:
            if silent:
                return None
            raise

    def _get_json(self):
        raw = getattr(_state, "body", b"")
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise ValueError("Request body must contain valid JSON.")
        if not isinstance(data, dict):
            raise ValueError("Request body must be a JSON object.")
        return data

    @property
    def args(self) -> dict:
        return getattr(_state, "args", {})


request = _Request()


class Response:
    def __init__(self, body: bytes, status=200, content_type="application/json; charset=utf-8"):
        self.body, self.status, self.content_type = body, status, content_type


def jsonify(data=None, status=200, **kw):
    if data is None:
        data = kw
    return Response(json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8"), status)


def html(text: str, status=200):
    return Response(text.encode("utf-8"), status, "text/html; charset=utf-8")


class Blueprint:
    """Minimal Flask-style blueprint so the extra modules also work on this server."""
    def __init__(self, name, import_name=None, **kw):
        self.name, self.routes = name, []

    def route(self, path, methods=None, **kw):
        def deco(fn):
            for m in (methods or ["GET"]):
                self.routes.append((m.upper(), path, fn))
            return fn
        return deco


class App:
    def __init__(self):
        self.routes = {}

    def register_blueprint(self, bp):
        for m, path, fn in bp.routes:
            self.routes[(m, path)] = fn

    def get(self, path):
        return self._route(path, "GET")

    def post(self, path):
        return self._route(path, "POST")

    def _route(self, path, method):
        def deco(fn):
            self.routes[(method, path)] = fn
            return fn
        return deco

    def run(self, host="127.0.0.1", port=5000):
        app = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self._dispatch()

            def do_POST(self):
                self._dispatch()

            def do_HEAD(self):
                self._dispatch(head=True)

            def log_message(self, fmt, *args):
                print("[Divine Planet] " + (fmt % args))

            def _dispatch(self, head=False):
                parts = urlsplit(self.path)
                fn = app.routes.get((self.command, parts.path))
                if fn is None:
                    res = Response(b"Not Found", 404, "text/plain; charset=utf-8")
                else:
                    try:
                        n = int(self.headers.get("Content-Length", "0") or 0)
                        if n > MAX_BODY:
                            raise ValueError("Request too large.")
                        _state.body = self.rfile.read(n) if self.command == "POST" else b""
                        _state.args = {k: v[0] for k, v in parse_qs(parts.query).items()}
                        res = fn()
                        if isinstance(res, tuple):
                            res, _st = res[0], res[1]
                            res.status = _st
                    except Exception as exc:  # last-resort guard; routes handle their own errors
                        res = jsonify({"error": str(exc)}, 500)
                self.send_response(res.status)
                self.send_header("Content-Type", res.content_type)
                self.send_header("Content-Length", str(len(res.body)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not head:
                    self.wfile.write(res.body)

        print(f"\nDivine Planet is running at http://{host}:{port}\nPress Ctrl+C to stop.\n", flush=True)
        ThreadingHTTPServer((host, port), Handler).serve_forever()
