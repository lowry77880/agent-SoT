"""Incremental verified delta sync: export/import hash-chained event slices between store clones (stdlib only)."""
import json
import os

from . import core
from .core import SotError, load_events, log_write_lock, manifest, sha, snapshot_path, write_snapshot

DELTA_FORMAT = "sot-delta/1"


class DeltaConflictError(SotError):
    def __init__(self, reason, local_head_event=None, local_head=None, base_event=None, base_hash=None, fork=None):
        self.reason = reason
        self.fork = fork  # optional common-ancestor report: {fork_event, fork_hash, local_ahead, remote_ahead, probes}
        self.local_head_event = local_head_event
        self.local_head = local_head
        self.base_event = base_event
        self.base_hash = base_hash
        super().__init__(f"delta conflict ({reason}): local head {local_head_event}, delta base {base_event or 'genesis'}")


def _find_base(events, since, op="export-delta"):
    """Locate the base event by event_id, >=8-char hash prefix, or 'last-checkpoint'; None means genesis.

    The search spans rotated archive segments (events/archive/segment-*.jsonl) plus the active log, so a
    base that was rotated out of the active log by 'checkpoint --rotate' still resolves.
    """
    if since in (None, "", "genesis"):
        return -1
    if since in ("last-checkpoint", "checkpoint"):
        for i in range(len(events) - 1, -1, -1):
            if events[i].get("type") == "checkpoint.sealed":
                return i
        raise SotError(f"{op + chr(58) + chr(32) if op else str()}--since last-checkpoint but no checkpoint.sealed event exists")
    for i, e in enumerate(events):
        if e.get("event_id") == since or (len(since) >= 8 and str(e.get("hash", "")).startswith(since)):
            return i
    raise SotError(f"{op + chr(58) + chr(32) if op else str()}unknown --since event or hash '{since}'")


def _event_locations(events):
    """Map each event index to its storage location: 'archive/<segment>' or 'active'."""
    locs = []
    for seg in core.archive_segments():
        n = len(core._read_jsonl_file(seg))
        locs.extend(["archive/" + os.path.basename(seg)] * n)
    locs.extend(["active"] * (len(events) - len(locs)))
    return locs[:len(events)]


def export_delta(since=None):
    """Return a self-verifying delta of events strictly after 'since' (event_id, hash prefix or 'last-checkpoint').

    Spans rotated archive segments transparently; 'spans' reports where the base and sliced events live.
    """
    events = load_events()
    idx = _find_base(events, since)
    base = events[idx] if idx >= 0 else None
    sl = events[idx + 1:]
    head = events[-1] if events else None
    locs = _event_locations(events)
    spanned = []
    for loc in locs[idx + 1:]:
        if not spanned or spanned[-1] != loc:
            spanned.append(loc)
    return {
        "format": DELTA_FORMAT,
        "store": manifest().get("name"),
        "base_event": base["event_id"] if base else None,
        "base_hash": base["hash"] if base else None,
        "head_event": head["event_id"] if head else None,
        "head_hash": head["hash"] if head else None,
        "count": len(sl),
        "digest": sha([e["hash"] for e in sl]),
        "spans": {"base_location": locs[idx] if idx >= 0 else "genesis", "sources": spanned,
                  "archive_segments": len(core.archive_segments())},
        "events": sl,
    }


def verify_delta(delta):
    """Check format, digest, per-event hashes, seq contiguity and prev_hash continuity. Returns error list."""
    errs = []
    if not isinstance(delta, dict) or delta.get("format") != DELTA_FORMAT:
        return [f"delta.format must be '{DELTA_FORMAT}'"]
    evs = delta.get("events")
    if not isinstance(evs, list):
        return ["delta.events must be a list"]
    if delta.get("count") != len(evs):
        errs.append(f"delta.count {delta.get('count')} != {len(evs)} events")
    prev_hash = delta.get("base_hash")
    prev_seq = None
    for i, e in enumerate(evs):
        if not isinstance(e, dict):
            errs.append(f"events[{i}] is not an object")
            continue
        body = {k: v for k, v in e.items() if k != "hash"}
        if sha(body) != e.get("hash"):
            errs.append(f"events[{i}] ({e.get('event_id')}): hash mismatch (tampered)")
        if e.get("prev_hash") != prev_hash:
            errs.append(f"events[{i}] ({e.get('event_id')}): prev_hash breaks chain continuity")
        if prev_seq is not None and e.get("seq") != prev_seq + 1:
            errs.append(f"events[{i}] ({e.get('event_id')}): non-contiguous seq")
        prev_hash, prev_seq = e.get("hash"), e.get("seq")
    if evs and (delta.get("head_hash") != evs[-1].get("hash")):
        errs.append("delta.head_hash does not match last event")
    if delta.get("digest") != sha([e.get("hash") for e in evs if isinstance(e, dict)]):
        errs.append("delta.digest mismatch")
    return errs


def import_delta(delta, dry_run=False, rebase=False):
    """Fast-forward the local log with a verified delta; idempotent on overlap, fails closed on divergence unless rebase=True."""
    from .schema_check import SchemaValidationError, _validate_candidate, validate_event_schema
    from .views import materialize
    errs = verify_delta(delta)
    if errs:
        raise SotError("delta verification failed (log unchanged):\n  " + "\n  ".join(errs))
    with log_write_lock():
        local = load_events()
        by_hash = {e["hash"]: i for i, e in enumerate(local)}
        lh = local[-1] if local else None
        base_hash = delta.get("base_hash")
        if base_hash is not None and base_hash not in by_hash:
            raise DeltaConflictError("missing_base", lh and lh["event_id"], lh and lh["hash"], delta.get("base_event"), base_hash)
        base_idx = by_hash[base_hash] if base_hash is not None else -1
        # Local events after the base must be a prefix of the delta (overlap) or the logs have diverged.
        local_tail = local[base_idx + 1:]
        evs = delta["events"]
        common_k = 0
        while common_k < len(local_tail) and common_k < len(evs) and evs[common_k]["hash"] == local_tail[common_k]["hash"]:
            common_k += 1
        if common_k < len(local_tail):
            if rebase:
                from .rebase import rebase_delta_locked
                return rebase_delta_locked(local, base_idx, common_k, evs, delta, dry_run=dry_run)
            raise DeltaConflictError("diverged", lh["event_id"], lh["hash"], delta.get("base_event"), base_hash)
        new = evs[len(local_tail):]
        res = {
            "dry_run": bool(dry_run),
            "base_event": delta.get("base_event"),
            "skipped_existing": len(local_tail),
            "applied": 0 if dry_run else len(new),
            "would_apply": len(new),
            "head_event": (new[-1] if new else lh or {}).get("event_id"),
            "log_head": (new[-1] if new else lh or {}).get("hash"),
            "status": "up_to_date" if not new else ("verified" if dry_run else "fast_forwarded"),
        }
        if not new:
            return res
        for e in new:
            validate_event_schema(e)
        st = _validate_candidate(local + new)
        from .vv import check_imported_verification; check_imported_verification(local, new)
        if dry_run:
            return res
        with open(core.LOG, "a", encoding="utf-8") as f:
            for e in new:
                f.write(json.dumps(e, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if os.path.isfile(snapshot_path(core.LOG)):
            write_snapshot(st, core.LOG)
        materialize(st)
    return res
