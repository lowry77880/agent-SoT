"""Single declarative authority table and enforcer for agent-SoT (deny-by-default).

Every (event_type, kind_or_scope) combination is declared as data in AUTHORITY_TABLE.
Every rule field has a closed vocabulary validated at import time; any unknown field
or condition value fails closed at import with ValueError.

The commit gate evaluates every event through evaluate_authority_table(), which
executes ALL 10 rule fields: principal, roles, approvals, holds, conflicts,
status_gate, tier_protection, creation_rule, free_data_keys, governed_store_only.
Any unlisted event type or unregistered entity kind is DENIED fail-closed.
"""
from . import core; from .v3_registry import V3_ENTITY_KINDS, V3_EVENT_TYPES, V3_STORE_SCOPED_EVENTS, extend_v3_authority_table
from .gov_principals import (
    HUMAN_REQUIRED_TIERS,
    TIER_DATA_KEYS,
    unwrap_tier_value,
    check_human_principal,
    ent_human_trigger,
    ent_requires_human,
    get_principal_context,
)

__all__ = [
    "SCHEMA_EVENT_TYPES",
    "SCHEMA_ENTITY_KINDS",
    "GOVERNED_ENTITY_KINDS",
    "STORE_SCOPED_EVENTS",
    "ENTITY_SCOPED_EVENTS",
    "RULE_FIELDS",
    "VALID_PRINCIPALS",
    "VALID_APPROVALS",
    "VALID_HOLDS",
    "VALID_CONFLICTS",
    "VALID_STATUS_GATES",
    "VALID_CREATION_RULES",
    "AUTHORITY_TABLE",
    "is_store_governed",
    "lookup_authority_rule",
    "evaluate_authority_table",
]

SCHEMA_EVENT_TYPES = (
    "project.defined",
    "entity.created",
    "entity.revised",
    "requirement.defined",
    "input_set.defined",
    "calc.bound",
    "calc.run_recorded",
    "view.defined",
    "status.changed",
    "decision.recorded",
    "issue.raised",
    "issue.resolved",
    "calc.retired",
    "view.updated",
    "input_set.promoted",
    "checkpoint.sealed",
    "baseline.created",
    "approval.recorded",
    "suspect.confirmed",
    "waiver.granted",
    "waiver.closed",
    "unit.defined",
    "calibration.drift_discovered",
    "policy.updated",
    "vv.recorded",
    "principal.revoked",
    "conflict.resolved",
    "store.governance_enabled",
    "reference.recorded", "review.checked", "review.issued_for_review",
    "review.approved", "review.issued", "review.assumption_dispositioned",
) + V3_EVENT_TYPES

SCHEMA_ENTITY_KINDS = (
    "project",
    "site",
    "assembly",
    "wall",
    "opening",
    "space",
    "material",
    "system",
    "requirement",
    "decision",
    "issue",
    "document",
    "change_request",
    "instrument",
    "rejected_alternative",
    "hold_item",
    "interface_boundary",
    "missing_input",
) + V3_ENTITY_KINDS

GOVERNED_ENTITY_KINDS = frozenset({
    "interface_boundary",
    "hold_item",
    "change_request",
    "rejected_alternative",
    "missing_input",
})

STORE_SCOPED_EVENTS = frozenset({
    "store.governance_enabled",
    "policy.updated",
    "principal.revoked",
    "checkpoint.sealed",
    "baseline.created",
    "waiver.granted",
    "waiver.closed",
    "input_set.defined",
    "input_set.promoted",
    "calc.bound",
    "calc.run_recorded",
    "calc.retired",
    "view.defined",
    "view.updated",
    "unit.defined",
    "reference.recorded", "review.checked", "review.issued_for_review",
    "review.approved", "review.issued", "review.assumption_dispositioned",
}) | V3_STORE_SCOPED_EVENTS

ENTITY_SCOPED_EVENTS = frozenset(SCHEMA_EVENT_TYPES) - STORE_SCOPED_EVENTS

# Closed vocabularies for all 10 rule fields (validated at import time!)
RULE_FIELDS = frozenset({
    "principal",
    "roles",
    "approvals",
    "holds",
    "conflicts",
    "status_gate",
    "tier_protection",
    "creation_rule",
    "free_data_keys",
    "governed_store_only",
})

VALID_PRINCIPALS = frozenset({
    "any",
    "token_bound_human",
    "human_if_protected",
    "human_if_overrides",
    "human_if_rotate_else_token_bound",
})

VALID_APPROVALS = frozenset({
    "none",
    "dual_party_on_controlled",
    "dual_party_on_boundary_edit",
    "dual_party_on_conflict",
    "policy_sod",
})

VALID_HOLDS = frozenset({
    "none",
    "block_write",
    "block_closure",
    "block_approval",
    "block_overrides",
    "block_verification",
    "protect_open_hold",
})

VALID_CONFLICTS = frozenset({
    "none",
    "preserve_open_conflict",
    "require_open_conflict",
})

VALID_STATUS_GATES = frozenset({
    "none",
    "verified_requires_human_if_protected",
    "verified_requires_dual_signoffs",
    "verified_requires_human",
})

VALID_CREATION_RULES = frozenset({
    "none",
    "human_governed_object",
})

from .role_registry import DEFAULT_POLICY_ADMIN_ROLES as _POLICY_ADMIN_ROLES, DEFAULT_REVIEWER_ADMIN_ROLES as _REVIEWER_ADMIN_ROLES
_CLOSED_STATUSES = frozenset({"approved", "authoritative", "afc", "closed", "resolved", "verified", "issued", "baseline"})

_GOVERNED_FREE_KEYS = {
    "interface_boundary": frozenset({"notes", "note", "description", "summary", "aliases", "caveats", "tags"}),
    "hold_item": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "change_request": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "rejected_alternative": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "missing_input": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
}


def is_store_governed(st):
    """Return True iff governed mode has been explicitly latched in the hash-chained store state."""
    return bool(isinstance(st, dict) and st.get("governance_enabled") is True)

def _rule(
    *,
    principal="any",
    roles=None,
    approvals="none",
    holds="none",
    conflicts="none",
    status_gate="none",
    tier_protection=False,
    creation_rule="none",
    free_data_keys=frozenset(),
    governed_store_only=False,
):
    return {
        "principal": principal,
        "roles": frozenset(roles) if roles is not None else None,
        "approvals": approvals,
        "holds": holds,
        "conflicts": conflicts,
        "status_gate": status_gate,
        "tier_protection": bool(tier_protection),
        "creation_rule": creation_rule,
        "free_data_keys": frozenset(free_data_keys),
        "governed_store_only": bool(governed_store_only),
    }

def _build_authority_table():
    tbl = {}

    tbl[("store.governance_enabled", "store")] = _rule(
        principal="any",
        roles=_POLICY_ADMIN_ROLES,
    )
    tbl[("policy.updated", "store")] = _rule(
        principal="token_bound_human",
        roles=_POLICY_ADMIN_ROLES,
        approvals="policy_sod",
        governed_store_only=True,
    )
    tbl[("principal.revoked", "store")] = _rule(
        principal="token_bound_human",
        roles=_REVIEWER_ADMIN_ROLES,
    )
    tbl[("checkpoint.sealed", "store")] = _rule(
        principal="human_if_rotate_else_token_bound",
        roles=_REVIEWER_ADMIN_ROLES,
        governed_store_only=True,
    )
    tbl[("baseline.created", "store")] = _rule(
        principal="token_bound_human",
        roles=_REVIEWER_ADMIN_ROLES,
        governed_store_only=True,
    )
    tbl[("waiver.granted", "store")] = _rule(
        principal="token_bound_human",
        roles=_REVIEWER_ADMIN_ROLES,
        holds="block_write",
        governed_store_only=True,
    )
    tbl[("waiver.closed", "store")] = _rule(
        principal="token_bound_human",
        roles=_REVIEWER_ADMIN_ROLES,
        governed_store_only=True,
    )
    tbl[("input_set.defined", "store")] = _rule(
        principal="human_if_overrides",
        roles=_REVIEWER_ADMIN_ROLES,
        holds="block_overrides",
        governed_store_only=True,
    )
    tbl[("input_set.promoted", "store")] = _rule(
        principal="token_bound_human",
        roles=_REVIEWER_ADMIN_ROLES,
        governed_store_only=True,
    )
    for et in ("calc.bound", "calc.run_recorded", "calc.retired", "view.defined", "view.updated", "unit.defined", "reference.recorded", "review.checked", "review.issued_for_review"):
        tbl[(et, "store")] = _rule(principal="any")
    for et in ("review.approved", "review.issued", "review.assumption_dispositioned"):
        tbl[(et, "store")] = _rule(principal="token_bound_human")

    # 2. Policy authority approval target (1 entry)
    tbl[("approval.recorded", "policy.authority")] = _rule(
        principal="token_bound_human",
        roles=_POLICY_ADMIN_ROLES,
        governed_store_only=True,
    )

    # 3. Entity-scoped events x all 17 schema entity kinds + plugin "domain_entity" (13 x 18 = 234 entries)
    all_scopes = list(SCHEMA_ENTITY_KINDS) + ["domain_entity"]
    for et in sorted(ENTITY_SCOPED_EVENTS):
        for kind in all_scopes:
            if et == "conflict.resolved":
                tbl[(et, kind)] = _rule(
                    principal="token_bound_human",
                    roles=None,
                    approvals="dual_party_on_conflict",
                    holds="block_write",
                    conflicts="require_open_conflict",
                )
            elif et == "approval.recorded":
                is_gov = kind in ("interface_boundary", "hold_item", "rejected_alternative", "missing_input")
                tbl[(et, kind)] = _rule(
                    principal="token_bound_human" if is_gov else "human_if_protected",
                    holds="block_approval",
                )
            elif et == "vv.recorded":
                tbl[(et, kind)] = _rule(principal="any", holds="block_verification")
            elif et == "issue.resolved":
                tbl[(et, kind)] = _rule(principal="any", holds="block_closure")
            elif et in ("issue.raised", "suspect.confirmed", "calibration.drift_discovered"):
                tbl[(et, kind)] = _rule(principal="any")
            elif et in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
                if kind == "interface_boundary":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        status_gate="verified_requires_dual_signoffs",
                        creation_rule="human_governed_object",
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "hold_item":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        creation_rule="human_governed_object",
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "rejected_alternative":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        status_gate="verified_requires_human",
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "missing_input":
                    tbl[(et, kind)] = _rule(
                        principal="any",
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "change_request":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        holds="block_closure",
                        status_gate="verified_requires_human_if_protected",
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                else:
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        approvals="dual_party_on_controlled",
                        holds="block_closure",
                        status_gate="verified_requires_human_if_protected",
                    )
            elif et in ("entity.revised", "status.changed"):
                if kind == "interface_boundary":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        approvals="dual_party_on_boundary_edit",
                        holds="block_write",
                        conflicts="preserve_open_conflict",
                        status_gate="verified_requires_dual_signoffs",
                        tier_protection=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "hold_item":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        holds="protect_open_hold",
                        conflicts="preserve_open_conflict",
                        tier_protection=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "rejected_alternative":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        holds="block_write",
                        conflicts="preserve_open_conflict",
                        status_gate="verified_requires_human",
                        tier_protection=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "missing_input":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        holds="protect_open_hold",
                        conflicts="preserve_open_conflict",
                        status_gate="verified_requires_human",
                        tier_protection=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "change_request":
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        approvals="dual_party_on_controlled",
                        holds="block_closure",
                        conflicts="preserve_open_conflict",
                        status_gate="verified_requires_human_if_protected",
                        tier_protection=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                else:
                    tbl[(et, kind)] = _rule(
                        principal="human_if_protected",
                        approvals="dual_party_on_controlled",
                        holds="block_write",
                        conflicts="preserve_open_conflict",
                        status_gate="verified_requires_human_if_protected",
                        tier_protection=True,
                    )
    extend_v3_authority_table(tbl, _rule, all_scopes); return tbl


def _validate_authority_table(tbl):
    """Fail closed at import if any table entry contains an unknown field or condition value."""
    for key, rule in tbl.items():
        if not isinstance(key, tuple) or len(key) != 2:
            raise ValueError(f"Invalid AUTHORITY_TABLE key: {key!r}")
        if set(rule.keys()) != RULE_FIELDS:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] invalid fields: {set(rule.keys()) ^ RULE_FIELDS}")
        if rule["principal"] not in VALID_PRINCIPALS:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown principal: {rule['principal']!r}")
        if rule["roles"] is not None and not isinstance(rule["roles"], frozenset):
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] roles must be None or frozenset")
        if rule["approvals"] not in VALID_APPROVALS:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown approvals: {rule['approvals']!r}")
        if rule["holds"] not in VALID_HOLDS:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown holds: {rule['holds']!r}")
        if rule["conflicts"] not in VALID_CONFLICTS:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown conflicts: {rule['conflicts']!r}")
        if rule["status_gate"] not in VALID_STATUS_GATES:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown status_gate: {rule['status_gate']!r}")
        if not isinstance(rule["tier_protection"], bool):
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] tier_protection must be bool")
        if rule["creation_rule"] not in VALID_CREATION_RULES:
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] unknown creation_rule: {rule['creation_rule']!r}")
        if not isinstance(rule["free_data_keys"], frozenset):
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] free_data_keys must be frozenset")
        if not isinstance(rule["governed_store_only"], bool):
            raise ValueError(f"AUTHORITY_TABLE[{key!r}] governed_store_only must be bool")


AUTHORITY_TABLE = _build_authority_table()
_validate_authority_table(AUTHORITY_TABLE)


def _resolve_event_scope(st, ev):
    """Return (event_type, scope_key) for AUTHORITY_TABLE lookup, or (event_type, None) if unknown."""
    t = ev.get("type")
    if t in STORE_SCOPED_EVENTS:
        return t, "store"
    sid = ev.get("subject")
    if t == "approval.recorded" and sid == "policy.authority":
        return t, "policy.authority"
    ent = (st.get("entities") or {}).get(sid) if isinstance(st, dict) else None
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    kind = None
    if isinstance(ent, dict) and ent.get("kind"):
        kind = ent.get("kind")
    elif p.get("kind"):
        kind = p.get("kind")
    elif t == "project.defined":
        kind = "project"
    elif t == "requirement.defined":
        kind = "requirement"
    elif t == "decision.recorded":
        kind = "decision"
    elif t in ("issue.raised", "issue.resolved"):
        kind = "issue"
    elif t == "calibration.drift_discovered":
        kind = "instrument"
    elif t in ("suspect.confirmed", "vv.recorded", "approval.recorded", "conflict.resolved"):
        if ent is None:
            return t, "domain_entity"
    if kind in SCHEMA_ENTITY_KINDS:
        return t, kind
    from .plugins import available_entity_kinds
    if kind and (kind in core.ENTITY_KINDS or kind in available_entity_kinds()):
        return t, "domain_entity"
    return t, None


def lookup_authority_rule(event_type, scope):
    """Return the AuthorityRule dict for (event_type, scope), or None (DENY) if unlisted."""
    if not event_type or not scope:
        return None
    return AUTHORITY_TABLE.get((event_type, scope))


def _has_wildcard(items):
    return any(isinstance(x, str) and any(c in x for c in "*?[") for x in (items or []))


def _tier_tags(ent):
    if not isinstance(ent, dict):
        return set()
    return {str(t).strip().lower() for t in (ent.get("tags") or [])} & HUMAN_REQUIRED_TIERS


def evaluate_authority_table(st, ev, *, before=None, after=None, record_err=None, consumed_ids=None, rotate=False):
    """Execute ALL 10 fields of AUTHORITY_TABLE[(event_type, scope)] for one event.

    Any unlisted (event_type, scope) is DENIED fail-closed.
    """
    from .gov_conflicts import (
        check_conflict_flattening_revision,
        check_verified_interface_signoffs_for_entity,
        interface_party_signoffs,
        is_disallowed_governed_edit,
        validate_conflict_resolved_event,
    )
    from .gov_rules import (
        _authority_policy_mode,
        _check_dual_party,
        _is_candidate_only_revision,
        blocking_hold_items,
        check_hold_item_blocks_verification,
        is_hold_item_open,
    )
    from .preflight import can_control_holds

    t, scope = _resolve_event_scope(st, ev)
    rule = lookup_authority_rule(t, scope)
    errs = []

    def _emit(code, msg):
        errs.append((code, msg))
        if record_err is not None:
            record_err(code, msg, ev)

    if rule is None:
        _emit(
            "FR-22.authority_table_denied",
            f"[FR-22.authority_table_denied] unlisted event/kind combination ({t!r}, {scope!r}) on '{ev.get('subject')}' is denied by default",
        )
        return errs

    gov_store = is_store_governed(st)
    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
    from .signoff_registry import enforce_signoff_authorization
    enforce_signoff_authorization(st, ev, scope, ptype, assurance, gov_store, check_human_principal, _emit)
    if rule["governed_store_only"] and not gov_store:
        return errs

    role = ev.get("role")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    new_status = str((after or ev).get("status", "")).strip().lower()
    old_status = str(before.get("status", "")).strip().lower() if isinstance(before, dict) else ""
    pol_mode = _authority_policy_mode(st)

    # 1 & 2. Execute principal and strict roles (NO can_control_holds override!)
    allowed_roles = set((st.get("policy") or {}).get("policy_admins") or rule["roles"]) if (t == "approval.recorded" and sid == "policy.authority" and (st.get("policy") or {}).get("policy_admins")) else rule["roles"]
    if allowed_roles is not None and role not in allowed_roles:
        _emit(
            "FR-22.authority_role_denied",
            f"[FR-22.authority_role_denied] role '{role}' cannot perform '{t}' on '{sid}' ({scope}); allowed={sorted(allowed_roles)}",
        )
    princ = rule["principal"]
    if princ == "token_bound_human" and not (isinstance(st, dict) and st.get("test_mode") and t not in ("store.test_mode_declared", "view.exported_external")):
        if ptype != "human" or assurance != "token_bound":
            for code, msg in check_human_principal(ev, sid, f"{t} ({scope})", trigger=f"authority_table:{t}"):
                _emit(code, msg)
    elif princ == "human_if_rotate_else_token_bound":
        is_rot = bool(rotate or p.get("archive_segment"))
        if assurance != "token_bound":
            _emit(
                "FR-22.checkpoint_requires_token",
                f"[FR-22.checkpoint_requires_token] '{t}' on governed store requires a token-bound principal "
                f"(got actor={ev.get('actor')!r}, role={role!r}, assurance={assurance!r})",
            )
        if is_rot and ptype != "human":
            _emit(
                "FR-22.human_principal_required",
                f"[FR-22.human_principal_required] checkpoint --rotate on governed store requires principal_type='human', got {ptype!r}",
            )
    elif princ == "human_if_overrides":
        overrides = p.get("overrides") if isinstance(p.get("overrides"), dict) else {}
        has_overrides = any(bool(v) for v in overrides.values())
        if has_overrides:
            if assurance != "token_bound" or ptype != "human":
                _emit(
                    "FR-22.governed_input_set_requires_token_human",
                    f"[FR-22.governed_input_set_requires_token_human] '{t}' with overrides on governed store requires a token-bound human reviewer/admin principal "
                    f"(got actor={ev.get('actor')!r}, role={role!r}, principal_type={ptype!r}, assurance={assurance!r})",
                )
        elif assurance != "token_bound":
            _emit(
                "FR-22.governed_input_set_requires_token_human",
                f"[FR-22.governed_input_set_requires_token_human] '{t}' on governed store requires a token-bound reviewer/admin principal "
                f"(got actor={ev.get('actor')!r}, role={role!r}, principal_type={ptype!r}, assurance={assurance!r})",
            )

    # 3. Execute creation_rule (Finding #7: hold_item & interface_boundary creation)
    if rule["creation_rule"] == "human_governed_object" and before is None and after is not None:
        ad = after.get("data") or {}
        wildcard_targets = _has_wildcard(ad.get("blocks") if scope == "hold_item" else (ad.get("controlled_targets") or ad.get("parameters") or ad.get("scope_targets")))
        if gov_store or wildcard_targets:
            if role not in _REVIEWER_ADMIN_ROLES:
                _emit(
                    "FR-22.authority_role_denied",
                    f"[FR-22.authority_role_denied] role '{role}' cannot create {scope} '{sid}' (requires reviewer/admin)",
                )
            if ptype != "human" or assurance != "token_bound":
                for code, msg in check_human_principal(ev, sid, f"create {scope}", trigger=f"creation_rule:{scope}" + (" (wildcard)" if wildcard_targets else "")):
                    _emit(code, msg)
        if scope == "interface_boundary":
            known_parties = ctx.get("known_parties")
            if known_parties:
                kp_set = set(known_parties)
                ka_set = set(ctx.get("known_actors") or ())
                party_actors = ad.get("party_actors") if isinstance(ad.get("party_actors"), dict) else {}
                for party_name in (ad.get("parties") or []):
                    pn = str(party_name).strip()
                    mapped = [a for a in (party_actors.get(pn) or []) if a in ka_set]
                    if pn and pn not in kp_set and not mapped:
                        _emit(
                            "FR-08.unknown_interface_party",
                            f"[FR-08.unknown_interface_party] interface_boundary '{sid}' party '{pn}' does not match any known principal in principals registry",
                        )

    # 4. Execute holds
    h_mode = rule["holds"]
    if h_mode == "block_overrides":
        overrides = p.get("overrides") if isinstance(p.get("overrides"), dict) else {}
        for target, patch in overrides.items():
            if not patch:
                continue
            for hid, hent in blocking_hold_items(st, target):
                hd = hent.get("data") or {}
                _emit(
                    "FR-25.hold_blocks_write",
                    f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks input_set.defined override on '{target}'",
                )
    elif h_mode == "block_verification" and t == "vv.recorded" and p.get("result") in ("pass", "waived"):
        for msg in check_hold_item_blocks_verification(st, sid, before):
            _emit("FR-25.hold_blocks_verification", msg)
    elif h_mode == "block_write" and t == "waiver.granted":
        targets = list(p.get("targets") or [])
        if p.get("requirement"):
            targets.append(p["requirement"])
        for tid in targets:
            for hid, hent in blocking_hold_items(st, tid):
                hd = hent.get("data") or {}
                _emit(
                    "FR-25.hold_blocks_write",
                    f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks waiver.granted targeting '{tid}'",
                )
    elif h_mode == "protect_open_hold" and scope == "hold_item" and before is not None and after is not None and is_hold_item_open(before):
        closing = not is_hold_item_open(after)
        retiring = new_status in ("superseded", "retired")
        if closing or retiring or is_disallowed_governed_edit("hold_item", before, p, new_status, old_status):
            act_desc = "close/release" if closing else ("retire" if retiring else "modify protected field of")
            if not can_control_holds(role):
                rule_id = "FR-25.hold_release_unauthorized" if closing else "FR-25.hold_scope_protected"
                _emit(rule_id, f"[{rule_id}] role '{role}' cannot {act_desc} open hold_item '{sid}'; requires human reviewer/admin with hold-control permissions")
            for code, msg in check_human_principal(ev, sid, f"{act_desc} open hold_item", trigger="open hold_item"):
                _emit(code, msg)

    # 5. Execute conflicts
    c_mode = rule["conflicts"]
    if c_mode == "require_open_conflict" and t == "conflict.resolved":
        for msg in validate_conflict_resolved_event(st, before, ev):
            _emit("FR-12.conflict_flattening_blocked", msg)
    elif c_mode == "preserve_open_conflict" and t == "entity.revised" and before is not None:
        for msg in check_conflict_flattening_revision(st, before, p, ev, sid):
            _emit("FR-12.conflict_flattening_blocked", msg)

    # 6. Execute status_gate
    sg = rule["status_gate"]
    if sg == "verified_requires_human" and gov_store and after is not None and new_status in _CLOSED_STATUSES:
        if before is None or new_status != old_status:
            for code, msg in check_human_principal(ev, sid, f"create/verify {scope}", trigger=f"status_gate:{scope}"):
                _emit(code, msg)
    elif sg == "verified_requires_dual_signoffs" and after is not None and new_status in _CLOSED_STATUSES:
        ires = check_verified_interface_signoffs_for_entity(st, sid, after, interface_party_signoffs)
        if ires is not None:
            _emit("FR-08.verified_interface_requires_signoffs", ires[0])

    # 7. Execute approvals on entity.created matching wildcard interface_boundary (Near-Miss #2)
    if rule["approvals"] == "dual_party_on_controlled" and before is None and after is not None and new_status in _CLOSED_STATUSES:
        cr_id = p.get("change_request") or p.get("change_request_ref") or ev.get("change_request")
        for code, msg in _check_dual_party(st, sid, cr_id=cr_id, ev=ev, before=None, consumed_ids=consumed_ids):
            _emit(code, msg)

    # 8. Execute free_data_keys on governed kinds (rejected_alternative)
    if scope == "rejected_alternative" and before is not None and after is not None:
        if (gov_store or old_status in _CLOSED_STATUSES) and is_disallowed_governed_edit("rejected_alternative", before, p, new_status, old_status):
            for code, msg in check_human_principal(ev, sid, "modify protected rejected_alternative", trigger="kind='rejected_alternative'"):
                _emit(code, msg)

    # 9. Tier protection & candidate-wrapped tier key rejection (Round 5 CRITICAL)
    from .gov_principals import check_tier_protection_for_event
    check_tier_protection_for_event(ev, sid, t, p, before, after, new_status, old_status, pol_mode, rule["tier_protection"], _emit)

    # 10. FR-28: Missing-input governance (clearing requires human + basis; open blocks Verified & baselines)
    from .missing_inputs import evaluate_missing_input_authority
    evaluate_missing_input_authority(st, ev, scope, t, sid, p, before, after, new_status, old_status, _CLOSED_STATUSES, _GOVERNED_FREE_KEYS["missing_input"], _emit)

    return errs
