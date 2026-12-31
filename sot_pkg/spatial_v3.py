"""Phase 5 Slice 1: Spatial commit-gate validators, replay fold, and feature-scoped versioning (stdlib only)."""
import copy
import hashlib
import json

from .core import SotError
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .pid_graph import entity_ports, is_pid_deleted
from .spatial_math import (
    SUPPORTED_PRIMITIVE_TYPES,
    collect_frames,
    parse_rotation,
    resolve_frame_transform,
    to_metres,
    v_norm,
    v_sub,
    v_unit,
    vec3_raw,
    vec3_to_metres,
)
from .v3_registry import is_v3_store

SPATIAL_ENTITY_KINDS = ("coord_frame", "pipe_route", "reserved_zone")

SPATIAL_EVENT_TYPES = (
    "spatial.frame_defined",
    "spatial.gravity_set",
    "spatial.equipment_placed",
    "spatial.nozzle_placed",
    "spatial.route_defined",
    "spatial.route_confirmed",
    "spatial.zone_defined",
    "spatial.check_recorded",
    "spatial.migrated",
)

RESERVED_ZONE_TYPES = frozenset({"maintenance", "lifting", "access", "hazardous_area"})
CHECK_TYPES = frozenset({"route_connection", "clash", "clearance", "slope", "all"})
CHECK_STATUSES = frozenset({"pass", "fail", "unknown", "not_applicable"})

FORBIDDEN_WORLD_KEYS = frozenset({
    "world_origin",
    "world_position",
    "world_coords",
    "world_coordinates",
    "world_geometry",
    "world_aabb",
    "world_bbox",
    "world_direction",
    "world_segments",
})

CONNECTIVITY_MUTATION_KEYS = frozenset({"connections", "connectivity", "linked_ports", "add_connection", "remove_connection"})


def _reject_forbidden_keys(obj, ctx=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_WORLD_KEYS:
                raise SotError(
                    f"[INV-19.world_coords_stored] {ctx}: derived world field '{k}' must never be stored"
                )
            if k in CONNECTIVITY_MUTATION_KEYS:
                raise SotError(
                    f"[INV-20.connectivity_mutation_forbidden] {ctx}: spatial writes cannot modify connectivity ('{k}')"
                )
            _reject_forbidden_keys(v, ctx)
    elif isinstance(obj, list):
        for item in obj:
            _reject_forbidden_keys(item, ctx)


def _pos_metres(val, unit, label):
    m = to_metres(val, unit, label)
    if m <= 0.0:
        raise SotError(f"[INV-19.invalid_dimension] {label} must be > 0 (got {val} {unit})")
    return m


def _nonneg_metres(val, unit, label):
    m = to_metres(val, unit, label)
    if m < 0.0:
        raise SotError(f"[INV-19.invalid_dimension] {label} must be >= 0 (got {val} {unit})")
    return m


def normalize_shape(shape, unit, idx=0):
    if not isinstance(shape, dict):
        raise SotError(f"[INV-20.invalid_shape] shape[{idx}] must be an object")
    _reject_forbidden_keys(shape, f"shape[{idx}]")
    stype = shape.get("type")
    if stype not in SUPPORTED_PRIMITIVE_TYPES:
        raise SotError(
            f"[INV-20.invalid_shape] shape[{idx}] has unsupported primitive type '{stype}' "
            f"(expected one of {', '.join(sorted(SUPPORTED_PRIMITIVE_TYPES))})"
        )
    sid = str(shape.get("id") or f"shape_{idx}").strip()
    offset = vec3_to_metres(shape.get("offset", [0.0, 0.0, 0.0]), unit, f"shape[{idx}].offset")
    out = {"id": sid, "type": stype, "offset_m": offset}
    if stype == "sphere":
        out["radius_m"] = _pos_metres(shape.get("radius"), unit, f"shape[{idx}].radius")
    elif stype == "box":
        sz = shape.get("size")
        if not isinstance(sz, (list, tuple)) or len(sz) != 3:
            raise SotError(f"[INV-19.invalid_dimension] shape[{idx}].size must be [dx, dy, dz]")
        out["size_m"] = [_pos_metres(c, unit, f"shape[{idx}].size[{j}]") for j, c in enumerate(sz)]
    elif stype == "cylinder":
        ax = str(shape.get("axis", "z")).lower()
        if ax not in ("x", "y", "z"):
            raise SotError(f"[INV-20.invalid_shape] shape[{idx}].axis must be 'x', 'y', or 'z'")
        out["axis"] = ax
        out["radius_m"] = _pos_metres(shape.get("radius"), unit, f"shape[{idx}].radius")
        out["height_m"] = _pos_metres(shape.get("height"), unit, f"shape[{idx}].height")
    elif stype == "cone":
        ax = str(shape.get("axis", "z")).lower()
        if ax not in ("x", "y", "z"):
            raise SotError(f"[INV-20.invalid_shape] shape[{idx}].axis must be 'x', 'y', or 'z'")
        out["axis"] = ax
        rb = _nonneg_metres(shape.get("bottom_radius"), unit, f"shape[{idx}].bottom_radius")
        rt = _nonneg_metres(shape.get("top_radius"), unit, f"shape[{idx}].top_radius")
        if rb <= 0.0 and rt <= 0.0:
            raise SotError(f"[INV-19.invalid_dimension] shape[{idx}] cone must have at least one positive radius")
        out["bottom_radius_m"] = rb
        out["top_radius_m"] = rt
        out["height_m"] = _pos_metres(shape.get("height"), unit, f"shape[{idx}].height")
    return out


def normalize_shapes(shapes, unit):
    if not isinstance(shapes, list) or not shapes:
        raise SotError("[INV-20.invalid_shape] shapes must be a non-empty list of primitives")
    return [normalize_shape(s, unit, i) for i, s in enumerate(shapes)]


def normalize_segments(segments, unit):
    if not isinstance(segments, list) or not segments:
        raise SotError("[INV-20.invalid_route] pipe route requires at least one segment")
    seen_ids = set()
    out = []
    for i, seg in enumerate(segments):
        if not isinstance(seg, dict):
            raise SotError(f"[INV-20.invalid_route] segment[{i}] must be an object")
        _reject_forbidden_keys(seg, f"segment[{i}]")
        seg_id = str(seg.get("segment_id") or "").strip()
        if not seg_id:
            raise SotError(f"[INV-20.invalid_route] segment[{i}] requires a non-empty stable segment_id")
        if seg_id in seen_ids:
            raise SotError(f"[INV-20.invalid_route] duplicate segment_id '{seg_id}'")
        seen_ids.add(seg_id)
        kind = str(seg.get("kind") or "").strip().lower()
        if kind not in ("straight", "arc"):
            raise SotError(f"[INV-20.invalid_route] segment '{seg_id}' kind must be 'straight' or 'arc'")
        start = vec3_to_metres(seg.get("start"), unit, f"segment '{seg_id}'.start")
        end = vec3_to_metres(seg.get("end"), unit, f"segment '{seg_id}'.end")
        if v_norm(v_sub(end, start)) < 1e-6:
            raise SotError(f"[INV-20.invalid_route] segment '{seg_id}' has zero length")
        if out:
            gap = v_norm(v_sub(start, out[-1]["end_m"]))
            if gap > 1e-3:
                raise SotError(
                    f"[INV-20.invalid_route] segment '{seg_id}' start is not contiguous with previous segment end (gap={gap:.4f}m)"
                )
        rec = {"segment_id": seg_id, "kind": kind, "start_m": start, "end_m": end, "review_status": "ok"}
        if kind == "arc":
            center = vec3_to_metres(seg.get("center"), unit, f"segment '{seg_id}'.center")
            normal = v_unit(vec3_raw(seg.get("normal"), f"segment '{seg_id}'.normal"), f"segment '{seg_id}'.normal")
            radius = _pos_metres(seg.get("radius"), unit, f"segment '{seg_id}'.radius")
            r0 = v_norm(v_sub(start, center))
            r1 = v_norm(v_sub(end, center))
            if abs(r0 - radius) > 2e-3 or abs(r1 - radius) > 2e-3:
                raise SotError(
                    f"[INV-20.invalid_route] arc segment '{seg_id}' start/end distances ({r0:.4f}m, {r1:.4f}m) do not match radius {radius:.4f}m"
                )
            rec["center_m"] = center
            rec["normal"] = normal
            rec["radius_m"] = radius
        out.append(rec)
    return out


def _validate_port_endpoint(ents, ep, label):
    if not isinstance(ep, dict):
        raise SotError(f"[INV-20.unknown_port] {label} must be {{entity_id, port_id}}")
    eid = str(ep.get("entity_id") or "").strip()
    pid = str(ep.get("port_id") or "").strip()
    if not eid or eid not in ents:
        raise SotError(f"[INV-20.unknown_entity] {label} references unknown entity '{eid}'")
    ent = ents[eid]
    if is_pid_deleted(ent):
        raise SotError(f"[INV-20.unknown_entity] {label} references deleted entity '{eid}'")
    ports = entity_ports(ent)
    if not pid or pid not in ports:
        raise SotError(
            f"[INV-20.unknown_port] {label} port '{pid}' is not declared on '{eid}' (valid: {sorted(ports)})"
        )
    return {"entity_id": eid, "port_id": pid}


def _check_frame_payload(frames, fid, p):
    _reject_forbidden_keys(p, f"frame '{fid}'")
    if "unit" not in p:
        raise SotError(f"[INV-19.invalid_frame] frame '{fid}' must declare 'unit'")
    parent = p.get("parent_frame")
    if parent is not None:
        parent = str(parent).strip() or None
    if parent is None:
        other_roots = [k for k, fd in frames.items() if k != fid and fd.get("parent_frame") is None]
        if other_roots:
            raise SotError(
                f"[INV-19.invalid_frame] project already has root frame '{other_roots[0]}'; "
                f"frame '{fid}' must specify parent_frame"
            )
    else:
        if parent == fid:
            raise SotError(f"[INV-19.frame_cycle] frame '{fid}' cannot be its own parent")
        if parent not in frames:
            raise SotError(f"[INV-19.invalid_frame] frame '{fid}' references unknown parent_frame '{parent}'")
    t_m = vec3_to_metres(p.get("translation", [0.0, 0.0, 0.0]), p["unit"], f"frame '{fid}'.translation")
    R = parse_rotation(p.get("rotation"))
    sim_frames = dict(frames)
    sim_frames[fid] = {"parent_frame": parent, "translation_m": t_m, "rotation_matrix": R}
    # Verify no cycle anywhere in the frame tree after this update
    for check_fid in sim_frames:
        resolve_frame_transform(sim_frames, check_fid)
    return {"parent_frame": parent, "translation_m": t_m, "rotation_matrix": R, "input_unit": p["unit"]}


def _check_equipment_payload(frames, ents, eid, p):
    _reject_forbidden_keys(p, f"equipment '{eid}'")
    ent = ents.get(eid)
    if not ent or is_pid_deleted(ent):
        raise SotError(f"[INV-20.unknown_entity] unknown or deleted equipment '{eid}'")
    if ent.get("kind") != "equipment":
        raise SotError(f"[INV-20.invalid_target_kind] spatial.equipment_placed requires kind 'equipment', got '{ent.get('kind')}'")
    fid = str(p.get("frame_id") or "").strip()
    resolve_frame_transform(frames, fid)
    if "unit" not in p:
        raise SotError(f"[INV-19.invalid_frame] equipment '{eid}' placement must declare 'unit'")
    stage = str(p.get("stage") or "design").strip().lower()
    if stage not in ("design", "as_built"):
        raise SotError(f"[INV-20.as_built_overwrite_forbidden] stage must be 'design' or 'as_built', got '{stage}'")
    origin_m = vec3_to_metres(p.get("origin"), p["unit"], f"equipment '{eid}'.origin")
    R = parse_rotation(p.get("rotation"))
    shapes = normalize_shapes(p.get("shapes"), p["unit"])
    return {
        "frame_id": fid, "origin_m": origin_m, "rotation_matrix": R,
        "shapes": shapes, "input_unit": p["unit"], "stage": stage, "review_status": "ok",
    }


def _check_nozzle_payload(ents, eid, p):
    _reject_forbidden_keys(p, f"nozzle on '{eid}'")
    ent = ents.get(eid)
    if not ent or is_pid_deleted(ent):
        raise SotError(f"[INV-20.unknown_entity] unknown or deleted entity '{eid}'")
    pid = str(p.get("port_id") or "").strip()
    ports = entity_ports(ent)
    if not pid or pid not in ports:
        raise SotError(f"[INV-20.unknown_port] port '{pid}' is not declared on '{eid}' (valid: {sorted(ports)})")
    if "unit" not in p:
        raise SotError(f"[INV-19.invalid_frame] nozzle '{eid}.{pid}' must declare 'unit'")
    pos_m = vec3_to_metres(p.get("position"), p["unit"], f"nozzle '{eid}.{pid}'.position")
    d = v_unit(vec3_raw(p.get("direction"), f"nozzle '{eid}.{pid}'.direction"), f"nozzle '{eid}.{pid}'.direction")
    return {"port_id": pid, "position_m": pos_m, "direction": d, "input_unit": p["unit"]}


def _check_route_payload(frames, ents, rid, p, conns=None):
    from .spatial_migrate import line_connected_ports
    _reject_forbidden_keys(p, f"pipe_route '{rid}'")
    line_id = str(p.get("line_id") or "").strip()
    line_ent = ents.get(line_id)
    if not line_ent or is_pid_deleted(line_ent):
        raise SotError(f"[INV-20.unknown_entity] pipe_route '{rid}' references unknown process_line '{line_id}'")
    if line_ent.get("kind") != "process_line":
        raise SotError(f"[INV-20.invalid_target_kind] pipe_route '{rid}' line_id '{line_id}' must be 'process_line', got '{line_ent.get('kind')}'")
    fid = str(p.get("frame_id") or "").strip()
    resolve_frame_transform(frames, fid)
    if "unit" not in p:
        raise SotError(f"[INV-19.invalid_frame] pipe_route '{rid}' must declare 'unit'")
    sp = _validate_port_endpoint(ents, p.get("start_port"), f"pipe_route '{rid}'.start_port")
    ep = _validate_port_endpoint(ents, p.get("end_port"), f"pipe_route '{rid}'.end_port")
    conn_ports = line_connected_ports(conns, line_id)
    if (sp["entity_id"], sp["port_id"]) not in conn_ports or (ep["entity_id"], ep["port_id"]) not in conn_ports:
        raise SotError(f"[INV-20.route_endpoint_not_connected] pipe_route '{rid}' ports ({sp['entity_id']}:{sp['port_id']}, {ep['entity_id']}:{ep['port_id']}) are not connected to '{line_id}'")
    segs = normalize_segments(p.get("segments"), p["unit"])
    return {
        "line_id": line_id, "frame_id": fid, "start_port": sp, "end_port": ep,
        "segments": segs, "input_unit": p["unit"],
    }


def _check_zone_payload(frames, ents, zid, p):
    _reject_forbidden_keys(p, f"reserved_zone '{zid}'")
    zt = str(p.get("zone_type") or "").strip().lower()
    if zt not in RESERVED_ZONE_TYPES:
        raise SotError(
            f"[INV-21.invalid_reserved_zone] zone '{zid}' zone_type must be one of {sorted(RESERVED_ZONE_TYPES)}"
        )
    fid = str(p.get("frame_id") or "").strip()
    resolve_frame_transform(frames, fid)
    if "unit" not in p:
        raise SotError(f"[INV-19.invalid_frame] reserved_zone '{zid}' must declare 'unit'")
    owner = p.get("owner_entity_id")
    if owner is not None:
        owner = str(owner).strip() or None
        if owner and owner not in ents:
            raise SotError(f"[INV-20.unknown_entity] reserved_zone '{zid}' unknown owner_entity_id '{owner}'")
    origin_m = vec3_to_metres(p.get("origin"), p["unit"], f"reserved_zone '{zid}'.origin")
    R = parse_rotation(p.get("rotation"))
    shapes = normalize_shapes(p.get("shapes"), p["unit"])
    return {
        "zone_type": zt, "frame_id": fid, "origin_m": origin_m, "rotation_matrix": R,
        "shapes": shapes, "input_unit": p["unit"], "owner_entity_id": owner,
    }


def check_spatial_events(base_st, sealed_list, mdoc=None):
    """Commit-gate enforcement of Phase 5 spatial invariants across ALL write paths."""
    if not is_v3_store(base_st, mdoc):
        return
    sim = copy.deepcopy(base_st)
    sim.setdefault("entities", {})
    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        ents = sim["entities"]
        frames = collect_frames(sim)

        if t == "spatial.frame_defined":
            _check_frame_payload(frames, sid, p)
            apply_spatial_event(sim, ev)
        elif t == "spatial.gravity_set":
            _reject_forbidden_keys(p, "spatial.gravity_set")
            vec3_raw(p.get("vector"), "gravity vector")
            apply_spatial_event(sim, ev)
        elif t == "spatial.equipment_placed":
            _check_equipment_payload(frames, ents, sid, p)
            apply_spatial_event(sim, ev)
        elif t == "spatial.nozzle_placed":
            _check_nozzle_payload(ents, sid, p)
            apply_spatial_event(sim, ev)
        elif t in ("connectivity.linked", "connectivity.unlinked"):
            from .v3_registry import apply_v3_event; apply_v3_event(sim, ev)
        elif t == "spatial.route_defined":
            _check_route_payload(frames, ents, sid, p, sim.get("v3_connections"))
            apply_spatial_event(sim, ev)
        elif t == "spatial.route_confirmed":
            ent = ents.get(sid)
            if not ent or ent.get("kind") != "pipe_route":
                raise SotError(f"[INV-20.unknown_entity] spatial.route_confirmed targets unknown pipe_route '{sid}'")
            seg_ids = p.get("segment_ids")
            if seg_ids is not None:
                valid = {s["segment_id"] for s in (ent.get("data") or {}).get("segments") or []}
                for x in seg_ids:
                    if x not in valid:
                        raise SotError(f"[INV-20.invalid_route] unknown segment_id '{x}' on pipe_route '{sid}'")
            apply_spatial_event(sim, ev)
        elif t == "spatial.zone_defined":
            _check_zone_payload(frames, ents, sid, p)
            apply_spatial_event(sim, ev)
        elif t == "spatial.check_recorded":
            ct = str(p.get("check_type") or "").strip().lower()
            if ct not in CHECK_TYPES:
                raise SotError(f"[INV-21.invalid_check_record] invalid check_type '{ct}'")
            results = p.get("results")
            if not isinstance(results, list):
                raise SotError("[INV-21.invalid_check_record] results must be a list")
            for idx, r in enumerate(results):
                if not isinstance(r, dict) or r.get("status") not in CHECK_STATUSES:
                    raise SotError(f"[INV-21.invalid_check_record] results[{idx}] has invalid status")
            if not isinstance(p.get("feature_versions"), dict) or not isinstance(p.get("frame_versions"), dict):
                raise SotError("[INV-21.invalid_check_record] feature_versions and frame_versions dicts are required")
            if not str(p.get("policy_version") or "").strip():
                raise SotError("[INV-21.invalid_check_record] policy_version is required")
            apply_spatial_event(sim, ev)
        elif t == "spatial.migrated":
            if sid not in ents:
                raise SotError(f"[INV-20.unknown_entity] spatial.migrated targets unknown entity '{sid}'")
            outcome = str(p.get("outcome") or "").strip()
            if outcome not in ("converted", "import_debt"):
                raise SotError(f"[INV-22.ambiguous_migration] outcome must be 'converted' or 'import_debt'")
            if outcome == "import_debt":
                did = str(p.get("debt_id") or "").strip()
                if not did or did not in ents:
                    raise SotError(f"[INV-22.ambiguous_migration] import_debt outcome requires existing debt_id '{did}'")
            apply_spatial_event(sim, ev)
        elif t in ("entity.created", "entity.revised"):
            kind = p.get("kind") if t == "entity.created" else (ents.get(sid) or {}).get("kind")
            data = p.get("data") if isinstance(p.get("data"), dict) else {}
            _reject_forbidden_keys(data, f"{t} '{sid}'")
            if kind == "coord_frame":
                _check_frame_payload(frames, sid, data)
            elif kind == "pipe_route":
                _check_route_payload(frames, ents, sid, data, sim.get("v3_connections"))
            elif kind == "reserved_zone":
                _check_zone_payload(frames, ents, sid, data)
            elif "spatial" in data and isinstance(data["spatial"], dict):
                sp = data["spatial"]
                if str(sp.get("stage") or "design").lower() == "as_built":
                    raise SotError("[INV-20.as_built_overwrite_forbidden] as_built geometry cannot overwrite design data.spatial")
                if kind == "equipment":
                    _check_equipment_payload(frames, ents, sid, sp)
            elif "nozzle_geometry" in data and isinstance(data["nozzle_geometry"], dict):
                for pid, npay in data["nozzle_geometry"].items():
                    if isinstance(npay, dict):
                        _check_nozzle_payload(ents, sid, {**npay, "port_id": npay.get("port_id") or pid})
            # Update sim for subsequent events in same batch
            if t == "entity.created":
                ents[sid] = {"id": sid, "kind": kind, "data": copy.deepcopy(data), "history": []}
            elif sid in ents:
                ents[sid].setdefault("data", {}).update(copy.deepcopy(data))
        elif t == "cad.geometry_updated":
            geom = p.get("geometry") if isinstance(p.get("geometry"), dict) else {}
            _reject_forbidden_keys(geom, f"cad.geometry_updated '{sid}'")
            if any(k in geom for k in ("frame_id", "shapes", "rotation", "segments")):
                if "rotation" in geom:
                    parse_rotation(geom["rotation"])
                if "frame_id" in geom:
                    resolve_frame_transform(frames, str(geom["frame_id"]))
                if "shapes" in geom:
                    if "unit" not in geom:
                        raise SotError("[INV-19.invalid_frame] cad.geometry_updated with shapes must declare 'unit'")
                    normalize_shapes(geom["shapes"], geom["unit"])
                if "segments" in geom:
                    if "unit" not in geom:
                        raise SotError("[INV-19.invalid_frame] cad.geometry_updated with segments must declare 'unit'")
                    normalize_segments(geom["segments"], geom["unit"])
        elif t == "import_debt.opened":
            ents[sid] = {"id": sid, "kind": "import_debt", "data": copy.deepcopy(p), "history": []}


def _flag_attached_routes(st, equipment_id, ev_id):
    """Field-scope review_status='needs_review' on every segment of routes attached to equipment_id."""
    flagged = []
    for rid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "pipe_route":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        sp = d.get("start_port") or {}
        ep = d.get("end_port") or {}
        if sp.get("entity_id") == equipment_id or ep.get("entity_id") == equipment_id:
            for seg in d.get("segments") or []:
                seg["review_status"] = "needs_review"
                seg["review_reason"] = f"attached_equipment_moved:{equipment_id}"
                seg["review_trigger_event"] = ev_id
            flagged.append(rid)
    return flagged


def flag_equipment_spatial_on_replace(st, equipment_id, ev_id):
    """Flag equipment spatial facts as needs_review when asset.replaced runs."""
    ent = (st.get("entities") or {}).get(equipment_id)
    if not ent:
        return
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    if isinstance(d.get("spatial"), dict):
        d["spatial"]["review_status"] = "needs_review"
        d["spatial"]["review_reason"] = "asset_replaced"
        d["spatial"]["review_trigger_event"] = ev_id
    _flag_attached_routes(st, equipment_id, ev_id)


def apply_spatial_event(st, ev):
    """Fold Phase 5 spatial.* events into state in-place. Returns True if handled."""
    t = ev.get("type")
    if t not in SPATIAL_EVENT_TYPES:
        return False
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ents = st.setdefault("entities", {})
    sp_state = st.setdefault("v3_spatial", {})
    ev_id = ev.get("event_id")

    if t == "spatial.frame_defined":
        norm = _check_frame_payload(collect_frames(st), sid, p)
        if p.get("description"):
            norm["description"] = p["description"]
        if sid not in ents:
            ents[sid] = make_initial_entity(sid, "coord_frame", p.get("description") or sid, ev.get("status", "Preliminary"), norm, ev)
        else:
            ents[sid].setdefault("data", {}).update(norm)
            bump_entity_version(ents[sid], ev)
        return True

    if t == "spatial.gravity_set":
        vec = vec3_raw(p.get("vector"), "gravity vector")
        sp_state["gravity"] = {
            "vector_m_s2": vec,
            "magnitude": v_norm(vec),
            "event_id": ev_id,
        }
        return True

    if t == "spatial.equipment_placed":
        norm = _check_equipment_payload(collect_frames(st), ents, sid, p)
        ent = ents[sid]
        d = ent.setdefault("data", {})
        stage = norm.pop("stage")
        if stage == "as_built":
            d["spatial_as_built"] = norm
        else:
            moved = "spatial" in d and (
                d["spatial"].get("origin_m") != norm["origin_m"]
                or d["spatial"].get("frame_id") != norm["frame_id"]
                or d["spatial"].get("rotation_matrix") != norm["rotation_matrix"]
            )
            d["spatial"] = norm
            if moved:
                _flag_attached_routes(st, sid, ev_id)
        bump_entity_version(ent, ev)
        return True

    if t == "spatial.nozzle_placed":
        norm = _check_nozzle_payload(ents, sid, p)
        ent = ents[sid]
        d = ent.setdefault("data", {})
        ng = d.setdefault("nozzle_geometry", {})
        pid = norm["port_id"]
        moved = pid in ng and (ng[pid].get("position_m") != norm["position_m"] or ng[pid].get("direction") != norm["direction"])
        ng[pid] = norm
        if moved:
            _flag_attached_routes(st, sid, ev_id)
        bump_entity_version(ent, ev)
        return True

    if t == "spatial.route_defined":
        norm = _check_route_payload(collect_frames(st), ents, sid, p, st.get("v3_connections"))
        if sid not in ents:
            ents[sid] = make_initial_entity(sid, "pipe_route", p.get("title") or sid, ev.get("status", "Preliminary"), norm, ev)
        else:
            ents[sid].setdefault("data", {}).update(norm)
            bump_entity_version(ents[sid], ev)
        return True

    if t == "spatial.route_confirmed":
        ent = ents[sid]
        d = ent.setdefault("data", {})
        target_ids = set(p["segment_ids"]) if p.get("segment_ids") is not None else None
        for seg in d.get("segments") or []:
            if target_ids is None or seg["segment_id"] in target_ids:
                seg["review_status"] = "ok"
                seg.pop("review_reason", None)
                seg["confirmed_event_id"] = ev_id
        bump_entity_version(ent, ev)
        return True

    if t == "spatial.zone_defined":
        norm = _check_zone_payload(collect_frames(st), ents, sid, p)
        if sid not in ents:
            ents[sid] = make_initial_entity(sid, "reserved_zone", p.get("title") or sid, ev.get("status", "Preliminary"), norm, ev)
        else:
            ents[sid].setdefault("data", {}).update(norm)
            bump_entity_version(ents[sid], ev)
        return True

    if t == "spatial.check_recorded":
        rec = copy.deepcopy(p)
        rec["check_run_id"] = sid
        rec["event_id"] = ev_id
        rec["timestamp"] = ev.get("timestamp")
        sp_state.setdefault("checks", {})[sid] = rec
        return True

    if t == "spatial.migrated":
        rec = copy.deepcopy(p)
        rec["entity_id"] = sid
        rec["event_id"] = ev_id
        sp_state.setdefault("migrations", {})[sid] = rec
        return True

    return False


def _canon_hash(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def entity_spatial_hash(st, eid):
    """Hash ONLY the spatial-relevant fields of an entity so unrelated edits don't change it."""
    ent = (st.get("entities") or {}).get(eid)
    if not ent:
        return "missing"
    kind = ent.get("kind")
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    if kind == "coord_frame":
        sub = {
            "parent_frame": d.get("parent_frame"),
            "translation_m": d.get("translation_m"),
            "rotation_matrix": d.get("rotation_matrix"),
        }
    elif kind == "equipment":
        sub = {"spatial": d.get("spatial"), "nozzle_geometry": d.get("nozzle_geometry")}
    elif kind == "pipe_route":
        sub = {
            "line_id": d.get("line_id"),
            "frame_id": d.get("frame_id"),
            "start_port": d.get("start_port"),
            "end_port": d.get("end_port"),
            "segments": d.get("segments"),
        }
    elif kind == "reserved_zone":
        sub = {
            "zone_type": d.get("zone_type"),
            "frame_id": d.get("frame_id"),
            "origin_m": d.get("origin_m"),
            "rotation_matrix": d.get("rotation_matrix"),
            "shapes": d.get("shapes"),
            "owner_entity_id": d.get("owner_entity_id"),
        }
    elif kind in ("process_line", "line_spec"):
        sub = {
            k: d.get(k)
            for k in (
                "line_spec_ref", "od", "od_m", "outer_diameter", "nominal_size", "nps",
                "insulation_thickness", "insulation_m", "insulation", "min_slope", "slope_required",
            )
            if k in d
        }
    else:
        sub = {"spatial": d.get("spatial"), "cad_geometry": d.get("cad_geometry")}
    return _canon_hash(sub)


def spatial_policy_version(st):
    """Hash only spatial requirements and spatial policy flags."""
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    sp_pol = {k: v for k, v in pol.items() if "spatial" in k or "clash" in k or "clearance" in k or "slope" in k}
    reqs = {}
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "requirement":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if d.get("deleted") or d.get("status") in ("superseded", "deleted"):
            continue
        cat = str(d.get("spatial_check") or d.get("category") or "").lower()
        if cat in ("route_connection", "clash", "clearance", "slope", "spatial"):
            reqs[eid] = {
                "spatial_check": d.get("spatial_check"),
                "category": d.get("category"),
                "constraints": d.get("constraints"),
                "tolerance_m": d.get("tolerance_m"),
                "min_gap_m": d.get("min_gap_m"),
                "min_slope": d.get("min_slope"),
                "target": d.get("target"),
            }
    grav = ((st.get("v3_spatial") or {}).get("gravity") or {}).get("vector_m_s2")
    return _canon_hash({"policy": sp_pol, "reqs": reqs, "gravity": grav})


def compute_check_staleness(st, check_rec):
    """Return {stale: bool, changed_features: [...], changed_frames: [...], policy_changed: bool}."""
    changed_features = []
    for eid, old_h in sorted((check_rec.get("feature_versions") or {}).items()):
        if entity_spatial_hash(st, eid) != old_h:
            changed_features.append(eid)
    changed_frames = []
    for fid, old_h in sorted((check_rec.get("frame_versions") or {}).items()):
        if entity_spatial_hash(st, fid) != old_h:
            changed_frames.append(fid)
    pol_changed = spatial_policy_version(st) != check_rec.get("policy_version")
    return {
        "stale": bool(changed_features or changed_frames or pol_changed),
        "changed_features": changed_features,
        "changed_frames": changed_frames,
        "policy_changed": pol_changed,
    }


def validate_spatial_state(st, mdoc=None):
    """Store-wide Phase 5 spatial validation for sot.py validate."""
    errors, warnings = [], []
    if not is_v3_store(st, mdoc):
        return errors, warnings
    frames = collect_frames(st)
    roots = [fid for fid, fd in frames.items() if fd.get("parent_frame") is None]
    if len(roots) > 1:
        errors.append(f"[INV-19.invalid_frame] multiple root coordinate frames: {', '.join(sorted(roots))}")
    for fid in sorted(frames):
        try:
            resolve_frame_transform(frames, fid)
        except SotError as exc:
            errors.append(str(exc))
    for rid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") == "pipe_route":
            d = ent.get("data") or {}
            flagged = [s["segment_id"] for s in (d.get("segments") or []) if s.get("review_status") == "needs_review"]
            if flagged:
                warnings.append(
                    f"[INV-20.route_needs_review] pipe_route '{rid}' has segment(s) needing review: {', '.join(flagged)}"
                )
    return errors, warnings
