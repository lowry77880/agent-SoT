"""Phase 5 Slice 1: Stamped Plan and Isometric SVG + table spatial view renderer (stdlib only)."""
import html
import json
import math

from .core import compute_state_hash, load_events, now_iso
from .pid_graph import is_pid_deleted
from .spatial_checks import derive_equipment_world, derive_route_world, derive_zone_world, run_all_spatial_checks
from .views_v3 import _latest_milestone, _store_id

_COS30 = math.cos(math.radians(30.0))
_SIN30 = math.sin(math.radians(30.0))


def _project(pt, kind):
    x, y, z = pt[0], pt[1], pt[2]
    if kind == "iso":
        return ((x - y) * _COS30, -(x + y) * _SIN30 + z)
    return (x, y)


def _failed_subjects(check_rep):
    bad = set()
    for r in check_rep.get("results") or []:
        if r.get("status") == "fail":
            if r.get("subject"):
                bad.add(r["subject"])
            for e in r.get("entities") or []:
                bad.add(e)
            if r.get("zone_id"):
                bad.add(r["zone_id"])
            if r.get("entity_id"):
                bad.add(r["entity_id"])
    return bad


def render_spatial_view(st, kind="plan", *, root=None, mdoc=None, baseline_id=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode or (f"baseline:{baseline_id}" if baseline_id else None))
    """Render a stamped Plan or Isometric spatial view as {svg, table_markdown, rows, stamp, checks}."""
    kind = str(kind or "plan").strip().lower()
    if kind not in ("plan", "iso"):
        raise ValueError(f"view kind must be 'plan' or 'iso', got '{kind}'")

    events = load_events()
    event_seq = len(events)
    state_hash = compute_state_hash(st)
    ms = _latest_milestone(st)
    stamp = {
        "store_id": _store_id(st, mdoc),
        "view_type": f"spatial_{kind}",
        "document_class": "geometry_layout",
        "baseline_id": baseline_id,
        "event_seq": event_seq,
        "state_hash": state_hash,
        "milestone_label": ms["label"] if ms else None,
        "rendered_at": now_iso(),
    }

    checks = run_all_spatial_checks(st)
    failed = _failed_subjects(checks)
    ents = st.get("entities") or {}

    eq_items, route_items, zone_items = [], [], []
    pts2d = []

    for eid in sorted(ents):
        ent = ents[eid]
        if is_pid_deleted(ent):
            continue
        k = ent.get("kind")
        if k == "equipment":
            w = derive_equipment_world(st, eid)
            if w.get("aabb"):
                lo, hi = w["aabb"]
                corners = [
                    [lo[0], lo[1], lo[2]], [hi[0], lo[1], lo[2]],
                    [hi[0], hi[1], lo[2]], [lo[0], hi[1], lo[2]],
                    [lo[0], lo[1], hi[2]], [hi[0], lo[1], hi[2]],
                    [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]],
                ]
                proj = [_project(c, kind) for c in corners]
                pts2d.extend(proj)
                eq_items.append((eid, w, proj))
        elif k == "pipe_route":
            w = derive_route_world(st, eid)
            if w.get("segments"):
                seg_pts = []
                for s in w["segments"]:
                    p0, p1 = _project(s["start"], kind), _project(s["end"], kind)
                    pts2d.extend([p0, p1])
                    seg_pts.append((s["segment_id"], p0, p1, s.get("review_status") == "needs_review"))
                route_items.append((eid, w, seg_pts))
        elif k == "reserved_zone":
            w = derive_zone_world(st, eid)
            if w.get("aabb"):
                lo, hi = w["aabb"]
                corners = [[lo[0], lo[1], lo[2]], [hi[0], lo[1], lo[2]], [hi[0], hi[1], hi[2]], [lo[0], hi[1], hi[2]]]
                proj = [_project(c, kind) for c in corners]
                pts2d.extend(proj)
                zone_items.append((eid, w, proj))

    width, height, pad = 800.0, 560.0, 50.0
    if not pts2d:
        pts2d = [(0.0, 0.0), (10.0, 10.0)]
    min_x = min(p[0] for p in pts2d)
    max_x = max(p[0] for p in pts2d)
    min_y = min(p[1] for p in pts2d)
    max_y = max(p[1] for p in pts2d)
    span_x = max(1e-3, max_x - min_x)
    span_y = max(1e-3, max_y - min_y)
    scale = min((width - 2 * pad) / span_x, (height - 2 * pad - 30) / span_y)

    def sx(x):
        return pad + (x - min_x) * scale

    def sy(y):
        return height - pad - 20 - (y - min_y) * scale

    stamp_json = json.dumps(stamp, sort_keys=True, separators=(",", ":"))
    lines = [
        f"<!-- SOT_STAMP_JSON: {stamp_json} -->",
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" viewBox="0 0 {int(width)} {int(height)}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="16" y="24" font-family="monospace" font-size="13" fill="#111">agent-SoT Spatial {kind.upper()} View | seq={event_seq} | hash={state_hash[:12]}</text>',
    ]

    for zid, zw, proj in zone_items:
        is_fail = zid in failed
        stroke = "#d93025" if is_fail else "#f59e0b"
        fill = "rgba(217,48,37,0.12)" if is_fail else "rgba(245,158,11,0.10)"
        xs = [sx(p[0]) for p in proj]
        ys = [sy(p[1]) for p in proj]
        rx, ry, rw, rh = min(xs), min(ys), max(2.0, max(xs) - min(xs)), max(2.0, max(ys) - min(ys))
        lines.append(
            f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-dasharray="5,3" stroke-width="1.5"/>'
        )
        zlabel = html.escape(f"{zid} ({zw.get('zone_type')})")
        lines.append(f'<text x="{rx+3:.1f}" y="{ry+12:.1f}" font-family="monospace" font-size="10" fill="{stroke}">{zlabel}</text>')

    for eid, ew, proj in eq_items:
        is_fail = eid in failed
        stroke = "#d93025" if is_fail else "#1d4ed8"
        fill = "rgba(217,48,37,0.20)" if is_fail else "rgba(29,78,216,0.12)"
        xs = [sx(p[0]) for p in proj]
        ys = [sy(p[1]) for p in proj]
        rx, ry, rw, rh = min(xs), min(ys), max(4.0, max(xs) - min(xs)), max(4.0, max(ys) - min(ys))
        lines.append(
            f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{2.5 if is_fail else 1.5}"/>'
        )
        lines.append(f'<text x="{rx+3:.1f}" y="{ry+13:.1f}" font-family="monospace" font-size="11" fill="{stroke}">{html.escape(eid)}</text>')

    for rid, rw, seg_pts in route_items:
        is_fail = rid in failed
        for seg_id, p0, p1, flagged in seg_pts:
            stroke = "#d93025" if (is_fail or flagged) else "#059669"
            dash = ' stroke-dasharray="4,2"' if flagged else ""
            lines.append(
                f'<line x1="{sx(p0[0]):.1f}" y1="{sy(p0[1]):.1f}" x2="{sx(p1[0]):.1f}" y2="{sy(p1[1]):.1f}" '
                f'stroke="{stroke}" stroke-width="{3.0 if is_fail else 2.0}"{dash}/>'
            )
        mid = seg_pts[0][1]
        label_col = "#d93025" if is_fail else "#065f46"
        lines.append(f'<text x="{sx(mid[0])+4:.1f}" y="{sy(mid[1])-4:.1f}" font-family="monospace" font-size="10" fill="{label_col}">{html.escape(rid)}</text>')

    s = checks.get("summary") or {}
    lines.append(
        f'<text x="16" y="{int(height)-10}" font-family="monospace" font-size="11" fill="#333">'
        f'Checks: pass={s.get("pass",0)} fail={s.get("fail",0)} unknown={s.get("unknown",0)} n/a={s.get("not_applicable",0)}</text>'
    )
    lines.append("</svg>")
    svg = "\n".join(lines) + "\n"

    rows = []
    for eid, ew, _ in eq_items:
        rows.append({
            "kind": "equipment", "id": eid,
            "world_origin_m": [round(x, 4) for x in ew.get("origin_world") or []],
            "status": "FAIL" if eid in failed else "OK",
        })
    for rid, rw, _ in route_items:
        rows.append({
            "kind": "pipe_route", "id": rid,
            "length_m": round(rw.get("centerline_length_m", 0.0), 4),
            "od_m": rw.get("od_m"),
            "insulation_m": rw.get("insulation_m"),
            "status": "FAIL" if rid in failed else "OK",
        })
    for zid, zw, _ in zone_items:
        rows.append({
            "kind": "reserved_zone", "id": zid,
            "zone_type": zw.get("zone_type"),
            "status": "FAIL" if zid in failed else "OK",
        })

    md_lines = [
        f"<!-- SOT_STAMP_JSON: {stamp_json} -->",
        f"# Spatial {kind.upper()} View",
        f"- **Event seq:** {event_seq} | **State hash:** `{state_hash}`",
        "",
        "## Objects",
        "| Kind | ID | Details | Status |",
        "|---|---|---|---|",
    ]
    for r in rows:
        det = json.dumps({k: v for k, v in r.items() if k not in ("kind", "id", "status")}, sort_keys=True)
        md_lines.append(f"| {r['kind']} | `{r['id']}` | `{det}` | **{r['status']}** |")
    md_lines.extend(["", "## Check Results", "| Check | Subject | Status | Reason |", "|---|---|---|---|"])
    for c in checks.get("results") or []:
        md_lines.append(f"| {c.get('check','')} | `{c.get('subject','')}` | **{c.get('status','')}** | {c.get('reason','')} |")

    return {
        "kind": kind,
        "stamp": stamp,
        "svg": svg,
        "table_markdown": "\n".join(md_lines) + "\n",
        "rows": rows,
        "checks": checks,
    }
