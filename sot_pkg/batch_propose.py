"""Ordered, fully gated, atomic proposals from JSONL."""
import contextlib
import contextvars
import copy
import io
import json
import os

from . import core
from .core import SotError

_STAGED = contextvars.ContextVar("sot_staged_proposal_batch", default=None)

_DEFAULTS = {
    "type": None, "subject": None, "actor": None, "rationale": None, "status": None,
    "input_set": None, "kind": None, "title": None, "data": None, "payload": None,
    "change_request": None, "field_provenance": None, "conflict_resolution": None,
    "supersedes_calc": None, "posture": "governing", "unset": None,
    "evidence": [], "parents": [], "inherit_bindings": False,
    "expected_head": None, "expected_subject_version": None,
    "strict": False, "respect_leases": False,
    "effective_at": None, "effective_until": None, "instrument": None,
}
_JSON_FIELDS = {"data", "payload", "field_provenance", "conflict_resolution"}


def staged_state():
    batch = _STAGED.get()
    if batch is not None and batch["root"] == core.ROOT:
        return batch["state"]
    return None


def staged_commit(event_list, expected_head=None, expected_subject_versions=None,
                  dry_run=False, is_import=False, preserve_sealed=False):
    batch = _STAGED.get()
    if batch is None or batch["root"] != core.ROOT:
        return None
    from .commit_gate import prepare_and_gate_events
    index = batch["index"]
    prepared = []
    for sub, ev in enumerate(event_list):
        ev = dict(ev)
        tx = f"{batch['prefix']}:{index}"
        ev["tx_id"] = tx if sub == 0 else f"{tx}:{sub}"
        ev["batch_tx_prefix"] = batch["prefix"]
        ev["batch_request_hash"] = batch["request_hash"]
        prepared.append(ev)
    seen = batch["tx_ids"]
    for ev in prepared:
        if ev["tx_id"] in seen:
            raise SotError(f"[GATE.batch_tx_conflict] tx_id '{ev['tx_id']}' already exists")
    sealed, state = prepare_and_gate_events(
        batch["state"], prepared,
        expected_head=expected_head,
        expected_subject_versions=expected_subject_versions,
        is_import=is_import,
        preserve_sealed=preserve_sealed,
    )
    batch["state"] = state
    batch["events"].extend(sealed)
    for ev in sealed:
        seen.add(ev["tx_id"])
    return sealed


def _read_batch(raw):
    if isinstance(raw, str):
        if raw.startswith("@"):
            try:
                with open(raw[1:], encoding="utf-8") as f:
                    text = f.read()
            except OSError as exc:
                raise SotError(f"[GATE.batch_invalid] cannot read batch file: {exc}")
        else:
            text = raw
        stripped = text.lstrip()
        if stripped.startswith("["):
            try:
                items = json.loads(text)
            except json.JSONDecodeError as exc:
                raise SotError(f"[GATE.batch_invalid] invalid batch JSON: {exc}")
        else:
            items = []
            for lineno, line in enumerate(text.splitlines(), 1):
                if not line.strip():
                    continue
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise SotError(f"[GATE.batch_invalid] line {lineno}: invalid JSON: {exc}")
    else:
        items = raw
    if not isinstance(items, list) or not items:
        raise SotError("[GATE.batch_invalid] --batch requires a non-empty JSONL file or JSON array")
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            raise SotError(f"[GATE.batch_invalid] batch item {i} must be a JSON object")
    return items


def run_batch(a, propose):
    from .snapshots import cached_state, check_expected_head_state
    from .idempotency import IdempotencyConflictError, active_tx_id

    core.check_role(a.role, "propose")
    if a.type or a.subject:
        raise SotError("[GATE.batch_invalid] --batch cannot be combined with --type or --subject; put those fields in each batch item")
    for field in ("data", "payload", "kind", "title", "expected_subject_version"):
        if getattr(a, field, None) not in (None, ""):
            raise SotError(f"[GATE.batch_invalid] --batch cannot be combined with item-specific {field}")

    items = _read_batch(a.batch)
    request = {
        "items": items,
        "role": a.role,
        "actor": a.actor,
    }
    for field in _DEFAULTS:
        if field in ("type", "subject", "actor") or field in ("data", "payload", "kind", "title"):
            continue
        default = _DEFAULTS[field]
        value = getattr(a, field, default)
        if value != default and value not in (None, [], ""):
            request[field] = value
    # The expected head is a concurrency guard, not part of the requested content.
    request.pop("expected_head", None)
    request_hash = core.sha(request)
    prefix = getattr(a, "tx_id", None) or ("batch-" + request_hash[:24])
    if not isinstance(prefix, str) or not prefix.strip():
        raise SotError("[GATE.batch_invalid] --tx-id must be a non-empty string")

    with core.log_write_lock():
        base = cached_state()
        existing = core.ensure_events(base)
        previous = [ev for ev in existing if ev.get("batch_tx_prefix") == prefix]
        if previous:
            if any(ev.get("batch_request_hash") != request_hash for ev in previous):
                raise IdempotencyConflictError(prefix, previous[0], previous[0].get("batch_request_hash") or "", request_hash)
            print(json.dumps({
                "ok": True, "dry_run": bool(a.dry_run), "appended": False,
                "idempotent_replay": True, "tx_id": prefix,
                "count": len(previous), "events": previous,
            }, indent=2, ensure_ascii=False))
            return 0

        check_expected_head_state(base, getattr(a, "expected_head", None))
        tx_ids = {ev.get("tx_id") for ev in existing if ev.get("tx_id")}
        if prefix in tx_ids:
            raise SotError(f"[GATE.batch_tx_conflict] tx_id '{prefix}' already exists")
        batch = {
            "root": core.ROOT, "state": base, "events": [], "prefix": prefix,
            "request_hash": request_hash, "index": 0, "tx_ids": tx_ids,
        }
        warnings = []
        token = _STAGED.set(batch)
        try:
            with active_tx_id(None):
                for index, item in enumerate(items, 1):
                    batch["index"] = index
                    try:
                        unknown = set(item) - set(_DEFAULTS) - {"role"}
                        if unknown:
                            raise SotError(f"[GATE.batch_invalid] unsupported field(s): {', '.join(sorted(unknown))}")
                        if "role" in item and item["role"] != a.role:
                            raise SotError("[GATE.batch_invalid] item role must match the batch --role")
                        child = copy.copy(a)
                        for field, default in _DEFAULTS.items():
                            outer = getattr(a, field, default)
                            fallback = default if outer is None else outer
                            setattr(child, field, copy.deepcopy(item.get(field, fallback)))
                        child.batch = None
                        child.tx_id = None
                        child.dry_run = False
                        child.expected_head = item.get("expected_head")
                        for field in ("type", "subject", "rationale"):
                            if not isinstance(getattr(child, field), str) or not getattr(child, field).strip():
                                raise SotError(f"[GATE.batch_invalid] missing required field '{field}'")
                        for field in _JSON_FIELDS:
                            value = item.get(field)
                            if value is not None:
                                if not isinstance(value, dict):
                                    raise SotError(f"[GATE.batch_invalid] '{field}' must be a JSON object")
                        for field in ("evidence", "parents"):
                            value = getattr(child, field)
                            if field == "evidence" and isinstance(value, (str, dict)):
                                value = [value]
                            if not isinstance(value, list):
                                raise SotError(f"[GATE.batch_invalid] '{field}' must be a list")
                            setattr(child, field, value)
                        captured = io.StringIO()
                        with contextlib.redirect_stdout(captured):
                            rc = propose(child)
                        if rc not in (None, 0):
                            raise SotError(f"[GATE.batch_rejected] proposal returned exit code {rc}")
                        output = captured.getvalue().strip()
                        if output:
                            result = json.loads(output)
                            for key in ("requirement_warnings", "provenance_warnings"):
                                if result.get(key):
                                    warnings.append({"item": index, key: result[key]})
                    except Exception as exc:
                        if getattr(exc, "args", None) and isinstance(exc.args[0], str):
                            exc.args = (f"{exc.args[0]} (batch item {index}; batch not written)",) + tuple(exc.args[1:])
                        raise
        except BaseException:
            from .snapshots import invalidate_state_cache
            invalidate_state_cache()
            raise
        finally:
            _STAGED.reset(token)

        if not a.dry_run:
            from .commit_gate import commit_batch_locked
            commit_token = _STAGED.set(batch)
            try:
                commit_batch_locked()
            finally:
                _STAGED.reset(commit_token)
        out = {
            "ok": True, "dry_run": bool(a.dry_run), "appended": not a.dry_run,
            "idempotent_replay": False, "tx_id": prefix,
            "count": len(batch["events"]), "events": batch["events"],
        }
        if warnings:
            out["warnings"] = warnings
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0


def configure_parser(parser):
    parser.add_argument("--batch", default=None, help="atomic batch: @file.jsonl containing one proposal object per line; --tx-id is the shared idempotency prefix")
    for action in parser._actions:
        if action.dest in ("type", "subject", "rationale"):
            action.required = False


def validate_cli_args(args, parser):
    if getattr(args, "cmd", None) == "propose" and not getattr(args, "batch", None):
        missing = [name for name in ("type", "subject", "rationale") if not getattr(args, name, None)]
        if missing:
            parser.error("the following arguments are required: " + ", ".join("--" + name for name in missing))
