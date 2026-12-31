"""v3 Slice 2 CLI commands: pid (add/connect/edit/remove/batch/layout), view (render-pid/fit-check/mark-viewed/diff-since-viewed), baseline milestone (stdlib only)."""
import argparse
import json
import os
import sys

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, check_role, compute_state_hash, manifest
from .gov_cli import _parse_evidence_args as parse_evidence_arg
from .pid_graph import CONNECTION_TYPES, PID_ENTITY_KINDS, get_sheet_objects, is_pid_deleted
from .pid_layout import (
    build_layout_task_events,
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
        return dict(raw)
    try:
        val = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SotError(f"invalid JSON for {label}: {exc}")
    if not isinstance(val, dict):
        raise SotError(f"{label} must be a JSON object")
    return val


def _apply_tag_field(data, kind, tag):
    if not tag:
        return
    if kind == "line_spec":
        data["class_code"] = tag
    elif kind == "process_line":
        data["line_number"] = tag
    elif kind == "control_loop":
        data["loop_id"] = tag
    else:
        data["tag"] = tag


def _attach_opt_fields(ev, evidence_raw=None, change_request=None):
    if evidence_raw:
        ev["evidence"] = parse_evidence_arg(evidence_raw)
    if change_request:
        ev.setdefault("payload", {})["change_request_ref"] = change_request
        ev["change_request_ref"] = change_request


def _build_add_event(obj_id, kind, *, tag=None, title=None, sheet=None, data=None, role="contributor", actor=None, rationale=None, evidence=None, change_request=None):
    d = dict(data or {})
    if tag:
        if kind == "line_spec":
            d.setdefault("class_code", tag)
        elif kind == "process_line":
            d.setdefault("line_number", tag)
        elif kind == "control_loop":
            d.setdefault("loop_id", tag)
        else:
            d.setdefault("tag", tag)
    if sheet:
        d.setdefault("sheet_id", sheet)
    ev = {
        "type": "entity.created",
        "subject": obj_id,
        "role": role,
        "actor": actor or role,
        "rationale": rationale or f"add P&ID {kind} {obj_id}",
        "status": "Preliminary",
        "payload": {"kind": kind, "title": title or tag or obj_id, "data": d},
    }
    _attach_opt_fields(ev, evidence, change_request)
    return ev


def _build_edit_event(ent, obj_id, *, tag=None, title=None, data=None, unset_keys=None, role="contributor", actor=None, rationale=None, evidence=None, change_request=None):
    d = dict(data or {})
    kind = ent.get("kind") if isinstance(ent, dict) else None
    if tag:
        _apply_tag_field(d, kind, tag)
    unset_list = [u.strip() for u in (unset_keys or []) if str(u).strip()]
    if unset_list:
        cur_data = (ent.get("data") if isinstance(ent, dict) else None) or {}
        for k in unset_list:
            if k == "deleted":
                raise SotError(f"[INV-05.invalid_unset] cannot unset protected field '{k}' on '{obj_id}'")
            if ent is not None and k not in cur_data:
                raise SotError(f"[INV-05.unset_missing_field] field '{k}' is not set on '{obj_id}'")
            d[k] = None
    payload = {"data": d}
    if title is not None:
        payload["title"] = title
    if unset_list:
        payload["unset"] = unset_list
    ev = {
        "type": "entity.revised",
        "subject": obj_id,
        "role": role,
        "actor": actor or role,
        "rationale": rationale or f"edit P&ID object {obj_id}",
        "status": "Preliminary",
        "payload": payload,
    }
    _attach_opt_fields(ev, evidence, change_request)
    return ev


def _build_remove_events(conns, obj_id, *, reason=None, unlink_connections=False, role="contributor", actor=None, evidence=None, change_request=None):
    evs = []
    if unlink_connections:
        for cid, conn in sorted((conns or {}).items()):
            if obj_id in (conn.get("from_object"), conn.get("to_object"), conn.get("line_id")):
                uev = {
                    "type": "connectivity.unlinked",
                    "subject": cid,
                    "role": role,
                    "actor": actor or role,
                    "rationale": f"unlink connection {cid} before removing {obj_id}",
                    "status": "Preliminary",
                    "payload": {"conn_id": cid},
                }
                _attach_opt_fields(uev, evidence, change_request)
                evs.append(uev)
    rev = {
        "type": "pid.removed",
        "subject": obj_id,
        "role": role,
        "actor": actor or role,
        "rationale": reason or f"remove P&ID object {obj_id}",
        "status": "Preliminary",
        "payload": {"reason": reason or f"remove P&ID object {obj_id}"},
    }
    _attach_opt_fields(rev, evidence, change_request)
    evs.append(rev)
    return evs


def _build_connect_event(conn_id, *, connection_type="process", from_object=None, from_port=None, to_object=None, to_port=None, line_id=None, unlink=False, role="contributor", actor=None, rationale=None, evidence=None, change_request=None):
    if unlink:
        ev = {
            "type": "connectivity.unlinked",
            "subject": conn_id,
            "role": role,
            "actor": actor or role,
            "rationale": rationale or f"unlink connection {conn_id}",
            "status": "Preliminary",
            "payload": {"conn_id": conn_id},
        }
    else:
        if not from_object or not to_object:
            raise SotError("--from-object and --to-object are required unless --unlink is set")
        payload = {
            "conn_id": conn_id,
            "connection_type": connection_type,
            "from_object": from_object,
            "to_object": to_object,
        }
        if from_port:
            payload["from_port"] = from_port
        if to_port:
            payload["to_port"] = to_port
        if line_id:
            payload["line_id"] = line_id
        ev = {
            "type": "connectivity.linked",
            "subject": conn_id,
            "role": role,
            "actor": actor or role,
            "rationale": rationale or f"link {from_object} -> {to_object} ({connection_type})",
            "status": "Preliminary",
            "payload": payload,
        }
    _attach_opt_fields(ev, evidence, change_request)
    return ev


def cmd_pid_add(a):
    check_role(a.role, "propose")
    ev = _build_add_event(
        a.id, a.kind, tag=a.tag, title=a.title, sheet=a.sheet,
        data=_parse_json_arg(a.data, "--data"), role=a.role, actor=a.actor,
        rationale=a.rationale, evidence=a.evidence, change_request=a.change_request,
    )
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "id": a.id, "kind": a.kind, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_edit(a):
    check_role(a.role, "propose")
    st = cached_state()
    ent = (st.get("entities") or {}).get(a.id)
    if ent is None:
        raise SotError(f"unknown P&ID object '{a.id}'")
    unset_keys = [u.strip() for u in a.unset.split(",") if u.strip()] if a.unset else []
    ev = _build_edit_event(
        ent, a.id, tag=a.tag, title=a.title, data=_parse_json_arg(a.data, "--data"),
        unset_keys=unset_keys, role=a.role, actor=a.actor, rationale=a.rationale,
        evidence=a.evidence, change_request=a.change_request,
    )
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "id": a.id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_remove(a):
    check_role(a.role, "propose")
    st = cached_state()
    evs = _build_remove_events(
        st.get("v3_connections") or {}, a.id, reason=a.reason or a.rationale,
        unlink_connections=bool(a.unlink_connections), role=a.role, actor=a.actor,
        evidence=a.evidence, change_request=a.change_request,
    )
    res = commit_events_locked(evs, dry_run=a.dry_run)
    _out({"ok": True, "id": a.id, "removed": True, "unlinked_count": len(evs) - 1, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_connect(a):
    check_role(a.role, "propose")
    ev = _build_connect_event(
        a.conn_id, connection_type=a.connection_type, from_object=a.from_object, from_port=a.from_port,
        to_object=a.to_object, to_port=a.to_port, line_id=a.line_id, unlink=bool(a.unlink),
        role=a.role, actor=a.actor, rationale=a.rationale, evidence=a.evidence, change_request=a.change_request,
    )
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "conn_id": a.conn_id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_batch(a):
    check_role(a.role, "propose")
    if not os.path.isfile(a.file):
        raise SotError(f"batch ops file not found: {a.file}")
    try:
        with open(a.file, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except json.JSONDecodeError as exc:
        raise SotError(f"invalid JSON in batch file '{a.file}': {exc}")
    ops = raw.get("ops") if isinstance(raw, dict) else raw
    if not isinstance(ops, list) or not ops:
        raise SotError("batch file must contain a non-empty JSON array of operations (or {'ops': [...]})")

    st = cached_state()
    sim_ents = {k: {"kind": v.get("kind"), "data": dict(v.get("data") or {})} for k, v in (st.get("entities") or {}).items()}
    sim_conns = dict(st.get("v3_connections") or {})
    events = []

    for idx, op in enumerate(ops):
        if not isinstance(op, dict) or not op.get("op"):
            raise SotError(f"batch op[{idx}] must be an object with an 'op' field")
        kind_op = str(op["op"]).strip().lower()
        op_role = op.get("role") or a.role
        op_actor = op.get("actor") or a.actor or op_role
        if op_role != a.role or (op.get("actor") and op.get("actor") != (a.actor or a.role)):
            raise SotError(f"[FR-22.identity_binding] batch op[{idx}] cannot change the batch caller's role or actor")
        op_rat = op.get("rationale") or a.rationale
        op_ev = op.get("evidence") or a.evidence
        op_cr = op.get("change_request") or a.change_request

        if kind_op == "add":
            oid = str(op["id"])
            ekind = str(op["kind"])
            ev = _build_add_event(
                oid, ekind, tag=op.get("tag"), title=op.get("title"), sheet=op.get("sheet"),
                data=op.get("data") or {}, role=op_role, actor=op_actor,
                rationale=op_rat, evidence=op_ev, change_request=op_cr,
            )
            sim_ents[oid] = {"kind": ekind, "data": dict(ev["payload"]["data"])}
            events.append(ev)
        elif kind_op == "edit":
            oid = str(op["id"])
            ent = sim_ents.get(oid)
            if ent is None:
                raise SotError(f"batch op[{idx}] edit targets unknown object '{oid}'")
            unset_raw = op.get("unset")
            unset_keys = unset_raw if isinstance(unset_raw, list) else ([u.strip() for u in str(unset_raw).split(",") if u.strip()] if unset_raw else [])
            ev = _build_edit_event(
                ent, oid, tag=op.get("tag"), title=op.get("title"), data=op.get("data") or {},
                unset_keys=unset_keys, role=op_role, actor=op_actor,
                rationale=op_rat, evidence=op_ev, change_request=op_cr,
            )
            for dk, dv in ev["payload"]["data"].items():
                if dv is None:
                    ent["data"].pop(dk, None)
                else:
                    ent["data"][dk] = dv
            events.append(ev)
        elif kind_op == "remove":
            oid = str(op["id"])
            revs = _build_remove_events(
                sim_conns, oid, reason=op.get("reason") or op_rat,
                unlink_connections=bool(op.get("unlink_connections", False)),
                role=op_role, actor=op_actor, evidence=op_ev, change_request=op_cr,
            )
            for r in revs:
                if r["type"] == "connectivity.unlinked":
                    sim_conns.pop(r["subject"], None)
            if oid in sim_ents:
                sim_ents[oid]["data"]["deleted"] = True
            events.extend(revs)
        elif kind_op == "connect":
            cid = str(op["conn_id"])
            ev = _build_connect_event(
                cid, connection_type=op.get("connection_type") or "process",
                from_object=op.get("from_object"), from_port=op.get("from_port"),
                to_object=op.get("to_object"), to_port=op.get("to_port"),
                line_id=op.get("line_id"), unlink=bool(op.get("unlink", False)),
                role=op_role, actor=op_actor, rationale=op_rat, evidence=op_ev, change_request=op_cr,
            )
            if ev["type"] == "connectivity.unlinked":
                sim_conns.pop(cid, None)
            else:
                sim_conns[cid] = dict(ev["payload"])
            events.append(ev)
        elif kind_op == "layout_set":
            sid = str(op["sheet_id"])
            ev = build_layout_updated_event(
                sid, objects_patch=op.get("objects"), routes_patch=op.get("routes"),
                remove_objects=op.get("remove_objects"), remove_routes=op.get("remove_routes"),
                role=op_role, actor=op_actor, rationale=op_rat or f"batch layout update on {sid}",
                evidence=parse_evidence_arg(op_ev) if op_ev else None,
            )
            events.append(ev)
        else:
            raise SotError(f"unsupported batch op[{idx}] '{kind_op}' (expected add, edit, remove, connect, layout_set)")

    from .governance import AuthorityError, check_authority_events
    from .policy_actions import enforce_auxiliary_policy
    from .gov_principals import apply_principal_defaults, get_principal_context
    enforce_auxiliary_policy(st, "pid.batch", role=a.role, actor=a.actor, subject="pid.batch")
    checked_events = []
    for idx_ev in events:
        checked = dict(idx_ev)
        if get_principal_context().get("actor_assurance") == "token_bound":
            apply_principal_defaults(checked)
        else:
            checked["actor_assurance"] = "self_asserted"
            checked.pop("principal_type", None)
        checked_events.append(checked)
    errs, _ = check_authority_events(st, checked_events)
    if errs:
        raise AuthorityError(errs[0].get("subject"), errs)
    res = commit_events_locked(events, dry_run=a.dry_run)
    _out({"ok": True, "op_count": len(ops), "event_count": len(events), "events": res, "dry_run": a.dry_run})
    return 0


def cmd_pid_layout(a):
    st = cached_state()
    if a.layout_cmd == "show":
        lay = (st.get("v3_layout_hints") or {}).get(a.sheet_id)
        _out({"sheet_id": a.sheet_id, "layout": lay})
        return 0

    check_role(a.role, "propose")
    ev_list = parse_evidence_arg(a.evidence) if getattr(a, "evidence", None) else None
    if a.layout_cmd == "init":
        existing = (st.get("v3_layout_hints") or {}).get(a.sheet_id)
        if existing and not a.force:
            raise SotError(
                f"layout hints already exist for '{a.sheet_id}'; use 'pid layout set' for targeted updates "
                f"(layout is generated once and persisted)"
            )
        lay = generate_initial_layout(st, a.sheet_id, sheet_width=a.width, sheet_height=a.height, margin=a.margin)
        ev = build_layout_updated_event(
            a.sheet_id, objects_patch=lay["objects"], routes_patch=lay["routes"],
            sheet_dims={"sheet_width": lay["sheet_width"], "sheet_height": lay["sheet_height"], "margin": lay["margin"]},
            role=a.role, actor=a.actor or a.role,
            rationale=a.rationale or f"initialize persisted P&ID layout for {a.sheet_id}", evidence=ev_list,
        )
        res = commit_events_locked([ev], dry_run=a.dry_run)
        _out({"ok": True, "sheet_id": a.sheet_id, "layout": lay, "events": res, "dry_run": a.dry_run})
        return 0

    if a.layout_cmd == "prune":
        existing = (st.get("v3_layout_hints") or {}).get(a.sheet_id) or {}
        active = get_sheet_objects(st, a.sheet_id)
        rem_objs = sorted(oid for oid in (existing.get("objects") or {}) if oid not in active)
        rem_routes = sorted(lid for lid in (existing.get("routes") or {}) if lid not in active)
        if not rem_objs and not rem_routes:
            _out({"ok": True, "sheet_id": a.sheet_id, "removed_objects": [], "removed_routes": [], "events": [], "dry_run": a.dry_run})
            return 0
        ev = build_layout_updated_event(
            a.sheet_id, remove_objects=rem_objs, remove_routes=rem_routes,
            role=a.role, actor=a.actor or a.role,
            rationale=a.rationale or f"prune orphaned layout hints on {a.sheet_id}", evidence=ev_list,
        )
        res = commit_events_locked([ev], dry_run=a.dry_run)
        _out({"ok": True, "sheet_id": a.sheet_id, "removed_objects": rem_objs, "removed_routes": rem_routes, "events": res, "dry_run": a.dry_run})
        return 0

    # a.layout_cmd == "set"
    rem_objs = list(getattr(a, "remove_object", None) or [])
    rem_routes = list(getattr(a, "remove_route", None) or [])
    if not a.object and not a.route and not rem_objs and not rem_routes:
        raise SotError("one of --object, --route, --remove-object, or --remove-route is required for 'pid layout set'")
    existing = (st.get("v3_layout_hints") or {}).get(a.sheet_id) or {}
    objs_patch = None
    routes_patch = None
    if a.object:
        cur = dict((existing.get("objects") or {}).get(a.object) or {})
        for attr in ("x", "y", "width", "height", "orientation"):
            val = getattr(a, attr, None)
            if val is not None:
                cur[attr] = val
        if a.label_box:
            lb = dict(cur.get("label_box") or {})
            lb.update(_parse_json_arg(a.label_box, "--label-box"))
            cur["label_box"] = lb
        objs_patch = {a.object: cur}
    if a.route:
        cur_r = dict((existing.get("routes") or {}).get(a.route) or {})
        if a.waypoints:
            try:
                cur_r["waypoints"] = json.loads(a.waypoints)
            except json.JSONDecodeError as exc:
                raise SotError(f"invalid JSON for --waypoints: {exc}")
        if a.label_box:
            lb = dict(cur_r.get("label_box") or {})
            lb.update(_parse_json_arg(a.label_box, "--label-box"))
            cur_r["label_box"] = lb
        routes_patch = {a.route: cur_r}

    ev = build_layout_updated_event(
        a.sheet_id, objects_patch=objs_patch, routes_patch=routes_patch,
        remove_objects=rem_objs or None, remove_routes=rem_routes or None,
        role=a.role, actor=a.actor or a.role,
        rationale=a.rationale or f"update layout hint on {a.sheet_id}", evidence=ev_list,
    )
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "sheet_id": a.sheet_id, "events": res, "dry_run": a.dry_run})
    return 0


def cmd_view_render_pid(a):
    st = cached_state()
    mdoc = manifest()
    svg_text, payload = render_pid_svg(
        st, a.sheet_id, view_id=a.view_id, baseline_id=a.baseline,
        milestone_label=getattr(a, "milestone", None), mdoc=mdoc, strict_fit=a.strict_fit,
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
    if not a.raise_tasks:
        check_role(a.role or "observer", "view")
    rep = check_sheet_fit(st, a.sheet_id)
    out = {**rep}
    if a.raise_tasks and not rep["ok"]:
        eff_role = a.role or "contributor"
        check_role(eff_role, "propose")
        evs, reused = build_layout_task_events(st, a.sheet_id, rep, role=eff_role, actor=a.actor or eff_role or "renderer")
        raised_tasks = []
        if evs:
            res = commit_events_locked(evs, dry_run=a.dry_run)
            for ev, r_ev in zip(evs, res):
                raised_tasks.append({"issue_id": ev["subject"], "problem_key": ev["payload"]["details"]["problem_key"], "event_id": r_ev.get("event_id"), "dry_run": a.dry_run})
        out["raised_tasks"] = raised_tasks
        out["reused_tasks"] = reused
        if raised_tasks:
            out["raised_task"] = {"issue_id": raised_tasks[0]["issue_id"], "events": res, "dry_run": a.dry_run}
        elif reused:
            out["raised_task"] = {"issue_id": reused[0]["issue_id"], "reused": True, "events": [], "dry_run": a.dry_run}
    _out(out)
    return 0 if rep["ok"] else 1


def cmd_view_mark_viewed(a):
    st = cached_state()
    rec = mark_view_accessed(st, a.view_id, a.actor, role=getattr(a, "role", None))
    _out({"ok": True, "access": rec})
    return 0


def cmd_view_diff_since_viewed(a):
    st = cached_state()
    rep = diff_since_viewed(st, a.view_id, actor=a.actor, from_milestone=a.from_milestone, to_milestone=a.to_milestone)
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
        "payload": {"label": a.label, "baseline_id": bl_id, "event_seq": ev_seq, "state_hash": st_hash},
    }
    _attach_opt_fields(ev, getattr(a, "evidence", None))
    res = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "label": a.label, "baseline_id": bl_id, "event_seq": ev_seq, "state_hash": st_hash, "events": res, "dry_run": a.dry_run})
    return 0


def _add_common_write_args(p):
    p.add_argument("--role", default="contributor")
    p.add_argument("--actor")
    p.add_argument("--rationale")
    p.add_argument("--change-request", "--change-order", dest="change_request")
    p.add_argument("--evidence", action="append", help="optional evidence 'kind:ref' (repeatable)")
    p.add_argument("--dry-run", action="store_true")


def register_pid_subparsers(sp):
    """Register top-level 'pid' subcommand (add, edit, remove, connect, batch, layout)."""
    pp = sp.add_parser("pid", help="v3 Slice 2 native P&ID connectivity graph and layout hints")
    psp = pp.add_subparsers(dest="pid_cmd", required=True)

    pa = psp.add_parser("add", help="add a P&ID connectivity entity through the commit gate")
    pa.add_argument("id")
    pa.add_argument("--kind", required=True, choices=sorted(PID_ENTITY_KINDS))
    pa.add_argument("--tag")
    pa.add_argument("--title")
    pa.add_argument("--sheet")
    pa.add_argument("--data", help="JSON object of entity fields")
    _add_common_write_args(pa)
    pa.set_defaults(fn=cmd_pid_add)

    pe = psp.add_parser("edit", help="edit attributes of a P&ID entity (never modifies layout hints)")
    pe.add_argument("id")
    pe.add_argument("--tag")
    pe.add_argument("--title")
    pe.add_argument("--data", help="JSON object of updated fields")
    pe.add_argument("--unset", help="comma-separated field names to unset")
    _add_common_write_args(pe)
    pe.set_defaults(fn=cmd_pid_edit)

    pr = psp.add_parser("remove", help="tombstone a P&ID entity via pid.removed (never erased from history)")
    pr.add_argument("id")
    pr.add_argument("--reason", help="removal rationale")
    pr.add_argument("--unlink-connections", action="store_true", help="atomically unlink connections referencing this object first")
    _add_common_write_args(pr)
    pr.set_defaults(fn=cmd_pid_remove)

    pc = psp.add_parser("connect", help="link or unlink a typed P&ID connection (process, impulse, signal)")
    pc.add_argument("conn_id")
    pc.add_argument("--type", dest="connection_type", default="process", choices=sorted(CONNECTION_TYPES))
    pc.add_argument("--from-object")
    pc.add_argument("--from-port")
    pc.add_argument("--to-object")
    pc.add_argument("--to-port")
    pc.add_argument("--line-id")
    pc.add_argument("--unlink", action="store_true")
    _add_common_write_args(pc)
    pc.set_defaults(fn=cmd_pid_connect)

    pb = psp.add_parser("batch", help="apply multiple P&ID operations atomically through the commit gate")
    pb.add_argument("--file", required=True, help="JSON file containing a list of ops (or {'ops': [...]})")
    _add_common_write_args(pb)
    pb.set_defaults(fn=cmd_pid_batch)

    pl = psp.add_parser("layout", help="manage persisted non-authoritative P&ID sheet layout hints")
    plsp = pl.add_subparsers(dest="layout_cmd", required=True)
    pli = plsp.add_parser("init", help="generate initial layout once and persist via layout.updated")
    pli.add_argument("sheet_id")
    pli.add_argument("--width", type=int, default=1200)
    pli.add_argument("--height", type=int, default=800)
    pli.add_argument("--margin", type=int, default=40)
    pli.add_argument("--force", action="store_true")
    _add_common_write_args(pli)
    pli.set_defaults(fn=cmd_pid_layout)

    pls = plsp.add_parser("set", help="update or remove object/route layout hints via layout.updated")
    pls.add_argument("sheet_id")
    pls.add_argument("--object")
    pls.add_argument("--route")
    pls.add_argument("--remove-object", action="append")
    pls.add_argument("--remove-route", action="append")
    pls.add_argument("--x", type=float)
    pls.add_argument("--y", type=float)
    pls.add_argument("--width", type=float)
    pls.add_argument("--height", type=float)
    pls.add_argument("--orientation", type=float)
    pls.add_argument("--label-box", help="JSON object patching label_box")
    pls.add_argument("--waypoints", help="JSON array of [x, y] route waypoints")
    _add_common_write_args(pls)
    pls.set_defaults(fn=cmd_pid_layout)

    plp = plsp.add_parser("prune", help="remove orphaned layout hints for inactive or removed objects")
    plp.add_argument("sheet_id")
    _add_common_write_args(plp)
    plp.set_defaults(fn=cmd_pid_layout)

    plsh = plsp.add_parser("show", help="show persisted layout hints for a sheet")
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
        ap.add_argument("--milestone")
        ap.add_argument("--output", "-o")
        ap.add_argument("--strict-fit", action="store_true")
        return ap, cmd_view_render_pid
    if key == ("view", "fit-check"):
        ap.add_argument("sheet_id")
        ap.add_argument("--raise-tasks", action="store_true")
        ap.add_argument("--role", default=None)
        ap.add_argument("--actor")
        ap.add_argument("--dry-run", action="store_true")
        ap.add_argument("--json", action="store_true", default=True)
        return ap, cmd_view_fit_check
    if key == ("view", "mark-viewed"):
        ap.add_argument("view_id")
        ap.add_argument("--actor", required=True)
        ap.add_argument("--role", default=None)
        return ap, cmd_view_mark_viewed
    if key == ("view", "diff-since-viewed"):
        ap.add_argument("view_id")
        ap.add_argument("--actor")
        ap.add_argument("--from-milestone")
        ap.add_argument("--to-milestone")
        ap.add_argument("--json", action="store_true", default=True)
        return ap, cmd_view_diff_since_viewed
    ap.add_argument("label")
    ap.add_argument("--baseline")
    ap.add_argument("--role", required=True)
    ap.add_argument("--actor")
    ap.add_argument("--rationale", required=True)
    ap.add_argument("--evidence", action="append")
    ap.add_argument("--dry-run", action="store_true")
    return ap, cmd_baseline_milestone
