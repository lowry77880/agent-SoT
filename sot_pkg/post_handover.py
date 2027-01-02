"""Default-deny post-handover change-control gate (§3.3, §3.14, INV-25). Stdlib-only."""
from .core import SotError

# Single explicit allowlist of event types exempt from requiring an approved change_order
# after an enforce-mode handover freeze is active. Every other event type in core.EVENT_TYPES
# (including all case.*, case_set.*, cases.migrated, entity.*, calc.bound, etc.) is DENIED by default.
POST_HANDOVER_EXEMPT_EVENTS = frozenset({
    # Change-order & handover signing lifecycle itself
    "change_order.opened",
    "change_order.approved",
    "baseline.signed",
    "milestone.labeled",
    # Audit / checkpoint / export / operational ledger / non-design records
    "checkpoint.sealed",
    "view.exported_external",
    "view.defined",
    "view.updated",
    "view.issued",
    "store.test_mode_declared",
    "store.experimental_enabled",
    "store.governance_enabled",
    "principal.revoked",
    # Reviews, approvals, verification, issues, findings, waivers, fact acceptances, calcs run
    "approval.recorded",
    "approval.dispositioned",
    "review.checked",
    "review.approved",
    "review.issued",
    "review.issued_for_review",
    "review.assumption_dispositioned",
    "vv.recorded",
    "fact.accepted",
    "fact.proposal_disposed",
    "fact.merged",
    "issue.raised",
    "issue.resolved",
    "finding.opened",
    "finding.accepted",
    "finding.fix_submitted",
    "waiver.granted",
    "waiver.closed",
    "calc.run_recorded",
    "calc.case_run_recorded",
    "reference.recorded",
    "decision.recorded",
    "conflict.resolved",
    "suspect.confirmed",
    "source.diff_recorded",
    "source.section_dispositioned",
    "source.uncovered_change_dispositioned",
    "import_debt.opened",
    "import_debt.reconciled",
    "calibration.drift_discovered",
    "calculator.qualification_evidence_captured",
    "calculator.submitted_for_review",
    "calculator.adoption_review_opened",
    "calculator.adoption_declined",
    "calculator.withdrawal_propagated",
    "spatial.check_recorded",
    "external_model.pulled",
    "external_model.pushed",
})


def is_handover_baseline_signed(bl):
    """Return True when a handover baseline has collected all required party signatures."""
    if not isinstance(bl, dict):
        return False
    sigs = bl.get("signatures") if isinstance(bl.get("signatures"), dict) else {}
    req = [str(x).strip() for x in (bl.get("required_parties") or []) if str(x).strip()]
    if req:
        return all(rp in sigs for rp in req)
    return bool(sigs)


def has_enforced_handover_freeze(st):
    """Return True if the store has an active enforce-mode handover/contract freeze baseline."""
    if not isinstance(st, dict):
        return False
    from .handover_v3 import active_frozen_baselines
    if active_frozen_baselines(st):
        return True
    for b in (st.get("baselines") or {}).values():
        if not isinstance(b, dict):
            continue
        fk = str(b.get("freeze_kind") or "").lower()
        _cc = b.get("change_control")
        cc = str(_cc.get("mode") if isinstance(_cc, dict) else (_cc or "")).lower()
        cc_defaulted = bool(isinstance(_cc, dict) and _cc.get("defaulted"))
        if fk == "handover_freeze":
            if cc == "off":
                continue
            return True
        if fk == "contract_freeze" and bool(b.get("signatures")):
            return True
        if fk == "handover":
            if cc == "off":
                continue
            if (cc == "enforce" and not cc_defaulted) or is_handover_baseline_signed(b):
                return True
    return False


def is_approved_change_order(st, co_id):
    """Return True iff co_id names an existing approved change_order entity in st."""
    if not co_id or not isinstance(st, dict):
        return False
    co = (st.get("entities") or {}).get(co_id)
    if not isinstance(co, dict) or co.get("kind") != "change_order":
        return False
    cdata = co.get("data") or {}
    st_val = str(cdata.get("co_status") or cdata.get("status") or co.get("status") or "").lower()
    return st_val in ("approved", "verified")


def enforce_post_handover_change_control(base_st, gov_eval_list):
    """Default-deny post-handover change-control check over every event in gov_eval_list."""
    if not has_enforced_handover_freeze(base_st):
        return
    ents = base_st.get("entities") or {}
    for ev in gov_eval_list:
        t = ev.get("type")
        if t in POST_HANDOVER_EXEMPT_EVENTS:
            continue
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        from .handover_v3 import POST_FREEZE_EXEMPT_KINDS, _is_as_operated_only_revision
        if t == "entity.created" and p.get("kind") in POST_FREEZE_EXEMPT_KINDS:
            continue
        if t == "entity.revised":
            cur_ent = ents.get(ev.get("subject"))
            if isinstance(cur_ent, dict) and cur_ent.get("kind") in POST_FREEZE_EXEMPT_KINDS:
                continue
            if _is_as_operated_only_revision(ev, ents):
                continue
        co_id = (
            p.get("change_order_id")
            or p.get("change_order_ref")
            or p.get("change_order")
            or p.get("change_request_ref")
            or ev.get("change_order_id")
            or ev.get("change_order_ref")
        )
        if not is_approved_change_order(base_st, co_id):
            extra = (
                " [INV-24.change_order_required_after_handover]"
                if str(t).startswith("calculator.")
                else (" [INV-06.frozen_store_requires_change_order]" if not str(t).startswith(("case.", "case_set.", "cases.")) else "")
            )
            raise SotError(
                f"[INV-25.post_freeze_requires_change_order]{extra} '{t}' on '{ev.get('subject')}' "
                f"after enforce-mode handover freeze requires an approved change_order"
            )
