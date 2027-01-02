"""Commit-gate validation and deterministic replay for Multi-Case Operating Envelopes (§3.14, INV-25). Stdlib-only."""
import copy

from .calc_qual import check_validity_envelope, resolve_calculator_version
from .calc_qual_events import _co_is_approved, _has_frozen_handover
from .cases import (
    BUILTIN_NORMAL_CASE_ID,
    ENVELOPE_OPS,
    allowed_case_categories,
    compute_binding_envelope,
    ensure_cases_state,
    forbidden_override_fields,
    is_cases_active,
    parse_calc_selector,
    resolve_case_chain,
    resolve_case_id,
    resolve_case_set_members,
)
from .core import SotError
from .governed_reads import active_acceptances_for, is_governed_reads_active
from .governed_reads_envelope import get_acceptor_roles as acceptor_roles
def _is_human_principal(ev):
    pt = str(ev.get("principal_type") or "").lower()
    if pt == "human":
        return True
    if pt in ("agent", "service", "bot"):
        return False
    actor = str(ev.get("actor") or "").lower()
    return not (actor.endswith(".agent") or "agent" in actor.split(".") or actor.startswith("bot:"))
from .perf_cache import lazy_copy as _lazy_copy

CASE_EVENT_TYPES = (
    "cases.migrated",
    "case.defined",
    "case.override_updated",
    "case.activated",
    "case.retired",
    "case.reactivated",
    "case_set.defined",
    "case_set.updated",
    "case.not_applicable_declared",
    "calc.case_run_recorded",
)

_POST_FREEZE_GUARDED_EVENTS = (
    "case.defined",
    "case.override_updated",
    "case.activated",
    "case.retired",
    "case.reactivated",
    "case_set.defined",
    "case_set.updated",
    "case.not_applicable_declared",
)


def _validate_overrides(st, overrides):
    if overrides is None:
        return
    if not isinstance(overrides, dict):
        raise SotError("[INV-25.override_target_missing] overrides must be a JSON object mapping entity_id -> {field: value}")
    ents = st.get("entities") or {}
    forb = forbidden_override_fields(st)
    for eid, patch in overrides.items():
        if eid not in ents:
            raise SotError(f"[INV-25.override_target_missing] override targets unknown entity '{eid}'")
        if not isinstance(patch, dict):
            raise SotError(f"[INV-25.override_target_missing] override for '{eid}' must be a JSON object")
        from .quantities import build_unit_table, is_quantity, normalize_quantity_dict, to_si
        base_data = (ents[eid].get("data") or {}) if isinstance(ents[eid], dict) else {}
        ut = None
        for fpath, nval in patch.items():
            top = str(fpath).split(".", 1)[0]
            if fpath in forb or top in forb or f"{eid}.{fpath}" in forb:
                raise SotError(
                    f"[INV-25.override_forbidden_field] field '{fpath}' on '{eid}' is policy-locked and cannot be overridden by an operating case"
                )
            bval = base_data.get(fpath)
            if bval is None and "." in str(fpath):
                cur = base_data
                for part in str(fpath).split("."):
                    cur = cur.get(part) if isinstance(cur, dict) else None
                bval = cur
            nb = normalize_quantity_dict(bval)
            nn = normalize_quantity_dict(nval)
            if is_quantity(nb) and is_quantity(nn):
                if ut is None:
                    ut = build_unit_table(st)
                try:
                    _, b_si_u, b_udef = to_si(nb, unit_table=ut)
                    _, n_si_u, n_udef = to_si(nn, unit_table=ut)
                except Exception as exc:
                    raise SotError(
                        f"[INV-25.incompatible_override_units] override '{eid}.{fpath}' unit '{nn.get('unit')}' invalid: {exc}"
                    ) from exc
                if (b_udef.get("dimension") or b_si_u) != (n_udef.get("dimension") or n_si_u):
                    raise SotError(
                        f"[INV-25.incompatible_override_units] override '{eid}.{fpath}' unit '{nn.get('unit')}' "
                        f"({n_udef.get('dimension')}) is incompatible with base field unit '{nb.get('unit')}' ({b_udef.get('dimension')})"
                    )


def _validate_calc_selectors_for_multicase(st, b_inputs, b_case_set, rationale=None):
    bindings = st.get("bindings") or {}
    from .calcs_dag import normalize_input_selector
    for sel in b_inputs or []:
        s = normalize_input_selector(sel)
        if not isinstance(s, str) or not s.startswith("calc:"):
            continue
        parsed = parse_calc_selector(s)
        if not parsed:
            continue
        target = parsed["target"]
        mode = parsed["mode"]
        case_ref = parsed["case_id"]
        tb = bindings.get(target)
        if not isinstance(tb, dict):
            # Also match by engine name
            for ob in bindings.values():
                if not ob.get("retired") and (ob.get("engine") or {}).get("name") == target:
                    tb = ob
                    break
        is_mc_target = isinstance(tb, dict) and bool(tb.get("case_set"))
        if mode is not None and not is_cases_active(st):
            raise SotError(f"[INV-25.not_migrated] multi-case selector '{s}' requires cases.migrated first")
        if is_mc_target and mode is None:
            raise SotError(
                f"[INV-25.ambiguous_selector] selector '{s}' targets multi-case binding '{tb['id']}' "
                "without specifying @envelope, @case:<id>, @cases, or @current"
            )
        if mode == "case":
            cid = resolve_case_id(st, case_ref)
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] selector '{s}' references unknown operating_case '{case_ref}'")
            if is_mc_target:
                members = (resolve_case_set_members(st, tb["case_set"]) or {}).get("members") or []
                if cid not in members:
                    raise SotError(
                        f"[INV-25.unknown_case] selector '{s}' references operating_case '{cid}' which is not a member of "
                        f"target binding '{tb['id']}' case_set '{tb['case_set']}' (members={members})"
                    )
            sel_rat = str((sel.get("rationale") if isinstance(sel, dict) else "") or "").strip()
            bind_rat = str(rationale or "").strip()
            if b_case_set and not (sel_rat or bind_rat):
                raise SotError(
                    f"[INV-25.mixed_case_undeclared] multi-case binding pins explicit case '{cid}' in selector '{s}' "
                    "without a declared rationale"
                )


def check_multicase_validity_envelope(st, b, operating_case=None, *, allow_working_basis=False, label="acceptance"):
    """Single shared INV-24 per-case validity-envelope check for fact.accepted, vv.recorded, and approval.recorded."""
    if not isinstance(b, dict) or not b.get("case_set") or allow_working_basis:
        return
    bid = b.get("id") or "binding"
    cresults = b.get("case_results") or {}
    if operating_case and str(operating_case) != "@envelope":
        cid = resolve_case_id(st, operating_case) or str(operating_case)
        targets = [cid] if cid in cresults else []
    else:
        na_set = set(((st.get("v3_cases") or {}).get("na_dispositions") or {}).get(bid) or {})
        targets = [cid for cid in sorted(cresults.keys()) if cid not in na_set]
    for cid in targets:
        crun = cresults.get(cid)
        venv = crun.get("validity_envelope_check") if isinstance(crun, dict) else None
        if isinstance(venv, dict) and venv.get("in_envelope") is False:
            viols = "; ".join(v.get("reason", str(v)) for v in (venv.get("violations") or []))
            raise SotError(
                f"[INV-24.outside_validity_envelope] {label} of out-of-validity-envelope case '{cid}' "
                f"on '{bid}' is forbidden ({viols}); use --as-working-basis"
            )


def _validate_envelope_acceptance(st, ev):
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    field = str(p.get("field") or "")
    oc = str(p.get("operating_case") or "")
    bid = ev.get("subject")
    b = (st.get("bindings") or {}).get(bid)
    is_env_field = (field == "envelope" or field.startswith("envelope:") or oc == "@envelope")
    if not is_env_field:
        if isinstance(b, dict):
            teid = p.get("target_event_id")
            if b.get("case_set") and oc:
                cid = resolve_case_id(st, oc) or oc
                members = list(resolve_case_set_members(st, b["case_set"])["members"])
                if cid not in members:
                    raise SotError(
                        f"[INV-25.unknown_case] operating_case '{oc}' is not a member of case_set '{b['case_set']}' for binding '{bid}'"
                    )
                crec = (ensure_cases_state(st)["cases"] or {}).get(cid) or {}
                if crec.get("lifecycle_state") != "active":
                    raise SotError(
                        f"[INV-25.unknown_case] operating_case '{oc}' is not active (state={crec.get('lifecycle_state')!r}) for binding '{bid}'"
                    )
                if cid in (b.get("na_cases") or {}):
                    raise SotError(
                        f"[INV-25.unknown_case] operating_case '{oc}' is declared not_applicable on binding '{bid}'"
                    )
                crun = (b.get("case_results") or {}).get(cid)
                if not isinstance(crun, dict) or not crun.get("event_id"):
                    raise SotError(
                        f"[INV-25.envelope_incomplete] operating_case '{oc}' has no recorded run on binding '{bid}'"
                    )
                is_wb = bool(p.get("as_working_basis")) or str(p.get("acceptance_kind") or "").lower() == "working_basis"
                check_multicase_validity_envelope(st, b, operating_case=oc, allow_working_basis=is_wb, label="normal acceptance")
                crun_eid = crun.get("event_id")
                if teid and crun_eid and str(teid) != str(crun_eid):
                    raise SotError(
                        f"[INV-23.superseded_fact] cannot accept superseded run '{teid}' for '{bid}' case '{cid}'; "
                        f"current run is '{crun_eid}'"
                    )
            elif teid:
                latest_eid = b.get("last_run_event_id") or ((b.get("history") or [None])[-1])
                if latest_eid and str(teid) != str(latest_eid):
                    raise SotError(
                        f"[INV-23.superseded_fact] cannot accept superseded run '{teid}' for '{bid}'; "
                        f"current run is '{latest_eid}'"
                    )
        return
    if not is_cases_active(st):
        raise SotError("[INV-25.not_migrated] envelope acceptance requires cases.migrated first")
    if not isinstance(b, dict) or not b.get("case_set"):
        raise SotError(f"[INV-25.envelope_incomplete] subject '{bid}' is not a multi-case calc binding")
    is_wb = bool(p.get("as_working_basis")) or str(p.get("acceptance_kind") or "").lower() == "working_basis"
    check_multicase_validity_envelope(st, b, operating_case="@envelope", allow_working_basis=is_wb, label="envelope acceptance")
    from .cases_dag import multicase_binding_state
    mst = multicase_binding_state(st, b)
    env = mst.get("envelope") or {}
    from .cases import effective_binding_membership_hash
    cur_mhash = env.get("membership_hash") or effective_binding_membership_hash(st, b)
    rec_mhash = b.get("last_run_membership_hash")
    mhash_mismatch = bool(env.get("membership_stale") or mst.get("membership_stale") or (rec_mhash and cur_mhash and rec_mhash != cur_mhash))
    if (mhash_mismatch or not env.get("complete") or env.get("status") != "complete"
            or env.get("stale_cases") or env.get("missing_cases")
            or mst.get("stale_cases") or mst.get("missing_cases")):
        raise SotError(
            f"[INV-25.envelope_incomplete] cannot accept envelope for '{bid}': status={env.get('status')!r}, "
            f"membership_stale={mhash_mismatch}, missing={env.get('missing_cases') or mst.get('missing_cases')}, "
            f"stale={env.get('stale_cases') or mst.get('stale_cases')}, provisional={env.get('provisional_cases')}"
        )
    # Require each participating case to have an active governing acceptance covering its current run
    if is_governed_reads_active(st):
        gr = st.get("v3_governed_reads") or {}
        stage = p.get("stage")
        from .core import ensure_events
        ev_order = {e.get("event_id"): i for i, e in enumerate(ensure_events(st) or [])}
        cresults = b.get("case_results") or {}
        env_fname = field.split(":", 1)[1].strip() if field.startswith("envelope:") else None
        unaccepted = []
        env_fields = [env_fname] if env_fname else list((env.get("outputs") or {}).keys())
        for cid in env.get("participating_cases") or []:
            accs = list(active_acceptances_for(gr, bid, "result", stage=stage, op_case=cid))
            if env_fname:
                accs.extend(active_acceptances_for(gr, bid, env_fname, stage=stage, op_case=cid))
            elif env_fields and all(active_acceptances_for(gr, bid, f, stage=stage, op_case=cid) for f in env_fields):
                for f in env_fields:
                    accs.extend(active_acceptances_for(gr, bid, f, stage=stage, op_case=cid))
            crun_eid = (cresults.get(cid) or {}).get("event_id")
            crun_idx = ev_order.get(crun_eid, -1)
            covered = False
            for acc in accs:
                teid = acc.get("target_event_id")
                if teid and teid != acc.get("event_id"):
                    if teid == crun_eid:
                        covered = True
                        break
                else:
                    if crun_idx < 0 or ev_order.get(acc.get("event_id"), -1) > crun_idx:
                        covered = True
                        break
            if not covered:
                unaccepted.append(cid)
        if unaccepted:
            raise SotError(
                f"[INV-25.envelope_incomplete] cannot accept envelope for '{bid}': participating case(s) "
                f"{unaccepted} have no accepted per-case result"
            )


def validate_cases_events(base_st, sealed_list):
    """Fail-closed commit-gate validator for all INV-25 multi-case events and cross-feature hooks."""
    sim_st = _lazy_copy(base_st)
    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

        if t == "cases.migrated":
            apply_cases_event(sim_st, ev)
            continue

        if t in CASE_EVENT_TYPES and not is_cases_active(sim_st):
            raise SotError(f"[INV-25.not_migrated] '{t}' requires cases.migrated to be recorded first")

        if t in _POST_FREEZE_GUARDED_EVENTS and _has_frozen_handover(sim_st):
            co_id = p.get("change_order_id") or p.get("change_order") or ev.get("change_order_id")
            if not _co_is_approved(sim_st, co_id):
                raise SotError(
                    f"[INV-25.post_freeze_requires_change_order] '{t}' after handover freeze requires an approved change_order"
                )

        cs = ensure_cases_state(sim_st)

        if t == "case.defined":
            if sid in cs["cases"]:
                raise SotError(f"[INV-25.unknown_case] operating_case '{sid}' already exists")
            cat = str(p.get("category") or "normal").strip()
            if not cat:
                raise SotError("[INV-25.invalid_case_category] operating_case category must be a non-empty string")
            allowed_cats = allowed_case_categories(sim_st)
            if allowed_cats is not None and cat not in allowed_cats:
                raise SotError(f"[INV-25.invalid_case_category] operating_case category '{cat}' not in project vocabulary {allowed_cats}")
            ext = p.get("extends")
            if ext is not None:
                ext_id = resolve_case_id(sim_st, ext)
                if ext_id is None:
                    raise SotError(f"[INV-25.unknown_case] operating_case '{sid}' extends unknown case '{ext}'")
                if cs["cases"][ext_id].get("lifecycle_state") == "retired":
                    raise SotError(f"[INV-25.case_retired] operating_case '{sid}' cannot extend retired case '{ext_id}'")
            init_state = str(p.get("lifecycle_state") or "draft")
            if init_state not in ("active", "draft"):
                raise SotError(f"[INV-25.unknown_case] invalid initial lifecycle_state '{init_state}'")
            _validate_overrides(sim_st, p.get("overrides"))

        elif t == "case.override_updated":
            cid = resolve_case_id(sim_st, sid)
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] cannot update overrides on unknown operating_case '{sid}'")
            if cs["cases"][cid].get("lifecycle_state") == "retired":
                raise SotError(f"[INV-25.case_retired] cannot update overrides on retired operating_case '{cid}'")
            if "extends" in p and p.get("extends") is not None:
                ext_id = resolve_case_id(sim_st, p["extends"])
                if ext_id is None:
                    raise SotError(f"[INV-25.unknown_case] operating_case '{cid}' extends unknown case '{p['extends']}'")
                if cs["cases"][ext_id].get("lifecycle_state") == "retired":
                    raise SotError(f"[INV-25.case_retired] operating_case '{cid}' cannot extend retired case '{ext_id}'")
                old_ext = cs["cases"][cid].get("extends")
                cs["cases"][cid]["extends"] = ext_id
                try:
                    resolve_case_chain(sim_st, cid)
                finally:
                    cs["cases"][cid]["extends"] = old_ext
            _validate_overrides(sim_st, p.get("overrides"))

        elif t == "case.activated":
            cid = resolve_case_id(sim_st, sid)
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] cannot activate unknown operating_case '{sid}'")
            if cs["cases"][cid].get("lifecycle_state") == "retired":
                raise SotError(f"[INV-25.case_retired] operating_case '{cid}' is retired; use case.reactivated")

        elif t == "case.retired":
            cid = resolve_case_id(sim_st, sid)
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] cannot retire unknown operating_case '{sid}'")
            if not str(p.get("reason") or ev.get("rationale") or "").strip():
                raise SotError(f"[INV-25.case_retired] retiring operating_case '{cid}' requires a reason")

        elif t == "case.reactivated":
            cid = resolve_case_id(sim_st, sid)
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] cannot reactivate unknown operating_case '{sid}'")
            if cs["cases"][cid].get("lifecycle_state") != "retired":
                raise SotError(f"[INV-25.unknown_case] operating_case '{cid}' is not retired")

        elif t in ("case_set.defined", "case_set.updated"):
            if t == "case_set.updated":
                if sid not in cs["case_sets"]:
                    raise SotError(f"[INV-25.unknown_case] unknown case_set '{sid}'")
            elif sid in cs["case_sets"]:
                raise SotError(f"[INV-25.unknown_case] case_set '{sid}' already exists")
            mode = p.get("mode") or (cs["case_sets"][sid]["mode"] if t == "case_set.updated" else "dynamic")
            if mode not in ("dynamic", "explicit"):
                raise SotError(f"[INV-25.unknown_case] invalid case_set mode '{mode}'")
            if mode == "explicit":
                rat = str(p.get("rationale") or "").strip()
                if not rat:
                    raise SotError(f"[INV-25.explicit_case_set_requires_rationale] explicit case_set '{sid}' requires a rationale")
                cids = p.get("case_ids") if "case_ids" in p else (cs["case_sets"][sid].get("case_ids") if t == "case_set.updated" else [])
                for cref in cids or []:
                    cid = resolve_case_id(sim_st, cref)
                    if cid is None:
                        raise SotError(f"[INV-25.unknown_case] case_set '{sid}' references unknown case '{cref}'")
                    if cs["cases"][cid].get("lifecycle_state") == "retired":
                        raise SotError(f"[INV-25.case_retired] case_set '{sid}' cannot include retired case '{cid}'")

        elif t == "case.not_applicable_declared":
            bid = sid
            if bid not in (sim_st.get("bindings") or {}):
                raise SotError(f"[INV-25.unknown_case] unknown calc binding '{bid}' for case.not_applicable_declared")
            cid = resolve_case_id(sim_st, p.get("case_id"))
            if cid is None:
                raise SotError(f"[INV-25.unknown_case] unknown operating_case '{p.get('case_id')}'")
            if not str(p.get("reason") or ev.get("rationale") or "").strip():
                raise SotError("[INV-25.case_change_requires_authority] case.not_applicable_declared requires a reason")

        elif t == "calc.case_run_recorded":
            b = (sim_st.get("bindings") or {}).get(sid)
            if not isinstance(b, dict) or not b.get("case_set"):
                raise SotError(f"[INV-25.unknown_case] '{sid}' is not a multi-case calc binding")
            runs = p.get("runs") if isinstance(p.get("runs"), list) else [p]
            for r in runs:
                cid = resolve_case_id(sim_st, r.get("case_id"))
                if cid is None:
                    raise SotError(f"[INV-25.unknown_case] unknown operating_case '{r.get('case_id')}'")
                if cs["cases"][cid].get("lifecycle_state") == "retired":
                    raise SotError(f"[INV-25.case_retired] cannot record calc run for retired operating_case '{cid}'")
            # Preview envelope derivation to fail closed on unit/pressure-ref mismatches
            b_preview = copy.deepcopy(b)
            cr_prev = b_preview.setdefault("case_results", {})
            for r in runs:
                cid = resolve_case_id(sim_st, r.get("case_id"))
                cr_prev[cid] = {
                    "case_id": cid,
                    "result": r.get("result"),
                    "case_input_hash": r.get("case_input_hash"),
                    "read_mode": r.get("read_mode") or b.get("read_mode") or "governing",
                    "validity_envelope_check": r.get("validity_envelope_check"),
                    "provisional": bool(r.get("provisional")),
                }
            compute_binding_envelope(sim_st, b_preview)

        elif t == "calc.bound":
            cset_id = p.get("case_set")
            if cset_id is not None:
                if not is_cases_active(sim_st):
                    raise SotError("[INV-25.not_migrated] binding a case_set requires cases.migrated first")
                if cset_id not in cs["case_sets"]:
                    raise SotError(f"[INV-25.unknown_case] calc.bound references unknown case_set '{cset_id}'")
                erules = p.get("envelope_rules") or {}
                if not isinstance(erules, dict):
                    raise SotError("[INV-25.incompatible_envelope_units] envelope_rules must be a JSON object")
                from .cases_envelope_rules import validate_required_envelope_rules
                validate_required_envelope_rules(sim_st, sid, p, erules)
                from .quantities import build_unit_table, is_quantity, normalize_quantity_dict, to_si
                _ut = build_unit_table(sim_st)
                _res0 = p.get("result") if isinstance(p.get("result"), dict) else {}
                for fname, rule in erules.items():
                    op = rule.get("op") if isinstance(rule, dict) else str(rule)
                    if op not in ENVELOPE_OPS:
                        raise SotError(f"[INV-25.incompatible_envelope_units] unsupported envelope op '{op}' on '{fname}'")
                    _tunit = rule.get("unit") if isinstance(rule, dict) else None
                    if _tunit:
                        try:
                            _, _t_si_u, _t_udef = to_si({"v": 1.0, "unit": _tunit}, unit_table=_ut)
                        except Exception as exc:
                            raise SotError(f"[INV-25.incompatible_envelope_units] unknown envelope unit '{_tunit}' on '{fname}': {exc}") from exc
                        # Check against initial result if provided, or calculator output_schema if registered
                        _rval = normalize_quantity_dict(_res0.get(fname)) if fname in _res0 else None
                        if is_quantity(_rval):
                            _, _r_si_u, _r_udef = to_si(_rval, unit_table=_ut)
                            if (_r_udef.get("dimension") or _r_si_u) != (_t_udef.get("dimension") or _t_si_u):
                                raise SotError(
                                    f"[INV-25.incompatible_envelope_units] envelope unit '{_tunit}' ({_t_udef.get('dimension')}) "
                                    f"on '{fname}' is incompatible with output unit '{_rval.get('unit')}' ({_r_udef.get('dimension')})"
                                )
                        # Also check against adopted calculator output_schema / reference_cases when calculator_id is given
                        _cid = p.get("calculator_id") or ((p.get("engine") or {}).get("name") if str((p.get("engine") or {}).get("name") or "").startswith("calculator:") else None)
                        _cver = p.get("calculator_version") or (p.get("engine") or {}).get("version")
                        if _cid and _cver:
                            try:
                                from .calc_qual import resolve_calculator_version, resolve_library_store
                                _vrec = resolve_calculator_version(sim_st, _cid, _cver)
                                _refs = (_vrec.get("reference_cases") or []) if isinstance(_vrec, dict) else []
                                if not _refs and isinstance(_vrec, dict) and _vrec.get("library_path"):
                                    _lib_info = resolve_library_store(_vrec.get("library_path"), _vrec.get("library_store_id"))
                                    _lib_v = resolve_calculator_version(_lib_info.get("state"), _cid, _cver)
                                    _refs = (_lib_v.get("reference_cases") or []) if isinstance(_lib_v, dict) else []
                                for _rc in _refs:
                                    _exp = (_rc.get("expected") or _rc.get("outputs") or {}) if isinstance(_rc, dict) else {}
                                    _ev_q = normalize_quantity_dict(_exp.get(fname)) if isinstance(_exp, dict) and fname in _exp else None
                                    if is_quantity(_ev_q):
                                        _, _e_si_u, _e_udef = to_si(_ev_q, unit_table=_ut)
                                        if (_e_udef.get("dimension") or _e_si_u) != (_t_udef.get("dimension") or _t_si_u):
                                            raise SotError(
                                                f"[INV-25.incompatible_envelope_units] envelope unit '{_tunit}' ({_t_udef.get('dimension')}) "
                                                f"on '{fname}' is incompatible with calculator output unit '{_ev_q.get('unit')}' ({_e_udef.get('dimension')})"
                                            )
                                        break
                            except SotError:
                                raise
                            except Exception:
                                pass
            _validate_calc_selectors_for_multicase(sim_st, p.get("inputs"), cset_id, rationale=ev.get("rationale") or p.get("rationale"))

        elif t == "fact.accepted":
            _fa_bid = str(sid or "").strip()
            _fa_fld = str(p.get("field") or "").strip()
            if _fa_bid in (sim_st.get("bindings") or {}) and _fa_fld.startswith("case:"):
                _cid_hint = _fa_fld.split(":", 1)[1].strip() or "<case_id>"
                raise SotError(
                    f"[INV-25.invalid_acceptance_field] field '{_fa_fld}' on calc binding '{_fa_bid}' is ineffective; "
                    f"use --field result --operating-case {_cid_hint}"
                )
            _validate_envelope_acceptance(sim_st, ev)

        apply_cases_event(sim_st, ev)


def apply_cases_event(st, ev):
    """Deterministic replay fold for INV-25 events into st['v3_cases'] and st['bindings']."""
    t = ev.get("type")
    if t not in CASE_EVENT_TYPES and t != "calc.bound":
        return False
    cs = ensure_cases_state(st)
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "cases.migrated":
        cs["migrated"] = True
        cs["migrated_event_id"] = ev.get("event_id")
        if BUILTIN_NORMAL_CASE_ID not in cs["cases"]:
            cs["cases"][BUILTIN_NORMAL_CASE_ID] = {
                "id": BUILTIN_NORMAL_CASE_ID,
                "label": "Normal",
                "aliases": ["normal"],
                "category": "normal",
                "extends": None,
                "scope": "*",
                "tags": [],
                "overrides": {},
                "lifecycle_state": "active",
                "description": "Built-in normal operating case.",
                "event_id": ev.get("event_id"),
            }
            cs["aliases"]["normal"] = BUILTIN_NORMAL_CASE_ID
        return True

    if t == "case.defined":
        ext = p.get("extends")
        ext_id = resolve_case_id(st, ext) if ext else None
        aliases = [str(a).strip() for a in (p.get("aliases") or []) if str(a).strip()]
        rec = {
            "id": sid,
            "label": str(p.get("label") or sid),
            "aliases": aliases,
            "category": str(p.get("category") or "normal").strip(),
            "extends": ext_id,
            "scope": p.get("scope", "*"),
            "tags": list(p.get("tags") or []),
            "overrides": copy.deepcopy(p.get("overrides") or {}),
            "lifecycle_state": str(p.get("lifecycle_state") or "draft"),
            "description": str(p.get("description") or ""),
            "event_id": ev.get("event_id"),
        }
        cs["cases"][sid] = rec
        for al in aliases:
            cs["aliases"][al] = sid
        # Check cycle safety on replay
        resolve_case_chain(st, sid)
        return True

    if t == "case.override_updated":
        cid = resolve_case_id(st, sid)
        if cid and cid in cs["cases"]:
            if "extends" in p:
                cs["cases"][cid]["extends"] = resolve_case_id(st, p["extends"]) if p.get("extends") else None
                resolve_case_chain(st, cid)
            ov = cs["cases"][cid].setdefault("overrides", {})
            for eid, patch in (p.get("overrides") or {}).items():
                if not isinstance(patch, dict):
                    continue
                em = ov.setdefault(eid, {})
                for fpath, val in patch.items():
                    if val is None:
                        em.pop(fpath, None)
                    else:
                        em[fpath] = copy.deepcopy(val)
                if not em:
                    ov.pop(eid, None)
        return True

    if t == "case.activated":
        cid = resolve_case_id(st, sid)
        if cid and cid in cs["cases"]:
            cs["cases"][cid]["lifecycle_state"] = "active"
            cs["cases"][cid]["activated_event_id"] = ev.get("event_id")
        return True

    if t == "case.retired":
        cid = resolve_case_id(st, sid)
        if cid and cid in cs["cases"]:
            cs["cases"][cid]["lifecycle_state"] = "retired"
            cs["cases"][cid]["retirement_reason"] = str(p.get("reason") or ev.get("rationale") or "")
            cs["cases"][cid]["retired_event_id"] = ev.get("event_id")
        return True

    if t == "case.reactivated":
        cid = resolve_case_id(st, sid)
        if cid and cid in cs["cases"]:
            cs["cases"][cid]["lifecycle_state"] = "active"
            cs["cases"][cid]["reactivated_event_id"] = ev.get("event_id")
        return True

    if t == "case_set.defined":
        mode = p.get("mode") or "dynamic"
        cids = [resolve_case_id(st, c) or c for c in (p.get("case_ids") or p.get("cases") or [])]
        cs["case_sets"][sid] = {
            "id": sid,
            "mode": mode,
            "query": copy.deepcopy(p.get("query") or {}),
            "case_ids": sorted(set(cids)),
            "rationale": str(p.get("rationale") or ev.get("rationale") or ""),
            "lifecycle_state": "active",
            "event_id": ev.get("event_id"),
        }
        return True

    if t == "case_set.updated":
        cset = cs["case_sets"].get(sid)
        if isinstance(cset, dict):
            if "mode" in p:
                cset["mode"] = p["mode"]
            if "query" in p:
                cset["query"] = copy.deepcopy(p["query"] or {})
            if "case_ids" in p:
                cids = [resolve_case_id(st, c) or c for c in (p.get("case_ids") or [])]
                cset["case_ids"] = sorted(set(cids))
            if "rationale" in p:
                cset["rationale"] = str(p["rationale"])
            cset["updated_event_id"] = ev.get("event_id")
        return True

    if t == "case.not_applicable_declared":
        cid = resolve_case_id(st, p.get("case_id")) or p.get("case_id")
        entry = {
            "case_id": cid,
            "reason": str(p.get("reason") or ev.get("rationale") or ""),
            "approved_by": ev.get("actor"),
            "role": ev.get("role"),
            "event_id": ev.get("event_id"),
        }
        cs["na_dispositions"].setdefault(sid, {})[cid] = entry
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict):
            b.setdefault("na_cases", {})[cid] = entry
            if b.get("case_set"):
                b["envelope"] = compute_binding_envelope(st, b)
        return True

    if t == "calc.bound":
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict) and p.get("case_set"):
            b["case_set"] = p["case_set"]
            b["envelope_rules"] = copy.deepcopy(p.get("envelope_rules") or {})
            from .cases_envelope_rules import apply_migration_rule_state; apply_migration_rule_state(st, ev, b)
            b.setdefault("case_results", {})
            b.setdefault("na_cases", {})
            if is_cases_active(st) and p["case_set"] in cs["case_sets"]:
                b["envelope"] = compute_binding_envelope(st, b)
        return True

    if t == "calc.case_run_recorded":
        b = (st.get("bindings") or {}).get(sid)
        if isinstance(b, dict):
            runs = p.get("runs") if isinstance(p.get("runs"), list) else [p]
            cr = b.setdefault("case_results", {})
            run_mhash = p.get("membership_hash") or next((r.get("membership_hash") for r in runs if r.get("membership_hash")), None)
            if not run_mhash and b.get("case_set") and b["case_set"] in cs["case_sets"]:
                from .cases import effective_binding_membership_hash
                run_mhash = effective_binding_membership_hash(st, b)
            for r in runs:
                cid = resolve_case_id(st, r.get("case_id")) or r.get("case_id")
                venv = r.get("validity_envelope_check")
                if venv is None and b.get("calculator_id"):
                    cver = resolve_calculator_version(st, b["calculator_id"], b.get("calculator_version"))
                    if isinstance(cver, dict) and cver.get("validity_envelope") and isinstance(r.get("calc_inputs"), dict):
                        venv = check_validity_envelope(cver["validity_envelope"], r["calc_inputs"], st=st)
                cr[cid] = {
                    "case_id": cid,
                    "result": copy.deepcopy(r.get("result")),
                    "case_input_hash": r.get("case_input_hash"),
                    "run_state": r.get("run_state") or "fresh",
                    "read_mode": r.get("read_mode") or b.get("read_mode") or "governing",
                    "calculator_version_hash": r.get("calculator_version_hash") or b.get("code_sha256"),
                    "validity_envelope_check": copy.deepcopy(venv) if venv is not None else {"in_envelope": True, "violations": []},
                    "provisional": bool(r.get("provisional") or (isinstance(venv, dict) and not venv.get("in_envelope", True)) or (r.get("read_mode") == "head")),
                    "event_id": ev.get("event_id"),
                    "actor": ev.get("actor"),
                    "role": ev.get("role"),
                }
            if run_mhash:
                b["last_run_membership_hash"] = run_mhash
            if ev.get("event_id"):
                b["last_run_event_id"] = ev.get("event_id")
            if b.get("case_set"):
                b["envelope"] = compute_binding_envelope(st, b)
                b["run_state"] = "fresh" if b["envelope"].get("complete") else "partial"
                b["last_seq"] = ev.get("seq") or b.get("last_seq") or 0
        return True

    return False
