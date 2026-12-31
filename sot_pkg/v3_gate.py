"""Single v3 Slice 1 pre-commit gate and store validation orchestrator (stdlib only)."""
from .fact_once import audit_facts, check_duplicate_fact_events
from .pid_graph import check_pid_graph_events, validate_pid_graph
from .provisional import check_evidence_references, compute_provisional_status
from .req_quality import (
    check_baseline_readiness,
    check_clause_pointer_integrity,
    check_contradictory_requirements,
    check_requirement_lifecycle_rules,
    check_requirement_quality,
)
from .v3_registry import is_v3_store
from .views_v3 import check_anti_hoarding


def run_v3_precommit_checks(base_st, sealed_list, mdoc=None):
    """Run all v3 Slice 1 commit-gate checks before any event is appended to events.jsonl."""
    for ev in sealed_list:
        check_anti_hoarding(ev)
        check_requirement_lifecycle_rules(ev, base_st, mdoc=mdoc)
        check_baseline_readiness(ev, base_st, mdoc=mdoc)
        check_requirement_quality(ev, base_st, mdoc=mdoc)
        check_clause_pointer_integrity(ev, base_st, mdoc=mdoc)
    check_duplicate_fact_events(base_st, sealed_list, mdoc=mdoc)
    check_evidence_references(base_st, sealed_list, mdoc=mdoc)
    check_pid_graph_events(base_st, sealed_list, mdoc=mdoc)


def validate_v3_state(st, mdoc=None):
    """Store-level v3 validation hook called by schema_check.validate(). Returns (errors, warnings)."""
    if not is_v3_store(st, mdoc):
        return [], []
    errors = []
    warnings = []
    # Contradictory requirements (INV-12)
    errors.extend(check_contradictory_requirements(st, mdoc=mdoc))
    # Fact-once audit (INV-02)
    fa = audit_facts(st, mdoc=mdoc)
    for col in fa["registered_collisions"]:
        sk = col["semantic_key"]
        owners = ", ".join(o["entity"] for o in col["owners"])
        errors.append(
            f"[INV-02.duplicate_fact] duplicate registered property class '{sk['property_class']}' "
            f"in scope '{sk['scope']}' ({sk['operating_case']}/{sk['stage']}) on: {owners}"
        )
    for br in fa["broken_refs"]:
        errors.append(f"[INV-02.fact_ref_invalid] {br['entity']}.{br['field']}: {br['error']}")
    for fo in fa["unregistered_fanout"]:
        recs = ", ".join(r["entity"] for r in fo["records"])
        warnings.append(
            f"[INV-02.unregistered_fanout] unregistered literal '{fo['field']}'={fo['canonical_value']!r} "
            f"repeated on {fo['count']} records: {recs}"
        )
    # Provisional summary (advisory warning until handover freeze)
    prov = compute_provisional_status(st)
    if prov["has_provisional"]:
        warnings.append(
            f"[INV-14.provisional] {prov['provisional_count']} provisional item(s) "
            f"from {prov['root_count']} root(s)"
        )
    pid_errs, pid_warns = validate_pid_graph(st, mdoc=mdoc)
    errors.extend(pid_errs)
    warnings.extend(pid_warns)
    return errors, warnings
