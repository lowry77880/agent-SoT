"""v3 Slice 2 native P&ID connectivity graph model and commit-gate integrity checks (stdlib only)."""
import copy

from .core import SotError
from .fact_once import get_entity_field_resolved, is_fact_ref

PID_ENTITY_KINDS = frozenset({
    "equipment",
    "line_spec",
    "process_line",
    "valve",
    "instrument",
    "control_loop",
})

PID_SHEET_OBJECT_KINDS = frozenset({
    "equipment",
    "process_line",
    "valve",
    "instrument",
    "control_loop",
})

CONNECTION_TYPES = frozenset({"process", "impulse", "signal"})

# Allowed (from_kind, to_kind) sets per connection_type
_CONN_KIND_RULES = {
    "process": (
        frozenset({"equipment", "valve", "process_line"}),
        frozenset({"equipment", "valve", "process_line"}),
    ),
    "impulse": (
        frozenset({"process_line", "equipment", "valve"}),
        frozenset({"instrument"}),
    ),
    "signal": (
        frozenset({"instrument", "control_loop"}),
        frozenset({"instrument", "valve", "equipment", "control_loop"}),
    ),
}

DEFAULT_PORTS_BY_KIND = {
    "valve": ("IN", "OUT", "ACTUATOR"),
    "instrument": ("PROCESS", "TAP", "SIGNAL_IN", "SIGNAL_OUT"),
    "process_line": ("START", "END", "TAP"),
    "control_loop": ("IN", "OUT"),
}


def entity_tag(ent):
    """Return canonical human-facing tag/code for a P&ID entity, or None."""
    if not isinstance(ent, dict):
        return None
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    kind = ent.get("kind")
    if kind == "line_spec":
        return str(d.get("class_code") or d.get("tag") or "").strip() or None
    if kind == "process_line":
        return str(d.get("line_number") or d.get("tag") or "").strip() or None
    if kind == "control_loop":
        return str(d.get("loop_id") or d.get("tag") or "").strip() or None
    return str(d.get("tag") or "").strip() or None


def entity_sheet_id(ent):
    """Return the P&ID sheet_id an entity is assigned to, or None."""
    if not isinstance(ent, dict):
        return None
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    sid = d.get("sheet_id")
    return str(sid).strip() if sid else None


def entity_ports(ent):
    """Return set of valid port IDs on a P&ID entity."""
    if not isinstance(ent, dict):
        return set()
    kind = ent.get("kind")
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    ports = set()
    if kind == "equipment":
        for nz in d.get("nozzles") or []:
            if isinstance(nz, dict) and nz.get("port_id"):
                ports.add(str(nz["port_id"]))
    for pt in d.get("ports") or []:
        if isinstance(pt, dict) and pt.get("port_id"):
            ports.add(str(pt["port_id"]))
        elif isinstance(pt, str) and pt.strip():
            ports.add(pt.strip())
    if not ports and kind in DEFAULT_PORTS_BY_KIND:
        ports.update(DEFAULT_PORTS_BY_KIND[kind])
    return ports


def get_sheet_objects(st, sheet_id):
    """Return sorted dict of {entity_id: entity} for all P&ID entities assigned to sheet_id."""
    ents = st.get("entities") or {}
    out = {}
    for eid in sorted(ents.keys()):
        ent = ents[eid]
        if ent.get("kind") not in PID_SHEET_OBJECT_KINDS:
            continue
        if entity_sheet_id(ent) == sheet_id:
            out[eid] = ent
    return out


def resolve_line_spec(st, line_ent):
    """Dereference a process_line's line_spec_ref to (spec_id, spec_data) without duplicating facts."""
    d = (line_ent.get("data") or {}) if isinstance(line_ent, dict) else {}
    ref = d.get("line_spec_ref")
    if is_fact_ref(ref):
        spec_id = ref["$fact_ref"].get("entity")
    elif isinstance(ref, str) and ref.strip():
        spec_id = ref.strip()
    else:
        return None, {}
    spec_ent = (st.get("entities") or {}).get(spec_id)
    if not spec_ent or spec_ent.get("kind") != "line_spec":
        return spec_id, {}
    return spec_id, copy.deepcopy(spec_ent.get("data") or {})


def _validate_port_ref(ents, obj_id, port_id, ctx_label):
    if not obj_id or obj_id not in ents:
        raise SotError(f"[INV-05.dangling_port] {ctx_label}: unknown target object '{obj_id}'")
    ent = ents[obj_id]
    if ent.get("kind") not in PID_ENTITY_KINDS:
        raise SotError(
            f"[INV-05.invalid_endpoint] {ctx_label}: object '{obj_id}' has kind '{ent.get('kind')}', "
            f"expected a P&ID connectivity kind"
        )
    if port_id is not None:
        ports = entity_ports(ent)
        if str(port_id) not in ports:
            raise SotError(
                f"[INV-05.dangling_port] {ctx_label}: port '{port_id}' does not exist on '{obj_id}' "
                f"(available ports: {sorted(ports)})"
            )
    return ent


def _check_entity_graph_integrity(ents, eid, ent):
    """Validate a single P&ID entity's internal port and reference integrity against ents."""
    kind = ent.get("kind")
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}

    if kind == "equipment":
        seen_ports = set()
        for nz in d.get("nozzles") or []:
            if not isinstance(nz, dict) or not nz.get("port_id"):
                raise SotError(f"[INV-05.invalid_nozzle] equipment '{eid}' nozzle must be a dict with 'port_id'")
            pid = str(nz["port_id"])
            if pid in seen_ports:
                raise SotError(f"[INV-05.duplicate_port] equipment '{eid}' has duplicate nozzle port_id '{pid}'")
            seen_ports.add(pid)

    elif kind == "process_line":
        fo, fp = d.get("from_object"), d.get("from_port")
        to, tp = d.get("to_object"), d.get("to_port")
        if fo or fp:
            fe = _validate_port_ref(ents, fo, fp, f"process_line '{eid}' from_port")
            if fe.get("kind") not in ("equipment", "valve", "process_line"):
                raise SotError(
                    f"[INV-05.invalid_connection_type] process_line '{eid}' cannot originate from "
                    f"'{fo}' (kind '{fe.get('kind')}')"
                )
        if to or tp:
            te = _validate_port_ref(ents, to, tp, f"process_line '{eid}' to_port")
            if te.get("kind") not in ("equipment", "valve", "process_line"):
                raise SotError(
                    f"[INV-05.invalid_connection_type] process_line '{eid}' cannot terminate at "
                    f"'{to}' (kind '{te.get('kind')}')"
                )
        spec_ref = d.get("line_spec_ref")
        if spec_ref is not None:
            sid = spec_ref["$fact_ref"].get("entity") if is_fact_ref(spec_ref) else str(spec_ref)
            se = ents.get(sid)
            if not se or se.get("kind") != "line_spec":
                raise SotError(
                    f"[INV-05.dangling_line_spec] process_line '{eid}' references unknown line_spec '{sid}'"
                )
        for comp_id in d.get("inline_components") or []:
            ce = ents.get(comp_id)
            if not ce or ce.get("kind") not in ("valve", "equipment", "instrument"):
                raise SotError(
                    f"[INV-05.dangling_component] process_line '{eid}' inline_component '{comp_id}' "
                    f"does not exist or is not an inline component"
                )

    elif kind == "valve":
        lref = d.get("line_ref")
        if lref:
            le = ents.get(lref)
            if not le or le.get("kind") != "process_line":
                raise SotError(f"[INV-05.dangling_line_ref] valve '{eid}' references unknown process_line '{lref}'")

    elif kind == "instrument":
        ct = d.get("connected_to")
        if isinstance(ct, dict) and ct.get("object_id"):
            ce = _validate_port_ref(
                ents, ct.get("object_id"), ct.get("port_id"), f"instrument '{eid}' connected_to"
            )
            if ce.get("kind") not in ("process_line", "equipment", "valve"):
                raise SotError(
                    f"[INV-05.invalid_connection_type] instrument '{eid}' cannot tap onto "
                    f"'{ct.get('object_id')}' (kind '{ce.get('kind')}')"
                )
        elif isinstance(ct, str) and ct.strip():
            ce = _validate_port_ref(ents, ct.strip(), None, f"instrument '{eid}' connected_to")
            if ce.get("kind") not in ("process_line", "equipment", "valve"):
                raise SotError(
                    f"[INV-05.invalid_connection_type] instrument '{eid}' cannot tap onto "
                    f"'{ct}' (kind '{ce.get('kind')}')"
                )
        lref = d.get("loop_ref")
        if lref:
            le = ents.get(lref)
            if not le or le.get("kind") != "control_loop":
                raise SotError(f"[INV-05.dangling_loop_ref] instrument '{eid}' references unknown control_loop '{lref}'")

    elif kind == "control_loop":
        for s_id in d.get("sensors") or []:
            se = ents.get(s_id)
            if not se or se.get("kind") != "instrument":
                raise SotError(
                    f"[INV-05.invalid_connection_type] control_loop '{eid}' sensor '{s_id}' must be an existing instrument"
                )
        ctrl_id = d.get("controller")
        if ctrl_id:
            ce = ents.get(ctrl_id)
            if not ce or ce.get("kind") != "instrument":
                raise SotError(
                    f"[INV-05.invalid_connection_type] control_loop '{eid}' controller '{ctrl_id}' must be an existing instrument"
                )
        for fe_id in d.get("final_elements") or []:
            fe = ents.get(fe_id)
            if not fe or fe.get("kind") not in ("valve", "equipment"):
                raise SotError(
                    f"[INV-05.invalid_connection_type] control_loop '{eid}' final_element '{fe_id}' "
                    f"must be an existing valve or equipment"
                )


def _check_connection_payload(ents, conn_id, payload):
    ctype = str(payload.get("connection_type") or "").strip().lower()
    if ctype not in CONNECTION_TYPES:
        raise SotError(
            f"[INV-05.invalid_connection_type] connection '{conn_id}' has unsupported connection_type "
            f"'{ctype}' (expected one of {sorted(CONNECTION_TYPES)})"
        )
    fo = payload.get("from_object")
    fp = payload.get("from_port")
    to = payload.get("to_object")
    tp = payload.get("to_port")
    fe = _validate_port_ref(ents, fo, fp, f"connection '{conn_id}' from")
    te = _validate_port_ref(ents, to, tp, f"connection '{conn_id}' to")
    allowed_from, allowed_to = _CONN_KIND_RULES[ctype]
    if fe.get("kind") not in allowed_from or te.get("kind") not in allowed_to:
        raise SotError(
            f"[INV-05.invalid_connection_type] connection '{conn_id}' of type '{ctype}' cannot link "
            f"'{fo}' ({fe.get('kind')}) -> '{to}' ({te.get('kind')})"
        )
    line_id = payload.get("line_id")
    if line_id:
        le = ents.get(line_id)
        if not le or le.get("kind") != "process_line":
            raise SotError(
                f"[INV-05.dangling_port] connection '{conn_id}' references unknown process_line '{line_id}'"
            )


def _check_unique_tags(ents):
    """Reject duplicate tags across all active P&ID entities."""
    seen = {}
    for eid in sorted(ents.keys()):
        ent = ents[eid]
        if ent.get("kind") not in PID_ENTITY_KINDS:
            continue
        if (ent.get("data") or {}).get("deleted"):
            continue
        tag = entity_tag(ent)
        if not tag:
            continue
        norm = tag.strip().upper()
        if norm in seen:
            raise SotError(
                f"[INV-05.duplicate_tag] duplicate P&ID tag '{tag}' on '{eid}' (already owned by '{seen[norm]}')"
            )
        seen[norm] = eid


def check_pid_graph_events(base_st, sealed_list, mdoc=None):
    """Pre-commit gate check for P&ID graph integrity, unique tags, layout events, and milestone labels."""
    sim_ents = copy.deepcopy(base_st.get("entities") or {})
    sim_conns = copy.deepcopy(base_st.get("v3_connections") or {})
    sim_milestones = copy.deepcopy(base_st.get("v3_milestones") or {})
    touched_pid = False

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

        if t == "entity.created":
            kind = p.get("kind")
            sim_ents[sid] = {
                "id": sid,
                "kind": kind,
                "title": p.get("title") or sid,
                "data": copy.deepcopy(p.get("data") or {}),
            }
            if kind in PID_ENTITY_KINDS:
                touched_pid = True
                _check_entity_graph_integrity(sim_ents, sid, sim_ents[sid])

        elif t == "entity.revised" and sid in sim_ents:
            ent = sim_ents[sid]
            if isinstance(p.get("data"), dict):
                ent.setdefault("data", {}).update(copy.deepcopy(p["data"]))
            for k in p.get("unset") or []:
                ent.setdefault("data", {}).pop(k, None)
            if p.get("title") is not None:
                ent["title"] = p["title"]
            if ent.get("kind") in PID_ENTITY_KINDS:
                touched_pid = True
                _check_entity_graph_integrity(sim_ents, sid, ent)

        elif t == "connectivity.linked":
            conn_id = str(p.get("conn_id") or sid or "").strip()
            if not conn_id:
                raise SotError("[INV-05.invalid_connection] connectivity.linked requires conn_id")
            _check_connection_payload(sim_ents, conn_id, p)
            sim_conns[conn_id] = copy.deepcopy(p)

        elif t == "connectivity.unlinked":
            conn_id = str(p.get("conn_id") or sid or "").strip()
            if conn_id not in sim_conns:
                raise SotError(f"[INV-05.unknown_connection] connectivity.unlinked targets unknown connection '{conn_id}'")
            sim_conns.pop(conn_id, None)

        elif t == "layout.updated":
            sheet_id = str(p.get("sheet_id") or "").strip()
            if not sheet_id:
                raise SotError("[INV-05.invalid_layout] layout.updated requires non-empty payload.sheet_id")
            objs = p.get("objects")
            if objs is not None:
                if not isinstance(objs, dict):
                    raise SotError("[INV-05.invalid_layout] layout.updated payload.objects must be a dict keyed by object ID")
                for oid in objs:
                    if oid not in sim_ents:
                        raise SotError(
                            f"[INV-05.dangling_layout_object] layout.updated on '{sheet_id}' references unknown object '{oid}'"
                        )
            routes = p.get("routes")
            if routes is not None:
                if not isinstance(routes, dict):
                    raise SotError("[INV-05.invalid_layout] layout.updated payload.routes must be a dict keyed by line ID")
                for lid in routes:
                    if lid not in sim_ents:
                        raise SotError(
                            f"[INV-05.dangling_layout_route] layout.updated on '{sheet_id}' references unknown route '{lid}'"
                        )

        elif t == "milestone.labeled":
            label = str(p.get("label") or "").strip()
            if not label:
                raise SotError("[INV-03.invalid_milestone] milestone.labeled requires non-empty payload.label")
            if label in sim_milestones:
                raise SotError(f"[INV-03.duplicate_milestone_label] milestone label '{label}' already exists")
            bl_id = p.get("baseline_id")
            if bl_id and bl_id not in (base_st.get("baselines") or {}):
                raise SotError(f"[INV-03.unknown_baseline] milestone.labeled references unknown baseline '{bl_id}'")
            sim_milestones[label] = {"label": label}

    if touched_pid:
        _check_unique_tags(sim_ents)


def validate_pid_graph(st, mdoc=None):
    """Store-level validation hook for P&ID connectivity graph and layout completeness. Returns (errors, warnings)."""
    errors = []
    warnings = []
    ents = st.get("entities") or {}
    try:
        _check_unique_tags(ents)
    except SotError as exc:
        errors.append(str(exc))

    for eid in sorted(ents.keys()):
        ent = ents[eid]
        if ent.get("kind") in PID_ENTITY_KINDS:
            try:
                _check_entity_graph_integrity(ents, eid, ent)
            except SotError as exc:
                errors.append(str(exc))

    for cid, conn in sorted((st.get("v3_connections") or {}).items()):
        try:
            _check_connection_payload(ents, cid, conn)
        except SotError as exc:
            errors.append(str(exc))

    # INV-05: flag unplaced objects on any sheet that already has persisted layout hints
    layouts = st.get("v3_layout_hints") or {}
    for sheet_id, lay in sorted(layouts.items()):
        sheet_objs = get_sheet_objects(st, sheet_id)
        placed_objs = lay.get("objects") or {}
        placed_routes = lay.get("routes") or {}
        for oid, ent in sorted(sheet_objs.items()):
            kind = ent.get("kind")
            if kind == "process_line":
                if oid not in placed_routes:
                    warnings.append(
                        f"[INV-05.unplaced_object] process_line '{oid}' on sheet '{sheet_id}' has no persisted layout route"
                    )
            elif kind != "control_loop":
                if oid not in placed_objs:
                    warnings.append(
                        f"[INV-05.unplaced_object] {kind} '{oid}' on sheet '{sheet_id}' has no persisted layout position"
                    )
    return errors, warnings
