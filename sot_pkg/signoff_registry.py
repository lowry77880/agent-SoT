"""Single commit-gate sign-off authorization registry & protected payload key guard (S1, S2, FR-22, INV-26).

Default-deny: every registered event type in core.EVENT_TYPES must be explicitly classified in
SIGNOFF_REGISTRY as one of:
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

# Single authoritative classification of EVERY registered event type (default-deny).
SIGNOFF_REGISTRY = {
    # --- Human-only even in test_mode ---
    "store.test_mode_declared": {"class": "human_only", "gate": "admin", "init_exempt": True},
    "view.exported_external": {"class": "human_only", "gate": "any_authorized"},

    # --- Human judgement sign-offs (token-bound human unless store is in test_mode) ---
    "approval.recorded": {"class": "signoff", "gate": "approve"},
    "approval.dispositioned": {"class": "signoff", "gate": "approve"},
    "review.checked": {"class": "signoff", "gate": "review"},
    "review.approved": {"class": "signoff", "gate": "review"},
    "review.issued": {"class": "signoff", "gate": "review"},
    "review.assumption_dispositioned": {"class": "signoff", "gate": "review"},
    "vv.recorded": {"class": "signoff", "gate": "verify"},
    "calculator.qualified": {"class": "signoff", "gate": "qualify", "role_code": "INV-24.qualifier_authority_required"},
    "calculator.deprecated": {"class": "signoff", "gate": "qualify_or_admin", "role_code": "INV-24.qualifier_authority_required"},
    "calculator.withdrawn": {"class": "signoff", "gate": "qualify_or_admin", "role_code": "INV-24.qualifier_authority_required"},
    "fact.accepted": {"class": "signoff", "gate": "accept", "role_code": "INV-23.acceptance_requires_authority"},
    "baseline.signed": {"class": "signoff", "gate": "any_authorized"},
    "change_order.approved": {"class": "signoff", "gate": "any_authorized"},
    "waiver.granted": {"class": "signoff", "gate": "approve"},
    "waiver.closed": {"class": "signoff", "gate": "approve"},
    "requirement.agreed": {"class": "signoff", "gate": "approve"},
    "finding.accepted": {"class": "signoff", "gate": "any_authorized"},
    "case.activated": {"class": "signoff", "gate": "accept"},
    "case.retired": {"class": "signoff", "gate": "accept"},
    "case.reactivated": {"class": "signoff", "gate": "accept"},
    "case.not_applicable_declared": {"class": "signoff", "gate": "accept"},
    "cases.migrated": {"class": "signoff", "gate": "accept", "init_exempt": True},

    # --- Standard operational / authoring / read-model events ---
    "asset.decommissioned": {"class": "standard"},
    "asset.renamed": {"class": "standard"},
    "asset.replaced": {"class": "standard"},
    "asset.rerated": {"class": "standard"},
    "baseline.created": {"class": "standard"},
    "cad.geometry_updated": {"class": "standard"},
    "calc.bound": {"class": "standard"},
    "calc.case_run_recorded": {"class": "standard"},
    "calc.retired": {"class": "standard"},
    "calc.run_recorded": {"class": "standard"},
    "calculator.adopted": {"class": "standard"},
    "calculator.adoption_declined": {"class": "standard"},
    "calculator.adoption_review_opened": {"class": "standard"},
    "calculator.qualification_evidence_captured": {"class": "standard"},
    "calculator.registered": {"class": "standard"},
    "calculator.submitted_for_review": {"class": "standard"},
    "calculator.version_published": {"class": "standard"},
    "calculator.withdrawal_propagated": {"class": "standard"},
    "calculator_qualification.migrated": {"class": "standard"},
    "calibration.drift_discovered": {"class": "standard"},
    "case.defined": {"class": "standard"},
    "case.override_updated": {"class": "standard"},
    "case_set.defined": {"class": "standard"},
    "case_set.updated": {"class": "standard"},
    "change_order.opened": {"class": "standard"},
    "checkpoint.sealed": {"class": "standard"},
    "conflict.resolved": {"class": "standard"},
    "connectivity.linked": {"class": "standard"},
    "connectivity.unlinked": {"class": "standard"},
    "consumer.classified": {"class": "standard"},
    "decision.recorded": {"class": "standard"},
    "entity.created": {"class": "standard"},
    "entity.revised": {"class": "standard"},
    "external_model.pulled": {"class": "standard"},
    "external_model.pushed": {"class": "standard"},
    "external_model.registered": {"class": "standard"},
    "external_system.registered": {"class": "standard"},
    "fact.merged": {"class": "standard"},
    "fact.proposal_disposed": {"class": "standard"},
    "finding.fix_submitted": {"class": "standard"},
    "finding.opened": {"class": "standard"},
    "governed_reads.migrated": {"class": "standard"},
    "import_debt.opened": {"class": "standard"},
    "import_debt.reconciled": {"class": "standard"},
    "input_set.defined": {"class": "standard"},
    "input_set.promoted": {"class": "standard"},
    "issue.raised": {"class": "standard"},
    "issue.resolved": {"class": "standard"},
    "layout.updated": {"class": "standard"},
    "milestone.labeled": {"class": "standard"},
    "option_set.down_selected": {"class": "standard"},
    "pid.removed": {"class": "standard"},
    "policy.updated": {"class": "standard"},
    "principal.revoked": {"class": "standard"},
    "project.defined": {"class": "standard"},
    "reference.recorded": {"class": "standard"},
    "requirement.clause_moved": {"class": "standard"},
    "requirement.defined": {"class": "standard"},
    "requirement.deleted": {"class": "standard"},
    "review.issued_for_review": {"class": "standard"},
    "source.diff_recorded": {"class": "standard"},
    "source.section_dispositioned": {"class": "standard"},
    "source.uncovered_change_dispositioned": {"class": "standard"},
    "spatial.check_recorded": {"class": "standard"},
    "spatial.equipment_placed": {"class": "standard"},
    "spatial.frame_defined": {"class": "standard"},
    "spatial.gravity_set": {"class": "standard"},
    "spatial.migrated": {"class": "standard"},
    "spatial.nozzle_placed": {"class": "standard"},
    "spatial.route_confirmed": {"class": "standard"},
    "spatial.route_defined": {"class": "standard"},
    "spatial.zone_defined": {"class": "standard"},
    "stage.transitioned": {"class": "standard"},
    "status.changed": {"class": "standard"},
    "store.governance_enabled": {"class": "standard"},
    "suspect.confirmed": {"class": "standard"},
    "unit.defined": {"class": "standard"},
    "view.defined": {"class": "standard"},
    "view.issued": {"class": "standard"},
    "view.updated": {"class": "standard"},
}

SIGNOFF_EVENT_TYPES = frozenset(
    k for k, v in SIGNOFF_REGISTRY.items() if v["class"] in ("signoff", "human_only")
)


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
    """S1 default-deny classification check + S2 protected payload keys check for every event."""
    for ev in gov_eval_list:
        t = ev.get("type")
        if t not in SIGNOFF_REGISTRY:
            raise SotError(
                f"[GATE.unclassified_event_type] event type {t!r} is not classified in SIGNOFF_REGISTRY (default-deny)"
            )
        enforce_protected_payload_keys(base_st, ev)


def enforce_signoff_authorization(st, ev, scope, ptype, assurance, gov_store, check_human_fn, emit_fn):
    """S1 single sign-off authorization check invoked by authority gate for every event."""
    t = ev.get("type")
    if t not in SIGNOFF_REGISTRY:
        emit_fn(
            "GATE.unclassified_event_type",
            f"[GATE.unclassified_event_type] event type {t!r} is not classified in SIGNOFF_REGISTRY (default-deny)",
        )
        return
    entry = SIGNOFF_REGISTRY[t]
    cls = entry["class"]
    if cls == "standard":
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if entry.get("init_exempt") and p.get("mode") == "init":
        return

    from .v3_registry import is_v3_store
    from . import core
    _mdoc = None
    try:
        _mdoc = core.manifest()
    except Exception:
        pass
    gov_or_v3 = bool(gov_store or is_v3_store(st, _mdoc))
    if cls == "signoff" and not gov_or_v3:
        return

    sid, role = ev.get("subject"), ev.get("role")
    store_tm = bool(isinstance(st, dict) and st.get("test_mode"))
    require_human = (cls == "human_only") or (not store_tm)
    # Require token-bound human principal on governed/v3 sign-offs (except agent-allowed test_mode)
    _HUMAN_DOMAIN_CODES = {
        "store.test_mode_declared": "INV-26.test_mode_requires_human_admin",
        "view.exported_external": "INV-26.external_export_requires_human",
        "case.defined": "INV-25.case_governance_requires_human",
        "case.activated": "INV-25.case_governance_requires_human",
        "case.retired": "INV-25.case_governance_requires_human",
        "case.override_updated": "INV-25.case_governance_requires_human",
        "case_set.defined": "INV-25.case_governance_requires_human",
        "case_set.updated": "INV-25.case_governance_requires_human",
        "case_set.retired": "INV-25.case_governance_requires_human",
        "cases.migrated": "INV-25.case_governance_requires_human",
    }
    if require_human and (ptype != "human" or assurance != "token_bound"):
        for code, msg in check_human_fn(ev, sid, f"{t} ({scope})", trigger=f"signoff_registry:{t}"):
            emit_fn(code, msg)
        dom_code = _HUMAN_DOMAIN_CODES.get(t)
        if dom_code:
            emit_fn(dom_code, f"[{dom_code}] {t} requires a token-bound human principal")

    _ROLE_DOMAIN_CODES = {
        "store.test_mode_declared": "INV-26.test_mode_requires_human_admin",
        "case.defined": "INV-25.case_change_requires_authority",
        "case.activated": "INV-25.case_change_requires_authority",
        "case.retired": "INV-25.case_change_requires_authority",
        "case.override_updated": "INV-25.case_change_requires_authority",
        "case_set.defined": "INV-25.case_change_requires_authority",
        "case_set.updated": "INV-25.case_change_requires_authority",
        "case_set.retired": "INV-25.case_change_requires_authority",
        "cases.migrated": "INV-25.case_change_requires_authority",
    }
    allowed_roles = _roles_for_signoff_gate(entry.get("gate"), st)
    if allowed_roles is not None and role not in allowed_roles:
        rc = entry.get("role_code") or _ROLE_DOMAIN_CODES.get(t) or "FR-22.authority_role_denied"
        emit_fn(
            rc,
            f"[{rc}] [FR-22.authority_role_denied] role '{role}' cannot perform '{t}' on '{sid}' ({scope}); allowed={sorted(allowed_roles)}",
        )
