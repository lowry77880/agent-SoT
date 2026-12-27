"""CLI command handlers and argparse entrypoint for house-sot."""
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
    delta = compute_delta(st, a.since)
    if getattr(a, "role", None):
        check_role(a.role, "discover")
    print(json.dumps(delta, indent=2, ensure_ascii=False))
    return 0




def cmd_discover(a):
    st = cached_state()
    m = manifest()
    if getattr(a, "since", None):
        if a.role and a.role not in PERMISSIONS:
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
    print("status vocabulary: " + " | ".join(STATUSES) + "   counts: "
          + ", ".join(f"{k}={v}" for k, v in index["status_counts"].items()))
    schemas_dir = os.path.join(core.ROOT, "schemas")
    if os.path.isdir(schemas_dir):
        print("schemas: " + ", ".join(sorted(os.listdir(schemas_dir))))
    def_set = default_input_set(st)
    show_all = bool(getattr(a, "all", False))
    print(f"default_input_set: {def_set}")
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
    print(f"agent contract ({len(m['agent_contract'])} ops):")
    for op in m["agent_contract"]:
        print(f"  - {op['op']}: {op['usage']}")
    manifest_roles = [r for r in (m.get("roles") or ROLES[:-1]) if r in PERMISSIONS]
    role_tags = [f"{r}*" if "verify" in PERMISSIONS[r] else r for r in manifest_roles]
    print("roles (*=verify): " + ", ".join(role_tags))
    if a.role:
        if a.role not in PERMISSIONS:
            raise SotError(f"unknown role '{a.role}'")
        print(f"you are acting as '{a.role}'; permitted: " + ", ".join(o for o in OPS5 + ["verify"] if o in PERMISSIONS[a.role]))
    reads = []
    if os.path.exists(os.path.join(core.ROOT, "views", "index.json")):
        reads.append("views/index.json")
    reads.append("sot.py schema --json")
    print(f"next reads: {', '.join(reads)}")
    return 0


def cmd_read(a):
    check_role(a.role, "read")
    if not (a.purpose or "").strip():
        raise SotError("read requires --purpose")
    st = cached_state()
    target = a.target
    raw_set = a.input_set
    if raw_set == "@head":
        set_id = "@head"
        snap = resolve_head(st)
    else:
        set_id = default_input_set(st) if raw_set in (None, "default") else raw_set
        snap = resolve(st, set_id)
    receipt = {
        "op": "read",
        "role": a.role,
        "purpose": a.purpose,
        "input_set": set_id,
        "input_set_hash": snap["input_set_hash"],
        "log_head": state_head(st)[1],
        "permitted_ops": [o for o in OPS5 + ["verify"] if o in PERMISSIONS[a.role]],
    }
    issue_matches = [i for i in st["issues"] if i["id"] == target] if target else []
    if target is None or target == "state":
        if set_id == "@head" and st.get("_retired_bindings_pruned"):
            ensure_full_bindings(st)
        body = {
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
    elif target in st["input_sets"]:
        iset_snap = resolve(st, target)
        body = {k: v for k, v in st["input_sets"][target].items() if not k.startswith("_")}
        body["is_default"] = (target == default_input_set(st))
        body["resolved_hash"] = iset_snap["input_set_hash"]
        body["resolved_members_count"] = len(iset_snap["entities"])
    elif issue_matches:
        body = issue_matches[-1]
    elif target in snap["entities"]:
        body = snap["entities"][target]
        if target in snap["requirements"]:
            body = dict(body, resolved=snap["requirements"][target])
    elif target in st["entities"]:
        raise SotError(f"{target} exists but is not a member of input set {set_id}")
    elif target in st["bindings"]:
        b = hydrate_binding(st, target)
        body = dict(b, state=binding_state(st, b))
    elif target in st["views"]:
        body = st["views"][target]
    else:
        ev = [e for e in ensure_events(st) if e["event_id"] == target]
        if not ev:
            raise SotError(f"unknown target '{target}'")
        body = ev[0]
    print(json.dumps({"read_receipt": receipt, "result": body}, indent=2, ensure_ascii=False))
    return 0


def cmd_query(a):
    if a.role:
        check_role(a.role, "read")
    st = cached_state()
    fields = [f.strip() for f in a.fields.split(",") if f.strip()] if a.fields else None
    res = query_records(
        st,
        kind=a.kind,
        input_set=a.input_set,
        status=a.status,
        id_prefix=a.id_prefix,
        active_only=bool(a.active_only),
        fields=fields,
        where=getattr(a, "where", None),
    )
    if a.role:
        res["read_receipt"] = {
            "op": "query",
            "role": a.role,
            "purpose": a.purpose or "query",
            "log_head": state_head(st)[1],
        }
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_schema(a):
    contract = get_schema_contract(op=a.op, event_type=a.event)
    print(json.dumps(contract, indent=2, ensure_ascii=False))
    return 0


def cmd_compare(a):
    st = cached_state()
    calcs = [c.strip() for c in a.calcs.split(",") if c.strip()] if getattr(a, "calcs", None) else None
    fields = [f.strip() for f in a.fields.split(",") if f.strip()] if getattr(a, "fields", None) else None
    cmp = compare_sets(
        st, a.set_a, a.set_b,
        only_shared=getattr(a, "only_shared", False),
        calcs=calcs,
        fields=fields,
    )
    if a.format == "json":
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


def _evidence(items):
    out = []
    for it in items or []:
        kind, _, ref = it.partition(":")
        if not ref:
            kind, ref = "statement", it
        out.append({"kind": kind, "ref": ref})
    return out


def _parents_ok(parents):
    ids = {e["event_id"] for e in load_events()}
    for p in parents:
        if p not in ids:
            raise SotError(f"parent {p} not found in log")


def cmd_propose(a):
    check_role(a.role, "propose")
    status = a.status or "Preliminary"
    if status not in STATUSES:
        raise SotError(f"status must be one of {STATUSES}")
    if status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    st = replay(load_events())
    raw_data = getattr(a, "data", None)
    raw_payload = getattr(a, "payload", None)
    if raw_data and raw_payload:
        raise SotError("pass either --data or --payload, not both")
    def _load_json_obj(raw, flag_name):
        if not raw:
            return {}
        txt = raw
        if isinstance(txt, str) and txt.startswith("@"):
            with open(txt[1:], encoding="utf-8") as _f:
                txt = _f.read()
        obj = json.loads(txt) if isinstance(txt, str) else txt
        if not isinstance(obj, dict):
            raise SotError(f"{flag_name} must be a JSON object")
        return obj
    if raw_payload:
        payload = _load_json_obj(raw_payload, "--payload")
        from_data_flag = False
    else:
        payload = _load_json_obj(raw_data, "--data")
        from_data_flag = bool(raw_data)
    if a.type == "status.changed":
        if _find_any(st, a.subject) is None:
            raise SotError(f"unknown subject {a.subject}")
        payload = {"status": status}
    elif a.type == "entity.revised":
        if a.subject not in st["entities"]:
            raise SotError(f"cannot revise unknown entity {a.subject}")
        payload = {"data": payload.get("data", payload)}
    elif a.type in ("entity.created", "requirement.defined", "decision.recorded", "project.defined"):
        if getattr(a, "expected_subject_version", None) is not None:
            check_expected_subject_versions(st, {a.subject: a.expected_subject_version})
        if a.subject in st["entities"]:
            raise SotError(f"{a.subject} already exists; use --type entity.revised")
        # If --data was passed with raw entity fields (not an envelope with 'data' dict), wrap into payload['data']
        if from_data_flag and not (isinstance(payload.get("data"), dict) and any(k in payload for k in ("kind", "title", "refs", "tags"))):
            if not (isinstance(payload.get("data"), dict) and len(payload) == 1):
                payload = {"data": payload}
        if a.kind:
            payload["kind"] = a.kind
        else:
            payload.setdefault("kind", {"requirement.defined": "requirement", "project.defined": "project"}.get(a.type, "decision"))
        if a.title:
            payload["title"] = a.title
        else:
            payload.setdefault("title", a.subject)
        payload.setdefault("data", {})
    elif a.type == "issue.raised":
        payload.setdefault("summary", a.rationale)
    elif a.type == "issue.resolved":
        if not any(i["id"] == a.subject for i in st["issues"]):
            raise SotError(f"cannot resolve unknown issue {a.subject}")
        payload.setdefault("summary", a.rationale)
    elif a.type == "calc.retired":
        if a.subject not in st["bindings"]:
            raise SotError(f"cannot retire unknown binding {a.subject}")
    elif a.type == "view.updated":
        if a.subject not in st["views"]:
            raise SotError(f"cannot update unknown view {a.subject}")
    elif a.type == "input_set.defined":
        if a.subject in st["input_sets"]:
            raise SotError(f"input set {a.subject} already exists (input sets are immutable)")
        payload.setdefault("kind", "baseline")
        if a.title:
            payload["title"] = a.title
        else:
            payload.setdefault("title", a.subject)
        payload.setdefault("members", "*")
        payload.setdefault("overrides", {})
        if payload.get("extends") == "default":
            payload["extends"] = default_input_set(st)
    elif a.type == "input_set.promoted":
        check_role(a.role, "promote")
        if a.subject not in st["input_sets"]:
            raise SotError(f"cannot promote unknown input set {a.subject}")
        payload.setdefault("previous_default", default_input_set(st))
    if a.input_set and not (a.input_set == "default" and a.type in ("view.defined", "view.updated")) and a.input_set not in st["input_sets"]:
        raise SotError(f"unknown input set {a.input_set}")
    parents = a.parents or []
    _parents_ok(parents)
    ts = now_iso()
    actor = a.actor or f"{a.role}.agent"
    evidence = _evidence(a.evidence)
    if not evidence and a.type == "input_set.promoted":
        evidence = [{"kind": "decision", "ref": f"promote:{a.subject}"}]
    if getattr(a, "strict", False) and not evidence:
        raise SotError("propose --strict requires at least one --evidence entry")
    if respect_leases_enabled(getattr(a, "respect_leases", False)):
        enforce_leases([a.subject], actor)
    ev = {"type": a.type, "subject": a.subject, "actor": actor, "role": a.role,
          "timestamp": ts, "rationale": a.rationale, "evidence": evidence,
          "parents": parents, "input_set": a.input_set, "status": status, "payload": payload}
    if a.type == "input_set.defined" and getattr(a, "inherit_bindings", False):
        parent_set = payload.get("extends")
        if not parent_set:
            raise SotError("--inherit-bindings requires payload.extends to reference a parent input set")
        if parent_set not in st["input_sets"]:
            raise SotError(f"--inherit-bindings: unknown parent input set '{parent_set}'")
        check_role(a.role, "bind-calc")
        events_now = load_events()
        sealed_is = seal(ev, events_now[-1] if events_now else None)
        validate_event_schema(sealed_is)
        st_after_is = replay(events_now + [sealed_is])
        inh_evs, id_map = build_inherited_binding_events(
            st_after_is, parent_set, a.subject, sealed_is["event_id"],
            role=a.role, actor=actor, rationale=a.rationale, timestamp=ts, status="Preliminary"
        )
        esv = {a.subject: a.expected_subject_version} if getattr(a, "expected_subject_version", None) is not None else None
        sealed_batch = append_events_batch([ev] + inh_evs, dry_run=a.dry_run, expected_head=getattr(a, "expected_head", None), expected_subject_versions=esv)
        print(json.dumps({
            "dry_run": a.dry_run,
            "appended": not a.dry_run,
            "event": sealed_batch[0],
            "inherited_bindings": [s["subject"] for s in sealed_batch[1:]],
            "inherited_map": id_map,
        }, indent=2, ensure_ascii=False))
        return 0
    esv = {a.subject: a.expected_subject_version} if getattr(a, "expected_subject_version", None) is not None else None
    sealed = append_event(ev, dry_run=a.dry_run, expected_head=getattr(a, "expected_head", None), expected_subject_versions=esv)
    print(json.dumps({"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_bind_calc(a):
    check_role(a.role, "bind-calc")
    st = replay(load_events())
    snap = resolve(st, a.input_set)
    record_run = bool(getattr(a, "record_run", False))
    tool_path = getattr(a, "tool_path", None)
    if not tool_path:
        _, calcs_rel = get_calcs_dir()
        cand_rel = f"{calcs_rel.rstrip('/')}/{a.tool.replace('-', '_')}.py"
        if os.path.isfile(os.path.join(core.ROOT, cand_rel)):
            tool_path = cand_rel
    if a.inputs:
        if isinstance(a.inputs, list):
            selectors = []
            for item in a.inputs:
                s = item.strip()
                if s.startswith("["):
                    selectors.extend(json.loads(s))
                elif s.startswith("{"):
                    selectors.append(json.loads(s))
                else:
                    selectors.append({"selector": s})
        else:
            selectors = json.loads(a.inputs)
    elif record_run and a.id in st["bindings"]:
        selectors = st["bindings"][a.id]["inputs"]
    else:
        selectors = [{"selector": "*"}]
    raw_res = a.result
    if raw_res and raw_res.startswith("@"):
        with open(raw_res[1:], encoding="utf-8") as _f:
            raw_res = _f.read()
    result = json.loads(raw_res) if raw_res else None
    if record_run:
        if a.id not in st["bindings"]:
            raise SotError(f"unknown binding {a.id}")
        if st["bindings"][a.id]["input_set"] != a.input_set:
            raise SotError(f"binding {a.id} is bound to {st['bindings'][a.id]['input_set']}, not {a.input_set}")
        etype = "calc.run_recorded"
    else:
        if a.id in st["bindings"] and not getattr(a, "rebind", False):
            raise SotError(f"binding {a.id} exists; use --record-run to add a run or --rebind to rebind to an input set")
        etype = "calc.bound"
    status = a.status or ("Calculated" if result is not None else "Preliminary")
    if status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    if a.parents:
        parents = a.parents
    elif etype == "calc.bound":
        parents = [st["input_sets"][a.input_set]["event_id"]]
        if a.id in st["bindings"]:
            prev_ev = st["bindings"][a.id]["history"][-1]
            if prev_ev not in parents:
                parents.insert(0, prev_ev)
    else:
        parents = [st["bindings"][a.id]["history"][-1]]
    _parents_ok(parents)
    ev_kind = "calc_run" if etype == "calc.run_recorded" else "calc_spec"
    ev_ref = f"{tool_path or a.tool}@{a.tool_version}"
    evidence = _evidence(a.evidence) if a.evidence else [{"kind": ev_kind, "ref": ev_ref}]
    eng_obj = {"name": a.tool, "version": a.tool_version}
    if tool_path:
        eng_obj["path"] = tool_path
    payload = {"purpose": a.purpose or "", "engine": eng_obj,
               "inputs": selectors, "expects": a.expects if a.expects is not None else (st["bindings"][a.id].get("expects", []) if record_run and a.id in st["bindings"] else []), "input_set_hash": snap["input_set_hash"],
               "input_hash": sha(select_inputs(snap, selectors, st=st, exclude_binding_id=a.id)),
               "run_state": "complete" if result is not None else "pending_run", "result": result}
    if respect_leases_enabled(getattr(a, "respect_leases", False)):
        enforce_leases([a.id], a.actor or f"{a.role}.agent")
    ev = {"type": etype, "subject": a.id, "actor": a.actor or f"{a.role}.agent", "role": a.role,
          "timestamp": now_iso(), "rationale": a.rationale, "evidence": evidence,
          "parents": parents, "input_set": a.input_set, "status": status, "payload": payload}
    esv = {a.id: a.expected_subject_version} if getattr(a, "expected_subject_version", None) is not None else None
    sealed = append_event(ev, dry_run=a.dry_run, expected_head=getattr(a, "expected_head", None), expected_subject_versions=esv)
    print(json.dumps({"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_view(a):
    if a.role:
        check_role(a.role, "view")
    st = cached_state()
    text = render(st, a.name, a.input_set, a.format, full=getattr(a, "full", False))
    set_id = a.input_set or (st["views"].get(a.name) or {}).get("input_set")
    if set_id == "default":
        set_id = default_input_set(st)
    fmt = a.format or (st["views"].get(a.name) or {}).get("format", "markdown")
    if not a.no_write:
        fn = write_projection(a.name, set_id, text, fmt)
        sys.stderr.write(f"[projection written: projections/{fn}]\n")
    print(text, end="")
    return 0



def cmd_validate(a):
    st = cached_state()
    errors, all_warnings = validate(st)
    since_id = getattr(a, "since", None)
    warnings, legacy_warnings = filter_warnings_since(st, all_warnings, since_id)
    strict = bool(getattr(a, "strict", False))
    as_json = bool(getattr(a, "json", False))
    materialized = False
    if not errors:
        materialize(st)
        materialized = True
    ok = (not errors) and (not strict or not warnings)
    if as_json:
        active_b = sum(1 for b in st["bindings"].values() if not b.get("retired"))
        retired_b = sum(1 for b in st["bindings"].values() if b.get("retired"))
        out = {
            "ok": ok,
            "strict": strict,
            "since": since_id,
            "events": state_head(st)[3],
            "entities": len(st["entities"]),
            "input_sets": len(st["input_sets"]),
            "bindings_active": active_b,
            "bindings_retired": retired_b,
            "views": len(st["views"]),
            "issues_open": len(open_issues(st)),
            "issues_resolved": len(resolved_issues(st)),
            "errors": errors,
            "warnings": warnings,
            "legacy_warnings_count": len(legacy_warnings),
            "hash_chain_intact": not any("hash" in e or "prev_hash" in e for e in errors),
            "materialized": materialized,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0 if ok else 1
    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("ERROR " + e)
    leg_note = f" ({len(legacy_warnings)} legacy <= {since_id} omitted)" if since_id else ""
    print(f"validate: {len(st['events'])} events, {len(st['entities'])} entities, {len(st['input_sets'])} input sets, "
          f"{len(st['bindings'])} bindings, {len(st['views'])} views, "
          f"{len(open_issues(st))} open / {len(resolved_issues(st))} resolved issues — "
          f"{len(errors)} errors, {len(warnings)} warnings{leg_note}")
    if materialized:
        print("hash chain: intact; materialized state regenerated")
    return 0 if ok else 1


def cmd_resolve(a):
    st = cached_state()
    print(json.dumps(resolve(st, a.input_set), indent=2, ensure_ascii=False))
    return 0


def cmd_check_stale(a):
    st = cached_state()
    filter_set = getattr(a, "input_set", None)
    if filter_set == "default":
        filter_set = default_input_set(st)
    if filter_set and filter_set not in st["input_sets"]:
        raise SotError(f"unknown input set {filter_set}")
    active_only = getattr(a, "active_only", False)
    flagged, active, retired, shown = 0, 0, 0, 0
    for b in st["bindings"].values():
        if filter_set and b["input_set"] != filter_set:
            continue
        s = binding_state(st, b)
        if s["retired"]:
            retired += 1
            if active_only:
                continue
            shown += 1
            sup = f" -> {s['superseded_by']}" if s.get("superseded_by") else ""
            print(f"RET  {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} "
                  f"retired{sup}")
            continue
        active += 1
        shown += 1
        flag = s["freshness"] != "fresh"
        flagged += flag
        deps = f" deps={','.join(s['depends_on'])}" if s.get("depends_on") else ""
        up = f" stale_upstream={','.join(s['stale_upstream'])}" if s.get("stale_upstream") else ""
        print(f"{'FLAG' if flag else 'OK  '} {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} "
              f"run_state={s['run_state']} freshness={s['freshness']} status={b['status']} "
              f"input_hash={short(s['current_input_hash'])}{deps}{up}")
        for m in s["missing_expected_inputs"]:
            print(f"       missing expected input: {m}")
    if shown == 0:
        print("no matching calculation bindings")
    ret_str = f" ({retired} retired)" if retired else ""
    scope = f" [{filter_set}]" if filter_set else ""
    print(f"check-stale{scope}: {active} active bindings{ret_str}, {flagged} flagged (stale or unrun)")
    return 0


def cmd_materialize(a):
    idx = materialize(replay(load_events()))
    print(json.dumps(idx["counts"]))
    return 0



def cmd_recompute(a):
    check_role(a.role, "bind-calc")
    status = a.status or "Calculated"
    if status not in STATUSES:
        raise SotError(f"status must be one of {STATUSES}")
    if status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    base_events = load_events()
    expected_head = getattr(a, "expected_head", None)
    check_expected_head(base_events, expected_head)
    st = replay(base_events)
    input_set = default_input_set(st) if a.input_set == "default" else a.input_set
    if input_set not in st["input_sets"]:
        raise SotError(f"unknown input set {input_set}")
    snap = resolve(st, input_set)
    targets = [b for b in st["bindings"].values() if b["input_set"] == input_set and not b.get("retired")]
    if a.binding:
        targets = [b for b in targets if b["id"] == a.binding]
        if not targets:
            raise SotError(f"no active binding '{a.binding}' on input set '{input_set}'")
    rc_actor = a.actor or f"{a.role}.agent"
    leases_enforced = respect_leases_enabled(getattr(a, "respect_leases", False))
    lease_diag = lease_diagnostics([b["id"] for b in targets], rc_actor, leases_enforced)
    levels = _topo_levels_bindings(st, targets)
    calcs_dir, _ = get_calcs_dir()
    jobs = getattr(a, "jobs", None)
    max_workers = jobs if (jobs is not None and jobs > 0) else None
    actions = []
    pending_events = []
    cand_events = list(base_events)

    for lvl in levels:
        runnable = []
        for b_init in lvl:
            b = st["bindings"][b_init["id"]]
            eng = b.get("engine") or {}
            epath = eng.get("path")
            if not epath:
                actions.append({"binding": b["id"], "action": "skipped", "reason": "no_engine_path"})
                continue
            script_abs = os.path.realpath(os.path.join(core.ROOT, epath))
            if not script_abs.startswith(calcs_dir + os.sep) or not os.path.isfile(script_abs):
                actions.append({"binding": b["id"], "action": "skipped", "reason": f"script_not_in_calcs:{epath}"})
                continue
            bs = binding_state(st, b)
            if not a.force and bs["freshness"] == "fresh":
                actions.append({"binding": b["id"], "action": "skipped", "reason": "already_fresh"})
                continue
            runnable.append(b)
        if not runnable:
            continue
        if leases_enforced:
            enforce_leases([b["id"] for b in runnable], rc_actor)
        outcomes = _run_level_parallel(st, snap, runnable, max_workers=max_workers)
        for b, (result, eng_info, err) in zip(runnable, outcomes):
            if err:
                raise SotError(err)
            payload = {
                "purpose": b.get("purpose", ""),
                "engine": eng_info,
                "inputs": b["inputs"],
                "expects": b.get("expects", []),
                "input_set_hash": snap["input_set_hash"],
                "input_hash": sha(select_inputs(snap, b["inputs"], st=st, exclude_binding_id=b["id"])),
                "run_state": "complete",
                "result": result,
            }
            ev = {
                "type": "calc.run_recorded",
                "subject": b["id"],
                "actor": a.actor or f"{a.role}.agent",
                "role": a.role,
                "timestamp": now_iso(),
                "rationale": a.rationale,
                "evidence": _evidence(a.evidence) if a.evidence else [{"kind": "calc_run", "ref": f"{eng_info['path']}@{eng_info['version']}"}],
                "parents": [b["history"][-1]],
                "input_set": input_set,
                "status": status,
                "payload": payload,
            }
            pending_events.append(ev)
            sealed_mem = seal(ev, cand_events[-1] if cand_events else None)
            cand_events.append(sealed_mem)
            actions.append({
                "binding": b["id"],
                "action": "dry_run" if a.dry_run else "recorded",
                "event_id": sealed_mem["event_id"],
                "engine": f"{eng_info['name']}@{eng_info['version']}",
            })
        st = replay(cand_events)

    if pending_events:
        sealed_batch = append_events_batch(pending_events, dry_run=a.dry_run, expected_head=expected_head)
        rec_iter = iter(sealed_batch)
        for act in actions:
            if act["action"] in ("dry_run", "recorded"):
                act["event_id"] = next(rec_iter)["event_id"]

    print(json.dumps({"input_set": input_set, "dry_run": a.dry_run, "actions": actions, "lease_diagnostics": lease_diag}, indent=2, ensure_ascii=False))
    return 0


def cmd_simulate(a):
    if a.patch is None or a.patch == "-":
        if sys.stdin.isatty():
            raise SotError("provide --patch <file|JSON|-> or pipe JSON on stdin")
        raw = sys.stdin.read()
    elif a.patch.lstrip().startswith("{"):
        raw = a.patch
    else:
        with open(a.patch, encoding="utf-8") as f:
            raw = f.read()
    patch = json.loads(raw)
    if not isinstance(patch, dict):
        raise SotError("simulate patch must be a JSON object")
    jobs = getattr(a, "jobs", None)
    cli_esv = {}
    for item in (getattr(a, "expected_subject_versions", None) or []):
        if "=" not in item:
            raise SotError(f"--expected-subject-version must be '<subject>=<version>', got '{item}'")
        sk, sv = item.split("=", 1)
        try:
            cli_esv[sk.strip()] = int(sv.strip())
        except ValueError:
            raise SotError(f"--expected-subject-version requires integer version, got '{item}'")
    res = run_simulate(
        patch,
        cli_role=a.role,
        commit=bool(a.commit),
        allow_warnings=bool(a.allow_warnings),
        expected_head=getattr(a, "expected_head", None),
        expected_subject_versions=cli_esv or None,
        max_workers=jobs if (jobs is not None and jobs > 0) else None,
        respect_leases=bool(getattr(a, "respect_leases", False)),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["ok"] else 2


def cmd_append(a):
    """Append fully formed event bodies (seed/maintenance). Validates atomically and seals seq/event_id/hashes."""
    body = json.loads(sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read())
    batch = body if isinstance(body, list) else [body]
    for sealed in append_events_batch(batch, expected_head=getattr(a, "expected_head", None)):
        print(f"appended {sealed['event_id']} {sealed['type']} {sealed['subject']}")
    return 0


def cmd_snapshot(a):
    if getattr(a, "clear", False):
        removed = clear_snapshot(core.LOG)
        out = {"action": "cleared" if removed else "not_present", "path": snapshot_path(core.LOG)}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    info = write_snapshot(cached_state(), core.LOG)
    if getattr(a, "json", False):
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(
            f"snapshot written: v{info['snapshot_version']}, {info['event_count']} events "
            f"({info['active_bindings']} active / {info['retired_bindings']} retired pruned, "
            f"head={info['head_event_id']}, {info['snapshot_bytes']:,} B) -> {info['path']}"
        )
    return 0


def cmd_checkpoint(a):
    if a.verify:
        res = verify_checkpoints()
        if a.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            status = "OK" if res["ok"] else "FAILED"
            print(
                f"checkpoint verify {status}: {res['total_events']} events across "
                f"{len(res['archive_segments'])} archive segment(s), "
                f"{len(res['checkpoints_verified'])} checkpoint(s) verified"
            )
            for err in res["errors"]:
                print(f"  ERROR: {err}", file=sys.stderr)
        return 0 if res["ok"] else 1
    role = a.role or "system"
    check_role(role, "propose")
    res = seal_checkpoint(
        role=role,
        actor=a.actor or f"{role}-checkpoint",
        rationale=a.rationale or ("Seal checkpoint and rotate log segment" if a.rotate else "Seal verifiable checkpoint"),
        rotate=bool(a.rotate),
        expected_head=a.expected_head,
    )
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        ev = res["event"]
        rot = f", rotated={res['archive_segment']}" if res["rotated"] else ""
        print(
            f"checkpoint sealed: {ev['event_id']} (seq={ev['seq']}, state_hash={short(res['state_hash'])}, "
            f"active_log={res['active_log_events']} events{rot})"
        )
    return 0


def init_store(
    target_dir,
    name=None,
    title=None,
    domain="general",
    calcs_dir="calcs",
    input_set="baseline-v1",
    role="admin",
    actor=None,
    force=False,
):
    """Scaffold a clean, zero-domain event-sourced SoT store that passes validate --strict immediately."""
    if role not in PERMISSIONS:
        raise SotError(f"unknown role '{role}'. Known roles: {', '.join(sorted(PERMISSIONS))}")
    abs_dir = os.path.abspath(target_dir)
    man_path = os.path.join(abs_dir, "manifest.json")
    log_path = os.path.join(abs_dir, "events", "events.jsonl")
    if not force and (os.path.exists(man_path) or os.path.exists(log_path)):
        raise SotError(f"store already exists at {abs_dir} (pass --force to overwrite)")
    if os.path.isabs(calcs_dir) or ".." in os.path.normpath(calcs_dir).split(os.sep):
        raise SotError(f"calcs_dir must be a relative path inside the store root: {calcs_dir}")

    raw_name = name or os.path.basename(abs_dir.rstrip(os.sep)) or "sot-store"
    slug = re.sub(r"[^a-z0-9_]+", "_", raw_name.lower()).strip("_") or "store"
    store_title = title or f"{raw_name} — event-sourced source of truth"
    act = actor or f"{role}.init"

    os.makedirs(os.path.join(abs_dir, "events"), exist_ok=True)
    os.makedirs(os.path.join(abs_dir, calcs_dir), exist_ok=True)

    # Copy canonical Draft 2020-12 schemas from engine package root (domain-agnostic renderer enum)
    engine_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_schemas = os.path.join(engine_root, "schemas")
    dst_schemas = os.path.join(abs_dir, "schemas")
    os.makedirs(dst_schemas, exist_ok=True)
    schema_files = []
    if os.path.isdir(src_schemas):
        for fname in sorted(os.listdir(src_schemas)):
            if fname.endswith(".schema.json"):
                src_p = os.path.join(src_schemas, fname)
                dst_p = os.path.join(dst_schemas, fname)
                sdoc = read_json(src_p)
                if isinstance(sdoc.get("$id"), str) and sdoc["$id"].startswith("house-sot/"):
                    sdoc["$id"] = raw_name + "/" + sdoc["$id"].split("/", 1)[1]
                if fname == "view-spec.schema.json":
                    sdoc.setdefault("properties", {}).setdefault("renderer", {})["enum"] = list(BUILTIN_RENDERERS)
                init_roles = list(GENERIC_ROLES)
                if role not in init_roles and role != "system":
                    init_roles.append(role)
                if fname == "event.schema.json":
                    rprop = sdoc.get("properties", {}).get("role")
                    if isinstance(rprop, dict) and "enum" in rprop:
                        rprop["enum"] = init_roles + ["system"]
                with open(dst_p, "w", encoding="utf-8") as sf:
                    json.dump(sdoc, sf, indent=2, ensure_ascii=False)
                    sf.write("\n")
                schema_files.append(f"schemas/{fname}")

    man_doc = {
        "name": raw_name,
        "version": "0.1.0",
        "title": store_title,
        "primary_record": "events/events.jsonl",
        "default_input_set": input_set,
        "live_index": "views/index.json",
        "status_vocabulary": list(STATUSES),
        "requirement_layers": ["national_code", "state_local", "owner", "builder"],
        "roles": list(GENERIC_ROLES) if role in GENERIC_ROLES or role == "system" else list(GENERIC_ROLES) + [role],
        "agent_contract": [
            {"op": "discover", "usage": "sot.py discover [--role <r>] [--since <evt>] [--all] [--json]"},
            {"op": "read", "usage": "sot.py read [<id>] [-s <set|@head>] --role <r> --purpose <why>"},
            {"op": "propose", "usage": "sot.py propose --type <t> --subject <id> --role <r> --rationale <why>"},
            {"op": "bind-calc", "usage": "sot.py bind-calc --id <id> -s <set> --tool <n> --tool-version <v> --role <r>"},
            {"op": "view", "usage": "sot.py view <view|renderer> [-s <set>] [--format markdown|json] [--full]"},
        ],
        "schemas": schema_files,
        "calcs_dir": calcs_dir,
    }
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(man_doc, f, indent=2, ensure_ascii=False)
        f.write("\n")

    if force and os.path.exists(log_path):
        os.remove(log_path)

    proj_id = f"project.{slug}"
    genesis_events = [
        {
            "type": "project.defined",
            "subject": proj_id,
            "actor": act,
            "role": role,
            "rationale": f"Initialize event-sourced store '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "kind": "project",
                "title": store_title,
                "data": {"domain": domain},
            },
        },
        {
            "type": "input_set.defined",
            "subject": input_set,
            "actor": act,
            "role": role,
            "rationale": f"Pin initial baseline input set '{input_set}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "kind": "baseline",
                "title": f"{raw_name} ({input_set})",
                "members": {proj_id: 1},
                "overrides": {},
            },
        },
        {
            "type": "view.defined",
            "subject": "view.agent_brief",
            "actor": act,
            "role": role,
            "input_set": input_set,
            "rationale": "Register default agent orientation brief view.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "renderer": "agent_brief",
                "input_set": "default",
                "select": [],
                "format": "markdown",
                "description": f"Orientation brief for {raw_name}: project, entities, requirements, calc bindings, open issues.",
            },
        },
    ]

    orig_root = core.ROOT
    try:
        set_root(abs_dir)
        sealed = append_events_batch(genesis_events)
        st = cached_state()
        materialize(st)
    finally:
        set_root(orig_root)

    return {
        "root": abs_dir,
        "name": raw_name,
        "title": store_title,
        "domain": domain,
        "project_id": proj_id,
        "default_input_set": input_set,
        "calcs_dir": calcs_dir,
        "schemas_copied": len(schema_files),
        "events_written": len(sealed),
        "head_event": sealed[-1]["event_id"] if sealed else None,
        "head_hash": sealed[-1]["hash"] if sealed else None,
    }


def cmd_init(a):
    info = init_store(
        a.dir,
        name=a.name,
        title=a.title,
        domain=a.domain,
        calcs_dir=a.calcs_dir,
        input_set=a.input_set,
        role=a.role,
        actor=a.actor,
        force=bool(a.force),
    )
    if getattr(a, "json", False):
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(
            f"initialized store '{info['name']}' at {info['root']} "
            f"(project={info['project_id']}, default_input_set={info['default_input_set']}, "
            f"events={info['events_written']}, calcs_dir={info['calcs_dir']})"
        )
    return 0


def cmd_lease(a):
    if getattr(a, "list", False) or not getattr(a, "subject", None):
        leases, pruned = list_leases(subject=getattr(a, "subject", None))
        if getattr(a, "json", False):
            print(json.dumps({"count": len(leases), "expired_pruned": pruned, "leases": leases}, indent=2, ensure_ascii=False))
        else:
            if not leases:
                print("active leases: (none)")
            else:
                print(f"active leases ({len(leases)}):")
                for l in leases:
                    purp = f" — {l['purpose']}" if l.get("purpose") else ""
                    print(f"  - {l['subject']} held by {l['holder']} ({l['role']}) ttl={l['remaining_seconds']}s{purp}")
        return 0
    role = getattr(a, "role", None) or "architect"
    actor = getattr(a, "actor", None) or f"{role}.agent"
    rec = acquire_lease(
        a.subject,
        holder=actor,
        role=role,
        ttl_seconds=getattr(a, "ttl", 300) or 300,
        purpose=getattr(a, "purpose", "") or "",
        force=bool(getattr(a, "force", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    else:
        verb = "renewed" if rec.get("renewed") else ("overridden" if rec.get("overridden") else "acquired")
        print(f"lease {verb}: {rec['subject']} by {rec['holder']} ({rec['role']}) until {rec['expires_at']}")
    return 0


def cmd_release(a):
    res = release_lease(
        a.subject,
        holder=getattr(a, "actor", None),
        force=bool(getattr(a, "force", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        if res.get("released"):
            print(f"lease released: {a.subject}")
        else:
            print(f"no active lease for: {a.subject}")
    return 0


def cmd_export_bundle(a):
    res = export_bundle(
        a.out,
        include_snapshot=not bool(getattr(a, "no_snapshot", False)),
        include_calcs=not bool(getattr(a, "no_calcs", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"exported bundle: {res['path']} ({res['bytes']} B, {res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
    return 0


def cmd_export_delta(a):
    delta = export_delta(since=getattr(a, "since", None))
    text = json.dumps(delta, ensure_ascii=False) + "\n"
    out = getattr(a, "out", None)
    if out and out != "-":
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(json.dumps({k: delta[k] for k in ("format", "base_event", "head_event", "count", "digest", "spans")} | {"path": out}, indent=2))
    else:
        sys.stdout.write(text)
    return 0


def cmd_context_pack(a):
    if getattr(a, "role", None):
        check_role(a.role, "read")
    print(json.dumps(context_pack(a.subject, budget=a.budget, depth=a.depth, max_events=a.max_events, since=getattr(a, "since", None)), indent=2, ensure_ascii=False))
    return 0


def cmd_lineage(a):
    if getattr(a, "role", None):
        check_role(a.role, "read")
    g = lineage(a.subject, depth=a.depth, direction=a.direction,
                include_retired=bool(a.include_retired), include_events=not a.no_events,
                since=getattr(a, "since", None))
    if getattr(a, "format", None) == "md":
        sys.stdout.write(render_lineage_md(g))
    else:
        print(json.dumps(g, indent=2, ensure_ascii=False))
    return 0


def cmd_import_delta(a):
    src = getattr(a, "delta", None)
    if src in (None, "-"):
        raw = sys.stdin.read()
    elif src.lstrip().startswith("{"):
        raw = src
    else:
        with open(src, encoding="utf-8") as f:
            raw = f.read()
    res = import_delta(json.loads(raw), dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_sync(a):
    from .remote import remote_pull, remote_push
    if bool(a.pull) == bool(a.push):
        raise SotError("sync: pass exactly one of --pull <url> or --push <url>")
    if getattr(a, "watch", False):
        if not a.pull:
            raise SotError("sync --watch requires --pull <url>")
        from .remote import remote_watch
        for res in remote_watch(a.pull, token=a.token, max_pulls=a.max_pulls, idle_timeout=a.idle_timeout):
            print(json.dumps(res, ensure_ascii=False), flush=True)
        return 0
    fn, url = (remote_pull, a.pull) if a.pull else (remote_push, a.push)
    print(json.dumps(fn(url, token=a.token, dry_run=bool(a.dry_run)), indent=2, ensure_ascii=False))
    return 0


def cmd_import_bundle(a):
    res = import_bundle(
        a.bundle,
        dest_dir=getattr(a, "dest", None),
        overwrite=bool(getattr(a, "overwrite", False)),
        verify_only=bool(getattr(a, "verify_only", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        if res.get("verified_only"):
            print(f"verified bundle: {res['bundle_path']} ({res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
        else:
            print(f"imported bundle into {res['dest']} ({res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
    return 0


def cmd_mcp(a):
    """Run zero-dependency JSON-RPC 2.0 stdio MCP server exposing sot.py schema --json tools."""
    if getattr(a, "http", None):
        from .mcp_http import serve_http
        return serve_http(a.http, token=a.token or os.environ.get("SOT_MCP_TOKEN") or None, read_only=bool(a.read_only),
                          session_ttl=a.session_ttl, max_body=a.max_body)
    if getattr(a, "read_only", False) or getattr(a, "token", None):
        raise SotError("mcp: --read-only/--token apply to --http transport only")
    from .mcp_server import serve_stdio
    return serve_stdio()




def main(argv=None):
    ap = argparse.ArgumentParser(prog="sot.py", description="House Source of Truth — agent contract CLI")
    ap.add_argument("--root", help="Store root directory (overrides SOT_ROOT / script directory)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    d = sp.add_parser("discover")
    d.add_argument("--role")
    d.add_argument("--since", help="emit compact delta since <evt-id> instead of full orientation")
    d.add_argument("--all", action="store_true", help="include all input sets, bindings, and resolved issues")
    d.add_argument("--json", action="store_true")

    dl = sp.add_parser("delta")
    dl.add_argument("--since", required=True, help="base event_id (e.g. evt-0171); returns changes strictly after it")
    dl.add_argument("--role")
    dl.add_argument("--json", action="store_true")

    r = sp.add_parser("read")
    r.add_argument("target", nargs="?")
    r.add_argument("--input-set", "-s")
    r.add_argument("--role", required=True)
    r.add_argument("--purpose", required=True)

    q = sp.add_parser("query")
    q.add_argument("--kind", required=True, choices=["entity", "binding", "issue", "input_set"])
    q.add_argument("--input-set", "-s", help="input set ID, 'default', or '@head'")
    q.add_argument("--status", choices=STATUSES)
    q.add_argument("--id-prefix", help="filter records whose id starts with this prefix")
    q.add_argument("--active-only", action="store_true", help="exclude retired bindings, resolved issues, or historical sets")
    q.add_argument("--where", action="append", default=[], help="repeatable predicate path<op>val (ops: =, !=, <, <=, >, >=, ~)")
    q.add_argument("--fields", help="comma-separated field names or dotted paths to project")
    q.add_argument("--role")
    q.add_argument("--purpose")
    q.add_argument("--json", action="store_true", default=True)

    sc = sp.add_parser("schema")
    sc.add_argument("--op", help="return MCP tool descriptor for one operation")
    sc.add_argument("--event", help="return discriminated payload schema for one event type")
    sc.add_argument("--json", action="store_true", default=True)

    p = sp.add_parser("propose")
    p.add_argument("--type", required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--role", required=True)
    p.add_argument("--actor")
    p.add_argument("--rationale", required=True)
    p.add_argument("--status", default="Preliminary", help="event status (default: Preliminary)")
    p.add_argument("--input-set", "-s")
    p.add_argument("--kind")
    p.add_argument("--title")
    p.add_argument("--data", dest="data", help="entity/event data JSON string or @file (wrapped into payload.data for entity creation/revision)")
    p.add_argument("--payload", dest="payload", help="full raw event payload JSON string or @file (alternative to --data)")
    p.add_argument("--evidence", action="append", default=[])
    p.add_argument("--parent", dest="parents", action="append", default=[])
    p.add_argument("--inherit-bindings", action="store_true",
                   help="for input_set.defined with extends: auto-inherit active calc bindings from parent set")
    p.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    p.add_argument("--expected-subject-version", type=int, default=None, help="single-subject CAS guard: expected current version of --subject (0 = must not exist); see simulate --expected-subject-version <subject>=<ver> for multi-subject guards")
    p.add_argument("--strict", action="store_true", help="reject empty evidence list on propose")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")

    b = sp.add_parser("bind-calc")
    b.add_argument("--id", required=True)
    b.add_argument("--input-set", "-s", required=True)
    b.add_argument("--tool", required=True)
    b.add_argument("--tool-version", required=True)
    b.add_argument("--purpose")
    b.add_argument("--input", dest="inputs", action="append", default=[])
    b.add_argument("--expect", dest="expects", action="append", default=[])
    b.add_argument("--result", help="JSON string or @file; if omitted, binding is pending")
    b.add_argument("--role", required=True)
    b.add_argument("--actor")
    b.add_argument("--rationale")
    b.add_argument("--status")
    b.add_argument("--evidence", action="append", default=[])
    b.add_argument("--parent", dest="parents", action="append", default=[])
    b.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    b.add_argument("--expected-subject-version", type=int, default=None, help="subject-level optimistic concurrency guard: expected current history version of --id (0 = new binding)")
    b.add_argument("--dry-run", action="store_true")
    b.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")

    for vname in ("view", "project"):
        v = sp.add_parser(vname, help="render a live projection of a named input set")
        v.add_argument("name")
        v.add_argument("--input-set", "-s")
        v.add_argument("--role")
        v.add_argument("--format", choices=["markdown", "json"])
        v.add_argument("--full", action="store_true", help="with --format json, emit legacy full resolved snapshot")
        v.add_argument("--no-write", action="store_true")

    cm = sp.add_parser("compare")
    cm.add_argument("set_a")
    cm.add_argument("set_b")
    cm.add_argument("--only-shared", action="store_true", help="compare only entities present in both input sets")
    cm.add_argument("--calcs", help="comma-separated engine names or binding IDs to include in calculation_deltas")
    cm.add_argument("--fields", help="comma-separated section names and/or calc metric names to project")
    cm.add_argument("--format", choices=["markdown", "json"], default="markdown")

    rc = sp.add_parser("recompute", help="re-run external calcs under calcs/ for an input set and record calc.run_recorded")
    rc.add_argument("--input-set", "-s", required=True)
    rc.add_argument("--binding", help="optional single binding id to recompute")
    rc.add_argument("--role", required=True)
    rc.add_argument("--actor")
    rc.add_argument("--rationale", required=True)
    rc.add_argument("--evidence", action="append")
    rc.add_argument("--status", choices=STATUSES)
    rc.add_argument("--force", action="store_true", help="re-run even if binding is currently fresh")
    rc.add_argument("--jobs", "-j", type=int, default=0, help="parallel calc workers per DAG level (0=auto, 1=sequential)")
    rc.add_argument("--respect-leases", action="store_true", help="fail closed before any calc runs if another actor holds an active lease on a binding to be recomputed (or set SOT_RESPECT_LEASES=1)")
    rc.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    rc.add_argument("--dry-run", action="store_true")

    sm = sp.add_parser("simulate", help="transactional in-memory change-set simulation (atomic --commit only if clean)")
    sm.add_argument("--patch", help="JSON file path, inline JSON string, or '-' for stdin")
    sm.add_argument("--role", help="acting role (overrides or supplies patch.role)")
    sm.add_argument("--commit", action="store_true", help="atomically append events only if all checks pass")
    sm.add_argument("--allow-warnings", action="store_true", help="allow commit even if warnings are present")
    sm.add_argument("--jobs", "-j", type=int, default=0, help="parallel calc workers per DAG level (0=auto, 1=sequential)")
    sm.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    sm.add_argument("--expected-subject-version", dest="expected_subject_versions", action="append", default=[], help="subject-level optimistic concurrency guard '<subject>=<version>' (repeatable)")
    sm.add_argument("--json", action="store_true", help="emit JSON (default)")
    sm.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")

    vl = sp.add_parser("validate")
    vl.add_argument("--strict", action="store_true", help="exit non-zero if any warnings are present")
    vl.add_argument("--since", help="filter event warnings to events strictly after <evt-id> (full chain still verified)")
    vl.add_argument("--json", action="store_true", help="emit structured JSON validation report")

    rs = sp.add_parser("resolve")
    rs.add_argument("input_set")

    cs = sp.add_parser("check-stale")
    cs.add_argument("--input-set", "-s", help="filter to one input set (or 'default')")
    cs.add_argument("--active-only", action="store_true", help="omit retired bindings")

    sp.add_parser("materialize")
    apn = sp.add_parser("append")
    apn.add_argument("file")
    apn.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    sn = sp.add_parser("snapshot", help="write or clear derived state snapshot checkpoint for O(delta) cold-start")
    sn.add_argument("--clear", action="store_true", help="remove existing derived snapshot checkpoint")
    sn.add_argument("--json", action="store_true", help="emit JSON metadata")
    cp = sp.add_parser("checkpoint", help="seal a verifiable checkpoint.sealed event, rotate log archive, or verify checkpoints")
    cp.add_argument("--rotate", action="store_true", help="rotate prior active log events into events/archive/segment-*.jsonl")
    cp.add_argument("--verify", action="store_true", help="verify full hash chain across archive + active log and all checkpoint state hashes")
    cp.add_argument("--role", default="system", help="acting role for checkpoint event (default: system)")
    cp.add_argument("--actor", help="actor id for checkpoint event")
    cp.add_argument("--rationale", help="rationale for sealing checkpoint")
    cp.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash")
    cp.add_argument("--json", action="store_true", help="emit JSON output")
    ls = sp.add_parser("lease", help="acquire, renew, or list advisory subject leases (.leases.json)")
    ls.add_argument("--subject", help="subject id to claim or renew")
    ls.add_argument("--role", default="architect")
    ls.add_argument("--actor", help="holder/agent identifier")
    ls.add_argument("--ttl", type=int, default=300, help="lease TTL in seconds (default 300)")
    ls.add_argument("--purpose", default="", help="short work-in-progress note")
    ls.add_argument("--force", action="store_true", help="override an existing lease held by another actor")
    ls.add_argument("--list", action="store_true", help="list active leases")
    ls.add_argument("--json", action="store_true")

    rl = sp.add_parser("release", help="release an advisory subject lease")
    rl.add_argument("--subject", required=True)
    rl.add_argument("--actor", help="verify holder matches actor before releasing")
    rl.add_argument("--force", action="store_true")
    rl.add_argument("--json", action="store_true")

    ed = sp.add_parser("export-delta", help="export a self-verifying hash-chained event slice after --since")
    ed.add_argument("--since", help="base event_id, >=8-char hash prefix, or 'last-checkpoint' (spans rotated archives; omit for genesis)")
    ed.add_argument("--out", help="output file path (default stdout)")
    cpk = sp.add_parser("context-pack", help="token-budgeted, deterministic provenance-linked context pack for one subject")
    cpk.add_argument("subject")
    cpk.add_argument("--budget", type=int, default=2000, help="token budget (estimate = ceil(json bytes/4))")
    cpk.add_argument("--depth", type=int, default=2)
    cpk.add_argument("--max-events", type=int, default=8)
    cpk.add_argument("--since", help="incremental pack: only items changed after <evt|hash|last-checkpoint>")
    cpk.add_argument("--format", choices=["json"], default="json")
    cpk.add_argument("--role")
    ln = sp.add_parser("lineage", help="one-op upstream/downstream provenance lineage graph for a subject")
    ln.add_argument("subject")
    ln.add_argument("--depth", type=int, default=2)
    ln.add_argument("--direction", choices=["up", "down", "both"], default="both")
    ln.add_argument("--include-retired", action="store_true")
    ln.add_argument("--no-events", action="store_true")
    ln.add_argument("--since", help="impact preview: lineage nodes changed after <evt|hash|last-checkpoint>")
    ln.add_argument("--format", choices=["json", "md"], default="json")
    ln.add_argument("--role")
    ln.add_argument("--json", action="store_true", help="emit JSON (default)")
    idl = sp.add_parser("import-delta", help="verify and fast-forward the log with an exported delta (fails closed on divergence)")
    idl.add_argument("--delta", help="delta file path, inline JSON, or '-' for stdin")
    idl.add_argument("--dry-run", action="store_true")
    idl.add_argument("--json", action="store_true", help="emit JSON (default)")

    sy = sp.add_parser("sync", help="pull/push verified deltas from/to a remote 'mcp --http' peer (fails closed on divergence)")
    sy.add_argument("--pull", metavar="URL", help="fast-forward local log from http://host:port/mcp")
    sy.add_argument("--push", metavar="URL", help="send local events the peer lacks via its import-delta tool")
    sy.add_argument("--token", help="bearer token (default: SOT_MCP_TOKEN)")
    sy.add_argument("--dry-run", action="store_true")
    sy.add_argument("--watch", action="store_true", help="with --pull: stay subscribed to sot://delta over SSE and fast-forward on every push (JSON line per pull)")
    sy.add_argument("--max-pulls", type=int, help="--watch: exit after N applied pulls")
    sy.add_argument("--idle-timeout", type=float, help="--watch: exit after this many seconds without a change")
    sy.add_argument("--json", action="store_true", help="emit JSON (default)")

    eb = sp.add_parser("export-bundle", help="export a hash-verified portable .tar.gz store bundle")
    eb.add_argument("--out", required=True, help="output .tar.gz bundle path")
    eb.add_argument("--no-snapshot", action="store_true", help="exclude .state.snapshot.json")
    eb.add_argument("--no-calcs", action="store_true", help="exclude calcs/ directory")
    eb.add_argument("--json", action="store_true")

    ib = sp.add_parser("import-bundle", help="verify and extract a portable .tar.gz store bundle")
    ib.add_argument("--bundle", required=True, help="input .tar.gz bundle path")
    ib.add_argument("--dest", help="destination directory (required unless --verify-only)")
    ib.add_argument("--verify-only", action="store_true", help="verify bundle hashes without extracting")
    ib.add_argument("--overwrite", action="store_true", help="allow extracting into non-empty destination")
    ib.add_argument("--json", action="store_true")

    mcpp = sp.add_parser("mcp", help="run native JSON-RPC 2.0 MCP server (stdio, or --http HOST:PORT with SSE push)")
    mcpp.add_argument("--http", metavar="HOST:PORT", help="serve POST /mcp + GET /mcp/events (SSE) instead of stdio")
    mcpp.add_argument("--token", help="require Authorization: Bearer <token> (default: $SOT_MCP_TOKEN)")
    mcpp.add_argument("--read-only", action="store_true", help="reject mutating tools over HTTP")
    mcpp.add_argument("--session-ttl", type=float, default=1800.0, help="expire HTTP sessions idle this many seconds with no SSE stream")
    mcpp.add_argument("--max-body", type=int, default=1 << 20, help="reject HTTP request bodies above this many bytes (413)")
    ini = sp.add_parser("init", help="scaffold a clean zero-domain event-sourced store in <dir>")
    ini.add_argument("dir", help="target directory for the new store")
    ini.add_argument("--name", help="store name (default: directory basename)")
    ini.add_argument("--title", help="human-readable store title")
    ini.add_argument("--domain", default="general", help="domain label recorded in genesis project entity")
    ini.add_argument("--calcs-dir", default="calcs", help="relative directory for external calculators (default: calcs)")
    ini.add_argument("--input-set", default="baseline-v1", help="initial default input set id (default: baseline-v1)")
    ini.add_argument("--role", default="admin", help="acting role for genesis events (default: admin)")
    ini.add_argument("--actor", help="actor id for genesis events")
    ini.add_argument("--force", action="store_true", help="overwrite existing store files if present")
    ini.add_argument("--json", action="store_true", help="emit JSON metadata")

    a = ap.parse_args(argv)
    if a.root:
        set_root(a.root)
    if a.cmd in ("view", "project") and getattr(a, "name", None):
        a.name = a.name.replace("-", "_") if a.name.replace("-", "_") in available_renderers() else a.name
    fn = {
        "discover": cmd_discover,
        "delta": cmd_delta,
        "read": cmd_read,
        "query": cmd_query,
        "schema": cmd_schema,
        "propose": cmd_propose,
        "bind-calc": cmd_bind_calc,
        "view": cmd_view,
        "project": cmd_view,
        "simulate": cmd_simulate,
        "validate": cmd_validate,
        "resolve": cmd_resolve,
        "compare": cmd_compare,
        "recompute": cmd_recompute,
        "check-stale": cmd_check_stale,
        "materialize": cmd_materialize,
        "append": cmd_append,
        "snapshot": cmd_snapshot,
        "checkpoint": cmd_checkpoint,
        "init": cmd_init,
        "lease": cmd_lease,
        "release": cmd_release,
        "export-delta": cmd_export_delta,
        "import-delta": cmd_import_delta,
        "sync": cmd_sync,
        "lineage": cmd_lineage,
        "context-pack": cmd_context_pack,
        "export-bundle": cmd_export_bundle,
        "import-bundle": cmd_import_bundle,
        "mcp": cmd_mcp,
    }[a.cmd]
    try:
        return fn(a)
    except DeltaConflictError as e:
        print(json.dumps({
            "error": "delta_conflict",
            "reason": e.reason,
            "local_head_event": e.local_head_event,
            "local_head": e.local_head,
            "base_event": e.base_event,
            "base_hash": e.base_hash,
            **({"fork": e.fork} if getattr(e, "fork", None) else {}),
            "hint": "Export a delta from a shared ancestor (export-delta --since <common evt>) or reconcile via simulate before re-importing.",
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 3
    except HeadConflictError as e:
        print(json.dumps({
            "error": "head_conflict",
            "expected_head": e.expected_head,
            "actual_head": e.actual_head,
            "head_event": e.head_event,
            "hint": "Re-read store head via discover --json or delta --since <evt> and retry.",
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 3
    except LeaseConflictError as e:
        print(json.dumps({
            "error": "lease_conflict",
            "subject": e.subject,
            "holder": e.existing.get("holder"),
            "role": e.existing.get("role"),
            "expires_at": e.existing.get("expires_at"),
            "purpose": e.existing.get("purpose", ""),
            "hint": "Wait for lease expiry, coordinate with holder, or pass --force to override.",
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 3
    except SubjectConflictError as e:
        print(json.dumps({
            "error": "subject_conflict",
            "subject": e.subject,
            "expected_version": e.expected_version,
            "actual_version": e.actual_version,
            "head_event": e.head_event,
            "hint": "Re-read subject version via read <subject> or query and retry.",
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 3
    except SchemaValidationError as e:
        print(json.dumps({
            "error": "schema_validation_failed",
            "schema": e.schema_name,
            "violations": e.violations,
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    except SotError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print(f"error: invalid JSON: {e}", file=sys.stderr)
        return 2

