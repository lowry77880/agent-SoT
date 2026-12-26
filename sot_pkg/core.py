"""Core event-sourced state, hashing, replay, resolution, and delta logic."""
import contextlib
import copy
import datetime as dt
try:
    import fcntl
except ImportError:  # non-POSIX fallback
    fcntl = None
import hashlib
import json
import os
import re
import zlib
from zoneinfo import ZoneInfo

ROOT = os.path.abspath(os.environ.get("SOT_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG = os.path.join(ROOT, "events", "events.jsonl")


def set_root(path):
    global ROOT, LOG
    ROOT = os.path.abspath(path)
    LOG = os.path.join(ROOT, "events", "events.jsonl")
    invalidate_state_cache()
STATUSES = ["Preliminary", "Calculated", "Verified"]
LAYERS = ["national_code", "state_local", "owner", "builder"]
CODE_LAYERS = {"national_code", "state_local"}
ROLES = ["architect", "structural_engineer", "energy_modeler", "homeowner",
         "general_contractor", "inspector", "code_official", "system"]
ENTITY_KINDS = ["project", "site", "assembly", "wall", "opening", "space", "material",
                "system", "requirement", "decision", "issue"]
EVENT_TYPES = ["project.defined", "entity.created", "entity.revised", "requirement.defined",
               "input_set.defined", "input_set.promoted", "calc.bound", "calc.run_recorded", "calc.retired",
               "view.defined", "view.updated", "status.changed", "decision.recorded",
               "issue.raised", "issue.resolved", "checkpoint.sealed"]
BUILTIN_RENDERERS = ["agent_brief", "requirements", "status_board",
                     "assumptions", "schedule", "staleness"]
RENDERERS = list(BUILTIN_RENDERERS)
EVIDENCE_KINDS = [
    "code_citation", "statute", "ordinance", "web_source", "document", "drawing",
    "calculation", "event", "statement", "assumption", "standard", "script",
    "entity", "calc_binding", "calc_run", "calc_spec", "binding", "decision", "note",
]
OPS5 = ["discover", "read", "propose", "bind-calc", "view"]

# Role permissions for the 5-op contract. "verify" governs Verified; "promote" governs default_input_set promotion.
PERMISSIONS = {
    "architect":            {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "structural_engineer":  {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "energy_modeler":       {"discover", "read", "propose", "bind-calc", "view"},
    "homeowner":            {"discover", "read", "propose", "view", "promote"},
    "general_contractor":   {"discover", "read", "propose", "bind-calc", "view"},
    "inspector":            {"discover", "read", "propose", "view", "verify"},
    "code_official":        {"discover", "read", "propose", "view", "verify", "promote"},
    "system":               {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
}


ISSUE_SEVERITIES = ["info", "warning", "error", "blocker"]
_LEGACY_SEVERITY_MAP = {"low": "info", "medium": "warning", "high": "error", "critical": "blocker"}


class SotError(Exception):
    pass


class SchemaValidationError(SotError):
    def __init__(self, schema_name, violations):
        self.schema_name = schema_name
        self.violations = violations
        super().__init__(f"{schema_name}: {len(violations)} schema violation(s)")


class HeadConflictError(SotError):
    def __init__(self, expected_head, actual_head, head_event=None):
        self.expected_head = expected_head
        self.actual_head = actual_head
        self.head_event = head_event
        super().__init__(
            f"head conflict: expected {expected_head}, actual {actual_head} (head_event={head_event})"
        )


class SubjectConflictError(SotError):
    def __init__(self, subject, expected_version, actual_version, head_event=None):
        self.subject = subject
        self.expected_version = expected_version
        self.actual_version = actual_version
        self.head_event = head_event
        super().__init__(
            f"subject conflict on '{subject}': expected version {expected_version}, actual version {actual_version} (head_event={head_event})"
        )


def subject_version(st, subject):
    """Return monotonic integer version for a subject in state st (0 if not yet created)."""
    if subject in st.get("entities", {}):
        return int(st["entities"][subject].get("version", 1))
    if subject in st.get("bindings", {}):
        return len(st["bindings"][subject].get("history") or [])
    if subject in st.get("issues", {}):
        return len(st["issues"][subject].get("history") or [])
    if subject in st.get("views", {}):
        return len(st["views"][subject].get("history") or [])
    if subject in st.get("input_sets", {}):
        return 1
    return 0


def check_expected_subject_versions(st, expected_subject_versions):
    """Verify fine-grained subject-level optimistic concurrency versions before mutating."""
    if not expected_subject_versions:
        return
    head_event = state_head(st)[0]
    for sid, exp_ver in expected_subject_versions.items():
        if exp_ver is None:
            continue
        exp = int(exp_ver)
        actual = subject_version(st, sid)
        if actual != exp:
            raise SubjectConflictError(sid, exp, actual, head_event=head_event)


def check_expected_head(events, expected_head):
    """Verify optimistic concurrency head hash (exact or >=8-char prefix) before mutating."""
    if not expected_head:
        return
    exp = str(expected_head).strip()
    actual = events[-1]["hash"] if events else None
    head_event = events[-1]["event_id"] if events else None
    if actual is None:
        if exp in ("genesis", "null", "none"):
            return
        raise HeadConflictError(exp, None, None)
    if actual == exp or (len(exp) >= 8 and actual.startswith(exp)):
        return
    raise HeadConflictError(exp, actual, head_event)


# ---------------------------------------------------------------- utilities
def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def now_iso():
    return dt.datetime.now(ZoneInfo("America/Chicago")).replace(microsecond=0).isoformat()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def archive_dir(log_path=None):
    lp = log_path or LOG
    return os.path.join(os.path.dirname(lp), "archive")


def archive_segments(log_path=None):
    ad = archive_dir(log_path)
    if not os.path.isdir(ad):
        return []
    segs = [f for f in os.listdir(ad) if f.startswith("segment-") and f.endswith(".jsonl")]
    segs.sort()
    return [os.path.join(ad, f) for f in segs]


def _read_jsonl_file(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SotError(f"{os.path.basename(path)} line {n}: invalid JSON: {e}")
    return out


def load_events(log_path=None, include_archive=True):
    lp = log_path or LOG
    events = []
    if include_archive:
        for seg_path in archive_segments(lp):
            events.extend(_read_jsonl_file(seg_path))
    if os.path.exists(lp):
        events.extend(_read_jsonl_file(lp))
    return events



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
    lp = log_path or LOG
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
    loaded = load_events(log_path or LOG)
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
        apply_event(st, ev)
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
    full = replay(ensure_events(st, log_path))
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
    lp = log_path or LOG
    if not os.path.isfile(lp):
        raise SotError(f"cannot snapshot missing event log: {lp}")
    s = os.stat(lp)
    if st is None:
        st = replay(load_events(lp))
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
    lp = log_path or LOG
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
    if not os.path.isfile(LOG):
        _STATE_CACHE["misses"] += 1
        return replay([])
    s = os.stat(LOG)
    key = (LOG, s.st_ino, s.st_mtime_ns, s.st_size)
    prev_key = _STATE_CACHE["key"]
    prev_state = _STATE_CACHE["state"]
    if prev_key == key and prev_state is not None:
        _STATE_CACHE["hits"] += 1
        return prev_state
    if (
        prev_key is not None
        and prev_state is not None
        and prev_key[0] == LOG
        and prev_key[1] == s.st_ino
        and s.st_size > prev_key[3]
    ):
        if _try_incremental_apply(prev_state, LOG, prev_key[3]):
            _STATE_CACHE["key"] = key
            _STATE_CACHE["incremental_hits"] += 1
            return prev_state
    snap_loaded = load_snapshot(LOG)
    if snap_loaded is not None:
        st, had_tail = snap_loaded
        _STATE_CACHE["key"] = key
        _STATE_CACHE["state"] = st
        _STATE_CACHE["snapshot_hits"] += 1
        if had_tail:
            _STATE_CACHE["incremental_hits"] += 1
        return st
    st = replay(load_events())
    _STATE_CACHE["key"] = key
    _STATE_CACHE["state"] = st
    _STATE_CACHE["misses"] += 1
    return st


@contextlib.contextmanager
def log_write_lock(log_path=None):
    """Acquire an exclusive POSIX advisory flock around event-log mutations."""
    lp = log_path or LOG
    lock_path = os.path.join(os.path.dirname(lp), ".events.lock")
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    with open(lock_path, "a+", encoding="utf-8") as lf:
        if fcntl is not None:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)


def manifest():
    return read_json(os.path.join(ROOT, "manifest.json"))


def default_input_set(st=None):
    if st is not None and st.get("default_input_set"):
        return st["default_input_set"]
    return manifest().get("default_input_set")


def short(h):
    return h[:12] if isinstance(h, str) else str(h)


# ---------------------------------------------------------------- log writing
def seal(event, prev):
    event = dict(event)
    if not event.get("timestamp"):
        event["timestamp"] = now_iso()
    event.setdefault("parents", [])
    event.setdefault("evidence", [])
    event.setdefault("payload", {})
    event["seq"] = (prev["seq"] + 1) if prev else 1
    event["event_id"] = f"evt-{event['seq']:04d}"
    event["prev_hash"] = prev["hash"] if prev else None
    event.pop("hash", None)
    event["hash"] = sha(event)
    return event



def _prov_of(ev):
    return {k: ev[k] for k in ("role", "actor", "timestamp", "rationale", "evidence")}


def _eseq(event_id):
    return int(event_id.split("-")[1])


def rfc7396_merge(base, patch):
    """RFC 7396 JSON Merge Patch: recursively merge dicts; null deletes keys; non-dict replaces."""
    if not isinstance(patch, dict):
        return copy.deepcopy(patch)
    out = copy.deepcopy(base) if isinstance(base, dict) else {}
    for k, v in patch.items():
        if v is None:
            out.pop(k, None)
        elif isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = rfc7396_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def apply_event(st, ev):
    """Apply a single event to state dict in-place. Pure and deterministic."""
    t, sid, p = ev.get("type"), ev.get("subject"), ev.get("payload", {})
    if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined",
             "decision.recorded"):
        ents = st["entities"]
        if t == "entity.revised":
            if sid not in ents:
                st["errors"].append(f"{ev['event_id']}: revision of unknown entity {sid}")
                return st
            e = ents[sid]
            ver = e["version"] + 1
            data = copy.deepcopy(e["data"])
            for k, v in (p.get("data") or {}).items():
                if v is None:
                    data.pop(k, None)
                else:
                    data[k] = copy.deepcopy(v)
        else:
            if sid in ents:
                st["errors"].append(f"{ev['event_id']}: create of existing entity {sid}")
                return st
            ver = 1
            data = copy.deepcopy(p.get("data", {}))
            default_kind = {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
            e = {"id": sid, "kind": p.get("kind", default_kind), "history": [], "versions": {}}
            ents[sid] = e
        snap = {"version": ver, "status": ev["status"], "data": data,
                "title": p.get("title", e.get("title")), "refs": p.get("refs", e.get("refs", [])),
                "tags": p.get("tags", e.get("tags", [])), "provenance": _prov_of(ev),
                "event_id": ev["event_id"]}
        if t == "requirement.defined":
            for ly in data.get("layers", []):
                ly.setdefault("event_id", ev["event_id"])
        e["versions"][str(ver)] = snap
        e.update({"version": ver, "status": ev["status"], "data": data, "title": snap["title"],
                  "refs": snap["refs"], "tags": snap["tags"], "provenance": snap["provenance"]})
        e["history"].append(ev["event_id"])
        if t == "project.defined":
            st["project"] = sid
    elif t == "input_set.defined":
        if sid in st["input_sets"]:
            st["errors"].append(f"{ev['event_id']}: duplicate input_set.defined for immutable input set '{sid}'")
            return st
        st["input_sets"][sid] = {
            "id": sid, "kind": p.get("kind", "baseline"), "title": p.get("title", sid),
            "description": p.get("description", ""), "extends": p.get("extends"),
            "members": p.get("members", "*"), "overrides": p.get("overrides", {}),
            "status": ev["status"], "provenance": _prov_of(ev), "event_id": ev["event_id"],
            "_pin_seq": ev["seq"]}
    elif t == "input_set.promoted":
        if sid not in st["input_sets"]:
            st["errors"].append(f"{ev['event_id']}: cannot promote unknown input set '{sid}'")
            return st
        if "promote" not in PERMISSIONS.get(ev.get("role"), set()):
            st["errors"].append(f"{ev['event_id']}: role '{ev.get('role')}' is not permitted to promote default_input_set")
            return st
        st["default_input_set"] = sid
        st["default_input_set_event"] = ev["event_id"]
    elif t == "calc.bound":
        prev_b = st["bindings"].get(sid)
        prev_runs = list(prev_b["runs"]) if prev_b else []
        prev_hist = list(prev_b["history"]) if prev_b else []
        new_b = {
            "id": sid, "purpose": p.get("purpose", prev_b["purpose"] if prev_b else ""),
            "input_set": ev.get("input_set") or p.get("input_set"),
            "engine": p.get("engine", {}), "inputs": p.get("inputs", []), "expects": p.get("expects", []),
            "input_set_hash": p.get("input_set_hash"), "input_hash": p.get("input_hash"),
            "run_state": p.get("run_state", "pending_run"), "status": ev["status"],
            "result": p.get("result"), "runs": prev_runs, "provenance": _prov_of(ev),
            "retired": False, "retired_at_event": None, "superseded_by": None,
            "history": prev_hist + [ev["event_id"]]}
        if new_b["run_state"] == "complete" and new_b["result"] is not None:
            new_b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                                  "engine": new_b["engine"], "input_hash": new_b["input_hash"],
                                  "result": new_b["result"], "run_state": new_b["run_state"],
                                  "status": new_b["status"], "provenance": _prov_of(ev)})
        st["bindings"][sid] = new_b
    elif t == "calc.run_recorded":
        b = st["bindings"].get(sid)
        if not b:
            st["errors"].append(f"{ev['event_id']}: run recorded for unknown binding {sid}")
            return st
        b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                          "engine": p.get("engine", b["engine"]), "input_hash": p.get("input_hash"),
                          "result": p.get("result"), "run_state": p.get("run_state", "complete"),
                          "status": ev["status"], "provenance": _prov_of(ev)})
        b["run_state"] = p.get("run_state", "complete")
        b["result"] = p.get("result")
        b["input_hash"] = p.get("input_hash", b["input_hash"])
        b["input_set_hash"] = p.get("input_set_hash", b["input_set_hash"])
        b["status"] = ev["status"]
        b["history"].append(ev["event_id"])
    elif t == "calc.retired":
        b = st["bindings"].get(sid)
        if not b:
            st["errors"].append(f"{ev['event_id']}: cannot retire unknown binding {sid}")
            return st
        b["retired"] = True
        b["retired_at_event"] = ev["event_id"]
        b["superseded_by"] = p.get("superseded_by")
        b["provenance"] = _prov_of(ev)
        b["history"].append(ev["event_id"])
    elif t == "view.defined":
        st["views"][sid] = {
            "id": sid, "renderer": p.get("renderer"), "input_set": ev.get("input_set") or p.get("input_set"),
            "select": p.get("select", []), "format": p.get("format", "markdown"),
            "description": p.get("description", ""), "status": ev["status"],
            "provenance": _prov_of(ev), "event_id": ev["event_id"], "history": [ev["event_id"]]}
    elif t == "view.updated":
        v = st["views"].get(sid)
        if not v:
            st["errors"].append(f"{ev['event_id']}: cannot update unknown view {sid}")
            return st
        if p.get("renderer"):
            v["renderer"] = p["renderer"]
        new_is = ev.get("input_set") or p.get("input_set")
        if new_is:
            v["input_set"] = new_is
        if "select" in p:
            v["select"] = p["select"]
        if "format" in p:
            v["format"] = p["format"]
        if "description" in p:
            v["description"] = p["description"]
        v["status"] = ev["status"]
        v["provenance"] = _prov_of(ev)
        v["event_id"] = ev["event_id"]
        v.setdefault("history", []).append(ev["event_id"])
    elif t == "status.changed":
        tgt = _find_any(st, sid)
        if tgt is None:
            st["errors"].append(f"{ev['event_id']}: status change on unknown subject {sid}")
            return st
        tgt["status"] = ev["status"]
        if "versions" in tgt:
            tgt["versions"][str(tgt["version"])]["status"] = ev["status"]
        tgt.setdefault("history", []).append(ev["event_id"])
    elif t == "issue.raised":
        affects = []
        for key in ("affects", "affected_entities", "affected_bindings", "about"):
            vals = p.get(key)
            if isinstance(vals, list):
                for item in vals:
                    if isinstance(item, str) and item and item not in affects:
                        affects.append(item)
        raw_sev = p.get("severity")
        sev = _LEGACY_SEVERITY_MAP.get(raw_sev, raw_sev) if isinstance(raw_sev, str) else "warning"
        if sev not in ISSUE_SEVERITIES:
            sev = "warning"
        st["issues"].append({"id": sid, "input_set": ev.get("input_set"), "status": ev["status"],
                             "state": "open", "severity": sev, "affects": affects,
                             "summary": p.get("summary", ""),
                             "provenance": _prov_of(ev), "event_id": ev["event_id"], "resolution": None})
    elif t == "issue.resolved":
        matches = [i for i in st["issues"] if i["id"] == sid]
        if not matches:
            st["errors"].append(f"{ev['event_id']}: cannot resolve unknown issue {sid}")
            return st
        iss = matches[-1]
        iss["state"] = "resolved"
        iss["status"] = ev["status"]
        iss["resolution"] = {
            "event_id": ev["event_id"],
            "resolved_by": p.get("resolved_by"),
            "summary": p.get("summary") or ev.get("rationale", ""),
            "provenance": _prov_of(ev),
        }
    elif t == "checkpoint.sealed":
        st.setdefault("checkpoints", []).append({
            "event_id": ev["event_id"],
            "seq": ev.get("seq"),
            "hash": ev.get("hash"),
            "timestamp": ev.get("timestamp"),
            "sealed_through_event": p.get("sealed_through_event"),
            "sealed_through_seq": p.get("sealed_through_seq"),
            "sealed_through_hash": p.get("sealed_through_hash"),
            "state_hash": p.get("state_hash"),
            "event_count": p.get("event_count"),
            "archive_segment": p.get("archive_segment"),
            "provenance": _prov_of(ev),
        })
    else:
        st["errors"].append(f"{ev.get('event_id')}: unknown event type {t}")
    st["event_count"] = st.get("event_count", 0) + 1
    st["head_event_id"] = ev.get("event_id")
    st["head_hash"] = ev.get("hash")
    st["head_seq"] = ev.get("seq", st["event_count"])
    return st


def replay(events, base_state=None):
    """Fold the event log (or a delta slice onto base_state) into current state. Pure and deterministic."""
    if base_state is None:
        st = {"project": None, "entities": {}, "input_sets": {}, "bindings": {}, "views": {},
              "issues": [], "checkpoints": [], "events": list(events), "event_count": 0,
              "head_event_id": None, "head_hash": None, "head_seq": 0, "errors": [],
              "default_input_set": None, "default_input_set_event": None}
    else:
        st = base_state
        st.setdefault("checkpoints", [])
        if st.get("events") is not None:
            st["events"].extend(events)
    for ev in events:
        apply_event(st, ev)
    return st


def compute_state_hash(st):
    """Deterministic SHA-256 hash of canonical materialized state (independent of events[] or snapshot flags)."""
    if st.get("_retired_bindings_pruned"):
        ensure_full_bindings(st)
    materialized = {
        "project": st.get("project"),
        "default_input_set": st.get("default_input_set"),
        "default_input_set_event": st.get("default_input_set_event"),
        "entities": st.get("entities", {}),
        "input_sets": st.get("input_sets", {}),
        "bindings": st.get("bindings", {}),
        "views": st.get("views", {}),
        "issues": st.get("issues", []),
    }
    return sha(materialized)


def seal_checkpoint(role="system", actor="checkpoint", rationale="Seal verifiable checkpoint",
                    rotate=False, expected_head=None, log_path=None):
    """Append a verifiable checkpoint.sealed event and optionally rotate older active events into events/archive/."""
    lp = log_path or LOG
    with log_write_lock(lp):
        all_events = load_events(lp, include_archive=True)
        if not all_events:
            raise SotError("cannot seal checkpoint on empty event log")
        check_expected_head(all_events, expected_head)
        st = replay(all_events)
        if st["errors"]:
            raise SotError(f"cannot seal checkpoint with replay errors: {st['errors'][0]}")
        last_ev = all_events[-1]
        state_hash = compute_state_hash(st)
        archive_rel = None
        active_events = _read_jsonl_file(lp) if os.path.isfile(lp) else []
        if rotate and active_events:
            first_seq = active_events[0].get("seq", 1)
            last_seq = active_events[-1].get("seq", len(all_events))
            ad = archive_dir(lp)
            os.makedirs(ad, exist_ok=True)
            seg_name = f"segment-{first_seq:04d}-{last_seq:04d}.jsonl"
            seg_path = os.path.join(ad, seg_name)
            if os.path.exists(seg_path):
                raise SotError(f"archive segment already exists: {seg_name}")
            tmp_seg = seg_path + f".tmp.{os.getpid()}"
            with open(tmp_seg, "w", encoding="utf-8") as sf:
                for ev in active_events:
                    sf.write(json.dumps(ev, ensure_ascii=False) + "\n")
                sf.flush()
                os.fsync(sf.fileno())
            os.replace(tmp_seg, seg_path)
            archive_rel = f"events/archive/{seg_name}"
            # Update archive manifest
            am_path = os.path.join(ad, "manifest.json")
            am = read_json(am_path) if os.path.isfile(am_path) else {"segments": []}
            am["segments"].append({
                "file": seg_name,
                "first_seq": first_seq,
                "last_seq": last_seq,
                "first_event_id": active_events[0].get("event_id"),
                "last_event_id": active_events[-1].get("event_id"),
                "first_hash": active_events[0].get("hash"),
                "last_hash": active_events[-1].get("hash"),
                "event_count": len(active_events),
            })
            write_json(am_path, am)
        payload = {
            "sealed_through_event": last_ev["event_id"],
            "sealed_through_seq": last_ev["seq"],
            "sealed_through_hash": last_ev["hash"],
            "state_hash": state_hash,
            "event_count": len(all_events),
        }
        if archive_rel:
            payload["archive_segment"] = archive_rel
        cp_ev = seal({
            "type": "checkpoint.sealed",
            "subject": f"checkpoint.{last_ev['seq']:04d}",
            "role": role,
            "actor": actor,
            "status": "Verified",
            "rationale": rationale,
            "evidence": [{"kind": "event", "ref": last_ev["event_id"]}],
            "parents": [last_ev["event_id"]],
            "payload": payload,
        }, last_ev)
        if rotate:
            tmp_log = lp + f".tmp.{os.getpid()}"
            with open(tmp_log, "w", encoding="utf-8") as lf:
                lf.write(json.dumps(cp_ev, ensure_ascii=False) + "\n")
                lf.flush()
                os.fsync(lf.fileno())
            os.replace(tmp_log, lp)
        else:
            with open(lp, "a", encoding="utf-8") as lf:
                lf.write(json.dumps(cp_ev, ensure_ascii=False) + "\n")
                lf.flush()
                os.fsync(lf.fileno())
        apply_event(st, cp_ev)
        if st.get("events") is not None:
            st["events"].append(cp_ev)
        invalidate_state_cache()
        snap_info = None
        if rotate or os.path.isfile(snapshot_path(lp)):
            snap_info = write_snapshot(st, lp)
        return {
            "event": cp_ev,
            "rotated": bool(rotate and archive_rel),
            "archive_segment": archive_rel,
            "active_log_events": 1 if rotate else len(active_events) + 1,
            "total_events": len(all_events) + 1,
            "state_hash": state_hash,
            "snapshot": snap_info,
        }


def verify_checkpoints(log_path=None):
    """Verify full hash chain across archive segments + active log and every checkpoint.sealed state_hash."""
    lp = log_path or LOG
    segs = archive_segments(lp)
    events = load_events(lp, include_archive=True)
    errors = []
    verified = []
    st = replay([])
    prev = None
    for idx, ev in enumerate(events, 1):
        eid = ev.get("event_id", f"line{idx}")
        if ev.get("seq") != idx:
            errors.append(f"{eid}: seq={ev.get('seq')} expected {idx}")
        if ev.get("prev_hash") != (prev["hash"] if prev else None):
            errors.append(f"{eid}: prev_hash mismatch")
        if sha({k: v for k, v in ev.items() if k != "hash"}) != ev.get("hash"):
            errors.append(f"{eid}: hash mismatch")
        if ev.get("type") == "checkpoint.sealed":
            p = ev.get("payload") or {}
            actual_sh = compute_state_hash(st)
            ok = True
            if p.get("state_hash") != actual_sh:
                errors.append(f"{eid}: checkpoint state_hash mismatch (expected {p.get('state_hash')}, got {actual_sh})")
                ok = False
            if prev is None or p.get("sealed_through_hash") != prev.get("hash") or p.get("sealed_through_seq") != prev.get("seq"):
                errors.append(f"{eid}: checkpoint sealed_through anchor mismatch")
                ok = False
            seg_rel = p.get("archive_segment")
            if seg_rel:
                seg_abs = os.path.join(os.path.dirname(os.path.dirname(lp)), seg_rel)
                if not os.path.isfile(seg_abs):
                    errors.append(f"{eid}: missing archive_segment {seg_rel}")
                    ok = False
            verified.append({
                "event_id": eid,
                "seq": ev.get("seq"),
                "sealed_through_event": p.get("sealed_through_event"),
                "state_hash": actual_sh,
                "archive_segment": seg_rel,
                "ok": ok,
            })
        apply_event(st, ev)
        prev = ev
    return {
        "ok": len(errors) == 0,
        "archive_segments": [os.path.basename(s) for s in segs],
        "total_events": len(events),
        "checkpoints_verified": verified,
        "errors": errors,
    }


def _find_any(st, sid):
    for coll in ("entities", "input_sets", "bindings", "views"):
        if sid in st[coll]:
            return st[coll][sid]
    return None


# ---------------------------------------------------------------- resolution
def _set_path(obj, dotted, value):
    parts = dotted.split(".")
    cur = obj
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _get_path(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _entity_at(e, ver):
    v = e["versions"][str(ver)]
    return {"id": e["id"], "kind": e["kind"], "version": v["version"], "title": v["title"],
            "status": v["status"], "data": copy.deepcopy(v["data"]), "refs": v["refs"], "tags": v["tags"],
            "provenance": v["provenance"], "version_event": v["event_id"], "history": list(e["history"])}


def resolve(st, set_id, _stack=()):
    if set_id not in st["input_sets"]:
        raise SotError(f"unknown input set '{set_id}'. Known: {', '.join(sorted(st['input_sets'])) or '(none)'}")
    if set_id in _stack:
        raise SotError(f"input set cycle: {' -> '.join(_stack + (set_id,))}")
    s = st["input_sets"][set_id]
    ents = {}
    if s.get("extends"):
        base = resolve(st, s["extends"], _stack + (set_id,))
        ents = {k: copy.deepcopy(v) for k, v in base["entities"].items()}
    members = s["members"]
    if members == "*":
        if not s.get("extends"):
            for eid, e in st["entities"].items():
                pinned = None
                for v in sorted(e["versions"], key=int):
                    if _eseq(e["versions"][v]["event_id"]) <= s["_pin_seq"]:
                        pinned = v
                if pinned:
                    ents[eid] = _entity_at(e, pinned)
    elif members:
        for eid, ver in members.items():
            e = st["entities"].get(eid)
            if not e or str(ver) not in e["versions"]:
                raise SotError(f"input set {set_id}: member {eid}@{ver} does not exist")
            ents[eid] = _entity_at(e, ver)
    for eid, patch in (s.get("overrides") or {}).items():
        if eid not in ents:
            raise SotError(f"input set {set_id}: override targets {eid}, not a member")
        for path, val in patch.items():
            _set_path(ents[eid]["data"], path, val)
        ents[eid].setdefault("scenario_overrides", {}).update(patch)
        ents[eid]["scenario_override_set"] = set_id
    reqs = {eid: resolve_requirement(v) for eid, v in sorted(ents.items()) if v["kind"] == "requirement"}
    snap = {"input_set": set_id, "entities": {k: ents[k] for k in sorted(ents)}, "requirements": reqs}
    snap["input_set_hash"] = sha({"input_set": set_id, "entities": {
        k: {"version": v["version"], "data": v["data"]} for k, v in sorted(ents.items())}})
    snap["status_hash"] = sha({k: v["status"] for k, v in sorted(ents.items())})
    return snap


# ---------------------------------------------------------------- layered requirements
def _cmp(direction, a, b):
    """Relation of a relative to b: stricter / weaker / equal / incomparable."""
    if a == b:
        return "equal"
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if direction in ("min", "max") and num(a) and num(b):
        better = a > b if direction == "min" else a < b
        return "stricter" if better else "weaker"
    if direction in ("min", "max") and isinstance(a, list) and isinstance(b, list):
        sa, sb = set(map(canonical, a)), set(map(canonical, b))
        if sa < sb:
            return "stricter" if direction == "max" else "weaker"
        if sb < sa:
            return "weaker" if direction == "max" else "stricter"
    return "incomparable"


def resolve_requirement(req):
    d = req["data"]
    params = d.get("parameters", {})
    layers = sorted(d.get("layers", []), key=lambda L: LAYERS.index(L["layer"]) if L["layer"] in LAYERS else 99)
    out = {"requirement": req["id"], "title": req.get("title"), "applies_to": d.get("applies_to", []),
           "layer_order": LAYERS, "layers_present": [L["layer"] for L in layers], "parameters": {}, "conflicts": [], "resolved_overrides": []}
    for pname, pdef in params.items():
        direction = pdef.get("direction", "nominal")
        gov, floor, trace = None, None, []
        for L in layers:
            c = L.get("claims", {}).get(pname)
            if c is None:
                continue
            lname = L["layer"]
            ov = L.get("override") or {}
            entry = {"layer": lname, "value": c.get("value"), "display": c.get("display"),
                     "intent": c.get("intent"), "status": L.get("status"),
                     "source": L.get("source"), "event_id": L.get("event_id")}
            if gov is None:
                gov = dict(entry)
                entry["outcome"] = "sets baseline"
            else:
                rel = _cmp(direction, c.get("value"), gov["value"])
                declared = bool(ov.get("declared")) or c.get("intent") == "override"
                below_floor = floor is not None and _cmp(direction, c.get("value"), floor["value"]) == "weaker"
                if rel == "equal":
                    entry["outcome"] = f"confirms {gov['layer']} (no change)"
                elif rel == "stricter":
                    entry["outcome"] = f"tightens: supersedes {gov['layer']}"
                    gov = dict(entry)
                elif lname in CODE_LAYERS:
                    entry["outcome"] = f"adopted-code layer sets value; supersedes {gov['layer']}"
                    gov = dict(entry)
                elif declared and below_floor:
                    entry["outcome"] = f"REJECTED: {lname} override weaker than mandatory {floor['layer']} floor"
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is False:
                    entry["outcome"] = f"REJECTED BY OWNER: builder override declined; {gov['layer']} governs"
                    out["resolved_overrides"].append({"parameter": pname, "layer": lname, "disposition": "rejected_by_owner",
                                                      "governing_layer": gov["layer"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is not True:
                    entry["outcome"] = (f"NOT APPLIED: builder override {'relaxes' if rel == 'weaker' else 'changes'} "
                                        f"{gov['layer']} without recorded owner acceptance; {gov['layer']} governs")
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"],
                                             "needs": "owner acceptance or revised builder practice"})
                elif declared:
                    entry["outcome"] = f"{lname} override supersedes {gov['layer']}"
                    gov = dict(entry)
                elif rel == "weaker":
                    entry["outcome"] = f"weaker than {gov['layer']} and no override declared; {gov['layer']} governs"
                else:
                    entry["outcome"] = (f"incomparable with {gov['layer']}; {gov['layer']} governs unless an explicit, "
                                        "accepted override is declared")
            if lname in CODE_LAYERS and (floor is None or _cmp(direction, c.get("value"), floor["value"]) == "stricter"):
                floor = dict(entry)
            trace.append(entry)
        out["parameters"][pname] = {
            "direction": direction, "unit": pdef.get("unit"), "description": pdef.get("description"),
            "effective": None if gov is None else {"value": gov["value"], "display": gov.get("display"),
                                                    "winning_layer": gov["layer"], "status": gov.get("status"),
                                                    "source": gov.get("source")},
            "code_floor": None if floor is None else {"value": floor["value"], "display": floor.get("display"),
                                                      "layer": floor["layer"]},
            "trace": trace}
    return out


# ---------------------------------------------------------------- calculation bindings


def resolve_head(st):
    """Resolve every entity in the store at its latest version (regardless of input set)."""
    resolved = {}
    for eid, e in sorted(st["entities"].items()):
        resolved[eid] = _entity_at(e, e["version"])
    reqs = {}
    for eid, e in resolved.items():
        if e["kind"] == "requirement":
            reqs[eid] = resolve_requirement(e)
    data_hash_body = {
        eid: {"version": e["version"], "data": e["data"], "overrides": {}}
        for eid, e in sorted(resolved.items())
    }
    status_hash_body = {eid: e["status"] for eid, e in sorted(resolved.items())}
    return {
        "input_set": "@head",
        "kind": "head",
        "status": "Preliminary",
        "entities": resolved,
        "requirements": reqs,
        "input_set_hash": sha(data_hash_body),
        "status_hash": sha(status_hash_body),
        "provenance": None,
    }


def _status_counts(st):
    counts = {s: 0 for s in STATUSES}
    for coll in ("entities", "input_sets", "bindings", "views"):
        for x in st[coll].values():
            counts[x["status"]] = counts.get(x["status"], 0) + 1
    return counts


def open_issues(st):
    return [i for i in st["issues"] if i.get("state", "open") != "resolved"]


def resolved_issues(st):
    return [i for i in st["issues"] if i.get("state") == "resolved"]



def check_role(role, op):
    if role not in PERMISSIONS:
        raise SotError(f"unknown role '{role}'. Known roles: {', '.join(ROLES[:-1])}")
    if op not in PERMISSIONS[role]:
        raise SotError(f"role '{role}' is not permitted to '{op}'")


# ---------------------------------------------------------------- projections

def compute_delta(st, since_id):
    from .calcs_dag import binding_state
    events = ensure_events(st)
    if not any(e["event_id"] == since_id for e in events):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    since_seq = _eseq(since_id)
    new_events = [e for e in events if _eseq(e["event_id"]) > since_seq]

    changed_entities = []
    seen_ent = set()
    new_input_sets = []
    updated_bindings = []
    seen_bind = set()
    retired_bindings = []
    updated_views = []
    opened_issues = []
    resolved_issues_list = []

    for ev in new_events:
        t, sid = ev.get("type"), ev.get("subject")
        if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined", "decision.recorded"):
            if sid not in seen_ent and sid in st["entities"]:
                seen_ent.add(sid)
                e = st["entities"][sid]
                changed_entities.append({"id": sid, "version": e["version"], "status": e["status"]})
        elif t == "status.changed":
            if sid in st["entities"] and sid not in seen_ent:
                seen_ent.add(sid)
                e = st["entities"][sid]
                changed_entities.append({"id": sid, "version": e["version"], "status": e["status"]})
            elif sid in st["bindings"] and sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "input_set.defined":
            if sid not in new_input_sets:
                new_input_sets.append(sid)
        elif t in ("calc.bound", "calc.run_recorded"):
            if sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "calc.retired":
            if sid not in retired_bindings:
                retired_bindings.append(sid)
        elif t in ("view.defined", "view.updated"):
            if sid not in updated_views:
                updated_views.append(sid)
        elif t == "issue.raised":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid and i["event_id"] == ev["event_id"]), None)
            if iss:
                opened_issues.append({"id": iss["id"], "severity": iss["severity"],
                                      "affects": iss["affects"], "summary": iss["summary"]})
        elif t == "issue.resolved":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid), None)
            res = iss["resolution"] if iss and iss.get("resolution") else {}
            resolved_issues_list.append({"id": sid, "resolved_by": res.get("resolved_by"),
                                         "summary": res.get("summary", ev.get("rationale", ""))})

    active_updated = [b for b in updated_bindings if b not in retired_bindings]
    stale_bindings = []
    for bid, b in sorted(st["bindings"].items()):
        if b.get("retired"):
            continue
        try:
            bs = binding_state(st, b)
            if bs["freshness"] == "stale":
                stale_bindings.append(bid)
        except SotError:
            stale_bindings.append(bid)

    return {
        "from_event": since_id,
        "head_event": events[-1]["event_id"] if events else None,
        "new_events_count": len(new_events),
        "changed_entities": changed_entities,
        "new_input_sets": new_input_sets,
        "updated_bindings": active_updated,
        "retired_bindings": retired_bindings,
        "updated_views": updated_views,
        "opened_issues": opened_issues,
        "resolved_issues": resolved_issues_list,
        "stale_bindings": stale_bindings,
    }



_EVT_WARN_RE = re.compile(r"^(evt-[0-9]{4,}):")


def filter_warnings_since(st, warnings, since_id):
    if not since_id:
        return list(warnings), []
    if not any(e["event_id"] == since_id for e in ensure_events(st)):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    cutoff = _eseq(since_id)
    active, legacy = [], []
    for w in warnings:
        m = _EVT_WARN_RE.match(w)
        if m and _eseq(m.group(1)) <= cutoff:
            legacy.append(w)
        else:
            active.append(w)
    return active, legacy




def _evidence(items):
    out = []
    for it in items or []:
        kind, _, ref = it.partition(":")
        if not ref:
            kind, ref = "statement", it
        out.append({"kind": kind, "ref": ref})
    return out
