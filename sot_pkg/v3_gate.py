"""Single v3 pre-commit gate and store validation orchestrator (stdlib only)."""
from .approvals_v3 import check_approval_events, compute_expiry_alerts, unsettled_approvals
from .asset_lineage import check_asset_events, missing_replacement_certs
from .fact_once import audit_facts, check_duplicate_fact_events
from .findings_v3 import check_finding_events, open_findings
from .handover_v3 import check_handover_and_co_events
from .external_systems_v3 import check_external_system_events, validate_external_systems_manifest
from .external_models_v3 import check_external_model_events
from .roundtrip_v3 import check_import_debt_events
from .spatial_v3 import check_spatial_events, validate_spatial_state
from .lifecycle_v3 import check_lifecycle_events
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



# Canonical registry of entity data fields controlled exclusively by dedicated human-only v3 events.
# Generic entity.revised (including pid edit) must never bypass these events.
HUMAN_ONLY_CONTROLLED_FIELDS = (
    {"kind": "*", "field": "lifecycle_stage", "event": "stage.transitioned / asset.decommissioned", "values": None},
    {"kind": "option_set", "field": "selected_option", "event": "option_set.down_selected", "values": None},
    {"kind": "option_set", "field": "down_selected_by", "event": "option_set.down_selected", "values": None},
    {"kind": "option_set", "field": "state", "event": "option_set.down_selected", "values": ("down_selected",)},
    {"kind": "finding", "field": "state", "event": "finding.accepted", "values": ("accepted", "closed")},
    {"kind": "finding", "field": "accepted_by", "event": "finding.accepted", "values": None},
    {"kind": "finding", "field": "accepted_at", "event": "finding.accepted", "values": None},
    {"kind": "approval", "field": "disposition", "event": "approval.dispositioned", "values": None},
    {"kind": "approval", "field": "disposition_by", "event": "approval.dispositioned", "values": None},
    {"kind": "approval", "field": "disposition_at", "event": "approval.dispositioned", "values": None},
    {"kind": "change_order", "field": "status", "event": "change_order.approved", "values": ("approved",)},
    {"kind": "change_order", "field": "approved_by", "event": "change_order.approved", "values": None},
    {"kind": "change_order", "field": "approved_at", "event": "change_order.approved", "values": None},
    {"kind": "requirement", "field": "req_status", "event": "requirement.agreed", "values": ("agreed",)},
    {"kind": "requirement", "field": "lifecycle_state", "event": "requirement.agreed", "values": ("agreed",)},
)


def check_human_only_field_bypass(base_st, sealed_list, mdoc=None):
    """Block generic entity.revised from writing fields controlled by dedicated human-only events."""
    from .core import SotError
    if not is_v3_store(base_st, mdoc):
        return
    ents = dict(base_st.get("entities") or {})
    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t == "entity.created":
            ents[sid] = {"id": sid, "kind": p.get("kind"), "data": dict(p.get("data") or {})}
            continue
        if t != "entity.revised":
            continue
        ent = ents.get(sid) or {}
        kind = ent.get("kind") or p.get("kind") or ""
        old_data = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        new_data = p.get("data") if isinstance(p.get("data"), dict) else {}
        for rule in HUMAN_ONLY_CONTROLLED_FIELDS:
            if rule["kind"] != "*" and rule["kind"] != kind:
                continue
            fname = rule["field"]
            if fname not in new_data:
                continue
            val = new_data[fname]
            if val == old_data.get(fname):
                continue
            if rule["values"] is None or val in rule["values"]:
                raise SotError(
                    f"[INV-17.human_event_bypass] cannot modify '{fname}' on '{sid}' via generic entity.revised; "
                    f"use dedicated governed event {rule['event']}"
                )

def run_v3_precommit_checks(base_st, sealed_list, mdoc=None):
    """Run all v3 commit-gate checks before any event is appended to events.jsonl."""
    for ev in sealed_list:
        check_anti_hoarding(ev)
        check_requirement_lifecycle_rules(ev, base_st, mdoc=mdoc)
        check_baseline_readiness(ev, base_st, mdoc=mdoc)
        check_requirement_quality(ev, base_st, mdoc=mdoc)
        check_clause_pointer_integrity(ev, base_st, mdoc=mdoc)
    check_duplicate_fact_events(base_st, sealed_list, mdoc=mdoc)
    check_evidence_references(base_st, sealed_list, mdoc=mdoc)
    check_pid_graph_events(base_st, sealed_list, mdoc=mdoc)
    check_lifecycle_events(base_st, sealed_list, mdoc=mdoc)
    check_asset_events(base_st, sealed_list, mdoc=mdoc)
    check_finding_events(base_st, sealed_list, mdoc=mdoc)
    check_approval_events(base_st, sealed_list, mdoc=mdoc)
    check_handover_and_co_events(base_st, sealed_list, mdoc=mdoc)
    check_external_system_events(base_st, sealed_list, mdoc=mdoc)
    check_external_model_events(base_st, sealed_list, mdoc=mdoc)
    check_import_debt_events(base_st, sealed_list, mdoc=mdoc)
    check_spatial_events(base_st, sealed_list, mdoc=mdoc)
    from .spatial_dimensions import check_pipe_dimension_events; check_pipe_dimension_events(base_st, sealed_list, mdoc=mdoc)
    from .governed_reads_events import AcceptanceConflictError, validate_governed_reads_events
    gr_errs = validate_governed_reads_events(base_st, sealed_list)
    if gr_errs:
        msg = "; ".join(gr_errs)
        if any("INV-23.acceptance_conflict" in e for e in gr_errs):
            raise AcceptanceConflictError(msg)
        from .core import SotError
        raise SotError(msg)
    from .test_mode import validate_test_mode_events; validate_test_mode_events(base_st, sealed_list)
    from .experimental import validate_experimental_events; validate_experimental_events(base_st, sealed_list)
    from .calc_qual_events import validate_calc_qual_events; validate_calc_qual_events(base_st, sealed_list)
    from .cases_events import validate_cases_events; validate_cases_events(base_st, sealed_list)
    check_human_only_field_bypass(base_st, sealed_list, mdoc=mdoc)


def validate_v3_state(st, mdoc=None):
    """Store-level v3 validation hook called by schema_check.validate(). Returns (errors, warnings)."""
    if not is_v3_store(st, mdoc):
        return [], []
    errors = []
    warnings = []
    errors.extend(check_contradictory_requirements(st, mdoc=mdoc))
    errors.extend(validate_external_systems_manifest(st, mdoc=mdoc))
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
    prov = compute_provisional_status(st)
    if prov["has_provisional"]:
        ents = st.get("entities") or {}
        def _is_linked_import_debt(r):
            if r.get("basis") != "import_debt":
                return False
            d = (ents.get(r.get("root_entity") or "") or {}).get("data") or {}
            sp = d.get("source_passage")
            has_sp = isinstance(sp, dict) and bool(sp.get("document_id") or sp.get("field") or sp.get("text"))
            return has_sp and bool(str(d.get("reason") or "").strip())
        roots = prov.get("roots") or []
        all_governed_prov = bool(roots) and all(_is_linked_import_debt(r) or r.get("basis") == "head_read" for r in roots)
        prefix = "[info:governed] " if all_governed_prov else ""
        warnings.append(
            f"{prefix}[INV-14.provisional] {prov['provisional_count']} provisional item(s) "
            f"from {prov['root_count']} root(s)"
        )
    pid_errs, pid_warns = validate_pid_graph(st, mdoc=mdoc)
    errors.extend(pid_errs)
    warnings.extend(pid_warns)
    sp_errs, sp_warns = validate_spatial_state(st, mdoc=mdoc)
    errors.extend(sp_errs)
    warnings.extend(sp_warns)
    for mc in missing_replacement_certs(st):
        warnings.append(
            f"[INV-08.missing_replacement_cert] {mc['entity_id']} serial '{mc['serial_number']}' "
            f"missing certificate(s): {', '.join(mc['missing_cert_types'])}"
        )
    from .spatial_migrate import _has_clash_waiver, _parse_clash_finding_meta
    for of in open_findings(st):
        fid = of["finding_id"]
        fent = (st.get("entities") or {}).get(fid) or {}
        fd = fent.get("data") if isinstance(fent.get("data"), dict) else {}
        is_clash, csubj, aff = _parse_clash_finding_meta(fid, fd)
        waived = _has_clash_waiver(st, fid, aff, extra_subjects=(csubj,)) if is_clash else _has_clash_waiver(st, fid, ())
        prefix = "[info:governed] " if waived else ""
        warnings.append(f"{prefix}[INV-09.open_finding] finding '{fid}' is '{of['state']}'")
    for ua in unsettled_approvals(st):
        warnings.append(
            f"[INV-09.unsettled_approval] approval '{ua['approval_id']}' is '{ua['state']}'"
            + (f" ({ua['suspect_reason']})" if ua.get("suspect_reason") else "")
        )
    alerts = compute_expiry_alerts(st)
    for ex in alerts["expired"]:
        warnings.append(f"[INV-09.expired] {ex['kind']} '{ex['id']}' expired at {ex['expires_at']}")
    for es in alerts["expiring_soon"]:
        warnings.append(
            f"[INV-09.expiring_soon] {es['kind']} '{es['id']}' expires at {es['expires_at']} "
            f"({es['days_remaining']} days remaining)"
        )
    from .cases_envelope_rules import envelope_rule_warnings
    warnings.extend(envelope_rule_warnings(st))
    for bid, bl in sorted((st.get("baselines") or {}).items()):
        if not isinstance(bl, dict):
            continue
        fk = str(bl.get("freeze_kind") or "").lower()
        _cc = bl.get("change_control")
        _cc_mode = str(_cc.get("mode") if isinstance(_cc, dict) else (_cc or "")).lower()
        if fk in ("handover", "handover_freeze") and _cc_mode == "off":
            _rat = str((_cc.get("off_rationale") if isinstance(_cc, dict) else "") or "").strip()
            warnings.append(
                f"[INV-06.handover_change_control_off] handover baseline '{bid}' explicitly sets change_control='off'"
                + (f" (rationale: {_rat})" if _rat else "")
            )
    return errors, warnings
