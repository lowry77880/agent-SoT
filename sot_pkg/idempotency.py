"""Idempotency (tx_id) with canonical payload-hash verification across all mutations (QA-06).

Two-layer protection:
  1. CLI request ledger (<store_root>/idempotency_ledger.jsonl): hashes the normalized
     semantic CLI request arguments before state-dependent mutations (so retries of
     entity.created, --expected-version guards, or candidate stage-writes replay cleanly,
     while reusing a tx_id with ANY modified payload fails with IdempotencyConflictError).
  2. Event-log payload hash check inside append_event/append_events_batch: hashes the
     semantic event payload (excluding volatile envelope keys) for direct Python API calls.
"""
import contextlib
import hashlib
import json
import os
import sys

from . import core
from .core import SotError, cached_state, canonical

__all__ = [
    "IdempotencyConflictError",
    "VOLATILE_EVENT_KEYS",
    "event_payload_hash",
    "cli_request_hash",
    "get_active_tx_id",
    "active_tx_id",
    "stamp_active_tx_id",
    "check_tx_id_events",
    "run_cli_with_tx_id",
]

VOLATILE_EVENT_KEYS = frozenset({
    "event_id", "seq", "ts", "timestamp", "prev_hash", "hash", "tx_id", "parents", "schema_version",
})

_NON_SEMANTIC_CLI_KEYS = frozenset({
    "root", "fn", "tx_id", "dry_run", "expected_head", "expected_subject_version", "expected_version", "principal_token", "principals_file",
})

_ACTIVE_TX_ID = None


class IdempotencyConflictError(SotError):
    """Raised when a tx_id is reused with a different mutation payload."""

    def __init__(self, tx_id, existing_event, existing_hash, incoming_hash):
        self.tx_id = tx_id
        self.existing_event_id = existing_event.get("event_id") if isinstance(existing_event, dict) else None
        self.existing_type = existing_event.get("type") if isinstance(existing_event, dict) else None
        self.existing_subject = existing_event.get("subject") if isinstance(existing_event, dict) else None
        self.existing_hash = existing_hash
        self.incoming_hash = incoming_hash
        super().__init__(
            f"tx_id '{tx_id}' already used by {self.existing_event_id} "
            f"({self.existing_type} on {self.existing_subject}) with a different payload "
            f"(existing_hash={existing_hash[:12]}, incoming_hash={incoming_hash[:12]})"
        )


def event_payload_hash(ev):
    """Compute canonical SHA-256 hash of an event's semantic mutation payload."""
    if not isinstance(ev, dict):
        return hashlib.sha256(canonical(ev).encode("utf-8")).hexdigest()
    semantic = {k: v for k, v in ev.items() if k not in VOLATILE_EVENT_KEYS}
    return hashlib.sha256(canonical(semantic).encode("utf-8")).hexdigest()


def cli_request_hash(args):
    """Compute canonical SHA-256 hash of a CLI Namespace's semantic mutation arguments."""
    raw = vars(args) if hasattr(args, "__dict__") else dict(args)
    semantic = {}
    for k, v in sorted(raw.items()):
        if k in _NON_SEMANTIC_CLI_KEYS or callable(v):
            continue
        if k == "batch" and v is None:
            continue  # Preserve request hashes recorded before batch proposals existed.
        semantic[k] = v
    return hashlib.sha256(canonical(semantic).encode("utf-8")).hexdigest()


def _ledger_path():
    return os.path.join(core.ROOT, "idempotency_ledger.jsonl")


def _load_ledger():
    p = _ledger_path()
    out = {}
    if not os.path.isfile(p):
        return out
    try:
        with open(p, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if isinstance(rec, dict) and rec.get("tx_id"):
                    out[rec["tx_id"]] = rec
    except (OSError, json.JSONDecodeError):
        pass
    return out


def _record_ledger_entry(tx_id, req_hash, ev):
    p = _ledger_path()
    rec = {
        "tx_id": tx_id,
        "request_hash": req_hash,
        "event_id": ev.get("event_id") if isinstance(ev, dict) else None,
        "type": ev.get("type") if isinstance(ev, dict) else None,
        "subject": ev.get("subject") if isinstance(ev, dict) else None,
    }
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
    except OSError:
        pass


def get_active_tx_id():
    return _ACTIVE_TX_ID


@contextlib.contextmanager
def active_tx_id(tx_id):
    global _ACTIVE_TX_ID
    prev = _ACTIVE_TX_ID
    _ACTIVE_TX_ID = tx_id if tx_id else None
    try:
        yield
    finally:
        _ACTIVE_TX_ID = prev


def stamp_active_tx_id(event_list):
    """Attach active CLI tx_id to events in event_list if not already present."""
    tx = _ACTIVE_TX_ID
    if not tx or not event_list:
        return event_list
    out = []
    for idx, ev in enumerate(event_list):
        if isinstance(ev, dict) and not ev.get("tx_id"):
            ev = dict(ev)
            ev["tx_id"] = tx if len(event_list) == 1 else f"{tx}:{idx}"
        out.append(ev)
    return out


def check_tx_id_events(st, event_list):
    """Check event_list for tx_id replay or payload-hash conflict against st['events'].

    Returns:
      - list of existing events if ALL events in event_list are exact idempotent replays
      - None if no tx_id matched (caller should proceed with normal append)
    Raises:
      - IdempotencyConflictError if any tx_id already exists with a different payload hash
    """
    if not event_list:
        return None
    tx_events = [(idx, ev) for idx, ev in enumerate(event_list) if isinstance(ev, dict) and ev.get("tx_id")]
    if not tx_events:
        return None
    by_tx = {}
    for ex in (st.get("events") or []):
        etx = ex.get("tx_id")
        if etx:
            by_tx[etx] = ex

    matched = []
    for _, ev in tx_events:
        tx = ev["tx_id"]
        ex = by_tx.get(tx)
        if ex is None:
            continue
        ex_hash = event_payload_hash(ex)
        in_hash = event_payload_hash(ev)
        if ex_hash != in_hash:
            raise IdempotencyConflictError(tx, ex, ex_hash, in_hash)
        matched.append(ex)

    if matched and len(matched) == len(event_list):
        return matched
    if matched and len(matched) != len(event_list):
        first_tx = matched[0]["tx_id"]
        raise IdempotencyConflictError(
            first_tx, matched[0], event_payload_hash(matched[0]), event_payload_hash(event_list[0])
        )
    return None


def _emit_conflict(e):
    from .error_types import emit_error
    return emit_error(e, {
        "error": "idempotency_conflict",
        "tx_id": e.tx_id,
        "existing_event_id": e.existing_event_id,
        "existing_type": e.existing_type,
        "existing_subject": e.existing_subject,
        "existing_hash": e.existing_hash,
        "incoming_hash": e.incoming_hash,
        "hint": "Use a new --tx-id for a different payload, or retry the exact original payload.",
    }, conflict_exit=3)


def run_cli_with_tx_id(fn, args):
    """Invoke a CLI command handler with tx_id request-hash idempotency and structured error handling."""
    tx = getattr(args, "tx_id", None)
    dry_run = bool(getattr(args, "dry_run", False))
    try:
        if getattr(args, "cmd", None) == "propose" and getattr(args, "batch", None) is not None:
            return fn(args)
        if tx:
            req_hash = cli_request_hash(args)
            ledger = _load_ledger()
            st = None
            try:
                st = cached_state()
            except Exception:
                st = None
            existing_ev = None
            if st is not None:
                existing_ev = next((e for e in (st.get("events") or []) if e.get("tx_id") == tx), None)
            led_rec = ledger.get(tx)
            if existing_ev is not None:
                if led_rec is not None:
                    if led_rec.get("request_hash") != req_hash:
                        raise IdempotencyConflictError(tx, existing_ev, led_rec.get("request_hash", ""), req_hash)
                    print(json.dumps({
                        "ok": True,
                        "dry_run": dry_run,
                        "appended": False,
                        "idempotent_replay": True,
                        "event": existing_ev,
                    }, indent=2, ensure_ascii=False))
                    return 0
                # Legacy store event without ledger entry: fall through to event-level check
            with active_tx_id(tx):
                rc = fn(args)
            if rc == 0 and not dry_run:
                try:
                    st2 = cached_state()
                    ev2 = next((e for e in reversed(st2.get("events") or []) if e.get("tx_id") == tx), None)
                    if ev2 is not None:
                        _record_ledger_entry(tx, req_hash, ev2)
                except Exception:
                    pass
            return rc
        return fn(args)
    except IdempotencyConflictError as e:
        return _emit_conflict(e)
