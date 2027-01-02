"""Materialization, live index, typed discover payload, projection renderers, compare, and query."""
import json
import os
import threading

from . import core
from .core import (
    LAYERS,
    OPS5,
    PERMISSIONS,
    RENDERERS,
    ROLES,
    STATUSES,
    store_layers,
    store_permissions,
    store_roles,
    SotError,
    _get_path,
    _status_counts,
    canonical,
    default_input_set,
    list_leases,
    ensure_full_bindings,
    state_head,
    open_issues,
    read_json,
    resolve,
    resolve_head,
    resolved_issues,
    short,
    write_json,
)
from .calcs_dag import _match_calc_bindings, binding_state
from .plugins import available_renderers, get_plugin_renderer

_MATERIALIZE_LOCK = threading.Lock()


def materialize(st):
    """Write derived state. Safe to delete; regenerated from the log."""
    with _MATERIALIZE_LOCK:
        return _materialize_unlocked(st)


def _materialize_unlocked(st):
    ensure_full_bindings(st)
    from .materialize_cache import MaterializedFiles
    derived = MaterializedFiles()
    write_derived = derived.write
    for eid, e in st["entities"].items():
        write_derived(os.path.join(core.ROOT, "entities", eid + ".json"), dict(e, materialized=True))
    states = []
    for sid, s in st["input_sets"].items():
        rec = {k: v for k, v in s.items() if not k.startswith("_")}
        try:
            snap = resolve(st, sid)
            rec["resolved_input_set_hash"] = snap["input_set_hash"]
            rec["resolved_members"] = {k: v["version"] for k, v in sorted(snap["entities"].items())}
        except SotError as ex:
            rec["resolve_error"] = str(ex)
        write_derived(os.path.join(core.ROOT, "input-sets", sid + ".json"), dict(rec, materialized=True))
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
        write_derived(os.path.join(core.ROOT, "bindings", bid + ".json"), dict(rec, materialized=True))
    for vid, v in st["views"].items():
        write_derived(os.path.join(core.ROOT, "views", vid + ".json"), dict(v, materialized=True))
    derived.finish()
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
    head_event_id, head_hash, _, event_count = state_head(st)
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
        return (f"{b['binding']} [{b['engine'].get('name')}@{b['engine'].get('version')}] "
                f"{b['run_state']}/{b['freshness']}{sup}, {b['status']}{deps}")
    def_bs = [b for b in active_bs if b["input_set"] == def_set] if def_set else active_bs
    other_b_counts = {}
    if def_set:
        for b in active_bs:
            if b["input_set"] != def_set:
                other_b_counts[b["input_set"]] = other_b_counts.get(b["input_set"], 0) + 1
    return {
        "generated_from": "events/events.jsonl",
        "log_head": head_hash,
        "head_event": head_event_id,
        "default_input_set": def_set,
        "counts": {"events": event_count, "entities": len(st["entities"]), "input_sets": len(st["input_sets"]),
                   "input_sets_active": len(active_is), "bindings": len(active_bs), "bindings_retired": len(retired_bs),
                   "views": len(st["views"]), "issues": len(oi), "issues_open": len(oi), "issues_resolved": len(ri)},
        "status_counts": _status_counts(st),
        "entities": [f"{k} ({v['kind']} v{v['version']}, {v['status']})" for k, v in sorted(st["entities"].items())],
        "input_sets": active_is,
        "historical_input_sets_count": hist_is_n,
        "bindings": [_fmt_b(b) for b in def_bs],
        "other_set_bindings_counts": other_b_counts,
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

    perms = store_permissions()
    manifest_roles = [r for r in store_roles(include_system=False) if r in perms]
    permissions = {
        r: [o for o in OPS5 + ["verify"] if o in perms[r]]
        for r in manifest_roles
    }

    next_reads = []
    if os.path.exists(os.path.join(core.ROOT, "views", "index.json")):
        next_reads.append("views/index.json")
    next_reads.append("python3 sot.py schema --event <type>")

    manifest_view = m if show_all else {
        k: m[k] for k in ("name", "version", "title", "default_input_set", "status_vocabulary", "requirement_layers", "roles")
        if k in m
    }
    from .governance import governance_summary
    payload = {
        "manifest": manifest_view,
        "governance": governance_summary(st, m),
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
    from .quantities import format_quantity, is_quantity, load_field_schemas
    custom_units = sorted((st.get("units") or {}).keys())
    fschemas = load_field_schemas(m)
    dim_count = sum(len(v) for v in fschemas.values() if isinstance(v, dict))
    atm_ref = m.get("atm_ref") if isinstance(m, dict) else None
    if custom_units or dim_count or atm_ref is not None:
        u_summary = {"custom": len(custom_units), "dimensioned_fields": dim_count}
        if custom_units:
            u_summary["custom_units"] = custom_units[:12]
        if atm_ref is not None:
            u_summary["atm_ref"] = format_quantity(atm_ref) if is_quantity(atm_ref) else atm_ref
        payload["units"] = u_summary
    active_leases, _ = list_leases()
    if active_leases:
        payload["active_leases"] = active_leases
    if role:
        if role not in perms:
            raise SotError(f"unknown role '{role}'")
        payload["acting_role"] = role
        payload["permitted_ops"] = [o for o in OPS5 + ["verify"] if o in perms[role]]
    else:
        payload["role_permissions"] = permissions
        payload["permissions_by_role"] = permissions
    from .handover import attach_v2_orientation; attach_v2_orientation(payload, st)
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

    plugin = get_plugin_renderer(renderer)
    if plugin and plugin.get("json"):
        return plugin["json"](st, snap, vs, base)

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
        assumed, conflicted = _collect_field_assumptions_and_conflicts(snap)
        base["field_assumptions"] = assumed
        base["field_conflicts"] = conflicted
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

    if renderer in ("traceability", "suspect", "changes", "baselines", "authority", "waivers"):
        from .governance import (
            render_authority_data,
            render_baselines_data,
            render_changes_data,
            render_suspect_data,
            render_traceability_data,
            render_waivers_data,
        )
        _gmap = {
            "traceability": render_traceability_data,
            "suspect": render_suspect_data,
            "changes": render_changes_data,
            "baselines": render_baselines_data,
            "authority": render_authority_data,
            "waivers": render_waivers_data,
        }
        base.update(_gmap[renderer](st, snap))
        return base

    # Generic fallback scoped to vs["select"] if present
    sel = (vs or {}).get("select")
    picked = select_inputs(snap, sel, st=st) if sel else {
        k: {"kind": e["kind"], "version": e["version"], "status": e["status"], "title": e.get("title")}
        for k, e in sorted(snap["entities"].items())
    }
    base["selected"] = picked
    from .test_mode import is_test_mode
    if is_test_mode(st): base["test_mode"] = True
    base["bindings"] = [_binding_brief(st, b) for b in sorted(active_bs, key=lambda x: x["id"])]
    return base

def render(st, view_id, set_id=None, fmt=None, full=False, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    avail = available_renderers()
    vs = st["views"].get(view_id)
    if vs:
        renderer = vs["renderer"]
        set_id = set_id or vs["input_set"]
        fmt = fmt or vs.get("format", "markdown")
    elif view_id in avail:
        renderer, fmt = view_id, fmt or "markdown"
    else:
        raise SotError(f"unknown view '{view_id}'. Defined: {', '.join(sorted(st['views'])) or '(none)'}; "
                       f"available renderers: {', '.join(avail)}")
    if not set_id or set_id == "default":
        if renderer in ("traceability", "suspect", "changes", "baselines", "authority", "waivers"):
            set_id = "@head"
        else:
            set_id = default_input_set(st) or "@head"
    snap = resolve_head(st) if set_id == "@head" else resolve(st, set_id)
    if fmt == "json":
        return json.dumps(render_json(st, view_id, renderer, snap, vs, full=full), indent=2, ensure_ascii=False)
    from .test_mode import TEST_MODE_BANNER, is_test_mode
    head = ([TEST_MODE_BANNER, ""] if is_test_mode(st) else []) + [f"<!-- live projection: {view_id} | renderer={renderer} | input_set={set_id} | "
            f"input_set_hash={short(snap['input_set_hash'])} | derived, not a primary record -->", ""]
    plugin = get_plugin_renderer(renderer)
    if plugin:
        body = plugin["markdown"](st, snap, vs)
    elif ("render_" + renderer) in globals():
        body = globals()["render_" + renderer](st, snap, vs)
    else:
        raise SotError(f"renderer '{renderer}' is not registered (load its plugin in manifest.json)")
    return "\n".join(head + body) + "\n"


def _fmt_val(v):
    from .quantities import format_quantity, is_quantity
    from .stages import format_stage_compact, is_stage_envelope
    if is_stage_envelope(v):
        return format_stage_compact(v)
    if is_quantity(v):
        return format_quantity(v)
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
         f"layer order (low → high precedence): {' → '.join(r.get('layer_order') or store_layers())}", ""]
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
    from .handover import render_gov_v2_brief_lines; L += render_gov_v2_brief_lines(st)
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


def _collect_field_assumptions_and_conflicts(snap):
    assumed, conflicted = [], []
    for eid, e in sorted(snap["entities"].items()):
        edata = e.get("data") if isinstance(e.get("data"), dict) else {}
        fp = e.get("field_provenance")
        if not isinstance(fp, dict) or not fp:
            fp = edata.get("_provenance") if isinstance(edata.get("_provenance"), dict) else {}
        for fk, entry in sorted(fp.items()):
            if not isinstance(entry, dict):
                continue
            kind = entry.get("kind") or entry.get("status")
            if kind == "assumed":
                assumed.append({
                    "entity": eid, "field": fk, "value": edata.get(fk),
                    "rationale": entry.get("rationale") or "",
                    "role": (e.get("provenance") or {}).get("role"),
                })
            elif kind == "conflicted" or (entry.get("competing") and entry.get("basis") != "decided" and not entry.get("decision_ref")):
                conflicted.append({
                    "entity": eid, "field": fk, "value": edata.get(fk),
                    "competing": entry.get("competing") or [],
                    "rationale": entry.get("rationale") or "",
                    "role": (e.get("provenance") or {}).get("role"),
                })
    return assumed, conflicted


def render_assumptions(st, snap, vs):
    L = [f"# Preliminary items & assumptions — {snap['input_set']}", ""]
    assumed, conflicted = _collect_field_assumptions_and_conflicts(snap)
    if assumed:
        L += [f"## Field-level assumptions ({len(assumed)})", ""]
        for it in assumed:
            rat = f" — {it['rationale']}" if it["rationale"] else ""
            L.append(f"- `{it['entity']}.{it['field']}` = `{_fmt_val(it['value'])}` [assumed]{rat}")
        L.append("")
    if conflicted:
        L += [f"## Field-level conflicts ({len(conflicted)})", ""]
        for it in conflicted:
            comp = f" (competing: {_fmt_val(it['competing'])})" if it["competing"] else ""
            rat = f" — {it['rationale']}" if it["rationale"] else ""
            L.append(f"- `{it['entity']}.{it['field']}` = `{_fmt_val(it['value'])}` [conflicted]{comp}{rat}")
        L.append("")
    prelim = [k for k, e in sorted(snap["entities"].items()) if e["status"] == "Preliminary"]
    if prelim:
        L += [f"## Preliminary entities ({len(prelim)})", ""]
        for k in prelim:
            e = snap["entities"][k]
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


def render_traceability(st, snap, vs):
    from .governance import render_traceability_md
    return render_traceability_md(st, snap, vs)


def render_suspect(st, snap, vs):
    from .governance import render_suspect_md
    return render_suspect_md(st, snap, vs)


def render_changes(st, snap, vs):
    from .governance import render_changes_md
    return render_changes_md(st, snap, vs)


def render_baselines(st, snap, vs):
    from .governance import render_baselines_md
    return render_baselines_md(st, snap, vs)


def render_authority(st, snap, vs):
    from .governance import render_authority_md
    return render_authority_md(st, snap, vs)


def render_waivers(st, snap, vs):
    from .governance import render_waivers_md
    return render_waivers_md(st, snap, vs)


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
    base = name.replace('view.', '')
    fn = f"{base}.{set_id}.{ext}" if set_id else f"{base}.{ext}"
    path = os.path.join(core.ROOT, "projections", fn)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return fn


# ---------------------------------------------------------------- validation

def _diff_data(a, b, prefix=""):
    from .stages import format_stage_compact, is_stage_envelope
    if is_stage_envelope(a) or is_stage_envelope(b):
        return [] if a == b else [(prefix or "(root)", format_stage_compact(a) if is_stage_envelope(a) else a, format_stage_compact(b) if is_stage_envelope(b) else b)]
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
        target_set = eff_set or "@head"
        resolved_set_label = target_set
        snap = resolve_head(st) if target_set == "@head" else resolve(st, target_set)
        for eid, e in sorted(snap["entities"].items()):
            rec = dict(e)
            if eid in snap["requirements"]:
                rec["resolved"] = snap["requirements"][eid]
            items.append(rec)
    elif kind == "binding":
        if not active_only and st.get("_retired_bindings_pruned"):
            needs_retired = any(
                b.get("_pruned") and (not eff_set or eff_set == "@head" or b["input_set"] == eff_set)
                for b in st["bindings"].values()
            )
            if needs_retired:
                ensure_full_bindings(st)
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
                "freshness": bs["freshness"], "suspect": bool(bs.get("suspect")), "suspect_reason": bs.get("suspect_reason"),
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

