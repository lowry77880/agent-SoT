"""Zero-dependency networked MCP transport: Streamable-HTTP-style JSON-RPC + SSE push (stdlib only).

    python3 sot.py [--root <dir>] mcp --http 127.0.0.1:8765 [--token <secret> | SOT_MCP_TOKEN] [--read-only]

Endpoints
- POST   /mcp          JSON-RPC 2.0 request, notification or batch -> application/json response.
                       'initialize' returns an Mcp-Session-Id header; send it back on later requests.
- POST   /mcp/events/ticket  issue a short-lived (60 s), single-use, session-scoped SSE ticket for clients
                             (such as browser EventSource) that cannot set custom headers. Requires Bearer auth.
- GET    /mcp/events   text/event-stream of notifications/resources/updated for the session's
                       subscriptions (auth via 'Authorization: Bearer <token>' header or single-use ?ticket=).
                       Pushes both in-process writes and writes by any other process (shared file watcher).
- DELETE /mcp          end the session.
- GET    /health       {ok, version, head_event, log_head, sessions, read_only, auth, limits, expired_sessions}.
Reliability: every SSE event carries 'id: <n>' (per-session counter). Reconnect with 'Last-Event-ID: <n>'
(or ?last_event_id=<n>) to replay buffered events (last 256 per session); if the gap is older than the
buffer an 'event: replay_gap' frame tells the client to re-read its resources. Sessions with no open SSE
stream expire after --session-ttl seconds idle (default 1800). Request bodies above --max-body bytes
(default 1 MiB) are rejected with 413 before being read.
Security: binds loopback by default; non-loopback binds require a bearer token. With a token every
endpoint requires 'Authorization: Bearer <token>' (except GET /mcp/events which also accepts a single-use
?ticket= from POST /mcp/events/ticket). Query parameter ?token= is always rejected. --read-only rejects
mutating tools (and simulate commit / recompute without dry_run / any output-path argument).
"""
import contextlib
import hmac
import ipaddress
import json
import os
import queue
import secrets
import threading
import time
import urllib.parse
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import core
from .core import SotError, cached_state, manifest, state_head
from .mcp_server import _err, _snapshot_tracker, check_external_updates, handle_mcp_message_with_notifications

__all__ = ["READ_ONLY_TOOLS", "make_http_server", "serve_http", "parse_http_addr"]

READ_ONLY_TOOLS = frozenset({"discover", "delta", "read", "query", "compare", "view", "validate", "check-stale", "governed_resolve", "governed_display_item", "governed_show_issued",
                             "export-delta", "lineage", "schema", "simulate", "recompute", "propose"})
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
    if name in ("recompute", "propose") and not a.get("dry_run"):
        return f"read-only server: {name} requires dry_run=true"
    if any(a.get(k) for k in _PATH_ARGS):
        return "read-only server: output-path arguments are not allowed"
    return None


REPLAY_BUFFER = 256
DEFAULT_SESSION_TTL = 1800.0
DEFAULT_MAX_BODY = 1 << 20
DEFAULT_TICKET_TTL = 60.0


_PURE_READ_TOOLS = frozenset({
    "discover", "delta", "read", "query", "compare", "validate",
    "check-stale", "lineage", "schema", "export-delta", "export-bundle",
})


def _is_mutating_mcp_call(msg):
    """Return True if this JSON-RPC message may mutate store state or leases."""
    if not isinstance(msg, dict) or msg.get("method") != "tools/call":
        return False
    p = msg.get("params") or {}
    name, a = p.get("name"), p.get("arguments") or {}
    if name in _PURE_READ_TOOLS:
        return False
    if name == "view":
        return bool(a.get("write", False))
    if name == "simulate":
        return bool(a.get("commit") or (isinstance(a.get("patch"), dict) and a["patch"].get("commit")))
    if name in ("propose", "recompute", "bind-calc", "import-delta"):
        return not bool(a.get("dry_run", False))
    if name == "lease":
        return not bool(a.get("list", False))
    if name == "checkpoint":
        return not (bool(a.get("verify", False)) and not bool(a.get("rotate", False)))
    if name == "import-bundle":
        return not bool(a.get("verify_only", False))
    return True


class _RWLock:
    """Writer-preferring reader-writer lock: concurrent readers, exclusive mutators."""

    def __init__(self):
        self._cond = threading.Condition(threading.Lock())
        self._readers = 0
        self._writer = False
        self._waiting_writers = 0

    @contextlib.contextmanager
    def read_lock(self):
        with self._cond:
            while self._writer:
                self._cond.wait()
            self._readers += 1
        try:
            yield
        finally:
            with self._cond:
                self._readers -= 1
                if self._readers == 0:
                    self._cond.notify_all()

    @contextlib.contextmanager
    def write_lock(self):
        with self._cond:
            self._waiting_writers += 1
            try:
                while self._writer or self._readers > 0:
                    self._cond.wait()
                self._writer = True
            finally:
                self._waiting_writers -= 1
        try:
            yield
        finally:
            with self._cond:
                self._writer = False
                self._cond.notify_all()


class _Session:
    def __init__(self):
        self.subscriptions = set()
        self.tracker = None
        self.listeners = []  # queue.Queue per open SSE stream
        self.next_id = 0
        self.buffer = deque(maxlen=REPLAY_BUFFER)  # (event_id, notification) for Last-Event-ID replay
        self.last_seen = time.monotonic()
        self.stream_connected_once = False
        self.last_delivered_id = 0

    def emit(self, n):
        """Number, buffer and push one notification to every open stream (caller holds hub.lock)."""
        self.next_id += 1
        self.buffer.append((self.next_id, n))
        for q in list(self.listeners):
            q.put((self.next_id, n))

    def replay_after(self, last_id):
        """Return (frames, gap) for events with id > last_id; gap is set when some were already evicted."""
        frames = [(i, n) for i, n in self.buffer if i > last_id]
        oldest = self.buffer[0][0] if self.buffer else self.next_id + 1
        gap = {"last_event_id": last_id, "oldest_available": oldest} if last_id + 1 < oldest and last_id < self.next_id else None
        return frames, gap


class _Hub:
    def __init__(self, token, read_only, poll_interval, session_ttl=DEFAULT_SESSION_TTL, max_body=DEFAULT_MAX_BODY,
                 ticket_ttl=DEFAULT_TICKET_TTL):
        self.token, self.read_only, self.poll_interval = token, read_only, poll_interval
        self.session_ttl, self.max_body = float(session_ttl), int(max_body)
        self.ticket_ttl = float(ticket_ttl)
        self.keepalive = 15.0  # SSE keepalive interval; also bounds how fast a dropped stream is noticed
        self.expired = 0
        self.sessions = {}
        self.tickets = {}  # ticket_str -> (sid, expires_at_monotonic)
        self.lock = threading.RLock()  # short-lived metadata lock (sessions, tickets, buffers, listeners, subscriptions)
        self.rwlock = _RWLock()  # store concurrency lock (shared readers, exclusive mutators)
        self.stop = threading.Event()

    def _prune_tickets_locked(self, now):
        dead_t = [t for t, (sid, exp) in self.tickets.items() if exp < now or sid not in self.sessions]
        for t in dead_t:
            del self.tickets[t]

    def issue_ticket(self, sid, now=None):
        """Issue a short-lived, single-use SSE ticket bound to sid."""
        now = time.monotonic() if now is None else now
        with self.lock:
            self._prune_tickets_locked(now)
            t = secrets.token_urlsafe(32)
            self.tickets[t] = (sid, now + self.ticket_ttl)
            return t, self.ticket_ttl

    def consume_ticket(self, ticket, now=None):
        """Atomically consume a single-use SSE ticket; returns bound sid or None."""
        now = time.monotonic() if now is None else now
        with self.lock:
            self._prune_tickets_locked(now)
            entry = self.tickets.pop(ticket, None)
            if entry is None:
                return None
            sid, exp = entry
            if exp < now or sid not in self.sessions:
                return None
            return sid

    def expire_idle(self, now=None):
        """Drop sessions with no open SSE stream idle longer than session_ttl; returns the count dropped."""
        now = time.monotonic() if now is None else now
        with self.lock:
            dead = [sid for sid, s in self.sessions.items() if not s.listeners and now - s.last_seen > self.session_ttl]
            for sid in dead:
                del self.sessions[sid]
            self._prune_tickets_locked(now)
            self.expired += len(dead)
        return len(dead)

    def watch(self):
        while not self.stop.wait(self.poll_interval):
            self.expire_idle()
            with self.rwlock.read_lock():
                with self.lock:
                    for s in self.sessions.values():
                        if not s.subscriptions or not s.listeners:
                            continue
                        for n in check_external_updates(set(s.subscriptions), s.tracker):
                            s.emit(n)



def load_principals(principals_file):
    """Load server-side token -> {actor, role} principal map from JSON file (fail-closed)."""
    if not principals_file:
        return {}
    if not os.path.isfile(principals_file):
        raise SotError(f"mcp --http: --principals-file '{principals_file}' does not exist (fail-closed)")
    try:
        with open(principals_file, encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, ValueError) as exc:
        raise SotError(f"mcp --http: failed to parse --principals-file '{principals_file}': {exc}")
    out = {}
    if isinstance(raw, dict) and isinstance(raw.get("tokens"), dict):
        src = raw["tokens"]
    elif isinstance(raw, dict):
        src = raw
    elif isinstance(raw, list):
        src = {item["token"]: item for item in raw if isinstance(item, dict) and item.get("token")}
    else:
        raise SotError("mcp --http: --principals-file must be a JSON object or list")
    for tok, info in src.items():
        if not isinstance(tok, str) or not tok.strip() or not isinstance(info, dict):
            raise SotError("mcp --http: invalid principal entry in --principals-file")
        role = info.get("role")
        roles_raw = info.get("roles")
        roles_list = []
        if isinstance(roles_raw, list):
            roles_list = [str(r).strip() for r in roles_raw if isinstance(r, str) and r.strip()]
        if isinstance(role, str) and role.strip() and role.strip() not in roles_list:
            roles_list.insert(0, role.strip())
        actor = info.get("actor")
        if not roles_list or not isinstance(actor, str) or not actor.strip():
            raise SotError(f"mcp --http: principal entry must include non-empty 'actor' and 'role' (or 'roles')")
        ptype = str(info.get("principal_type") or "agent").strip().lower()
        if ptype not in ("human", "agent"):
            raise SotError(f"mcp --http: principal_type must be 'human' or 'agent', got {ptype!r}")
        entry = {"actor": actor.strip(), "role": roles_list[0], "roles": tuple(roles_list), "principal_type": ptype}
        if info.get("party"): entry["party"] = str(info["party"]).strip()
        if info.get("revoked") is True: entry["revoked"] = True
        if info.get("external_system"): entry["external_system"] = str(info["external_system"]).strip()
        out[tok] = entry
    if not out:
        raise SotError("mcp --http: --principals-file contains no token principals (fail-closed)")
    return out


def _apply_principal_to_msg(msg, principal):
    """Bind authenticated HTTP principal to MCP tool call; reject role/actor spoofing."""
    if not principal or not isinstance(msg, dict) or msg.get("method") != "tools/call":
        return msg, None
    params = msg.get("params")
    if not isinstance(params, dict):
        return msg, None
    args = params.get("arguments")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return msg, None
    claimed_role = args.get("role")
    claimed_actor = args.get("actor")
    if claimed_role is not None and str(claimed_role) != principal["role"]:
        return None, (
            f"identity binding violation: claimed role '{claimed_role}' does not match "
            f"token-bound principal role '{principal['role']}'"
        )
    if claimed_actor is not None and str(claimed_actor) != principal["actor"]:
        return None, (
            f"identity binding violation: claimed actor '{claimed_actor}' does not match "
            f"token-bound principal actor '{principal['actor']}'"
        )
    bound_args = dict(args)
    tool_name = params.get("name")
    # Inject bound role/actor on tools that accept them (all mutating + role-scoped read tools)
    bound_args.setdefault("role", principal["role"])
    if tool_name in ("propose", "bind-calc", "recompute", "simulate", "baseline", "cr", "approve", "confirm-suspect", "waiver", "lease", "release"):
        bound_args.setdefault("actor", principal["actor"])
    out_msg = dict(msg)
    out_params = dict(params)
    out_params["arguments"] = bound_args
    out_msg["params"] = out_params
    return out_msg, None


def make_http_server(host="127.0.0.1", port=0, token=None, read_only=False, poll_interval=0.2, allow_origins=None,
                     session_ttl=DEFAULT_SESSION_TTL, max_body=DEFAULT_MAX_BODY, ticket_ttl=DEFAULT_TICKET_TTL,
                     principals_file=None, audit_log=None):
    """Build (but do not start) the HTTP MCP server; caller runs serve_forever(). server.hub holds sessions."""
    principals = load_principals(principals_file) if principals_file else {}
    if not _is_loopback(host) and not token and not principals:
        raise SotError("mcp --http: binding a non-loopback address requires --token or --principals-file")
    hub = _Hub(token, bool(read_only), poll_interval, session_ttl, max_body, ticket_ttl=ticket_ttl)
    hub.principals = principals
    hub.audit_log = audit_log
    hub.audit_lock = threading.Lock()
    hub.allow_origins = {str(o).rstrip("/") for o in (allow_origins or []) if o}

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "agent-sot-mcp"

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

        def _origin_ok(self):
            """DNS-rebinding / CSRF guard: any non-loopback Origin is refused (403) unless allowlisted,
            regardless of --token."""
            origin = self.headers.get("Origin")
            if not origin:
                return True
            if origin.rstrip("/") in hub.allow_origins:
                return True
            return _is_loopback(urllib.parse.urlparse(origin).hostname or "")

        def _has_query_token(self):
            return "token" in self._qs()

        def _reject_query_token(self):
            return self._send(
                401,
                {
                    "error": (
                        "query parameter ?token= is not accepted (tokens in URLs can leak into proxy and access logs); "
                        "send 'Authorization: Bearer <token>' or exchange for a single-use SSE ticket via POST /mcp/events/ticket"
                    )
                },
                {"WWW-Authenticate": "Bearer"},
            )

        def _audit(self, status, tool=None, route=None):
            if not hub.audit_log:
                return
            pr = getattr(self, "_principal", None)
            rec = {
                "timestamp": core.now_iso(),
                "method": self.command,
                "route": route or urllib.parse.urlparse(self.path).path,
                "tool": tool,
                "actor": pr["actor"] if pr else None,
                "role": pr["role"] if pr else None,
                "actor_assurance": "token_bound" if pr else "self_asserted",
                "status": status,
            }
            try:
                with hub.audit_lock:
                    with open(hub.audit_log, "a", encoding="utf-8") as af:
                        af.write(json.dumps(rec, ensure_ascii=False) + "\n")
            except OSError:
                pass

        def _authorized(self):
            self._principal = None
            if hub.principals:
                auth = self.headers.get("Authorization", "")
                if not auth.startswith("Bearer "):
                    return False
                cand = auth[7:].encode()
                matched, matched_tok = None, None
                for tok, pr in hub.principals.items():
                    if hmac.compare_digest(cand, tok.encode()): matched, matched_tok = pr, tok
                from .gov_principals import is_http_principal_revoked
                if matched is None or is_http_principal_revoked(matched, matched_tok): return False
                self._principal = matched
                return True
            if not hub.token:
                return True
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                return False
            return hmac.compare_digest(auth[7:].encode(), hub.token.encode())

        def _session(self, create=False, sid_override=None):
            sid = sid_override or self.headers.get("Mcp-Session-Id") or (self._qs().get("session") or [None])[0]
            with hub.lock:
                if sid and sid in hub.sessions:
                    hub.sessions[sid].last_seen = time.monotonic()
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
            if not self._origin_ok():
                return self._send(403, {"error": "forbidden origin"})
            if self._has_query_token():
                return self._reject_query_token()
            if route == "/health":
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
                with hub.rwlock.read_lock():
                    he, lh = state_head(cached_state())[:2]
                    ver = manifest().get("version")
                with hub.lock:
                    n_sessions, n_expired = len(hub.sessions), hub.expired
                return self._send(200, {"ok": True, "version": ver, "head_event": he, "log_head": lh,
                                        "sessions": n_sessions, "read_only": hub.read_only, "auth": bool(hub.token),
                                        "expired_sessions": n_expired,
                                        "limits": {"max_body": hub.max_body, "session_ttl": hub.session_ttl,
                                                   "ticket_ttl": hub.ticket_ttl, "replay_buffer": REPLAY_BUFFER}})
            if route != "/mcp/events":
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
                return self._send(404, {"error": "not found"})
            ticket = (self._qs().get("ticket") or [""])[0]
            if ticket:
                ticket_sid = hub.consume_ticket(ticket)
                if not ticket_sid:
                    return self._send(
                        401,
                        {"error": "invalid, already used, or expired SSE ticket; request a new ticket via POST /mcp/events/ticket"},
                        {"WWW-Authenticate": "Bearer"},
                    )
                req_sid = self.headers.get("Mcp-Session-Id") or (self._qs().get("session") or [None])[0]
                if req_sid and req_sid != ticket_sid:
                    return self._send(403, {"error": "SSE ticket is not valid for the requested session"})
                sid, s = self._session(sid_override=ticket_sid)
            else:
                if not self._authorized():
                    return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
                sid, s = self._session()
            if s is None:
                return self._send(404, {"error": "unknown or missing session; call initialize first"})
            raw_last = self.headers.get("Last-Event-ID") or (self._qs().get("last_event_id") or [None])[0]
            try:
                last_id = int(raw_last) if raw_last not in (None, "") else None
            except ValueError:
                return self._send(400, {"error": "Last-Event-ID must be an integer"})
            q = queue.Queue()
            with hub.lock:
                if last_id is not None:
                    frames, gap = s.replay_after(last_id)
                elif not s.stream_connected_once:
                    frames, gap = s.replay_after(s.last_delivered_id)
                else:
                    frames, gap = [], None
                s.stream_connected_once = True
                if frames:
                    s.last_delivered_id = max(s.last_delivered_id, frames[-1][0])
                s.listeners.append(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                self.wfile.write(b": connected\n\n")
                if gap:
                    self.wfile.write(("event: replay_gap\ndata: " + json.dumps(gap) + "\n\n").encode("utf-8"))
                for i, n in frames:
                    self.wfile.write(f"id: {i}\nevent: message\ndata: {json.dumps(n, ensure_ascii=False)}\n\n".encode("utf-8"))
                self.wfile.flush()
                while not hub.stop.is_set():
                    try:
                        i, n = q.get(timeout=hub.keepalive)
                        data = f"id: {i}\nevent: message\ndata: " + json.dumps(n, ensure_ascii=False) + "\n\n"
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
                    s.last_seen = time.monotonic()

        def do_DELETE(self):
            if not self._origin_ok():
                return self._send(403, {"error": "forbidden origin"})
            if self._has_query_token():
                return self._reject_query_token()
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
            sid, s = self._session()
            if s is None:
                return self._send(404, {"error": "unknown session"})
            with hub.lock:
                hub.sessions.pop(sid, None)
            return self._send(204)

        def do_POST(self):
            route = urllib.parse.urlparse(self.path).path
            if not self._origin_ok():
                return self._send(403, {"error": "forbidden origin"})
            if self._has_query_token():
                return self._reject_query_token()
            if not self._authorized():
                return self._send(401, {"error": "unauthorized"}, {"WWW-Authenticate": "Bearer"})
            if route == "/mcp/events/ticket":
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    return self._send(400, {"error": "bad Content-Length"})
                if n < 0 or n > hub.max_body:
                    self.close_connection = True
                    return self._send(413, {"error": "request body exceeds --max-body"}, {"Connection": "close"})
                body_sid = None
                if n:
                    try:
                        body = json.loads(self.rfile.read(n).decode("utf-8"))
                        if isinstance(body, dict) and body.get("session_id"):
                            body_sid = str(body["session_id"])
                    except (ValueError, UnicodeDecodeError):
                        return self._send(400, {"error": "invalid JSON body"})
                sid, s = self._session(sid_override=body_sid)
                if s is None:
                    return self._send(404, {"error": "unknown or missing session; call initialize first"})
                ticket, ttl = hub.issue_ticket(sid)
                return self._send(
                    200,
                    {
                        "ticket": ticket,
                        "expires_in": ttl,
                        "session_id": sid,
                        "scope": "/mcp/events",
                        "single_use": True,
                        "events_url": f"/mcp/events?ticket={ticket}",
                    },
                    {"Cache-Control": "no-store"},
                )
            if route != "/mcp":
                return self._send(404, {"error": "not found"})
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                return self._send(400, _err(None, -32700, "Parse error: bad Content-Length"))
            if n < 0 or n > hub.max_body:
                self.close_connection = True  # body left unread
                return self._send(413, _err(None, -32600, f"request body {n} B exceeds --max-body {hub.max_body} B"),
                                  {"Connection": "close"})
            try:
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
            pr = getattr(self, "_principal", None)
            for m in msgs:
                tool_name = (m.get("params") or {}).get("name") if isinstance(m, dict) and m.get("method") == "tools/call" else (m.get("method") if isinstance(m, dict) else None)
                if pr:
                    m, bind_err = _apply_principal_to_msg(m, pr)
                    if bind_err:
                        self._audit(403, tool=tool_name, route=route)
                        out.append(_err((msgs[0] if isinstance(msgs[0], dict) else {}).get("id") if m is None else m.get("id"), -32003, bind_err))
                        continue
                viol = read_only_violation(m) if hub.read_only else None
                if viol:
                    self._audit(403, tool=tool_name, route=route)
                    out.append(_err(m.get("id"), -32001, viol))
                    continue
                method = m.get("method") if isinstance(m, dict) else None
                from .gov_principals import clear_principal_context, set_principal_context
                if pr:
                    set_principal_context(principal_type=pr.get("principal_type", "agent"), assurance="token_bound", party=pr.get("party"), actor=pr["actor"], role=pr["role"], roles=pr.get("roles"), external_system=pr.get("external_system"))
                else:
                    clear_principal_context()
                try:
                    if method in ("resources/subscribe", "resources/unsubscribe"):
                        with hub.lock:
                            resp, _ = handle_mcp_message_with_notifications(m, subscriptions=s.subscriptions)
                    elif _is_mutating_mcp_call(m):
                        with hub.rwlock.write_lock():
                            with hub.lock:
                                subs_snap = set(s.subscriptions)
                            resp, notifs = handle_mcp_message_with_notifications(m, subscriptions=subs_snap)
                            succeeded = isinstance(resp, dict) and "result" in resp and not resp["result"].get("isError")
                            if succeeded or notifs:
                                with hub.lock:
                                    for other in hub.sessions.values():
                                        if other is s:
                                            for x in notifs:
                                                other.emit(x)
                                        else:
                                            for x in check_external_updates(set(other.subscriptions), other.tracker):
                                                other.emit(x)
                                    s.tracker = _snapshot_tracker()
                    else:
                        with hub.rwlock.read_lock():
                            resp, _ = handle_mcp_message_with_notifications(m, subscriptions=None)
                finally:
                    clear_principal_context()
                self._audit(200, tool=tool_name, route=route)
                if resp is not None:
                    out.append(resp)
            headers = {"Mcp-Session-Id": sid}
            if not out:
                return self._send(202, None, headers)
            return self._send(200, out if batch else out[0], headers)

    class _Server(ThreadingHTTPServer):
        request_queue_size = 128
        allow_reuse_address = True

        def handle_error(self, request, client_address):
            import sys
            if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError, TimeoutError)):
                return  # client went away (e.g. after a 413 or a dropped SSE stream): not a server fault
            super().handle_error(request, client_address)

    srv = _Server((host, port), Handler)
    srv.daemon_threads = True
    srv.hub = hub
    threading.Thread(target=hub.watch, name="sot-mcp-http-watcher", daemon=True).start()
    return srv


def serve_http(addr, token=None, read_only=False, poll_interval=0.2, session_ttl=DEFAULT_SESSION_TTL, max_body=DEFAULT_MAX_BODY,
               allow_origins=None, ticket_ttl=DEFAULT_TICKET_TTL, principals_file=None, audit_log=None):
    host, port = parse_http_addr(addr)
    srv = make_http_server(host, port, token=token, read_only=read_only, poll_interval=poll_interval,
                           session_ttl=session_ttl, max_body=max_body, allow_origins=allow_origins, ticket_ttl=ticket_ttl,
                           principals_file=principals_file, audit_log=audit_log)
    import sys
    bound = srv.server_address
    print(json.dumps({"mcp_http": f"http://{bound[0]}:{bound[1]}/mcp", "events": "/mcp/events",
                      "events_ticket": "/mcp/events/ticket",
                      "read_only": bool(read_only), "auth": bool(token), "root": core.ROOT}), file=sys.stderr, flush=True)
    try:
        srv.serve_forever(poll_interval=0.2)
    except KeyboardInterrupt:
        pass
    finally:
        srv.hub.stop.set()
        srv.server_close()
    return 0
