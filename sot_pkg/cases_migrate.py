"""Opt-in migration scanner & materializer for INV-25 Multi-Case Operating Envelopes. Stdlib-only."""
from .cases import BUILTIN_NORMAL_CASE_ID, is_cases_active


def plan_cases_migration(st, case_map=None, case_set_id=None, binding_id=None, base_input_set=None):
    """Read-only scan of an existing store to plan opt-in migration to INV-25.

    Supports optional explicit mapping (case_map={input_set_id: case_id}, case_set_id, binding_id)
    in addition to auto-discovering input_sets with extends/overrides and sibling bindings.
    Never infers unrecorded approvals (inferred_approvals: 0).
    """
    already = is_cases_active(st)
    input_sets = st.get("input_sets") or {}
    bindings = st.get("bindings") or {}

    candidate_cases = []
    ambiguous = []
    explicit_map = dict(case_map) if isinstance(case_map, dict) else {}

    for isid, isrec in sorted(input_sets.items()):
        if not isinstance(isrec, dict):
            continue
        overrides = isrec.get("overrides") or {}
        if isid in explicit_map:
            cid = str(explicit_map[isid]).strip()
            candidate_cases.append({
                "case_id": cid,
                "source_input_set": isid,
                "extends": None,
                "category": "migrated",
                "override_entity_count": len(overrides),
                "overrides": overrides,
            })
        elif isrec.get("extends") and overrides:
            cid = f"case.{isid}" if not isid.startswith("case.") else isid
            candidate_cases.append({
                "case_id": cid,
                "source_input_set": isid,
                "extends": None,
                "category": "normal",
                "override_entity_count": len(overrides),
                "overrides": overrides,
            })

    # Group active bindings by (engine.name, purpose) across distinct input_sets
    groups = {}
    for bid, b in sorted(bindings.items()):
        if not isinstance(b, dict) or b.get("retired") or b.get("case_set"):
            continue
        ename = (b.get("engine") or {}).get("name") or ""
        purpose = b.get("purpose") or ""
        if not ename:
            continue
        groups.setdefault((ename, purpose), []).append(b)

    candidate_multicase_bindings = []
    for (ename, purpose), blist in sorted(groups.items()):
        isets = sorted({b.get("input_set") for b in blist if b.get("input_set")})
        if len(blist) < 2 or len(isets) < 2:
            if not (explicit_map and any(b.get("input_set") in explicit_map for b in blist)):
                continue
        input_sigs = {tuple(sorted(str(s) for s in (b.get("inputs") or []))) for b in blist}
        entry = {
            "engine": ename,
            "purpose": purpose,
            "legacy_binding_ids": [b["id"] for b in blist],
            "source_input_sets": isets,
            "inputs_identical": len(input_sigs) == 1,
            "target_binding_id": binding_id or f"calc.{ename.replace('calculator:', '').replace('-', '_')}_multi",
            "target_case_set_id": case_set_id or f"cset.migrated_{ename.replace('calculator:', '').replace('-', '_')}",
            "template_binding": blist[0],
        }
        if len(input_sigs) > 1:
            ambiguous.append({
                "kind": "mismatched_sibling_inputs",
                "engine": ename,
                "purpose": purpose,
                "legacy_binding_ids": [b["id"] for b in blist],
                "reason": "Sibling bindings share engine and purpose but declare different input selectors; confirm manually.",
            })
        candidate_multicase_bindings.append(entry)

    gr = st.get("v3_governed_reads") or {}
    free_cases = set()
    for acc in (gr.get("acceptances") or {}).values():
        if isinstance(acc, dict) and acc.get("operating_case"):
            oc = str(acc["operating_case"]).strip()
            if oc and oc not in ("normal", BUILTIN_NORMAL_CASE_ID, "@envelope"):
                free_cases.add(oc)
    if free_cases:
        for oc in sorted(free_cases):
            ambiguous.append({
                "kind": "unregistered_operating_case_tag",
                "operating_case": oc,
                "reason": "Historical acceptance uses free-string operating_case; register explicitly if continuing to use.",
            })

    return {
        "already_migrated": already,
        "builtin_case": BUILTIN_NORMAL_CASE_ID,
        "candidate_cases": candidate_cases,
        "candidate_multicase_bindings": [
            {k: v for k, v in e.items() if k != "template_binding"} for e in candidate_multicase_bindings
        ],
        "_templates": candidate_multicase_bindings,
        "target_case_set_id": case_set_id,
        "target_binding_id": binding_id,
        "base_input_set": base_input_set or st.get("default_input_set"),
        "ambiguous": ambiguous,
        "inferred_approvals": 0,
    }


def build_migration_events(st, plan, actor, role, rationale, evidence=None, pctx=None, envelope_rules=None, rules=None):
    """Build atomic event list to materialize cases.migrated + mapped cases + case set + multi-case binding (0 inferred approvals)."""
    from .cases_envelope_rules import declared_outputs
    from .core import SotError

    if rules is not None:
        if envelope_rules is not None and envelope_rules != rules:
            raise SotError("[INV-25.envelope_rule_required] cases_migrate received conflicting rules and envelope_rules")
        envelope_rules = rules
    if envelope_rules is not None and not isinstance(envelope_rules, dict):
        raise SotError("[INV-25.incompatible_envelope_units] envelope_rules must be a JSON object")
    ev_list = []
    evid = list(evidence or []) or [{"kind": "statement", "ref": f"cases.migrate:{st.get('project') or 'store'}"}]
    pctx = pctx or {}
    has_tok = pctx.get("actor_assurance") == "token_bound"

    def _mk(etype, subj, payload, rat=None, input_set=None):
        ev = {
            "type": etype,
            "subject": subj,
            "actor": actor,
            "role": role,
            "rationale": rat or rationale,
            "payload": payload,
            "evidence": evid,
            "parents": [],
            "status": "Preliminary",
        }
        if input_set:
            ev["input_set"] = input_set
        if pctx.get("principal_type"):
            ev["principal_type"] = pctx["principal_type"]
        if has_tok and pctx.get("token_id"):
            ev["token_id"] = pctx["token_id"]
        return ev

    # 1. cases.migrated event (unless already migrated)
    if not plan.get("already_migrated"):
        ev_list.append(_mk("cases.migrated", st.get("project") or "store", {
            "mode": "explicit",
            "candidate_cases": len(plan.get("candidate_cases") or []),
            "candidate_multicase_bindings": len(plan.get("candidate_multicase_bindings") or []),
            "inferred_approvals": 0,
        }))

    existing_cases = set(((st.get("v3_cases") or {}).get("cases") or {}).keys())
    existing_csets = set(((st.get("v3_cases") or {}).get("case_sets") or {}).keys())
    existing_bindings = set((st.get("bindings") or {}).keys())

    created_case_ids = []
    for cc in plan.get("candidate_cases") or []:
        cid = cc["case_id"]
        if cid not in existing_cases:
            ev_list.append(_mk("case.defined", cid, {
                "case_id": cid,
                "label": cid,
                "category": cc.get("category") or "migrated",
                "extends": cc.get("extends"),
                "scope": "*",
                "overrides": dict(cc.get("overrides") or {}),
                "description": f"Migrated from input_set '{cc.get('source_input_set')}'",
                "lifecycle_state": "active",
            }, rat=f"Migrate input_set '{cc.get('source_input_set')}' to operating_case '{cid}'"))
            created_case_ids.append(cid)
            existing_cases.add(cid)

    # 2. Materialize case_set if requested or candidate cases exist
    cset_id = plan.get("target_case_set_id")
    if not cset_id and created_case_ids:
        cset_id = (plan.get("_templates") or [{}])[0].get("target_case_set_id") or "cset.migrated"
    if cset_id and cset_id not in existing_csets and created_case_ids:
        ev_list.append(_mk("case_set.defined", cset_id, {
            "case_set_id": cset_id,
            "mode": "explicit",
            "case_ids": list(created_case_ids),
            "rationale": f"Materialize migrated case_set '{cset_id}'",
        }, rat=f"Materialize migrated case_set '{cset_id}'"))
        existing_csets.add(cset_id)

    # 3. Materialize multi-case binding(s) with 0 inferred approvals
    templates = plan.get("_templates") or []
    base_is = plan.get("base_input_set") or st.get("default_input_set")
    if templates:
        for tmpl in templates:
            bid = plan.get("target_binding_id") or tmpl["target_binding_id"]
            tb = tmpl.get("template_binding") or {}
            if bid in existing_bindings or not cset_id:
                continue
            bp = {
                "binding_id": bid,
                "input_set": base_is or tb.get("input_set"),
                "engine": dict(tb.get("engine") or {"name": tmpl["engine"], "version": "1.0.0"}),
                "inputs": list(tb.get("inputs") or []),
                "expects": list(tb.get("expects") or []),
                "purpose": tb.get("purpose") or f"Migrated multi-case binding for {tmpl['engine']}",
                "case_set": cset_id,
                "envelope_rules": dict(envelope_rules) if envelope_rules else {},
                "run_state": "pending_run",
                "inferred_approvals": 0,
            }
            if tb.get("calculator_id"):
                bp["calculator_id"] = tb["calculator_id"]
            if tb.get("calculator_version"):
                bp["calculator_version"] = tb["calculator_version"]
            if tb.get("code_sha256"):
                bp["code_sha256"] = tb["code_sha256"]
            legacy_ids = list(tmpl.get("legacy_binding_ids") or [])
            bp["cases_migration"] = {"legacy_binding_ids": legacy_ids}
            if tb.get("output_contract") is not None:
                bp["output_contract"] = dict(tb["output_contract"])
            if not bp["envelope_rules"]:
                known_fields = set(declared_outputs(st, bp)[1])
                for lid in legacy_ids:
                    lb = (st.get("bindings") or {}).get(lid)
                    if isinstance(lb, dict):
                        known_fields.update(declared_outputs(st, lb)[1])
                bp["envelope_rule_gap"] = {
                    "status": "open",
                    "reason": "no_envelope_rule",
                    "fields": sorted(known_fields),
                }
            ev_list.append(_mk("calc.bound", bid, bp, rat=f"Materialize migrated multi-case binding '{bid}' (0 inferred approvals)", input_set=bp.get("input_set")))
            existing_bindings.add(bid)
    elif plan.get("target_binding_id") and cset_id and plan["target_binding_id"] not in existing_bindings:
        bid = plan["target_binding_id"]
        ev_list.append(_mk("calc.bound", bid, {
            "binding_id": bid,
            "input_set": base_is,
            "engine": {"name": bid, "version": "1.0.0"},
            "inputs": [],
            "expects": [],
            "purpose": f"Migrated multi-case binding '{bid}'",
            "case_set": cset_id,
            "envelope_rules": dict(envelope_rules or {}),
            "run_state": "pending_run",
            "inferred_approvals": 0,
        }, rat=f"Materialize migrated multi-case binding '{bid}' (0 inferred approvals)", input_set=base_is))
    for ev in ev_list:
        bp = ev.get("payload") or {}
        if ev.get("type") == "calc.bound" and "cases_migration" not in bp:
            bp["cases_migration"] = {"legacy_binding_ids": []}
            if not bp.get("envelope_rules"):
                bp["envelope_rule_gap"] = {"status": "open", "reason": "no_envelope_rule", "fields": []}
    return ev_list
