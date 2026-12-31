"""v3 Slice 2 persisted P&ID layout hints, deterministic font-metric render-fit checks, and layout task builder (stdlib only)."""
import copy
import math

from .core import SotError
from .pid_graph import entity_tag, get_sheet_objects, resolve_line_spec

# Deterministic sans-serif character advance widths in em units (Helvetica/Arial-like).
_NARROW_CHARS = frozenset("ilIj1|!.,:;'`()[]")
_MEDIUM_NARROW = frozenset("ftjr-/\\ ")
_WIDE_UPPER = frozenset("MWQGO")
_WIDE_LOWER = frozenset("mw")


def measure_text_width(text, font_size=12.0):
    """Deterministic proportional text width in points/px for render-fit checks."""
    s = str(text or "")
    total_em = 0.0
    for ch in s:
        if ch in _WIDE_UPPER:
            total_em += 0.96
        elif ch in _WIDE_LOWER:
            total_em += 0.82
        elif ch in _NARROW_CHARS:
            total_em += 0.30
        elif ch in _MEDIUM_NARROW:
            total_em += 0.36
        elif ch.isupper():
            total_em += 0.70
        elif ch.isdigit():
            total_em += 0.56
        elif ch.islower():
            total_em += 0.52
        else:
            total_em += 0.58
    return round(total_em * float(font_size), 2)


def wrap_label_lines(text, max_width, max_lines=1, font_size=12.0):
    """Wrap text into at most max_lines lines; return (lines, widest_pt, overflow_pt)."""
    s = str(text or "").strip()
    if not s:
        return [""], 0.0, 0.0
    max_lines = max(1, int(max_lines))
    max_width = float(max_width)
    if max_lines == 1:
        w = measure_text_width(s, font_size)
        return [s], w, round(max(0.0, w - max_width), 2)

    words = s.split()
    lines = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip() if cur else w
        if cur and measure_text_width(cand, font_size) > max_width and len(lines) + 1 < max_lines:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    widest = max((measure_text_width(ln, font_size) for ln in lines), default=0.0)
    return lines, round(widest, 2), round(max(0.0, widest - max_width), 2)


def object_display_label(st, eid, ent):
    """Return the primary rendered label string for a P&ID object."""
    kind = ent.get("kind")
    d = ent.get("data") or {}
    tag = entity_tag(ent) or eid
    if kind == "equipment":
        name = str(d.get("display_name") or "").strip()
        return name if name else tag
    if kind == "process_line":
        spec_id, spec_data = resolve_line_spec(st, ent)
        cls = spec_data.get("class_code") or ""
        size = d.get("nominal_size") or ""
        if cls and cls not in tag:
            return f"{tag} ({cls})"
        if size and str(size) not in tag:
            return f"{size}-{tag}"
        return tag
    if kind == "valve":
        fp = str(d.get("fail_position") or "").strip()
        if fp and fp.lower() != "none":
            return f"{tag} ({fp})"
        return tag
    return tag


def generate_initial_layout(st, sheet_id, sheet_width=1200, sheet_height=800, margin=40):
    """Deterministically generate initial layout hints ONCE for all objects on sheet_id, keyed by stable object ID."""
    sheet_objs = get_sheet_objects(st, sheet_id)
    equips = [(eid, e) for eid, e in sheet_objs.items() if e.get("kind") == "equipment"]
    valves = [(eid, e) for eid, e in sheet_objs.items() if e.get("kind") == "valve"]
    insts = [(eid, e) for eid, e in sheet_objs.items() if e.get("kind") == "instrument"]
    lines = [(eid, e) for eid, e in sheet_objs.items() if e.get("kind") == "process_line"]

    objects = {}
    routes = {}

    # 1. Place equipment horizontally across the main process row
    n_eq = max(1, len(equips))
    usable_w = sheet_width - 2 * margin - 200
    step_x = max(240, int(usable_w / max(1, n_eq)))
    base_y = int(sheet_height * 0.50)
    for idx, (eid, ent) in enumerate(equips):
        eq_type = str((ent.get("data") or {}).get("equipment_type") or "generic").lower()
        w, h = (70, 70) if eq_type == "pump" else (90, 120) if eq_type in ("vessel", "column", "tank") else (84, 64)
        x = margin + 120 + idx * step_x
        y = base_y
        objects[eid] = {
            "x": x,
            "y": y,
            "width": w,
            "height": h,
            "orientation": 0,
            "label_box": {
                "dx": 0,
                "dy": -(h // 2 + 26),
                "max_width": 170,
                "max_lines": 1,
                "font_size": 12,
            },
        }

    # 2. Place process lines with orthogonal waypoints between from_object and to_object
    for idx, (lid, ent) in enumerate(lines):
        d = ent.get("data") or {}
        fo = d.get("from_object")
        to = d.get("to_object")
        if fo in objects and to in objects:
            fx = objects[fo]["x"] + objects[fo]["width"] // 2
            fy = objects[fo]["y"]
            tx = objects[to]["x"] - objects[to]["width"] // 2
            ty = objects[to]["y"]
            if abs(fy - ty) < 4:
                wps = [[fx, fy], [tx, ty]]
            else:
                mx = (fx + tx) // 2
                wps = [[fx, fy], [mx, fy], [mx, ty], [tx, ty]]
            lx = (fx + tx) // 2
            ly = min(fy, ty) - 24 - (idx % 2) * 18
        else:
            fx = margin + 100 + idx * 180
            fy = base_y + 110 + (idx % 2) * 45
            tx = fx + 150
            wps = [[fx, fy], [tx, fy]]
            lx = (fx + tx) // 2
            ly = fy - 18
        routes[lid] = {
            "waypoints": wps,
            "label_box": {
                "x": lx,
                "y": ly,
                "max_width": 180,
                "max_lines": 1,
                "font_size": 11,
            },
        }

    # 3. Place valves inline along their referenced line (or spaced below)
    valves_by_line = {}
    for vid, ent in valves:
        lref = (ent.get("data") or {}).get("line_ref") or ""
        valves_by_line.setdefault(lref, []).append((vid, ent))

    for lref, vlist in valves_by_line.items():
        if lref in routes and len(routes[lref]["waypoints"]) >= 2:
            p0 = routes[lref]["waypoints"][0]
            p1 = routes[lref]["waypoints"][-1]
            for i, (vid, _ent) in enumerate(vlist):
                frac = (i + 1) / float(len(vlist) + 1)
                vx = int(p0[0] + (p1[0] - p0[0]) * frac)
                vy = int(p0[1] + (p1[1] - p0[1]) * frac)
                objects[vid] = {
                    "x": vx,
                    "y": vy,
                    "width": 36,
                    "height": 26,
                    "orientation": 0,
                    "label_box": {
                        "dx": 0,
                        "dy": 32,
                        "max_width": 120,
                        "max_lines": 1,
                        "font_size": 11,
                    },
                }
        else:
            for i, (vid, _ent) in enumerate(vlist):
                vx = margin + 180 + i * 140
                vy = base_y + 150
                objects[vid] = {
                    "x": vx,
                    "y": vy,
                    "width": 36,
                    "height": 26,
                    "orientation": 0,
                    "label_box": {
                        "dx": 0,
                        "dy": 32,
                        "max_width": 120,
                        "max_lines": 1,
                        "font_size": 11,
                    },
                }

    # 4. Place instruments above their tapped line/equipment (staggered so no collisions)
    for idx, (iid, ent) in enumerate(insts):
        d = ent.get("data") or {}
        ct = d.get("connected_to")
        target_id = ct.get("object_id") if isinstance(ct, dict) else (ct if isinstance(ct, str) else None)
        if target_id in routes and routes[target_id]["waypoints"]:
            wps = routes[target_id]["waypoints"]
            ax = (wps[0][0] + wps[-1][0]) // 2 + (idx % 3 - 1) * 75
            ay = min(wps[0][1], wps[-1][1]) - 115 - (idx // 3) * 70
        elif target_id in objects:
            ax = objects[target_id]["x"] + (idx % 3 - 1) * 75
            ay = objects[target_id]["y"] - 140 - (idx // 3) * 70
        else:
            ax = margin + 160 + idx * 130
            ay = margin + 110
        objects[iid] = {
            "x": int(ax),
            "y": int(ay),
            "width": 44,
            "height": 44,
            "orientation": 0,
            "label_box": {
                "dx": 0,
                "dy": -36,
                "max_width": 110,
                "max_lines": 1,
                "font_size": 11,
            },
        }

    return {
        "sheet_id": sheet_id,
        "sheet_width": int(sheet_width),
        "sheet_height": int(sheet_height),
        "margin": int(margin),
        "objects": objects,
        "routes": routes,
    }


def _aabb_overlap(a, b):
    """Return overlap area (>0) if two AABBs (x1, y1, x2, y2) intersect strictly, else 0.0."""
    ix = min(a[2], b[2]) - max(a[0], b[0])
    iy = min(a[3], b[3]) - max(a[1], b[1])
    if ix > 0.5 and iy > 0.5:
        return round(ix * iy, 2)
    return 0.0


def check_sheet_fit(st, sheet_id):
    """Deterministic render-fit check: unplaced objects, label overflow, collisions, and sheet bounds."""
    sheet_objs = get_sheet_objects(st, sheet_id)
    lay = (st.get("v3_layout_hints") or {}).get(sheet_id)
    issues = []

    if not lay:
        for oid, ent in sorted(sheet_objs.items()):
            if ent.get("kind") == "control_loop":
                continue
            issues.append({
                "kind": "unplaced_object",
                "object_id": oid,
                "entity_kind": ent.get("kind"),
                "message": f"sheet '{sheet_id}' has no persisted layout hints; '{oid}' needs placement",
            })
        return {
            "ok": len(issues) == 0,
            "needs_agent_layout": len(issues) > 0,
            "sheet_id": sheet_id,
            "issue_count": len(issues),
            "issues": issues,
        }

    sw = float(lay.get("sheet_width") or 1200)
    sh = float(lay.get("sheet_height") or 800)
    margin = float(lay.get("margin") or 40)
    placed_objs = lay.get("objects") or {}
    placed_routes = lay.get("routes") or {}

    symbol_boxes = {}
    label_boxes = {}

    for oid, ent in sorted(sheet_objs.items()):
        kind = ent.get("kind")
        if kind == "control_loop":
            continue
        label_text = object_display_label(st, oid, ent)

        if kind == "process_line":
            r = placed_routes.get(oid)
            if not isinstance(r, dict) or not r.get("waypoints"):
                issues.append({
                    "kind": "unplaced_object",
                    "object_id": oid,
                    "entity_kind": kind,
                    "message": f"process_line '{oid}' on '{sheet_id}' has no persisted route",
                })
                continue
            lb = r.get("label_box") or {}
            max_w = float(lb.get("max_width") or 180)
            max_l = int(lb.get("max_lines") or 1)
            fsize = float(lb.get("font_size") or 11)
            lines, widest, overflow = wrap_label_lines(label_text, max_w, max_l, fsize)
            if overflow > 0:
                issues.append({
                    "kind": "label_overflow",
                    "object_id": oid,
                    "label_text": label_text,
                    "measured_width_pt": widest,
                    "max_width_pt": max_w,
                    "overflow_pt": overflow,
                    "message": f"line '{oid}' label '{label_text}' overflows box by +{overflow} pt",
                })
            lx = float(lb.get("x") or 0)
            ly = float(lb.get("y") or 0)
            lh = len(lines) * (fsize * 1.25)
            label_boxes[oid] = (lx - widest / 2.0, ly - lh / 2.0, lx + widest / 2.0, ly + lh / 2.0)
            continue

        obj = placed_objs.get(oid)
        if not isinstance(obj, dict) or "x" not in obj or "y" not in obj:
            issues.append({
                "kind": "unplaced_object",
                "object_id": oid,
                "entity_kind": kind,
                "message": f"{kind} '{oid}' on '{sheet_id}' has no persisted layout position",
            })
            continue

        x = float(obj["x"])
        y = float(obj["y"])
        w = float(obj.get("width") or 60)
        h = float(obj.get("height") or 50)
        sbox = (x - w / 2.0, y - h / 2.0, x + w / 2.0, y + h / 2.0)
        symbol_boxes[oid] = sbox
        if sbox[0] < margin or sbox[1] < margin or sbox[2] > sw - margin or sbox[3] > sh - margin:
            issues.append({
                "kind": "out_of_bounds",
                "object_id": oid,
                "box": [round(v, 1) for v in sbox],
                "sheet_bounds": [margin, margin, sw - margin, sh - margin],
                "message": f"symbol '{oid}' extends outside sheet '{sheet_id}' printable bounds",
            })

        lb = obj.get("label_box") or {}
        max_w = float(lb.get("max_width") or 140)
        max_l = int(lb.get("max_lines") or 1)
        fsize = float(lb.get("font_size") or 12)
        lines, widest, overflow = wrap_label_lines(label_text, max_w, max_l, fsize)
        if overflow > 0:
            issues.append({
                "kind": "label_overflow",
                "object_id": oid,
                "label_text": label_text,
                "measured_width_pt": widest,
                "max_width_pt": max_w,
                "overflow_pt": overflow,
                "message": f"object '{oid}' label '{label_text}' overflows box by +{overflow} pt",
            })
        lx = x + float(lb.get("dx") or 0)
        ly = y + float(lb.get("dy") or -(h / 2.0 + 22))
        lh = len(lines) * (fsize * 1.25)
        lbox = (lx - widest / 2.0, ly - lh / 2.0, lx + widest / 2.0, ly + lh / 2.0)
        label_boxes[oid] = lbox
        if lbox[0] < margin or lbox[1] < margin or lbox[2] > sw - margin or lbox[3] > sh - margin:
            issues.append({
                "kind": "out_of_bounds",
                "object_id": oid,
                "box": [round(v, 1) for v in lbox],
                "sheet_bounds": [margin, margin, sw - margin, sh - margin],
                "message": f"label for '{oid}' extends outside sheet '{sheet_id}' printable bounds",
            })

    # Collision checks: label vs label and label vs other object's symbol
    l_ids = sorted(label_boxes.keys())
    for i, aid in enumerate(l_ids):
        for bid in l_ids[i + 1:]:
            area = _aabb_overlap(label_boxes[aid], label_boxes[bid])
            if area > 0:
                issues.append({
                    "kind": "label_collision",
                    "object_id": aid,
                    "collides_with": bid,
                    "overlap_area_pt2": area,
                    "message": f"label '{aid}' collides with label '{bid}' (overlap {area} pt^2)",
                })
        for sid, sbox in sorted(symbol_boxes.items()):
            if sid == aid:
                continue
            area = _aabb_overlap(label_boxes[aid], sbox)
            if area > 0:
                issues.append({
                    "kind": "label_collision",
                    "object_id": aid,
                    "collides_with": sid,
                    "overlap_area_pt2": area,
                    "message": f"label '{aid}' collides with symbol '{sid}' (overlap {area} pt^2)",
                })

    return {
        "ok": len(issues) == 0,
        "needs_agent_layout": len(issues) > 0,
        "sheet_id": sheet_id,
        "issue_count": len(issues),
        "issues": issues,
    }


def build_layout_updated_event(
    sheet_id,
    objects_patch=None,
    routes_patch=None,
    sheet_dims=None,
    remove_objects=None,
    remove_routes=None,
    role="contributor",
    actor="agent",
    rationale="update P&ID sheet layout hints",
    evidence=None,
):
    """Build a presentation-only layout.updated event (exempt from engineering CRs)."""
    payload = {"sheet_id": sheet_id, "presentation_only": True}
    if sheet_dims:
        for k in ("sheet_width", "sheet_height", "margin"):
            if k in sheet_dims and sheet_dims[k] is not None:
                payload[k] = int(sheet_dims[k])
    if objects_patch is not None:
        payload["objects"] = copy.deepcopy(objects_patch)
    if routes_patch is not None:
        payload["routes"] = copy.deepcopy(routes_patch)
    if remove_objects:
        payload["remove_objects"] = list(remove_objects)
    if remove_routes:
        payload["remove_routes"] = list(remove_routes)
    ev = {
        "type": "layout.updated",
        "subject": f"layout.{sheet_id}",
        "role": role,
        "actor": actor,
        "rationale": rationale,
        "status": "Preliminary",
        "payload": payload,
    }
    if evidence:
        ev["evidence"] = list(evidence)
    return ev


def _fit_problem_key(sheet_id, issue):
    """Stable deterministic fingerprint for a single fit-check problem."""
    kind = str(issue.get("kind") or "unknown")
    oid = str(issue.get("object_id") or "")
    other = str(issue.get("collides_with") or "")
    if kind == "label_collision" and other:
        a, b = sorted((oid, other))
        return f"{sheet_id}:{kind}:{a}:{b}"
    return f"{sheet_id}:{kind}:{oid}"


def build_layout_task_events(st, sheet_id, fit_report, role="contributor", actor="renderer"):
    """Build distinct issue.raised events per distinct fit problem; reuse open issue IDs only for the same unresolved problem."""
    if fit_report.get("ok"):
        return [], []
    issues = fit_report.get("issues") or []
    existing_issues = st.get("issues") or []
    used_ids = set()
    open_by_key = {}
    for iss in existing_issues:
        if not isinstance(iss, dict):
            continue
        iid = iss.get("id")
        if iid:
            used_ids.add(iid)
        if iss.get("state") != "resolved":
            summ = str(iss.get("summary") or "")
            if "[key:" in summ:
                kpart = summ.split("[key:", 1)[1].split("]", 1)[0].strip()
                if kpart:
                    open_by_key[kpart] = iid

    grouped = {}
    for it in issues:
        pk = _fit_problem_key(sheet_id, it)
        grouped.setdefault(pk, []).append(it)

    new_events = []
    reused = []
    idx = 1
    prefix = f"issue.layout.{sheet_id.lower()}."
    for pk in sorted(grouped.keys()):
        group = grouped[pk]
        if pk in open_by_key:
            reused.append({"issue_id": open_by_key[pk], "problem_key": pk})
            continue
        while f"{prefix}{idx:03d}" in used_ids:
            idx += 1
        issue_id = f"{prefix}{idx:03d}"
        used_ids.add(issue_id)
        targets = sorted({i.get("object_id") for i in group if i.get("object_id")})
        summary = "; ".join(i.get("message", i.get("kind", "")) for i in group[:3])
        new_events.append({
            "type": "issue.raised",
            "subject": issue_id,
            "role": role,
            "actor": actor,
            "rationale": f"Deterministic render-fit check failed on {sheet_id}: {summary}",
            "status": "Preliminary",
            "payload": {
                "summary": f"Layout task for {sheet_id} [key:{pk}]: {summary}",
                "affects": targets or [f"sheet.{sheet_id}"],
                "severity": "warning",
                "details": {
                    "category": "layout_task",
                    "sheet_id": sheet_id,
                    "problem_key": pk,
                    "target_objects": targets,
                    "fit_issues": copy.deepcopy(group),
                },
            },
        })
    return new_events, reused


def build_layout_task_event(st, sheet_id, fit_report, role="contributor", actor="renderer"):
    """Backwards-compatible helper returning the first new layout task event, or None."""
    evs, _ = build_layout_task_events(st, sheet_id, fit_report, role=role, actor=actor)
    return evs[0] if evs else None
