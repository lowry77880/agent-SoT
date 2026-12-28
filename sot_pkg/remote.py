"""Remote HTTP delta sync: pull/push verified sot-delta/1 slices to an 'mcp --http' peer (stdlib only).

    python3 sot.py sync --pull http://host:port/mcp [--token T | SOT_MCP_TOKEN] [--dry-run]
    python3 sot.py sync --push http://host:port/mcp [--token T | SOT_MCP_TOKEN] [--dry-run]

pull: reads sot://delta?since=<local log_head> from the peer, re-verifies it locally (hash chain, digest,
      base == local head) and fast-forwards with import_delta. A peer that does not know the local head
      (local ahead or diverged) fails closed with DeltaConflictError('remote_missing_base').
push: reads the peer head from GET /health, exports a local delta from that hash and sends it through the
      peer's import-delta tool (rejected by --read-only peers). A peer head unknown locally fails closed with
      DeltaConflictError('remote_ahead_or_diverged'); a peer-side conflict is re-raised with its reason.
"""
import http.client
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

from .core import SotError, load_events
from .sync import DeltaConflictError, export_delta, import_delta, verify_delta

__all__ = ["RemotePeer", "remote_pull", "remote_push", "remote_watch", "find_fork"]


class RemotePeer:
    """Minimal JSON-RPC client for the house-sot HTTP MCP transport (one session, keep-it-simple urllib)."""

    def __init__(self, url, token=None, timeout=30):
        u = urllib.parse.urlparse(url)
        if u.scheme not in ("http", "https") or not u.netloc:
            raise SotError(f"sync: remote URL must be http(s)://host:port/mcp, got '{url}'")
        self.url = url if u.path not in ("", "/") else url.rstrip("/") + "/mcp"
        self.base = f"{u.scheme}://{u.netloc}"
        self.token = token if token is not None else os.environ.get("SOT_MCP_TOKEN")
        self.timeout, self.session, self._id = timeout, None, 0

    def _req(self, method, url, body=None):
        h = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.token:
            h["Authorization"] = "Bearer " + self.token
        if self.session:
            h["Mcp-Session-Id"] = self.session
        data = json.dumps(body).encode("utf-8") if body is not None else None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=self.timeout) as r:
                sid = r.headers.get("Mcp-Session-Id")
                raw = r.read()
        except urllib.error.HTTPError as e:
            raise SotError(f"sync: peer {url} returned HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:200]}")
        except (urllib.error.URLError, OSError) as e:
            raise SotError(f"sync: cannot reach peer {url}: {e}")
        if sid:
            self.session = sid
        return json.loads(raw.decode("utf-8")) if raw else None

    def health(self):
        return self._req("GET", self.base + "/health")

    def rpc(self, method, params=None):
        if self.session is None and method != "initialize":
            self.rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                                    "clientInfo": {"name": "house-sot-sync", "version": "1"}})
        self._id += 1
        resp = self._req("POST", self.url, {"jsonrpc": "2.0", "id": self._id, "method": method, "params": params or {}})
        if resp is None:
            raise SotError(f"sync: empty response to {method}")
        if "error" in resp:
            raise SotError(f"sync: peer error on {method}: {resp['error'].get('message')}")
        return resp["result"]

    def close(self):
        if self.session:
            try:
                self._req("DELETE", self.url)
            except SotError:
                pass
            self.session = None


def _local_head():
    ev = load_events()
    return (ev[-1]["event_id"], ev[-1]["hash"]) if ev else (None, None)


def _probe(peer, h):
    """Peer-side meta probe of sot://delta?since=<hash>: returns the meta dict, or None if the peer lacks h."""
    uri = "sot://delta?meta=1&since=" + urllib.parse.quote(h or "genesis", safe="")
    try:
        return json.loads(peer.rpc("resources/read", {"uri": uri})["contents"][0]["text"])
    except SotError as e:
        if "unknown --since" in str(e):
            return None
        raise


def find_fork(peer, events=None):
    """Locate the last local event the peer also has (O(log n) meta probes: exponential back-off + bisect).

    Relies on the prefix property of hash chains: if the peer has event i it has every event before i.
    Returns {fork_event, fork_hash, local_ahead, remote_ahead, probes}; fork_event None means genesis.
    """
    ev = load_events() if events is None else events
    cache = {}

    def known(i):
        if i < 0:
            return True
        if i not in cache:
            cache[i] = _probe(peer, ev[i]["hash"]) is not None
        return cache[i]

    hi, i, step = len(ev), len(ev) - 1, 1
    while i >= 0 and not known(i):
        hi, i, step = i, i - step, step * 2
    lo = max(i, -1)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (mid, hi) if known(mid) else (lo, mid)
    meta = _probe(peer, ev[lo]["hash"] if lo >= 0 else None) or {}
    return {"fork_event": ev[lo]["event_id"] if lo >= 0 else None, "fork_hash": ev[lo]["hash"] if lo >= 0 else None,
            "local_ahead": len(ev) - lo - 1, "remote_ahead": meta.get("count"), "remote_head_event": meta.get("head_event"),
            "probes": len(cache) + 1}


def remote_pull(url, token=None, dry_run=False, rebase=False):
    """Fast-forward (or conservatively rebase with rebase=True) the local log from a peer."""
    peer = RemotePeer(url, token)
    try:
        he, hh = _local_head()
        fork_info = None
        uri = "sot://delta?since=" + urllib.parse.quote(hh or "genesis", safe="")
        try:
            res = peer.rpc("resources/read", {"uri": uri})
            expected_base = hh
        except SotError as e:
            if "unknown --since" in str(e):
                fork_info = find_fork(peer)
                if not rebase:
                    raise DeltaConflictError("remote_missing_base", he, hh, he, hh, fork=fork_info)
                anc_hash = fork_info.get("fork_hash")
                uri = "sot://delta?since=" + urllib.parse.quote(anc_hash or "genesis", safe="")
                res = peer.rpc("resources/read", {"uri": uri})
                expected_base = anc_hash
            else:
                raise
        text = res["contents"][0]["text"]
        delta = json.loads(text)
        errs = verify_delta(delta)
        if errs:
            raise SotError("sync --pull: peer delta failed verification (log unchanged):\n  " + "\n  ".join(errs))
        if delta.get("base_hash") != expected_base:
            raise SotError(f"sync --pull: peer delta base {delta.get('base_hash')} != expected base {expected_base}")
        out = import_delta(delta, dry_run=dry_run, rebase=rebase)
        out.update({"direction": "pull", "peer": peer.url, "peer_head_event": delta.get("head_event"),
                    "transferred_events": delta.get("count"), "transferred_bytes": len(text.encode("utf-8"))})
        if fork_info is not None:
            out["fork"] = fork_info
        return out
    finally:
        peer.close()


def remote_push(url, token=None, dry_run=False, rebase=False):
    """Send the local events the peer lacks through its import-delta tool (fails closed on divergence unless rebase=True)."""
    peer = RemotePeer(url, token)
    try:
        h = peer.health() or {}
        if h.get("read_only") and not dry_run:
            raise SotError("sync --push: peer is --read-only")
        rh, rhe = h.get("log_head"), h.get("head_event")
        lhe, lhh = _local_head()
        pull_rebase_res = None
        if rh is not None and rh not in {e["hash"] for e in load_events()}:
            if not rebase:
                raise DeltaConflictError("remote_ahead_or_diverged", lhe, lhh, rhe, rh, fork=find_fork(peer))
            pull_rebase_res = remote_pull(url, token=token, dry_run=dry_run, rebase=True)
            if dry_run:
                return {
                    "direction": "push",
                    "peer": peer.url,
                    "peer_head_event": rhe,
                    "dry_run": True,
                    "status": "verified_rebase_push",
                    "rebased_local_events": pull_rebase_res.get("rebased_local_events", 0),
                    "would_apply": pull_rebase_res.get("rebased_local_events", 0),
                    "applied": 0,
                    "head_event": pull_rebase_res.get("head_event"),
                    "log_head": pull_rebase_res.get("log_head"),
                    "pull_rebase": pull_rebase_res,
                }
            lhe, lhh = _local_head()
        delta = export_delta(since=rh)
        base = {"direction": "push", "peer": peer.url, "peer_head_event": rhe, "dry_run": bool(dry_run),
                "transferred_events": delta["count"], "head_event": lhe, "log_head": lhh}
        if delta["count"] == 0:
            return base | {"status": "up_to_date", "applied": 0, "would_apply": 0, "transferred_bytes": 0}
        payload = json.dumps(delta, ensure_ascii=False)
        res = peer.rpc("tools/call", {"name": "import-delta", "arguments": {"delta": delta, "dry_run": bool(dry_run)}})
        text = (res.get("content") or [{}])[0].get("text", "")
        try:
            body = json.loads(text)
        except ValueError:
            body = {"error": text}
        if res.get("isError"):
            if isinstance(body, dict) and (body.get("error") == "delta_conflict" or body.get("reason")):
                raise DeltaConflictError(body.get("reason", "peer_conflict"), body.get("local_head_event"),
                                         body.get("local_head"), body.get("base_event"), body.get("base_hash"))
            raise SotError(f"sync --push: peer rejected delta: {body.get('error') if isinstance(body, dict) else text}")
        out = base | {k: body.get(k) for k in ("status", "applied", "would_apply", "skipped_existing")} | {
            "transferred_bytes": len(payload.encode("utf-8")), "peer_log_head": body.get("log_head")}
        if pull_rebase_res is not None:
            out["rebased_before_push"] = True
            out["rebased_local_events"] = pull_rebase_res.get("rebased_local_events", 0)
            out["rebased_event_map"] = pull_rebase_res.get("rebased_event_map", {})
        return out
    finally:
        peer.close()


def remote_watch(url, token=None, max_pulls=None, idle_timeout=None):
    """Generator: catch up, then stay subscribed to sot://delta over SSE and fast-forward on every change.

    Yields one import result per applied pull. Reconnects with Last-Event-ID; a replay_gap just triggers a
    pull (the delta is self-describing). Stops after max_pulls applied pulls, after idle_timeout seconds
    with no change, or by raising DeltaConflictError (fail closed) on divergence.
    """
    pulls, last_change = 0, time.monotonic()

    def pull_once():
        nonlocal pulls, last_change
        r = remote_pull(url, token=token)
        if r.get("applied"):
            pulls += 1
            last_change = time.monotonic()
            return r
        return None

    peer = RemotePeer(url, token)
    try:
        # Subscribe before catching up: notifications buffer server-side even with no stream open, and
        # last_id=0 replays them, so nothing written between catch-up and stream connect is missed.
        peer.rpc("resources/subscribe", {"uri": "sot://delta"})
        r = pull_once()
        if r:
            yield r | {"watch": "catch_up"}
        u = urllib.parse.urlparse(peer.base)
        last_id = 0
        while max_pulls is None or pulls < max_pulls:
            if idle_timeout is not None and time.monotonic() - last_change > idle_timeout:
                return
            conn = (http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection)(
                u.hostname, u.port, timeout=min(idle_timeout or 5.0, 5.0))
            h = {"Mcp-Session-Id": peer.session, "Accept": "text/event-stream"}
            if peer.token:
                h["Authorization"] = "Bearer " + peer.token
            if last_id is not None:
                h["Last-Event-ID"] = str(last_id)
            try:
                conn.request("GET", "/mcp/events", headers=h)
                resp = conn.getresponse()
                if resp.status != 200:
                    raise SotError(f"sync --watch: SSE stream returned HTTP {resp.status}")
                event = None
                while max_pulls is None or pulls < max_pulls:
                    if idle_timeout is not None and time.monotonic() - last_change > idle_timeout:
                        return
                    line = resp.fp.readline().decode("utf-8")
                    if not line:
                        break  # stream closed: reconnect with Last-Event-ID
                    line = line.rstrip("\r\n")
                    if line.startswith("id: "):
                        last_id = int(line[4:])
                    elif line.startswith("event: "):
                        event = line[7:]
                    elif line == "" and event in ("message", "replay_gap"):
                        event = None
                        r = pull_once()
                        if r:
                            yield r | {"watch": "push", "sse_event_id": last_id}
            except (TimeoutError, OSError):
                pass  # read timeout (idle check) or dropped stream: reconnect with Last-Event-ID
            finally:
                conn.close()
    finally:
        peer.close()
