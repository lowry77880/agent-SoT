"""Zero-dependency networked MCP transport: Streamable-HTTP-style JSON-RPC + SSE push (stdlib only).

    python3 sot.py [--root <dir>] mcp --http 127.0.0.1:8765 [--token <secret> | SOT_MCP_TOKEN] [--read-only]

Endpoints
- POST   /mcp          JSON-RPC 2.0 request, notification or batch -> application/json response.
                       'initialize' returns an Mcp-Session-Id header; send it back on later requests.
- GET    /mcp/events   text/event-stream of notifications/resources/updated for the session's
                       subscriptions (session via Mcp-Session-Id header or ?session=). Pushes both
                       in-process writes and writes by any other process (shared file watcher).
- DELETE /mcp          end the session.
- GET    /health       {ok, version, head_event, log_head, sessions, read_only, auth}.
Security: binds loopback by default; non-loopback binds require a bearer token. With a token every
endpoint requires 'Authorization: Bearer <token>' (SSE also accepts ?token=). --read-only rejects
mutating tools (and simulate commit / recompute without dry_run / any output-path argument).
"""
import hmac
import ipaddress
import json
import queue
import secrets
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .core import SotError, cached_state, manifest, state_head
from .mcp_server import _err, _snapshot_tracker, check_external_updates, handle_mcp_message_with_notifications

__all__ = ["READ_ONLY_TOOLS", "make_http_server", "serve_http", "parse_http_addr"]

READ_ONLY_TOOLS = frozenset({"discover", "delta", "read", "query", "compare", "view", "validate", "check-stale",
                             "export-delta", "lineage", "schema", "simulate", "recompute"})
_PATH_ARGS = ("out", "output", "path", "dest", "dest_dir")


def parse_http_addr(addr):
    host, _, port = str(addr).rpartition(":")
    if not host or not port.isdigit():
        raise SotError(f"mcp --http expects HOST:PORT, got '{addr}'")
    return host.strip("[]"), int(port)


def _is_loopback(host):
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def read_only_violation(msg):
    """Return an error string if this JSON-RPC message would mutate the store, else None."""
    if not isinstance(msg, dict) or msg.get("method") != "tools/call":
        return None
    p = msg.get("params") or {}
    name, a = p.get("name"), p.get("arguments") or {}
    if name not in READ_ONLY_TOOLS:
        return f"read-only server: tool '{name}' mutates the store"
    if name == "simulate" and (a.get("commit") or (isinstance(a.get("patch"), dict) and a["patch"].get("commit"))):
        return "read-only server: simulate commit is not allowed"
    if name == "recompute" and not a.get("dry_run"):
        return "read-only server: recompute requires dry_run=true"
    if any(a.get(k) for k in _PATH_ARGS):
        return "read-only server: output-path arguments are not allowed"
    return None


class _Session:
    def __init__(self):
        self.subscriptions = set()
        self.tracker = None
        self.listeners = []  # queue.Queue per open SSE stream


class _Hub:
    def __init__(self, token, read_only, poll_interval):
        self.token, self.read_only, self.poll_interval = token, read_only, poll_interval
        self.sessions = {}
        self.lock = threading.RLock()
        self.stop = threading.Event()

    def watch(self):
        while not self.stop.wait(self.poll_interval):
            with self.lock:
                for s in self.sessions.values():
                    if not s.subscriptions or not s.listeners:
                        continue
                    for n in check_external_updates(set(s.subscriptions), s.tracker):
                        for q in list(s.listeners):
                            q.put(n)


def make_http_server(host="127.0.0.1", port=0, token=None, read_only=False, poll_interval=0.2):
    """Build (but do not start) the HTTP MCP server; caller runs serve_forever(). server.hub holds sessions."""
    if not _is_loopback(host) and not token:
        raise SotError("mcp --http: binding a non-loopback address requires --token (or SOT_MCP_TOKEN)")
    hub = _Hub(token, bool(read_only), poll_interval)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "house-sot-mcp"

        def log_message(self, *args):
            pass

        def _send(self, code, obj=None, headers=None):
            body = b"" if obj is None else json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            if obj is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _qs(self):
            return urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)

        def _authorized(self):
            if not hub.token:
                origin = self.headers.get("Origin")
                if origin and not _is_loopback(urllib.parse.urlparse(origin).hostname or ""):
                    return False  # DNS-rebinding guard for unauthenticated loopback servers
                return True
            auth = self.headers.get("Authorization", "")
            given = auth[7:] if auth.startswith("Bearer ") else (self._qs().get("token") or [""])[0]
            return hmac.compare_digest(given.encode(), hub.token.encode())

        def _session(self, create=False):
            sid = self.headers.get("Mcp-Session-Id") or (self._qs().get("session") or [None])[0]
            with hub.lock:
                if sid and sid in hub.sessions:
                    return sid, hub.sessions[sid]
                if create:
                    sid = secrets.token_hex(16)
                    s = _Session()
                    s.tracker = _snapshot_tracker()
                    hub.sessions[sid] = s
                    return sid, s
            return None, None

        def do_GET(self):
            route = urllib.parse.urlparse(self.path).path
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
            if route == "/health":
                he, lh = state_head(cached_state())[:2]
                return self._send(200, {"ok": True, "version": manifest().get("version"), "head_event": he, "log_head": lh,
                                        "sessions": len(hub.sessions), "read_only": hub.read_only, "auth": bool(hub.token)})
            if route != "/mcp/events":
                return self._send(404, {"error": "not found"})
            sid, s = self._session()
            if s is None:
                return self._send(404, {"error": "unknown or missing session; call initialize first"})
            q = queue.Queue()
            with hub.lock:
                s.listeners.append(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                self.wfile.write(b": connected\n\n")
                self.wfile.flush()
                while not hub.stop.is_set():
                    try:
                        n = q.get(timeout=15)
                        data = "event: message\ndata: " + json.dumps(n, ensure_ascii=False) + "\n\n"
                    except queue.Empty:
                        data = ": keepalive\n\n"
                    self.wfile.write(data.encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                with hub.lock:
                    if q in s.listeners:
                        s.listeners.remove(q)

        def do_DELETE(self):
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
            sid, s = self._session()
            if s is None:
                return self._send(404, {"error": "unknown session"})
            with hub.lock:
                hub.sessions.pop(sid, None)
            return self._send(204)

        def do_POST(self):
            if urllib.parse.urlparse(self.path).path != "/mcp":
                return self._send(404, {"error": "not found"})
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
                payload = json.loads(self.rfile.read(n).decode("utf-8")) if n else None
            except (ValueError, UnicodeDecodeError) as e:
                return self._send(400, _err(None, -32700, f"Parse error: {e}"))
            batch = isinstance(payload, list)
            msgs = payload if batch else [payload]
            is_init = any(isinstance(m, dict) and m.get("method") == "initialize" for m in msgs)
            sid, s = self._session(create=is_init)
            if s is None:
                return self._send(400, _err(None, -32000, "missing or unknown Mcp-Session-Id; call initialize first"))
            out = []
            for m in msgs:
                viol = read_only_violation(m) if hub.read_only else None
                if viol:
                    out.append(_err(m.get("id"), -32001, viol))
                    continue
                with hub.lock:
                    resp, notifs = handle_mcp_message_with_notifications(m, subscriptions=s.subscriptions)
                    # Fan out to every session (writers and other agents) and resync trackers so the watcher
                    # does not re-announce this change.
                    if notifs or (isinstance(m, dict) and m.get("method") == "tools/call"):
                        for other in hub.sessions.values():
                            for x in check_external_updates(set(other.subscriptions), other.tracker) if other is not s else notifs:
                                for q in list(other.listeners):
                                    q.put(x)
                        s.tracker = _snapshot_tracker()
                if resp is not None:
                    out.append(resp)
            headers = {"Mcp-Session-Id": sid}
            if not out:
                return self._send(202, None, headers)
            return self._send(200, out if batch else out[0], headers)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    srv.hub = hub
    threading.Thread(target=hub.watch, name="sot-mcp-http-watcher", daemon=True).start()
    return srv


def serve_http(addr, token=None, read_only=False, poll_interval=0.2):
    host, port = parse_http_addr(addr)
    srv = make_http_server(host, port, token=token, read_only=read_only, poll_interval=poll_interval)
    import sys
    bound = srv.server_address
    print(json.dumps({"mcp_http": f"http://{bound[0]}:{bound[1]}/mcp", "events": "/mcp/events",
                      "read_only": bool(read_only), "auth": bool(token), "root": core.ROOT}), file=sys.stderr, flush=True)
    try:
        srv.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        srv.hub.stop.set()
        srv.server_close()
    return 0
