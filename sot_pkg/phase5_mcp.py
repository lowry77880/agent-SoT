"""v3 Phase 5 Slice 1 MCP tool definitions and argv dispatch (stdlib only)."""
import json
from .core import SotError


def _jstr(val):
    return val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)


def _add_opt(argv, flag, val):
    if val is not None:
        argv.extend([flag, str(val)])


def _req(args, key, *alts):
    for k in (key, *alts):
        if k in args and args[k] is not None:
            return args[k]
    raise SotError(f"[GATE.invalid_arguments] missing required argument '{key}'")


def phase5_tool_definitions():
    wprops = {
        "role": {"type": "string"},
        "actor": {"type": "string"},
        "rationale": {"type": "string"},
        "change_order": {"type": "string"},
        "dry_run": {"type": "boolean"},
    }
    return [
        {
            "name": "spatial_frame_define",
            "description": "Define or update a rigid root or child coordinate frame (INV-19).",
            "inputSchema": {"type": "object", "required": ["frame_id", "unit", "rationale"],
                            "properties": {"frame_id": {"type": "string"}, "parent": {"type": ["string", "null"]},
                                           "translation": {"type": ["array", "string"]}, "rotation": {"type": ["object", "string"]},
                                           "unit": {"type": "string"}, "description": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_gravity_set",
            "description": "Set the explicit project gravity 3-vector in m/s^2 (may be [0,0,0]).",
            "inputSchema": {"type": "object", "required": ["vector", "rationale"],
                            "properties": {"vector": {"type": ["array", "string"]}, "project_id": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_equipment_place",
            "description": "Place or move equipment with primitive shapes (box/cylinder/cone/sphere) in its frame (INV-20).",
            "inputSchema": {"type": "object", "required": ["equipment_id", "frame", "origin", "shapes", "unit", "rationale"],
                            "properties": {"equipment_id": {"type": "string"}, "frame": {"type": "string"},
                                           "origin": {"type": ["array", "string"]}, "rotation": {"type": ["object", "string"]},
                                           "shapes": {"type": ["array", "string"]}, "unit": {"type": "string"},
                                           "stage": {"type": "string", "enum": ["design", "as_built"]}, **wprops}},
        },
        {
            "name": "spatial_nozzle_place",
            "description": "Place a nozzle/port position and direction on an existing P&ID port.",
            "inputSchema": {"type": "object", "required": ["equipment_id", "port", "position", "direction", "unit", "rationale"],
                            "properties": {"equipment_id": {"type": "string"}, "port": {"type": "string"},
                                           "position": {"type": ["array", "string"]}, "direction": {"type": ["array", "string"]},
                                           "unit": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_route_define",
            "description": "Define or reroute a pipe_route tied to a process_line and connected ports.",
            "inputSchema": {"type": "object", "required": ["route_id", "line", "frame", "start_port", "end_port", "segments", "unit", "rationale"],
                            "properties": {"route_id": {"type": "string"}, "line": {"type": "string"}, "frame": {"type": "string"},
                                           "start_port": {"type": ["object", "string"]}, "end_port": {"type": ["object", "string"]},
                                           "segments": {"type": ["array", "string"]}, "unit": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_route_confirm",
            "description": "Confirm attached pipe_route segments after an equipment move.",
            "inputSchema": {"type": "object", "required": ["route_id", "rationale"],
                            "properties": {"route_id": {"type": "string"}, "segment_ids": {"type": ["array", "string"]},
                                           "note": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_zone_define",
            "description": "Define a spatial reserved_zone (maintenance, lifting, access, hazardous_area).",
            "inputSchema": {"type": "object", "required": ["zone_id", "zone_type", "frame", "origin", "shapes", "unit", "rationale"],
                            "properties": {"zone_id": {"type": "string"}, "zone_type": {"type": "string"}, "frame": {"type": "string"},
                                           "origin": {"type": ["array", "string"]}, "rotation": {"type": ["object", "string"]},
                                           "shapes": {"type": ["array", "string"]}, "unit": {"type": "string"},
                                           "owner": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_check",
            "description": "Run deterministic spatial checks (route_connection, clash, clearance, slope, or all).",
            "inputSchema": {"type": "object", "properties": {
                "kind": {"type": "string", "enum": ["all", "route_connection", "clash", "clearance", "slope"]},
                "target": {"type": ["array", "string"]}, "targets": {"type": ["array", "string"]},
                "record": {"type": "boolean"}, "run_id": {"type": "string"}, "open_clash_findings": {"type": "boolean"}, **wprops}},
        },
        {
            "name": "spatial_migrate",
            "description": "Plan or apply opt-in migration of legacy v3 geometry (convert or import_debt, INV-22).",
            "inputSchema": {"type": "object", "properties": {"apply": {"type": "boolean"}, "doc_id": {"type": "string"}, **wprops}},
        },
        {
            "name": "spatial_view",
            "description": "Render stamped Plan or Isometric SVG + summary table view from derived world geometry.",
            "inputSchema": {"type": "object", "properties": {
                "kind": {"type": "string", "enum": ["plan", "iso"]}, "out_svg": {"type": "string"},
                "out_table": {"type": "string"}, "baseline": {"type": "string"}}},
        },
        {
            "name": "spatial_show",
            "description": "Derive and display world geometry for a spatial entity, or check staleness for a check_run_id.",
            "inputSchema": {"type": "object", "required": ["entity_id"], "properties": {"entity_id": {"type": "string"}}},
        },
        {
            "name": "spatial_batch",
            "description": "Commit multiple spatial operations atomically (e.g. equipment move + pipe reroute).",
            "inputSchema": {"type": "object", "required": ["ops", "rationale"],
                            "properties": {"ops": {"type": ["array", "string"]}, **wprops}},
        },
    ]


def _append_wopts(argv, args):
    _add_opt(argv, "--role", args.get("role"))
    _add_opt(argv, "--actor", args.get("actor"))
    _add_opt(argv, "--rationale", args.get("rationale"))
    _add_opt(argv, "--change-order", args.get("change_order"))
    if args.get("dry_run"):
        argv.append("--dry-run")


def phase5_tool_args_to_argv(name, args):
    args = args or {}
    if name == "spatial_frame_define":
        argv = ["spatial", "frame", str(args["frame_id"]), "--unit", str(args["unit"])]
        if args.get("parent") is not None:
            argv.extend(["--parent", str(args["parent"])])
        if args.get("translation") is not None:
            argv.extend(["--translation", _jstr(args["translation"])])
        if args.get("rotation") is not None:
            argv.extend(["--rotation", _jstr(args["rotation"])])
        _add_opt(argv, "--description", args.get("description"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_gravity_set":
        argv = ["spatial", "gravity", "--vector", _jstr(args["vector"])]
        _add_opt(argv, "--project-id", args.get("project_id"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_equipment_place":
        argv = ["spatial", "place-equipment", str(_req(args, "equipment_id")), "--frame", str(_req(args, "frame", "frame_id")),
                "--origin", _jstr(_req(args, "origin")), "--shapes", _jstr(_req(args, "shapes")), "--unit", str(_req(args, "unit"))]
        if args.get("rotation") is not None:
            argv.extend(["--rotation", _jstr(args["rotation"])])
        _add_opt(argv, "--stage", args.get("stage"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_nozzle_place":
        argv = ["spatial", "place-nozzle", str(args["equipment_id"]), "--port", str(args["port"]),
                "--position", _jstr(args["position"]), "--direction", _jstr(args["direction"]), "--unit", str(args["unit"])]
        _append_wopts(argv, args)
        return argv
    if name == "spatial_route_define":
        argv = ["spatial", "define-route", str(args["route_id"]), "--line", str(args["line"]),
                "--frame", str(args["frame"]), "--start-port", _jstr(args["start_port"]),
                "--end-port", _jstr(args["end_port"]), "--segments", _jstr(args["segments"]), "--unit", str(args["unit"])]
        _append_wopts(argv, args)
        return argv
    if name == "spatial_route_confirm":
        argv = ["spatial", "confirm-route", str(args["route_id"])]
        if args.get("segment_ids") is not None:
            argv.extend(["--segment-ids", _jstr(args["segment_ids"])])
        _add_opt(argv, "--note", args.get("note"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_zone_define":
        argv = ["spatial", "define-zone", str(args["zone_id"]), "--zone-type", str(args["zone_type"]),
                "--frame", str(args["frame"]), "--origin", _jstr(args["origin"]),
                "--shapes", _jstr(args["shapes"]), "--unit", str(args["unit"])]
        if args.get("rotation") is not None:
            argv.extend(["--rotation", _jstr(args["rotation"])])
        _add_opt(argv, "--owner", args.get("owner"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_check":
        argv = ["spatial", "check"]
        _add_opt(argv, "--kind", args.get("kind"))
        tval = args.get("targets") if args.get("targets") is not None else args.get("target")
        if isinstance(tval, list):
            for t in tval:
                argv.extend(["--target", str(t)])
        elif tval is not None:
            argv.extend(["--target", str(tval)])
        if args.get("record"):
            argv.append("--record")
        _add_opt(argv, "--run-id", args.get("run_id"))
        if args.get("open_clash_findings"):
            argv.append("--open-clash-findings")
        _append_wopts(argv, args)
        return argv
    if name == "spatial_migrate":
        argv = ["spatial", "migrate"]
        if args.get("apply"):
            argv.append("--apply")
        _add_opt(argv, "--doc-id", args.get("doc_id"))
        _append_wopts(argv, args)
        return argv
    if name == "spatial_view":
        argv = ["spatial", "view"]
        _add_opt(argv, "--kind", args.get("kind"))
        _add_opt(argv, "--out-svg", args.get("out_svg"))
        _add_opt(argv, "--out-table", args.get("out_table"))
        _add_opt(argv, "--baseline", args.get("baseline"))
        return argv
    if name == "spatial_show":
        return ["spatial", "show", str(_req(args, "entity_id"))]
    if name == "spatial_batch":
        argv = ["spatial", "batch", "--ops", _jstr(_req(args, "ops"))]
        _append_wopts(argv, args)
        return argv
    return None
