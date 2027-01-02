
"""Classification and reporting of governance rejections and infrastructure failures."""
import functools
import json
import os
import re
import subprocess
import urllib.error
import sys
import time

RULE_RE = re.compile(r"\b(?:INV-\d+|FR-\d+|GATE|RULE|EXPERIMENTAL|Q[1-9])[.:][A-Za-z][A-Za-z0-9_-]*")

INFRA_EXITS = {
    "io": 4,
    "lock_timeout": 5,
    "parse": 6,
    "unexpected": 7,
}

# Legacy messages that describe file, parsing, lock, or transport failures.
_INFRA_PATTERNS = [
    ("lock_timeout", r"(?i)\block(?:ed)?\b.*\b(?:timed out|timeout)\b|\btimed out waiting for .*lock"),
    ("parse", r"(?i)\binvalid (?:--[\w-]+ )?JSON(?: argument| in| for)?\b|failed to parse --principals-file|\binvalid bundle_manifest\.json\b|\binvalid anchor JSON\b"),
    ("io", r"(?i)\b(?:source |artifact |batch ops |anchor |signing key |stamp )?file(?: '[^']*')? not found\b|file '[^']*' does not exist|\bpath not found:|\bbundle not found:|\bfailed to read manifest\.json\b|\bis unreadable or invalid JSON\b|authority_policy_file '[^']*' does not exist|principals-file '[^']*' does not exist|\bdeclared plugin not found:|\bfailed to load plugin\b|^sync: cannot reach peer\b"),
]

# Stable codes for legacy rejections whose messages predate bracketed rule codes.
LEGACY_RULES = []


def _map(code, pattern):
    LEGACY_RULES.append((code, re.compile(pattern, re.I | re.S)))


class InfraError(Exception):
    """Mixin-like marker; concrete errors subclass core.SotError for compatibility."""
    infra_type = "io"


_infra_classes = {}


def infra_error(message, kind="io"):
    from .core import SotError
    if not _infra_classes:
        class InfrastructureError(SotError, InfraError):
            def __init__(self, message, kind="io"):
                self.infra_type = kind
                super().__init__(message)
        _infra_classes["base"] = InfrastructureError
    return _infra_classes["base"](message, kind)


def is_infra_instance(exc):
    return isinstance(exc, InfraError)


def _classify_one(exc):
    if isinstance(exc, urllib.error.HTTPError) and exc.code in (400, 401, 403, 409, 422):
        return None
    if isinstance(exc, InfraError):
        return exc.infra_type
    if isinstance(exc, FileNotFoundError):
        return "io"
    if isinstance(exc, TimeoutError):
        return "lock_timeout" if "lock" in str(exc).lower() else "io"
    if isinstance(exc, (json.JSONDecodeError, UnicodeDecodeError)):
        return "parse"
    if isinstance(exc, (OSError, subprocess.SubprocessError)):
        return "io"
    return None


def infrastructure_type(exc):
    """Return an infrastructure subtype, or None for a governance/input rejection."""
    from .core import SotError
    seen = set()
    cur = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, urllib.error.HTTPError) and cur.code in (400, 401, 403, 409, 422):
            return None
        direct = _classify_one(cur)
        if direct:
            return direct
        msg = str(cur)
        for kind, pat in _INFRA_PATTERNS:
            if re.search(pat, msg):
                return kind
        nxt = cur.__cause__
        if nxt is None and not cur.__suppress_context__:
            nxt = cur.__context__
        # Wrapped context explains a SotError; avoid following unrelated context too far.
        if nxt is not None and not (isinstance(nxt, (OSError, json.JSONDecodeError, UnicodeDecodeError, InfraError, subprocess.SubprocessError))):
            nxt = cur.__cause__
        cur = nxt
        if cur is not None and not isinstance(cur, SotError) and _classify_one(cur) is None:
            break
    if not isinstance(exc, SotError):
        return "unexpected"
    return None


TYPE_CODES = {
    "RebaseConflictError": "GATE.rebase_conflict",
    "DeltaConflictError": "GATE.delta_conflict",
    "HeadConflictError": "GATE.head_conflict",
    "LeaseConflictError": "GATE.lease_conflict",
    "SubjectConflictError": "GATE.subject_conflict",
    "SchemaValidationError": "GATE.schema_validation_failed",
    "RequirementViolationError": "GATE.requirement_violation",
    "ChangeControlError": "GATE.change_control_violation",
    "AuthorityError": "GATE.authority_violation",
    "FieldProvenanceError": "GATE.field_provenance_violation",
    "IdempotencyConflictError": "GATE.idempotency_conflict",
    "CalibrationError": "GATE.calibration_violation",
}



MANUAL_RULES = [
    ("GATE.hold_seal_violation", r"hold/seal violation:"),
    ("GATE.verification_separation_of_duties", r"verification violation:.*separation of duties:"),
    ("GATE.verification_batch_changed", r"later events in the same batch change verification evidence"),
    ("GATE.verification_violation", r"verification violation:"),
    ("GATE.role_not_permitted", r"role '[^']*' is not permitted to"),
    ("GATE.unknown_role", r"\bunknown role\b"),
    ("GATE.unit_dimension_mismatch", r"cannot convert '[^']*' \([^)]*\) to '[^']*' \([^)]*\)|cannot convert absolute unit|set_aggregate incompatible dimensions|wrong dimension"),
    ("GATE.pressure_reference_required", r"cannot convert between gauge .* and absolute .* without a declared atm_ref"),
    ("GATE.authority_table_invalid", r"AUTHORITY_TABLE\[.*\] (?:unknown |invalid |.*must be bool)"),
    ("GATE.authority_violation", r"^authority policy violation on "),
    ("GATE.invalid_arguments", r"(?:: error: (?:the following arguments are required|unrecognized arguments|argument .*|invalid choice)|expected one argument)"),
    ("GATE.mcp_unknown_tool", r"^unknown tool:"),
    ("GATE.mcp_invalid_params", r"^Invalid params:"),
]
MANUAL_RULES.extend([
    ("GATE.remote_access_denied", r"^sync: peer .* returned HTTP (401|403)"),
    ("GATE.remote_request_rejected", r"^sync: peer .* returned HTTP (400|409|422)"),
])
MANUAL_RULES.append(("GATE.sandbox_path_escape", r"^path is outside the sandbox:"))
MANUAL_RULES.extend([
    ("GATE.declarative_invariant_violation", r"\binvariant \S+ \[[^\]]+\] on "),
    ("GATE.requirement_predicate_violation", r"\brequirement violation: "),
    ("GATE.plugin_capacity_nonpositive", r"capacity_kwh must be > 0"),
])
for _c, _p in MANUAL_RULES:
    _map(_c, _p)

_loaded = False
_auto = []


def _auto_rules(text):
    global _loaded
    if not _loaded:
        from pathlib import Path
        p = Path(__file__).with_name("legacy_rules.json")
        for code, pat in json.loads(p.read_text(encoding="utf-8")):
            _auto.append((code, re.compile(pat, re.S)))
        _loaded = True
    # Most specific (longest literal) templates are stored first.
    for code, pat in _auto:
        if pat.search(text):
            return code
    return None


def rule_codes(value):
    """Extract stable rule codes from an exception, message, or structured error."""
    if isinstance(value, BaseException):
        text = str(value)
    elif isinstance(value, (dict, list)):
        text = json.dumps(value, ensure_ascii=False)
    else:
        text = str(value or "")
    codes = []

    def add(c):
        if c and c not in codes:
            codes.append(c)

    for m in RULE_RE.finditer(text):
        add(m.group(0))
    for code, pat in LEGACY_RULES:
        if pat.search(text):
            add(code)
    if isinstance(value, BaseException):
        for cls in type(value).__mro__:
            if cls.__name__ in TYPE_CODES:
                add(TYPE_CODES[cls.__name__])
                break
    if not any(not c.startswith("GATE.") for c in codes):
        # Legacy errors carry stable codes derived from their specific message templates.
        source_text = text
        if isinstance(value, dict):
            pieces = []
            for k in ("error", "detail", "reason"):
                if isinstance(value.get(k), str):
                    pieces.append(value[k])
            for k in ("errors", "validation_errors", "violations"):
                if isinstance(value.get(k), list):
                    for item in value[k]:
                        if isinstance(item, str):
                            pieces.append(item)
                        elif isinstance(item, dict) and isinstance(item.get("message"), str):
                            pieces.append(item["message"])
            source_text = "\n".join(pieces)
        for piece in [source_text] + source_text.splitlines():
            piece = piece.strip()
            if piece.startswith("error: "):
                piece = piece[7:]
            piece = re.sub(r"^(?:evt-\d+:\s*)", "", piece)
            if piece:
                c = _auto_rules(piece)
                if c:
                    add(c)
    if isinstance(value, dict):
        structured = {
            "rebase_conflict": "GATE.rebase_conflict",
            "delta_conflict": "GATE.delta_conflict",
            "head_conflict": "GATE.head_conflict",
            "lease_conflict": "GATE.lease_conflict",
            "subject_conflict": "GATE.subject_conflict",
            "schema_validation_failed": "GATE.schema_validation_failed",
            "requirement_violation": "GATE.requirement_violation",
            "change_control_violation": "GATE.change_control_violation",
            "authority_violation": "GATE.authority_violation",
            "field_provenance_violation": "GATE.field_provenance_violation",
            "idempotency_conflict": "GATE.idempotency_conflict",
        }
        err = value.get("error")
        if isinstance(err, str):
            add(structured.get(err))
        for c in value.get("rule_codes") or []:
            add(c)
        add(value.get("rule_code") if isinstance(value.get("rule_code"), str) else None)
    def _rank(c):
        if c == "FR-22.human_principal_required": return 0
        if c.startswith(("INV-26.", "INV-25.", "INV-24.", "INV-23.")): return 1
        if c.startswith("FR-22.") and c != "FR-22.identity_binding": return 2
        if c.startswith(("INV-", "FR-")): return 3
        if c.startswith("GATE."): return 4
        return 5
    codes.sort(key=_rank)
    return codes


def describe(exc, conflict_exit=None):
    kind = infrastructure_type(exc)
    if kind:
        names = {
            "io": "INFRA.io_error",
            "lock_timeout": "INFRA.lock_timeout",
            "parse": "INFRA.parse_error",
            "unexpected": "INFRA.unexpected_error",
        }
        if isinstance(exc, FileNotFoundError) or (
            kind == "io" and re.search(r"(?i)not found|does not exist|no such file", str(exc))
        ):
            code = "INFRA.file_not_found"
        else:
            code = names[kind]
        msg = str(exc)
        if isinstance(exc, json.JSONDecodeError):
            msg = f"invalid JSON: {exc}"
        if kind == "unexpected":
            msg = f"{type(exc).__name__}: {exc}"
        return INFRA_EXITS[kind], {
            "ok": False,
            "error_class": "infrastructure",
            "error_type": kind,
            "error": msg,
            "rule_code": code,
            "rule_codes": [code],
            "exit_code": INFRA_EXITS[kind],
        }
    codes = rule_codes(exc)
    rc = conflict_exit or 2
    return rc, {
        "ok": False,
        "error_class": "rejected",
        "error": str(exc),
        "rule_code": codes[0] if codes else "GATE.invalid_request",
        "rule_codes": codes or ["GATE.invalid_request"],
        "exit_code": rc,
    }


import threading
_local = threading.local()


def emit_error(exc, payload=None, conflict_exit=None):
    rc, obj = describe(exc, conflict_exit=conflict_exit)
    if payload is not None:
        if obj["error_class"] == "rejected":
            merged = dict(payload)
            for k, v in obj.items():
                merged.setdefault(k, v)
            obj = merged
        else:
            # Preserve structured failure details without presenting them as a rejection.
            for k, v in payload.items():
                obj.setdefault(k, v)
    print(json.dumps(obj, indent=2, ensure_ascii=False), file=sys.stderr)
    _local.last = (rc, obj)
    return rc


def acquire_lock(lf, lock_path, fcntl):
    raw = os.environ.get("SOT_LOCK_TIMEOUT", "30")
    try:
        timeout = float(raw)
    except ValueError:
        raise infra_error(f"invalid SOT_LOCK_TIMEOUT value: {raw!r}", "unexpected")
    deadline = time.monotonic() + max(0.0, timeout)
    delay = 0.005
    while True:
        try:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if timeout < 0:
                fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
                return
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise infra_error(f"timed out after {timeout:g}s waiting for event-log lock: {lock_path}", "lock_timeout")
            time.sleep(min(delay, remaining))
            delay = min(delay * 2, 0.1)


def _parser_error(parser, message):
    if getattr(_local, "active", 0):
        emit_usage(f"{parser.prog}: error: {message}")
        parser.exit(2)
    return _original_parser_error(parser, message)


import argparse
_original_parser_error = argparse.ArgumentParser.error


def classified_cli(fn):
    @functools.wraps(fn)
    def wrapper(argv=None):
        previous = getattr(_local, "last", None)
        _local.last = None
        _local.active = getattr(_local, "active", 0) + 1
        if argparse.ArgumentParser.error is _original_parser_error:
            argparse.ArgumentParser.error = _parser_error
        try:
            return fn(argv)
        except argparse.ArgumentError as exc:
            return emit_usage(str(exc))
        except BrokenPipeError:
            raise
        except Exception as exc:
            return emit_error(exc)
        finally:
            _local.active -= 1
            if _local.active:
                _local.last = previous or _local.last
    return wrapper


def emit_usage(message):
    obj = {
        "ok": False,
        "error_class": "rejected",
        "error": message,
        "rule_code": "GATE.invalid_arguments",
        "rule_codes": ["GATE.invalid_arguments"],
        "exit_code": 2,
    }
    print(json.dumps(obj, indent=2, ensure_ascii=False), file=sys.stderr)
    _local.last = (2, obj)
    return 2


def last_error():
    return getattr(_local, "last", None)




def _text_infrastructure(text):
    for kind, pat in _INFRA_PATTERNS:
        if re.search(pat, text):
            return kind
    return None


def annotate_result(obj, rc):
    """Add classification to a command that returns an error instead of raising."""
    if rc == 0 or not isinstance(obj, dict):
        return obj
    if obj.get("error_class") in ("rejected", "infrastructure"):
        return dict(obj)
    out = dict(obj)
    if rc not in (2, 3) and rc not in INFRA_EXITS.values():
        # Exit 1 denotes diagnostic findings (stale stamps, validation findings, etc.).
        return out
    detail = []
    for k in ("error", "errors", "validation_errors"):
        v = out.get(k)
        if isinstance(v, str):
            detail.append(v)
        elif isinstance(v, list):
            detail.extend(str(x) for x in v)
    kind = _text_infrastructure("\n".join(detail))
    if rc in INFRA_EXITS.values():
        kind = next(k for k, v in INFRA_EXITS.items() if v == rc)
    if kind:
        name = {"io": "io_error", "lock_timeout": "lock_timeout", "parse": "parse_error", "unexpected": "unexpected_error"}[kind]
        _, failure = describe(infra_error("\n".join(detail), kind))
        failure.setdefault("original", None)
        failure.pop("original", None)
        out.update(failure)
        out.setdefault("rule_code", "INFRA." + name)
        return out
    codes = rule_codes(out)
    if not codes and out.get("schema_errors"):
        codes = ["GATE.schema_validation_failed"]
    if not codes and out.get("calc_failures"):
        codes = ["GATE.calculation_failed"]
    out.update(error_class="rejected", rule_code=codes[0] if codes else "GATE.invalid_request",
               rule_codes=codes or ["GATE.invalid_request"], exit_code=rc)
    return out


_forwarded = {}


def forwarded_error(text, rc):
    from .core import SotError
    if not _forwarded:
        class ForwardedError(SotError):
            def __init__(self, text, rc):
                self.rc = rc
                super().__init__(text)
        _forwarded["cls"] = ForwardedError
    return _forwarded["cls"](text, rc)


def lean_error(name, exc):
    if _forwarded and isinstance(exc, _forwarded["cls"]):
        try:
            parsed = json.loads(str(exc))
        except ValueError:
            parsed = None
        if isinstance(parsed, dict) and parsed.get("error_class"):
            out = {"ok": False, "tool": name, "error": str(exc)}
            for k in ("error_class", "error_type", "rule_code", "rule_codes", "exit_code"):
                if k in parsed:
                    out[k] = parsed[k]
            return out
        out = annotate_result({"ok": False, "tool": name, "error": str(exc), "exit_code": exc.rc}, exc.rc)
        return out
    rc, out = describe(exc)
    out["tool"] = name
    return out


def protocol_error_data(code, message):
    if code == -32700:
        return {"error_class": "infrastructure", "error_type": "parse", "error": message,
                "rule_code": "INFRA.parse_error", "rule_codes": ["INFRA.parse_error"], "exit_code": 6}
    if code == -32603:
        from .core import SotError
        rc, out = describe(RuntimeError(message))
        return {k: v for k, v in out.items() if k != "ok"}
    codes = rule_codes(message)
    if not codes:
        codes = [{-32600: "GATE.mcp_invalid_request", -32601: "GATE.mcp_method_not_found",
                  -32602: "GATE.mcp_invalid_params"}.get(code, "GATE.mcp_request_rejected")]
    return {"error_class": "rejected", "rule_code": codes[0], "rule_codes": codes, "exit_code": 2}


def classified_mcp(fn):
    @functools.wraps(fn)
    def wrapper(msg, *args, **kwargs):
        try:
            return fn(msg, *args, **kwargs)
        except Exception as exc:
            rc, out = describe(exc)
            rid = msg.get("id") if isinstance(msg, dict) else None
            data = {k: v for k, v in out.items() if k != "ok"}
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32603, "message": str(exc), "data": data}}, []
    return wrapper
