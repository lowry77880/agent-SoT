"""v3 Slice 2 MCP tool descriptors and CLI argv translation (stdlib only)."""
import json

from .pid_graph import CONNECTION_TYPES, PID_ENTITY_KINDS

SLICE2_MCP_TOOL_NAMES = frozenset({
    "pid_add",
    "pid_connect",
    "pid_edit",
    "pid_remove",
    "pid_batch",
    "pid_layout",
    "view_render_pid",
    "view_fit_check",
    "view_mark_viewed",
    "view_diff_since_viewed",
    "baseline_milestone",
})


def build_v3_slice2_mcp_tools(role_prop):
    """Return MCP tool descriptors for v3 Slice 2 P&ID, render-fit, and view access operations."""
    ev_prop = {"type": "array", "items": {"type": "string"}}
    return [
        {
            "name": "pid_add",
            "description": "Add a P&ID connectivity object (equipment, line_spec, process_line, valve, instrument, control_loop) through the commit gate.",
            "inputSchema": {
                "type": "object",
                "required": ["id", "kind"],
                "properties": {
                    "id": {"type": "string"},
                    "kind": {"type": "string", "enum": sorted(PID_ENTITY_KINDS)},
                    "tag": {"type": "string"},
                    "title": {"type": "string"},
                    "sheet": {"type": "string"},
                    "data": {"type": "object"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "change_request": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "pid_edit",
            "description": "Edit attributes of a P&ID object through the commit gate (never modifies persisted layout hints).",
            "inputSchema": {
                "type": "object",
                "required": ["id"],
                "properties": {
                    "id": {"type": "string"},
                    "tag": {"type": "string"},
                    "title": {"type": "string"},
                    "data": {"type": "object"},
                    "unset": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "change_request": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "pid_remove",
            "description": "Tombstone a P&ID object via pid.removed through the commit gate (retires layout hints and asset_id; never erases history).",
            "inputSchema": {
                "type": "object",
                "required": ["id"],
                "properties": {
                    "id": {"type": "string"},
                    "reason": {"type": "string"},
                    "unlink_connections": {"type": "boolean"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "change_request": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "pid_connect",
            "description": "Link or unlink a typed P&ID connection (process, impulse, signal) through the commit gate.",
            "inputSchema": {
                "type": "object",
                "required": ["conn_id"],
                "properties": {
                    "conn_id": {"type": "string"},
                    "connection_type": {"type": "string", "enum": sorted(CONNECTION_TYPES)},
                    "from_object": {"type": "string"},
                    "from_port": {"type": "string"},
                    "to_object": {"type": "string"},
                    "to_port": {"type": "string"},
                    "line_id": {"type": "string"},
                    "unlink": {"type": "boolean"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "change_request": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "pid_batch",
            "description": "Apply multiple P&ID operations from a JSON ops file atomically through the commit gate (all or nothing).",
            "inputSchema": {
                "type": "object",
                "required": ["file"],
                "properties": {
                    "file": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "change_request": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "pid_layout",
            "description": "Initialize, update, prune orphaned hints, or inspect persisted P&ID sheet layout hints.",
            "inputSchema": {
                "type": "object",
                "required": ["action", "sheet_id"],
                "properties": {
                    "action": {"type": "string", "enum": ["init", "set", "prune", "show"]},
                    "sheet_id": {"type": "string"},
                    "object": {"type": "string"},
                    "route": {"type": "string"},
                    "remove_objects": {"type": "array", "items": {"type": "string"}},
                    "remove_routes": {"type": "array", "items": {"type": "string"}},
                    "x": {"type": "number"},
                    "y": {"type": "number"},
                    "width": {"type": "number"},
                    "height": {"type": "number"},
                    "orientation": {"type": "number"},
                    "label_box": {"type": "object"},
                    "waypoints": {"type": "array"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "view_render_pid",
            "description": "Render a stamped SVG P&ID view from the store connectivity graph and persisted layout hints.",
            "inputSchema": {
                "type": "object",
                "required": ["sheet_id"],
                "properties": {
                    "sheet_id": {"type": "string"},
                    "view_id": {"type": "string"},
                    "baseline": {"type": "string"},
                    "milestone": {"type": "string"},
                    "output": {"type": "string"},
                    "strict_fit": {"type": "boolean"},
                },
            },
        },
        {
            "name": "view_fit_check",
            "description": "Run deterministic render-fit checks on a P&ID sheet and optionally raise distinct governed layout tasks.",
            "inputSchema": {
                "type": "object",
                "required": ["sheet_id"],
                "properties": {
                    "sheet_id": {"type": "string"},
                    "raise_tasks": {"type": "boolean"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "dry_run": {"type": "boolean"},
                },
            },
        },
        {
            "name": "view_mark_viewed",
            "description": "Record a non-engineering view access entry (actor, view_id, event_seq, state_hash).",
            "inputSchema": {
                "type": "object",
                "required": ["view_id", "actor"],
                "properties": {
                    "view_id": {"type": "string"},
                    "actor": {"type": "string"},
                },
            },
        },
        {
            "name": "view_diff_since_viewed",
            "description": "Return field-level changes to a view since actor last viewed it, or between two milestone labels.",
            "inputSchema": {
                "type": "object",
                "required": ["view_id"],
                "properties": {
                    "view_id": {"type": "string"},
                    "actor": {"type": "string"},
                    "from_milestone": {"type": "string"},
                    "to_milestone": {"type": "string"},
                },
            },
        },
        {
            "name": "baseline_milestone",
            "description": "Apply a milestone-only revision label to a baseline or current state through the commit gate.",
            "inputSchema": {
                "type": "object",
                "required": ["label", "role", "rationale"],
                "properties": {
                    "label": {"type": "string"},
                    "baseline": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "evidence": ev_prop,
                    "dry_run": {"type": "boolean"},
                },
            },
        },
    ]


def _opt(argv, flag, val):
    if val is None:
        return
    if isinstance(val, bool):
        if val:
            argv.append(flag)
    elif isinstance(val, (dict, list)):
        argv.extend([flag, json.dumps(val, ensure_ascii=False)])
    else:
        argv.extend([flag, str(val)])


def _opt_rep(argv, flag, vals):
    for v in (vals or []):
        if v is not None and str(v).strip():
            argv.extend([flag, str(v)])


def pid_tool_args_to_argv(name, args):
    """Translate a v3 Slice 2 MCP tool call into sot_pkg.cli.main argv, or return None if not a Slice 2 tool."""
    if name not in SLICE2_MCP_TOOL_NAMES:
        return None
    a = args if isinstance(args, dict) else {}
    if name == "pid_add":
        argv = ["pid", "add", str(a["id"])]
        _opt(argv, "--kind", a.get("kind"))
        _opt(argv, "--tag", a.get("tag"))
        _opt(argv, "--title", a.get("title"))
        _opt(argv, "--sheet", a.get("sheet"))
        _opt(argv, "--data", a.get("data"))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt(argv, "--change-request", a.get("change_request"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "pid_edit":
        argv = ["pid", "edit", str(a["id"])]
        _opt(argv, "--tag", a.get("tag"))
        _opt(argv, "--title", a.get("title"))
        _opt(argv, "--data", a.get("data"))
        _opt(argv, "--unset", a.get("unset"))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt(argv, "--change-request", a.get("change_request"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "pid_remove":
        argv = ["pid", "remove", str(a["id"])]
        _opt(argv, "--reason", a.get("reason"))
        _opt(argv, "--unlink-connections", bool(a.get("unlink_connections", False)))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt(argv, "--change-request", a.get("change_request"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "pid_connect":
        argv = ["pid", "connect", str(a["conn_id"])]
        _opt(argv, "--type", a.get("connection_type"))
        _opt(argv, "--from-object", a.get("from_object"))
        _opt(argv, "--from-port", a.get("from_port"))
        _opt(argv, "--to-object", a.get("to_object"))
        _opt(argv, "--to-port", a.get("to_port"))
        _opt(argv, "--line-id", a.get("line_id"))
        _opt(argv, "--unlink", bool(a.get("unlink", False)))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt(argv, "--change-request", a.get("change_request"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "pid_batch":
        argv = ["pid", "batch", "--file", str(a["file"])]
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt(argv, "--change-request", a.get("change_request"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "pid_layout":
        action = str(a.get("action") or "show")
        argv = ["pid", "layout", action, str(a["sheet_id"])]
        if action == "set":
            _opt(argv, "--object", a.get("object"))
            _opt(argv, "--route", a.get("route"))
            _opt_rep(argv, "--remove-object", a.get("remove_objects"))
            _opt_rep(argv, "--remove-route", a.get("remove_routes"))
            _opt(argv, "--x", a.get("x"))
            _opt(argv, "--y", a.get("y"))
            _opt(argv, "--width", a.get("width"))
            _opt(argv, "--height", a.get("height"))
            _opt(argv, "--orientation", a.get("orientation"))
            _opt(argv, "--label-box", a.get("label_box"))
            _opt(argv, "--waypoints", a.get("waypoints"))
        if action in ("init", "set", "prune"):
            _opt(argv, "--role", a.get("role"))
            _opt(argv, "--actor", a.get("actor"))
            _opt(argv, "--rationale", a.get("rationale"))
            _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "view_render_pid":
        argv = ["view", "render-pid", str(a["sheet_id"])]
        _opt(argv, "--view-id", a.get("view_id"))
        _opt(argv, "--baseline", a.get("baseline"))
        _opt(argv, "--milestone", a.get("milestone"))
        _opt(argv, "--output", a.get("output"))
        _opt(argv, "--strict-fit", bool(a.get("strict_fit", False)))
        return argv
    if name == "view_fit_check":
        argv = ["view", "fit-check", str(a["sheet_id"])]
        _opt(argv, "--raise-tasks", bool(a.get("raise_tasks", False)))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if name == "view_mark_viewed":
        return ["view", "mark-viewed", str(a["view_id"]), "--actor", str(a["actor"])]
    if name == "view_diff_since_viewed":
        argv = ["view", "diff-since-viewed", str(a["view_id"])]
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--from-milestone", a.get("from_milestone"))
        _opt(argv, "--to-milestone", a.get("to_milestone"))
        return argv
    if name == "baseline_milestone":
        argv = ["baseline", "milestone", str(a["label"])]
        _opt(argv, "--baseline", a.get("baseline"))
        _opt(argv, "--role", a.get("role"))
        _opt(argv, "--actor", a.get("actor"))
        _opt(argv, "--rationale", a.get("rationale"))
        _opt_rep(argv, "--evidence", a.get("evidence"))
        _opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    return None
