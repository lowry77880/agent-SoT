"""Materialization, live index, typed discover payload, projection renderers, compare, and query."""
import json
import os

from . import core
from .core import (
    LAYERS,
    OPS5,
    PERMISSIONS,
    RENDERERS,
    ROLES,
    STATUSES,
    SotError,
    _get_path,
    _status_counts,
    canonical,
    default_input_set,
    open_issues,
    read_json,
    resolve,
    resolve_head,
    resolved_issues,
    short,
    write_json,
)
from .calcs_dag import _match_calc_bindings, binding_state

def materialize(st):
    """Write derived state. Safe to delete; regenerated from the log."""
    for sub in ("entities", "input-sets", "bindings", "views"):
        d = os.path.join(core.ROOT, sub)
        os.makedirs(d, exist_ok=True)
        for fn in os.listdir(d):
            if fn.endswith(".json"):
                os.remove(os.path.join(d, fn))
    for eid, e in st["entities"].items():
        write_json(os.path.join(core.ROOT, "entities", eid + ".json"), dict(e, materialized=True))
    states = []
    for sid, s in st["input_sets"].items():
        rec = {k: v for k, v in s.items() if not k.startswith("_")}
        try:
            snap = resolve(st, sid)
            rec["resolved_input_set_hash"] = snap["input_set_hash"]
            rec["resolved_members"] = {k: v["version"] for k, v in sorted(snap["entities"].items())}
        except SotError as ex:
            rec["resolve_error"] = str(ex)
        write_json(os.path.join(core.ROOT, "input-sets", sid + ".json"), dict(rec, materialized=True))
    for bid, b in st["bindings"].items():
        rec = dict(b)
        try:
            bs = binding_state(st, b)
            rec["freshness"] = bs["freshness"]
            rec["depends_on"] = bs["depends_on"]
            rec["stale_upstream"] = bs["stale_upstream"]
            rec["missing_expected_inputs"] = bs["missing_expected_inputs"]
            states.append(bs)
        except SotError as ex:
            rec["freshness"] = "error"
            rec["depends_on"] = []
            rec["stale_upstream"] = []
            rec["error"] = str(ex)
        write_json(os.path.join(core.ROOT, "bindings", bid + ".json"), dict(rec, materialized=True))
    for vid, v in st["views"].items():
        write_json(os.path.join(core.ROOT, "views", vid + ".json"), dict(v, materialized=True))
    if st.get("default_input_set"):
        mpath = os.path.join(core.ROOT, "manifest.json")
        if os.path.isfile(mpath):
            m = read_json(mpath)
            if m.get("default_input_set") != st["default_input_set"]:
                m["default_input_set"] = st["default_input_set"]
                write_json(mpath, m)
    index = build_index(st, states)
    write_json(os.path.join(core.ROOT, "views", "index.json"), index)
    c = index["counts"]
    lines = [
        "# Agent index (materialized from events/events.jsonl; do not edit)", "",
        f"- events: {c['events']} (head {short(index['log_head'])})",
        f"- default_input_set: {index['default_input_set']}",
        f"- active: {c['entities']} entities, {len(index['input_sets'])} input_sets ({index['historical_input_sets_count']} historical), "
        f"{c['bindings']} bindings ({index['retired_bindings_count']} retired), {c['issues_open']} open issues ({index['resolved_issues_count']} resolved)",
        "",
    ]
    for k in ("entities", "input_sets", "bindings", "views", "issues"):
        lines.append(f"## {k}")
        if k == "issues":
            items = [f"{i['id']} [{i['severity']}] affects={','.join(i['affects'])}: {i['summary']} ({i['status']})"
                     for i in index["issues"]]
        else:
            items = index[k]
        lines += ["- " + item for item in items] or ["- (none)"]
        lines.append("")
    with open(os.path.join(core.ROOT, "views", "index.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return index



def build_index(st, binding_states):
    ev = st["events"]
    oi = open_issues(st)
    ri = resolved_issues(st)
    active_bs = [b for b in binding_states if not b.get("retired")]
    retired_bs = [b for b in binding_states if b.get("retired")]
    def_set = default_input_set(st)
    active_sets = {b["input_set"] for b in active_bs}
    if def_set:
        active_sets.add(def_set)
    active_is = [f"{k} ({v['kind']}, {v['status']})" for k, v in sorted(st["input_sets"].items()) if k in active_sets]
    hist_is_n = len(st["input_sets"]) - len(active_is)
    def _fmt_b(b):
        sup = f" -> {b['superseded_by']}" if b.get("superseded_by") else ""
        deps = f" deps={','.join(b['depends_on'])}" if b.get("depends_on") else ""
        return (f"{b['binding']} -> {b['input_set']} [{b['engine'].get('name')}@{b['engine'].get('version')}] "
                f"{b['run_state']}/{b['freshness']}{sup}, {b['status']}{deps}")
    return {
        "generated_from": "events/events.jsonl",
        "log_head": ev[-1]["hash"] if ev else None,
        "head_event": ev[-1]["event_id"] if ev else None,
        "default_input_set": def_set,
        "counts": {"events": len(ev), "entities": len(st["entities"]), "input_sets": len(st["input_sets"]),
                   "input_sets_active": len(active_is), "bindings": len(active_bs), "bindings_retired": len(retired_bs),
                   "views": len(st["views"]), "issues": len(oi), "issues_open": len(oi), "issues_resolved": len(ri)},
        "status_counts": _status_counts(st),
        "entities": [f"{k} ({v['kind']} v{v['version']}, {v['status']})" for k, v in sorted(st["entities"].items())],
        "input_sets": active_is,
        "historical_input_sets_count": hist_is_n,
        "bindings": [_fmt_b(b) for b in active_bs],
        "retired_bindings_count": len(retired_bs),
        "views": [f"{k} renderer={v['renderer']} input_set={v['input_set']}" for k, v in sorted(st["views"].items())],
        "issues": [{"id": i["id"], "severity": i["severity"], "affects": i["affects"],
                    "summary": i["summary"], "status": i["status"]} for i in oi],
        "resolved_issues_count": len(ri),
    }




def build_typed_discover_payload(st, m, index, show_all=False, role=None):
    """Build a 100% typed JSON discover payload with zero formatted prose strings."""
    def_set = default_input_set(st)
    b_states = [binding_state(st, b) for _, b in sorted(st["bindings"].items())]
    active_bs = [b for b in b_states if not b.get("retired")]
    retired_bs = [b for b in b_states if b.get("retired")]
    active_set_ids = {b["input_set"] for b in active_bs}
    if def_set:
        active_set_ids.add(def_set)

    entities_typed = [
        {
            "id": k,
            "kind": v["kind"],
            "title": v.get("title"),
            "version": v["version"],
            "status": v["status"],
        }
        for k, v in sorted(st["entities"].items())
    ]

    input_sets_typed = [
        {
            "id": k,
            "kind": v["kind"],
            "title": v.get("title"),
            "status": v["status"],
            "extends": v.get("extends"),
            "is_default": k == def_set,
            "active": k in active_set_ids,
        }
        for k, v in sorted(st["input_sets"].items())
        if show_all or k in active_set_ids
    ]

    other_set_bindings_counts = {}
    if show_all:
        shown_bs = b_states
    elif def_set:
        shown_bs = []
        for b in active_bs:
            if b["input_set"] == def_set:
                shown_bs.append(b)
            else:
                other_set_bindings_counts[b["input_set"]] = other_set_bindings_counts.get(b["input_set"], 0) + 1
    else:
        shown_bs = active_bs
    bindings_typed = []
    for b in shown_bs:
        entry = {
            "id": b["binding"],
            "input_set": b["input_set"],
            "engine": b["engine"].get("name"),
            "engine_version": b["engine"].get("version"),
            "run_state": b["run_state"],
            "freshness": b["freshness"],
            "status": b["status"],
        }
        deps_l = list(b.get("depends_on", []))
        stale_l = list(b.get("stale_upstream", []))
        if show_all or deps_l:
            entry["depends_on"] = deps_l
        if show_all or stale_l:
            entry["stale_upstream"] = stale_l
        if show_all or b.get("retired"):
            entry["retired"] = bool(b.get("retired"))
        if show_all or b.get("superseded_by"):
            entry["superseded_by"] = b.get("superseded_by")
        bindings_typed.append(entry)

    views_typed = [
        {
            "id": k,
            "renderer": v["renderer"],
            "input_set": v["input_set"],
            "format": v.get("format", "markdown"),
            "title": v.get("title"),
        }
        for k, v in sorted(st["views"].items())
    ]

    oi = open_issues(st)
    ri = resolved_issues(st)
    shown_issues = (oi + ri) if show_all else oi
    issues_typed = [
        {
            "id": i["id"],
            "summary": i["summary"],
            "severity": i["severity"],
            "status": i["status"],
            "state": i["state"],
            "affects": list(i["affects"]),
            "input_set": i.get("input_set"),
        }
        for i in shown_issues
    ]

    manifest_roles = [r for r in (m.get("roles") or ROLES[:-1]) if r in PERMISSIONS]
    permissions = {
        r: [o for o in OPS5 + ["verify"] if o in PERMISSIONS[r]]
        for r in manifest_roles
    }

    next_reads = []
    if os.path.exists(os.path.join(core.ROOT, "views", "index.json")):
        next_reads.append("views/index.json")
    next_reads.append("python3 sot.py schema --json")

    manifest_view = m if show_all else {
        k: m[k] for k in ("name", "version", "title", "default_input_set", "status_vocabulary", "requirement_layers", "roles")
        if k in m
    }
    payload = {
        "manifest": manifest_view,
        "head_event": index["head_event"],
        "log_head": index["log_head"],
        "default_input_set": def_set,
        "counts": index["counts"],
        "status_counts": index["status_counts"],
        "entities": entities_typed,
        "input_sets": input_sets_typed,
        "historical_input_sets_count": len(st["input_sets"]) - len(active_set_ids),
        "bindings": bindings_typed,
        "retired_bindings_count": len(retired_bs),
        "views": views_typed,
        "issues": issues_typed,
        "resolved_issues_count": len(ri),
        "next_reads": next_reads,
    }
    if other_set_bindings_counts:
        payload["other_set_bindings_counts"] = dict(sorted(other_set_bindings_counts.items()))
    if role:
        if role not in PERMISSIONS:
            raise SotError(f"unknown role '{role}'")
        payload["acting_role"] = role
        payload["permitted_ops"] = [o for o in OPS5 + ["verify"] if o in PERMISSIONS[role]]
    else:
        payload["permissions_by_role"] = permissions
    return payload


def _p(prov):
    return f"{prov['role']}/{prov['actor']} @ {prov['timestamp']}"


def _binding_brief(st, b):
    if not b:
        return None
    bs = binding_state(st, b)
    res = b.get("result") or {}
    return {
        "id": b["id"],
        "engine": f"{(b.get('engine') or {}).get('name')}@{(b.get('engine') or {}).get('version')}",
        "status": b["status"],
        "run_state": bs["run_state"],
        "freshness": bs["freshness"],
        "input_hash": short(b.get("input_hash")),
        "depends_on": list(bs.get("depends_on") or []),
        "stale_upstream": list(bs.get("stale_upstream") or []),
        "summary": res.get("summary") if isinstance(res, dict) else None,
    }


def render_json(st, view_id, renderer, snap, vs, full=False):
    """Emit scoped, typed JSON for a view (or legacy full snapshot when full=True)."""
    set_id = snap["input_set"]
    if full:
        return {
            "view": view_id, "renderer": renderer, "input_set": set_id,
            "input_set_hash": snap["input_set_hash"], "snapshot": snap,
            "bindings": [binding_state(st, b) for b in st["bindings"].values() if b["input_set"] == set_id],
        }
    base = {
        "view": view_id,
        "renderer": renderer,
        "input_set": set_id,
        "input_set_hash": short(snap["input_set_hash"]),
    }
    active_bs = [b for b in st["bindings"].values() if b["input_set"] == set_id and not b.get("retired")]

    if renderer == "structural_schedule":
        sh = (_match_calc_bindings(st, set_id, "structural-header") or [None])[0]
        sp = (_match_calc_bindings(st, set_id, "slab-pier") or [None])[0]
        wl = (_match_calc_bindings(st, set_id, "wind-lateral") or [None])[0]
        slab = snap["entities"].get("assembly.slab.cz2a")
        base.update({
            "bindings": {
                "structural_header": _binding_brief(st, sh),
                "slab_pier": _binding_brief(st, sp),
                "wind_lateral": _binding_brief(st, wl),
            },
            "headers": ((sh or {}).get("result") or {}).get("members", []),
            "foundation_supports": ((sp or {}).get("result") or {}).get("supports", []),
            "lateral_bracing": {
                "wall_bracing": ((wl or {}).get("result") or {}).get("wall_bracing"),
                "roof_uplift": ((wl or {}).get("result") or {}).get("roof_uplift"),
                "sill_anchorage": ((wl or {}).get("result") or {}).get("sill_anchorage"),
            } if wl and wl.get("result") else None,
            "slab_assembly": {"id": slab["id"], "version": slab["version"], "status": slab["status"]} if slab else None,
        })
        return base

    if renderer == "mep_schedule":
        mj = (_match_calc_bindings(st, set_id, "manual-j-lite") or [None])[0]
        dv = (_match_calc_bindings(st, set_id, "duct-vent") or [None])[0]
        nc = (_match_calc_bindings(st, set_id, "nec-220-load") or [None])[0]
        pl = (_match_calc_bindings(st, set_id, "plumbing-dhw") or [None])[0]
        base.update({
            "bindings": {
                "manual_j_lite": _binding_brief(st, mj),
                "duct_vent": _binding_brief(st, dv),
                "nec_220_load": _binding_brief(st, nc),
                "plumbing_dhw": _binding_brief(st, pl),
            },
            "systems": {
                k: {"version": snap["entities"][k]["version"], "status": snap["entities"][k]["status"]}
                for k in ("system.hvac", "system.electrical", "system.plumbing") if k in snap["entities"]
            },
        })
        return base

    if renderer == "wall_assembly_spec":
        wall = snap["entities"].get("assembly.wall.ext.cz2a")
        ua = (_match_calc_bindings(st, set_id, "envelope-ua") or [None])[0]
        req_id = "requirement.ext_wall.thermal_vapor_air"
        req_res = snap["requirements"].get(req_id)
        base.update({
            "wall_assembly": {
                "id": wall["id"], "version": wall["version"], "status": wall["status"],
                "title": wall.get("title"), "data": wall.get("data"),
            } if wall else None,
            "effective_requirements": {
                p: v.get("effective") for p, v in (req_res.get("parameters") or {}).items()
            } if req_res else {},
            "requirement_conflicts": req_res.get("conflicts", []) if req_res else [],
            "envelope_ua": _binding_brief(st, ua),
        })
        return base

    if renderer == "agent_brief":
        proj = snap["entities"].get(st["project"] or "", {})
        base.update({
            "project": {"id": proj.get("id"), "title": proj.get("title"), "status": proj.get("status"),
                        "summary": _project_summary_parts(proj.get("data", {}))} if proj else None,
            "entities": [{"id": k, "kind": e["kind"], "version": e["version"], "status": e["status"], "title": e.get("title")}
                         for k, e in sorted(snap["entities"].items())],
            "requirements": [{"id": rid, "parameters": len(r.get("parameters", {})), "conflicts": len(r.get("conflicts", []))}
                             for rid, r in sorted(snap["requirements"].items())],
            "bindings": [_binding_brief(st, b) for b in sorted(active_bs, key=lambda x: x["id"])],
            "open_issues": [{"id": i["id"], "summary": i["summary"], "status": i["status"], "role": i["provenance"]["role"]}
                            for i in open_issues(st)],
            "resolved_issues_count": len(resolved_issues(st)),
        })
        return base

    if renderer == "status_board":
        base["items"] = (
            [{"id": k, "kind": e["kind"], "version": e["version"], "status": e["status"], "role": e["provenance"]["role"]}
             for k, e in sorted(snap["entities"].items())]
            + [{"id": b["id"], "kind": "calc_binding", "status": b["status"], "run_state": b["run_state"], "role": b["provenance"]["role"]}
               for b in sorted(active_bs, key=lambda x: x["id"])]
            + [{"id": i["id"], "kind": "issue", "status": i["status"], "state": i.get("state", "open"), "role": i["provenance"]["role"]}
               for i in st["issues"]]
        )
        return base

    if renderer == "assumptions":
        base["preliminary_entities"] = [
            {"id": k, "kind": e["kind"], "version": e["version"],
             "assumptions": e["data"].get("assumptions", []),
             "open_questions": e["data"].get("open_questions", [])}
            for k, e in sorted(snap["entities"].items()) if e["status"] == "Preliminary"
        ]
        return base

    if renderer == "requirements_matrix":
        base["requirements"] = snap["requirements"]
        return base

    # Generic fallback scoped to vs["select"] if present
    sel = (vs or {}).get("select")
    picked = select_inputs(snap, sel, st=st) if sel else {
        k: {"kind": e["kind"], "version": e["version"], "status": e["status"], "title": e.get("title")}
        for k, e in sorted(snap["entities"].items())
    }
    base["selected"] = picked
    base["bindings"] = [_binding_brief(st, b) for b in sorted(active_bs, key=lambda x: x["id"])]
    return base


def render(st, view_id, set_id=None, fmt=None, full=False):
    vs = st["views"].get(view_id)
    if vs:
        renderer = vs["renderer"]
        set_id = set_id or vs["input_set"]
        fmt = fmt or vs.get("format", "markdown")
    elif view_id in RENDERERS:
        renderer, fmt = view_id, fmt or "markdown"
    else:
        raise SotError(f"unknown view '{view_id}'. Defined: {', '.join(sorted(st['views'])) or '(none)'}; "
                       f"builtin renderers: {', '.join(RENDERERS)}")
    if set_id == "default":
        set_id = default_input_set(st)
    if not set_id:
        raise SotError("a named input set is required (--input-set)")
    snap = resolve(st, set_id)
    if fmt == "json":
        return json.dumps(render_json(st, view_id, renderer, snap, vs, full=full), indent=2, ensure_ascii=False)
    head = [f"<!-- live projection: {view_id} | renderer={renderer} | input_set={set_id} | "
            f"input_set_hash={short(snap['input_set_hash'])} | derived, not a primary record -->", ""]
    return "\n".join(head + globals()["render_" + renderer](st, snap, vs)) + "\n"


def _fmt_val(v):
    return v if isinstance(v, str) else canonical(v)


def _assembly_lines(e):
    d = e["data"]
    L = [f"### {e['id']} — {e.get('title') or ''}",
         f"version {e['version']} · status **{e['status']}** · {_p(e['provenance'])}", ""]
    if d.get("layers_outside_to_inside"):
        L += ["| # | Function (outside → inside) | Material | Thickness | Property |", "|---|---|---|---|---|"]
        for i, ly in enumerate(d["layers_outside_to_inside"], 1):
            L.append(f"| {i} | {ly.get('function', '')} | {ly.get('material', '')} | {ly.get('thickness', '')} | {ly.get('property', '')} |")
        L.append("")
    for k in ("nominal_r_value", "framing", "climate_zone", "control_layers", "assumptions", "open_questions"):
        if k in d:
            v = d[k]
            if isinstance(v, list):
                L.append(f"- **{k}**:")
                L += [f"  - {_fmt_val(x)}" for x in v]
            elif isinstance(v, dict):
                L.append(f"- **{k}**:")
                L += [f"  - {kk}: {_fmt_val(vv)}" for kk, vv in v.items()]
            else:
                L.append(f"- **{k}**: {v}")
    if e.get("scenario_overrides"):
        L.append(f"- scenario overrides from `{e.get('scenario_override_set')}`: {canonical(e['scenario_overrides'])}")
    L.append(f"- rationale: {e['provenance']['rationale']}")
    return L


def _req_lines(r):
    L = [f"### {r['requirement']} — {r.get('title') or ''}", f"applies to: {', '.join(r['applies_to']) or '—'}",
         f"layer order (low → high precedence): {' → '.join(LAYERS)}", ""]
    for pname, p in r["parameters"].items():
        eff = p["effective"]
        L.append(f"**{pname}** — {p.get('description') or ''} (direction={p['direction']})")
        if eff:
            L.append(f"- effective: **{eff.get('display') or _fmt_val(eff['value'])}** ← won by `{eff['winning_layer']}` ({eff.get('status')})")
        if p["code_floor"]:
            cf = p["code_floor"]
            L.append(f"- mandatory code floor: {cf.get('display') or _fmt_val(cf['value'])} (`{cf['layer']}`)")
        for t in p["trace"]:
            L.append(f"  - `{t['layer']}` [{t['intent']}, {t['status']}] {t.get('display') or _fmt_val(t['value'])} — {t['outcome']}"
                     + (f" — source: {t['source']}" if t.get("source") else ""))
        L.append("")
    if r["conflicts"]:
        L.append("Conflicts / open override questions:")
        L += [f"- {c['parameter']}: {c['reason']}" for c in r["conflicts"]]
        L.append("")
    return L


def render_wall_assembly_spec(st, snap, vs):
    L = [f"# Wall assembly spec — {snap['input_set']}", ""]
    sel = (vs or {}).get("select") or [k for k, v in snap["entities"].items() if v["kind"] == "assembly"]
    for sid in sel:
        e = snap["entities"].get(sid)
        if not e:
            L.append(f"- {sid}: not in input set")
        elif e["kind"] == "assembly":
            L += _assembly_lines(e) + [""]
    reqs = [s for s in sel if s in snap["requirements"]] or list(snap["requirements"])
    if reqs:
        L += ["## Governing requirements (layered, resolved)", ""]
        for s in reqs:
            L += _req_lines(snap["requirements"][s])
    return L


def render_requirements(st, snap, vs):
    L = [f"# Layered requirements — {snap['input_set']}", ""]
    for r in snap["requirements"].values():
        L += _req_lines(r)
    if not snap["requirements"]:
        L.append("_No requirements in this input set._")
    return L


def _project_summary_parts(pd):
    """Domain-agnostic summary lines for a project entity's data dict."""
    if not isinstance(pd, dict):
        return []
    parts = []
    if any(k in pd for k in ("building_type", "conditioned_area_sqft", "stories")):
        seg = []
        if pd.get("building_type"):
            seg.append(str(pd["building_type"]))
        if pd.get("conditioned_area_sqft") is not None:
            seg.append(f"~{pd['conditioned_area_sqft']} sq ft")
        if pd.get("stories") is not None:
            seg.append(f"{pd['stories']}-story")
        if seg:
            parts.append(", ".join(seg))
    elif any(k in pd for k in ("domain", "system_type", "summary")):
        for k in ("domain", "system_type", "summary"):
            if pd.get(k):
                parts.append(str(pd[k]))
    if pd.get("location"):
        parts.append(str(pd["location"]))
    if pd.get("climate_zone"):
        parts.append(f"CZ {pd['climate_zone']}")
    if not parts:
        for k, v in sorted(pd.items()):
            if isinstance(v, (str, int, float, bool)) and len(parts) < 4:
                parts.append(f"{k}={v}")
    return parts


def render_agent_brief(st, snap, vs):
    proj = snap["entities"].get(st["project"] or "", {})
    pd = proj.get("data", {})
    L = [f"# Agent brief — {snap['input_set']}", ""]
    if proj:
        L.append(f"**Project**: {proj.get('title')} ({proj['status']})")
        for part in _project_summary_parts(pd):
            L.append(f"- {part}")
        L.append("")
    L.append(f"## Entities in {snap['input_set']} ({len(snap['entities'])})")
    for k, e in sorted(snap["entities"].items()):
        L.append(f"- `{k}` — {e['kind']} v{e['version']} — {e['status']} — {e.get('title') or ''}")
    L.append("")
    asms = [e for e in snap["entities"].values() if e["kind"] == "assembly"]
    if asms:
        L += ["## Assemblies", ""]
        for e in asms:
            L += _assembly_lines(e) + [""]
    if snap["requirements"]:
        L += ["## Effective requirements (layered)", ""]
        for r in snap["requirements"].values():
            L += _req_lines(r)
    bs = [b for b in st["bindings"].values() if b["input_set"] == snap["input_set"] and not b.get("retired")]
    L.append("## Calculation bindings")
    for b in bs:
        s = binding_state(st, b)
        deps_s = f", deps={','.join(s['depends_on'])}" if s.get("depends_on") else ""
        stale_u = f", stale_upstream={','.join(s['stale_upstream'])}" if s.get("stale_upstream") else ""
        L.append(f"- `{b['id']}` {b['engine'].get('name')}@{b['engine'].get('version')} — run_state={b['run_state']}, "
                 f"freshness={s['freshness']}, status={b['status']}, input_hash={short(b['input_hash'])}{deps_s}{stale_u}")
        if s["missing_expected_inputs"]:
            L.append(f"  - missing expected inputs: {', '.join(s['missing_expected_inputs'])}")
    if not bs:
        L.append("- none")
    oi = open_issues(st)
    ri = resolved_issues(st)
    L += ["", "## Open issues"]
    L += [f"- `{i['id']}`: {i['summary']} ({i['status']}, raised by {i['provenance']['role']})" for i in oi]
    for r in snap["requirements"].values():
        L += [f"- requirement conflict `{r['requirement']}` / {c['parameter']}: {c['reason']}" for c in r["conflicts"]]
    if not oi and not any(r["conflicts"] for r in snap["requirements"].values()):
        L.append("- none")
    if ri:
        L += ["", "## Resolved issues"]
        for i in ri:
            res = i.get("resolution") or {}
            rb = f" via {res['resolved_by']}" if res.get("resolved_by") else ""
            L.append(f"- `{i['id']}`: {i['summary']} — resolved ({res.get('event_id')}{rb}): {res.get('summary', '')}")
    return L


def render_status_board(st, snap, vs):
    L = [f"# Status board — {snap['input_set']}", "", "| id | kind | version | status | role/actor |", "|---|---|---|---|---|"]
    for k, e in sorted(snap["entities"].items()):
        L.append(f"| {k} | {e['kind']} | {e['version']} | {e['status']} | {e['provenance']['role']}/{e['provenance']['actor']} |")
    for b in st["bindings"].values():
        if b["input_set"] == snap["input_set"] and not b.get("retired"):
            L.append(f"| {b['id']} | calc_binding | – | {b['status']} ({b['run_state']}) | {b['provenance']['role']}/{b['provenance']['actor']} |")
    for v in st["views"].values():
        if v["input_set"] in (snap["input_set"], "default"):
            L.append(f"| {v['id']} | view_spec | – | {v['status']} | {v['provenance']['role']}/{v['provenance']['actor']} |")
    for i in st["issues"]:
        st_lbl = f"{i['status']} ({i.get('state', 'open')})"
        L.append(f"| {i['id']} | issue | – | {st_lbl} | {i['provenance']['role']}/{i['provenance']['actor']} |")
    return L


def render_assumptions(st, snap, vs):
    L = [f"# Preliminary items & assumptions — {snap['input_set']}", ""]
    for k, e in sorted(snap["entities"].items()):
        if e["status"] != "Preliminary":
            continue
        L.append(f"- `{k}` ({e['kind']}): {e.get('title') or ''} — {_p(e['provenance'])}")
        for x in e["data"].get("assumptions", []) or []:
            L.append(f"  - assumption: {_fmt_val(x)}")
        for x in e["data"].get("open_questions", []) or []:
            L.append(f"  - open question: {_fmt_val(x)}")
        if e["kind"] == "requirement":
            for ly in e["data"].get("layers", []):
                if ly.get("status") == "Preliminary":
                    L.append(f"  - layer `{ly['layer']}` Preliminary: {ly.get('source', '')}")
    return L


def render_schedule(st, snap, vs):
    L = [f"# Schedules — {snap['input_set']}", "", "## Assembly schedule", "",
         "| id | title | version | status | nominal R |", "|---|---|---|---|---|"]
    rows = [e for e in snap["entities"].values() if e["kind"] == "assembly"]
    for e in rows:
        L.append(f"| {e['id']} | {e.get('title') or ''} | {e['version']} | {e['status']} | {e['data'].get('nominal_r_value', '')} |")
    if not rows:
        L.append("| – | none | | | |")
    L += ["", "## Opening schedule (windows/doors)", ""]
    ops = [e for e in snap["entities"].values() if e["kind"] == "opening"]
    L += [f"- {e['id']}: {e.get('title')}" for e in ops] or ["_No openings recorded yet._"]
    return L


def render_structural_schedule(st, snap, vs):
    set_id = snap["input_set"]
    sh_matches = _match_calc_bindings(st, set_id, "structural-header")
    sp_matches = _match_calc_bindings(st, set_id, "slab-pier")
    sh = sh_matches[0] if sh_matches else None
    sp = sp_matches[0] if sp_matches else None
    L = [f"# Structural framing & foundation schedule — {set_id}", ""]
    if sh:
        sh_s = binding_state(st, sh)
        L.append(f"- **Framing header calc**: `{sh['id']}` ({sh['engine'].get('name')}@{sh['engine'].get('version')}) — "
                 f"status={sh['status']}, freshness={sh_s['freshness']}, input_hash={short(sh['input_hash'])}")
    else:
        L.append("- **Framing header calc**: _none bound on this input set_")
    if sp:
        sp_s = binding_state(st, sp)
        deps = f", deps={','.join(sp_s['depends_on'])}" if sp_s.get("depends_on") else ""
        L.append(f"- **Foundation pier/grade-beam calc**: `{sp['id']}` ({sp['engine'].get('name')}@{sp['engine'].get('version')}) — "
                 f"status={sp['status']}, freshness={sp_s['freshness']}, input_hash={short(sp['input_hash'])}{deps}")
    else:
        L.append("- **Foundation pier/grade-beam calc**: _none bound on this input set_")
    L.append("")

    L += ["## 1. Framing header & carry-beam schedule", ""]
    if sh and (sh.get("result") or {}).get("members"):
        res = sh["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; roof D={basis.get('roof_dead_psf')} psf, Lr={basis.get('roof_live_psf')} psf, Cd={basis.get('cd')}._")
        L += ["", "| member | location | span (ft) | total load (plf) | recommended section | max DCR | end reaction (lb) | min bearing (in) / jacks | status |",
              "|---|---|---:|---:|---|---:|---:|---|---|"]
        for m in res["members"]:
            ok = "PASS" if m.get("passes") else "FAIL"
            L.append(f"| `{m['id']}` | {m.get('location', '')} | {m.get('clear_span_ft')} | {m.get('w_total_plf')} | "
                     f"{m.get('recommended_section', '')} | {m.get('max_dcr')} | {m.get('end_reaction_lb')} | "
                     f"{m.get('min_bearing_in')} in / {m.get('min_jack_studs_per_end')} jack(s) | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('member_count', len(res['members']))} members, "
              f"max end reaction = **{sm.get('max_end_reaction_lb')} lb**, all pass = {sm.get('all_members_pass', all(m.get('passes') for m in res['members']))}."]
    else:
        L.append("_No framing header results available._")
    L.append("")

    L += ["## 2. Foundation pier pad & PT grade-beam schedule", ""]
    if sp and (sp.get("result") or {}).get("supports"):
        res = sp["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; f'c={basis.get('fc_psi')} psi, q_allow={basis.get('q_allow_psf')} psf._")
        L += ["", "| member | support type | R_svc / P_u (lb) | pad / beam (in) | soil bearing | concrete bearing DCR | punching shear DCR (φVc) | gov DCR | status |",
              "|---|---|---:|---|---|---:|---|---:|---|"]
        for sup in res["supports"]:
            ok = "PASS" if sup.get("passes") else "FAIL"
            cb = sup.get("concrete_bearing_aci_22_8") or {}
            sb = sup.get("soil_bearing") or {}
            gb = sup.get("grade_beam_bearing") or {}
            ps = sup.get("punching_shear_aci_22_6") or {}
            if sup.get("pad_geometry_in"):
                geom_s = "×".join(str(x) for x in sup["pad_geometry_in"]) + " pad"
            elif gb.get("beam_section_in"):
                geom_s = "×".join(str(x) for x in gb["beam_section_in"]) + " PT beam"
            else:
                geom_s = "–"
            if sb:
                soil_s = f"{sb.get('q_actual_psf')} psf (DCR {sb.get('dcr')})"
            elif gb:
                soil_s = f"req dist {gb.get('required_distribution_length_ft')} ft @ {gb.get('net_soil_capacity_plf')} plf"
            else:
                soil_s = "–"
            punch_s = f"{ps.get('dcr_gross')} ({int(ps.get('phi_vc_lb', 0)):,} lb)" if ps else "n/a (grade beam)"
            L.append(f"| `{sup['member_id']}` | {sup.get('support_type', '')} | {sup.get('r_service_lb')} / {sup.get('pu_factored_lb')} | "
                     f"{geom_s} | {soil_s} | {cb.get('dcr', '–')} | {punch_s} | {sup.get('governing_dcr')} | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('supports_checked', len(res['supports']))} supports checked, "
              f"max governing DCR = **{sm.get('max_governing_dcr')}**, all pass = {sm.get('all_supports_pass')}."]
        if sm.get("unthickened_4in_slab_punching_dcr") is not None:
            L.append(f"- _Control check_: unthickened 4.0 in slab punching shear DCR = **{sm['unthickened_4in_slab_punching_dcr']}** — confirms {sm.get('interior_pier_pad_in')} in thickened interior pier pad is required.")
    else:
        L.append("_No foundation pier/grade-beam results available._")

    wl_matches = _match_calc_bindings(st, set_id, "wind-lateral")
    wl = wl_matches[0] if wl_matches else None
    L += ["", "## 3. Wind lateral bracing & roof uplift (2021 IRC R602.10 / R802.11)", ""]
    if wl and (wl.get("result") or {}).get("wall_bracing"):
        wres = wl["result"]
        wb = wres.get("basis", {})
        wl_s = binding_state(st, wl)
        L.append(f"- **Lateral/uplift calc**: `{wl['id']}` ({wl['engine'].get('name')}@{wl['engine'].get('version')}) — "
                 f"status={wl['status']}, freshness={wl_s['freshness']}, input_hash={short(wl['input_hash'])}")
        L.append(f"_Basis: {wb.get('code', '')}; Vult={wb.get('wind_vult_mph')} mph, Exposure {wb.get('exposure_category')}, "
                 f"wall height={wb.get('wall_height_ft')} ft (h_factor={wb.get('height_factor')}), method={wb.get('bracing_method')}._")
        L += ["", "| braced wall line | orient | length (ft) | perp spacing (ft) | req (ft) | provided (ft) | panels | DCR | status |",
              "|---|---|---:|---:|---:|---:|---:|---:|---|"]
        for ln in (wres.get("wall_bracing") or {}).get("lines", []):
            ok = "PASS" if ln.get("passes") else "FAIL"
            L.append(f"| `{ln['id']}` | {ln.get('orientation', '')} | {ln.get('length_ft')} | {ln.get('perp_spacing_ft')} | "
                     f"{ln.get('required_braced_ft')} | {ln.get('provided_braced_ft')} | {ln.get('panel_count')} | {ln.get('dcr')} | {ok} |")
        ru = wres.get("roof_uplift") or {}
        sa = wres.get("sill_anchorage") or {}
        sm = wres.get("summary") or {}
        L += ["", f"- **Roof uplift**: net ASD = **{ru.get('net_uplift_plf')} plf** (**{ru.get('uplift_per_truss_lb')} lb/truss** @ {ru.get('truss_spacing_in')} in o.c.), "
                  f"specified connector **{ru.get('specified_connector')}** ({ru.get('specified_connector_asd_lb')} lb ASD, DCR={ru.get('uplift_dcr')}, "
                  f"{'PASS' if ru.get('uplift_pass') else 'FAIL'})."]
        L.append(f"- **Sill anchorage**: 1/2 in anchor bolts @ **{sa.get('specified_spacing_ft')} ft o.c.** "
                 f"(max allowed {sa.get('max_allowed_spacing_ft')} ft o.c., {'PASS' if sa.get('anchor_bolts_pass') else 'FAIL'}). "
                 f"Overall lateral_pass = **{sm.get('lateral_pass')}**.")
    else:
        L.append("_No wind lateral / roof uplift results bound on this input set._")

    slab = snap["entities"].get("assembly.slab.cz2a")
    if slab:
        L += ["", "## 4. Foundation assembly notes & provenance",
              f"- `assembly.slab.cz2a` v{slab['version']} ({slab['status']}) — {_p(slab['provenance'])}"]
        for x in (slab.get("data", {}).get("assumptions") or [])[:4]:
            L.append(f"  - {_fmt_val(x)}")
    return L


def render_mep_schedule(st, snap, vs):
    set_id = snap["input_set"]
    mj_m = _match_calc_bindings(st, set_id, "manual-j-lite")
    dv_m = _match_calc_bindings(st, set_id, "duct-vent")
    nc_m = _match_calc_bindings(st, set_id, "nec-220-load")
    pl_m = _match_calc_bindings(st, set_id, "plumbing-dhw")
    mj = mj_m[0] if mj_m else None
    dv = dv_m[0] if dv_m else None
    nc = nc_m[0] if nc_m else None
    pl = pl_m[0] if pl_m else None
    L = [f"# MEP & ventilation schedule — {set_id}", ""]
    for label, b in (("HVAC load (Manual J-lite)", mj), ("Duct & ERV (Manual D / 62.2)", dv),
                     ("Electrical service (NEC 220)", nc), ("Plumbing & DHW (IPC WSFU / HPWH)", pl)):
        if b:
            bs = binding_state(st, b)
            deps = f", deps={','.join(bs['depends_on'])}" if bs.get("depends_on") else ""
            L.append(f"- **{label}**: `{b['id']}` ({b['engine'].get('name')}@{b['engine'].get('version')}) — "
                     f"status={b['status']}, freshness={bs['freshness']}, input_hash={short(b['input_hash'])}{deps}")
        else:
            L.append(f"- **{label}**: _none bound on this input set_")
    L.append("")

    hvac = snap["entities"].get("system.hvac", {}).get("data", {})
    elec = snap["entities"].get("system.electrical", {}).get("data", {})

    L += ["## 1. HVAC load & equipment sizing (Manual J-lite)", ""]
    if mj and (mj.get("result") or {}).get("summary"):
        sm = mj["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Cooling sensible / latent / total | {sm.get('cooling_sensible_btuh')} / {sm.get('cooling_latent_btuh')} / **{sm.get('cooling_total_btuh')} BTU/h** (SHR {sm.get('sensible_heat_ratio')}) |",
              f"| Heating design load | **{sm.get('heating_total_btuh')} BTU/h** |",
              f"| Exact / nominal tonnage | {sm.get('cooling_exact_tons')} / **{sm.get('recommended_nominal_tons')} tons** ({sm.get('cooling_sqft_per_ton')} sq ft/ton) |",
              f"| Design supply airflow | **{sm.get('design_supply_cfm')} CFM** |"]
        if hvac:
            dehum = hvac.get("dehumidifier", {})
            L += ["", f"- Equipment: {hvac.get('primary_system', '—')}; backup heat={hvac.get('backup_heat_kw', '—')} kW; filtration={hvac.get('filtration', '—')}",
                  f"- Dehumidifier: {dehum.get('type', '—')} ({dehum.get('nominal_capacity_pints_day', '—')} pints/day)"]
    else:
        L.append("_No Manual J-lite results available._")
    L.append("")

    L += ["## 2. Duct sizing, static pressure & ASHRAE 62.2 ERV balance", ""]
    if dv and (dv.get("result") or {}).get("summary"):
        sm = dv["result"]["summary"]
        erv_ok = "PASS" if sm.get("erv_meets_62_2") else "FAIL"
        duct_ok = "PASS" if sm.get("duct_sizing_passes") else "FAIL"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total external static pressure (TESP) | {sm.get('actual_tesp_in_wg')} in. w.g. (DCR {sm.get('tesp_dcr')}) | {sm.get('rated_tesp_in_wg')} in. w.g. | {duct_ok} |",
              f"| Supply trunks (west / east) | {sm.get('west_supply_trunk')} / {sm.get('east_supply_trunk')} in | < 700 fpm | {duct_ok} |",
              f"| Central return trunk | {sm.get('central_return_trunk')} in | < 600 fpm | {duct_ok} |",
              f"| ASHRAE 62.2 ERV continuous airflow | **{sm.get('specified_erv_cfm')} CFM** (margin {sm.get('erv_margin_cfm'):+.1f} CFM) | {sm.get('ashrae_62_2_q_fan_required_cfm')} CFM (Qtot={sm.get('ashrae_62_2_q_tot_cfm')}, Qinf={sm.get('ashrae_62_2_q_inf_credit_cfm')}) | **{erv_ok}** |"]
    else:
        L.append("_No duct/ventilation results available._")
    L.append("")

    L += ["## 3. Electrical service sizing (NEC 220.82 optional)", ""]
    if nc and (nc.get("result") or {}).get("summary"):
        sm = nc["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Total calculated load | **{sm.get('total_calculated_va')} VA** |",
              f"| Required service amps @ 240V | **{sm.get('required_amps_at_240v')} A** (governing HVAC: {sm.get('hvac_governing_mode')}) |",
              f"| Fits 200A without load mgmt | {sm.get('fits_200a_without_load_mgmt')} |",
              f"| Recommended service panel | **{sm.get('recommended_service_panel')}** |"]
        if elec:
            cands = "/".join(f"{a}A" for a in (elec.get("candidate_service_amps") or [])) or "—"
            L += ["", f"- Basis: {elec.get('voltage_v', '—')}V {elec.get('phase', '—')}-phase, candidate panels={cands}; EVSE={elec.get('ev_charger_va', '—')} VA ({elec.get('ev_charger_note', '—')})"]
    else:
        L.append("_No NEC 220 electrical results available._")
    L.append("")

    plumb = snap["entities"].get("system.plumbing", {}).get("data", {})
    L += ["## 4. Plumbing, IPC WSFU & HPWH hot-water sizing (2021 IPC / IECC R403.5)", ""]
    if pl and (pl.get("result") or {}).get("summary"):
        sm = pl["result"]["summary"]
        hyd_ok = "PASS" if sm.get("hydraulics_pass") else "FAIL"
        fhr_ok = "PASS" if sm.get("hpwh_fhr_passes") else "FAIL"
        elec_ok = "PASS" if sm.get("electrical_va_consistent") else "MISMATCH"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total WSFU / peak demand | **{sm.get('total_wsfu')} WSFU** -> **{sm.get('peak_demand_gpm')} GPM** | 2021 IPC Table E103.3 | — |",
              f"| Main supply velocity ({sm.get('main_pipe_spec')}) | {sm.get('main_velocity_fps')} fps | <= {sm.get('max_cold_velocity_fps')} fps | {hyd_ok} |",
              f"| Residual pressure @ critical fixture | **{sm.get('residual_pressure_psi')} psi** (static {sm.get('static_pressure_psi')} psi) | >= {sm.get('min_residual_pressure_psi')} psi | {hyd_ok} |",
              f"| HPWH First-Hour Rating (FHR) | **{sm.get('hpwh_fhr_gph')} GPH** (margin {sm.get('fhr_margin_gph'):+.1f} GPH) | {sm.get('peak_hour_dhw_gph')} GPH peak | **{fhr_ok}** |",
              f"| Demand recirc wait / standby loss | {sm.get('recirc_wait_sec')} s ({sm.get('recirc_loop_loss_kwh_yr')} kWh/yr) | IECC R403.5 (R-{sm.get('pipe_insulation_r')}) | PASS |",
              f"| Annual DHW energy / CZ 2A cooling credit | **{sm.get('annual_dhw_kwh')} kWh/yr** (-{sm.get('annual_cooling_credit_kwh')} kWh/yr HVAC) | UEF {sm.get('hpwh_uef')} | — |",
              f"| Electrical VA sync (system.electrical) | {sm.get('hpwh_nameplate_va')} VA | {sm.get('electrical_panel_hpwh_va')} VA | {elec_ok} |"]
        if plumb:
            hp = plumb.get("water_heater", {})
            L += ["", f"- Water heater: {hp.get('type', '—')} ({hp.get('tank_gal', '—')} gal, UEF {hp.get('uef', '—')}, {hp.get('location', '—')}); piping={plumb.get('piping_material', '—')}"]
    else:
        L.append("_No plumbing/DHW results available._")
    return L


def render_staleness(st, snap, vs):
    L = ["# Calculation staleness", "",
         "| binding | input set | engine | run_state | freshness | status | missing inputs |",
         "|---|---|---|---|---|---|---|"]
    for b in st["bindings"].values():
        s = binding_state(st, b)
        L.append(f"| {b['id']} | {b['input_set']} | {b['engine'].get('name')}@{b['engine'].get('version')} | {b['run_state']} | "
                 f"{s['freshness']} | {b['status']} | {len(s['missing_expected_inputs'])} |")
    if not st["bindings"]:
        L.append("| – | | | | | | |")
    return L


def write_projection(name, set_id, text, fmt):
    ext = "json" if fmt == "json" else "md"
    fn = f"{name.replace('view.', '')}.{set_id}.{ext}"
    path = os.path.join(core.ROOT, "projections", fn)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return fn


# ---------------------------------------------------------------- validation

def _diff_data(a, b, prefix=""):
    diffs = []
    if type(a) != type(b):
        return [(prefix or "(root)", a, b)]
    if isinstance(a, dict):
        for k in sorted(set(a.keys()) | set(b.keys())):
            p = f"{prefix}.{k}" if prefix else k
            if k not in a:
                diffs.append((p, None, b[k]))
            elif k not in b:
                diffs.append((p, a[k], None))
            elif a[k] != b[k]:
                diffs.extend(_diff_data(a[k], b[k], p))
    elif isinstance(a, list):
        if a != b:
            diffs.append((prefix, a, b))
    elif a != b:
        diffs.append((prefix, a, b))
    return diffs


def _calc_key(b):
    return b.get("engine", {}).get("name") or b["id"]




_COMPARE_SECTIONS = {
    "set_a", "set_b", "only_shared", "excluded_unshared_entities",
    "entity_deltas", "requirement_deltas", "calculation_deltas",
}


def compare_sets(st, set_a, set_b, only_shared=False, calcs=None, fields=None):
    sa = resolve(st, set_a)
    sb = resolve(st, set_b)
    calc_filter = {c.strip() for c in calcs if c.strip()} if calcs else None
    field_list = [f.strip() for f in fields if f.strip()] if fields else None
    section_fields = [f for f in field_list if f in _COMPARE_SECTIONS] if field_list else []
    metric_fields = [f for f in field_list if f not in _COMPARE_SECTIONS] if field_list else []

    all_eids = sorted(set(sa["entities"]) | set(sb["entities"]))
    entity_deltas = []
    excluded_a, excluded_b = [], []
    for eid in all_eids:
        ea = sa["entities"].get(eid)
        eb = sb["entities"].get(eid)
        if ea is None:
            if only_shared:
                excluded_b.append(eid)
            else:
                entity_deltas.append({"entity": eid, "change": "added_in_b", "version_a": None, "version_b": eb["version"], "diffs": []})
        elif eb is None:
            if only_shared:
                excluded_a.append(eid)
            else:
                entity_deltas.append({"entity": eid, "change": "removed_in_b", "version_a": ea["version"], "version_b": None, "diffs": []})
        else:
            d = _diff_data(ea["data"], eb["data"])
            if ea["version"] != eb["version"] or d:
                entity_deltas.append({
                    "entity": eid, "change": "modified",
                    "version_a": ea["version"], "version_b": eb["version"],
                    "overrides_a": ea.get("scenario_overrides", {}),
                    "overrides_b": eb.get("scenario_overrides", {}),
                    "diffs": [{"path": p, "a": va, "b": vb} for p, va, vb in d],
                })
    all_rids = sorted(set(sa["requirements"]) | set(sb["requirements"]))
    req_deltas = []
    for rid in all_rids:
        ra = sa["requirements"].get(rid, {})
        rb = sb["requirements"].get(rid, {})
        pa = ra.get("parameters", {})
        pb = rb.get("parameters", {})
        rows = []
        for param in sorted(set(pa) | set(pb)):
            xa, xb = pa.get(param, {}), pb.get(param, {})
            ea_eff = xa.get("effective") if isinstance(xa.get("effective"), dict) else {}
            eb_eff = xb.get("effective") if isinstance(xb.get("effective"), dict) else {}
            rows.append({
                "parameter": param,
                "a": {"effective": ea_eff.get("value", xa.get("effective")), "display": ea_eff.get("display"), "winner": ea_eff.get("winning_layer")},
                "b": {"effective": eb_eff.get("value", xb.get("effective")), "display": eb_eff.get("display"), "winner": eb_eff.get("winning_layer")},
                "changed": ea_eff.get("value") != eb_eff.get("value") or ea_eff.get("winning_layer") != eb_eff.get("winning_layer"),
            })
        req_deltas.append({
            "requirement": rid,
            "conflicts_a": len(ra.get("conflicts", [])),
            "conflicts_b": len(rb.get("conflicts", [])),
            "parameters": rows,
        })
    ba = {_calc_key(b): dict(b, state=binding_state(st, b)) for b in st["bindings"].values() if b["input_set"] == set_a and not b.get("retired")}
    bb = {_calc_key(b): dict(b, state=binding_state(st, b)) for b in st["bindings"].values() if b["input_set"] == set_b and not b.get("retired")}
    calc_deltas = []
    for ck in sorted(set(ba) | set(bb)):
        xa, xb = ba.get(ck), bb.get(ck)
        if calc_filter is not None:
            ids_here = {ck}
            if xa:
                ids_here.add(xa["id"])
            if xb:
                ids_here.add(xb["id"])
            if not (ids_here & calc_filter):
                continue
        ra = (xa or {}).get("result") or {}
        rb = (xb or {}).get("result") or {}
        summary_a = ra.get("summary", ra) if isinstance(ra, dict) else ra
        summary_b = rb.get("summary", rb) if isinstance(rb, dict) else rb
        metric_rows = []
        if isinstance(summary_a, dict) or isinstance(summary_b, dict):
            da = summary_a if isinstance(summary_a, dict) else {}
            db = summary_b if isinstance(summary_b, dict) else {}
            for mk in sorted(set(da) | set(db)):
                if metric_fields and mk not in metric_fields:
                    continue
                va, vb = da.get(mk), db.get(mk)
                delta = None
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
                    delta = round(vb - va, 4)
                metric_rows.append({"metric": mk, "a": va, "b": vb, "delta": delta})
        if metric_fields and calc_filter is None and not metric_rows:
            continue
        calc_deltas.append({
            "engine": ck,
            "binding_a": xa["id"] if xa else None,
            "binding_b": xb["id"] if xb else None,
            "status_a": f"{xa['status']}/{xa['state']['freshness']}" if xa else "not_bound",
            "status_b": f"{xb['status']}/{xb['state']['freshness']}" if xb else "not_bound",
            "metrics": metric_rows,
        })
    result = {
        "set_a": {"id": set_a, "hash": sa["input_set_hash"], "members": len(sa["entities"])},
        "set_b": {"id": set_b, "hash": sb["input_set_hash"], "members": len(sb["entities"])},
        "only_shared": only_shared,
        "excluded_unshared_entities": {"only_in_a": excluded_a, "only_in_b": excluded_b},
        "entity_deltas": entity_deltas,
        "requirement_deltas": req_deltas,
        "calculation_deltas": calc_deltas,
    }
    if calc_filter is not None or field_list is not None:
        result["filters"] = {
            "calcs": sorted(calc_filter) if calc_filter is not None else None,
            "fields": field_list,
        }
    if section_fields:
        keep = {"set_a", "set_b", "filters"} | set(section_fields)
        result = {k: v for k, v in result.items() if k in keep}
    elif calc_filter is not None or metric_fields:
        # Compact focused output when --calcs or metric --fields is requested without explicit section list
        result = {
            "set_a": result["set_a"],
            "set_b": result["set_b"],
            "filters": result["filters"],
            "calculation_deltas": result["calculation_deltas"],
        }
    return result


def _project_record(rec, fields):
    if not fields:
        return rec
    out = {}
    for f in fields:
        if f in rec:
            out[f] = rec[f]
        elif "." in f:
            out[f] = _get_path(rec, f)
        else:
            out[f] = None
    return out


def _coerce_where_rhs(raw):
    s = raw.strip()
    low = s.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "none"):
        return None
    try:
        return int(s) if "." not in s else float(s)
    except ValueError:
        return s


def _parse_where(expr):
    for op in ("!=", "<=", ">=", "=", "<", ">", "~"):
        if op in expr:
            lhs, rhs = expr.split(op, 1)
            lhs = lhs.strip()
            if not lhs:
                raise SotError(f"invalid --where predicate '{expr}': empty path")
            return lhs, op, _coerce_where_rhs(rhs)
    raise SotError(f"invalid --where predicate '{expr}': expected path<op>value with op in (=, !=, <, <=, >, >=, ~)")


def _match_where(rec, parsed_preds):
    for path, op, rhs in parsed_preds:
        lhs = rec.get(path) if path in rec else (_get_path(rec, path) if "." in path else None)
        if op == "=":
            if lhs != rhs and str(lhs) != str(rhs):
                return False
        elif op == "!=":
            if lhs == rhs or (lhs is not None and str(lhs) == str(rhs)):
                return False
        elif op == "~":
            if lhs is None or str(rhs).lower() not in str(lhs).lower():
                return False
        else:
            if lhs is None or rhs is None or isinstance(lhs, bool) or isinstance(rhs, bool):
                return False
            try:
                lf, rf = float(lhs), float(rhs)
            except (TypeError, ValueError):
                return False
            if op == "<" and not (lf < rf):
                return False
            if op == "<=" and not (lf <= rf):
                return False
            if op == ">" and not (lf > rf):
                return False
            if op == ">=" and not (lf >= rf):
                return False
    return True


def query_records(st, kind, input_set=None, status=None, id_prefix=None, active_only=False, fields=None, where=None):
    """Structured JSON query over entities, bindings, issues, or input_sets with field projection."""
    valid_kinds = ("entity", "binding", "issue", "input_set")
    if kind not in valid_kinds:
        raise SotError(f"invalid query --kind '{kind}'. Must be one of: {', '.join(valid_kinds)}")
    field_list = [f.strip() for f in fields if f.strip()] if fields else None
    def_set = default_input_set(st)
    eff_set = input_set
    if eff_set == "default":
        eff_set = def_set

    items = []
    resolved_set_label = eff_set

    if kind == "entity":
        target_set = eff_set or def_set
        resolved_set_label = target_set
        snap = resolve_head(st) if target_set == "@head" else resolve(st, target_set)
        for eid, e in sorted(snap["entities"].items()):
            rec = dict(e)
            if eid in snap["requirements"]:
                rec["resolved"] = snap["requirements"][eid]
            items.append(rec)
    elif kind == "binding":
        for bid, b in sorted(st["bindings"].items()):
            bs = binding_state(st, b)
            if active_only and bs.get("retired"):
                continue
            if eff_set and eff_set != "@head" and b["input_set"] != eff_set:
                continue
            rec = {
                "id": b["id"],
                "input_set": b["input_set"],
                "engine": b.get("engine", {}).get("name"),
                "engine_version": b.get("engine", {}).get("version"),
                "run_state": bs["run_state"],
                "freshness": bs["freshness"],
                "status": b["status"],
                "retired": bool(bs.get("retired")),
                "superseded_by": bs.get("superseded_by"),
                "depends_on": list(bs.get("depends_on", [])),
                "stale_upstream": list(bs.get("stale_upstream", [])),
                "inputs": b.get("inputs", []),
                "expects": b.get("expects", []),
                "purpose": b.get("purpose"),
                "result": b.get("result"),
                "last_run": b.get("last_run"),
                "provenance": b.get("provenance"),
            }
            items.append(rec)
    elif kind == "issue":
        for iss in st["issues"]:
            if active_only and iss.get("state") != "open":
                continue
            if eff_set and eff_set != "@head" and iss.get("input_set") != eff_set:
                continue
            items.append(dict(iss))
    elif kind == "input_set":
        active_set_ids = {b["input_set"] for b in st["bindings"].values() if not b.get("retired")}
        if def_set:
            active_set_ids.add(def_set)
        for sid, srec in sorted(st["input_sets"].items()):
            if active_only and sid not in active_set_ids:
                continue
            rec = {k: v for k, v in srec.items() if not k.startswith("_")}
            rec["is_default"] = (sid == def_set)
            rec["active"] = (sid in active_set_ids)
            items.append(rec)

    where_list = [w.strip() for w in (where or []) if w and w.strip()]
    parsed_where = [_parse_where(w) for w in where_list]
    if status:
        items = [it for it in items if it.get("status") == status]
    if id_prefix:
        items = [it for it in items if str(it.get("id", "")).startswith(id_prefix)]
    if parsed_where:
        items = [it for it in items if _match_where(it, parsed_where)]

    if field_list:
        items = [_project_record(it, field_list) for it in items]

    return {
        "kind": kind,
        "input_set": resolved_set_label,
        "count": len(items),
        "filters": {
            "status": status,
            "id_prefix": id_prefix,
            "active_only": bool(active_only),
            "where": where_list or None,
            "fields": field_list,
        },
        "items": items,
    }

