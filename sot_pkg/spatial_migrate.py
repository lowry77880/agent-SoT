"""v3 Phase 5 Slice 1 helpers: connectivity port lookup, clash waivers/blockers, and legacy migration (INV-20..22)."""
import math


def line_connected_ports(conns, line_id):
    """Return set of (entity_id, port_id) pairs connected to line_id in the P&ID connectivity graph."""
    connected = set()
    for conn in (conns or {}).values():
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


def _waiver_target_strings(w):
    """Collect all target identifiers from a waiver record (including waiver.targets[] from 'waiver grant')."""
    out = set()
    for k in ("target", "subject", "requirement"):
        v = w.get(k)
        if isinstance(v, str) and v.strip():
            out.add(v.strip())
    for item in (w.get("targets") or []):
        if isinstance(item, str) and item.strip():
            out.add(item.strip())
        elif isinstance(item, dict):
            for k in ("subject", "entity_id", "target"):
                v = item.get(k)
                if isinstance(v, str) and v.strip():
                    out.add(v.strip())
    return out


def _has_clash_waiver(st, subject_id, entities=(), extra_subjects=()):
    waivers = st.get("waivers") or {}
    direct = {"spatial_clash"}
    for s in (subject_id, *extra_subjects):
        if isinstance(s, str) and s.strip():
            direct.add(s.strip())
            if "<->" in s:
                a, b = s.split("<->", 1)
                direct.add(f"{b}<->{a}")
    ent_set = {str(e).strip() for e in (entities or ()) if str(e or "").strip()}
    for w in waivers.values():
        if not isinstance(w, dict):
            continue
        if w.get("closed") is True or w.get("status") in ("closed", "revoked", "expired"):
            continue
        if w.get("expires_at"):
            from . import core
            from .waivers import _iso_gt
            if _iso_gt(core.now_iso(), w["expires_at"]):
                continue
        wt = _waiver_target_strings(w)
        if (wt & direct) or any(ws.startswith(d + ".") for ws in wt for d in direct):
            return True
        if ent_set and ent_set.issubset(wt):
            return True
    return False


def _parse_clash_finding_meta(fid, d):
    """Extract (is_clash, clash_subject, affected_entities) from a finding entity's data."""
    claim = str(d.get("claim") or "")
    is_clash = (
        d.get("finding_type") == "spatial_clash"
        or claim.startswith("spatial_clash:")
        or fid.startswith("finding.clash_")
    )
    if not is_clash:
        return False, None, []
    subj = d.get("clash_subject")
    if not subj and claim.startswith("spatial_clash:"):
        rest = claim[len("spatial_clash:"):].strip()
        subj = rest.split(" ", 1)[0].strip() if rest else fid
    subj = subj or fid
    aff = list(d.get("affected_entities") or [])
    if not aff and "<->" in str(subj):
        aff = [x.strip() for x in str(subj).split("<->", 1) if x.strip()]
    if not aff and d.get("target_entity"):
        aff = [str(d["target_entity"])]
    return True, subj, aff


def open_clash_blockers(st, run_clash_fn=None):
    """Return unaccepted/unwaived spatial clash blockers for handover_freeze (INV-21)."""
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    if pol.get("allow_spatial_clashes_at_handover") is True:
        return []
    blockers = []
    waived_subjects = set()
    for fid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "finding":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        is_clash, csubj, aff = _parse_clash_finding_meta(fid, d)
        if not is_clash or d.get("state") in ("accepted", "closed"):
            continue
        if _has_clash_waiver(st, fid, aff, extra_subjects=(csubj,)):
            waived_subjects.add(csubj)
            if len(aff) == 2:
                waived_subjects.add(f"{aff[0]}<->{aff[1]}")
                waived_subjects.add(f"{aff[1]}<->{aff[0]}")
        else:
            blockers.append({"source": "finding", "id": fid, "subject": csubj})
    has_spatial = any(
        (e.get("kind") == "pipe_route")
        or (e.get("kind") == "equipment" and isinstance((e.get("data") or {}).get("spatial"), dict))
        for e in (st.get("entities") or {}).values()
    )
    if has_spatial:
        if run_clash_fn is None:
            from .spatial_checks import run_clash_check
            run_clash_fn = run_clash_check
        clash_rep = run_clash_fn(st)
        for r in clash_rep["results"]:
            if r.get("status") == "fail":
                if r["subject"] in waived_subjects:
                    continue
                if not _has_clash_waiver(st, r["subject"], r.get("entities") or ()):
                    if not any(b["subject"] == r["subject"] for b in blockers):
                        blockers.append({"source": "live_clash", "id": r["subject"], "subject": r["subject"]})
    return blockers


def waiver_covers_active_spatial_clash(st, waiver):
    """Return True if this waiver targets an open spatial_clash finding or active live clash."""
    if not isinstance(waiver, dict):
        return False
    w_subjects = set()
    for t in waiver.get("targets") or []:
        if isinstance(t, dict) and t.get("subject"):
            w_subjects.add(str(t["subject"]))
    if not w_subjects:
        return False
    for fid, ent in (st.get("entities") or {}).items():
        if ent.get("kind") != "finding":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        is_clash, csubj, aff = _parse_clash_finding_meta(fid, d)
        if not is_clash or d.get("state") in ("accepted", "closed"):
            continue
        cands = {fid, csubj}
        if len(aff) == 2:
            cands.update({f"{aff[0]}<->{aff[1]}", f"{aff[1]}<->{aff[0]}"})
        if (
            (w_subjects & cands)
            or any(ws.startswith(c + ".") for ws in w_subjects for c in cands)
            or (len(aff) >= 2 and all(e in w_subjects for e in aff))
        ):
            return True
    has_spatial = any(
        (e.get("kind") == "pipe_route")
        or (e.get("kind") == "equipment" and isinstance((e.get("data") or {}).get("spatial"), dict))
        for e in (st.get("entities") or {}).values()
    )
    if has_spatial:
        from .spatial_checks import run_clash_check
        for r in run_clash_check(st)["results"]:
            if r.get("status") != "fail":
                continue
            r_ents = r.get("entities") or ()
            if r["subject"] in w_subjects or (len(r_ents) >= 2 and all(e in w_subjects for e in r_ents)):
                return True
    return False


def _is_vec3(v):
    return (
        isinstance(v, list) and len(v) == 3
        and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x)) for x in v)
    )


def _extract_legacy_shapes_and_origin(cg):
    """Derive (origin, shapes) from legacy cad_geometry or Phase 4 geometry_3d without guessing."""
    raw_origin = cg.get("origin")
    has_origin3 = _is_vec3(raw_origin)
    shapes = cg.get("shapes")
    if isinstance(shapes, list) and shapes and has_origin3:
        return [float(x) for x in raw_origin], shapes

    bounds = cg.get("bounds")
    if isinstance(bounds, dict) and _is_vec3(bounds.get("min")) and _is_vec3(bounds.get("max")):
        bmin = [float(x) for x in bounds["min"]]
        bmax = [float(x) for x in bounds["max"]]
        size = [bmax[i] - bmin[i] for i in range(3)]
        if all(s > 0 for s in size):
            center = [(bmin[i] + bmax[i]) / 2.0 for i in range(3)]
            origin = [float(x) for x in raw_origin] if has_origin3 else center
            offset = [center[i] - origin[i] for i in range(3)]
            return origin, [{"id": "envelope", "type": "box", "size": size, "offset": offset}]

    env = cg.get("envelope")
    if isinstance(env, dict):
        if _is_vec3(env.get("min")) and _is_vec3(env.get("max")):
            bmin = [float(x) for x in env["min"]]
            bmax = [float(x) for x in env["max"]]
            size = [bmax[i] - bmin[i] for i in range(3)]
            if all(s > 0 for s in size):
                center = [(bmin[i] + bmax[i]) / 2.0 for i in range(3)]
                origin = [float(x) for x in raw_origin] if has_origin3 else center
                offset = [center[i] - origin[i] for i in range(3)]
                return origin, [{"id": "envelope", "type": "box", "size": size, "offset": offset}]
        if has_origin3:
            origin = [float(x) for x in raw_origin]
            etype = str(env.get("type") or "box").strip().lower()
            if etype == "box" and _is_vec3(env.get("size")) and all(float(x) > 0 for x in env["size"]):
                return origin, [{"id": "envelope", "type": "box", "size": [float(x) for x in env["size"]]}]
            if etype == "cylinder" and isinstance(env.get("radius"), (int, float)) and isinstance(env.get("height"), (int, float)):
                if float(env["radius"]) > 0 and float(env["height"]) > 0:
                    return origin, [{"id": "envelope", "type": "cylinder", "radius": float(env["radius"]), "height": float(env["height"]), "axis": str(env.get("axis") or "z")}]
            if etype in ("sphere", "cone"):
                from .core import SotError
                from .spatial_v3 import normalize_shape
                shape = {**env, "id": "envelope", "type": etype}
                try:
                    normalize_shape(shape, cg.get("unit") or "m")
                    return origin, [shape]
                except SotError:
                    return None, None
    return None, None


def plan_spatial_migration(st, default_doc_id="legacy.cad_geometry"):
    """Inspect legacy v3 cad_geometry and Phase 4 geometry_3d and classify each as converted or import_debt (INV-22)."""
    from .spatial_v3 import collect_frames
    ents = st.get("entities") or {}
    frames = collect_frames(st)
    already = (st.get("v3_spatial") or {}).get("migrations") or {}
    plan = []
    for eid in sorted(ents):
        if eid in already:
            continue
        ent = ents[eid]
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if isinstance(d.get("spatial"), dict) and d["spatial"]:
            continue
        src_key = None
        cg = None
        if isinstance(d.get("cad_geometry"), dict) and d["cad_geometry"]:
            src_key, cg = "cad_geometry", d["cad_geometry"]
        elif isinstance(d.get("geometry_3d"), dict) and d["geometry_3d"]:
            src_key, cg = "geometry_3d", d["geometry_3d"]
        if not cg:
            continue
        unit = cg.get("unit")
        fid = cg.get("frame_id") or cg.get("coord_frame")
        origin, shapes = _extract_legacy_shapes_and_origin(cg) if ent.get("kind") == "equipment" else (None, None)
        meaning = cg.get("meaning")
        if meaning is None and ent.get("kind") == "equipment" and shapes is not None:
            meaning = "equipment_envelope"
        can_convert = (
            ent.get("kind") == "equipment"
            and isinstance(unit, str) and bool(unit.strip())
            and isinstance(fid, str) and fid in frames
            and meaning == "equipment_envelope"
            and origin is not None and shapes is not None
        )
        if can_convert:
            from .core import SotError
            from .spatial_v3 import _check_equipment_payload
            try:
                _check_equipment_payload(frames, ents, eid, {
                    "frame_id": fid, "origin": origin, "rotation": cg.get("rotation") or {},
                    "shapes": shapes, "unit": unit, "stage": "design",
                })
            except SotError:
                can_convert = False
                origin, shapes = None, None
        if can_convert:
            plan.append({
                "entity_id": eid,
                "outcome": "converted",
                "source_field": src_key,
                "placement_payload": {
                    "frame_id": fid,
                    "origin": origin,
                    "rotation": cg.get("rotation") or {},
                    "shapes": shapes,
                    "unit": unit,
                    "stage": "design",
                },
            })
        else:
            missing = []
            if ent.get("kind") != "equipment":
                missing.append(f"unsupported_kind:{ent.get('kind')}")
            if not isinstance(unit, str) or not unit.strip():
                missing.append("unit")
            if not isinstance(fid, str) or fid not in frames:
                missing.append("frame_id")
            if meaning != "equipment_envelope" or origin is None or shapes is None:
                missing.append("geometric_meaning_or_shapes")
            plan.append({
                "entity_id": eid,
                "outcome": "import_debt",
                "source_field": src_key,
                "debt_id": f"import_debt.spatial_mig_{eid.replace('.', '_')}",
                "reason": f"Ambiguous legacy {src_key} cannot be safely converted without guessing (missing: {', '.join(missing)})",
                "source_passage": {
                    "doc_id": default_doc_id,
                    "span_text": f"Legacy {src_key} on {eid}: keys={sorted(cg.keys())}",
                },
            })
    return plan
