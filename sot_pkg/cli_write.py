"""Write/verify CLI handlers: propose, bind-calc, view, validate, resolve, check-stale, materialize, recompute, simulate, append, snapshot, checkpoint.

Split out of cli.py in Cycle 34; re-exported by sot_pkg.cli."""
import argparse, copy
import json
import os
import re
import shutil
import subprocess
import sys

from . import core
from .cli_args import load_json_arg
from .perf_cache import replay_cached
from .error_types import annotate_result as _annotate_result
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
    clone_and_apply,
    state_head_prev,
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
from .preflight import preserve_hold_control_status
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

def _evidence(items):
    out = []
    for it in items or []:
        if isinstance(it, dict) and "kind" in it and "ref" in it:
            out.append(it); continue
        s = str(it).strip()
        if s[:1] in "{[":
            try:
                p = json.loads(s)
                els = [p] if isinstance(p, dict) else (p if isinstance(p, list) else [])
                out.extend(x for x in els if isinstance(x, dict) and "kind" in x and "ref" in x)
                continue
            except json.JSONDecodeError:
                pass
        kind, _, ref = s.partition(":")
        out.append({"kind": kind if ref else "statement", "ref": ref or s})
    return out

def _parents_ok(parents, st=None):
    if not parents:
        return
    if st is not None:
        _, _, head_seq, _ = state_head(st)
        missing = [p for p in parents if not (isinstance(p, str) and p.startswith("evt-") and p[4:].isdigit() and 1 <= int(p[4:]) <= head_seq)]
        if not missing:
            return
    ids = {e["event_id"] for e in (ensure_events(st) if st is not None else load_events())}
    for p in parents:
        if p not in ids:
            raise SotError(f"parent {p} not found in log")

def cmd_propose(a):
    if getattr(a, "batch", None) is not None:
        from .batch_propose import run_batch; return run_batch(a, cmd_propose)
    check_role(a.role, "propose")
    st = cached_state()
    _existing_ent = st["entities"].get(a.subject) if a.type == "entity.revised" else None
    status = a.status or (_existing_ent.get("status", "Preliminary") if _existing_ent else "Preliminary")
    if status not in STATUSES: raise SotError(f"status must be one of {STATUSES}")
    if status == "Verified" and (a.status == "Verified" or not _existing_ent or _existing_ent.get("status") != "Verified") and "verify" not in store_permissions().get(a.role, set()):
        raise SotError(f"role '{a.role}' may not set status Verified")
    _tx_id = getattr(a, "tx_id", None)
    raw_data = getattr(a, "data", None)
    raw_payload = getattr(a, "payload", None)
    if raw_data and raw_payload: raise SotError("pass either --data or --payload, not both")
    def _load_json_obj(raw, flag_name):
        if not raw:
            return {}
        obj = load_json_arg(raw)
        if not isinstance(obj, dict):
            raise SotError(f"{flag_name} must be a JSON object")
        return obj
    payload = _load_json_obj(raw_payload, "--payload") if raw_payload else _load_json_obj(raw_data, "--data")
    from .signoff_registry import enforce_protected_payload_keys
    enforce_protected_payload_keys(st, {"type": a.type, "payload": payload})
    from_data_flag = False if raw_payload else bool(raw_data)
    if a.type == "status.changed":
        if _find_any(st, a.subject) is None: raise SotError(f"unknown subject {a.subject}")
        payload = {"status": status}
    elif a.type == "entity.revised":
        if a.subject not in st["entities"]: raise SotError(f"cannot revise unknown entity {a.subject}")
        opt = ("title", "refs", "tags", "field_provenance", "decision_ref", "source_pointer", "external_system")
        if isinstance(payload.get("data"), dict):
            payload = {"data": payload["data"], **{k: payload[k] for k in opt if k in payload}}
        elif from_data_flag:
            extra = {k: payload.pop(k) for k in ("field_provenance", "decision_ref") if k in payload}
            payload = {"data": payload, **extra}
        else:
            payload = {"data": {k: v for k, v in payload.items() if k not in opt}, **{k: payload[k] for k in opt if k in payload}}
        if a.title: payload["title"] = a.title
    elif a.type in ("entity.created", "requirement.defined", "decision.recorded", "project.defined"):
        if getattr(a, "expected_subject_version", None) is not None:
            check_expected_subject_versions(st, {a.subject: a.expected_subject_version})
        if a.subject in st["entities"]: raise SotError(f"{a.subject} already exists; use --type entity.revised")
        # If --data was passed with raw entity fields (not an envelope with 'data' dict), wrap into payload['data']
        if from_data_flag and not (isinstance(payload.get("data"), dict) and any(k in payload for k in ("kind", "title", "refs", "tags", "field_provenance"))):
            if not (isinstance(payload.get("data"), dict) and len(payload) == 1):
                fp_in = payload.pop("field_provenance", None)
                payload = {"data": payload}
                if fp_in is not None:
                    payload["field_provenance"] = fp_in
        payload["kind"] = a.kind if a.kind else payload.get("kind", {"requirement.defined": "requirement", "project.defined": "project"}.get(a.type, "decision"))
        payload["title"] = a.title if a.title else payload.get("title", a.subject)
        payload.setdefault("data", {})
    elif a.type == "issue.raised":
        pdata = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        for sk, dk in (("summary", "summary"), ("title", "summary"), ("affects", "affects"), ("affected_entities", "affects"), ("refs", "affects"), ("severity", "severity")):
            if sk in pdata and dk not in payload:
                payload[dk] = pdata[sk]
        if "title" in payload and "summary" not in payload: payload["summary"] = payload.pop("title")
        if a.title and "summary" not in payload: payload["summary"] = a.title
        for ak in ("affected_entities", "refs"):
            if ak in payload and "affects" not in payload: payload["affects"] = payload.pop(ak)
        payload.setdefault("summary", a.rationale); payload.setdefault("severity", "warning")
    if getattr(a, "unset", None) and a.type == "entity.revised":
        payload.setdefault("data", {}).update({k.strip(): None for k in a.unset.split(",") if k.strip()})
    if getattr(a, "field_provenance", None):
        fp_obj = _load_json_obj(a.field_provenance, "--field-provenance")
        payload["field_provenance"] = {**(payload.get("field_provenance") if isinstance(payload.get("field_provenance"), dict) else {}), **fp_obj}
    if getattr(a, "conflict_resolution", None): payload["conflict_resolution"] = _load_json_obj(a.conflict_resolution, "--conflict-resolution")
    if getattr(a, "supersedes_calc", None):
        from .governance import apply_supersedes_calc; apply_supersedes_calc(st, payload, a.supersedes_calc)
    if getattr(a, "posture", "governing") == "candidate" and a.type in ("entity.created", "entity.revised", "requirement.defined", "decision.recorded", "project.defined"):
        from .candidate_ops import wrap_propose_candidates; wrap_propose_candidates(payload, a.actor or f"{a.role}.agent", a.role, is_revision=(a.type == "entity.revised"), existing_fp=(_existing_ent.get("field_provenance") if _existing_ent else None))
    prov_warnings = []
    if isinstance(payload.get("field_provenance"), dict):
        from .provenance import normalize_field_provenance
        payload["field_provenance"], _, prov_warnings = normalize_field_provenance(payload["field_provenance"])
    elif a.type == "issue.resolved":
        if not any(i["id"] == a.subject for i in st["issues"]): raise SotError(f"cannot resolve unknown issue {a.subject}")
        payload.setdefault("summary", a.rationale)
    elif a.type == "calc.retired":
        if a.subject not in st["bindings"]: raise SotError(f"cannot retire unknown binding {a.subject}")
    elif a.type in ("view.defined", "view.updated"):
        if a.type == "view.updated" and a.subject not in st["views"]: raise SotError(f"cannot update unknown view {a.subject}")
        if not a.input_set and isinstance(payload, dict) and payload.get("input_set"): a.input_set = str(payload["input_set"])
        _rend = payload.get("renderer") if isinstance(payload, dict) else None
        if _rend is not None and _rend not in available_renderers(): raise SotError(f"[GATE.invalid_renderer] unknown renderer {_rend!r} for {a.type}; valid renderers: {', '.join(sorted(available_renderers()))}")
    elif a.type == "input_set.defined":
        if a.subject in st["input_sets"]:
            raise SotError(f"input set {a.subject} already exists (input sets are immutable)")
        payload.setdefault("kind", "baseline")
        payload["title"] = a.title if a.title else payload.get("title", a.subject)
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
    _parents_ok(parents, st=st)
    ts = now_iso()
    actor = a.actor or f"{a.role}.agent"
    evidence = _evidence(a.evidence)
    if not evidence and a.type == "input_set.promoted":
        evidence = [{"kind": "decision", "ref": f"promote:{a.subject}"}]
    if getattr(a, "strict", False) and not evidence:
        raise SotError("propose --strict requires at least one --evidence entry")
    if respect_leases_enabled(getattr(a, "respect_leases", False)):
        enforce_leases([a.subject], actor)
    if getattr(a, "change_request", None) and isinstance(payload, dict):
        payload.setdefault("change_request_ref", a.change_request); payload.setdefault("change_request", a.change_request)
    ev = {"type": a.type, "subject": a.subject, "actor": actor, "role": a.role,
          "timestamp": ts, "rationale": a.rationale, "evidence": evidence,
          "parents": parents, "input_set": a.input_set, "status": preserve_hold_control_status(st, a.type, a.subject, payload, status, bool(a.status)), "payload": payload}
    from .cli_lifecycle import apply_propose_temporal_args; apply_propose_temporal_args(a, ev, payload)
    if a.type == "input_set.defined" and getattr(a, "inherit_bindings", False):
        parent_set = payload.get("extends")
        if not parent_set:
            raise SotError("--inherit-bindings requires payload.extends to reference a parent input set")
        if parent_set not in st["input_sets"]:
            raise SotError(f"--inherit-bindings: unknown parent input set '{parent_set}'")
        check_role(a.role, "bind-calc")
        sealed_is = seal(ev, state_head_prev(st))
        validate_event_schema(sealed_is)
        st_after_is = clone_and_apply(st, [sealed_is])
        inh_evs, id_map = build_inherited_binding_events(
            st_after_is, parent_set, a.subject, sealed_is["event_id"],
            role=a.role, actor=actor, rationale=a.rationale, timestamp=ts, status="Preliminary"
        )
        esv = {a.subject: a.expected_subject_version} if getattr(a, "expected_subject_version", None) is not None else None
        sealed_batch = append_events_batch([ev] + inh_evs, dry_run=a.dry_run, expected_head=getattr(a, "expected_head", None), expected_subject_versions=esv)
        print(json.dumps({"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed_batch[0], "inherited_bindings": [s["subject"] for s in sealed_batch[1:]], "inherited_map": id_map}, indent=2, ensure_ascii=False))
        return 0
    req_warnings = []
    if a.type in ("entity.created", "entity.revised"):
        from .predicates import RequirementViolationError, diff_requirement_violations, evaluate_requirement_predicates
        cand_st = clone_and_apply(st, [seal(ev, state_head_prev(st))])
        vdiff = diff_requirement_violations(evaluate_requirement_predicates(st["entities"], st=st), evaluate_requirement_predicates(cand_st["entities"], st=cand_st), touched_subjects={a.subject})
        has_cr = bool(isinstance(payload, dict) and payload.get("change_request_ref"))
        floor_v = [v for v in vdiff["blocking"] if v["is_floor"] and not v.get("unverified") and not (has_cr and v.get("ref_target"))]
        req_warnings = [v for v in vdiff["blocking"] if v not in floor_v]
        if floor_v: raise RequirementViolationError(a.subject, floor_v)
        if req_warnings and getattr(a, "strict", False): raise RequirementViolationError(a.subject, req_warnings)
    if _tx_id:
        ev["tx_id"] = _tx_id
        from .idempotency import check_tx_id_events
        _rep = check_tx_id_events(st, [ev])
        if _rep is not None:
            print(json.dumps({"dry_run": a.dry_run, "appended": False, "idempotent_replay": True, "event": _rep[0]}, indent=2, ensure_ascii=False)); return 0
    esv = {a.subject: a.expected_subject_version} if getattr(a, "expected_subject_version", None) is not None else None
    sealed = append_event(ev, dry_run=a.dry_run, expected_head=getattr(a, "expected_head", None), expected_subject_versions=esv)
    out = {"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed}
    if not evidence and a.type in ("entity.created", "entity.revised", "requirement.defined", "decision.recorded", "calc.bound", "fact.accepted", "case.defined", "case.activated", "baseline.created"): out["warnings"] = [f"[WARN.missing_evidence] {a.type} on '{a.subject}' has no --evidence (validate --strict will flag it)"]
    if req_warnings: out["requirement_warnings"] = req_warnings
    if prov_warnings: out["provenance_warnings"] = prov_warnings
    cr_ref_id = (not a.dry_run and a.type == "entity.revised" and isinstance(payload, dict) and payload.get("change_request_ref")) or None
    if cr_ref_id and (st.get("entities", {}).get(cr_ref_id) or {}).get("data", {}).get("cr_status") == "approved":
        out["cr_hint"] = f"CR '{cr_ref_id}' applied; run 'sot.py cr transition {cr_ref_id} --to implemented --role {a.role} --rationale ...' when complete"
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0

def cmd_bind_calc(a):
    check_role(a.role, "bind-calc")
    if a.inputs:
        from .selector_syntax import validate_selector_syntax; validate_selector_syntax(a.inputs)
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(replay_cached(load_events()), read_mode=getattr(a, "read_mode", None)); snap = resolve(st, a.input_set)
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
        raise SotError("[INV-24.missing_input_selectors] bind-calc requires explicit --input selector(s); implicit wildcard '*' is forbidden")
    result = load_json_arg(a.result) if a.result else None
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
    if status == "Verified" and "verify" not in store_permissions().get(a.role, set()):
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
    from .calc_qual import resolve_calculator_version; _cid = getattr(a, "calculator_id", None) or (a.tool if str(a.tool).startswith("calculator:") else None); _cver = getattr(a, "calculator_version", None) or (a.tool_version if _cid else None); _cvrec = resolve_calculator_version(st, _cid, _cver) if _cid else None; _csha = getattr(a, "code_sha256", None) or (_cvrec or {}).get("code_sha256")
    eng_obj = {"name": a.tool, "version": a.tool_version, **({"code_sha256": _csha} if _csha else {})}
    if tool_path:
        eng_obj["path"] = tool_path
    def _jarg(v): return load_json_arg(v) if v else None
    in_contracts, out_contract = _jarg(getattr(a, "input_contracts", None)), _jarg(getattr(a, "output_contract", None))
    _rm = getattr(a, "read_mode", None); _ci = _jarg(getattr(a, "calc_inputs", None)); _cs = getattr(a, "case_set", None); _er = _jarg(getattr(a, "envelope_rules", None)); payload = {**({"case_set": _cs, "envelope_rules": _er or {}} if _cs else {}), **({"read_mode": _rm, "provisional": _rm == "head"} if _rm else {}), **({"calculator_id": _cid, "calculator_version": _cver} if _cid else {}), **({"code_sha256": _csha} if _csha else {}), **({"calc_inputs": _ci} if _ci is not None else {}), "purpose": a.purpose or "", "engine": eng_obj,
               "inputs": selectors, "expects": a.expects if a.expects is not None else (st["bindings"][a.id].get("expects", []) if record_run and a.id in st["bindings"] else []), "input_set_hash": snap["input_set_hash"],
               "input_hash": __import__("sot_pkg.calcs_dag", fromlist=["compute_binding_input_hash"]).compute_binding_input_hash({**st, "_pending_bind_cid": _cid}, a.input_set, selectors, exclude_binding_id=a.id, read_mode=getattr(a, "read_mode", None), explicit=bool(a.inputs))[0],
               "run_state": "complete" if result is not None else "pending_run", "result": result}
    if in_contracts is not None:
        payload["input_contracts"] = in_contracts
    if out_contract is not None:
        payload["output_contract"] = out_contract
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
    if a.role: check_role(a.role, "view")
    from .cli_lifecycle import load_state_for_read_args; st = load_state_for_read_args(a)
    text = render(st, a.name, a.input_set, a.format, full=getattr(a, "full", False))
    set_id = a.input_set or (st["views"].get(a.name) or {}).get("input_set")
    if set_id == "default":
        set_id = default_input_set(st)
    fmt = a.format or (st["views"].get(a.name) or {}).get("format", "markdown")
    if not a.no_write and not getattr(a, "as_of", None) and not getattr(a, "effective_at", None):
        fn = write_projection(a.name, set_id, text, fmt)
        sys.stderr.write(f"[projection written: projections/{fn}]\n")
    print(text, end="")
    return 0


def cmd_validate(a):
    if getattr(a, "role", None): check_role(a.role, "discover")
    from .cli_lifecycle import load_state_for_read_args; st = load_state_for_read_args(a)
    errors, all_warnings = validate(st, verify_artifacts=bool(getattr(a, "verify_artifacts", False)))
    since_id = getattr(a, "since", None)
    warnings, legacy_warnings = filter_warnings_since(st, all_warnings, since_id)
    strict = bool(getattr(a, "strict", False))
    as_json = bool(getattr(a, "json", False))
    materialized = False
    if not errors and not getattr(a, "as_of", None) and not getattr(a, "effective_at", None): materialize(st); materialized = True
    _ip = ("[info:legacy-provenance] ", "[info:unitless] ", "[info:artifact-unverified] ", "[info:governed] ")
    _strip_info = lambda w: next((w[len(p):] for p in _ip if w.startswith(p)), w)
    info_notices, blocking_warnings = [w for w in warnings if w.startswith(_ip)], [w for w in warnings if not w.startswith(_ip)]
    ok = (not errors) and (not strict or not blocking_warnings)
    if as_json:
        active_b = sum(1 for b in st["bindings"].values() if not b.get("retired"))
        out = {"ok": ok, "strict": strict, "since": since_id, "events": state_head(st)[3], "entities": len(st["entities"]),
               "input_sets": len(st["input_sets"]), "bindings_active": active_b, "bindings_retired": len(st["bindings"]) - active_b,
               "views": len(st["views"]), "issues_open": len(open_issues(st)), "issues_resolved": len(resolved_issues(st)),
               "errors": errors, "warnings": blocking_warnings, "info": info_notices,
               "blocking_warnings_count": len(blocking_warnings), "legacy_warnings_count": len(legacy_warnings),
               "hash_chain_intact": not any("hash" in e or "prev_hash" in e for e in errors), "materialized": materialized, "test_mode": bool(st.get("test_mode"))}
        if getattr(a, "as_of", None): out["as_of"] = a.as_of
        if getattr(a, "effective_at", None): out["effective_at"] = a.effective_at
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0 if ok else 1
    for w in blocking_warnings: print("WARN  " + w)
    for iw in info_notices: print("INFO  " + _strip_info(iw))
    for e in errors: print("ERROR " + e)
    leg_note = f" ({len(legacy_warnings)} legacy <= {since_id} omitted)" if since_id else ""
    info_note = f" ({len(info_notices)} legacy provenance info)" if info_notices else ""
    print(f"validate: {len(st['events'])} events, {len(st['entities'])} entities, {len(st['input_sets'])} input sets, "
          f"{len(st['bindings'])} bindings, {len(st['views'])} views, "
          f"{len(open_issues(st))} open / {len(resolved_issues(st))} resolved issues — "
          f"{len(errors)} errors, {len(blocking_warnings)} warnings{info_note}{leg_note}")
    if materialized: print("hash chain: intact; materialized state regenerated")
    return 0 if ok else 1

def cmd_resolve(a):
    st = cached_state()
    print(json.dumps(resolve(st, a.input_set), indent=2, ensure_ascii=False))
    return 0

def cmd_check_stale(a):
    st = cached_state()
    filter_set = getattr(a, "input_set", None)
    filter_set = default_input_set(st) if filter_set == "default" else filter_set
    if filter_set and filter_set not in st["input_sets"]: raise SotError(f"unknown input set {filter_set}")
    active_only, as_json = getattr(a, "active_only", False), bool(getattr(a, "json", False))
    flagged, not_current, active, retired, shown = 0, 0, 0, 0, 0
    rows = []
    for b in st["bindings"].values():
        if filter_set and b["input_set"] != filter_set:
            continue
        s = binding_state(st, b)
        if s["retired"]:
            retired += 1
            if active_only: continue
            shown += 1; rows.append(s)
            if not as_json:
                sup = f" -> {s['superseded_by']}" if s.get("superseded_by") else ""
                print(f"RET  {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} retired{sup}")
            continue
        active += 1
        shown += 1
        rows.append(s)
        flag = s["freshness"] != "fresh"
        flagged += flag
        if s.get("live_freshness") == "not_current":
            not_current += 1
        if not as_json:
            deps = f" deps={','.join(s['depends_on'])}" if s.get("depends_on") else ""
            up = f" stale_upstream={','.join(s['stale_upstream'])}" if s.get("stale_upstream") else ""
            live_str = f" live={s.get('live_freshness', 'current')}"
            print(f"{'FLAG' if flag else 'OK  '} {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} "
                  f"run_state={s['run_state']} freshness={s['freshness']}{live_str} status={b['status']} "
                  f"input_hash={short(s['current_input_hash'])}{deps}{up}")
            for m in s["missing_expected_inputs"]:
                print(f"       missing expected input: {m}")
    if as_json:
        print(json.dumps({"bindings": rows, "active": active, "retired": retired, "flagged": flagged, "not_current": not_current}, indent=2, ensure_ascii=False))
        return 0
    if shown == 0:
        print("no matching calculation bindings")
    ret_str = f" ({retired} retired)" if retired else ""
    scope = f" [{filter_set}]" if filter_set else ""
    nc_str = f", {not_current} not current" if not_current else ""
    print(f"check-stale{scope}: {active} active bindings{ret_str}, {flagged} flagged (stale or unrun){nc_str}")
    return 0

def cmd_materialize(a):
    idx = materialize(cached_state())
    print(json.dumps(idx["counts"]))
    return 0


def cmd_recompute(a):
    check_role(a.role, "bind-calc")
    status = a.status or "Calculated"
    if status not in STATUSES:
        raise SotError(f"status must be one of {STATUSES}")
    if status == "Verified" and "verify" not in store_permissions().get(a.role, set()):
        raise SotError(f"role '{a.role}' may not set status Verified")
    base_events = load_events()
    expected_head = getattr(a, "expected_head", None)
    check_expected_head(base_events, expected_head)
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(replay_cached(base_events), read_mode=getattr(a, "read_mode", None)); input_set = default_input_set(st) if a.input_set == "default" else a.input_set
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
    cand_events = list(base_events); from .recompute_modes import RecomputeModes; modes = RecomputeModes(st, snap, input_set, getattr(a, "read_mode", None), _run_level_parallel)

    for lvl in levels:
        runnable = []
        for b_init in lvl:
            b = st["bindings"][b_init["id"]]
            eng = b.get("engine") or {}
            epath = eng.get("path")
            script_abs = os.path.realpath(os.path.join(core.ROOT, epath)) if epath else None
            if not script_abs or not os.path.isfile(script_abs):
                from .cases_dag import _resolve_calculator_script
                script_abs = _resolve_calculator_script(st, eng.get("name"), calculator_id=b.get("calculator_id"), calculator_version=b.get("calculator_version"))
            if not script_abs or not os.path.isfile(script_abs):
                actions.append({"binding": b["id"], "action": "skipped", "reason": "no_engine_path" if not epath else f"script_not_in_calcs:{epath}"})
                continue
            bs = binding_state(modes.view(b)[0], b)
            if not a.force and bs["freshness"] == "fresh":
                actions.append({"binding": b["id"], "action": "skipped", "reason": "already_fresh"})
                continue
            runnable.append(b)
        if not runnable:
            continue
        if leases_enforced:
            enforce_leases([b["id"] for b in runnable], rc_actor)
        outcomes = modes.run(runnable, max_workers=max_workers)
        for b, (result, eng_info, err) in zip(runnable, outcomes):
            if err:
                raise SotError(err)
            _rm_rc = getattr(a, "read_mode", None) or b.get("read_mode"); payload = {
                "purpose": b.get("purpose", ""), **({"read_mode": _rm_rc, "provisional": _rm_rc == "head"} if _rm_rc else {}),
                "engine": eng_info,
                "inputs": b["inputs"],
                "expects": b.get("expects", []),
                "input_set_hash": modes.hashes(b)[0],
                "input_hash": modes.hashes(b)[1],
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
                "evidence": _evidence(a.evidence) if a.evidence else [{"kind": "calc_run", "ref": f"{eng_info.get('path') or eng_info.get('name')}@{eng_info['version']}"}],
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
        st = replay_cached(cand_events); modes.refresh(st)

    if pending_events:
        sealed_batch = append_events_batch(pending_events, dry_run=a.dry_run, expected_head=expected_head)
        rec_iter = iter(sealed_batch)
        for act in actions:
            if act["action"] in ("dry_run", "recorded"):
                act["event_id"] = next(rec_iter)["event_id"]

    out = {"input_set": input_set, "dry_run": a.dry_run, "actions": actions, "lease_diagnostics": lease_diag}
    if pending_events:
        from .governance import post_recompute_calc_diagnostics
        cv, cs = post_recompute_calc_diagnostics(st if a.dry_run else replay_cached(load_events()), {act["binding"] for act in actions if act["action"] in ("dry_run", "recorded")})
        if cv: out["requirement_violations"] = cv
        if cs: out["suspect_items"] = cs
    print(json.dumps(out, indent=2, ensure_ascii=False))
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
    print(json.dumps(_annotate_result(res, 0 if res["ok"] else 2), indent=2, ensure_ascii=False))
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
        res = verify_checkpoints(signing_key_file=getattr(a, "signing_key_file", None), anchor_path=getattr(a, "anchor", None))
        if a.json:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        else:
            status = "OK" if res["ok"] else "FAILED"
            print(f"checkpoint verify {status}: {res['total_events']} events across {len(res['archive_segments'])} archive segment(s), {len(res['checkpoints_verified'])} checkpoint(s) verified")
            for w in res.get("warnings") or []:
                print(f"  WARN: {w}", file=sys.stderr)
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
        signing_key_file=getattr(a, "signing_key_file", None),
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

__all__ = ['_evidence', '_parents_ok', 'cmd_propose', 'cmd_bind_calc', 'cmd_view', 'cmd_validate', 'cmd_resolve', 'cmd_check_stale', 'cmd_materialize', 'cmd_recompute', 'cmd_simulate', 'cmd_append', 'cmd_snapshot', 'cmd_checkpoint']
