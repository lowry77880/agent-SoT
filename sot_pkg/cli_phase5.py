"""v3 Phase 5 Slice 1 CLI commands: spatial frames, gravity, equipment, nozzles, routes, zones, checks, migration, views (stdlib only)."""
import argparse
import hashlib
import json

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, load_events, manifest
from .spatial_checks import (
    derive_equipment_world,
    derive_route_world,
    derive_zone_world,
    plan_spatial_migration,
    run_all_spatial_checks,
    run_clash_check,
    run_clearance_check,
    run_route_connection_check,
    run_slope_check,
)
from .spatial_v3 import RESERVED_ZONE_TYPES, compute_check_staleness
from .spatial_views import render_spatial_view

PHASE5_VERB_SUBS = (
    ("spatial", "frame"),
    ("spatial", "gravity"),
    ("spatial", "place-equipment"),
    ("spatial", "place-nozzle"),
    ("spatial", "define-route"),
    ("spatial", "confirm-route"),
    ("spatial", "define-zone"),
    ("spatial", "check"),
    ("spatial", "migrate"),
    ("spatial", "view"),
    ("spatial", "show"),
    ("spatial", "batch"),
)


def _jload(val, label):
    if val is None:
        return None
    if not isinstance(val, str):
        return val
    try:
        return json.loads(val)
    except json.JSONDecodeError as exc:
        raise SotError(f"[INV-19.invalid_frame] invalid JSON for {label}: {exc}") from exc


def _add_write_args(ap):
    ap.add_argument("--role", default=None)
    ap.add_argument("--actor", default=None)
    ap.add_argument("--rationale", required=True)
    ap.add_argument("--change-order", default=None, help="Approved change_order ID for post-freeze edits")
    ap.add_argument("--dry-run", action="store_true")


def _commit_many(ev_specs, a):
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    eff_role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "contributor"
    eff_actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{eff_role}.cli"
    evs = []
    for ev_type, subject, payload in ev_specs:
        if getattr(a, "change_order", None) and isinstance(payload, dict) and "change_order" not in payload:
            payload = {**payload, "change_order": a.change_order}
        ev = {
            "type": ev_type,
            "subject": subject,
            "role": eff_role,
            "actor": eff_actor,
            "rationale": a.rationale,
            "status": "Preliminary",
            "evidence": [],
            "payload": payload,
        }
        evs.append(ev)
    dry = bool(getattr(a, "dry_run", False))
    res = commit_events_locked(evs, dry_run=dry)
    out = {"ok": True, "dry_run": dry, "committed": len(res), "events": [{"event_id": r["event_id"], "type": r["type"], "subject": r["subject"]} for r in res]}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


def cmd_spatial_frame(a):
    payload = {
        "parent_frame": a.parent if a.parent and a.parent.lower() != "null" else None,
        "translation": _jload(a.translation, "--translation"),
        "unit": a.unit,
    }
    if a.rotation:
        payload["rotation"] = _jload(a.rotation, "--rotation")
    if a.description:
        payload["description"] = a.description
    return _commit_many([("spatial.frame_defined", a.frame_id, payload)], a)


def cmd_spatial_gravity(a):
    payload = {"vector": _jload(a.vector, "--vector"), "unit": "m/s2"}
    return _commit_many([("spatial.gravity_set", a.project_id or "store", payload)], a)


def cmd_spatial_place_equipment(a):
    payload = {
        "frame_id": a.frame,
        "origin": _jload(a.origin, "--origin"),
        "shapes": _jload(a.shapes, "--shapes"),
        "unit": a.unit,
        "stage": a.stage,
    }
    if a.rotation:
        payload["rotation"] = _jload(a.rotation, "--rotation")
    return _commit_many([("spatial.equipment_placed", a.equipment_id, payload)], a)


def cmd_spatial_place_nozzle(a):
    payload = {
        "port_id": a.port,
        "position": _jload(a.position, "--position"),
        "direction": _jload(a.direction, "--direction"),
        "unit": a.unit,
    }
    return _commit_many([("spatial.nozzle_placed", a.equipment_id, payload)], a)


def cmd_spatial_define_route(a):
    payload = {
        "line_id": a.line,
        "frame_id": a.frame,
        "start_port": _jload(a.start_port, "--start-port"),
        "end_port": _jload(a.end_port, "--end-port"),
        "segments": _jload(a.segments, "--segments"),
        "unit": a.unit,
    }
    return _commit_many([("spatial.route_defined", a.route_id, payload)], a)


def cmd_spatial_confirm_route(a):
    payload = {}
    if a.segment_ids:
        payload["segment_ids"] = _jload(a.segment_ids, "--segment-ids")
    if a.note:
        payload["note"] = a.note
    return _commit_many([("spatial.route_confirmed", a.route_id, payload)], a)


def cmd_spatial_define_zone(a):
    payload = {
        "zone_type": a.zone_type,
        "frame_id": a.frame,
        "origin": _jload(a.origin, "--origin"),
        "shapes": _jload(a.shapes, "--shapes"),
        "unit": a.unit,
    }
    if a.rotation:
        payload["rotation"] = _jload(a.rotation, "--rotation")
    if a.owner:
        payload["owner_entity_id"] = a.owner
    return _commit_many([("spatial.zone_defined", a.zone_id, payload)], a)


def cmd_spatial_check(a):
    st = cached_state()
    kind = a.kind
    targets = getattr(a, "target", None) or None
    rm = getattr(a, "read_mode", None)
    if kind == "route_connection":
        rep = run_route_connection_check(st, targets=targets, read_mode=rm)
    elif kind == "clash":
        rep = run_clash_check(st, targets=targets, read_mode=rm)
    elif kind == "clearance":
        rep = run_clearance_check(st, targets=targets, read_mode=rm)
    elif kind == "slope":
        rep = run_slope_check(st, targets=targets, read_mode=rm)
    else:
        rep = run_all_spatial_checks(st, targets=targets, read_mode=rm)

    if a.record or a.open_clash_findings:
        if not a.rationale:
            raise SotError("--rationale is required when using --record or --open-clash-findings")
        specs = []
        if a.record:
            run_id = a.run_id or f"spatial_check.{kind}.{len(load_events()) + 1}"
            specs.append(("spatial.check_recorded", run_id, rep))
        if a.open_clash_findings:
            existing = st.get("entities") or {}
            for r in rep.get("results") or []:
                if r.get("check") == "clash" and r.get("status") == "fail":
                    slug = hashlib.sha256(r["subject"].encode("utf-8")).hexdigest()[:10]
                    fid = f"finding.clash_{slug}"
                    if fid in existing:
                        continue
                    ents_hit = r.get("entities") or []
                    target_entity = ents_hit[0] if ents_hit else r["subject"]
                    ev_sha = hashlib.sha256(json.dumps(r, sort_keys=True).encode("utf-8")).hexdigest()
                    specs.append(("finding.opened", fid, {
                        "target_entity": target_entity,
                        "claim": f"spatial_clash: {r['subject']} ({r.get('reason')}, method={r.get('method')})",
                        "title": f"Spatial clash: {r['subject']}",
                        "evidence_artifacts": [{
                            "sha256": ev_sha,
                            "uri": f"sot://spatial_check/clash/{r['subject']}",
                            "mime": "application/json",
                        }],
                    }))
        if specs:
            return _commit_many(specs, a)

    print(json.dumps(rep, indent=2, sort_keys=True))
    return 0


def cmd_spatial_migrate(a):
    st = cached_state()
    plan = plan_spatial_migration(st, default_doc_id=a.doc_id)
    if not a.apply:
        print(json.dumps({"dry_run": True, "plan": plan}, indent=2, sort_keys=True))
        return 0
    if not a.rationale:
        raise SotError("--rationale is required when using --apply")
    specs = []
    for item in plan:
        eid = item["entity_id"]
        if item["outcome"] == "converted":
            specs.append(("spatial.equipment_placed", eid, item["placement_payload"]))
            specs.append(("spatial.migrated", eid, {"outcome": "converted", "target_ids": [eid]}))
        else:
            did = item["debt_id"]
            specs.append(("import_debt.opened", did, {
                "title": f"Ambiguous legacy geometry on {eid}",
                "source_passage": item["source_passage"],
                "reason": item["reason"],
                "affected_entities": [eid],
            }))
            specs.append(("spatial.migrated", eid, {"outcome": "import_debt", "debt_id": did, "reason": item["reason"]}))
    if not specs:
        print(json.dumps({"ok": True, "committed": 0, "plan": []}, indent=2, sort_keys=True))
        return 0
    return _commit_many(specs, a)


def cmd_spatial_view(a):
    st = cached_state()
    mdoc = manifest()
    from . import core
    res = render_spatial_view(st, kind=a.kind, root=core.ROOT, mdoc=mdoc, baseline_id=a.baseline)
    if a.out_svg:
        with open(a.out_svg, "w", encoding="utf-8") as f:
            f.write(res["svg"])
    if a.out_table:
        with open(a.out_table, "w", encoding="utf-8") as f:
            f.write(res["table_markdown"])
    out = {
        "kind": res["kind"],
        "stamp": res["stamp"],
        "rows": res["rows"],
        "checks_summary": res["checks"].get("summary"),
        "out_svg": a.out_svg,
        "out_table": a.out_table,
    }
    if not a.out_svg:
        out["svg"] = res["svg"]
    if not a.out_table:
        out["table_markdown"] = res["table_markdown"]
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0


def cmd_spatial_show(a):
    st = cached_state()
    eid = a.entity_id
    checks = (st.get("v3_spatial") or {}).get("checks") or {}
    if eid in checks:
        rec = checks[eid]
        print(json.dumps({"check_run": rec, "staleness": compute_check_staleness(st, rec)}, indent=2, sort_keys=True))
        return 0
    ent = (st.get("entities") or {}).get(eid)
    if not ent:
        raise SotError(f"[INV-20.unknown_entity] unknown spatial object '{eid}'")
    k = ent.get("kind")
    if k == "equipment":
        out = derive_equipment_world(st, eid)
    elif k == "pipe_route":
        out = derive_route_world(st, eid)
    elif k == "reserved_zone":
        out = derive_zone_world(st, eid)
    else:
        out = {"entity_id": eid, "kind": k, "data": ent.get("data")}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0



_BATCH_OP_MAP = {
    "frame": "spatial.frame_defined",
    "spatial.frame_defined": "spatial.frame_defined",
    "gravity": "spatial.gravity_set",
    "spatial.gravity_set": "spatial.gravity_set",
    "place-equipment": "spatial.equipment_placed",
    "place_equipment": "spatial.equipment_placed",
    "spatial.equipment_placed": "spatial.equipment_placed",
    "place-nozzle": "spatial.nozzle_placed",
    "place_nozzle": "spatial.nozzle_placed",
    "spatial.nozzle_placed": "spatial.nozzle_placed",
    "define-route": "spatial.route_defined",
    "define_route": "spatial.route_defined",
    "spatial.route_defined": "spatial.route_defined",
    "confirm-route": "spatial.route_confirmed",
    "confirm_route": "spatial.route_confirmed",
    "spatial.route_confirmed": "spatial.route_confirmed",
    "define-zone": "spatial.zone_defined",
    "define_zone": "spatial.zone_defined",
    "spatial.zone_defined": "spatial.zone_defined",
}


def cmd_spatial_batch(a):
    raw = a.ops
    if isinstance(raw, str) and raw.startswith("@"):
        with open(raw[1:], "r", encoding="utf-8") as f:
            ops = json.load(f)
    else:
        ops = _jload(raw, "--ops")
    if not isinstance(ops, list) or not ops:
        raise SotError("[GATE.invalid_arguments] spatial batch --ops must be a non-empty JSON array")
    specs = []
    for idx, item in enumerate(ops):
        if not isinstance(item, dict):
            raise SotError(f"[GATE.invalid_arguments] spatial batch op[{idx}] must be a JSON object")
        op_key = str(item.get("op") or item.get("type") or "").strip()
        ev_type = _BATCH_OP_MAP.get(op_key)
        if not ev_type:
            raise SotError(f"[GATE.invalid_arguments] spatial batch op[{idx}] has unsupported op '{op_key}'")
        subj = item.get("subject") or item.get("entity_id") or item.get("equipment_id") or item.get("route_id") or item.get("frame_id") or item.get("zone_id") or ("store" if ev_type == "spatial.gravity_set" else None)
        if not subj:
            raise SotError(f"[GATE.invalid_arguments] spatial batch op[{idx}] missing subject/entity id")
        if isinstance(item.get("payload"), dict):
            payload = dict(item["payload"])
        else:
            skip = {"op", "type", "subject", "entity_id", "equipment_id", "route_id", "frame_id", "zone_id"}
            payload = {k: v for k, v in item.items() if k not in skip}
            if "frame" in payload and "frame_id" not in payload:
                payload["frame_id"] = payload.pop("frame")
            if "line" in payload and "line_id" not in payload:
                payload["line_id"] = payload.pop("line")
            if "port" in payload and "port_id" not in payload:
                payload["port_id"] = payload.pop("port")
        specs.append((ev_type, str(subj), payload))
    return _commit_many(specs, a)


def _configure_subparser(ap, key):
    if key == ("spatial", "frame"):
        ap.add_argument("frame_id")
        ap.add_argument("--parent", default=None, help="Parent frame ID (omit or 'null' for root frame)")
        ap.add_argument("--translation", default="[0,0,0]", help="JSON [x,y,z] translation")
        ap.add_argument("--rotation", default=None, help="JSON rotation ({euler_deg|quaternion|matrix})")
        ap.add_argument("--unit", required=True, help="Declared length unit (e.g. m, mm, ft)")
        ap.add_argument("--description", default=None)
        _add_write_args(ap)
        return cmd_spatial_frame
    if key == ("spatial", "gravity"):
        ap.add_argument("--vector", required=True, help="JSON [gx,gy,gz] gravity vector in m/s^2 (may be [0,0,0])")
        ap.add_argument("--project-id", default="store")
        _add_write_args(ap)
        return cmd_spatial_gravity
    if key == ("spatial", "place-equipment"):
        ap.add_argument("equipment_id")
        ap.add_argument("--frame", required=True)
        ap.add_argument("--origin", required=True, help="JSON [x,y,z] origin in frame")
        ap.add_argument("--rotation", default=None, help="JSON rigid rotation")
        ap.add_argument("--shapes", required=True, help="JSON list of primitive shapes (box/cylinder/cone/sphere)")
        ap.add_argument("--unit", required=True)
        ap.add_argument("--stage", default="design", choices=["design", "as_built"])
        _add_write_args(ap)
        return cmd_spatial_place_equipment
    if key == ("spatial", "place-nozzle"):
        ap.add_argument("equipment_id")
        ap.add_argument("--port", required=True)
        ap.add_argument("--position", required=True, help="JSON [x,y,z] in equipment frame")
        ap.add_argument("--direction", required=True, help="JSON [dx,dy,dz] outward direction")
        ap.add_argument("--unit", required=True)
        _add_write_args(ap)
        return cmd_spatial_place_nozzle
    if key == ("spatial", "define-route"):
        ap.add_argument("route_id")
        ap.add_argument("--line", required=True, help="Existing process_line entity ID")
        ap.add_argument("--frame", required=True)
        ap.add_argument("--start-port", required=True, help="JSON {entity_id, port_id}")
        ap.add_argument("--end-port", required=True, help="JSON {entity_id, port_id}")
        ap.add_argument("--segments", required=True, help="JSON list of straight/arc segments with stable segment_id")
        ap.add_argument("--unit", required=True)
        _add_write_args(ap)
        return cmd_spatial_define_route
    if key == ("spatial", "confirm-route"):
        ap.add_argument("route_id")
        ap.add_argument("--segment-ids", default=None, help="Optional JSON list of segment IDs to confirm")
        ap.add_argument("--note", default=None)
        _add_write_args(ap)
        return cmd_spatial_confirm_route
    if key == ("spatial", "define-zone"):
        ap.add_argument("zone_id")
        ap.add_argument("--zone-type", required=True, choices=sorted(RESERVED_ZONE_TYPES))
        ap.add_argument("--frame", required=True)
        ap.add_argument("--origin", required=True, help="JSON [x,y,z]")
        ap.add_argument("--rotation", default=None, help="JSON rigid rotation")
        ap.add_argument("--shapes", required=True, help="JSON list of primitive shapes")
        ap.add_argument("--unit", required=True)
        ap.add_argument("--owner", default=None, help="Optional owner_entity_id excluded from intrusion")
        _add_write_args(ap)
        return cmd_spatial_define_zone
    if key == ("spatial", "check"):
        ap.add_argument("--kind", default="all", choices=["all", "route_connection", "clash", "clearance", "slope"])
        ap.add_argument("--target", action="append", default=None, help="Filter check to specific entity ID(s), repeatable or comma-separated; 2+ targets use AND semantics on pairwise checks (clash/clearance), 1 target checks it against all others")
        ap.add_argument("--record", action="store_true", help="Record spatial.check_recorded event through the gate")
        ap.add_argument("--run-id", default=None)
        ap.add_argument("--open-clash-findings", action="store_true", help="Open spatial_clash finding(s) for active clashes")
        ap.add_argument("--read-mode", dest="read_mode", help="governed read mode: governing (default), head, or baseline:<id>")
        ap.add_argument("--role", default=None)
        ap.add_argument("--actor", default=None)
        ap.add_argument("--rationale", default=None)
        ap.add_argument("--change-order", default=None)
        ap.add_argument("--dry-run", action="store_true")
        return cmd_spatial_check
    if key == ("spatial", "migrate"):
        ap.add_argument("--apply", action="store_true", help="Commit opt-in migration events through the gate")
        ap.add_argument("--doc-id", default="legacy.cad_geometry")
        ap.add_argument("--role", default=None)
        ap.add_argument("--actor", default=None)
        ap.add_argument("--rationale", default=None)
        ap.add_argument("--change-order", default=None)
        ap.add_argument("--dry-run", action="store_true")
        return cmd_spatial_migrate
    if key == ("spatial", "view"):
        ap.add_argument("--kind", default="plan", choices=["plan", "iso"])
        ap.add_argument("--out-svg", default=None)
        ap.add_argument("--out-table", default=None)
        ap.add_argument("--baseline", default=None)
        return cmd_spatial_view
    if key == ("spatial", "show"):
        ap.add_argument("entity_id")
        return cmd_spatial_show
    if key == ("spatial", "batch"):
        ap.add_argument("--ops", required=True, help="JSON array (or @file.json) of atomic spatial operations")
        _add_write_args(ap)
        return cmd_spatial_batch
    raise SotError(f"unknown Phase 5 command {key}")


def build_phase5_subparser(key):
    ap = argparse.ArgumentParser(prog=f"sot.py {key[0]} {key[1]}")
    fn = _configure_subparser(ap, key)
    return ap, fn


def register_phase5_subparsers(sp):
    gp = sp.add_parser("spatial", help="v3 Phase 5 native spatial geometry, checks, migration, and stamped views")
    gsp = gp.add_subparsers(dest="spatial_cmd", required=True)
    subs = [
        ("frame", "define or update a rigid root/child coordinate frame (INV-19)"),
        ("gravity", "set explicit project gravity vector (may be zero)"),
        ("place-equipment", "place or move equipment with primitive shapes (INV-20)"),
        ("place-nozzle", "set nozzle position & direction on a declared P&ID port"),
        ("define-route", "define or reroute a pipe_route tied to a process_line and ports"),
        ("confirm-route", "confirm attached route segments after an equipment move"),
        ("define-zone", "define a reserved_zone (maintenance, lifting, access, hazardous_area)"),
        ("check", "run deterministic spatial checks (route_connection, clash, clearance, slope)"),
        ("migrate", "opt-in migration of legacy v3 geometry (convert or link import_debt, INV-22)"),
        ("view", "generate stamped Plan or Isometric SVG + table view"),
        ("show", "inspect derived world geometry or check staleness"),
        ("batch", "commit multiple spatial operations atomically (e.g. move + reroute)"),
    ]
    for sname, shelp in subs:
        subp = gsp.add_parser(sname, help=shelp)
        fn = _configure_subparser(subp, ("spatial", sname))
        subp.set_defaults(fn=fn)
