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
import threading
import re
import tarfile
import zlib
from zoneinfo import ZoneInfo


from . import core as _core


SNAPSHOT_VERSION = 3
_CACHE_LOCK = threading.RLock()
_STATE_CACHE = {
    "key": None,
    "state": None,
    "hits": 0,
    "misses": 0,
    "incremental_hits": 0,
    "snapshot_hits": 0,
}


def invalidate_state_cache():
    with _CACHE_LOCK:
        _STATE_CACHE["key"] = None
        _STATE_CACHE["state"] = None


def state_cache_stats():
    with _CACHE_LOCK:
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


def advance_state_cache(st, log_path=None):
    """Store an already-validated post-write state directly in _STATE_CACHE."""
    lp = log_path or _core.LOG
    with _CACHE_LOCK:
        if not os.path.isfile(lp):
            _STATE_CACHE["key"] = None
            _STATE_CACHE["state"] = None
            return
        s = os.stat(lp)
        prev_key = _STATE_CACHE["key"]
        if prev_key is not None and prev_key[0] == lp and prev_key[1] == s.st_ino and s.st_size > prev_key[3]:
            _STATE_CACHE["incremental_hits"] += 1
        _STATE_CACHE["key"] = (lp, s.st_ino, s.st_mtime_ns, s.st_size)
        _STATE_CACHE["state"] = st


def state_head_prev(st):
    """Return a minimal prev-event stub {'seq', 'hash'} for seal(), or None if log is empty."""
    _, head_hash, head_seq, event_count = state_head(st)
    if not event_count:
        return None
    return {"seq": head_seq, "hash": head_hash}


def check_expected_head_state(st, expected_head):
    """Verify optimistic concurrency head hash against a state dict without loading events."""
    if not expected_head:
        return
    exp = str(expected_head).strip()
    head_event, actual, _, _ = state_head(st)
    if actual is None:
        if exp in ("genesis", "null", "none"):
            return
        raise _core.HeadConflictError(exp, None, None)
    if actual == exp or (len(exp) >= 8 and actual.startswith(exp)):
        return
    raise _core.HeadConflictError(exp, actual, head_event)


def clone_state_shallow(base_st):
    """Create a copy-on-write state overlay sharing immutable entries until mutated."""
    out = {
        "project": base_st.get("project"),
        "entities": dict(base_st["entities"]),
        "input_sets": dict(base_st["input_sets"]),
        "bindings": dict(base_st["bindings"]),
        "views": dict(base_st["views"]),
        "issues": list(base_st.get("issues") or []),
        "checkpoints": list(base_st.get("checkpoints") or []),
        "baselines": dict(base_st.get("baselines") or {}),
        "approvals": list(base_st.get("approvals") or []),
        "revoked_principals": list(base_st.get("revoked_principals") or []),
        "conflict_resolutions": list(base_st.get("conflict_resolutions") or []),
        "policy": copy.deepcopy(base_st.get("policy")),
        "policy_history": list(base_st.get("policy_history") or []),
        "vv_records": list(base_st.get("vv_records") or []),
        "confirmations": dict(base_st.get("confirmations") or {}),
        "cr_links": {k: list(v) for k, v in (base_st.get("cr_links") or {}).items()},
        "waivers": {k: copy.deepcopy(v) for k, v in (base_st.get("waivers") or {}).items()},
        "units": {k: copy.deepcopy(v) for k, v in (base_st.get("units") or {}).items()},
        "calibration_drifts": copy.deepcopy(base_st.get("calibration_drifts") or []),
        "events": list(base_st["events"]) if isinstance(base_st.get("events"), list) else None,
        "event_count": base_st.get("event_count", 0),
        "head_event_id": base_st.get("head_event_id"),
        "head_hash": base_st.get("head_hash"),
        "head_seq": base_st.get("head_seq", 0),
        "errors": list(base_st.get("errors") or []),
        "default_input_set": base_st.get("default_input_set"),
        "default_input_set_event": base_st.get("default_input_set_event"),
    }
    from .perf_cache import fast_copy
    for k, v in base_st.items():
        if k not in out:
            out[k] = fast_copy(v)
    return out


def cow_apply(st, ev, copied_subjects):
    """Copy-on-write apply a single event onto a shallow-cloned state overlay without mutating base_st."""
    sid = ev.get("subject")
    if sid is not None and sid not in copied_subjects:
        copied_subjects.add(sid)
        for bucket in ("entities", "input_sets", "bindings", "views"):
            if sid in st[bucket]:
                st[bucket][sid] = copy.deepcopy(st[bucket][sid])
        if ev.get("type") in ("issue.resolved", "status.changed"):
            issues = st.get("issues") or []
            for idx, iss in enumerate(issues):
                if iss.get("id") == sid:
                    issues[idx] = copy.deepcopy(iss)
    _core.apply_event(st, ev)
    if isinstance(st.get("events"), list):
        st["events"].append(ev)
    return st


def clone_and_apply(base_st, new_events):
    """Return an isolated copy-on-write state with new_events applied on top of base_st."""
    st = clone_state_shallow(base_st)
    copied = set()
    for ev in new_events:
        cow_apply(st, ev, copied)
    return st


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
    with _CACHE_LOCK:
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
    with _CACHE_LOCK:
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
    from .batch_propose import staged_state
    staged = staged_state()
    if staged is not None:
        return staged
    with _CACHE_LOCK:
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


def seal_checkpoint(role="system", actor="checkpoint", rationale="Seal verifiable checkpoint",
                    rotate=False, expected_head=None, log_path=None,
                    signing_key=None, signing_key_file=None):
    """Append a verifiable checkpoint.sealed event and optionally rotate older active events into events/archive/."""
    lp = log_path or _core.LOG
    with _core.log_write_lock(lp):
        all_events = _core.load_events(lp, include_archive=True)
        if not all_events:
            raise _core.SotError("cannot seal checkpoint on empty event log")
        _core.check_expected_head(all_events, expected_head)
        st = _core.replay(all_events)
        if st["errors"]:
            raise _core.SotError(f"cannot seal checkpoint with replay errors: {st['errors'][0]}")
        last_ev = all_events[-1]
        state_hash = _core.compute_state_hash(st)
        from .commit_gate import validate_checkpoint_authority
        validate_checkpoint_authority({"type": "checkpoint.sealed", "subject": f"checkpoint.{last_ev['seq']:04d}", "role": role, "actor": actor, "status": "Verified", "rationale": rationale, "payload": {}}, st, rotate=rotate)
        archive_rel = None
        active_events = _core._read_jsonl_file(lp) if os.path.isfile(lp) else []
        if rotate and active_events:
            first_seq = active_events[0].get("seq", 1)
            last_seq = active_events[-1].get("seq", len(all_events))
            ad = _core.archive_dir(lp)
            os.makedirs(ad, exist_ok=True)
            seg_name = f"segment-{first_seq:04d}-{last_seq:04d}.jsonl"
            seg_path = os.path.join(ad, seg_name)
            if os.path.exists(seg_path):
                raise _core.SotError(f"archive segment already exists: {seg_name}")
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
            am = _core.read_json(am_path) if os.path.isfile(am_path) else {"segments": []}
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
            _core.write_json(am_path, am)
        payload = {
            "sealed_through_event": last_ev["event_id"],
            "sealed_through_seq": last_ev["seq"],
            "sealed_through_hash": last_ev["hash"],
            "state_hash": state_hash,
            "event_count": len(all_events),
        }
        if archive_rel:
            payload["archive_segment"] = archive_rel
        from .signing import resolve_signing_key, sign_checkpoint_payload
        key_bytes = resolve_signing_key(signing_key=signing_key, signing_key_file=signing_key_file)
        if key_bytes is not None:
            payload = sign_checkpoint_payload(payload, key_bytes)
        from .commit_gate import commit_checkpoint_locked
        cp_ev = commit_checkpoint_locked({
            "type": "checkpoint.sealed",
            "subject": f"checkpoint.{last_ev['seq']:04d}",
            "role": role,
            "actor": actor,
            "status": "Verified",
            "rationale": rationale,
            "evidence": [{"kind": "event", "ref": last_ev["event_id"]}],
            "parents": [last_ev["event_id"]],
            "payload": payload,
        }, last_ev, st, lp, rotate=rotate)
        _core.apply_event(st, cp_ev)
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


def verify_checkpoints(log_path=None, signing_key=None, signing_key_file=None,
                       anchor_path=None, anchor_doc=None):
    """Verify full hash chain across archive segments + active log, checkpoint signatures, and optional anchor."""
    from .signing import load_anchor, resolve_signing_key, verify_anchor_against_events, verify_checkpoint_signature
    lp = log_path or _core.LOG
    segs = _core.archive_segments(lp)
    events = _core.load_events(lp, include_archive=True)
    key_bytes = resolve_signing_key(signing_key=signing_key, signing_key_file=signing_key_file)
    if anchor_path is not None and anchor_doc is None:
        anchor_doc = load_anchor(anchor_path)
    anchor_target_seq = anchor_doc.get("head_seq") if isinstance(anchor_doc, dict) else None
    state_hash_at_seq = {}
    errors = []
    warnings = []
    verified = []
    st = _core.replay([])
    prev = None
    for idx, ev in enumerate(events, 1):
        eid = ev.get("event_id", f"line{idx}")
        if ev.get("seq") != idx:
            errors.append(f"{eid}: seq={ev.get('seq')} expected {idx}")
        if ev.get("prev_hash") != (prev["hash"] if prev else None):
            errors.append(f"{eid}: prev_hash mismatch")
        if _core.sha({k: v for k, v in ev.items() if k != "hash"}) != ev.get("hash"):
            errors.append(f"{eid}: hash mismatch")
        if ev.get("type") == "checkpoint.sealed":
            p = ev.get("payload") or {}
            actual_sh = _core.compute_state_hash(st)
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
            sig_status, sig_msg = verify_checkpoint_signature(p, key_bytes=key_bytes)
            if sig_status == "invalid":
                errors.append(f"{eid}: {sig_msg}")
                ok = False
            elif sig_status in ("unsigned", "unverified"):
                warnings.append(f"{eid}: {sig_msg}")
            verified.append({
                "event_id": eid,
                "seq": ev.get("seq"),
                "sealed_through_event": p.get("sealed_through_event"),
                "state_hash": actual_sh,
                "archive_segment": seg_rel,
                "signed": bool(p.get("signature")),
                "key_id": p.get("key_id"),
                "signature_status": sig_status,
                "ok": ok,
            })
        _core.apply_event(st, ev)
        if anchor_target_seq == idx:
            state_hash_at_seq[idx] = _core.compute_state_hash(st)
        prev = ev
    anchor_summary = None
    if anchor_doc is not None:
        a_err, a_warn, anchor_summary = verify_anchor_against_events(
            anchor_doc,
            events,
            state_hash_at_seq=state_hash_at_seq,
            signing_key=signing_key,
            signing_key_file=signing_key_file,
        )
        errors.extend(a_err)
        warnings.extend(a_warn)
    from .gov_rules import audit_verified_interface_signoffs
    from .gov_principals import read_legacy_revocation_sidefile
    gov_violations = audit_verified_interface_signoffs(st)
    for gv in gov_violations:
        errors.append(gv["message"])
    legacy_revs = read_legacy_revocation_sidefile(os.path.dirname(os.path.dirname(lp)))
    chained_actors = {r.get("revoked_actor") for r in (st.get("revoked_principals") or [])}
    unmigrated = [r.get("revoked_actor") for r in legacy_revs if r.get("revoked_actor") not in chained_actors]
    if unmigrated:
        warnings.append(f"unhashed legacy revocation side-file entries not in hash-chained log: {', '.join(str(x) for x in unmigrated)}")
    out = {
        "ok": len(errors) == 0,
        "archive_segments": [os.path.basename(s) for s in segs],
        "total_events": len(events),
        "checkpoints_verified": verified,
        "warnings": warnings,
        "errors": errors,
        "governance_violations": gov_violations,
    }
    if anchor_summary is not None:
        out["anchor"] = anchor_summary
    return out
