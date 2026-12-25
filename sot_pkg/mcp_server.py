"""Zero-dependency Python stdlib JSON-RPC 2.0 stdio MCP server for house-sot.

Exposes the exact tool contract returned by `sot.py schema --json` over stdio MCP.
Usage:
    python3 sot.py [--root <dir>] mcp
"""
import contextlib
import io
import json
import sys

from .core import manifest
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


def _tool_args_to_argv(name, args):
    """Translate an MCP tool call (name, arguments) into sot_pkg.cli.main argv."""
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
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "read":
        if a.get("target"):
            argv.append(str(a["target"]))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--purpose", a.get("purpose"))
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
        _add_opt(argv, "--purpose", a.get("purpose"))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "propose":
        _add_opt(argv, "--type", a.get("type"))
        _add_opt(argv, "--subject", a.get("subject"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--status", a.get("status"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--kind", a.get("kind"))
        _add_opt(argv, "--title", a.get("title"))
        _add_opt(argv, "--data", a.get("data"))
        _add_rep(argv, "--evidence", a.get("evidence"))
        _add_rep(argv, "--parent", a.get("parents"))
        _add_opt(argv, "--inherit-bindings", bool(a.get("inherit_bindings", False)))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
    elif name == "bind-calc":
        _add_opt(argv, "--id", a.get("id"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--tool", a.get("tool"))
        _add_opt(argv, "--tool-version", a.get("tool_version"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--purpose", a.get("purpose"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_rep(argv, "--input", a.get("input"))
        _add_rep(argv, "--expect", a.get("expect"))
        _add_opt(argv, "--result", a.get("result"))
        _add_opt(argv, "--status", a.get("status"))
        _add_rep(argv, "--evidence", a.get("evidence"))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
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
    elif name == "simulate":
        _add_opt(argv, "--patch", a.get("patch"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--commit", bool(a.get("commit", False)))
        _add_opt(argv, "--allow-warnings", bool(a.get("allow_warnings", False)))
        if a.get("jobs") is not None:
            _add_opt(argv, "--jobs", int(a["jobs"]))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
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
        _add_opt(argv, "--full", bool(a.get("full", False)))
        if not a.get("write", False):
            argv.append("--no-write")
    elif name == "validate":
        _add_opt(argv, "--strict", bool(a.get("strict", False)))
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    elif name == "check-stale":
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--active-only", bool(a.get("active_only", False)))
    elif name == "schema":
        _add_opt(argv, "--op", a.get("op"))
        _add_opt(argv, "--event", a.get("event"))
        _add_opt(argv, "--json", bool(a.get("json", True)))
    else:
        return None
    return argv


def _invoke_tool(name, arguments):
    from .cli import main as cli_main

    argv = _tool_args_to_argv(name, arguments)
    if argv is None:
        return None, f"unknown tool: {name}"

    out_buf = io.StringIO()
    err_buf = io.StringIO()
    rc = 0
    try:
        with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
            rc = cli_main(argv)
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 2
    except Exception as e:
        err_buf.write(f"error: {e}\n")
        rc = 2

    stdout_txt = out_buf.getvalue().strip()
    stderr_txt = err_buf.getvalue().strip()
    text = stdout_txt if stdout_txt else stderr_txt
    if stdout_txt and stderr_txt and rc != 0:
        text = stdout_txt + "\n" + stderr_txt
    return {"content": [{"type": "text", "text": text}], "isError": rc != 0}, None


def _ok(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id, code, message, data=None):
    e = {"code": code, "message": message}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": e}


def handle_mcp_message(msg):
    """Handle one parsed JSON-RPC 2.0 MCP message; returns response dict or None for notifications."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request")
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if not isinstance(method, str):
        return _err(req_id, -32600, "Invalid Request: missing method")

    # Notifications (no id) produce no response
    if req_id is None and method.startswith("notifications/"):
        return None

    if method == "initialize":
        m = manifest()
        return _ok(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": m.get("name", "house-sot"), "version": m.get("version", "0.14.0")},
        })
    if method == "ping":
        return _ok(req_id, {})
    if method == "tools/list":
        tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "inputSchema": t["inputSchema"],
            }
            for t in build_mcp_tools()
        ]
        return _ok(req_id, {"tools": tools})
    if method == "tools/call":
        if not isinstance(params, dict) or not params.get("name"):
            return _err(req_id, -32602, "Invalid params: 'name' is required")
        result, unknown_err = _invoke_tool(params["name"], params.get("arguments") or {})
        if unknown_err:
            return _err(req_id, -32602, unknown_err)
        return _ok(req_id, result)

    if req_id is None:
        return None
    return _err(req_id, -32601, f"Method not found: {method}")


def serve_stdio(in_stream=None, out_stream=None):
    """Run newline-delimited JSON-RPC 2.0 MCP server loop over stdio."""
    inp = in_stream if in_stream is not None else sys.stdin
    out = out_stream if out_stream is not None else sys.stdout
    for raw_line in inp:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as e:
            resp = _err(None, -32700, f"Parse error: {e}")
        else:
            resp = handle_mcp_message(msg)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out.flush()
    return 0
