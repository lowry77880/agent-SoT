"""Project-policy action mapping for every registered event (INV-17).

The store supplies the mechanism. AUTHORITY_TABLE declares default authority;
project procedures may narrow it with authority_policy rules using the actions
below, exact event types (for example "pid.removed"), or wildcard patterns.
"""
from .core import SotError


def context_principal_type():
    from .gov_principals import get_principal_context
    ctx = get_principal_context()
    return "human" if ctx.get("principal_type") == "human" and ctx.get("actor_assurance") == "token_bound" else "agent"

# Events whose role authorization is evaluated by governance.check_authority_events.
LEGACY_CHECKED_EVENTS = frozenset({
    "project.defined", "entity.created", "requirement.defined", "decision.recorded",
    "entity.revised", "issue.resolved", "approval.recorded", "waiver.granted",
    "waiver.closed", "baseline.created", "suspect.confirmed",
})

EVENT_POLICY_ACTIONS = {
    "project.defined": "assert",
    "entity.created": "assert",
    "requirement.defined": "assert",
    "decision.recorded": "assert",
    "entity.revised": "supersede",
    "issue.resolved": "resolve_conflict",
    "approval.recorded": "approve",
    "waiver.granted": "waive_requirement",
    "waiver.closed": "waive_requirement",
    "baseline.created": "baseline",
    "suspect.confirmed": "approve",

    # P&ID connectivity, removal, layout, and milestones
    "connectivity.linked": "connect",
    "connectivity.unlinked": "remove",
    "pid.removed": "remove",
    "layout.updated": "layout",

    # Phase 3 lifecycle, asset continuity, findings, approvals, and change orders
    "stage.transitioned": "baseline",
    "option_set.down_selected": "approve",
    "asset.renamed": "supersede",
    "asset.replaced": "supersede",
    "asset.rerated": "supersede",
    "asset.decommissioned": "remove",
    "finding.opened": "assert",
    "finding.fix_submitted": "supersede",
    "finding.accepted": "approve",
    "approval.dispositioned": "approve",
    "change_order.opened": "assert",
    "change_order.approved": "approve",
    "external_system.registered": "policy",
    "external_model.registered": "calculate",
    "external_model.pushed": "calculate",
    "external_model.pulled": "calculate",
    "cad.geometry_updated": "assert",
    "import_debt.opened": "assert",
    "import_debt.reconciled": "assert",
    "spatial.frame_defined": "assert",
    "spatial.gravity_set": "assert",
    "spatial.equipment_placed": "assert",
    "spatial.nozzle_placed": "assert",
    "spatial.route_defined": "assert",
    "spatial.route_confirmed": "assert",
    "spatial.zone_defined": "assert",
    "spatial.check_recorded": "assert",
    "spatial.migrated": "assert",
    "fact.accepted": "approve",
    "fact.proposal_disposed": "assert",
    "consumer.classified": "assert",
    "view.issued": "approve",
    "governed_reads.migrated": "approve",
    "calculator.registered": "assert", "calculator.version_published": "assert", "calculator.submitted_for_review": "assert",
    "calculator.qualified": "approve", "calculator.deprecated": "approve", "calculator.withdrawn": "approve",
    "calculator.adopted": "approve", "calculator.adoption_declined": "approve", "calculator.adoption_review_opened": "assert",
    "calculator.withdrawal_propagated": "assert", "calculator.qualification_evidence_captured": "assert", "calculator_qualification.migrated": "approve", "cases.migrated": "approve", "case.defined": "assert", "case.override_updated": "assert", "case.activated": "approve", "case.retired": "approve", "case.reactivated": "approve", "case_set.defined": "assert", "case_set.updated": "approve", "case.not_applicable_declared": "approve", "calc.case_run_recorded": "assert", "store.test_mode_declared": "approve", "store.experimental_enabled": "approve", "view.exported_external": "approve",
    "milestone.labeled": "baseline",

    # Sources, requirements, facts, and baselines
    "reference.recorded": "source",
    "source.diff_recorded": "source",
    "source.section_dispositioned": "source",
    "source.uncovered_change_dispositioned": "source",
    "requirement.agreed": "approve",
    "requirement.deleted": "remove",
    "requirement.clause_moved": "supersede",
    "baseline.signed": "baseline",
    "fact.merged": "supersede",

    # Remaining registered events
    "status.changed": "supersede",
    "issue.raised": "assert",
    "input_set.defined": "supersede",
    "input_set.promoted": "approve",
    "calc.bound": "calculate",
    "calc.run_recorded": "calculate",
    "calc.retired": "remove",
    "view.defined": "view",
    "view.updated": "view",
    "unit.defined": "supersede",
    "calibration.drift_discovered": "assert",
    "vv.recorded": "verify_requirement",
    "review.checked": "supersede",
    "review.issued_for_review": "supersede",
    "review.approved": "approve",
    "review.issued": "approve",
    "review.assumption_dispositioned": "approve",
    "conflict.resolved": "resolve_conflict",
    "policy.updated": "administer",
    "store.governance_enabled": "administer",
    "principal.revoked": "administer",
    "checkpoint.sealed": "administer",
}

# Operations that are not independent entries in the engineering event log.
AUXILIARY_POLICY_ACTIONS = {
    "pid.batch": "pid.batch",
    "view.accessed": "view.accessed",
}

# Semantic actions for operations stored through generic entity events.
ENTITY_POLICY_ACTIONS = {
    "clarification_query": "clarification_query",
    "source_document": "source.register",
    "pid": "pid.write",
}

_DRAFT = "Agents may record preliminary engineering data through the commit gate; protected data and project policy can require human sign-off."
_REVERSIBLE = "History-preserving project operation; INV-17 leaves any restriction on which principals may perform it to project policy."

ANY_PRINCIPAL_REASONS = {
    "store.governance_enabled": "Bootstrap event that enables governance; limited to administrative roles by AUTHORITY_TABLE.",
    "calc.bound": _DRAFT,
    "calc.run_recorded": "Records a reproducible calculation result computed from stored inputs.",
    "calc.retired": _REVERSIBLE,
    "view.defined": "Defines a derived view; does not change the engineering data it renders.",
    "view.updated": "Changes a derived view; does not change the engineering data it renders.",
    "unit.defined": "Registers a unit; conflicting or invalid units remain subject to quantity validation.",
    "reference.recorded": "Records a reference pointer, including sources and clarification material, without approving a design.",
    "review.checked": "Records the result of a review check; approval and issuing remain human-only.",
    "review.issued_for_review": "Submits material for review; it does not approve or issue the design.",
    "vv.recorded": "Records verification or validation evidence; holds block verification.",
    "issue.resolved": "Resolves a working issue; open holds block closure.",
    "issue.raised": "Any participant must be able to flag a problem; raising an issue does not approve a change.",
    "suspect.confirmed": "Flags potentially affected data for review; does not itself approve replacement data.",
    "calibration.drift_discovered": "Any participant must be able to report detected instrument drift.",
    "project.defined": _DRAFT,
    "entity.created": _DRAFT,
    "requirement.defined": _DRAFT,
    "decision.recorded": _DRAFT,
    "fact.merged": "Consolidates duplicate facts into one canonical value while retaining history.",
    "source.diff_recorded": "Records a deterministic comparison between registered source revisions.",
    "source.uncovered_change_dispositioned": "An agent classifies an uncovered source change; the resulting requirements baseline still needs human sign-off.",
    "connectivity.linked": _DRAFT,
    "connectivity.unlinked": _REVERSIBLE,
    "layout.updated": "Changes presentation-only layout metadata, not engineering values.",
    "pid.removed": "Removal is a history-preserving tombstone. INV-17 leaves removal authority to the project, whose policy can deny it or require a token-bound human.",
    "requirement.clause_moved": "Moves a requirement's source pointer; agreeing or deleting the requirement remains human-only.",
    "pid.batch": "Container operation; every contained operation is authorized separately against project policy.",
    "view.accessed": "Non-engineering read marker stored outside the engineering event log; project policy can restrict it.",
    "asset.renamed": "History-preserving tag update on an immutable asset_id; prior tags remain in aliases[] and all references follow the asset.",
    "asset.replaced": "Records physical serial replacement while keeping serial-bound certificates tied to the retired serial and flagging missing new-serial evidence.",
    "asset.rerated": "Records a change-request-backed design rerate and automatically flags dependent calculations, proofs, and approvals as suspect.",
    "asset.decommissioned": "History-preserving closure disposition; default template requires a token-bound human, while INV-17 allows project policy to delegate (e.g. contributor under an approved CO).",
    "finding.opened": "Any participant must be able to open an inspection finding with opening evidence; closure still requires an independent human reviewer.",
    "finding.fix_submitted": "Submits corrective-action evidence for an open finding; acceptance remains restricted to an independent token-bound human reviewer.",
    "change_order.opened": "Opens a potential or draft change order for post-freeze scope; post-freeze edits remain blocked until a token-bound human approves it.",
    "external_model.registered": "Registers a bound external model file hash and field map; only permitted for Role (b) systems approved by project policy.",
    "external_model.pushed": "Exports a stamped snapshot of store-owned inputs for an external model run without mutating engineering facts.",
    "external_model.pulled": "Pulls external model outputs through the INV-18 read-back drift check; drifted inputs are rejected or marked provisional.",
    "cad.geometry_updated": "Role (b) 3D CAD / plot-plan adapter write of store-owned geometry and attributes through the commit gate (no private copy).",
    "import_debt.opened": "Records temporary brownfield import_debt linked to a source passage and marks affected entities provisional.",
    "import_debt.reconciled": "Reconciles temporary brownfield import_debt once modeled in the store or excluded as non-engineering content.",
    "spatial.frame_defined": "Defines or updates a rigid root or child coordinate frame (translation in metres + proper rotation).",
    "spatial.gravity_set": "Sets the explicit project gravity 3-vector in root frame (m/s^2; may be zero).",
    "spatial.equipment_placed": "Places or moves an equipment entity with primitive shapes (box/cylinder/cone/sphere) in its frame.",
    "spatial.nozzle_placed": "Sets local nozzle position and outward direction on a declared P&ID port.",
    "spatial.route_defined": "Defines or updates a pipe_route with ordered straight/arc segments tied to a process_line and ports.",
    "spatial.route_confirmed": "Confirms attached pipe_route segments after an equipment move, clearing needs_review flags.",
    "spatial.zone_defined": "Defines or updates a spatial reserved_zone (maintenance, lifting, access, hazardous_area).",
    "spatial.check_recorded": "Records deterministic spatial check results pinned to feature, frame, and policy versions.",
    "spatial.migrated": "Records opt-in migration of legacy v3 geometry (converted or linked as import_debt).",
    "fact.accepted": "Accepts a specific entity field value as governing for governed reads (INV-23).",
    "fact.proposal_disposed": "Marks a pending field proposal refused, rejected, withdrawn, or superseded.",
    "consumer.classified": "Classifies a consumer as display_only or judgement (INV-23).",
    "view.issued": "Issues a pinned revision of a view or deliverable and resets changed-since-last-issue.",
    "governed_reads.migrated": "Opts a v3 store into governed reads using only real version-pinned approvals/baselines.",
    "calculator.registered": "Registers a calculator entity (INV-24).", "calculator.version_published": "Publishes an immutable calculator version.",
    "calculator.submitted_for_review": "Submits a draft calculator version for qualification review.", "calculator.qualified": "Qualifies a calculator version by an independent human qualifier.",
    "calculator.deprecated": "Deprecates a qualified calculator version without marking results suspect.", "calculator.withdrawn": "Withdraws a calculator version and propagates suspect status.",
    "calculator.adopted": "Adopts a qualified calculator version pointer and hash into a project.", "calculator.adoption_declined": "Declines adopting a newer calculator version with a recorded reason.",
    "calculator.adoption_review_opened": "Opens a project adoption review item for a newly published library version.", "calculator.withdrawal_propagated": "Propagates a library calculator withdrawal to dependent project bindings.",
    "calculator.qualification_evidence_captured": "Captures adopted calculator qualification records in the project log at handover freeze (INV-24).",
    "calculator_qualification.migrated": "Opt-in calculator qualification migration record (INV-24).", "cases.migrated": "Opt-in multi-case operating envelope migration (INV-25).", "case.defined": "Defines an operating_case with sparse overrides.", "case.override_updated": "Updates sparse overrides on an operating_case.", "case.activated": "Activates a draft operating_case.", "case.retired": "Retires an operating_case.", "case.reactivated": "Reactivates a retired operating_case.", "case_set.defined": "Defines a dynamic or explicit case_set.", "case_set.updated": "Updates a case_set.", "case.not_applicable_declared": "Marks an operating_case N/A for a multi-case binding.", "calc.case_run_recorded": "Records per-case calc results and updates derived envelope.", "store.test_mode_declared": "Irreversibly declares store-level test mode (INV-26).", "store.experimental_enabled": "Enables an experimental feature on this store.", "view.exported_external": "Records human-authorized external document export (INV-26).",
}

_KIND_DEFAULTS = {
    "connectivity.linked": "connection",
    "connectivity.unlinked": "connection",
    "layout.updated": "layout",
    "milestone.labeled": "milestone",
    "baseline.created": "baseline",
    "baseline.signed": "baseline",
    "requirement.agreed": "requirement",
    "requirement.deleted": "requirement",
    "requirement.clause_moved": "requirement",
    "source.diff_recorded": "document",
    "source.section_dispositioned": "document",
    "source.uncovered_change_dispositioned": "document",
    "issue.raised": "issue",
    "issue.resolved": "issue",
    "view.defined": "view",
    "view.updated": "view",
    "policy.updated": "policy",
    "pid.batch": "batch",
    "view.accessed": "view",
    "stage.transitioned": "project",
    "option_set.down_selected": "option_set",
    "asset.renamed": "equipment",
    "asset.replaced": "equipment",
    "asset.rerated": "equipment",
    "asset.decommissioned": "equipment",
    "finding.opened": "finding",
    "finding.fix_submitted": "finding",
    "finding.accepted": "finding",
    "approval.dispositioned": "approval",
    "change_order.opened": "change_order",
    "change_order.approved": "change_order",
    "external_system.registered": "policy",
    "external_model.registered": "external_model",
    "external_model.pushed": "external_model",
    "external_model.pulled": "external_model",
    "cad.geometry_updated": "plot_object",
    "import_debt.opened": "import_debt",
    "import_debt.reconciled": "import_debt",
    "spatial.frame_defined": "coord_frame",
    "spatial.gravity_set": "project",
    "spatial.equipment_placed": "equipment",
    "spatial.nozzle_placed": "equipment",
    "spatial.route_defined": "pipe_route",
    "spatial.route_confirmed": "pipe_route",
    "spatial.zone_defined": "reserved_zone",
    "spatial.check_recorded": "project",
    "spatial.migrated": "equipment",
    "fact.accepted": "store",
    "fact.proposal_disposed": "store",
    "consumer.classified": "store",
    "view.issued": "store",
    "governed_reads.migrated": "store",
    "calculator.registered": "store", "calculator.version_published": "store", "calculator.submitted_for_review": "store",
    "calculator.qualified": "store", "calculator.deprecated": "store", "calculator.withdrawn": "store",
    "calculator.adopted": "store", "calculator.adoption_declined": "store", "calculator.adoption_review_opened": "store",
    "calculator.withdrawal_propagated": "store", "calculator.qualification_evidence_captured": "store", "calculator_qualification.migrated": "store", "cases.migrated": "store", "case.defined": "store", "case.override_updated": "store", "case.activated": "store", "case.retired": "store", "case.reactivated": "store", "case_set.defined": "store", "case_set.updated": "store", "case.not_applicable_declared": "store", "calc.case_run_recorded": "store", "store.test_mode_declared": "store", "store.experimental_enabled": "store", "view.exported_external": "store",
}

_PID_KINDS = frozenset({"equipment", "line_spec", "process_line", "valve", "instrument", "control_loop"})


def validate_principal_rules(raw):
    """Reject malformed principal constraints in a newly written policy."""
    if not isinstance(raw, dict) or not isinstance(raw.get("rules"), list):
        return
    for i, r in enumerate(raw["rules"]):
        if not isinstance(r, dict):
            continue
        effect = str(r.get("effect", "allow")).lower()
        if "principal" in r or effect == "require":
            if r.get("principal") != "token_bound_human" or effect not in ("allow", "require"):
                raise SotError(
                    f"policy rule[{i}]: a principal constraint requires principal='token_bound_human' "
                    f"and effect 'require' or 'allow'"
                )
        if "principal_type" in r and r["principal_type"] not in ("human", "agent"):
            raise SotError(f"policy rule[{i}]: principal_type must be 'human' or 'agent'")


def _matches(rule, ev, action, kind, subject, field):
    from .governance import _rule_matches
    if not isinstance(rule, dict):
        return False
    if "principal_type" in rule:
        actual = "human" if _human(ev) else "agent"
        if rule["principal_type"] != actual:
            return False
        # Match remaining selectors independently of the active context.
        rule = dict(rule)
        rule.pop("principal_type")
    return _rule_matches(rule, ev.get("role", ""), action, kind, subject, field)


def _effect(rule):
    return str(rule.get("effect", "allow")).lower()


def _human(ev):
    return ev.get("principal_type") == "human" and ev.get("actor_assurance") == "token_bound"


def evaluate_policy_aliases(policy, ev, actions, kind, subject, fields=("*",), *,
                            require_allow=True, deny_actions=None):
    """Evaluate denials, principal constraints, and permissions. Returns violation messages."""
    if not isinstance(policy, dict) or policy.get("mode") == "off":
        return []
    rules = policy.get("rules") or []
    if not rules:
        return []
    role = ev.get("role", "")
    denials = list(actions if deny_actions is None else deny_actions)
    errors = []

    for r in rules:
        if not isinstance(r, dict):
            continue
        effect = _effect(r)
        if effect == "deny":
            hits = [(a, f) for a in denials for f in fields if _matches(r, ev, a, kind, subject, f)]
            if hits:
                a, f = hits[0]
                target = f"{kind}:{subject}" + (f".{f}" if f != "*" else "")
                errors.append(f"role '{role}' explicitly denied '{a}' on {target}")
        if "principal" in r or effect == "require":
            hits = [a for a in denials for f in fields if _matches(r, ev, a, kind, subject, f)]
            if hits:
                required = r.get("principal")
                if required != "token_bound_human":
                    errors.append(f"[INV-17.invalid_principal_rule] invalid principal constraint {required!r} (fail-closed)")
                elif not _human(ev):
                    errors.append(
                        f"[INV-17.token_bound_human_required] project policy requires a token-bound human for "
                        f"'{hits[0]}' on {kind}:{subject} (actor '{ev.get('actor')}', role '{role}')"
                    )
    if errors:
        return list(dict.fromkeys(errors))

    if require_allow and role != "system":
        granted = False
        for a in actions:
            ok = not any(
                isinstance(r, dict) and _effect(r) == "deny"
                and _matches(r, ev, a, kind, subject, "*")
                for r in rules
            )
            allowed = any(
                isinstance(r, dict) and _effect(r) == "allow"
                and ("principal" not in r or (r.get("principal") == "token_bound_human" and _human(ev)))
                and _matches(r, ev, a, kind, subject, "*")
                for r in rules
            )
            if ok and allowed:
                granted = True
                break
        if not granted:
            errors.append(f"role '{role}' is not authorized for '{actions[0]}' on {kind}:{subject}")
    return errors


# Policies written before these actions existed may grant the corresponding older action.
# An explicit allow rule naming a new action or event turns off this compatibility fallback.
COMPATIBILITY_FALLBACKS = {
    "remove": ("supersede",),
    "connect": ("assert", "supersede"),
    "layout": ("assert", "supersede"),
    "source": ("assert", "supersede"),
    "calculate": ("assert", "supersede"),
    "view": ("assert", "supersede"),
    "verify_requirement": ("approve",),
}


def _compatible_default(policy, ev, aliases, kind, subject):
    from .governance import _as_list, _match_any, check_action_allowed
    action = aliases[0]
    for r in policy.get("rules") or []:
        if not isinstance(r, dict) or _effect(r) != "allow":
            continue
        for pat in _as_list(r.get("actions", r.get("action")), ("*",)):
            if pat != "*" and any(_match_any(a, [pat]) for a in aliases):
                return False
    if action == "administer":
        # Administrative events retain their dedicated AUTHORITY_TABLE and policy-administration checks.
        return True
    for fallback in COMPATIBILITY_FALLBACKS.get(action, ()):
        ok, _ = check_action_allowed(policy, ev.get("role", ""), fallback, kind=kind, subject=subject, field="*")
        if ok:
            return True
    return False


def check_operation_policy(policy, ev, aliases, kind, subject, fields=("*",)):
    messages = evaluate_policy_aliases(policy, ev, aliases, kind, subject, fields)
    if len(messages) == 1 and " is not authorized for " in messages[0]:
        if _compatible_default(policy, ev, aliases, kind, subject):
            return []
    return messages


def check_mapped_events(base_st, sealed_events, policy):
    """Check every event against the complete policy mapping. Returns violation dicts."""
    if not sealed_events or not isinstance(policy, dict) or policy.get("mode") == "off":
        return []
    ents = {}
    for eid, e in (base_st.get("entities") or {}).items():
        d = e.get("data") if isinstance(e.get("data"), dict) else {}
        ents[eid] = {
            "kind": e.get("kind", "entity"),
            "source": bool(d.get("controlled_source") or d.get("evidence_type") == "client_source"),
        }
    out = []

    def add(ev, action, subject, messages):
        for m in messages:
            out.append({
                "event_id": ev.get("event_id"),
                "subject": subject,
                "field": None,
                "role": ev.get("role"),
                "action": action,
                "guard": "authority_policy",
                "message": m,
            })

    current = policy
    for ev in sealed_events:
        t = ev.get("type")
        sid = ev.get("subject", "")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        data = p.get("data") if isinstance(p.get("data"), dict) else {}
        creating = t in ("project.defined", "entity.created", "requirement.defined", "decision.recorded")
        default_kind = {"project.defined": "project", "requirement.defined": "requirement", "decision.recorded": "decision"}.get(t)
        if creating:
            kind = p.get("kind", default_kind)
        else:
            kind = (ents.get(sid) or {}).get("kind") or _KIND_DEFAULTS.get(t) or p.get("kind") or "store"

        subject = sid
        if t in ("source.diff_recorded", "source.section_dispositioned", "source.uncovered_change_dispositioned"):
            subject = p.get("doc_id") or sid

        if t not in EVENT_POLICY_ACTIONS:
            add(ev, str(t), sid, [f"[INV-17.unmapped_event] event type {t!r} has no policy action mapping (fail-closed)"])
            continue

        action = EVENT_POLICY_ACTIONS[t]
        aliases = list(dict.fromkeys([action, t]))
        is_source = bool(data.get("controlled_source") or data.get("evidence_type") == "client_source"
                         or (not creating and (ents.get(sid) or {}).get("source")))
        if creating or t in ("entity.revised", "status.changed"):
            if kind == "clarification_query":
                aliases.append("clarification_query")
            if is_source:
                aliases.append("source.register")
            if kind in _PID_KINDS:
                aliases.append("pid.write")

        fields = tuple(dict.fromkeys(["*", *data.keys()]))
        rules = current.get("rules") or []

        if t not in LEGACY_CHECKED_EVENTS:
            msgs = check_operation_policy(current, ev, aliases, kind, subject, fields)
            add(ev, action, subject, msgs)
        else:
            # Existing legacy checks retain their behavior; add exact/semantic restrictions.
            for r in rules:
                if not isinstance(r, dict):
                    continue
                effect = _effect(r)
                if effect == "deny":
                    for a in aliases:
                        if any(_pattern_specific(pat, a) for pat in _specific_patterns(r, aliases)):
                            if _matches(r, ev, a, kind, subject, "*"):
                                add(ev, action, subject, [f"role '{ev.get('role', '')}' explicitly denied '{a}' on {kind}:{subject}"])
                                break
                    else:
                        if "principal_type" in r and any(_matches(r, ev, a, kind, subject, f) for a in aliases for f in fields):
                            add(ev, action, subject, [f"role '{ev.get('role', '')}' explicitly denied '{action}' on {kind}:{subject}"])
                elif "principal" in r or effect == "require":
                    one = dict(current)
                    one["rules"] = [r]
                    add(ev, action, subject, evaluate_policy_aliases(one, ev, aliases, kind, subject, fields, require_allow=False))

        # A generic edit must not bypass restrictions on removal by setting a tombstone field.
        indirect_delete = t in ("entity.created", "entity.revised", "requirement.defined", "status.changed") and (
            bool(data.get("deleted")) or str(data.get("lifecycle_state") or "").lower() == "deleted"
            or (t == "status.changed" and str(p.get("status") or ev.get("status") or "").lower() in ("deleted", "removed"))
        )
        if indirect_delete and kind in (_PID_KINDS | {"clarification_query", "requirement"}):
            removal = ["remove", "pid.removed"] if kind in _PID_KINDS else ["remove"]
            add(ev, "remove", subject, check_operation_policy(current, ev, removal, kind, subject, fields))

        if creating:
            ents[sid] = {"kind": kind, "source": is_source}
        elif data.get("controlled_source") and sid in ents:
            ents[sid]["source"] = True

        # Subsequent operations in the same commit also obey a policy installed earlier in it.
        if t == "policy.updated" and isinstance(p.get("policy"), dict):
            from .policy import normalize_policy_dict
            try:
                current = normalize_policy_dict(p["policy"])
            except Exception:
                add(ev, action, subject, ["[INV-17.invalid_policy] invalid policy update (fail-closed)"])

    return out


def _specific_patterns(rule, aliases):
    from .governance import _as_list
    pats = _as_list(rule.get("actions", rule.get("action")), ("*",))
    return [p for p in pats if any(_pattern_specific(p, a) for a in aliases)]


def _pattern_specific(pattern, alias):
    from .governance import AUTHORITY_ACTIONS, _match_any
    # Legacy action names are handled by the original checker.
    if pattern == "*" or pattern in AUTHORITY_ACTIONS:
        return False
    return _match_any(alias, [pattern])


def enforce_auxiliary_policy(st, operation, *, role, actor=None, subject="*"):
    """Enforce project policy for pid batch containers and non-engineering view access."""
    from .governance import AuthorityError, load_authority_policy
    from .gov_principals import get_principal_context

    if operation not in AUXILIARY_POLICY_ACTIONS:
        raise SotError(f"[INV-17.unmapped_event] unknown operation {operation!r} (fail-closed)")
    policy = load_authority_policy(st=st)
    if policy.get("mode") == "off":
        return []
    ctx = get_principal_context()
    ev = {"type": operation, "subject": subject, "role": role or "", "actor": actor or role, "payload": {}}
    if ctx.get("actor_assurance") == "token_bound":
        ev.update({
            "role": ctx.get("role", ev["role"]),
            "actor": ctx.get("actor", ev["actor"]),
            "principal_type": ctx.get("principal_type"),
            "actor_assurance": "token_bound",
        })
    action = AUXILIARY_POLICY_ACTIONS[operation]
    kind = _KIND_DEFAULTS[operation]

    # Container and access markers are restricted when a rule names them or uses a wildcard.
    # Each event inside a batch is additionally checked by the commit gate.
    from .governance import _as_list, _match_any
    named = any(
        pat != "*" and _match_any(action, [pat])
        for r in policy.get("rules") or [] if isinstance(r, dict)
        for pat in _as_list(r.get("actions", r.get("action")), ("*",))
    )
    sub = policy
    if named:
        msgs = evaluate_policy_aliases(sub, ev, [action], kind, subject)
    else:
        # Wildcard denials and wildcard principal constraints still apply.
        msgs = evaluate_policy_aliases(sub, ev, [action], kind, subject, require_allow=False)
    if operation == "view.accessed" and not ev.get("role"):
        for r in policy.get("rules") or []:
            if not isinstance(r, dict):
                continue
            pats = _as_list(r.get("actions", r.get("action")), ("*",))
            roles = _as_list(r.get("role", r.get("roles")), ("*",))
            if any(pat != "*" and _match_any(action, [pat]) for pat in pats) and "*" not in roles:
                if _effect(r) == "deny" or "principal" in r:
                    msgs.append("[INV-17.role_required] view access is restricted by project policy; specify --role")
                    break
    if msgs and policy.get("mode") == "enforce":
        raise AuthorityError(subject, [{
            "event_id": None, "subject": subject, "field": None, "role": ev["role"],
            "action": action, "guard": "authority_policy", "message": m,
        } for m in msgs])
    return msgs


def _granting_rule(r):
    if "principal" not in r and str(r.get("effect", "allow")).lower() != "require": return True
    from .policy_actions import context_principal_type; return str(r.get("effect", "allow")).lower() == "allow" and r.get("principal") == "token_bound_human" and context_principal_type() == "human"
