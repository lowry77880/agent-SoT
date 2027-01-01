"""Zero-dependency Python stdlib JSON-RPC 2.0 stdio MCP server for agent-SoT.

Exposes the exact tool contract returned by `sot.py schema --json` over stdio MCP.
Usage:
    python3 sot.py [--root <dir>] mcp
"""
import contextlib; import io; from .mcp_parity import translating as _translating
import json; import os
import sys
import threading
import urllib.parse

from . import core
from .error_types import annotate_result as _annotate, classified_mcp as _classified_mcp, describe as _describe, forwarded_error as _forwarded_error, lean_error as _lean_error, protocol_error_data as _protocol_data  # noqa: E402
from .core import _get_path, archive_dir, cached_state, default_input_set, ensure_events, leases_path, list_leases, hydrate_binding, manifest, open_issues, read_json, resolve, resolve_requirement, state_head, verify_checkpoints
from .views import build_index, render
from .schema_check import build_mcp_tools

PROTOCOL_VERSION = "2024-11-05"

def _add_opt(argv, flag, val):
    if val is None:
        return
    if isinstance(val, bool):
        if val:
            argv.append(flag)
    elif isinstance(val, (dict, list)):
        argv.extend([flag, json.dumps(val, ensure_ascii=False)])
    else:
        argv.extend([flag, str(val)])

def _add_rep(argv, flag, vals):
    if not vals:
        return
    for v in vals:
        argv.extend([flag, str(v)])

@_translating
def _tool_args_to_argv(name, args):
    """Translate an MCP tool call (name, arguments) into sot_pkg.cli.main argv."""
    from .pid_mcp import pid_tool_args_to_argv; from .phase3_mcp import phase3_tool_args_to_argv
    _v3 = pid_tool_args_to_argv(name, args) or phase3_tool_args_to_argv(name, args)
    if _v3 is not None: return _v3
    a = args if isinstance(args, dict) else {}
    argv = [name]

    if name == "discover":
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--all", bool(a.get("all", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "delta":
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--full-provenance", bool(a.get("full_provenance", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "read":
        if a.get("target"):
            argv.append(str(a["target"]))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--purpose", a.get("purpose"))
        _add_opt(argv, "--normalized", bool(a.get("normalized", False))); _add_opt(argv, "--as-of", a.get("as_of")); _add_opt(argv, "--effective-at", a.get("effective_at")); _add_opt(argv, "--stage", a.get("stage")); _add_opt(argv, "--read-mode", a.get("read_mode")); _add_opt(argv, "--compact", bool(a.get("compact", False)))
    elif name == "query":
        _add_opt(argv, "--kind", a.get("kind"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--status", a.get("status"))
        _add_opt(argv, "--id-prefix", a.get("id_prefix"))
        _add_opt(argv, "--active-only", bool(a.get("active_only", False)))
        _add_rep(argv, "--where", a.get("where"))
        if a.get("fields"):
            f = a["fields"]
            _add_opt(argv, "--fields", ",".join(f) if isinstance(f, list) else str(f))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--purpose", a.get("purpose")); _add_opt(argv, "--read-mode", a.get("read_mode"))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "propose":
        _add_opt(argv, "--type", a.get("type")); _add_opt(argv, "--batch", a.get("batch"))
        _add_opt(argv, "--change-request", a.get("change_request_ref") or a.get("change_request"))
        _add_opt(argv, "--subject", a.get("subject"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--status", a.get("status"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--kind", a.get("kind"))
        _add_opt(argv, "--title", a.get("title"))
        _add_opt(argv, "--data", a.get("data"))
        _add_opt(argv, "--payload", a.get("payload"))
        _add_opt(argv, "--field-provenance", a.get("field_provenance"))
        _add_opt(argv, "--unset", a.get("unset"))
        _add_rep(argv, "--evidence", [json.dumps(e) if isinstance(e, dict) else e for e in (a.get("evidence") or [])])
        _add_rep(argv, "--parent", a.get("parents"))
        _add_opt(argv, "--inherit-bindings", bool(a.get("inherit_bindings", False)))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        esv_val = a.get("expected_subject_version") if a.get("expected_subject_version") is not None else (a.get("expected_version") if a.get("expected_version") is not None else a.get("if_match"))
        if esv_val is not None:
            _add_opt(argv, "--expected-subject-version", int(esv_val))
        _add_opt(argv, "--strict", bool(a.get("strict", False)))
        for _k in ("effective_at", "effective_until", "instrument", "tx_id"): _add_opt(argv, "--" + _k.replace("_", "-"), a.get(_k))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False))); _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
    elif name == "bind-calc":
        _add_opt(argv, "--id", a.get("id"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--tool", a.get("tool"))
        _add_opt(argv, "--tool-version", a.get("tool_version")); _add_opt(argv, "--calculator-id", a.get("calculator_id")); _add_opt(argv, "--calculator-version", a.get("calculator_version")); _add_opt(argv, "--code-sha256", a.get("code_sha256")); _add_opt(argv, "--calc-inputs", json.dumps(a["calc_inputs"]) if isinstance(a.get("calc_inputs"), dict) else a.get("calc_inputs")); _add_opt(argv, "--case-set", a.get("case_set")); _add_opt(argv, "--envelope-rules", json.dumps(a["envelope_rules"]) if isinstance(a.get("envelope_rules"), dict) else a.get("envelope_rules"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--purpose", a.get("purpose"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_rep(argv, "--input", a.get("input"))
        _add_rep(argv, "--expect", a.get("expect"))
        _add_opt(argv, "--result", a.get("result"))
        for f, k in (("--input-contracts", "input_contracts"), ("--output-contract", "output_contract")):
            if a.get(k) is not None: _add_opt(argv, f, json.dumps(a[k]) if isinstance(a[k], dict) else a[k])
        _add_opt(argv, "--status", a.get("status"))
        _add_rep(argv, "--evidence", [json.dumps(e) if isinstance(e, dict) else e for e in (a.get("evidence") or [])])
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        if a.get("expected_subject_version") is not None:
            _add_opt(argv, "--expected-subject-version", int(a["expected_subject_version"]))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
    elif name == "recompute":
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--binding", a.get("binding"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--status", a.get("status"))
        _add_opt(argv, "--force", bool(a.get("force", False)))
        if a.get("jobs") is not None:
            _add_opt(argv, "--jobs", int(a["jobs"]))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
    elif name == "simulate":
        _add_opt(argv, "--patch", a.get("patch"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--commit", bool(a.get("commit", False)))
        _add_opt(argv, "--allow-warnings", bool(a.get("allow_warnings", False)))
        _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
        if a.get("jobs") is not None:
            _add_opt(argv, "--jobs", int(a["jobs"]))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        if isinstance(a.get("expected_subject_versions"), dict):
            for sk, sv in a["expected_subject_versions"].items():
                if sv is not None:
                    argv.extend(["--expected-subject-version", f"{sk}={int(sv)}"])
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "compare":
        if a.get("set_a") is not None:
            argv.append(str(a["set_a"]))
        if a.get("set_b") is not None:
            argv.append(str(a["set_b"]))
        _add_opt(argv, "--only-shared", bool(a.get("only_shared", False)))
        if a.get("calcs"):
            c = a["calcs"]
            _add_opt(argv, "--calcs", ",".join(c) if isinstance(c, list) else str(c))
        if a.get("fields"):
            f = a["fields"]
            _add_opt(argv, "--fields", ",".join(f) if isinstance(f, list) else str(f))
        _add_opt(argv, "--format", a.get("format", "json"))
    elif name == "view":
        if a.get("name") is not None:
            argv.append(str(a["name"]))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--format", a.get("format"))
        _add_opt(argv, "--full", bool(a.get("full", False))); _add_opt(argv, "--as-of", a.get("as_of")); _add_opt(argv, "--effective-at", a.get("effective_at"))
        if not a.get("write", False): argv.append("--no-write")
    elif name == "validate":
        _add_opt(argv, "--strict", bool(a.get("strict", False))); _add_opt(argv, "--since", a.get("since")); _add_opt(argv, "--as-of", a.get("as_of")); _add_opt(argv, "--effective-at", a.get("effective_at")); _add_opt(argv, "--verify-artifacts", bool(a.get("verify_artifacts", False))); _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "check-stale":
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--active-only", bool(a.get("active_only", False)))
    elif name == "snapshot":
        _add_opt(argv, "--clear", bool(a.get("clear", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "checkpoint":
        _add_opt(argv, "--verify", bool(a.get("verify", False)))
        _add_opt(argv, "--rotate", bool(a.get("rotate", False)))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "lease":
        _add_opt(argv, "--subject", a.get("subject"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        if a.get("ttl") is not None:
            _add_opt(argv, "--ttl", str(a["ttl"]))
        _add_opt(argv, "--purpose", a.get("purpose"))
        _add_opt(argv, "--force", bool(a.get("force", False)))
        _add_opt(argv, "--list", bool(a.get("list", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "release":
        _add_opt(argv, "--subject", a.get("subject"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--force", bool(a.get("force", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "export-delta":
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--out", a.get("out"))
    elif name == "lineage":
        argv.append(str(a.get("subject", "")))
        if a.get("depth") is not None:
            _add_opt(argv, "--depth", str(a["depth"]))
        _add_opt(argv, "--direction", a.get("direction"))
        _add_opt(argv, "--include-retired", bool(a.get("include_retired", False)))
        _add_opt(argv, "--no-events", bool(a.get("no_events", False)))
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--format", a.get("format"))
        _add_opt(argv, "--role", a.get("role"))
    elif name == "import-delta":
        d = a.get("delta")
        _add_opt(argv, "--delta", json.dumps(d) if isinstance(d, dict) else d)
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        _add_opt(argv, "--rebase", bool(a.get("rebase", False)))
    elif name == "export-bundle":
        _add_opt(argv, "--out", a.get("out"))
        _add_opt(argv, "--no-snapshot", bool(a.get("no_snapshot", False)))
        _add_opt(argv, "--no-calcs", bool(a.get("no_calcs", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "import-bundle":
        _add_opt(argv, "--bundle", a.get("bundle"))
        _add_opt(argv, "--dest", a.get("dest"))
        _add_opt(argv, "--verify-only", bool(a.get("verify_only", False)))
        _add_opt(argv, "--overwrite", bool(a.get("overwrite", False)))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "baseline":
        act = a.get("action", "list")
        argv.append(act)
        if act in ("create", "drift") and a.get("id"):
            argv.append(str(a["id"]))
        if act == "create":
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--rationale", a.get("rationale"))
            _add_opt(argv, "--title", a.get("title"))
            _add_opt(argv, "--description", a.get("description"))
            _add_opt(argv, "--input-set", a.get("input_set"))
            _add_opt(argv, "--change-control", a.get("change_control"))
            _add_opt(argv, "--kinds", a.get("kinds"))
            _add_opt(argv, "--fields", a.get("fields"))
            _add_opt(argv, "--expected-head", a.get("expected_head"))
            _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        else:
            _add_opt(argv, "--json", True)
    elif name == "cr":
        act = a.get("action", "list")
        argv.append(act)
        if act in ("create", "assess", "transition") and a.get("id"):
            argv.append(str(a["id"]))
        if act == "list":
            _add_opt(argv, "--status", a.get("status"))
            _add_opt(argv, "--json", True)
        else:
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--rationale", a.get("rationale"))
            if act == "create":
                _add_opt(argv, "--title", a.get("title"))
                _add_opt(argv, "--targets", a.get("targets"))
            elif act == "transition":
                _add_opt(argv, "--to", a.get("to"))
            _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
    elif name == "approve":
        argv.append(str(a.get("subject", "")))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--decision", a.get("decision"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--scope", a.get("scope"))
        _add_opt(argv, "--conditions", a.get("conditions"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
    elif name == "impact":
        argv.append(str(a.get("subject", "")))
        _add_opt(argv, "--field", a.get("field"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--json", True)
    elif name == "confirm-suspect":
        argv.append(str(a.get("subject", "")))
        _add_opt(argv, "--source", a.get("source"))
        _add_opt(argv, "--revision", a.get("revision"))
        _add_opt(argv, "--field", a.get("field"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
    elif name == "waiver":
        action = str(a.get("action", "list"))
        argv.append(action)
        if action in ("grant", "close") and a.get("id"):
            argv.append(str(a["id"]))
        if action == "grant":
            _add_opt(argv, "--requirement", a.get("requirement"))
            if a.get("targets") is not None:
                tval = json.dumps(a["targets"]) if isinstance(a["targets"], (list, dict)) else str(a["targets"])
                _add_opt(argv, "--targets", tval)
            _add_opt(argv, "--subject", a.get("subject"))
            _add_opt(argv, "--field", a.get("field"))
            if a.get("cases") is not None:
                _add_opt(argv, "--cases", ",".join(a["cases"]) if isinstance(a["cases"], list) else str(a["cases"]))
            if a.get("basis") is not None:
                _add_opt(argv, "--basis", json.dumps(a["basis"]) if isinstance(a["basis"], dict) else str(a["basis"]))
            if a.get("conditions") is not None:
                _add_opt(argv, "--conditions", ",".join(a["conditions"]) if isinstance(a["conditions"], list) else str(a["conditions"]))
            if a.get("text_conditions") is not None:
                _add_opt(argv, "--text-conditions", ",".join(a["text_conditions"]) if isinstance(a["text_conditions"], list) else str(a["text_conditions"]))
            _add_opt(argv, "--residual-risk", a.get("residual_risk"))
            _add_opt(argv, "--expires-at", a.get("expires_at"))
            _add_opt(argv, "--review-by", a.get("review_by"))
            _add_opt(argv, "--requested-by", a.get("requested_by"))
            _add_opt(argv, "--approval-ref", a.get("approval_ref"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--rationale", a.get("rationale"))
            _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        elif action == "close":
            _add_opt(argv, "--fixing-cr", a.get("fixing_cr"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--rationale", a.get("rationale"))
            _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        elif action == "list":
            _add_opt(argv, "--eval-time", a.get("eval_time"))
            _add_opt(argv, "--json", True)
    elif name == "schema":
        _add_opt(argv, "--op", a.get("op")); _add_opt(argv, "--event", a.get("event")); _add_opt(argv, "--full", bool(a.get("full", False))); _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name in ("define-unit", "migrate-units"):
        if name == "define-unit": argv.append(str(a.get("unit", "")))
        for k in ("dimension", "scale", "si_unit", "offset", "kind", "ref", "aliases", "entity", "role", "actor", "rationale"): _add_opt(argv, "--" + k.replace("_", "-"), a.get(k))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
    else:
        from .cli_artifacts import dispatch_artifact_mcp_tool
        _art = dispatch_artifact_mcp_tool(name, a)
        if _art is not None: return _art
        from .cli_review import build_review_mcp_argv; _rev = build_review_mcp_argv(name, a, _add_opt)
        if _rev is not None: return _rev
        from .cli_lifecycle import build_lifecycle_mcp_argv; return build_lifecycle_mcp_argv(name, a, _add_opt)
    return argv

class _ThreadLocalStream:
    """Thread-local proxy for sys.stdout / sys.stderr so concurrent _invoke_tool calls never cross-talk."""

    def __init__(self, fallback):
        self._fallback = fallback
        self._local = threading.local()

    def _target(self):
        return getattr(self._local, "stream", None) or self._fallback

    def write(self, s):
        return self._target().write(s)

    def writelines(self, lines):
        return self._target().writelines(lines)

    def flush(self):
        return self._target().flush()

    def isatty(self):
        return self._target().isatty()

    @property
    def encoding(self):
        return getattr(self._target(), "encoding", "utf-8")

    def __getattr__(self, name):
        return getattr(self._target(), name)

_STDIO_LOCK = threading.Lock()
_STDIO_ACTIVE = 0
_STDIO_ORIG = None
_STDIO_PROXIES = None

@contextlib.contextmanager
def _capture_stdio(out_buf, err_buf):
    """Capture stdout/stderr into thread-local buffers without global redirect_stdout contention."""
    global _STDIO_ACTIVE, _STDIO_ORIG, _STDIO_PROXIES
    with _STDIO_LOCK:
        if _STDIO_ACTIVE == 0:
            _STDIO_ORIG = (sys.stdout, sys.stderr)
            _STDIO_PROXIES = (_ThreadLocalStream(sys.stdout), _ThreadLocalStream(sys.stderr))
            sys.stdout, sys.stderr = _STDIO_PROXIES
        _STDIO_ACTIVE += 1
        out_proxy, err_proxy = _STDIO_PROXIES
    prev_out = getattr(out_proxy._local, "stream", None)
    prev_err = getattr(err_proxy._local, "stream", None)
    out_proxy._local.stream = out_buf
    err_proxy._local.stream = err_buf
    try:
        yield
    finally:
        out_proxy._local.stream = prev_out
        err_proxy._local.stream = prev_err
        with _STDIO_LOCK:
            _STDIO_ACTIVE -= 1
            if _STDIO_ACTIVE == 0 and _STDIO_ORIG is not None:
                sys.stdout, sys.stderr = _STDIO_ORIG
                _STDIO_ORIG = None
                _STDIO_PROXIES = None

def _invoke_tool(name, arguments):
    from .cli import main as cli_main

    from .signoff_registry import safe_tool_args_to_argv
    argv, _unk, _aerr = safe_tool_args_to_argv(name, arguments, _tool_args_to_argv, _lean_error)
    if _aerr is not None or _unk is not None: return _aerr, _unk

    out_buf = io.StringIO()
    err_buf = io.StringIO()
    rc = 0
    try:
        with _capture_stdio(out_buf, err_buf):
            rc = cli_main(argv)
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 2
    except Exception as e:
        rc, _failure = _describe(e); err_buf.write(json.dumps(_failure, ensure_ascii=False))

    stdout_txt = out_buf.getvalue().strip()
    stderr_txt = err_buf.getvalue().strip()
    if rc != 0:
        err_obj = None
        if stdout_txt:
            try:
                parsed = json.loads(stdout_txt)
                if isinstance(parsed, dict):
                    err_obj = parsed
            except Exception:
                pass
        if err_obj is None and stderr_txt:
            try:
                parsed_err = json.loads(stderr_txt)
                if isinstance(parsed_err, dict):
                    err_obj = parsed_err
            except Exception:
                pass
        if err_obj is None:
            raw_msg = stderr_txt or stdout_txt or f"tool '{name}' failed with exit code {rc}"
            clean_msg = raw_msg[len("error: "):] if raw_msg.startswith("error: ") else raw_msg
            err_obj = {"ok": False, "tool": name, "exit_code": rc, "error": clean_msg}
            if stdout_txt and stderr_txt and stdout_txt != stderr_txt:
                err_obj["stdout"] = stdout_txt
        else:
            err_obj.setdefault("ok", False)
            err_obj.setdefault("tool", name)
            err_obj.setdefault("exit_code", rc)
            if stderr_txt and "error" not in err_obj:
                err_obj["error"] = stderr_txt[len("error: "):] if stderr_txt.startswith("error: ") else stderr_txt
        text = json.dumps(_annotate(err_obj, rc), ensure_ascii=False)
    else:
        text = stdout_txt if stdout_txt else stderr_txt
    return {"content": [{"type": "text", "text": text}], "isError": rc != 0}, None

def _ok(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}

def _err(req_id, code, message, data=None):
    e = {"code": code, "message": message, "data": _protocol_data(code, message)}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": e}

from .mcp_resources import (  # noqa: E402,F401
    _CORE_PROMPTS,
    _get_mcp_prompt,
    _lineage_touched,
    _list_mcp_prompts,
    _list_mcp_resource_templates,
    _list_mcp_resources,
    _prompt_ctx,
    _read_mcp_resource,
    _resource_updated_notifications,
)

@_classified_mcp
def handle_mcp_message_with_notifications(msg, subscriptions=None, profile=None):
    """Handle one parsed JSON-RPC 2.0 MCP message; returns (response_or_None, notifications_list)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request"), []
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if not isinstance(method, str):
        return _err(req_id, -32600, "Invalid Request: missing method"), []

    if req_id is None and method.startswith("notifications/"):
        return None, []

    if method == "initialize":
        m = manifest()
        return _ok(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}, "resources": {"subscribe": True}, "prompts": {}},
            "serverInfo": {"name": m.get("name", "agent-sot"), "version": m.get("version", "1.8.1")},
        }), []
    if method == "ping":
        return _ok(req_id, {}), []
    if method == "tools/list":
        from .mcp_profiles import get_profile_tools
        tools = [{"name": t["name"], "description": t["description"], "inputSchema": t["inputSchema"]} for t in get_profile_tools(profile, build_mcp_tools())]
        return _ok(req_id, {"tools": tools}), []
    if method == "resources/list":
        return _ok(req_id, {"resources": _list_mcp_resources()}), []
    if method == "resources/templates/list":
        return _ok(req_id, {"resourceTemplates": _list_mcp_resource_templates()}), []
    if method == "resources/read":
        if not isinstance(params, dict) or not params.get("uri"):
            return _err(req_id, -32602, "Invalid params: 'uri' is required"), []
        res, rerr = _read_mcp_resource(params["uri"])
        if rerr:
            return _err(req_id, -32602, rerr), []
        return _ok(req_id, res), []
    if method == "resources/subscribe":
        if not isinstance(params, dict) or not isinstance(params.get("uri"), str) or not params["uri"].startswith("sot://"):
            return _err(req_id, -32602, "Invalid params: 'uri' must be a sot:// URI"), []
        if subscriptions is not None:
            subscriptions.add(params["uri"])
        return _ok(req_id, {}), []
    if method == "resources/unsubscribe":
        if not isinstance(params, dict) or not isinstance(params.get("uri"), str):
            return _err(req_id, -32602, "Invalid params: 'uri' is required"), []
        if subscriptions is not None:
            subscriptions.discard(params["uri"])
        return _ok(req_id, {}), []
    if method == "prompts/list":
        return _ok(req_id, {"prompts": _list_mcp_prompts()}), []
    if method == "prompts/get":
        if not isinstance(params, dict) or not isinstance(params.get("name"), str) or not params["name"].strip():
            return _err(req_id, -32602, "Invalid params: 'name' is required"), []
        pres, perr = _get_mcp_prompt(params["name"], params.get("arguments"))
        if perr:
            return _err(req_id, -32602, perr), []
        return _ok(req_id, pres), []
    if method == "tools/call":
        if not isinstance(params, dict) or not params.get("name"):
            return _err(req_id, -32602, "Invalid params: 'name' is required"), []
        prev_head = None
        prev_count = 0
        if subscriptions:
            _, prev_head, _, prev_count = state_head(cached_state())
        result, unknown_err = _invoke_profile_tool(params["name"], params.get("arguments") or {}, profile=profile)
        if unknown_err:
            return _err(req_id, -32602, unknown_err), []
        notifs = []
        if subscriptions:
            new_st = cached_state()
            _, new_head, _, new_count = state_head(new_st)
            if new_head != prev_head or new_count != prev_count:
                notifs = _resource_updated_notifications(subscriptions, prev_count, new_st)
            if params["name"] in ("lease", "release") and not result.get("isError"):
                notifs.extend(_lease_notifications(subscriptions, (params.get("arguments") or {}).get("subject")))
        return _ok(req_id, result), notifs

    if req_id is None:
        return None, []
    return _err(req_id, -32601, f"Method not found: {method}"), []
def _invoke_profile_tool(name, arguments, profile=None):
    from .signoff_registry import check_mcp_protected_args_err; _perr = check_mcp_protected_args_err(name, arguments, _lean_error)
    if _perr is not None: return _perr, None
    from .mcp_profiles import LEAN_TOOLS, dispatch_lean_tool, resolve_mcp_profile
    if name in {t["name"] for t in LEAN_TOOLS} or resolve_mcp_profile(profile) == "lean":
        from .cli import main as cli_main
        def _run_cli(argv):
            out_b, err_b = io.StringIO(), io.StringIO()
            with _capture_stdio(out_b, err_b):
                rc = cli_main(argv)
            txt = out_b.getvalue().strip() or err_b.getvalue().strip()
            if rc != 0: raise _forwarded_error(txt or f"exit {rc}", rc)
            try: return json.loads(txt)
            except Exception: return {"text": txt}
        try:
            res = dispatch_lean_tool(name, arguments, _run_cli)
            return {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}], "isError": False}, None
        except Exception as e:
            return {"content": [{"type": "text", "text": json.dumps(_lean_error(name, e), ensure_ascii=False)}], "isError": True}, None
    return _invoke_tool(name, arguments)

def handle_mcp_message(msg, subscriptions=None, profile=None):
    """Handle one parsed JSON-RPC 2.0 MCP message; returns response dict or None for notifications."""
    resp, _ = handle_mcp_message_with_notifications(msg, subscriptions=subscriptions, profile=profile)
    return resp

def _file_sig(path):
    try:
        st_info = os.stat(path)
        return (st_info.st_mtime_ns, st_info.st_size)
    except OSError:
        return None

def _snapshot_tracker():
    st = cached_state()
    _, head, _, count = state_head(st)
    return {
        "head": head,
        "count": count,
        "log_sig": _file_sig(core.LOG),
        "leases_sig": _file_sig(leases_path()),
    }

def _lease_notifications(subscriptions, subject=None):
    """notifications/resources/updated for sot://leases and matching sot://leases/{subject} subscriptions."""
    out = []
    for uri in sorted(subscriptions or ()):
        if uri == "sot://leases" or (uri.startswith("sot://leases/") and (subject is None or urllib.parse.unquote(uri[len("sot://leases/"):]) == subject)):
            out.append({"jsonrpc": "2.0", "method": "notifications/resources/updated", "params": {"uri": uri}})
    return out

def check_external_updates(subscriptions, tracker):
    """Detect external process writes to events.jsonl or leases.json and return MCP resource notifications."""
    if not subscriptions or tracker is None:
        return []
    notifs = []
    cur_log_sig = _file_sig(core.LOG)
    if cur_log_sig != tracker.get("log_sig"):
        new_st = cached_state()
        _, new_head, _, new_count = state_head(new_st)
        prev_head = tracker.get("head")
        prev_count = tracker.get("count", 0)
        tracker["log_sig"] = cur_log_sig
        tracker["head"] = new_head
        tracker["count"] = new_count
        if new_head != prev_head or new_count != prev_count:
            notifs.extend(_resource_updated_notifications(subscriptions, prev_count, new_st))
    cur_leases_sig = _file_sig(leases_path())
    if cur_leases_sig != tracker.get("leases_sig"):
        tracker["leases_sig"] = cur_leases_sig
        notifs.extend(_lease_notifications(subscriptions))
    return notifs

def serve_stdio(in_stream=None, out_stream=None, poll_interval=0.1, profile=None):
    """Run newline-delimited JSON-RPC 2.0 MCP server loop over stdio with immediate push flush and cross-process watch."""
    inp = in_stream if in_stream is not None else sys.stdin
    out = out_stream if out_stream is not None else sys.stdout
    subscriptions = set()
    state_lock = threading.Lock()
    out_lock = threading.Lock()
    tracker = _snapshot_tracker()
    stop_evt = threading.Event()

    def _emit(payload):
        line = json.dumps(payload, ensure_ascii=False) + "\n"
        with out_lock:
            out.write(line)
            out.flush()

    def _watch_loop():
        while not stop_evt.wait(poll_interval):
            with state_lock:
                if not subscriptions:
                    continue
                subs_snap = set(subscriptions)
                ext_notifs = check_external_updates(subs_snap, tracker)
            for n in ext_notifs:
                _emit(n)

    watcher = None
    if poll_interval and poll_interval > 0 and not isinstance(inp, io.StringIO):
        watcher = threading.Thread(target=_watch_loop, name="sot-mcp-watcher", daemon=True)
        watcher.start()

    try:
        while True:
            raw_line = inp.readline()
            if not raw_line:
                break
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError as e:
                resp, notifs = _err(None, -32700, f"Parse error: {e}"), []
            else:
                with state_lock:
                    resp, notifs = handle_mcp_message_with_notifications(msg, subscriptions=subscriptions, profile=profile)
                    # Keep external watcher tracker synchronized with in-process state so notifications never duplicate
                    new_st = cached_state()
                    _, new_head, _, new_count = state_head(new_st)
                    tracker["head"] = new_head
                    tracker["count"] = new_count
                    tracker["log_sig"] = _file_sig(core.LOG)
                    tracker["leases_sig"] = _file_sig(leases_path())
            if resp is not None:
                _emit(resp)
            for n in notifs:
                _emit(n)
    finally:
        stop_evt.set()
        if watcher is not None:
            watcher.join(timeout=0.5)
    return 0
