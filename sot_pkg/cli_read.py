"""Read-side CLI handlers: delta, discover, read, query, schema, compare.

Split out of cli.py in Cycle 34; re-exported by sot_pkg.cli."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

from . import core
from .core import (
    BUILTIN_RENDERERS,
    EVENT_TYPES,
    OPS5,
    PERMISSIONS,
    RENDERERS,
    GENERIC_ROLES,
    ROLES,
    STATUSES,
    store_permissions,
    store_roles,
    HeadConflictError,
    LeaseConflictError,
    SchemaValidationError,
    SubjectConflictError,
    SotError,
    acquire_lease,
    enforce_leases,
    lease_diagnostics,
    respect_leases_enabled,
    export_bundle,
    import_bundle,
    list_leases,
    release_lease,
    _find_any,
    check_expected_head,
    check_expected_subject_versions,
    check_role,
    compute_delta,
    default_input_set,
    ensure_events,
    ensure_full_bindings,
    filter_warnings_since,
    hydrate_binding,
    cached_state,
    clear_snapshot,
    seal_checkpoint,
    snapshot_path,
    verify_checkpoints,
    write_snapshot,
    load_events,
    manifest,
    now_iso,
    open_issues,
    read_json,
    replay,
    resolve,
    resolve_head,
    resolved_issues,
    seal,
    set_root,
    sha,
    short,
    state_head,
)
from .schema_check import (
    append_event,
    append_events_batch,
    get_schema_contract,
    validate,
    validate_event_schema,
)
from .calcs_dag import (
    _run_level_parallel,
    _topo_levels_bindings,
    _topo_sort_bindings,
    binding_state,
    calc_dependencies,
    build_inherited_binding_events,
    run_simulate,
    select_inputs,
)
from .plugins import available_renderers, get_calcs_dir
from .sync import DeltaConflictError, export_delta, import_delta
from .lineage import lineage, render_lineage_md
from .context import context_pack
from .views import (
    _fmt_val,
    _project_summary_parts,
    build_typed_discover_payload,
    compare_sets,
    materialize,
    query_records,
    render,
    write_projection,
)


def _print_delta_text(delta, role=None):
    print(f"== delta {delta['from_event']} -> {delta['head_event']} ({delta['new_events_count']} new events) ==")
    if role:
        print(f"role: {role}")
    if delta["changed_entities"]:
        print("changed_entities: " + ", ".join(f"{e['id']}@v{e['version']}({e['status']})" for e in delta["changed_entities"]))
    if delta["new_input_sets"]:
        print("new_input_sets: " + ", ".join(delta["new_input_sets"]))
    if delta["updated_bindings"]:
        print("updated_bindings: " + ", ".join(delta["updated_bindings"]))
    if delta["retired_bindings"]:
        print(f"retired_bindings ({len(delta['retired_bindings'])}): " + ", ".join(delta["retired_bindings"]))
    if delta["updated_views"]:
        print("updated_views: " + ", ".join(delta["updated_views"]))
    if delta["opened_issues"]:
        for i in delta["opened_issues"]:
            print(f"opened_issue: {i['id']} [{i['severity']}] affects={','.join(i['affects'])} — {i['summary']}")
    if delta["resolved_issues"]:
        for i in delta["resolved_issues"]:
            print(f"resolved_issue: {i['id']} — {i['summary']}")
    print("stale_bindings: " + (", ".join(delta["stale_bindings"]) or "(none)"))


def cmd_delta(a):
    st = cached_state()
    role = getattr(a, "role", None)
    if role:
        check_role(role, "discover")
        from .acl import scoped_state
        st, _ = scoped_state(st, role=role)
    fp_flag = bool(getattr(a, "full_provenance", False))
    delta = compute_delta(st, a.since, full_provenance=fp_flag)
    lim = getattr(a, "limit", None)
    cur = getattr(a, "cursor", None)
    if lim is not None or cur is not None:
        from .acl import paginate_items
        page, trunc_env = paginate_items(delta.get("changed_entities") or [], limit=lim, cursor=cur)
        delta = dict(delta, changed_entities=page, truncation=trunc_env)
    if fp_flag:
        print(json.dumps(delta, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(delta, separators=(",", ":"), ensure_ascii=False))
    return 0




def cmd_discover(a):
    st = cached_state()
    if getattr(a, "role", None):
        from .acl import scoped_state
        st, _ = scoped_state(st, role=a.role)
    m = manifest()
    if getattr(a, "since", None):
        if a.role and a.role not in store_permissions():
            raise SotError(f"unknown role '{a.role}'")
        delta = compute_delta(st, a.since)
        if a.json:
            print(json.dumps(delta, indent=2, ensure_ascii=False))
        else:
            _print_delta_text(delta, role=a.role)
        return 0
    index = materialize(st)
    if a.json:
        typed = build_typed_discover_payload(
            st, m, index, show_all=bool(getattr(a, "all", False)), role=a.role
        )
        print(json.dumps(typed, indent=2, ensure_ascii=False))
        return 0
    p = st["entities"].get(st["project"] or "", {})
    pd = p.get("data", {})
    print(f"== {m['name']} v{m['version']} — agent orientation ==")
    if p:
        parts = _project_summary_parts(pd)
        suffix = (" | " + " | ".join(parts)) if parts else ""
        print(f"project: {p.get('title')}{suffix}")
    print(f"primary record: events/events.jsonl ({index['counts']['events']} events, head {index['head_event']}/{short(index['log_head'])})")
    c = index["counts"]
    print(f"counts: entities={c['entities']} input_sets={c['input_sets']} bindings={c['bindings']} "
          f"views={c['views']} issues={c['issues']}")
    print("status: " + ", ".join(f"{k}={v}" for k, v in index["status_counts"].items()))
    from .governance import governance_summary
    gov = governance_summary(st, m)
    bl_ids = [b["id"] for b in gov.get("active_baselines") or []]
    cc_str = f"{gov['change_control']} (baselines: {', '.join(bl_ids)})" if bl_ids else gov["change_control"]
    sod_str = " | sod=on" if gov.get("separation_of_duties") else ""
    print(f"governance: authority={gov['authority_policy']} | change_control={cc_str} | provenance={gov['require_field_provenance']}{sod_str}")
    schemas_dir = os.path.join(core.ROOT, "schemas")
    if os.path.isdir(schemas_dir):
        n_sch = len([f for f in os.listdir(schemas_dir) if f.endswith(".json")])
        print(f"schemas: {n_sch} files (see manifest.json)")
    def_set = default_input_set(st)
    show_all = bool(getattr(a, "all", False))
    print(f"default_input_set: {def_set}")
    from .missing_inputs import list_missing_inputs
    open_mis = list_missing_inputs(st, include_closed=False)
    if open_mis:
        print(f"missing_inputs ({len(open_mis)} referenced, not provided):")
        for mi in open_mis:
            pg = f" p.{mi['citing_page']}" if mi.get("citing_page") is not None else ""
            sc = ", ".join(mi.get("affected_scope") or []) or "unscoped"
            print(f"  - {mi['subject']} -> {mi['target_id']} (cited by {mi['citing_doc']}{pg}; affects: {sc})")
    for label in ("entities", "input_sets", "bindings", "views", "issues"):
        if label == "input_sets":
            if show_all:
                rows = [f"{k} ({v['kind']}, {v['status']})" for k, v in sorted(st["input_sets"].items())]
                print("input_sets:")
            else:
                rows = index["input_sets"]
                hidden = index.get("historical_input_sets_count", 0)
                print(f"input_sets (active; {hidden} historical omitted, pass --all):")
            for x in rows:
                tag = " [default]" if x.split(" ", 1)[0] == def_set else ""
                print("  - " + x + tag)
            continue
        if label == "bindings":
            if not show_all and def_set:
                shown = list(index["bindings"])
                other = dict(index.get("other_set_bindings_counts") or {})
                ret_n = index.get("retired_bindings_count", 0)
                print(f"bindings ({def_set}):")
                for x in shown:
                    print("  - " + x)
                if not shown:
                    print("  - (none)")
                if other or ret_n:
                    parts = [f"{k} ({v})" for k, v in sorted(other.items())]
                    if ret_n:
                        parts.append(f"retired ({ret_n})")
                    print(f"  [other sets: {', '.join(parts)}; pass --all to list]")
                continue
            print("bindings:")
            all_b = []
            for b in sorted(st["bindings"].values(), key=lambda x: x["id"]):
                bs = binding_state(st, b)
                ret_tag = " [retired]" if b.get("retired") else ""
                deps = f" deps={','.join(bs['depends_on'])}" if bs.get("depends_on") else ""
                all_b.append(f"{b['id']} -> {b['input_set']} [{b['engine'].get('name')}@{b['engine'].get('version')}] "
                             f"{bs['run_state']}/{bs['freshness']}, {b['status']}{deps}{ret_tag}")
            for x in all_b:
                print("  - " + x)
            if not all_b:
                print("  - (none)")
            continue
        if label == "issues":
            print("issues:")
            rows = [f"{i['id']} [{i['severity']}] affects={','.join(i['affects'])}: {i['summary']} ({i['status']})"
                    for i in index["issues"]]
            if show_all:
                for i in resolved_issues(st):
                    rows.append(f"{i['id']} [{i['severity']}] -> resolved ({i['resolution']['event_id']}): {i['summary']}")
            for x in rows:
                print("  - " + x)
            if not rows:
                print(f"  - (none; {index.get('resolved_issues_count', 0)} resolved)")
            continue
        print(f"{label}:")
        rows = list(index[label])
        if label == "bindings" and show_all:
            retired_ids = sorted(bid for bid, b in st["bindings"].items() if b.get("retired"))
            rows += [f"{rid} [retired]" for rid in retired_ids]
        for x in rows:
            print("  - " + x)
        if not rows:
            print("  - (none)")
    prelim = sorted(k for k, e in st["entities"].items() if e["status"] == "Preliminary")
    print(f"open Preliminary entities: {len(prelim)} (see entities above)")
    ops_names = ", ".join(op["op"] for op in m["agent_contract"])
    print(f"agent contract ({len(m['agent_contract'])} ops): {ops_names} (usage in manifest.json)")
    perms = store_permissions()
    manifest_roles = [r for r in store_roles(include_system=False) if r in perms]
    role_tags = [f"{r}*" if "verify" in perms[r] else r for r in manifest_roles]
    print("roles (*=verify): " + ", ".join(role_tags))
    if a.role:
        if a.role not in perms:
            raise SotError(f"unknown role '{a.role}'")
        print(f"you are acting as '{a.role}'; permitted: " + ", ".join(o for o in OPS5 + ["verify"] if o in perms[a.role]))
    from .handover import governance_v2_orientation_summary
    from .coverage import store_coverage_warnings
    _gv2 = governance_v2_orientation_summary(st)
    if _gv2 and _gv2.get("rejected_alternatives"):
        print(f"rejected_alternatives ({len(_gv2['rejected_alternatives'])}):")
        for _ra in _gv2["rejected_alternatives"]:
            print(f"  - {_ra['subject']} ({_ra['phase']}, {_ra['decision_ref']}): {_ra['option']}")
    _cov_w = store_coverage_warnings(st)
    if _cov_w:
        print(f"coverage_warnings ({len(_cov_w)}):")
        for _cw in _cov_w:
            print(f"  - {_cw['entity_id']}: {_cw['message']}")
    reads = []
    if os.path.exists(os.path.join(core.ROOT, "views", "index.json")):
        reads.append("views/index.json")
    reads.append("sot.py schema --event <type>")
    print(f"next reads: {', '.join(reads)}")
    return 0


def attach_read_ergonomics_args(r, q):
    r.add_argument("--fields", help="comma-separated field names or dotted paths to project on entity reads")
    r.add_argument("--compact", action="store_true", help="emit compact single-line JSON")
    q.add_argument("--search", action="append", default=[], help="case-insensitive full-text substring filter (repeatable; all terms must match)")
    q.add_argument("--summary", action="store_true", help="return compact summary fields (id, kind, title, status, version)")
    q.add_argument("--compact", action="store_true", help="emit compact single-line JSON")


def _project_fields(rec, fields):
    if not fields or not isinstance(rec, dict):
        return rec
    out = {}
    if "id" in rec:
        out["id"] = rec["id"]
    for f in fields:
        if "." in f:
            cur = rec
            ok = True
            for part in f.split("."):
                if isinstance(cur, dict) and part in cur:
                    cur = cur[part]
                else:
                    ok = False
                    break
            if ok:
                out[f] = cur
        elif f in rec:
            out[f] = rec[f]
        elif isinstance(rec.get("data"), dict) and f in rec["data"]:
            out.setdefault("data", {})[f] = rec["data"][f]
    return out


def _resolve_single_read(a, st, snap, set_id, target, suspect_items=None):
    from .aliases import resolve_entity_alias
    from .read_status import enrich_entity_read
    canon_target, alias_meta = resolve_entity_alias(st, target, snap_entities=snap["entities"])
    if isinstance(alias_meta, dict) and alias_meta.get("ambiguous"):
        raise SotError(f"ambiguous target '{target}': matches {', '.join(alias_meta.get('candidates') or [])}")
    target = canon_target
    issue_matches = [i for i in st["issues"] if i["id"] == target] if target else []
    if target is None or target == "state":
        if set_id == "@head" and st.get("_retired_bindings_pruned"):
            ensure_full_bindings(st)
        return {
            "entities": snap["entities"],
            "requirements_resolved": snap["requirements"],
            "bindings": [
                dict(b, state=binding_state(st, b))
                for b in st["bindings"].values()
                if set_id == "@head" or b["input_set"] == set_id
            ],
            "views": [
                v for v in st["views"].values()
                if set_id == "@head" or v["input_set"] in (set_id, "default")
            ],
            "issues": st["issues"],
        }
    if target in st["input_sets"]:
        iset_snap = resolve(st, target)
        body = {k: v for k, v in st["input_sets"][target].items() if not k.startswith("_")}
        body["is_default"] = (target == default_input_set(st))
        body["resolved_hash"] = iset_snap["input_set_hash"]
        body["resolved_members_count"] = len(iset_snap["entities"])
        return body
    if issue_matches:
        return issue_matches[-1]
    if target in snap["entities"]:
        from .governed_reads import is_governed_reads_active, parse_read_mode, resolve_entity_read
        _rm = getattr(a, "read_mode", None)
        if _rm is not None and str(_rm).strip():
            parse_read_mode(_rm, st=st)
        if is_governed_reads_active(st):
            from .governed_reads_envelope import attach_governed_envelope
            body = resolve_entity_read(st, target, read_mode=_rm, stage=getattr(a, "stage", None), compact=bool(getattr(a, "compact", False)))
            if isinstance(body, dict) and body.get("exists_in_baseline") is False:
                return body
            body = body or snap["entities"][target]
            body = attach_governed_envelope(st, target, body, read_mode=_rm, stage=getattr(a, "stage", None), compact=bool(getattr(a, "compact", False)))
        else:
            body = snap["entities"][target]
        if target in snap["requirements"]:
            body = dict(body, resolved=snap["requirements"][target])
        if getattr(a, "normalized", False):
            from .quantities import build_unit_table, normalized_entity_quantities
            mdoc = {}
            try:
                mdoc = manifest()
            except Exception:
                pass
            nsi = normalized_entity_quantities(body.get("data") or {}, unit_table=build_unit_table(st), mdoc=mdoc)
            if nsi:
                body = dict(body, normalized_si=nsi)
        if getattr(a, "include_candidates", False):
            from .claims import entity_claims
            body = dict(body, claims=[c.to_dict() for c in entity_claims(body, include_candidates=True)])
        from .stages import entity_stage_summaries, is_stage_envelope, unwrap_stage_value
        ss = entity_stage_summaries(body.get("data"))
        if ss:
            body = dict(body, stages_summary=ss)
            if getattr(a, "stage", None):
                resolved_d = {}
                for fk, fv in (body.get("data") or {}).items():
                    if is_stage_envelope(fv):
                        ok, sv, _, _ = unwrap_stage_value(fv, stage=a.stage)
                        if ok:
                            resolved_d[fk] = sv
                    else:
                        resolved_d[fk] = fv
                body = dict(body, stage_view=a.stage, stage_data=resolved_d)
        body = enrich_entity_read(
            st, target, body,
            resolved_from_alias=alias_meta,
            context_filter=getattr(a, "context_filter", None),
            suspect_items=suspect_items,
        )
        return body
    if target in st["entities"]:
        raise SotError(f"{target} exists but is not a member of input set {set_id}")
    if isinstance(target, str) and target.startswith("calc:") and "@" in target:
        from .cases_dag import resolve_multicase_selector_read
        return resolve_multicase_selector_read(st, target, input_set=set_id, read_mode=getattr(a, "read_mode", None))
    if target in st["bindings"]:
        from .governed_reads_envelope import resolve_calc_binding_read
        return resolve_calc_binding_read(
            st, target,
            read_mode=getattr(a, "read_mode", None),
            compact=bool(getattr(a, "compact", False)),
        )
    if target in (st.get("baselines") or {}):
        return dict(st["baselines"][target])
    if target in st["views"]:
        return st["views"][target]
    ev = [e for e in ensure_events(st) if e["event_id"] == target]
    if not ev:
        raise SotError(f"unknown target '{target}'")
    return ev[0]


def cmd_read(a):
    from .gov_principals import get_principal_context
    _pctx = get_principal_context()
    role = getattr(a, "role", None) or (_pctx.get("role") if _pctx.get("actor_assurance") == "token_bound" else None) or "observer"
    purpose = (getattr(a, "purpose", None) or "read").strip()
    check_role(role, "read")
    if not purpose:
        raise SotError("read requires --purpose")
    from .cli_lifecycle import load_state_for_read_args
    from .acl import assert_subject_readable
    st = load_state_for_read_args(a)
    raw_target = a.target
    targets = [t.strip() for t in raw_target.split(",") if t.strip()] if (raw_target and "," in raw_target) else None
    from .aliases import resolve_entity_alias
    from .read_status import _safe_suspect_items
    if targets:
        for t in targets:
            _ct, _ = resolve_entity_alias(st, t)
            assert_subject_readable(st, _ct, role=role)
    elif raw_target:
        _ct, _ = resolve_entity_alias(st, raw_target)
        assert_subject_readable(st, _ct, role=role)
    raw_set = a.input_set
    if raw_set in (None, "@head"):
        set_id = "@head"
        snap = resolve_head(st)
    else:
        set_id = default_input_set(st) if raw_set == "default" else raw_set
        snap = resolve(st, set_id)
    receipt = {
        "op": "read",
        "role": role,
        "purpose": purpose,
        "input_set": set_id,
        "input_set_hash": snap["input_set_hash"],
        "log_head": state_head(st)[1],
        "permitted_ops": [o for o in OPS5 + ["verify"] if o in store_permissions().get(role, set())],
    }
    if getattr(a, "as_of", None) is not None:
        receipt["as_of"] = a.as_of
    if getattr(a, "effective_at", None) is not None:
        receipt["effective_at"] = a.effective_at
    from .governed_reads import is_governed_reads_active, parse_read_mode
    _rm_top = getattr(a, "read_mode", None)
    if _rm_top is not None and str(_rm_top).strip():
        parse_read_mode(_rm_top, st=st)
    if is_governed_reads_active(st):
        receipt["read_mode"] = parse_read_mode(_rm_top, st=st)
    fields = [f.strip() for f in (getattr(a, "fields", None) or "").split(",") if f.strip()] or None
    compact = bool(getattr(a, "compact", False))
    dump_kw = {"separators": (",", ":"), "ensure_ascii": False} if compact else {"indent": 2, "ensure_ascii": False}
    _sus = _safe_suspect_items(st)
    if targets:
        results = {t: _project_fields(_resolve_single_read(a, st, snap, set_id, t, suspect_items=_sus), fields) for t in targets}
        print(json.dumps({"read_receipt": receipt, "count": len(results), "results": results}, **dump_kw))
        return 0
    body = _project_fields(_resolve_single_read(a, st, snap, set_id, raw_target, suspect_items=_sus), fields)
    print(json.dumps({"read_receipt": receipt, "result": body}, **dump_kw))
    return 0

_SUMMARY_FIELDS = {
    "entity": ["id", "kind", "title", "status", "version"],
    "issue": ["id", "severity", "state", "affects", "summary"],
    "binding": ["id", "input_set", "engine", "freshness", "suspect", "status"],
    "input_set": ["id", "kind", "status"],
}


def cmd_query(a):
    if a.role:
        check_role(a.role, "read")
    st = cached_state()
    from .governed_reads import resolve_store_state_for_mode
    st = resolve_store_state_for_mode(st, read_mode=getattr(a, "read_mode", None))
    if a.role:
        from .acl import scoped_state
        st, _ = scoped_state(st, role=a.role)
    fields = [f.strip() for f in a.fields.split(",") if f.strip()] if a.fields else None
    search_terms = [t.strip().lower() for t in (getattr(a, "search", None) or []) if t and t.strip()]
    use_summary = bool(getattr(a, "summary", False)) and not fields
    _q_kind = a.kind
    _q_where = list(getattr(a, "where", None) or [])
    if _q_kind not in ("entity", "binding", "issue", "input_set"):
        _q_where.append(f"kind={_q_kind}")
        _q_kind = "entity"
    res = query_records(
        st,
        kind=_q_kind,
        input_set=a.input_set,
        status=a.status,
        id_prefix=a.id_prefix,
        active_only=bool(a.active_only),
        fields=None if search_terms else (fields or (_SUMMARY_FIELDS.get(_q_kind) if use_summary else None)),
        where=_q_where,
    )
    key = "items" if "items" in res else ("records" if "records" in res else None)
    if search_terms and key and isinstance(res.get(key), list):
        filtered = []
        for item in res[key]:
            blob = json.dumps(item, ensure_ascii=False).lower()
            if all(term in blob for term in search_terms):
                filtered.append(item)
        proj = fields or (_SUMMARY_FIELDS.get(a.kind) if use_summary else None)
        if proj:
            filtered = [_project_fields(it, proj) for it in filtered]
        res[key] = filtered
        res["count"] = len(filtered)
        res.setdefault("filters", {})["search"] = search_terms
    lim = getattr(a, "limit", None)
    cur = getattr(a, "cursor", None)
    if lim is not None or cur is not None:
        from .acl import paginate_items
        if key and isinstance(res.get(key), list):
            page, trunc_env = paginate_items(res[key], limit=lim, cursor=cur)
            res[key] = page
            res["count"] = len(page)
            res["truncation"] = trunc_env
    if _q_kind == "entity" and key and isinstance(res.get(key), list) and (getattr(a, "full", False) or (not use_summary and not fields)):
        from .governed_reads_envelope import attach_governed_envelope
        from .read_status import _safe_suspect_items, enrich_entity_read
        _qsus = _safe_suspect_items(st)
        _q_compact = bool(getattr(a, "compact", False))
        res[key] = [
            attach_governed_envelope(st, it["id"], enrich_entity_read(st, it["id"], it, suspect_items=_qsus), read_mode=getattr(a, "read_mode", None), compact=_q_compact)
            if isinstance(it, dict) and "id" in it else it
            for it in res[key]
        ]
    if st.get("_read_mode"):
        res["read_mode"] = st["_read_mode"]
    if a.role:
        res["read_receipt"] = {
            "op": "query",
            "role": a.role,
            "purpose": a.purpose or "query",
            "log_head": state_head(st)[1],
        }
    compact = bool(getattr(a, "compact", False))
    dump_kw = {"separators": (",", ":"), "ensure_ascii": False} if compact else {"indent": 2, "ensure_ascii": False}
    print(json.dumps(res, **dump_kw))
    return 0


def cmd_schema(a):
    if getattr(a, "role", None):
        check_role(a.role, "discover")
    full = bool(getattr(a, "full", False))
    contract = get_schema_contract(op=a.op, event_type=a.event, full=full)
    if full or a.op or a.event:
        print(json.dumps(contract, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(contract, separators=(",", ":"), ensure_ascii=False))
    return 0


def cmd_compare(a):
    st = cached_state()
    if getattr(a, "role", None):
        check_role(a.role, "read")
        from .acl import scoped_state
        st, _ = scoped_state(st, role=a.role)
    calcs = [c.strip() for c in a.calcs.split(",") if c.strip()] if getattr(a, "calcs", None) else None
    fields = [f.strip() for f in a.fields.split(",") if f.strip()] if getattr(a, "fields", None) else None
    cmp = compare_sets(
        st, a.set_a, a.set_b,
        only_shared=getattr(a, "only_shared", False),
        calcs=calcs,
        fields=fields,
    )
    if a.format == "json" or getattr(a, "json", False):
        print(json.dumps(cmp, indent=2, ensure_ascii=False))
        return 0
    sa, sb = cmp["set_a"], cmp["set_b"]
    L = [
        f"# Comparison: {sa['id']} vs {sb['id']}",
        f"- `{sa['id']}`: {sa['members']} entities, hash `{short(sa['hash'])}`",
        f"- `{sb['id']}`: {sb['members']} entities, hash `{short(sb['hash'])}`",
    ]
    if "entity_deltas" in cmp:
        L += ["", "## Entity & override differences"]
        ex = cmp.get("excluded_unshared_entities") or {}
        if cmp.get("only_shared") and (ex.get("only_in_a") or ex.get("only_in_b")):
            parts = []
            if ex.get("only_in_a"):
                parts.append(f"only in {sa['id']}: {', '.join(ex['only_in_a'])}")
            if ex.get("only_in_b"):
                parts.append(f"only in {sb['id']}: {', '.join(ex['only_in_b'])}")
            L.append(f"- _(filtered --only-shared; excluded {'; '.join(parts)})_")
        if not cmp["entity_deltas"]:
            L.append("- (no entity differences)")
        for ed in cmp["entity_deltas"]:
            L.append(f"- `{ed['entity']}` ({ed['change']}, v{ed['version_a']} -> v{ed['version_b']})")
            for df in ed["diffs"]:
                L.append(f"  - `{df['path']}`: {_fmt_val(df['a'])} -> {_fmt_val(df['b'])}")
    if "requirement_deltas" in cmp:
        L += ["", "## Effective requirements"]
        for rd in cmp["requirement_deltas"]:
            L.append(f"- `{rd['requirement']}` (conflicts: {rd['conflicts_a']} vs {rd['conflicts_b']})")
            L += [f"| parameter | {sa['id']} | {sb['id']} | changed |", "|---|---|---|---|"]
            for pr in rd["parameters"]:
                va = f"{_fmt_val(pr['a']['effective'])} ({pr['a']['winner']})"
                vb = f"{_fmt_val(pr['b']['effective'])} ({pr['b']['winner']})"
                L.append(f"| {pr['parameter']} | {va} | {vb} | {'YES' if pr['changed'] else 'no'} |")
    if "calculation_deltas" in cmp:
        L += ["", "## Calculation results"]
        if not cmp["calculation_deltas"]:
            L.append("- (no calculation bindings on either set)")
        for cd in cmp["calculation_deltas"]:
            L.append(f"### {cd['engine']} (`{cd['binding_a'] or '–'}` [{cd['status_a']}] vs `{cd['binding_b'] or '–'}` [{cd['status_b']}])")
            if cd["metrics"]:
                L += [f"| metric | {sa['id']} | {sb['id']} | delta (B-A) |", "|---|---|---|---|"]
                for m in cd["metrics"]:
                    d_str = f"{m['delta']:+g}" if m["delta"] is not None else "–"
                    L.append(f"| {m['metric']} | {_fmt_val(m['a'])} | {_fmt_val(m['b'])} | {d_str} |")
            else:
                L.append("- (no recorded result metrics)")
            L.append("")
    print("\n".join(L))
    return 0

def cmd_issues(a):
    if getattr(a, "role", None):
        check_role(a.role, "read")
    st = cached_state()
    if getattr(a, "role", None):
        from .acl import scoped_state
        st, _ = scoped_state(st, role=a.role)
    state_filter = getattr(a, "state", "open") or "open"
    affects_filter = getattr(a, "affects", None)
    sev_filter = getattr(a, "severity", None)
    items = []
    for iss in st["issues"]:
        ist = iss.get("state", "open")
        if state_filter != "all" and ist != state_filter:
            continue
        if affects_filter and affects_filter not in (iss.get("affects") or []):
            continue
        if sev_filter and iss.get("severity") != sev_filter:
            continue
        items.append(iss)
    items.sort(key=lambda x: x["id"])
    print(json.dumps({
        "op": "issues",
        "state": state_filter,
        "count": len(items),
        "head_event": state_head(st)[0],
        "issues": items,
    }, indent=2, ensure_ascii=False))
    return 0


__all__ = ['_print_delta_text', 'attach_read_ergonomics_args', 'cmd_delta', 'cmd_discover', 'cmd_read', 'cmd_query', 'cmd_schema', 'cmd_compare', 'cmd_issues']
