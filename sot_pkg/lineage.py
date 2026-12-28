"""One-op provenance lineage graph (`sot.py lineage <subject>`).

Builds a deterministic upstream/downstream dependency graph over entities, requirements,
input sets, calc bindings, views, issues and event parent links, then walks it from one
subject. Pure stdlib; reads derived state only (never writes).
"""
from collections import deque

from .core import SotError, cached_state, ensure_events, ensure_full_bindings, state_head
from .calcs_dag import calc_dependencies

__all__ = ["lineage", "lineage_impact", "render_lineage_md"]


def _ref_id(r):
    if isinstance(r, str):
        return r
    if isinstance(r, dict):
        return r.get("id") or r.get("ref") or r.get("subject")
    return None


def _node_info(st, nid):
    ents = st["entities"]
    if nid in ents:
        e = ents[nid]
        return {"kind": e.get("kind"), "status": e.get("status"), "version": e.get("version"), "title": e.get("title")}
    if nid in st["input_sets"]:
        s = st["input_sets"][nid]
        return {"kind": "input_set", "status": s.get("status"), "title": s.get("title"),
                "is_default": nid == st.get("default_input_set")}
    if nid in st["bindings"]:
        b = st["bindings"][nid]
        return {"kind": "binding", "status": b.get("status"), "retired": bool(b.get("retired")),
                "engine": (b.get("engine") or {}).get("name")}
    if nid in st["views"]:
        return {"kind": "view", "status": st["views"][nid].get("status")}
    for i in st.get("issues", []):
        if i["id"] == nid:
            return {"kind": "issue", "status": i.get("status"), "state": i.get("state", "open")}
    return {"kind": "unknown"}


def _build_edges(st, include_retired, events):
    """Return list of (upstream, downstream, rel, via_event) edges."""
    ents, sets, binds = st["entities"], st["input_sets"], st["bindings"]
    by_kind = {}
    for eid, e in ents.items():
        by_kind.setdefault(e.get("kind"), []).append(eid)
    edges = set()
    for eid, e in ents.items():
        for r in e.get("refs") or []:
            rid = _ref_id(r)
            if rid and rid != eid:
                edges.add((rid, eid, "ref", None))
    for sid, s in sets.items():
        if s.get("extends"):
            edges.add((s["extends"], sid, "extends", s.get("event_id")))
        mem = s.get("members")
        if isinstance(mem, (list, dict)):  # init stores pin members as {id: version}
            for m in mem:
                if m != "*":
                    edges.add((m, sid, "member", s.get("event_id")))
        for k in (s.get("overrides") or {}):
            edges.add((k, sid, "override", s.get("event_id")))
    for bid, b in binds.items():
        if b.get("retired") and not include_retired:
            continue
        if b.get("input_set"):
            edges.add((b["input_set"], bid, "input_set", None))
        for sel in b.get("inputs") or []:
            s = sel if isinstance(sel, str) else (sel or {}).get("selector", "")
            if s.startswith("id:"):
                edges.add((s[3:], bid, "input", None))
            elif s.startswith("kind:"):
                for eid in by_kind.get(s[5:], []):
                    edges.add((eid, bid, "input_kind", None))
            elif s == "requirements":
                for eid in by_kind.get("requirement", []):
                    edges.add((eid, bid, "input_kind", None))
        if b.get("inputs"):
            for dep in calc_dependencies(st, b)[0]:
                if include_retired or not binds[dep].get("retired"):
                    edges.add((dep, bid, "calc_input", None))
    for vid, v in st["views"].items():
        if v.get("input_set") and v["input_set"] != "default":
            edges.add((v["input_set"], vid, "renders", None))
        for sel in v.get("select") or []:
            if isinstance(sel, str):
                edges.add((sel, vid, "selects", None))
    for i in st.get("issues", []):
        for a in i.get("affects") or []:
            if isinstance(a, str) and a != i["id"]:
                edges.add((a, i["id"], "affects", None))
    subj_of = {e["event_id"]: e.get("subject") for e in events}
    for e in events:
        s = e.get("subject")
        for p in e.get("parents") or []:
            ps = subj_of.get(p)
            if ps and s and ps != s:
                edges.add((ps, s, "event_parent", e["event_id"]))
    known = set(ents) | set(sets) | set(binds) | set(st["views"]) | {i["id"] for i in st.get("issues", [])}
    if not include_retired:
        known -= {bid for bid, b in binds.items() if b.get("retired")}
    return sorted(x for x in edges if x[0] in known and x[1] in known)


def lineage_impact(g, events, since):
    """Impact preview: which lineage nodes changed in events strictly after 'since' (event_id, hash prefix or last-checkpoint)."""
    from .sync import _find_base
    idx = _find_base(events, since, op=None)
    changed = {}
    for e in events[idx + 1:]:
        s = e.get("subject")
        if s in g["nodes"]:
            changed.setdefault(s, []).append({"event_id": e["event_id"], "type": e.get("type"), "role": e.get("role")})
    nodes = [{"id": nid, "side": g["nodes"][nid]["side"], "distance": g["nodes"][nid]["distance"],
              "kind": g["nodes"][nid].get("kind"), "events": evs}
             for nid, evs in sorted(changed.items(), key=lambda kv: (g["nodes"][kv[0]]["distance"], kv[0]))]
    return {
        "since": since,
        "base_event": events[idx]["event_id"] if idx >= 0 else None,
        "events_scanned": len(events) - idx - 1,
        "impacted": bool(nodes),
        "subject_changed": g["subject"] in changed,
        "upstream_changed": sorted(n["id"] for n in nodes if n["side"] == "upstream"),
        "downstream_changed": sorted(n["id"] for n in nodes if n["side"] == "downstream"),
        "changed_nodes": nodes,
    }


def lineage(subject, depth=2, direction="both", include_retired=False, include_events=True, st=None, since=None):
    """Return a JSON-ready provenance lineage graph rooted at `subject`."""
    if direction not in ("up", "down", "both"):
        raise SotError("lineage --direction must be one of up|down|both")
    if depth is None or int(depth) < 1:
        raise SotError("lineage --depth must be >= 1")
    depth = int(depth)
    st = st or cached_state()
    if include_retired:
        ensure_full_bindings(st)
    events = ensure_events(st)
    info = _node_info(st, subject)
    if info["kind"] == "unknown":
        raise SotError(f"lineage: unknown subject '{subject}'")
    edges = _build_edges(st, include_retired, events)
    up_adj, down_adj = {}, {}
    for e in edges:
        down_adj.setdefault(e[0], []).append(e)
        up_adj.setdefault(e[1], []).append(e)
    nodes = {subject: dict(info, distance=0, side="root")}
    kept = set()

    def walk(adj, side, nxt):
        q = deque([(subject, 0)])
        seen = {subject}
        while q:
            cur, d = q.popleft()
            if d >= depth:
                continue
            for e in adj.get(cur, []):
                kept.add(e)
                n = nxt(e)
                if n in seen:
                    continue
                seen.add(n)
                if n not in nodes:
                    nodes[n] = dict(_node_info(st, n), distance=d + 1, side=side)
                q.append((n, d + 1))

    if direction in ("up", "both"):
        walk(up_adj, "upstream", lambda e: e[0])
    if direction in ("down", "both"):
        walk(down_adj, "downstream", lambda e: e[1])
    head_event, log_head = state_head(st)[:2]
    out = {
        "op": "lineage",
        "subject": subject,
        "subject_info": info,
        "direction": direction,
        "depth": depth,
        "include_retired": bool(include_retired),
        "head_event": head_event,
        "log_head": log_head,
        "nodes": dict(sorted(nodes.items())),
        "edges": [{"from": a, "to": b, "rel": r, **({"via": v} if v else {})} for a, b, r, v in sorted(kept)],
    }
    if include_events:
        out["events"] = [
            {k: e.get(k) for k in ("event_id", "type", "role", "actor", "timestamp", "status", "parents")}
            for e in events if e.get("subject") == subject
        ]
    if since is not None:
        out["impact"] = lineage_impact(out, events, since)
    sides = [n["side"] for n in nodes.values()]
    out["counts"] = {"upstream": sides.count("upstream"), "downstream": sides.count("downstream"),
                     "edges": len(out["edges"]), "events": len(out.get("events", []))}
    return out


def render_lineage_md(g):
    """Render a lineage graph as compact Markdown."""
    lines = [f"# Lineage: `{g['subject']}` ({g['subject_info'].get('kind')}, {g['subject_info'].get('status')})",
             f"head `{g['head_event']}` · direction {g['direction']} · depth {g['depth']}", ""]
    for side, title, key in (("upstream", "Upstream (feeds this)", "from"), ("downstream", "Downstream (depends on this)", "to")):
        ids = sorted((n["distance"], nid) for nid, n in g["nodes"].items() if n["side"] == side)
        if not ids:
            continue
        lines.append(f"## {title}")
        for d, nid in ids:
            n = g["nodes"][nid]
            rels = sorted({e["rel"] for e in g["edges"] if e[key] == nid})
            lines.append(f"- {'  ' * (d - 1)}`{nid}` ({n.get('kind')}, {n.get('status')}) d={d} via {', '.join(rels)}")
        lines.append("")
    imp = g.get("impact")
    if imp:
        lines.append(f"## Impact since `{imp['base_event'] or 'genesis'}` ({imp['events_scanned']} events scanned)")
        if not imp["changed_nodes"]:
            lines.append("- no lineage node changed")
        for n in imp["changed_nodes"]:
            lines.append(f"- `{n['id']}` ({n['side']}, d={n['distance']}): " + ", ".join(f"{e['event_id']} {e['type']}" for e in n["events"]))
        lines.append("")
    if g.get("events"):
        lines.append("## Events")
        for e in g["events"]:
            lines.append(f"- `{e['event_id']}` {e['type']} by {e.get('role')}/{e.get('actor')} @ {e.get('timestamp')} [{e.get('status')}]")
    return "\n".join(lines).rstrip() + "\n"
