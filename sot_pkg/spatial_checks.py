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
from .spatial_v3 import entity_spatial_hash, spatial_policy_version


def _qty_to_m(val):
    """Extract a length in metres from a number (assumed m) or {value, unit} quantity dict."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)) and math.isfinite(val):
        return float(val)
    if isinstance(val, dict) and "value" in val and "unit" in val:
        return to_metres(val["value"], val["unit"], "quantity")
    return None


def resolve_spatial_limits(st):
    """Read spatial tolerances/limits from active versioned project requirements (or default template)."""
    limits = {
        "endpoint_tolerance_m": 0.01,
        "min_clash_gap_m": 0.0,
        "min_clearance_gap_m": 0.0,
        "min_slope": None,
        "sources": {
            "endpoint_tolerance_m": "default_template",
            "min_clash_gap_m": "default_template",
            "min_clearance_gap_m": "default_template",
            "min_slope": "default_template",
        },
    }
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "requirement":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if d.get("deleted") or d.get("status") in ("superseded", "deleted"):
            continue
        cat = str(d.get("spatial_check") or d.get("category") or "").strip().lower()
        if cat not in ("route_connection", "clash", "clearance", "slope", "spatial"):
            continue
        if d.get("tolerance_m") is not None and cat in ("route_connection", "spatial"):
            v = _qty_to_m(d["tolerance_m"])
            if v is not None and v >= 0:
                limits["endpoint_tolerance_m"] = v
                limits["sources"]["endpoint_tolerance_m"] = f"requirement:{eid}"
        if d.get("min_gap_m") is not None:
            v = _qty_to_m(d["min_gap_m"])
            if v is not None and v >= 0:
                if cat in ("clash", "spatial"):
                    limits["min_clash_gap_m"] = v
                    limits["sources"]["min_clash_gap_m"] = f"requirement:{eid}"
                if cat in ("clearance", "spatial"):
                    limits["min_clearance_gap_m"] = v
                    limits["sources"]["min_clearance_gap_m"] = f"requirement:{eid}"
        if d.get("min_slope") is not None and cat in ("slope", "spatial"):
            if isinstance(d["min_slope"], (int, float)) and not isinstance(d["min_slope"], bool):
                limits["min_slope"] = float(d["min_slope"])
                limits["sources"]["min_slope"] = f"requirement:{eid}"
    return limits


def resolve_line_od_and_insulation(st, line_id):
    """Resolve (od_m, insulation_m, spec_id) from process_line and its line_spec without duplicating facts."""
    ents = st.get("entities") or {}
    line_ent = ents.get(line_id)
    if not line_ent or line_ent.get("kind") != "process_line":
        return None, 0.0, None
    ld = line_ent.get("data") if isinstance(line_ent.get("data"), dict) else {}
    spec_id, sd = resolve_line_spec(st, line_ent)
    od_m = None
    for src in (ld, sd):
        for k in ("od_m", "od", "outer_diameter"):
            if src.get(k) is not None:
                od_m = _qty_to_m(src[k])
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
                v = _qty_to_m(src[k])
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


def _line_connected_ports(st, line_id):
    """Return set of (entity_id, port_id) pairs connected to line_id in the P&ID connectivity graph."""
    connected = set()
    conns = st.get("v3_connections") or {}
    for conn in conns.values():
        if not isinstance(conn, dict) or conn.get("unlinked"):
            continue
        fo, fp = conn.get("from_object"), conn.get("from_port")
        to, tp = conn.get("to_object"), conn.get("to_port")
        if conn.get("line_id") == line_id:
            connected.add((fo, fp))
            connected.add((to, tp))
        if fo == line_id:
            connected.add((to, tp))
        elif to == line_id:
            connected.add((fo, fp))
    return connected


def run_route_connection_check(st, route_ids=None):
    limits = resolve_spatial_limits(st)
    tol = limits["endpoint_tolerance_m"]
    ents = st.get("entities") or {}
    rids = sorted(route_ids) if route_ids else sorted(k for k, v in ents.items() if v.get("kind") == "pipe_route")
    results, feat_vers, frame_vers = [], {}, {}
    if not rids:
        return {
            "check_type": "route_connection",
            "results": [{"subject": "store", "status": "not_applicable", "reason": "no_pipe_routes"}],
            "feature_versions": {}, "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    for rid in rids:
        rw = derive_route_world(st, rid)
        feat_vers[rid] = entity_spatial_hash(st, rid)
        if rw.get("line_id"):
            feat_vers[rw["line_id"]] = entity_spatial_hash(st, rw["line_id"])
        for fid in rw.get("frame_chain") or []:
            frame_vers[fid] = entity_spatial_hash(st, fid)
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
        feat_vers[sp["entity_id"]] = entity_spatial_hash(st, sp["entity_id"])
        feat_vers[ep["entity_id"]] = entity_spatial_hash(st, ep["entity_id"])
        for fid in (ew_s.get("frame_chain") or []) + (ew_e.get("frame_chain") or []):
            frame_vers[fid] = entity_spatial_hash(st, fid)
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


def run_clash_check(st):
    limits = resolve_spatial_limits(st)
    min_gap = limits["min_clash_gap_m"]
    ents = st.get("entities") or {}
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
            feat_vers[eid] = entity_spatial_hash(st, eid)
            for fid in w.get("frame_chain") or []:
                frame_vers[fid] = entity_spatial_hash(st, fid)
        elif k == "pipe_route":
            w = derive_route_world(st, eid)
            w["kind"] = "pipe_route"
            objs.append(w)
            feat_vers[eid] = entity_spatial_hash(st, eid)
            if w.get("line_id"):
                feat_vers[w["line_id"]] = entity_spatial_hash(st, w["line_id"])
            if w.get("spec_id"):
                feat_vers[w["spec_id"]] = entity_spatial_hash(st, w["spec_id"])
            for fid in w.get("frame_chain") or []:
                frame_vers[fid] = entity_spatial_hash(st, fid)
    results = []
    if len(objs) < 2:
        # Still report unknown if the sole object has missing/unsupported geometry
        for o in objs:
            if o.get("missing") or o.get("unsupported") or (o.get("kind") == "pipe_route" and o.get("outer_radius_m") is None):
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
            # Skip a pipe route against its own connected endpoint equipment
            if a["kind"] == "pipe_route" and b["kind"] == "equipment":
                if b["entity_id"] in ((a.get("start_port") or {}).get("entity_id"), (a.get("end_port") or {}).get("entity_id")):
                    continue
            if b["kind"] == "pipe_route" and a["kind"] == "equipment":
                if a["entity_id"] in ((b.get("start_port") or {}).get("entity_id"), (b.get("end_port") or {}).get("entity_id")):
                    continue
            status, method, reason = _pair_clash_eval(a, b, min_gap)
            results.append({
                "check": "clash",
                "subject": f"{a['entity_id']}<->{b['entity_id']}",
                "entities": [a["entity_id"], b["entity_id"]],
                "status": status,
                "method": method,
                "reason": reason,
                "min_gap_m": min_gap,
            })
    return {
        "check_type": "clash", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def run_clearance_check(st):
    limits = resolve_spatial_limits(st)
    min_gap = limits["min_clearance_gap_m"]
    ents = st.get("entities") or {}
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
            feat_vers[eid] = entity_spatial_hash(st, eid)
            for fid in w.get("frame_chain") or []:
                frame_vers[fid] = entity_spatial_hash(st, fid)
        elif ent.get("kind") == "pipe_route":
            w = derive_route_world(st, eid)
            w["kind"] = "pipe_route"
            actors.append(w)
            feat_vers[eid] = entity_spatial_hash(st, eid)
            if w.get("line_id"):
                feat_vers[w["line_id"]] = entity_spatial_hash(st, w["line_id"])
            if w.get("spec_id"):
                feat_vers[w["spec_id"]] = entity_spatial_hash(st, w["spec_id"])
            for fid in w.get("frame_chain") or []:
                frame_vers[fid] = entity_spatial_hash(st, fid)
    results = []
    for zid in zids:
        zw = derive_zone_world(st, zid)
        zw["kind"] = "equipment"  # shares primitives interface for _pair_clash_eval
        feat_vers[zid] = entity_spatial_hash(st, zid)
        for fid in zw.get("frame_chain") or []:
            frame_vers[fid] = entity_spatial_hash(st, fid)
        for act in actors:
            if zw.get("owner_entity_id") and act["entity_id"] == zw["owner_entity_id"]:
                continue
            status, method, reason = _pair_clash_eval(zw, act, min_gap)
            results.append({
                "check": "clearance",
                "subject": f"{zid}<->{act['entity_id']}",
                "zone_id": zid,
                "zone_type": zw.get("zone_type"),
                "entity_id": act["entity_id"],
                "status": status,
                "method": method,
                "reason": "clearance_intrusion" if status == "fail" else reason,
            })
    return {
        "check_type": "clearance", "results": results,
        "feature_versions": feat_vers, "frame_versions": frame_vers,
        "policy_version": spatial_policy_version(st),
    }


def run_slope_check(st, route_ids=None):
    limits = resolve_spatial_limits(st)
    grav = (st.get("v3_spatial") or {}).get("gravity")
    ents = st.get("entities") or {}
    rids = sorted(route_ids) if route_ids else sorted(k for k, v in ents.items() if v.get("kind") == "pipe_route")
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
            "feature_versions": {rid: entity_spatial_hash(st, rid) for rid in rids},
            "frame_versions": {}, "policy_version": spatial_policy_version(st),
        }
    g_hat = v_scale(gvec, 1.0 / gmag)
    results, feat_vers, frame_vers = [], {}, {}
    for rid in rids:
        rw = derive_route_world(st, rid)
        feat_vers[rid] = entity_spatial_hash(st, rid)
        line_ent = ents.get(rw["line_id"]) or {}
        ld = line_ent.get("data") or {}
        if rw.get("line_id"):
            feat_vers[rw["line_id"]] = entity_spatial_hash(st, rw["line_id"])
        for fid in rw.get("frame_chain") or []:
            frame_vers[fid] = entity_spatial_hash(st, fid)
        req_slope = ld.get("min_slope") if ld.get("min_slope") is not None else limits["min_slope"]
        if req_slope is None:
            results.append({"check": "slope", "subject": rid, "status": "not_applicable", "reason": "no_slope_requirement"})
            continue
        req_slope = float(req_slope)
        bad_segs = []
        min_obs = None
        for seg in rw["segments"]:
            dv = v_sub(seg["end"], seg["start"])
            drop = v_dot(dv, g_hat)
            horiz = math.sqrt(max(0.0, v_dot(dv, dv) - drop * drop))
            if horiz < 1e-6:
                continue  # vertical riser/drop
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


def run_all_spatial_checks(st):
    parts = [
        run_route_connection_check(st),
        run_clash_check(st),
        run_clearance_check(st),
        run_slope_check(st),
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


def _has_clash_waiver(st, subject_id, entities=()):
    waivers = st.get("waivers") or {}
    targets = {subject_id, "spatial_clash", *entities}
    for w in waivers.values():
        if not isinstance(w, dict) or w.get("status") in ("closed", "revoked", "expired"):
            continue
        if w.get("target") in targets or w.get("subject") in targets or w.get("requirement") in targets:
            return True
    return False


def open_clash_blockers(st):
    """Return unaccepted/unwaived spatial clash blockers for handover_freeze (INV-21)."""
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    if pol.get("allow_spatial_clashes_at_handover") is True:
        return []
    blockers = []
    # 1. Open findings tagged as spatial_clash
    for fid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "finding":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if d.get("finding_type") != "spatial_clash":
            continue
        if d.get("state") in ("accepted", "closed"):
            continue
        if not _has_clash_waiver(st, fid, d.get("affected_entities") or ()):
            blockers.append({"source": "finding", "id": fid, "subject": d.get("clash_subject") or fid})
    # 2. Live clash check failures when spatial entities exist
    has_spatial = any(
        (e.get("kind") == "pipe_route") or (e.get("kind") == "equipment" and isinstance((e.get("data") or {}).get("spatial"), dict))
        for e in (st.get("entities") or {}).values()
    )
    if has_spatial:
        clash_rep = run_clash_check(st)
        for r in clash_rep["results"]:
            if r.get("status") == "fail":
                if not _has_clash_waiver(st, r["subject"], r.get("entities") or ()):
                    if not any(b["subject"] == r["subject"] for b in blockers):
                        blockers.append({"source": "live_clash", "id": r["subject"], "subject": r["subject"]})
    return blockers


def plan_spatial_migration(st, default_doc_id="legacy.cad_geometry"):
    """Inspect legacy v3 cad_geometry objects and classify each as convertible or import_debt (INV-22)."""
    ents = st.get("entities") or {}
    frames = collect_frames(st)
    already = (st.get("v3_spatial") or {}).get("migrations") or {}
    plan = []
    for eid in sorted(ents):
        if eid in already:
            continue
        ent = ents[eid]
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        cg = d.get("cad_geometry")
        if not isinstance(cg, dict) or not cg:
            continue
        unit = cg.get("unit")
        fid = cg.get("frame_id")
        meaning = cg.get("meaning") or ("equipment_envelope" if ent.get("kind") == "equipment" and cg.get("shapes") else None)
        can_convert = (
            ent.get("kind") == "equipment"
            and isinstance(unit, str) and bool(unit.strip())
            and isinstance(fid, str) and fid in frames
            and meaning == "equipment_envelope"
            and isinstance(cg.get("shapes"), list) and bool(cg.get("shapes"))
            and isinstance(cg.get("origin"), list) and len(cg["origin"]) == 3
        )
        if can_convert:
            plan.append({
                "entity_id": eid,
                "outcome": "converted",
                "placement_payload": {
                    "frame_id": fid,
                    "origin": cg["origin"],
                    "rotation": cg.get("rotation") or {},
                    "shapes": cg["shapes"],
                    "unit": unit,
                    "stage": "design",
                },
            })
        else:
            missing = []
            if not unit:
                missing.append("unit")
            if not fid or fid not in frames:
                missing.append("frame_id")
            if not meaning or not cg.get("shapes"):
                missing.append("geometric_meaning_or_shapes")
            plan.append({
                "entity_id": eid,
                "outcome": "import_debt",
                "debt_id": f"import_debt.spatial_mig_{eid.replace('.', '_')}",
                "reason": f"Ambiguous legacy geometry cannot be safely converted without guessing (missing: {', '.join(missing)})",
                "source_passage": {
                    "doc_id": default_doc_id,
                    "span_text": f"Legacy cad_geometry on {eid}: keys={sorted(cg.keys())}",
                },
            })
    return plan
