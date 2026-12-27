"""Zlib v3 state snapshots, in-process state cache, incremental tail apply and retired-binding hydration (split from core)."""
import contextlib
import copy
import datetime as dt
try:
    import fcntl
except ImportError:  # non-POSIX fallback
    fcntl = None
import hashlib
import io
import json
import os
import re
import tarfile
import zlib
from zoneinfo import ZoneInfo


from . import core as _core


SNAPSHOT_VERSION = 3
_STATE_CACHE = {
    "key": None,
    "state": None,
    "hits": 0,
    "misses": 0,
    "incremental_hits": 0,
    "snapshot_hits": 0,
}


def invalidate_state_cache():
    _STATE_CACHE["key"] = None
    _STATE_CACHE["state"] = None


def state_cache_stats():
    return {
        "hits": _STATE_CACHE["hits"],
        "misses": _STATE_CACHE["misses"],
        "incremental_hits": _STATE_CACHE["incremental_hits"],
        "snapshot_hits": _STATE_CACHE["snapshot_hits"],
        "cached_log": _STATE_CACHE["key"][0] if _STATE_CACHE["key"] else None,
    }


def snapshot_path(log_path=None):
    lp = log_path or _core.LOG
    return os.path.join(os.path.dirname(lp), ".state.snapshot.json")


def _read_tail_events(log_path, byte_offset):
    """Read newly appended JSONL events starting at byte_offset."""
    with open(log_path, "rb") as f:
        f.seek(byte_offset)
        raw = f.read()
    text = raw.decode("utf-8")
    tail = []
    for line in text.splitlines():
        line = line.strip()
        if line:
            tail.append(json.loads(line))
    return tail


def state_head(st):
    """Return (head_event_id, head_hash, head_seq, event_count) for full or slim-snapshot state."""
    if st.get("event_count") is not None and (st.get("head_hash") is not None or st.get("event_count") == 0):
        return (st.get("head_event_id"), st.get("head_hash"), st.get("head_seq", 0), st.get("event_count", 0))
    evs = st.get("events") or []
    if not evs:
        return (None, None, 0, 0)
    last = evs[-1]
    return (last.get("event_id"), last.get("hash"), last.get("seq", len(evs)), len(evs))


def ensure_events(st, log_path=None):
    """Hydrate st['events'] lazily from events.jsonl if st was loaded from a slim snapshot."""
    evs = st.get("events")
    expected = st.get("event_count")
    if isinstance(evs, list) and (expected is None or len(evs) == expected):
        return evs
    loaded = _core.load_events(log_path or _core.LOG)
    st["events"] = loaded
    return loaded


def _try_incremental_apply(st, log_path, prev_size):
    """Apply newly appended events from prev_size..EOF onto st if hash-chain links cleanly."""
    try:
        tail = _read_tail_events(log_path, prev_size)
    except Exception:
        return False
    if not tail:
        return True
    _, prev_head, prev_seq, _ = state_head(st)
    if tail[0].get("prev_hash") != prev_head or tail[0].get("seq") != prev_seq + 1:
        return False
    cur_prev_hash = prev_head
    cur_seq = prev_seq
    for ev in tail:
        if ev.get("prev_hash") != cur_prev_hash or ev.get("seq") != cur_seq + 1:
            return False
        _core.apply_event(st, ev)
        if st.get("events") is not None:
            st["events"].append(ev)
        cur_prev_hash = ev.get("hash")
        cur_seq = ev.get("seq")
    return True


def _prune_retired_binding(b):
    return {
        "id": b["id"],
        "input_set": b["input_set"],
        "engine": b["engine"],
        "run_state": b.get("run_state"),
        "status": b.get("status"),
        "retired": True,
        "retired_at_event": b.get("retired_at_event"),
        "superseded_by": b.get("superseded_by"),
        "input_hash": b.get("input_hash"),
        "input_set_hash": b.get("input_set_hash"),
        "history": b.get("history", []),
        "_pruned": True,
    }


def ensure_full_bindings(st, log_path=None):
    """Hydrate pruned retired binding payloads lazily from the event log when needed."""
    if not st.get("_retired_bindings_pruned"):
        return st["bindings"]
    full = _core.replay(ensure_events(st, log_path))
    st["bindings"] = full["bindings"]
    st["_retired_bindings_pruned"] = False
    return st["bindings"]


def hydrate_binding(st, bid, log_path=None):
    """Return full binding record for bid, lazily hydrating if it was pruned in a slim snapshot."""
    b = st["bindings"].get(bid)
    if b is not None and b.get("_pruned"):
        ensure_full_bindings(st, log_path)
        b = st["bindings"].get(bid)
    return b


def write_snapshot(st=None, log_path=None):
    """Write a slim v3 derived state snapshot checkpoint (omitting events[] and pruning retired binding payloads)."""
    lp = log_path or _core.LOG
    if not os.path.isfile(lp):
        raise _core.SotError(f"cannot snapshot missing event log: {lp}")
    s = os.stat(lp)
    if st is None:
        st = _core.replay(_core.load_events(lp))
    head_event_id, head_hash, head_seq, event_count = state_head(st)
    slim_bindings = {}
    active_count = 0
    retired_count = 0
    for bid, b in st.get("bindings", {}).items():
        if b.get("retired"):
            slim_bindings[bid] = _prune_retired_binding(b)
            retired_count += 1
        else:
            slim_bindings[bid] = b
            active_count += 1
    slim_state = {k: v for k, v in st.items() if k not in ("events", "bindings")}
    slim_state["bindings"] = slim_bindings
    slim_state["_retired_bindings_pruned"] = retired_count > 0
    slim_state["event_count"] = event_count
    slim_state["head_event_id"] = head_event_id
    slim_state["head_hash"] = head_hash
    slim_state["head_seq"] = head_seq
    payload = {
        "snapshot_version": SNAPSHOT_VERSION,
        "slim": True,
        "retired_pruned": retired_count > 0,
        "active_bindings": active_count,
        "retired_bindings": retired_count,
        "log_ino": s.st_ino,
        "log_mtime_ns": s.st_mtime_ns,
        "log_size": s.st_size,
        "event_count": event_count,
        "head_event_id": head_event_id,
        "head_hash": head_hash,
        "head_seq": head_seq,
        "state": slim_state,
    }
    raw_bytes = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    comp_bytes = zlib.compress(raw_bytes, level=6)
    sp = snapshot_path(lp)
    tmp = sp + f".tmp.{os.getpid()}"
    with open(tmp, "wb") as f:
        f.write(comp_bytes)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, sp)
    return {
        "path": sp,
        "snapshot_version": SNAPSHOT_VERSION,
        "slim": True,
        "compressed": True,
        "retired_pruned": retired_count > 0,
        "active_bindings": active_count,
        "retired_bindings": retired_count,
        "event_count": event_count,
        "head_event_id": head_event_id,
        "head_hash": head_hash,
        "log_size": s.st_size,
        "uncompressed_bytes": len(raw_bytes),
        "snapshot_bytes": os.path.getsize(sp),
    }


def clear_snapshot(log_path=None):
    sp = snapshot_path(log_path)
    if os.path.isfile(sp):
        os.remove(sp)
        return True
    return False


def load_snapshot(log_path=None):
    """Load slim derived snapshot checkpoint if valid, tail-replaying any newly appended events."""
    lp = log_path or _core.LOG
    sp = snapshot_path(lp)
    if not os.path.isfile(sp) or not os.path.isfile(lp):
        return None
    try:
        s = os.stat(lp)
        with open(sp, "rb") as f:
            raw_snap = f.read()
        if raw_snap[:1] == b"{":
            doc = json.loads(raw_snap.decode("utf-8"))
        else:
            doc = json.loads(zlib.decompress(raw_snap).decode("utf-8"))
        if not isinstance(doc, dict) or doc.get("snapshot_version") != SNAPSHOT_VERSION:
            return None
        snap_size = doc.get("log_size")
        st = doc.get("state")
        if not isinstance(snap_size, int) or not isinstance(st, dict):
            return None
        st["events"] = None
        st.setdefault("event_count", doc.get("event_count", 0))
        st.setdefault("head_event_id", doc.get("head_event_id"))
        st.setdefault("head_hash", doc.get("head_hash"))
        st.setdefault("head_seq", doc.get("head_seq", st["event_count"]))
        if s.st_size < snap_size:
            return None
        if s.st_size == snap_size:
            if doc.get("log_ino") == s.st_ino and doc.get("log_mtime_ns") == s.st_mtime_ns:
                return st, False
            return None
        # Log grew since snapshot: verify head_hash boundary via incremental tail-replay
        if doc.get("log_ino") != s.st_ino:
            return None
        if _try_incremental_apply(st, lp, snap_size):
            return st, True
        return None
    except Exception:
        return None


def cached_state():
    """Read-through in-process state cache with O(delta) incremental tail-replay and snapshot support.

    Safe for long-lived processes (e.g., stdio MCP server) and cold-start CLIs:
      1. Exact (LOG, ino, mtime_ns, size) match -> O(1) cache hit.
      2. Same inode and larger size -> O(delta) incremental tail-replay from previous byte offset.
      3. Cache miss with valid derived .state.snapshot.json -> O(1) or O(delta) snapshot load.
      4. Otherwise -> full replay from evt-0001.
    """
    if not os.path.isfile(_core.LOG):
        _STATE_CACHE["misses"] += 1
        return _core.replay([])
    s = os.stat(_core.LOG)
    key = (_core.LOG, s.st_ino, s.st_mtime_ns, s.st_size)
    prev_key = _STATE_CACHE["key"]
    prev_state = _STATE_CACHE["state"]
    if prev_key == key and prev_state is not None:
        _STATE_CACHE["hits"] += 1
        return prev_state
    if (
        prev_key is not None
        and prev_state is not None
        and prev_key[0] == _core.LOG
        and prev_key[1] == s.st_ino
        and s.st_size > prev_key[3]
    ):
        if _try_incremental_apply(prev_state, _core.LOG, prev_key[3]):
            _STATE_CACHE["key"] = key
            _STATE_CACHE["incremental_hits"] += 1
            return prev_state
    snap_loaded = load_snapshot(_core.LOG)
    if snap_loaded is not None:
        st, had_tail = snap_loaded
        _STATE_CACHE["key"] = key
        _STATE_CACHE["state"] = st
        _STATE_CACHE["snapshot_hits"] += 1
        if had_tail:
            _STATE_CACHE["incremental_hits"] += 1
        return st
    st = _core.replay(_core.load_events())
    _STATE_CACHE["key"] = key
    _STATE_CACHE["state"] = st
    _STATE_CACHE["misses"] += 1
    return st
