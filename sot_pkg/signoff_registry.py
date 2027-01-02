"""Single commit-gate sign-off authorization registry & protected payload key guard (S1, S2, FR-22, INV-26).

Default-deny: every registered event type in core.EVENT_TYPES must be explicitly classified in
SIGNOFF_REGISTRY by its object family (EVENT_FAMILY_CLASSES) or an explicit reasoned override
(EVENT_FAMILY_OVERRIDES):
  - "standard": ordinary operational/authoring event (governed by authority table & validators)
  - "signoff": human judgement sign-off event; requires token-bound human + canonical role in
               governed/v3 stores (agents with the authorized role are allowed only in test_mode)
  - "human_only": ALWAYS requires a token-bound human principal, even in test_mode

Protected payload keys (e.g., "test_mode", "governance_enabled") are rejected centrally on
every event type that is not their sole dedicated declaration event.
"""
from .core import SotError
from .role_registry import authorized_roles_for_gate

# Protected payload keys -> sole event type(s) permitted to carry them.
PROTECTED_PAYLOAD_KEYS = {
    "test_mode": frozenset({"store.test_mode_declared"}),
    "governance_enabled": frozenset({"store.governance_enabled"}),
}


def event_family(event_type):
    """Return the object-family prefix (before '.') for an event type."""
    return str(event_type or "").split(".", 1)[0]


# Default registry class per object family. Variants of the same object (defined/updated/retired/etc.)
# share this class unless explicitly listed with a reason in EVENT_FAMILY_OVERRIDES.
EVENT_FAMILY_CLASSES = {
    "approval": {"class": "signoff", "gate": "approve"},
    "asset": {"class": "standard"},
    "baseline": {"class": "standard"},
    "cad": {"class": "standard"},
    "calc": {"class": "standard"},
    "calculator": {"class": "standard"},
    "calculator_qualification": {"class": "standard"},
    "calibration": {"class": "standard"},
    "case": {"class": "standard"},
    "case_set": {"class": "standard"},
    "cases": {"class": "signoff", "gate": "accept", "init_exempt": True},
    "change_order": {"class": "standard"},
    "checkpoint": {"class": "standard"},
    "conflict": {"class": "standard"},
    "connectivity": {"class": "standard"},
    "consumer": {"class": "standard"},
    "decision": {"class": "standard"},
    "entity": {"class": "standard"},
    "external_model": {"class": "standard"},
    "external_system": {"class": "standard"},
    "fact": {"class": "standard"},
    "finding": {"class": "standard"},
    "governed_reads": {"class": "standard"},
    "import_debt": {"class": "standard"},
    "input_set": {"class": "standard"},
    "issue": {"class": "standard"},
    "layout": {"class": "standard"},
    "milestone": {"class": "standard"},
    "option_set": {"class": "standard"},
    "pid": {"class": "standard"},
    "policy": {"class": "standard"},
    "principal": {"class": "standard"},
    "project": {"class": "standard"},
    "reference": {"class": "standard"},
    "requirement": {"class": "standard"},
    "review": {"class": "signoff", "gate": "review"},
    "source": {"class": "standard"},
    "spatial": {"class": "standard"},
    "stage": {"class": "standard"},
    "status": {"class": "standard"},
    "store": {"class": "standard"},
    "suspect": {"class": "standard"},
    "unit": {"class": "standard"},
    "view": {"class": "standard"},
    "vv": {"class": "signoff", "gate": "verify"},
    "waiver": {"class": "signoff", "gate": "approve"},
}

# Single explicit whitelist of event types whose governance class diverges from their family default.
# Every entry MUST state a concrete reason.
EVENT_FAMILY_OVERRIDES = {
    "store.test_mode_declared": {
        "class": "human_only", "gate": "admin", "init_exempt": True,
        "reason": "Irreversible test-mode declaration always requires a token-bound human admin.",
    },
    "store.experimental_enabled": {
        "class": "human_only", "gate": "admin",
        "reason": "Enabling an experimental feature always requires a token-bound human admin.",
    },
    "view.exported_external": {
        "class": "human_only", "gate": "any_authorized",
        "reason": "Releasing documents outside the store always requires a token-bound human even in test_mode.",
    },
    "baseline.signed": {
        "class": "signoff", "gate": "any_authorized",
        "reason": "Multi-party baseline sign-off is a formal governance judgement, unlike creating a draft baseline.",
    },
    "calculator.qualified": {
        "class": "signoff", "gate": "qualify", "role_code": "INV-24.qualifier_authority_required",
        "reason": "Independent calculator qualification is a formal sign-off, unlike authoring/publishing drafts.",
    },
    "calculator.deprecated": {
        "class": "signoff", "gate": "qualify_or_admin", "role_code": "INV-24.qualifier_authority_required",
        "reason": "Deprecating a qualified calculator is a formal lifecycle sign-off (honors test_mode).",
    },
    "calculator.withdrawn": {
        "class": "signoff", "gate": "qualify_or_admin", "role_code": "INV-24.qualifier_authority_required",
        "reason": "Withdrawing a qualified calculator is a formal lifecycle sign-off (honors test_mode).",
    },
    "case.activated": {
        "class": "signoff", "gate": "accept",
        "reason": "Activating a case admits it into governing envelopes, unlike authoring draft cases/overrides.",
    },
    "case.retired": {
        "class": "signoff", "gate": "accept",
        "reason": "Retiring a case removes it from governing envelopes and requires approval authority.",
    },
    "case.reactivated": {
        "class": "signoff", "gate": "accept",
        "reason": "Reactivating a retired case re-admits it into governing envelopes.",
    },
    "case.not_applicable_declared": {
        "class": "signoff", "gate": "accept",
        "reason": "Declaring a case N/A excludes it from an envelope and requires approval authority.",
    },
    "change_order.approved": {
        "class": "signoff", "gate": "any_authorized",
        "reason": "Approving a post-handover change order is a formal sign-off, unlike opening a draft CO.",
    },
    "fact.accepted": {
        "class": "signoff", "gate": "accept", "role_code": "INV-23.acceptance_requires_authority",
        "reason": "Accepting a fact promotes it to governing truth, unlike merging or disposing proposals.",
    },
    "finding.accepted": {
        "class": "signoff", "gate": "any_authorized",
        "reason": "Accepting/closing a finding is a formal sign-off, unlike opening or submitting fixes.",
    },
    "requirement.agreed": {
        "class": "signoff", "gate": "approve",
        "reason": "Agreeing a requirement is a formal sign-off, unlike defining or editing draft requirements.",
    },
    "review.issued_for_review": {
        "class": "standard",
        "reason": "Originator submits a deliverable for independent review; not a reviewer sign-off.",
    },
}

_ALL_REGISTERED_EVENTS = (
    "approval.dispositioned", "approval.recorded",
    "asset.decommissioned", "asset.renamed", "asset.replaced", "asset.rerated",
    "baseline.created", "baseline.signed",
    "cad.geometry_updated",
    "calc.bound", "calc.case_run_recorded", "calc.retired", "calc.run_recorded",
    "calculator.adopted", "calculator.adoption_declined", "calculator.adoption_review_opened",
    "calculator.deprecated", "calculator.qualification_evidence_captured", "calculator.qualified",
    "calculator.registered", "calculator.submitted_for_review", "calculator.version_published",
    "calculator.withdrawal_propagated", "calculator.withdrawn",
    "calculator_qualification.migrated",
    "calibration.drift_discovered",
    "case.activated", "case.defined", "case.not_applicable_declared", "case.override_updated",
    "case.reactivated", "case.retired",
    "case_set.defined", "case_set.updated",
    "cases.migrated",
    "change_order.approved", "change_order.opened",
    "checkpoint.sealed", "conflict.resolved",
    "connectivity.linked", "connectivity.unlinked",
    "consumer.classified", "decision.recorded",
    "entity.created", "entity.revised",
    "external_model.pulled", "external_model.pushed", "external_model.registered",
    "external_system.registered",
    "fact.accepted", "fact.merged", "fact.proposal_disposed",
    "finding.accepted", "finding.fix_submitted", "finding.opened",
    "governed_reads.migrated",
    "import_debt.opened", "import_debt.reconciled",
    "input_set.defined", "input_set.promoted",
    "issue.raised", "issue.resolved",
    "layout.updated", "milestone.labeled", "option_set.down_selected",
    "pid.removed", "policy.updated", "principal.revoked", "project.defined",
    "reference.recorded",
    "requirement.agreed", "requirement.clause_moved", "requirement.defined", "requirement.deleted",
    "review.approved", "review.assumption_dispositioned", "review.checked",
    "review.issued", "review.issued_for_review",
    "source.diff_recorded", "source.section_dispositioned", "source.uncovered_change_dispositioned",
    "spatial.check_recorded", "spatial.equipment_placed", "spatial.frame_defined",
    "spatial.gravity_set", "spatial.migrated", "spatial.nozzle_placed",
    "spatial.route_confirmed", "spatial.route_defined", "spatial.zone_defined",
    "stage.transitioned", "status.changed",
    "store.governance_enabled", "store.test_mode_declared", "store.experimental_enabled",
    "suspect.confirmed", "unit.defined",
    "view.defined", "view.exported_external", "view.issued", "view.updated",
    "vv.recorded",
    "waiver.closed", "waiver.granted",
)


def _build_signoff_registry():
    reg = {}
    for et in _ALL_REGISTERED_EVENTS:
        if et in EVENT_FAMILY_OVERRIDES:
            reg[et] = {k: v for k, v in EVENT_FAMILY_OVERRIDES[et].items() if k != "reason"}
        else:
            fam = event_family(et)
            reg[et] = dict(EVENT_FAMILY_CLASSES[fam])
    return reg


# Single authoritative classification of EVERY registered event type (default-deny).
SIGNOFF_REGISTRY = _build_signoff_registry()

SIGNOFF_EVENT_TYPES = frozenset(
    k for k, v in SIGNOFF_REGISTRY.items() if v["class"] in ("signoff", "human_only")
)

_HUMAN_DOMAIN_CODES = {
    "store.test_mode_declared": "INV-26.test_mode_requires_human_admin",
    "store.experimental_enabled": "EXPERIMENTAL.requires_human_admin",
    "view.exported_external": "INV-26.external_export_requires_human",
    "case.activated": "INV-25.case_governance_requires_human",
    "case.retired": "INV-25.case_governance_requires_human",
    "case.reactivated": "INV-25.case_governance_requires_human",
    "case.not_applicable_declared": "INV-25.case_governance_requires_human",
    "cases.migrated": "INV-25.case_governance_requires_human",
}

_ROLE_DOMAIN_CODES = {
    "store.test_mode_declared": "INV-26.test_mode_requires_human_admin",
    "store.experimental_enabled": "EXPERIMENTAL.requires_human_admin",
    "case.activated": "INV-25.case_change_requires_authority",
    "case.retired": "INV-25.case_change_requires_authority",
    "case.reactivated": "INV-25.case_change_requires_authority",
    "case.not_applicable_declared": "INV-25.case_change_requires_authority",
    "cases.migrated": "INV-25.case_change_requires_authority",
}


def effective_registry_entry(ev):
    """Return (effective_event_type, registry_entry) for ev (handles case.defined --activate)."""
    t = ev.get("type") if isinstance(ev, dict) else None
    if t not in SIGNOFF_REGISTRY:
        return t, None
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t == "case.defined" and str(p.get("lifecycle_state") or "draft") == "active":
        return "case.activated", SIGNOFF_REGISTRY["case.activated"]
    return t, SIGNOFF_REGISTRY[t]


def _walk_keys(obj, path=""):
    """Yield (dotted_path, key, value) for every dict key inside a nested JSON payload."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            yield p, k, v
            yield from _walk_keys(v, p)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            yield from _walk_keys(item, f"{path}[{idx}]")


def enforce_protected_payload_keys(st, ev):
    """S2: Reject protected store-policy keys (e.g. test_mode) in ANY non-dedicated event payload."""
    t = ev.get("type")
    payload = ev.get("payload")
    if not isinstance(payload, dict):
        return
    store_tm = bool(isinstance(st, dict) and st.get("test_mode"))
    for dotted, key, val in _walk_keys(payload):
        allowed_events = PROTECTED_PAYLOAD_KEYS.get(key)
        if allowed_events is None:
            continue
        if t in allowed_events:
            continue
        if key == "test_mode" and t == "view.exported_external" and dotted == "test_mode" and bool(val) == store_tm:
            continue
        if key == "test_mode":
            raise SotError(
                f"[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.{dotted}) "
                f"is forbidden on '{t}'; test_mode can only be declared via store.test_mode_declared"
            )
        raise SotError(
            f"[INV-26.test_mode_irreversible] protected store-policy key '{key}' (at payload.{dotted}) "
            f"is forbidden on '{t}'"
        )


def _roles_for_signoff_gate(gate, st):
    """Resolve canonical role set for a sign-off gate from the single role registry."""
    if gate == "admin":
        return frozenset({"admin"})
    if gate == "any_authorized":
        return None
    if gate == "qualify":
        from .calc_qual import qualifier_roles
        return frozenset(qualifier_roles(st))
    if gate == "qualify_or_admin":
        from .calc_qual import qualifier_roles
        return frozenset(list(qualifier_roles(st)) + ["admin"])
    if gate == "accept":
        return authorized_roles_for_gate("approve", st=st)
    return authorized_roles_for_gate(gate, st=st)


def is_effective_human_principal(st, ev):
    """Single canonical check: token-bound human principal, OR irreversible store test_mode."""
    if isinstance(st, dict) and st.get("test_mode"):
        return True
    if not isinstance(ev, dict):
        return False
    return ev.get("principal_type") == "human" and ev.get("actor_assurance") == "token_bound"


def requires_human_principal(st, ev, gov_store=False):
    """Single canonical test_mode resolution for EVERY event type."""
    eff_t, entry = effective_registry_entry(ev)
    if entry is None:
        return False
    cls = entry["class"]
    if cls == "standard":
        return False
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if entry.get("init_exempt") and p.get("mode") == "init":
        return False
    if cls == "signoff":
        from .v3_registry import is_v3_store
        from . import core
        _mdoc = None
        try:
            _mdoc = core.manifest()
        except Exception:
            pass
        if not (gov_store or is_v3_store(st, _mdoc)):
            return False
        return not bool(isinstance(st, dict) and st.get("test_mode"))
    return True  # human_only ALWAYS requires token-bound human, even in test_mode


_MCP_PROTECTED_EXEMPT_TOOLS = frozenset({"propose", "init", "store_declare_test_mode"})


def enforce_mcp_protected_arguments(tool_name, arguments):
    """Reject protected governance/test_mode keys passed via non-exempt MCP tool arguments (INV-26)."""
    if tool_name in _MCP_PROTECTED_EXEMPT_TOOLS or not isinstance(arguments, dict):
        return
    hits = [(dotted, key) for dotted, key, _ in _walk_keys(arguments) if key in PROTECTED_PAYLOAD_KEYS]
    if hits:
        paths = ", ".join(d for d, _ in hits)
        raise SotError(
            f"[INV-26.test_mode_irreversible] MCP tool '{tool_name}' forbids protected argument(s) ({paths}); "
            "use dedicated store.test_mode_declared / store.governance_enabled events"
        )


def check_mcp_protected_args_err(tool_name, arguments, err_fmt):
    """Return an MCP error envelope if protected keys were passed to a non-exempt tool, else None."""
    try:
        enforce_mcp_protected_arguments(tool_name, arguments)
        return None
    except Exception as exc:
        import json as _j
        return {"content": [{"type": "text", "text": _j.dumps(err_fmt(tool_name, exc), ensure_ascii=False)}], "isError": True}


def safe_tool_args_to_argv(name, arguments, converter, err_fmt):
    """Run _tool_args_to_argv safely; malformed args return structured GATE.invalid_arguments instead of INFRA.unexpected_error."""
    import json as _j
    if not isinstance(arguments, dict):
        exc = SotError(f"[GATE.invalid_arguments] tool '{name}' arguments must be a JSON object")
        return None, None, {"content": [{"type": "text", "text": _j.dumps(err_fmt(name, exc), ensure_ascii=False)}], "isError": True}
    try:
        argv = converter(name, arguments)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError) as exc:
        se = SotError(f"[GATE.invalid_arguments] invalid arguments for tool '{name}': {exc}")
        return None, None, {"content": [{"type": "text", "text": _j.dumps(err_fmt(name, se), ensure_ascii=False)}], "isError": True}
    if argv is None:
        return None, f"unknown tool: {name}", None
    return argv, None, None


def assert_events_classified_and_protected(base_st, gov_eval_list):
    """Stage 2: default-deny classification check + protected payload keys check for every event."""
    for ev in gov_eval_list:
        t = ev.get("type")
        if t not in SIGNOFF_REGISTRY:
            raise SotError(
                f"[GATE.unclassified_event_type] event type {t!r} is not classified in SIGNOFF_REGISTRY (default-deny)"
            )
        enforce_protected_payload_keys(base_st, ev)


def enforce_signoff_principal(st, ev, scope, ptype, assurance, gov_store, check_human_fn, emit_fn):
    """Stage 3: event-family principal authority check with test_mode resolved ONCE for every event type."""
    eff_t, entry = effective_registry_entry(ev)
    if entry is None:
        emit_fn(
            "GATE.unclassified_event_type",
            f"[GATE.unclassified_event_type] event type {ev.get('type')!r} is not classified in SIGNOFF_REGISTRY (default-deny)",
        )
        return
    if not requires_human_principal(st, ev, gov_store=gov_store):
        return
    sid = ev.get("subject")
    if ptype != "human" or assurance != "token_bound":
        for code, msg in check_human_fn(ev, sid, f"{eff_t} ({scope})", trigger=f"signoff_registry:{eff_t}"):
            emit_fn(code, msg)
        if assurance != "token_bound":
            emit_fn(
                "FR-22.auth_required",
                f"[FR-22.auth_required] '{eff_t}' requires an authenticated token-bound principal",
            )
        dom_code = _HUMAN_DOMAIN_CODES.get(eff_t)
        if dom_code:
            emit_fn(dom_code, f"[{dom_code}] {eff_t} requires a token-bound human principal")


def enforce_signoff_role(st, ev, scope, gov_store, emit_fn):
    """Stage 5: canonical role check for signoff/human_only events (runs AFTER Stage 4 SoD)."""
    eff_t, entry = effective_registry_entry(ev)
    if entry is None or entry["class"] == "standard":
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if entry.get("init_exempt") and p.get("mode") == "init":
        return
    if entry["class"] == "signoff":
        from .v3_registry import is_v3_store
        from . import core
        _mdoc = None
        try:
            _mdoc = core.manifest()
        except Exception:
            pass
        if not (gov_store or is_v3_store(st, _mdoc)):
            return
    sid, role = ev.get("subject"), ev.get("role")
    allowed_roles = _roles_for_signoff_gate(entry.get("gate"), st)
    if allowed_roles is not None and role not in allowed_roles:
        rc = entry.get("role_code") or _ROLE_DOMAIN_CODES.get(eff_t) or "FR-22.authority_role_denied"
        emit_fn(
            rc,
            f"[{rc}] [FR-22.authority_role_denied] role '{role}' cannot perform '{eff_t}' on '{sid}' ({scope}); allowed={sorted(allowed_roles)}",
        )


def enforce_signoff_authorization(st, ev, scope, ptype, assurance, gov_store, check_human_fn, emit_fn):
    """Backward-compatible combined wrapper (Stage 3 principal + Stage 5 role)."""
    enforce_signoff_principal(st, ev, scope, ptype, assurance, gov_store, check_human_fn, emit_fn)
    enforce_signoff_role(st, ev, scope, gov_store, emit_fn)
