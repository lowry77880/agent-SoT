"""Opt-in migration scanner for INV-25 Multi-Case Operating Envelopes. Stdlib-only."""
from .cases import BUILTIN_NORMAL_CASE_ID, is_cases_active


def plan_cases_migration(st):
    """Read-only scan of an existing store to plan opt-in migration to INV-25.

    Inspects input_sets with extends/overrides, sibling calc_bindings sharing
    (engine.name, purpose), and free-string operating_case tags. Never infers
    unrecorded approvals.
    """
    already = is_cases_active(st)
    input_sets = st.get("input_sets") or {}
    bindings = st.get("bindings") or {}

    candidate_cases = []
    ambiguous = []

    for isid, isrec in sorted(input_sets.items()):
        if not isinstance(isrec, dict):
            continue
        overrides = isrec.get("overrides") or {}
        if isrec.get("extends") and overrides:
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
            continue
        input_sigs = {tuple(sorted(str(s) for s in (b.get("inputs") or []))) for b in blist}
        entry = {
            "engine": ename,
            "purpose": purpose,
            "legacy_binding_ids": [b["id"] for b in blist],
            "source_input_sets": isets,
            "inputs_identical": len(input_sigs) == 1,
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

    # Scan free-string operating_case tags on governed_reads acceptances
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
        "candidate_multicase_bindings": candidate_multicase_bindings,
        "ambiguous": ambiguous,
        "inferred_approvals": 0,
    }
