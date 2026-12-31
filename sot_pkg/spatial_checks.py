"""Phase 5 Slice 1: Deterministic spatial checks, handover clash gate, and opt-in migration (stdlib only)."""
import math

from .core import SotError
from .pid_graph import is_pid_deleted, resolve_line_spec
from .spatial_math import (
    aabb_overlap,
    capsule_world,
    collect_frames,
    compose_tf,
    discretize_arc_capsules,
    mat3_identity,
    primitives_intersect,
    resolve_frame_transform,
    shape_to_world,
    to_metres,
    transform_dir,
    transform_point,
    v_dot,
    v_norm,
    v_scale,
    v_sub,
)
from .quantities import build_unit_table
from .spatial_limits import qty_to_metres, resolve_spatial_limits, slope_to_ratio
from .spatial_v3 import entity_spatial_hash, spatial_policy_version


def _qty_to_m(val, unit_table=None):
    """Extract a length in metres from a number (assumed m) or {value, unit} quantity dict via units module."""
    return qty_to_metres(val, unit_table=unit_table)


def _pin_limit_reqs(st, limits, feat_vers):
    for req_id in limits.get("requirement_ids") or ():
        feat_vers[req_id] = entity_spatial_hash(st, req_id)


def _pair_matches_targets(tset, id_a, id_b):
    """AND semantics when >= 2 targets are given; single target matches against everything."""
    if not tset:
        return True
    if len(tset) == 1:
        return id_a in tset or id_b in tset
    return id_a in tset and id_b in tset


def resolve_line_od_and_insulation(st, line_id):
    """Resolve (od_m, insulation_m, spec_id) from process_line and its line_spec without duplicating facts."""
    ents = st.get("entities") or {}
    line_ent = ents.get(line_id)
    if not line_ent or line_ent.get("kind") != "process_line":
        return None, 0.0, None
    ld = line_ent.get("data") if isinstance(line_ent.get("data"), dict) else {}
    spec_id, sd = resolve_line_spec(st, line_ent)
    unit_table = build_unit_table(st)
    od_m = None
    for src in (ld, sd):
        for k in ("od_m", "od", "outer_diameter"):
            if src.get(k) is not None:
                od_m = _qty_to_m(src[k], unit_table=unit_table)
                if od_m is not None:
                    break
        if od_m is not None:
            break
    if od_m is not None and od_m <= 0:
        return None, 0.0, spec_id
    ins_m = 0.0
    for src in (ld, sd):
        for k in ("insulation_m", "insulation_thickness", "insulation"):
            if src.get(k) is not None:
                v = _qty_to_m(src[k], unit_table=unit_table)
                if v is not None and v < 0:
                    return None, 0.0, spec_id
                if v is not None:
                    ins_m = v
                    break
        if ins_m > 0.0:
            break
    return od_m, ins_m, spec_id


def _merge_aabb(aabbs):
    lo = [min(a[0][i] for a in aabbs) for i in range(3)]
    hi = [max(a[1][i] for a in aabbs) for i in range(3)]
    return lo, hi


def derive_equipment_world(st, eid):
    """Derive world primitives, AABB, and nozzle world pos/dir for an equipment entity."""
    ent = (st.get("entities") or {}).get(eid)
    if not ent or is_pid_deleted(ent):
        return {"entity_id": eid, "missing": True, "reason": "unknown_or_deleted"}
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    sp = d.get("spatial")
    if not isinstance(sp, dict):
        cg = d.get("cad_geometry")
        if isinstance(cg, dict) and isinstance(cg.get("bounds"), dict):
            b = cg["bounds"]
            bmin, bmax = b.get("min"), b.get("max")
            if isinstance(bmin, list) and isinstance(bmax, list) and len(bmin) == 3 and len(bmax) == 3:
                return {
                    "entity_id": eid, "legacy_bbox": True, "frame_chain": [],
                    "aabb": ([float(x) for x in bmin], [float(x) for x in bmax]),
                    "primitives": [], "nozzles": {},
                }
        if isinstance(cg, dict):
            return {"entity_id": eid, "unsupported": True, "reason": "unmigrated_legacy_geometry", "frame_chain": []}
        return {"entity_id": eid, "missing": True, "reason": "no_spatial_placement", "frame_chain": []}
    frames = collect_frames(st)
    Rf, tf, chain = resolve_frame_transform(frames, sp["frame_id"])
    eq_tf = compose_tf((Rf, tf), (sp.get("rotation_matrix") or mat3_identity(), sp.get("origin_m") or [0.0, 0.0, 0.0]))
    prims = [shape_to_world(s, eq_tf) for s in (sp.get("shapes") or [])]
    unsupported = any(not p.get("supported") for p in prims)
    aabb = _merge_aabb([p["aabb"] for p in prims if p.get("aabb")]) if prims and not unsupported else None
    nozzles = {}
    for pid, npay in sorted((d.get("nozzle_geometry") or {}).items()):
        if isinstance(npay, dict) and npay.get("position_m") is not None:
            nozzles[pid] = {
                "position_world": transform_point(eq_tf, npay["position_m"]),
                "direction_world": transform_dir(eq_tf, npay["direction"]),
            }
    return {
        "entity_id": eid,
        "frame_chain": chain,
        "origin_world": eq_tf[1],
        "primitives": prims,
        "unsupported": unsupported,
        "aabb": aabb,
        "nozzles": nozzles,
    }


def derive_zone_world(st, zid):
    ent = (st.get("entities") or {}).get(zid)
    if not ent or ent.get("kind") != "reserved_zone":
        return {"entity_id": zid, "missing": True}
    d = ent.get("data") or {}
    frames = collect_frames(st)
    Rf, tf, chain = resolve_frame_transform(frames, d["frame_id"])
    ztf = compose_tf((Rf, tf), (d.get("rotation_matrix") or mat3_identity(), d.get("origin_m") or [0.0, 0.0, 0.0]))
    prims = [shape_to_world(s, ztf) for s in (d.get("shapes") or [])]
    aabb = _merge_aabb([p["aabb"] for p in prims if p.get("aabb")]) if prims else None
    return {
        "entity_id": zid,
        "zone_type": d.get("zone_type"),
        "owner_entity_id": d.get("owner_entity_id"),
        "frame_chain": chain,
        "origin_world": ztf[1],
        "primitives": prims,
        "aabb": aabb,
    }


def derive_route_world(st, rid):
    ent = (st.get("entities") or {}).get(rid)
    if not ent or ent.get("kind") != "pipe_route":
        return {"entity_id": rid, "missing": True}
    d = ent.get("data") or {}
    frames = collect_frames(st)
    Rf, tf, chain = resolve_frame_transform(frames, d["frame_id"])
    ftf = (Rf, tf)
    od_m, ins_m, spec_id = resolve_line_od_and_insulation(st, d.get("line_id"))
    outer_r = (od_m * 0.5 + ins_m) if od_m is not None else None
    w_segs = []
    capsules = []
    total_len = 0.0
    for seg in d.get("segments") or []:
        p0 = transform_point(ftf, seg["start_m"])
        p1 = transform_point(ftf, seg["end_m"])
        ws = {
            "segment_id": seg["segment_id"],
            "kind": seg["kind"],
            "start": p0,
            "end": p1,
            "review_status": seg.get("review_status", "ok"),
        }
        if seg["kind"] == "arc":
            ws["center"] = transform_point(ftf, seg["center_m"])
            ws["normal"] = transform_dir(ftf, seg["normal"])
            ws["radius"] = seg["radius_m"]
            r0, r1 = v_sub(p0, ws["center"]), v_sub(p1, ws["center"])
            ang = math.acos(max(-1.0, min(1.0, v_dot(r0, r1) / max(1e-9, v_norm(r0) * v_norm(r1)))))
            total_len += ws["radius"] * ang
            if outer_r is not None:
                capsules.extend(discretize_arc_capsules(ws, outer_r))
        else:
            total_len += v_norm(v_sub(p1, p0))
            if outer_r is not None:
                capsules.append(capsule_world(p0, p1, outer_r, seg["segment_id"]))
        w_segs.append(ws)
    aabb = _merge_aabb([c["aabb"] for c in capsules]) if capsules else None
    return {
        "entity_id": rid,
        "line_id": d.get("line_id"),
        "spec_id": spec_id,
        "start_port": d.get("start_port"),
        "end_port": d.get("end_port"),
        "frame_chain": chain,
        "od_m": od_m,
        "insulation_m": ins_m,
        "outer_radius_m": outer_r,
        "segments": w_segs,
        "capsules": capsules,
        "centerline_length_m": total_len,
        "aabb": aabb,
    }


from .spatial_migrate import (
    _has_clash_waiver,
    line_connected_ports as _line_connected_ports_map,
    open_clash_blockers as _open_clash_blockers_impl,
    plan_spatial_migration,
)


def _line_connected_ports(st, line_id):
    return _line_connected_ports_map(st.get("v3_connections") or {}, line_id)


def _norm_targets(targets):
    if not targets:
        return None
    out = set()
    for t in (targets if isinstance(targets, (list, tuple, set)) else [targets]):
        for part in str(t).split(","):
            s = part.strip()
            if s:
                out.add(s)
    return out or None


def _pin_obj(st, obj, feat_vers, frame_vers):
    eid = obj["entity_id"]
    feat_vers[eid] = entity_spatial_hash(st, eid)
    if obj.get("line_id"):
        feat_vers[obj["line_id"]] = entity_spatial_hash(st, obj["line_id"])
    if obj.get("spec_id"):
        feat_vers[obj["spec_id"]] = entity_spatial_hash(st, obj["spec_id"])
    for fid in obj.get("frame_chain") or []:
        frame_vers[fid] = entity_spatial_hash(st, fid)


def _select_route_ids(st, route_ids=None, targets=None):
    ents = st.get("entities") or {}
    if route_ids:
        return sorted(route_ids)
    all_rids = sorted(k for k, v in ents.items() if v.get("kind") == "pipe_route")
    tset = _norm_targets(targets)
    if not tset:
        return all_rids
    out = []
    for rid in all_rids:
        d = (ents.get(rid) or {}).get("data") or {}
        if rid in tset or d.get("line_id") in tset:
            out.append(rid)
    return out


def run_route_connection_check(st, route_ids=None, targets=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    rids = _select_route_ids(st, route_ids=route_ids, targets=targets)
    results, feat_vers, frame_vers = [], {}, {}
    if not rids:
        return {
            "check_type": "route_connection",
            "results": [{"check": "route_connection", "subject": "store", "status": "not_applicable", "reason": "no_pipe_routes"}],
            "feature_versions": {}, "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    for rid in rids:
        rw = derive_route_world(st, rid)
        rl = resolve_spatial_limits(st, entity_id=rid, line_id=rw.get("line_id"))
        tol = rl["endpoint_tolerance_m"]
        _pin_limit_reqs(st, rl, feat_vers)
        _pin_obj(st, rw, feat_vers, frame_vers)
        sp, ep = rw["start_port"], rw["end_port"]
        sp_key = (sp["entity_id"], sp["port_id"])
        ep_key = (ep["entity_id"], ep["port_id"])
        conn_ports = _line_connected_ports(st, rw["line_id"])
        if sp_key not in conn_ports or ep_key not in conn_ports:
            results.append({
                "check": "route_connection", "subject": rid, "status": "fail",
                "reason": "endpoint_not_connected_in_graph",
                "details": {"line_id": rw["line_id"], "start_port": sp, "end_port": ep},
            })
            continue
        ew_s = derive_equipment_world(st, sp["entity_id"])
        ew_e = derive_equipment_world(st, ep["entity_id"])
        _pin_obj(st, ew_s, feat_vers, frame_vers)
        _pin_obj(st, ew_e, feat_vers, frame_vers)
        ns = (ew_s.get("nozzles") or {}).get(sp["port_id"])
        ne = (ew_e.get("nozzles") or {}).get(ep["port_id"])
        if ew_s.get("missing") or ew_e.get("missing") or ns is None or ne is None:
            results.append({
                "check": "route_connection", "subject": rid, "status": "unknown",
                "reason": "missing_endpoint_nozzle_geometry",
                "details": {"start_has_nozzle": ns is not None, "end_has_nozzle": ne is not None},
            })
            continue
        ds = v_norm(v_sub(rw["segments"][0]["start"], ns["position_world"]))
        de = v_norm(v_sub(rw["segments"][-1]["end"], ne["position_world"]))
        flagged = [s["segment_id"] for s in rw["segments"] if s.get("review_status") == "needs_review"]
        if ds > tol or de > tol:
            results.append({
                "check": "route_connection", "subject": rid, "status": "fail",
                "reason": "endpoint_gap_exceeds_tolerance",
                "details": {"start_gap_m": round(ds, 6), "end_gap_m": round(de, 6), "tolerance_m": tol},
            })
        elif flagged:
            results.append({
                "check": "route_connection", "subject": rid, "status": "fail",
                "reason": "segments_need_review",
                "details": {"flagged_segments": flagged},
            })
        else:
            results.append({
                "check": "route_connection", "subject": rid, "status": "pass",
                "details": {"start_gap_m": round(ds, 6), "end_gap_m": round(de, 6), "tolerance_m": tol},
            })
    return {
        "check_type": "route_connection", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def _pair_clash_eval(a, b, min_gap):
    """Evaluate clash between two derived world objects (equipment or pipe_route)."""
    if a.get("unsupported") or b.get("unsupported") or a.get("missing") or b.get("missing"):
        return "unknown", "unknown", "missing_or_unsupported_geometry"
    if a.get("kind") == "pipe_route" and a.get("outer_radius_m") is None:
        return "unknown", "unknown", "missing_pipe_od"
    if b.get("kind") == "pipe_route" and b.get("outer_radius_m") is None:
        return "unknown", "unknown", "missing_pipe_od"
    if a.get("legacy_bbox") or b.get("legacy_bbox"):
        if a.get("aabb") and b.get("aabb"):
            hit = aabb_overlap(a["aabb"], b["aabb"], margin=min_gap)
            return ("fail" if hit else "pass"), "conservative_bbox", ("bbox_overlap" if hit else "clear")
        return "unknown", "unknown", "missing_bbox"
    pa_list = a.get("primitives") if a.get("kind") == "equipment" else a.get("capsules")
    pb_list = b.get("primitives") if b.get("kind") == "equipment" else b.get("capsules")
    if not pa_list or not pb_list:
        return "unknown", "unknown", "empty_geometry"
    for pa in pa_list:
        for pb in pb_list:
            hit = primitives_intersect(pa, pb, min_gap=min_gap)
            if hit is None:
                return "unknown", "unknown", "unsupported_primitive"
            if hit:
                return "fail", "exact_primitive", f"clash:{pa.get('id')}<->{pb.get('id')}"
    return "pass", "exact_primitive", "clear"


def run_clash_check(st, targets=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    limits = resolve_spatial_limits(st)
    min_gap = limits["min_clash_gap_m"]
    ents = st.get("entities") or {}
    tset = _norm_targets(targets)
    objs = []
    feat_vers, frame_vers = {}, {}
    for eid in sorted(ents):
        ent = ents[eid]
        if is_pid_deleted(ent):
            continue
        k = ent.get("kind")
        if k == "equipment":
            w = derive_equipment_world(st, eid)
            w["kind"] = "equipment"
            objs.append(w)
        elif k == "pipe_route":
            w = derive_route_world(st, eid)
            w["kind"] = "pipe_route"
            objs.append(w)
    results = []
    if len(objs) < 2:
        for o in objs:
            if tset and o["entity_id"] not in tset:
                continue
            if o.get("missing") or o.get("unsupported") or (o.get("kind") == "pipe_route" and o.get("outer_radius_m") is None):
                _pin_obj(st, o, feat_vers, frame_vers)
                results.append({"check": "clash", "subject": o["entity_id"], "status": "unknown", "method": "unknown", "reason": "incomplete_geometry"})
        if not results:
            results.append({"check": "clash", "subject": "store", "status": "not_applicable", "reason": "fewer_than_two_spatial_objects"})
        return {
            "check_type": "clash", "results": results,
            "feature_versions": feat_vers, "frame_versions": frame_vers,
            "policy_version": spatial_policy_version(st),
        }
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            a, b = objs[i], objs[j]
            if not _pair_matches_targets(tset, a["entity_id"], b["entity_id"]):
                continue
            if a["kind"] == "pipe_route" and b["kind"] == "equipment":
                if b["entity_id"] in ((a.get("start_port") or {}).get("entity_id"), (a.get("end_port") or {}).get("entity_id")):
                    continue
            if b["kind"] == "pipe_route" and a["kind"] == "equipment":
                if a["entity_id"] in ((b.get("start_port") or {}).get("entity_id"), (b.get("end_port") or {}).get("entity_id")):
                    continue
            pair_ids = (a["entity_id"], b["entity_id"], a.get("line_id"), b.get("line_id"))
            pl = resolve_spatial_limits(st, entity_ids=pair_ids)
            pair_gap = pl["min_clash_gap_m"]
            _pin_limit_reqs(st, pl, feat_vers)
            _pin_obj(st, a, feat_vers, frame_vers)
            _pin_obj(st, b, feat_vers, frame_vers)
            status, method, reason = _pair_clash_eval(a, b, pair_gap)
            results.append({
                "check": "clash",
                "subject": f"{a['entity_id']}<->{b['entity_id']}",
                "entities": [a["entity_id"], b["entity_id"]],
                "status": status,
                "method": method,
                "reason": reason,
                "min_gap_m": pair_gap,
            })
    if not results:
        results.append({"check": "clash", "subject": "store", "status": "not_applicable", "reason": "no_matching_clash_pairs"})
    return {
        "check_type": "clash", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def run_clearance_check(st, targets=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    limits = resolve_spatial_limits(st)
    min_gap = limits["min_clearance_gap_m"]
    ents = st.get("entities") or {}
    tset = _norm_targets(targets)
    zids = sorted(
        k for k, v in ents.items()
        if v.get("kind") == "reserved_zone" and (v.get("data") or {}).get("zone_type") in ("maintenance", "lifting")
    )
    if not zids:
        return {
            "check_type": "clearance",
            "results": [{"check": "clearance", "subject": "store", "status": "not_applicable", "reason": "no_maintenance_or_lifting_zones"}],
            "feature_versions": {}, "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    feat_vers, frame_vers = {}, {}
    actors = []
    for eid in sorted(ents):
        ent = ents[eid]
        if is_pid_deleted(ent):
            continue
        if ent.get("kind") == "equipment":
            w = derive_equipment_world(st, eid)
            w["kind"] = "equipment"
            actors.append(w)
        elif ent.get("kind") == "pipe_route":
            w = derive_route_world(st, eid)
            w["kind"] = "pipe_route"
            actors.append(w)
    results = []
    for zid in zids:
        zw = derive_zone_world(st, zid)
        zw["kind"] = "equipment"
        for act in actors:
            if not _pair_matches_targets(tset, zid, act["entity_id"]):
                continue
            if zw.get("owner_entity_id") and act["entity_id"] == zw["owner_entity_id"]:
                continue
            pair_ids = (zid, act["entity_id"], act.get("line_id"))
            pl = resolve_spatial_limits(st, entity_ids=pair_ids)
            pair_gap = pl["min_clearance_gap_m"]
            _pin_limit_reqs(st, pl, feat_vers)
            _pin_obj(st, zw, feat_vers, frame_vers)
            _pin_obj(st, act, feat_vers, frame_vers)
            status, method, reason = _pair_clash_eval(zw, act, pair_gap)
            results.append({
                "check": "clearance",
                "subject": f"{zid}<->{act['entity_id']}",
                "zone_id": zid,
                "zone_type": zw.get("zone_type"),
                "entity_id": act["entity_id"],
                "status": status,
                "method": method,
                "reason": "clearance_intrusion" if status == "fail" else reason,
                "min_gap_m": pair_gap,
            })
    if not results:
        results.append({"check": "clearance", "subject": "store", "status": "not_applicable", "reason": "no_matching_clearance_pairs"})
    return {
        "check_type": "clearance", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def run_slope_check(st, route_ids=None, targets=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    limits = resolve_spatial_limits(st)
    grav = (st.get("v3_spatial") or {}).get("gravity")
    ents = st.get("entities") or {}
    rids = _select_route_ids(st, route_ids=route_ids, targets=targets)
    if not rids:
        return {
            "check_type": "slope",
            "results": [{"check": "slope", "subject": "store", "status": "not_applicable", "reason": "no_pipe_routes"}],
            "feature_versions": {}, "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    if not isinstance(grav, dict) or grav.get("vector_m_s2") is None:
        return {
            "check_type": "slope",
            "results": [{"check": "slope", "subject": rid, "status": "unknown", "reason": "gravity_not_set"} for rid in rids],
            "feature_versions": {rid: entity_spatial_hash(st, rid) for rid in rids},
            "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    gvec = grav["vector_m_s2"]
    gmag = v_norm(gvec)
    if gmag < 1e-9:
        return {
            "check_type": "slope",
            "results": [{"check": "slope", "subject": rid, "status": "not_applicable", "reason": "zero_gravity"} for rid in rids],
            "feature_versions": {}, "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    g_hat = v_scale(gvec, 1.0 / gmag)
    results, feat_vers, frame_vers = [], {}, {}
    for rid in rids:
        rw = derive_route_world(st, rid)
        line_ent = ents.get(rw["line_id"]) or {}
        ld = line_ent.get("data") or {}
        rl = resolve_spatial_limits(st, entity_id=rid, line_id=rw.get("line_id"))
        line_slope = slope_to_ratio(ld.get("min_slope")) if ld.get("min_slope") is not None else None
        # Targeted requirement explicitly sets line slope; otherwise stricter of global requirement and line field applies.
        req_slope = rl["min_slope"]
        if line_slope is not None and rl["sources"]["min_slope"] == limits["sources"]["min_slope"]:
            req_slope = max(line_slope, req_slope) if req_slope is not None else line_slope
        if req_slope is None:
            results.append({"check": "slope", "subject": rid, "status": "not_applicable", "reason": "no_slope_requirement"})
            continue
        _pin_limit_reqs(st, rl, feat_vers)
        _pin_obj(st, rw, feat_vers, frame_vers)
        req_slope = float(req_slope)
        bad_segs = []
        min_obs = None
        for seg in rw["segments"]:
            dv = v_sub(seg["end"], seg["start"])
            drop = v_dot(dv, g_hat)
            horiz = math.sqrt(max(0.0, v_dot(dv, dv) - drop * drop))
            if horiz < 1e-6:
                continue
            sl = drop / horiz
            min_obs = sl if min_obs is None else min(min_obs, sl)
            if sl + 1e-6 < req_slope:
                bad_segs.append({"segment_id": seg["segment_id"], "slope": round(sl, 6), "required": req_slope})
        results.append({
            "check": "slope",
            "subject": rid,
            "status": "fail" if bad_segs else "pass",
            "details": {"required_min_slope": req_slope, "observed_min_slope": round(min_obs, 6) if min_obs is not None else None, "failing_segments": bad_segs},
        })
    return {
        "check_type": "slope", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def run_all_spatial_checks(st, targets=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    parts = [
        run_route_connection_check(st, targets=targets, read_mode=read_mode),
        run_clash_check(st, targets=targets, read_mode=read_mode),
        run_clearance_check(st, targets=targets, read_mode=read_mode),
        run_slope_check(st, targets=targets, read_mode=read_mode),
    ]
    all_res, feat_vers, frame_vers = [], {}, {}
    for p in parts:
        all_res.extend(p["results"])
        feat_vers.update(p["feature_versions"])
        frame_vers.update(p["frame_versions"])
    counts = {"pass": 0, "fail": 0, "unknown": 0, "not_applicable": 0}
    for r in all_res:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    return {
        "check_type": "all",
        "results": all_res,
        "feature_versions": feat_vers,
        "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
        "summary": counts,
    }


def open_clash_blockers(st):
    return _open_clash_blockers_impl(st, run_clash_fn=run_clash_check)
