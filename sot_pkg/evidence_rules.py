"""Documented evidence rules for strict validation and policy administration.

Strict validation warns when an event presenting engineering facts has no evidence.
The following events are exempt because their own recorded content or approval trail
is their basis. Any evidence supplied for them must still satisfy the event schema.
"""
import copy
import json

from .core import SotError

ADMINISTRATIVE_EVIDENCE_RULES = {
    "policy.updated": "Administrative policy decision; the actor, rationale, and any approval or change-request reference are recorded in the event.",
    "store.governance_enabled": "Administrative enablement of governance; recorded by the enabling administrator with a rationale.",
    "principal.revoked": "Administrative credential revocation; recorded by the revoking administrator with a rationale.",
    "checkpoint.sealed": "Administrative integrity checkpoint derived from the existing hash chain.",
}

PID_EVIDENCE_EXEMPT_EVENTS = frozenset({
    "layout.updated", "connectivity.linked", "connectivity.unlinked", "pid.removed", "milestone.labeled",
})

PHASE3_SELF_EVIDENCING_RULES = {
    "stage.transitioned": "Lifecycle gate transition recorded by a token-bound human principal with rationale.",
    "option_set.down_selected": "Concept down-selection recorded by a token-bound human with selection rationale and rejected alternatives.",
    "asset.renamed": "History-preserving tag rename on an immutable asset_id; prior tag retained in aliases[].",
    "asset.replaced": "Physical serial replacement record; serial-bound certificates remain tied to their respective serials.",
    "asset.rerated": "Governed rerate tied to a change_request and justification; dependent calcs/proofs are flagged suspect.",
    "asset.decommissioned": "Decommissioning disposition recorded by a token-bound human; left-in-place assets require regulatory sign-off evidence before freeze.",
    "finding.opened": "Inspection finding carries its own opening evidence artifact hash or registered evidence entity ID.",
    "finding.fix_submitted": "Corrective-action submission carries its own fix evidence artifact hash or registered evidence entity ID.",
    "finding.accepted": "Independent token-bound human reviewer acceptance of submitted fix evidence.",
    "approval.dispositioned": "Token-bound human regulatory disposition with recorded rationale.",
    "change_order.opened": "Change order draft/potential record; authorizes no frozen-store edits until approved.",
    "change_order.approved": "Token-bound human approval of a post-freeze change order.",
    "external_system.registered": "Administrative external-system role registration recorded by a token-bound human administrator.",
    "external_model.registered": "Bound external model registration carrying content SHA-256 hash and explicit input/output mapping.",
    "external_model.pushed": "Stamped store input export for an external model run carrying deterministic state_hash.",
    "external_model.pulled": "External model result pull carrying input stamp, model SHA-256 hash, and input read-back.",
    "cad.geometry_updated": "Role (b) 3D CAD / plot-plan adapter write of store-owned geometry through the commit gate.",
    "import_debt.opened": "Temporary brownfield import debt carrying its own linked source_passage and quote_sha256.",
    "import_debt.reconciled": "Reconciliation of brownfield import debt with recorded resolution_note and modeled_in pointers.",
    "spatial.frame_defined": "Coordinate frame definition carrying explicit unit and rigid transform.",
    "spatial.gravity_set": "Explicit project gravity vector configuration in root frame.",
    "spatial.equipment_placed": "Typed equipment spatial placement and primitive envelope written through the commit gate.",
    "spatial.nozzle_placed": "Typed nozzle position and direction attached to a declared P&ID port.",
    "spatial.route_defined": "Typed pipe route segments linked to an existing process_line and connected ports.",
    "spatial.route_confirmed": "Confirmation of attached pipe route segments after an equipment move.",
    "spatial.zone_defined": "Spatial reserved zone definition (maintenance, lifting, access, hazardous_area).",
    "spatial.check_recorded": "Deterministic spatial check run pinned to feature, frame, and policy versions.",
    "spatial.migrated": "Opt-in migration record of legacy v3 geometry (converted or linked as import_debt).",
    "fact.accepted": "Human acceptance promoting a recorded field proposal to governing status.",
    "fact.proposal_disposed": "Disposition record marking a field proposal refused, rejected, withdrawn, or superseded.",
    "consumer.classified": "Consumer classification record (display_only vs judgement).",
    "view.issued": "Issued deliverable revision pinning governing field values at issue.",
    "governed_reads.migrated": "Opt-in governed reads migration record with inferred acceptances and migration debt.",
    "calculator.registered": "Registers a calculator entity (INV-24).",
    "calculator.version_published": "Publishes an immutable calculator version.",
    "calculator.submitted_for_review": "Submits a calculator version for independent qualification review.",
    "calculator.qualified": "Qualifies a calculator version by an independent human qualifier.",
    "calculator.deprecated": "Deprecates a qualified calculator version without marking results suspect.",
    "calculator.withdrawn": "Withdraws a calculator version and propagates suspect status.",
    "calculator.adopted": "Adopts a qualified calculator version pointer and hash into a project.",
    "calculator.adoption_declined": "Declines adopting a newer calculator version with a recorded reason.",
    "calculator.adoption_review_opened": "Opens a project adoption review item for a newly published library version.",
    "calculator.withdrawal_propagated": "Propagates a library calculator withdrawal to dependent project bindings.",
    "calculator.qualification_evidence_captured": "Captures adopted calculator qualification evidence in the project log at handover freeze.",
    "calculator_qualification.migrated": "Opt-in calculator qualification migration record (INV-24).", "cases.migrated": "Opt-in multi-case envelope migration (INV-25).", "case.defined": "Operating case definition with sparse overrides.", "case.override_updated": "Operating case override update.", "case.activated": "Human approval activating an operating case.", "case.retired": "Human approval retiring an operating case.", "case.reactivated": "Human approval reactivating an operating case.", "case_set.defined": "Operating case set definition.", "case_set.updated": "Governed case set update.", "case.not_applicable_declared": "Human-approved case N/A disposition.", "calc.case_run_recorded": "Per-case calculation execution record.", "store.test_mode_declared": "Irreversible test mode declaration.", "store.experimental_enabled": "Human-admin opt-in enabling an experimental store feature.", "view.exported_external": "Human-authorized external view export manifest.",
}


def evidence_not_applicable(ev, st, mdoc=None):
    """Return a documented reason if this event does not require separate evidence, else None."""
    t = ev.get("type")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t in ADMINISTRATIVE_EVIDENCE_RULES:
        return ADMINISTRATIVE_EVIDENCE_RULES[t]

    from .v3_registry import is_v3_store
    from .pid_graph import PID_ENTITY_KINDS
    if not is_v3_store(st, mdoc):
        return None
    kind = p.get("kind") or (st.get("entities") or {}).get(ev.get("subject"), {}).get("kind")
    if t in PHASE3_SELF_EVIDENCING_RULES:
        return PHASE3_SELF_EVIDENCING_RULES[t]
    if t in PID_EVIDENCE_EXEMPT_EVENTS or (t in ("entity.created", "entity.revised") and kind in PID_ENTITY_KINDS):
        return "Designer-originated P&ID authoring, presentation metadata, or milestone labeling."
    details = p.get("details")
    if (t == "issue.raised" and isinstance(details, dict)
            and details.get("category") == "layout_task"
            and details.get("sheet_id") and details.get("problem_key")
            and str(ev.get("subject") or "").startswith(f"issue.layout.{str(details.get('sheet_id')).lower()}.")):
        return "System-generated layout task; the deterministic fit-check findings are recorded in payload.details."
    return None


def parse_policy_evidence(items):
    """Normalize kind:ref, plain statements, JSON objects/arrays, and evidence dictionaries."""
    from .plugins import available_evidence_kinds
    if items is None:
        return []
    if isinstance(items, (str, dict)):
        items = [items]
    kinds = set(available_evidence_kinds())

    def normalize(item):
        if isinstance(item, dict):
            if not isinstance(item.get("kind"), str) or not item.get("kind") or not isinstance(item.get("ref"), str) or not item["ref"].strip():
                raise SotError("policy evidence object requires non-empty string fields 'kind' and 'ref'")
            return copy.deepcopy(item)
        s = str(item or "").strip()
        if not s:
            raise SotError("policy evidence must not be empty")
        if s[:1] in "{[":
            try:
                parsed = json.loads(s)
            except json.JSONDecodeError as exc:
                raise SotError(f"invalid JSON in policy evidence: {exc}")
            return parsed
        kind, sep, ref = s.partition(":")
        if sep and kind in kinds:
            if not ref.strip():
                raise SotError(f"policy evidence '{s}' requires a reference after '{kind}:'")
            return {"kind": kind, "ref": ref}
        return {"kind": "statement", "ref": s}

    out = []
    for item in items:
        value = normalize(item)
        if isinstance(value, list):
            for entry in value:
                if not isinstance(entry, dict):
                    raise SotError("policy evidence JSON array must contain evidence objects")
                out.append(normalize(entry))
        else:
            out.append(value)
    return out
