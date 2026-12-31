
"""Shared assertions for expected rejections at the Python, CLI, and MCP boundaries."""
import json
import re
import os
import subprocess
import sys

from sot_pkg.core import SotError
from sot_pkg.error_types import infrastructure_type, rule_codes, RULE_RE


def _expected(codes):
    if len(codes) == 1 and isinstance(codes[0], (tuple, list, set)):
        codes = tuple(codes[0])
    if not codes or any(not isinstance(c, str) or not RULE_RE.fullmatch(c) for c in codes):
        raise AssertionError(f"assertRejection requires explicit rule code(s), got {codes!r}")
    if any(c == "GATE.invalid_request" for c in codes):
        raise AssertionError("GATE.invalid_request is not a specific rule code")
    return tuple(codes)


def _check(tc, actual, expected, detail, msg=None):
    tc.assertTrue(
        any(c in actual for c in expected),
        msg or f"Expected rejection rule {' or '.join(expected)}; got {actual or 'no rule code'}. Details: {detail}",
    )


def _parse_objects(text):
    text = (text or "").strip()
    if not text:
        return []
    try:
        obj = json.loads(text)
        return [obj] if isinstance(obj, dict) else []
    except (ValueError, TypeError):
        pass
    out = []
    dec = json.JSONDecoder()
    i = 0
    while i < len(text):
        j = text.find("{", i)
        if j < 0:
            break
        try:
            obj, end = dec.raw_decode(text, j)
            if isinstance(obj, dict):
                out.append(obj)
            i = end
        except ValueError:
            i = j + 1
    return out


def _expand(value, depth=0):
    """Flatten CLI results and MCP envelopes into objects and text."""
    if depth > 8:
        return [], []
    if value is None:
        return [], []
    if isinstance(value, subprocess.CompletedProcess):
        objs, texts = [], []
        for part in (value.stderr, value.stdout):
            if isinstance(part, bytes):
                part = part.decode("utf-8", "replace")
            o, t = _expand(part or "", depth + 1)
            objs += o
            texts += t
        return objs, texts
    if isinstance(value, str):
        parsed = _parse_objects(value)
        objs, texts = [], [value]
        for p in parsed:
            o, t = _expand(p, depth + 1)
            objs += o
            texts += [x for x in t if x != value]
        return objs, texts
    if isinstance(value, (tuple, list)):
        objs, texts = [], []
        for part in value:
            o, t = _expand(part, depth + 1)
            objs += o
            texts += t
        return objs, texts
    if isinstance(value, dict):
        objs, texts = [value], []
        for k, v in value.items():
            if k in ("content", "text", "result", "error", "stdout", "stderr", "data"):
                o, t = _expand(v, depth + 1)
                objs += o
                texts += t
        return objs, texts
    return [], [str(value)]


def assert_rejected_result(tc, result, *codes, msg=None, returncode=None, expected_exit=None):
    """Assert a CLI/MCP result failed because of one of the specified rule codes."""
    expected = _expected(codes)
    rc = returncode
    if isinstance(result, subprocess.CompletedProcess):
        rc = result.returncode
    elif isinstance(result, tuple) and result and isinstance(result[0], int) and not isinstance(result[0], bool):
        rc = result[0]
    objs, texts = _expand(result)
    detail = "\n".join(texts) or json.dumps(objs, ensure_ascii=False, default=str)

    if rc is not None:
        tc.assertIn(rc, (2, 3), msg or f"Expected a rejection exit code (2 or 3), got {rc}. Details: {detail}")
    for o in objs:
        if o.get("error_class") == "infrastructure":
            tc.fail(msg or f"Infrastructure failure is not a governance rejection: {detail}")
    if isinstance(result, dict):
        nested = result.get("result", result)
        if isinstance(nested, dict) and ("isError" in nested or "error" in result):
            tc.assertTrue(
                bool(nested.get("isError")) or "error" in result,
                msg or f"Expected MCP rejection, got success: {detail}",
            )
        elif "exit_code" in result:
            tc.assertIn(result["exit_code"], (2, 3), msg or f"Expected rejection: {detail}")
        elif result.get("ok") is True:
            tc.fail(msg or f"Expected rejection, got success: {detail}")

    if expected_exit is not None:
        actual_exit = rc
        if actual_exit is None:
            actual_exit = next((o["exit_code"] for o in objs if "exit_code" in o), None)
        tc.assertEqual(actual_exit, expected_exit, msg or f"Expected exit {expected_exit}, got {actual_exit}. Details: {detail}")
    actual = []
    for o in objs:
        for c in rule_codes(o):
            if c not in actual:
                actual.append(c)
    if not objs:
        actual = rule_codes(detail)
    if rc is None:
        failed = any(o.get("isError") is True or o.get("ok") is False or
                     (isinstance(o.get("error"), (str, dict)) and bool(o.get("error"))) for o in objs)
        tc.assertTrue(failed, msg or f"Expected a rejected result, got: {detail}")
    _check(tc, actual, expected, detail, msg)
    return result


class assertRejected(object):
    """Context manager requiring a governance rejection with a specific rule code.

    Usage:
        with assertRejected(self, "INV-08.certificate_hash_reused") as ctx:
            commit(...)
    """

    def __init__(self, tc, *codes, exc_type=SotError, msg=None, legacy_regex=None):
        self.tc = tc
        if len(codes) >= 1:
            pass
        self.codes = _expected(codes)
        self.exc_type = exc_type
        self.msg = msg
        self.legacy_regex = legacy_regex
        self.exception = None

    def __enter__(self):
        return self

    def __exit__(self, et, ev, tb):
        if et is None:
            self.tc.fail(self.msg or f"Expected rejection {' or '.join(self.codes)}, but the operation succeeded")
        if issubclass(et, (KeyboardInterrupt, SystemExit)):
            return False
        self.exception = ev
        try:
            kind = infrastructure_type(ev)
        except Exception:
            kind = "unexpected"
        # Invalid static authority-table entries are deliberate validation rejections.
        if (kind == "unexpected" and type(ev) is ValueError and self.exc_type is ValueError
                and re.match(r"AUTHORITY_TABLE\[", str(ev))):
            kind = None
        if kind:
            raise AssertionError(
                self.msg or f"Infrastructure failure ({kind}) is not rejection {' or '.join(self.codes)}: {type(ev).__name__}: {ev}"
            ) from ev
        if not isinstance(ev, self.exc_type):
            return False
        _check(self.tc, rule_codes(ev), self.codes, str(ev), self.msg)
        if self.legacy_regex:
            self.tc.assertRegex(str(ev), self.legacy_regex)
        return True


def assert_legitimate_write(tc, store, principals_file=None, token="tok-human-admin", actor="human.admin", role="admin"):
    """Commit an independent preliminary entity through the CLI in the same store."""
    from pathlib import Path
    import uuid
    repo = Path(__file__).resolve().parent.parent
    store = Path(store)
    subject = "system.positive_control_" + uuid.uuid4().hex[:8]
    cmd = [sys.executable, str(repo / "sot.py"), "--root", str(store)]
    if principals_file is not None:
        cmd += ["--principals-file", str(principals_file), "--principal-token", token]
    cmd += [
        "propose", "--type", "entity.created", "--subject", subject,
        "--kind", "system", "--title", "Positive control",
        "--role", role, "--actor", actor, "--status", "Preliminary",
        "--data", json.dumps({"description": "Legitimate control write"}),
        "--rationale", "Confirm a legitimate write succeeds in the same store",
        "--evidence", "statement:positive control",
    ]
    log = store / "events" / "events.jsonl"
    before = log.read_bytes() if log.exists() else b""
    result = subprocess.run(cmd, cwd=str(repo), capture_output=True, text=True)
    tc.assertEqual(result.returncode, 0, result.stdout + result.stderr)
    after = log.read_bytes()
    tc.assertTrue(after.startswith(before) and len(after) > len(before), "Control write did not append an event")
    tc.assertIn(subject, after[len(before):].decode("utf-8"))
    return result
