"""v3 Slice 2 stamped SVG P&ID renderer, Line List, and Instrument Index (stdlib only)."""
import html
import json

from .core import SotError
from .pid_graph import entity_tag, get_sheet_objects, is_pid_deleted, resolve_line_spec
from .pid_layout import (
    check_sheet_fit,
    object_display_label,
    wrap_label_lines,
)
from .views_v3 import _stamp_md_header, build_stamp, resolve_view_state


def _esc(val):
    return html.escape(str(val or ""), quote=True)


def _milestone_for_stamp(st, stamp):
    """Return matching milestone label if a milestone.labeled record pins this baseline/seq."""
    milestones = st.get("v3_milestones") or {}
    bl = stamp.get("baseline_id")
    seq = stamp.get("event_seq")
    for label, rec in sorted(milestones.items()):
        if bl and rec.get("baseline_id") == bl:
            return label
        if rec.get("event_seq") == seq and rec.get("state_hash") == stamp.get("state_hash"):
            return label
    return None


def _render_equipment_svg(eid, ent, pos, label_lines, fsize):
    x, y = pos["x"], pos["y"]
    w, h = pos.get("width", 80), pos.get("height", 60)
    d = ent.get("data") or {}
    eq_type = str(d.get("equipment_type") or "generic").lower()
    tag = entity_tag(ent) or eid
    parts = [f'  <g id="{_esc(eid)}" class="pid-equipment" data-tag="{_esc(tag)}">']

    if eq_type == "pump":
        r = min(w, h) / 2.0
        parts.append(f'    <circle cx="{x}" cy="{y}" r="{r:.1f}" fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>')
        parts.append(
            f'    <polygon points="{x - r * 0.4:.1f},{y - r * 0.55:.1f} {x + r * 0.75:.1f},{y:.1f} '
            f'{x - r * 0.4:.1f},{y + r * 0.55:.1f}" fill="none" stroke="#1e293b" stroke-width="1.8"/>'
        )
        parts.append(f'    <line x1="{x:.1f}" y1="{y - r:.1f}" x2="{x + r + 8:.1f}" y2="{y - r:.1f}" stroke="#1e293b" stroke-width="2.2"/>')
    elif eq_type in ("vessel", "column", "tank"):
        rx = min(w / 2.0, 22.0)
        parts.append(
            f'    <rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{rx:.1f}" ry="{rx:.1f}" fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>'
        )
    elif eq_type == "exchanger":
        r = min(w, h) / 2.0
        parts.append(f'    <circle cx="{x}" cy="{y}" r="{r:.1f}" fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>')
        parts.append(
            f'    <polyline points="{x - r:.1f},{y:.1f} {x - r * 0.35:.1f},{y - r * 0.4:.1f} '
            f'{x + r * 0.35:.1f},{y + r * 0.4:.1f} {x + r:.1f},{y:.1f}" fill="none" stroke="#1e293b" stroke-width="1.8"/>'
        )
    else:
        parts.append(
            f'    <rect x="{x - w / 2:.1f}" y="{y - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="#f8fafc" stroke="#1e293b" stroke-width="2.2"/>'
        )

    nozzles = d.get("nozzles") or []
    for n_idx, nz in enumerate(nozzles):
        pid = str(nz.get("port_id") or f"N{n_idx + 1}")
        side = str(nz.get("side") or ("left" if n_idx == 0 else "right")).lower()
        nx = (x - w / 2.0 - 6) if side == "left" else (x + w / 2.0 + 6)
        ny = y + (n_idx // 2) * 16
        parts.append(f'    <line x1="{nx - 4:.1f}" y1="{ny:.1f}" x2="{nx + 4:.1f}" y2="{ny:.1f}" stroke="#475569" stroke-width="2"/>')
        parts.append(f'    <text x="{nx:.1f}" y="{ny - 5:.1f}" font-size="9" text-anchor="middle" fill="#475569">{_esc(pid)}</text>')

    lb = pos.get("label_box") or {}
    lx = x + float(lb.get("dx") or 0)
    ly = y + float(lb.get("dy") or -(h / 2.0 + 22))
    for i, line in enumerate(label_lines):
        dy = (i - (len(label_lines) - 1) / 2.0) * (fsize * 1.25)
        parts.append(
            f'    <text x="{lx:.1f}" y="{ly + dy:.1f}" font-size="{fsize}" font-weight="600" '
            f'text-anchor="middle" fill="#0f172a">{_esc(line)}</text>'
        )
    parts.append("  </g>")
    return "\n".join(parts)


def _render_valve_svg(eid, ent, pos, label_lines, fsize):
    x, y = pos["x"], pos["y"]
    w, h = pos.get("width", 36), pos.get("height", 26)
    d = ent.get("data") or {}
    vtype = str(d.get("valve_type") or "gate").lower()
    tag = entity_tag(ent) or eid
    hw, hh = w / 2.0, h / 2.0
    parts = [f'  <g id="{_esc(eid)}" class="pid-valve" data-tag="{_esc(tag)}" data-valve-type="{_esc(vtype)}">']
    parts.append(
        f'    <polygon points="{x - hw:.1f},{y - hh:.1f} {x:.1f},{y:.1f} {x - hw:.1f},{y + hh:.1f}" '
        f'fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>'
    )
    parts.append(
        f'    <polygon points="{x + hw:.1f},{y - hh:.1f} {x:.1f},{y:.1f} {x + hw:.1f},{y + hh:.1f}" '
        f'fill="#ffffff" stroke="#0f172a" stroke-width="1.8"/>'
    )
    if vtype == "control":
        parts.append(f'    <line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y - hh - 14:.1f}" stroke="#0f172a" stroke-width="1.6"/>')
        parts.append(f'    <path d="M {x - 12:.1f},{y - hh - 14:.1f} A 12,10 0 0,1 {x + 12:.1f},{y - hh - 14:.1f} Z" fill="#e2e8f0" stroke="#0f172a" stroke-width="1.5"/>')
    lb = pos.get("label_box") or {}
    lx = x + float(lb.get("dx") or 0)
    ly = y + float(lb.get("dy") or (hh + 18))
    for i, line in enumerate(label_lines):
        dy = (i - (len(label_lines) - 1) / 2.0) * (fsize * 1.25)
        parts.append(
            f'    <text x="{lx:.1f}" y="{ly + dy:.1f}" font-size="{fsize}" text-anchor="middle" fill="#0f172a">{_esc(line)}</text>'
        )
    parts.append("  </g>")
    return "\n".join(parts)


def _render_instrument_svg(eid, ent, pos, label_lines, fsize):
    x, y = pos["x"], pos["y"]
    r = min(pos.get("width", 44), pos.get("height", 44)) / 2.0
    d = ent.get("data") or {}
    fn = str(d.get("function") or "transmitter").lower()
    tag = entity_tag(ent) or eid
    parts = [f'  <g id="{_esc(eid)}" class="pid-instrument" data-tag="{_esc(tag)}">']
    parts.append(f'    <circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#ffffff" stroke="#0369a1" stroke-width="1.8"/>')
    if fn in ("controller", "indicator_controller"):
        parts.append(f'    <line x1="{x - r:.1f}" y1="{y:.1f}" x2="{x + r:.1f}" y2="{y:.1f}" stroke="#0369a1" stroke-width="1.2"/>')
    parts.append(f'    <text x="{x:.1f}" y="{y + 4:.1f}" font-size="10" font-weight="600" text-anchor="middle" fill="#0369a1">{_esc(tag)}</text>')
    lb = pos.get("label_box") or {}
    lx = x + float(lb.get("dx") or 0)
    ly = y + float(lb.get("dy") or -(r + 12))
    for i, line in enumerate(label_lines):
        dy = (i - (len(label_lines) - 1) / 2.0) * (fsize * 1.25)
        parts.append(
            f'    <text x="{lx:.1f}" y="{ly + dy:.1f}" font-size="{fsize}" text-anchor="middle" fill="#0369a1">{_esc(line)}</text>'
        )
    parts.append("  </g>")
    return "\n".join(parts)


def render_pid_svg(st, sheet_id, view_id=None, baseline_id=None, milestone_label=None, mdoc=None, strict_fit=False, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped SVG P&ID view from the store connectivity graph and persisted layout hints."""
    vid = view_id or f"view.pid.{sheet_id.lower()}"
    render_st, res_bl, res_ms = resolve_view_state(st, baseline_id=baseline_id, milestone_label=milestone_label)
    stamp = build_stamp(st, vid, "pid_sheet", baseline_id=res_bl, milestone_label=res_ms, mdoc=mdoc)
    st = render_st

    fit = check_sheet_fit(st, sheet_id)
    if strict_fit and not fit["ok"]:
        summary = "; ".join(i.get("message", i.get("kind", "")) for i in fit["issues"][:5])
        raise SotError(f"[INV-05.render_fit_failed] cannot release '{sheet_id}': {summary}")

    lay = (st.get("v3_layout_hints") or {}).get(sheet_id) or {}
    sw = int(lay.get("sheet_width") or 1200)
    sh = int(lay.get("sheet_height") or 800)
    margin = int(lay.get("margin") or 40)
    placed_objs = lay.get("objects") or {}
    placed_routes = lay.get("routes") or {}
    sheet_objs = get_sheet_objects(st, sheet_id)

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f"<!-- SOT_STAMP_JSON: {json.dumps(stamp, sort_keys=True, ensure_ascii=False)} -->",
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{sw}" height="{sh}" viewBox="0 0 {sw} {sh}" font-family="Helvetica, Arial, sans-serif">',
        f'  <rect x="0" y="0" width="{sw}" height="{sh}" fill="#ffffff"/>',
        f'  <rect x="{margin / 2:.0f}" y="{margin / 2:.0f}" width="{sw - margin}" height="{sh - margin}" fill="none" stroke="#334155" stroke-width="1.5"/>',
        '  <defs><marker id="flow-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#0f172a"/></marker></defs>',
    ]

    for eid, ent in sorted(sheet_objs.items()):
        if ent.get("kind") != "process_line":
            continue
        r = placed_routes.get(eid)
        if not r or not r.get("waypoints"):
            continue
        pts = " ".join(f"{p[0]},{p[1]}" for p in r["waypoints"])
        label = object_display_label(st, eid, ent)
        lb = r.get("label_box") or {}
        fsize = float(lb.get("font_size") or 11)
        lines, _, _ = wrap_label_lines(label, lb.get("max_width", 180), lb.get("max_lines", 1), fsize)
        lx, ly = float(lb.get("x") or 0), float(lb.get("y") or 0)
        svg.append(f'  <g id="{_esc(eid)}" class="pid-line" data-tag="{_esc(entity_tag(ent) or eid)}">')
        svg.append(f'    <polyline points="{pts}" fill="none" stroke="#0f172a" stroke-width="2.6" marker-end="url(#flow-arrow)"/>')
        for i, ln in enumerate(lines):
            dy = (i - (len(lines) - 1) / 2.0) * (fsize * 1.25)
            svg.append(f'    <text x="{lx:.1f}" y="{ly + dy:.1f}" font-size="{fsize}" text-anchor="middle" fill="#0f172a">{_esc(ln)}</text>')
        svg.append("  </g>")

    _ents = st.get("entities") or {}
    for cid, conn in sorted((st.get("v3_connections") or {}).items()):
        fo, to = conn.get("from_object"), conn.get("to_object")
        if is_pid_deleted(_ents.get(fo)) or is_pid_deleted(_ents.get(to)):
            continue
        ctype = conn.get("connection_type")
        if ctype == "process":
            continue
        p1 = placed_objs.get(fo)
        p2 = placed_objs.get(to)
        if not p1 and fo in placed_routes and placed_routes[fo].get("waypoints"):
            wps = placed_routes[fo]["waypoints"]
            p1 = {"x": (wps[0][0] + wps[-1][0]) / 2.0, "y": (wps[0][1] + wps[-1][1]) / 2.0}
        if not p2 and to in placed_routes and placed_routes[to].get("waypoints"):
            wps = placed_routes[to]["waypoints"]
            p2 = {"x": (wps[0][0] + wps[-1][0]) / 2.0, "y": (wps[0][1] + wps[-1][1]) / 2.0}
        if p1 and p2:
            dash = ' stroke-dasharray="6,4"' if ctype == "signal" else ""
            stroke = "#0369a1" if ctype == "signal" else "#475569"
            svg.append(
                f'  <line id="{_esc(cid)}" class="pid-conn-{_esc(ctype)}" x1="{p1["x"]:.1f}" y1="{p1["y"]:.1f}" '
                f'x2="{p2["x"]:.1f}" y2="{p2["y"]:.1f}" stroke="{stroke}" stroke-width="1.4"{dash}/>'
            )

    for eid, ent in sorted(sheet_objs.items()):
        kind = ent.get("kind")
        if kind not in ("equipment", "valve", "instrument"):
            continue
        pos = placed_objs.get(eid)
        if not pos:
            continue
        label = object_display_label(st, eid, ent)
        lb = pos.get("label_box") or {}
        fsize = float(lb.get("font_size") or (12 if kind == "equipment" else 11))
        lines, _, _ = wrap_label_lines(label, lb.get("max_width", 140), lb.get("max_lines", 1), fsize)
        if kind == "equipment":
            svg.append(_render_equipment_svg(eid, ent, pos, lines, fsize))
        elif kind == "valve":
            svg.append(_render_valve_svg(eid, ent, pos, lines, fsize))
        else:
            svg.append(_render_instrument_svg(eid, ent, pos, lines, fsize))

    tb_w, tb_h = 370, 96
    tb_x, tb_y = sw - margin / 2 - tb_w, sh - margin / 2 - tb_h
    ms_lbl = stamp.get("milestone_label")
    ms_st = stamp.get("milestone_status")
    ch_since = stamp.get("changes_since_milestone")
    if ms_lbl and ms_st == "CHANGES_SINCE":
        rev_lbl = f"{ms_lbl} (+{ch_since} changes since)"
    elif ms_lbl:
        rev_lbl = ms_lbl
    else:
        rev_lbl = stamp["status"]
    fit_lbl = "PASS" if fit["ok"] else "NEEDS LAYOUT"
    bl_lbl = stamp["baseline_id"] or "@head"
    h_pref = str(stamp["state_hash"])[:22]
    svg.extend([
        '  <g id="sot-title-block" class="pid-title-block">',
        f'    <rect x="{tb_x:.1f}" y="{tb_y:.1f}" width="{tb_w}" height="{tb_h}" fill="#f8fafc" stroke="#334155" stroke-width="1.5"/>',
        f'    <text x="{tb_x + 10:.1f}" y="{tb_y + 20:.1f}" font-size="13" font-weight="700" fill="#0f172a">P&amp;ID Sheet: {_esc(sheet_id)}</text>',
        f'    <text x="{tb_x + 10:.1f}" y="{tb_y + 38:.1f}" font-size="10" fill="#334155">Store: {_esc(stamp["store_id"])} | View: {_esc(vid)}</text>',
        f'    <text x="{tb_x + 10:.1f}" y="{tb_y + 54:.1f}" font-size="10" fill="#334155">Status/Milestone: {_esc(rev_lbl)} | Baseline: {_esc(bl_lbl)}</text>',
        f'    <text x="{tb_x + 10:.1f}" y="{tb_y + 70:.1f}" font-size="10" fill="#334155">Event Seq: {stamp["event_seq"]} | Hash: {_esc(h_pref)}...</text>',
        f'    <text x="{tb_x + 10:.1f}" y="{tb_y + 86:.1f}" font-size="9" fill="#64748b">Generated view (non-authoritative) | Fit: {fit_lbl}</text>',
        "  </g>",
        "</svg>",
        "",
    ])
    svg_text = "\n".join(svg)
    payload = {
        "stamp": stamp,
        "sheet_id": sheet_id,
        "object_count": len(sheet_objs),
        "fit": fit,
    }
    return svg_text, payload


def render_line_list(st, view_id="view.line_list", baseline_id=None, milestone_label=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped Line List from the single connectivity graph with dereferenced line_spec properties."""
    render_st, res_bl, res_ms = resolve_view_state(st, baseline_id=baseline_id, milestone_label=milestone_label)
    stamp = build_stamp(st, view_id, "line_list", baseline_id=res_bl, milestone_label=res_ms, mdoc=mdoc)
    ents = render_st.get("entities") or {}
    rows = []
    for lid, ent in sorted(ents.items()):
        if ent.get("kind") != "process_line" or is_pid_deleted(ent):
            continue
        d = ent.get("data") or {}
        spec_id, spec_data = resolve_line_spec(render_st, ent)
        rows.append({
            "id": lid,
            "line_number": entity_tag(ent) or lid,
            "sheet_id": d.get("sheet_id") or "",
            "from": f"{d.get('from_object', '')}:{d.get('from_port', '')}",
            "to": f"{d.get('to_object', '')}:{d.get('to_port', '')}",
            "nominal_size": d.get("nominal_size") or "",
            "fluid_service": d.get("fluid_service") or "",
            "line_spec_id": spec_id or "",
            "class_code": spec_data.get("class_code") or "",
            "material": spec_data.get("material") or "",
            "pressure_rating": spec_data.get("pressure_rating") or "",
        })
    payload = {"stamp": stamp, "lines": rows, "count": len(rows)}
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload
    lines = [f"# Line List — {stamp['store_id']}", "", _stamp_md_header(stamp)]
    lines.append("| Line Number | Sheet | From | To | Size | Service | Spec Class | Material | Rating |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        lines.append(
            f"| `{r['line_number']}` | {r['sheet_id']} | `{r['from']}` | `{r['to']}` | "
            f"{r['nominal_size']} | {r['fluid_service']} | {r['class_code']} | {r['material']} | {r['pressure_rating']} |"
        )
    lines.append("")
    return "\n".join(lines), payload


def render_instrument_index(st, view_id="view.instrument_index", baseline_id=None, milestone_label=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped Instrument Index from the single connectivity graph."""
    render_st, res_bl, res_ms = resolve_view_state(st, baseline_id=baseline_id, milestone_label=milestone_label)
    stamp = build_stamp(st, view_id, "instrument_index", baseline_id=res_bl, milestone_label=res_ms, mdoc=mdoc)
    ents = render_st.get("entities") or {}
    rows = []
    for iid, ent in sorted(ents.items()):
        if ent.get("kind") != "instrument" or is_pid_deleted(ent):
            continue
        d = ent.get("data") or {}
        ct = d.get("connected_to")
        tap = f"{ct.get('object_id', '')}:{ct.get('port_id', '')}" if isinstance(ct, dict) else str(ct or "")
        rows.append({
            "id": iid,
            "tag": entity_tag(ent) or iid,
            "sheet_id": d.get("sheet_id") or "",
            "function": d.get("function") or "",
            "measured_variable": d.get("measured_variable") or "",
            "connected_to": tap,
            "loop_ref": d.get("loop_ref") or "",
        })
    payload = {"stamp": stamp, "instruments": rows, "count": len(rows)}
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload
    lines = [f"# Instrument Index — {stamp['store_id']}", "", _stamp_md_header(stamp)]
    lines.append("| Tag | Sheet | Function | Variable | Connected To | Loop |")
    lines.append("|---|---|---|---|---|---|")
    for r in rows:
        lines.append(
            f"| `{r['tag']}` | {r['sheet_id']} | {r['function']} | {r['measured_variable']} | `{r['connected_to']}` | `{r['loop_ref']}` |"
        )
    lines.append("")
    return "\n".join(lines), payload
