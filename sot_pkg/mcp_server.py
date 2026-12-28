"""Zero-dependency Python stdlib JSON-RPC 2.0 stdio MCP server for house-sot.

Exposes the exact tool contract returned by `sot.py schema --json` over stdio MCP.
Usage:
    python3 sot.py [--root <dir>] mcp
"""
import contextlib
import io
import json
import os
import sys
import threading
import urllib.parse

from . import core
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
        _add_opt(argv, "--payload", a.get("payload"))
        _add_rep(argv, "--evidence", a.get("evidence"))
        _add_rep(argv, "--parent", a.get("parents"))
        _add_opt(argv, "--inherit-bindings", bool(a.get("inherit_bindings", False)))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        if a.get("expected_subject_version") is not None:
            _add_opt(argv, "--expected-subject-version", int(a["expected_subject_version"]))
        _add_opt(argv, "--strict", bool(a.get("strict", False)))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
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
    if rc != 0:
        err_obj = None
        if stdout_txt:
            try:
                parsed = json.loads(stdout_txt)
                if isinstance(parsed, dict):
                    err_obj = parsed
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
        text = json.dumps(err_obj, ensure_ascii=False)
    else:
        text = stdout_txt if stdout_txt else stderr_txt
    return {"content": [{"type": "text", "text": text}], "isError": rc != 0}, None


def _ok(req_id, result):
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _err(req_id, code, message, data=None):
    e = {"code": code, "message": message}
    if data is not None:
        e["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": e}



def _list_mcp_resources():
    st = cached_state()
    resources = [
        {
            "uri": "sot://manifest",
            "name": "Store Manifest",
            "description": "Store manifest, agent contract, roles, schemas, and declared domain plugins.",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://index",
            "name": "Live Store Index",
            "description": "Materialized live index (head hash, counts, active entities, input sets, bindings, views, open issues).",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://checkpoints",
            "name": "Checkpoints & Archive Manifest",
            "description": "Sealed checkpoint anchors, archive segments, and live hash-chain verification summary.",
            "mimeType": "application/json",
        },
        {
            "uri": "sot://leases",
            "name": "Advisory Subject Leases",
            "description": "Active non-blocking multi-agent advisory subject claims with TTL (.leases.json).",
            "mimeType": "application/json",
        },
    ]
    for vid, v in sorted(st["views"].items()):
        fmt = v.get("format", "markdown")
        resources.append({
            "uri": f"sot://views/{vid}",
            "name": vid,
            "description": f"Live projection ({v['renderer']}, input_set={v['input_set']}).",
            "mimeType": "application/json" if fmt == "json" else "text/markdown",
        })
    return resources


def _read_mcp_resource(uri):
    if not isinstance(uri, str) or not uri.startswith("sot://"):
        return None, f"Unknown resource URI: {uri}"
    parsed = urllib.parse.urlparse(uri)
    host = parsed.netloc
    path = parsed.path.lstrip("/")
    qs = urllib.parse.parse_qs(parsed.query)

    if host == "manifest" and not path:
        text = json.dumps(manifest(), indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "index" and not path:
        idx_path = os.path.join(core.ROOT, "views", "index.json")
        if os.path.isfile(idx_path):
            idx = read_json(idx_path)
        else:
            from .calcs_dag import binding_state
            st = cached_state()
            idx = build_index(st, [binding_state(st, b) for b in st["bindings"].values()])
        text = json.dumps(idx, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "checkpoints" and not path:
        st = cached_state()
        head_evt, head_hash, _, ev_count = state_head(st)
        ver = verify_checkpoints()
        arch_man_path = os.path.join(archive_dir(core.LOG), "manifest.json")
        arch_man = read_json(arch_man_path) if os.path.isfile(arch_man_path) else None
        payload = {
            "head_event": head_evt,
            "log_head": head_hash,
            "event_count": ev_count,
            "verification": ver,
            "archive_manifest": arch_man,
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "lineage" and path:
        from .lineage import lineage
        try:
            g = lineage(urllib.parse.unquote(path), depth=int((qs.get("depth") or [2])[0]),
                        direction=(qs.get("direction") or ["both"])[0], include_events=False,
                        since=(qs.get("since") or [None])[0])
        except (core.SotError, ValueError) as e:
            return None, str(e)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(g, ensure_ascii=False)}]}, None

    if host == "context-pack" and path:
        from .context import context_pack
        try:
            pack = context_pack(urllib.parse.unquote(path), budget=int((qs.get("budget") or [2000])[0]),
                                depth=int((qs.get("depth") or [2])[0]), since=(qs.get("since") or [None])[0])
        except (core.SotError, ValueError) as e:
            return None, str(e)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": json.dumps(pack, ensure_ascii=False)}]}, None

    if host == "delta" and not path:
        from .sync import export_delta
        since = (qs.get("since") or [None])[0]
        try:
            delta = export_delta(since=since)
        except core.SotError as e:
            return None, str(e)
        if (qs.get("meta") or ["0"])[0] in ("1", "true"):
            delta = {k: v for k, v in delta.items() if k != "events"}  # cheap probe (fork discovery / head check)
        text = json.dumps(delta, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "leases" and not path:
        leases, pruned = list_leases()
        payload = {"count": len(leases), "expired_pruned": pruned, "leases": leases}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "leases" and path:
        subj = urllib.parse.unquote(path)
        leases, _ = list_leases(subject=subj)
        payload = {"subject": subj, "held": bool(leases), "lease": leases[0] if leases else None}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "views" and path:
        st = cached_state()
        fmt = (qs.get("format") or [None])[0]
        set_id = (qs.get("input_set") or [None])[0]
        full = ((qs.get("full") or ["false"])[0].lower() in ("1", "true", "yes"))
        try:
            text = render(st, path, set_id=set_id, fmt=fmt, full=full)
        except Exception as e:
            return None, str(e)
        eff_fmt = fmt or (st["views"].get(path) or {}).get("format", "markdown")
        mime = "application/json" if eff_fmt == "json" else "text/markdown"
        return {"contents": [{"uri": uri, "mimeType": mime, "text": text}]}, None

    if host == "entities" and path:
        st = cached_state()
        set_id = (qs.get("input_set") or [None])[0]
        ver = (qs.get("version") or [None])[0]
        field = (qs.get("field") or [None])[0]
        if set_id:
            eff_set = default_input_set(st) if set_id == "default" else set_id
            try:
                snap = resolve(st, eff_set)
            except Exception as e:
                return None, str(e)
            ent = snap["entities"].get(path)
            if ent is None:
                return None, f"Entity '{path}' not found in input set '{eff_set}'"
            payload = dict(ent)
            payload["_input_set"] = eff_set
        else:
            ent = st["entities"].get(path)
            if ent is None:
                return None, f"Unknown entity: {path}"
            if ver is not None:
                vs = ent.get("versions", {}).get(str(ver))
                if vs is None:
                    return None, f"Entity '{path}' has no version {ver}"
                payload = dict(vs)
                payload["id"] = path
                payload["kind"] = ent["kind"]
            else:
                payload = {k: v for k, v in ent.items() if k != "versions"}
                payload["available_versions"] = sorted((int(k) for k in ent.get("versions", {})), reverse=False)
        if field:
            val = _get_path(payload, field)
            if val is None:
                val = _get_path(payload.get("data", {}), field)
            if val is None:
                return None, f"Field '{field}' not found on entity '{path}'"
            payload = {"id": path, "field": field, "value": val}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "bindings" and path:
        from .calcs_dag import binding_state
        st = cached_state()
        b = hydrate_binding(st, path)
        if b is None:
            return None, f"Unknown binding: {path}"
        bs = binding_state(st, b)
        payload = {"binding": b, "state": bs}
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "requirements" and path:
        st = cached_state()
        set_id = (qs.get("input_set") or [None])[0]
        if set_id:
            eff_set = default_input_set(st) if set_id == "default" else set_id
            try:
                snap = resolve(st, eff_set)
            except Exception as e:
                return None, str(e)
            ent = snap["entities"].get(path)
        else:
            ent = st["entities"].get(path)
        if ent is None or ent.get("kind") != "requirement":
            return None, f"Unknown requirement: {path}"
        payload = {
            "id": path,
            "title": ent.get("title"),
            "status": ent.get("status"),
            "version": ent.get("version"),
            "data": ent.get("data", {}),
            "effective": resolve_requirement(ent),
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    if host == "input-sets" and path:
        st = cached_state()
        eff_set = default_input_set(st) if path == "default" else path
        iset = st["input_sets"].get(eff_set)
        if iset is None:
            return None, f"Unknown input set: {path}"
        snap = resolve(st, eff_set)
        payload = {
            "input_set": {k: v for k, v in iset.items() if not k.startswith("_")},
            "input_set_hash": snap["input_set_hash"],
            "entity_count": len(snap["entities"]),
            "entities": {eid: {"kind": e["kind"], "version": e["version"], "status": e["status"]}
                         for eid, e in sorted(snap["entities"].items())},
        }
        text = json.dumps(payload, indent=2, ensure_ascii=False)
        return {"contents": [{"uri": uri, "mimeType": "application/json", "text": text}]}, None

    return None, f"Unknown resource URI: {uri}"


def _list_mcp_resource_templates():
    return [
        {
            "uriTemplate": "sot://entities/{id}",
            "name": "Entity Record",
            "description": "Read any entity by ID; supports ?input_set=<set>&version=<n>&field=<dotted.path>.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://bindings/{id}",
            "name": "Calculation Binding",
            "description": "Read any calculation binding with live freshness, input_hash, and dependency state.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://requirements/{id}",
            "name": "Layered Requirement",
            "description": "Read a requirement entity plus its effective layered resolution (?input_set=<set>).",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://input-sets/{id}",
            "name": "Input Set Snapshot",
            "description": "Read an input set definition (or 'default') with its resolved hash and entity versions.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://leases/{subject}",
            "name": "Subject Lease",
            "description": "Read the active advisory lease (holder, role, expiry, remaining_seconds) for one subject; held=false if free.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://lineage/{subject}{?depth,direction,since}",
            "name": "Live Provenance Lineage",
            "description": "Upstream/downstream lineage graph for a subject; ?since=<evt> adds an impact preview. Subscribers are notified when any node in the graph changes.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://context-pack/{subject}{?budget,depth,since}",
            "name": "Token-Budgeted Context Pack",
            "description": "One-op deterministic pack of the provenance-linked subgraph (subject, leases, open issues, entities/bindings/input sets, events) within ?budget=<tokens>; carries truncation metadata + head_event/log_head; ?since=<evt> packs only changed items.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://delta{?since,meta}",
            "name": "Verified Delta (pull sync)",
            "description": "Self-verifying hash-chained event slice after ?since=<evt|hash|last-checkpoint> (spans rotated archives); feed to import-delta.",
            "mimeType": "application/json",
        },
        {
            "uriTemplate": "sot://views/{id}",
            "name": "Live View Projection",
            "description": "Render any view by ID; supports ?format=json|markdown&input_set=<set>&full=true.",
            "mimeType": "text/markdown",
        },
    ]


def _lineage_touched(st, subject, qs, changed_subjects):
    """True if any node of subject's lineage graph (at the subscribed depth/direction) changed."""
    from .lineage import lineage
    if subject in changed_subjects:
        return True
    try:
        g = lineage(subject, depth=int((qs.get("depth") or [2])[0]), direction=(qs.get("direction") or ["both"])[0],
                    include_events=False, st=st)
    except (core.SotError, ValueError):
        return True  # subject vanished or bad params: let the subscriber re-read and see the error
    return bool(changed_subjects & set(g["nodes"]))


def _resource_updated_notifications(subscriptions, prev_count, new_st):
    """Compute sorted MCP notifications/resources/updated payloads for subscribed URIs affected by new events."""
    if not subscriptions:
        return []
    evs = ensure_events(new_st)
    new_events = evs[prev_count:] if prev_count < len(evs) else []
    if not new_events:
        return []
    changed_subjects = {ev.get("subject") for ev in new_events if ev.get("subject")}
    changed_types = {ev.get("type") for ev in new_events}
    has_promoted = "input_set.promoted" in changed_types
    has_entity_change = bool(changed_types & {
        "project.defined", "entity.created", "entity.revised",
        "requirement.defined", "decision.recorded", "status.changed",
    })
    notifs = []
    for uri in sorted(subscriptions):
        parsed = urllib.parse.urlparse(uri)
        if parsed.scheme != "sot":
            continue
        host = parsed.netloc
        path = parsed.path.lstrip("/")
        qs = urllib.parse.parse_qs(parsed.query)
        impacted = False
        if host in ("index", "views"):
            impacted = True
        elif host == "manifest":
            impacted = has_promoted
        elif host == "checkpoints":
            impacted = "checkpoint.sealed" in changed_types
        elif host == "entities" and path:
            set_q = (qs.get("input_set") or [None])[0]
            impacted = (path in changed_subjects) or (set_q in changed_subjects) or (set_q == "default" and has_promoted)
        elif host == "requirements" and path:
            set_q = (qs.get("input_set") or [None])[0]
            impacted = (path in changed_subjects) or (set_q in changed_subjects) or (set_q == "default" and has_promoted)
        elif host == "bindings" and path:
            impacted = (path in changed_subjects) or has_entity_change
        elif host == "input-sets" and path:
            impacted = (path in changed_subjects) or (path == "default" and (has_promoted or has_entity_change))
        elif host == "delta" and not path:
            impacted = True  # any appended event extends the delta (drives sync --watch)
        elif host in ("lineage", "context-pack") and path:
            impacted = _lineage_touched(new_st, urllib.parse.unquote(path), qs, changed_subjects)
        if impacted:
            notifs.append({
                "jsonrpc": "2.0",
                "method": "notifications/resources/updated",
                "params": {"uri": uri},
            })
    return notifs




def _list_mcp_prompts():
    return [
        {
            "name": "architect-review",
            "description": "Role-scoped architect design review workflow grounded in live store state, active input set, and open issues.",
            "arguments": [
                {"name": "input_set", "description": "Target input set id (default: store default_input_set)", "required": False},
                {"name": "focus", "description": "Optional subsystem or entity prefix to prioritize", "required": False},
            ],
        },
        {
            "name": "energy-tradeoff",
            "description": "Role-scoped energy/performance tradeoff workflow using compare, dry-run simulate, and calc binding freshness checks.",
            "arguments": [
                {"name": "baseline_set", "description": "Baseline input set id (default: store default_input_set)", "required": False},
                {"name": "candidate_set", "description": "Optional candidate scenario input set id to compare", "required": False},
                {"name": "parameter_goal", "description": "Optional target metric or design change to evaluate", "required": False},
            ],
        },
        {
            "name": "inspector-audit",
            "description": "Role-scoped inspector / code-official audit workflow for code-layer requirements, provenance, staleness, and verification.",
            "arguments": [
                {"name": "input_set", "description": "Target input set id (default: store default_input_set)", "required": False},
                {"name": "since_event", "description": "Optional event_id for incremental delta audit", "required": False},
            ],
        },
    ]


def _get_mcp_prompt(name, arguments=None):
    args = arguments if isinstance(arguments, dict) else {}
    st = cached_state()
    m = manifest()
    def_set = default_input_set(st)
    head_evt, head_hash, _, ev_count = state_head(st)
    title = m.get("title") or m.get("name") or "sot-store"
    oi = open_issues(st)
    prelim = sorted(eid for eid, e in st["entities"].items() if e.get("status") == "Preliminary")

    if name == "architect-review":
        target_set = args.get("input_set") or def_set or "default"
        focus = args.get("focus")
        focus_line = f"- Prioritize focus area: `{focus}`.\n" if focus else ""
        text = (
            f"You are acting as `architect` reviewing **{title}** (head: `{head_evt}`, {ev_count} events, input_set: `{target_set}`).\n\n"
            f"Live store snapshot:\n"
            f"- Open issues: {len(oi)}\n"
            f"- Preliminary entities ({len(prelim)}): {', '.join(prelim[:10]) or 'none'}\n\n"
            f"Workflow:\n"
            f"1. Read `sot://views/view.agent_brief?input_set={target_set}` and `sot://input-sets/{target_set}`.\n"
            f"{focus_line}"
            f"2. Run `query` with `kind=binding`, `input_set={target_set}`, `active_only=true` to verify all calculations are fresh.\n"
            f"3. Inspect any Preliminary entities via `sot://entities/<id>?input_set={target_set}` and propose revisions with `--expected-head {head_hash[:12] if head_hash else ''}` or run `simulate` first for design tradeoffs."
        )
        return {
            "description": "Architect design review workflow grounded in current store state.",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }, None

    if name == "energy-tradeoff":
        base_set = args.get("baseline_set") or def_set or "default"
        cand_set = args.get("candidate_set")
        goal = args.get("parameter_goal") or "evaluate envelope/system performance vs cost tradeoffs"
        other_sets = sorted(k for k in st["input_sets"] if k != base_set)
        cand_hint = cand_set or (other_sets[-1] if other_sets else "<candidate-input-set>")
        text = (
            f"You are acting as `energy_modeler` evaluating tradeoffs on **{title}** (baseline: `{base_set}`, head: `{head_evt}`).\n"
            f"Goal: {goal}\n\n"
            f"Workflow:\n"
            f"1. Call `compare` between `{base_set}` and `{cand_hint}` (optionally scoping with `calcs` / `fields`).\n"
            f"2. To test a new parameter hypothesis without mutating the store, call `simulate` with RFC 7396 `revisions` and inspect `calc_diffs`.\n"
            f"3. Verify downstream binding freshness before proposing a new scenario input set or committing with `simulate` (`commit=true`, `expected_head={head_hash[:12] if head_hash else ''}`)."
        )
        return {
            "description": "Energy/performance tradeoff analysis workflow.",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }, None

    if name == "inspector-audit":
        target_set = args.get("input_set") or def_set or "default"
        since_evt = args.get("since_event")
        reqs = sorted(eid for eid, e in st["entities"].items() if e.get("kind") == "requirement")
        delta_step = (
            f"1. Call `delta` with `since={since_evt}` to inspect every entity, binding, and issue changed since the last audit.\n"
            if since_evt else
            f"1. Read `sot://index` and call `validate` (`strict=true`) to confirm hash-chain and schema integrity.\n"
        )
        text = (
            f"You are acting as `inspector` auditing **{title}** (input_set: `{target_set}`, head: `{head_evt}`).\n"
            f"Requirements on record ({len(reqs)}): {', '.join(reqs[:10]) or 'none'}\n\n"
            f"Workflow:\n"
            f"{delta_step}"
            f"2. Inspect effective layered requirements via `sot://requirements/<id>?input_set={target_set}` to verify code-layer minimums are not relaxed by owner/builder layers.\n"
            f"3. Run `check_stale` (`active_only=true`) and review provenance evidence on all Calculated/Verified records before issuing status changes or raising compliance issues."
        )
        return {
            "description": "Inspector / code-official compliance audit workflow.",
            "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
        }, None

    return None, f"Unknown prompt: {name}"


def handle_mcp_message_with_notifications(msg, subscriptions=None):
    """Handle one parsed JSON-RPC 2.0 MCP message; returns (response_or_None, notifications_list)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "Invalid Request"), []
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}

    if not isinstance(method, str):
        return _err(req_id, -32600, "Invalid Request: missing method"), []

    # Notifications (no id) produce no response
    if req_id is None and method.startswith("notifications/"):
        return None, []

    if method == "initialize":
        m = manifest()
        return _ok(req_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {}, "resources": {"subscribe": True}, "prompts": {}},
            "serverInfo": {"name": m.get("name", "house-sot"), "version": m.get("version", "0.34.0")},
        }), []
    if method == "ping":
        return _ok(req_id, {}), []
    if method == "tools/list":
        tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "inputSchema": t["inputSchema"],
            }
            for t in build_mcp_tools()
        ]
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
        result, unknown_err = _invoke_tool(params["name"], params.get("arguments") or {})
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


def handle_mcp_message(msg, subscriptions=None):
    """Handle one parsed JSON-RPC 2.0 MCP message; returns response dict or None for notifications."""
    resp, _ = handle_mcp_message_with_notifications(msg, subscriptions=subscriptions)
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


def serve_stdio(in_stream=None, out_stream=None, poll_interval=0.1):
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
                    resp, notifs = handle_mcp_message_with_notifications(msg, subscriptions=subscriptions)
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
