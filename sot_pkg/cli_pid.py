"""v3 Slice 2 CLI commands: pid (add/connect/edit/layout), view (render-pid/fit-check/mark-viewed/diff-since-viewed), baseline milestone (stdlib only)."""
import argparse
import json
import os
import sys

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, check_role, compute_state_hash, manifest
from .pid_graph import CONNECTION_TYPES, PID_ENTITY_KINDS
from .pid_layout import (
    build_layout_task_event,
    build_layout_updated_event,
    check_sheet_fit,
    generate_initial_layout,
)
from .pid_render import render_pid_svg
from .view_access import diff_since_viewed, mark_view_accessed


def _out(obj):
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def _parse_json_arg(raw, label):
    if raw is None:
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SotError(f"invalid JSON for {label}: {exc}")
    if not isinstance(val, dict):
        raise SotError(f"{label} must be a JSON object")
    return val


def cmd_pid_add(a):
    check_role(a.role, "propose")
    data = _parse_json_arg(a.data, "--data")
    if a.tag:
        if a.kind == "line_spec":
            data.setdefault("class_code", a.tag)
        elif a.kind == "process_line":
            data.setdefault("line_number", a.tag)
        elif a.kind == "control_loop":
            data.setdefault("loop_id", a.tag)
        else:
            data.setdefault("tag", a.tag)
    if a.sheet:
        data.setdefault("sheet_id", a.sheet)
    ev = {
        "type": "entity.created",
        "subject": a.id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale or f"add P&ID {a.kind} {a.id}",
        "status": "Preliminary",
        "payload": {
            "kind": a.kind,
            "title": a.title or a.tag or a.id,
            "data": data,
        },
    }
    if a.change_request:
        ev["change_request_ref"] = a.change_request
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "id": a.id, "kind": a.kind, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_edit(a):
    check_role(a.role, "propose")
    data = _parse_json_arg(a.data, "--data")
    if a.tag:
        st = cached_state()
        ent = (st.get("entities") or {}).get(a.id)
        kind = ent.get("kind") if ent else None
        if kind == "line_spec":
            data["class_code"] = a.tag
        elif kind == "process_line":
            data["line_number"] = a.tag
        elif kind == "control_loop":
            data["loop_id"] = a.tag
        else:
            data["tag"] = a.tag
    payload = {"data": data}
    if a.title is not None:
        payload["title"] = a.title
    if a.unset:
        payload["unset"] = [u.strip() for u in a.unset.split(",") if u.strip()]
    ev = {
        "type": "entity.revised",
        "subject": a.id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale or f"edit P&ID object {a.id}",
        "status": "Preliminary",
        "payload": payload,
    }
    if a.change_request:
        ev["change_request_ref"] = a.change_request
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "id": a.id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_connect(a):
    check_role(a.role, "propose")
    if a.unlink:
        ev = {
            "type": "connectivity.unlinked",
            "subject": a.conn_id,
            "role": a.role,
            "actor": a.actor or a.role,
            "rationale": a.rationale or f"unlink connection {a.conn_id}",
        "status": "Preliminary",
            "payload": {"conn_id": a.conn_id},
        }
    else:
        if not a.from_object or not a.to_object:
            raise SotError("--from-object and --to-object are required unless --unlink is set")
        payload = {
            "conn_id": a.conn_id,
            "connection_type": a.connection_type,
            "from_object": a.from_object,
            "to_object": a.to_object,
        }
        if a.from_port:
            payload["from_port"] = a.from_port
        if a.to_port:
            payload["to_port"] = a.to_port
        if a.line_id:
            payload["line_id"] = a.line_id
        ev = {
            "type": "connectivity.linked",
            "subject": a.conn_id,
            "role": a.role,
            "actor": a.actor or a.role,
            "rationale": a.rationale or f"link {a.from_object} -> {a.to_object} ({a.connection_type})",
        "status": "Preliminary",
            "payload": payload,
        }
    if a.change_request:
        ev["change_request_ref"] = a.change_request
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "conn_id": a.conn_id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_layout(a):
    st = cached_state()
    if a.layout_cmd == "show":
        lay = (st.get("v3_layout_hints") or {}).get(a.sheet_id)
        _out({"sheet_id": a.sheet_id, "layout": lay})
        return 0

    check_role(a.role, "propose")
    if a.layout_cmd == "init":
        existing = (st.get("v3_layout_hints") or {}).get(a.sheet_id)
        if existing and not a.force:
            raise SotError(
                f"layout hints already exist for '{a.sheet_id}'; use 'pid layout set' for targeted updates "
                f"(layout is generated once and persisted)"
            )
        lay = generate_initial_layout(
            st,
            a.sheet_id,
            sheet_width=a.width,
            sheet_height=a.height,
            margin=a.margin,
        )
        ev = build_layout_updated_event(
            a.sheet_id,
            objects_patch=lay["objects"],
            routes_patch=lay["routes"],
            sheet_dims={"sheet_width": lay["sheet_width"], "sheet_height": lay["sheet_height"], "margin": lay["margin"]},
            role=a.role,
            actor=a.actor or a.role,
            rationale=a.rationale or f"initialize persisted P&ID layout for {a.sheet_id}",
        )
        res = commit_events_locked([ev], dry_run=a.dry_run)
        _out({"ok": True, "sheet_id": a.sheet_id, "layout": lay, "events": res, "dry_run": a.dry_run})
        return 0

    # a.layout_cmd == "set"
    if not a.object and not a.route:
        raise SotError("either --object or --route is required for 'pid layout set'")
    existing = (st.get("v3_layout_hints") or {}).get(a.sheet_id) or {}
    objs_patch = None
    routes_patch = None
    if a.object:
        cur = dict((existing.get("objects") or {}).get(a.object) or {})
        if a.x is not None:
            cur["x"] = a.x
        if a.y is not None:
            cur["y"] = a.y
        if a.width is not None:
            cur["width"] = a.width
        if a.height is not None:
            cur["height"] = a.height
        if a.orientation is not None:
            cur["orientation"] = a.orientation
        if a.label_box:
            lb = dict(cur.get("label_box") or {})
            lb.update(_parse_json_arg(a.label_box, "--label-box"))
            cur["label_box"] = lb
        objs_patch = {a.object: cur}
    if a.route:
        cur_r = dict((existing.get("routes") or {}).get(a.route) or {})
        if a.waypoints:
            try:
                wps = json.loads(a.waypoints)
            except json.JSONDecodeError as exc:
                raise SotError(f"invalid JSON for --waypoints: {exc}")
            cur_r["waypoints"] = wps
        if a.label_box:
            lb = dict(cur_r.get("label_box") or {})
            lb.update(_parse_json_arg(a.label_box, "--label-box"))
            cur_r["label_box"] = lb
        routes_patch = {a.route: cur_r}

    ev = build_layout_updated_event(
        a.sheet_id,
        objects_patch=objs_patch,
        routes_patch=routes_patch,
        role=a.role,
        actor=a.actor or a.role,
        rationale=a.rationale or f"update layout hint on {a.sheet_id}",
    )
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "sheet_id": a.sheet_id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_view_render_pid(a):
    st = cached_state()
    mdoc = manifest()
    svg_text, payload = render_pid_svg(
        st,
        a.sheet_id,
        view_id=a.view_id,
        baseline_id=a.baseline,
        mdoc=mdoc,
        strict_fit=a.strict_fit,
    )
    if a.output:
        os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(svg_text)
        _out({"ok": True, "output": a.output, "stamp": payload["stamp"], "fit": payload["fit"]})
    else:
        sys.stdout.write(svg_text)
    return 0


def cmd_view_fit_check(a):
    st = cached_state()
    rep = check_sheet_fit(st, a.sheet_id)
    raised = None
    if a.raise_tasks and not rep["ok"]:
        check_role(a.role or "contributor", "propose")
        ev = build_layout_task_event(st, a.sheet_id, rep, role=a.role or "contributor", actor=a.actor or a.role or "renderer")
        if ev:
            res = commit_events_locked([ev], dry_run=a.dry_run)
            raised = {"issue_id": ev["subject"], "events": res, "dry_run": a.dry_run}
    out = {**rep}
    if raised is not None:
        out["raised_task"] = raised
    _out(out)
    return 0 if rep["ok"] else 1


def cmd_view_mark_viewed(a):
    st = cached_state()
    rec = mark_view_accessed(st, a.view_id, a.actor)
    _out({"ok": True, "access": rec})
    return 0


def cmd_view_diff_since_viewed(a):
    st = cached_state()
    rep = diff_since_viewed(
        st,
        a.view_id,
        actor=a.actor,
        from_milestone=a.from_milestone,
        to_milestone=a.to_milestone,
    )
    _out(rep)
    return 0


def cmd_baseline_milestone(a):
    check_role(a.role, "propose")
    st = cached_state()
    bl_id = a.baseline
    if bl_id:
        bl = (st.get("baselines") or {}).get(bl_id)
        if not bl:
            raise SotError(f"unknown baseline '{bl_id}'")
        ev_seq = int(bl.get("seq", st.get("head_seq", 0)))
        st_hash = bl.get("state_hash") or compute_state_hash(st)
    else:
        ev_seq = int(st.get("head_seq", st.get("event_count", 0)))
        st_hash = compute_state_hash(st)
    ev = {
        "type": "milestone.labeled",
        "subject": f"milestone.{a.label}",
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "payload": {
            "label": a.label,
            "baseline_id": bl_id,
            "event_seq": ev_seq,
            "state_hash": st_hash,
        },
    }
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "label": a.label, "event_seq": ev_seq, "state_hash": st_hash, "events": res, "dry_run": a.dry_run})
    return 0


def register_pid_subparsers(sp):
    """Register top-level 'pid' subcommand (add, connect, edit, layout)."""
    pp = sp.add_parser("pid", help="v3 Slice 2 native P&ID connectivity graph and layout hints")
    psp = pp.add_subparsers(dest="pid_cmd", required=True)

    pa = psp.add_parser("add", help="add a P&ID object through the commit gate")
    pa.add_argument("id")
    pa.add_argument("--kind", required=True, choices=sorted(PID_ENTITY_KINDS))
    pa.add_argument("--tag")
    pa.add_argument("--title")
    pa.add_argument("--sheet")
    pa.add_argument("--data", help="JSON object of entity data fields")
    pa.add_argument("--role", default="contributor")
    pa.add_argument("--actor")
    pa.add_argument("--rationale")
    pa.add_argument("--change-request")
    pa.add_argument("--dry-run", action="store_true")
    pa.set_defaults(fn=cmd_pid_add)

    pe = psp.add_parser("edit", help="edit attributes of a P&ID object (never touches layout hints)")
    pe.add_argument("id")
    pe.add_argument("--tag")
    pe.add_argument("--title")
    pe.add_argument("--data", help="JSON object of fields to update")
    pe.add_argument("--unset", help="comma-separated field names to unset")
    pe.add_argument("--role", default="contributor")
    pe.add_argument("--actor")
    pe.add_argument("--rationale")
    pe.add_argument("--change-request")
    pe.add_argument("--dry-run", action="store_true")
    pe.set_defaults(fn=cmd_pid_edit)

    pc = psp.add_parser("connect", help="link or unlink typed P&ID connections through the commit gate")
    pc.add_argument("conn_id")
    pc.add_argument("--type", dest="connection_type", default="process", choices=sorted(CONNECTION_TYPES))
    pc.add_argument("--from-object")
    pc.add_argument("--from-port")
    pc.add_argument("--to-object")
    pc.add_argument("--to-port")
    pc.add_argument("--line-id")
    pc.add_argument("--unlink", action="store_true")
    pc.add_argument("--role", default="contributor")
    pc.add_argument("--actor")
    pc.add_argument("--rationale")
    pc.add_argument("--change-request")
    pc.add_argument("--dry-run", action="store_true")
    pc.set_defaults(fn=cmd_pid_connect)

    pl = psp.add_parser("layout", help="manage persisted P&ID layout hints (init/set/show)")
    plsp = pl.add_subparsers(dest="layout_cmd", required=True)

    pli = plsp.add_parser("init", help="generate initial layout once and persist via layout.updated")
    pli.add_argument("sheet_id")
    pli.add_argument("--width", type=int, default=1200)
    pli.add_argument("--height", type=int, default=800)
    pli.add_argument("--margin", type=int, default=40)
    pli.add_argument("--force", action="store_true")
    pli.add_argument("--role", default="contributor")
    pli.add_argument("--actor")
    pli.add_argument("--rationale")
    pli.add_argument("--dry-run", action="store_true")
    pli.set_defaults(fn=cmd_pid_layout)

    pls = plsp.add_parser("set", help="update a single object or route layout hint via layout.updated")
    pls.add_argument("sheet_id")
    pls.add_argument("--object")
    pls.add_argument("--route")
    pls.add_argument("--x", type=float)
    pls.add_argument("--y", type=float)
    pls.add_argument("--width", type=float)
    pls.add_argument("--height", type=float)
    pls.add_argument("--orientation", type=float)
    pls.add_argument("--label-box", help="JSON dict patch for label_box (dx, dy, x, y, max_width, max_lines, font_size)")
    pls.add_argument("--waypoints", help="JSON list of [x, y] waypoints for --route")
    pls.add_argument("--role", default="contributor")
    pls.add_argument("--actor")
    pls.add_argument("--rationale")
    pls.add_argument("--dry-run", action="store_true")
    pls.set_defaults(fn=cmd_pid_layout)

    plsh = plsp.add_parser("show", help="inspect persisted layout hints for a sheet")
    plsh.add_argument("sheet_id")
    plsh.set_defaults(fn=cmd_pid_layout)


SLICE2_VERB_SUBS = (
    ("view", "render-pid"),
    ("view", "fit-check"),
    ("view", "mark-viewed"),
    ("view", "diff-since-viewed"),
    ("baseline", "milestone"),
)


def build_slice2_subparser(key):
    """Return (ArgumentParser, handler_fn) for Slice 2 extensions of 'view' and 'baseline'."""
    verb, sub = key
    ap = argparse.ArgumentParser(prog=f"sot.py {verb} {sub}")
    if key == ("view", "render-pid"):
        ap.add_argument("sheet_id")
        ap.add_argument("--view-id")
        ap.add_argument("--baseline")
        ap.add_argument("--output", "-o")
        ap.add_argument("--strict-fit", action="store_true")
        return ap, cmd_view_render_pid
    if key == ("view", "fit-check"):
        ap.add_argument("sheet_id")
        ap.add_argument("--raise-tasks", action="store_true")
        ap.add_argument("--role", default="contributor")
        ap.add_argument("--actor")
        ap.add_argument("--dry-run", action="store_true")
        ap.add_argument("--json", action="store_true", default=True)
        return ap, cmd_view_fit_check
    if key == ("view", "mark-viewed"):
        ap.add_argument("view_id")
        ap.add_argument("--actor", required=True)
        return ap, cmd_view_mark_viewed
    if key == ("view", "diff-since-viewed"):
        ap.add_argument("view_id")
        ap.add_argument("--actor")
        ap.add_argument("--from-milestone")
        ap.add_argument("--to-milestone")
        ap.add_argument("--json", action="store_true", default=True)
        return ap, cmd_view_diff_since_viewed
    # ("baseline", "milestone")
    ap.add_argument("label")
    ap.add_argument("--baseline")
    ap.add_argument("--role", required=True)
    ap.add_argument("--actor")
    ap.add_argument("--rationale", required=True)
    ap.add_argument("--dry-run", action="store_true")
    return ap, cmd_baseline_milestone
