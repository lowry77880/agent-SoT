"""Single declarative authority table for agent-SoT (deny-by-default).

Every (event_type, kind_or_scope) combination is declared as data in AUTHORITY_TABLE.
The commit gate evaluates every incoming event against this table before any write
reaches events/events.jsonl. Any unlisted event type or unregistered entity kind is
DENIED fail-closed ([FR-22.authority_table_denied]).
"""
from . import core
from .gov_principals import check_human_principal, ent_human_trigger, ent_requires_human, get_principal_context
from .preflight import can_control_holds

__all__ = [
    "SCHEMA_EVENT_TYPES",
    "SCHEMA_ENTITY_KINDS",
    "GOVERNED_ENTITY_KINDS",
    "STORE_SCOPED_EVENTS",
    "ENTITY_SCOPED_EVENTS",
    "AUTHORITY_TABLE",
    "lookup_authority_rule",
    "evaluate_authority_table",
]

# Complete set of event types from schemas/event.schema.json (27)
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
)

# Complete set of entity kinds from schemas/entity.schema.json (17)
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
)

GOVERNED_ENTITY_KINDS = frozenset({
    "interface_boundary",
    "hold_item",
    "change_request",
    "rejected_alternative",
})

STORE_SCOPED_EVENTS = frozenset({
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
})

ENTITY_SCOPED_EVENTS = frozenset(SCHEMA_EVENT_TYPES) - STORE_SCOPED_EVENTS

_DEFAULT_FREE_META = frozenset({"maturity_level", "completed_gates", "aliases", "page_coverage"})
_GOVERNED_FREE_KEYS = {
    "interface_boundary": frozenset({"notes", "note", "description", "summary", "aliases", "caveats", "tags"}),
    "hold_item": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "change_request": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "rejected_alternative": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
}


def _rule(
    *,
    principal="any",
    roles=None,
    dual_party=False,
    require_cr=False,
    check_holds=False,
    check_conflicts=False,
    check_verified_safety=False,
    protect_tier_downgrade=False,
    free_data_keys=frozenset(),
    governed_store_only=False,
    require_authentic_approvals=False,
):
    return {
        "principal": principal,
        "roles": frozenset(roles) if roles is not None else None,
        "dual_party": dual_party,
        "require_cr": require_cr,
        "check_holds": check_holds,
        "check_conflicts": check_conflicts,
        "check_verified_safety": check_verified_safety,
        "protect_tier_downgrade": protect_tier_downgrade,
        "free_data_keys": frozenset(free_data_keys),
        "governed_store_only": governed_store_only,
        "require_authentic_approvals": require_authentic_approvals,
    }


def _build_authority_table():
    tbl = {}

    # 1. Store-scoped events (14 entries)
    tbl[("policy.updated", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "owner", "architect", "governance", "lead"),
        governed_store_only=True,
        require_authentic_approvals=True,
    )
    tbl[("principal.revoked", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "reviewer"),
    )
    tbl[("checkpoint.sealed", "store")] = _rule(
        principal="token_bound_reviewer_human_on_rotate",
        roles=("admin", "reviewer"),
        governed_store_only=True,
    )
    tbl[("baseline.created", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "reviewer"),
        governed_store_only=True,
    )
    tbl[("waiver.granted", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "reviewer"),
        check_holds=True,
        governed_store_only=True,
    )
    tbl[("waiver.closed", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "reviewer"),
        governed_store_only=True,
    )
    tbl[("input_set.defined", "store")] = _rule(
        principal="token_bound_human_on_overrides",
        roles=("admin", "reviewer"),
        check_holds=True,
        governed_store_only=True,
    )
    tbl[("input_set.promoted", "store")] = _rule(
        principal="token_bound_human",
        roles=("admin", "reviewer"),
        governed_store_only=True,
    )
    for et in ("calc.bound", "calc.run_recorded", "calc.retired", "view.defined", "view.updated", "unit.defined"):
        tbl[(et, "store")] = _rule(principal="any")

    # 2. Policy authority approval target (1 entry)
    tbl[("approval.recorded", "policy.authority")] = _rule(
        principal="token_bound_human",
        roles=("admin", "owner", "architect", "governance", "lead"),
        governed_store_only=True,
    )

    # 3. Entity-scoped events x all 17 schema entity kinds + plugin "domain_entity" (13 x 18 = 234 entries)
    all_scopes = list(SCHEMA_ENTITY_KINDS) + ["domain_entity"]
    for et in sorted(ENTITY_SCOPED_EVENTS):
        for kind in all_scopes:
            if et == "conflict.resolved":
                tbl[(et, kind)] = _rule(
                    principal="token_bound_human",
                    roles=("admin", "reviewer"),
                    dual_party=True,
                    check_holds=True,
                    check_conflicts=True,
                    require_authentic_approvals=True,
                )
            elif et == "approval.recorded":
                is_gov_kind = kind in ("interface_boundary", "hold_item", "rejected_alternative")
                tbl[(et, kind)] = _rule(
                    principal="token_bound_human" if is_gov_kind else "token_bound_human_on_protected",
                    check_holds=True,
                )
            elif et == "vv.recorded":
                tbl[(et, kind)] = _rule(principal="any", check_holds=True)
            elif et == "issue.resolved":
                tbl[(et, kind)] = _rule(principal="any", check_holds=True)
            elif et in ("issue.raised", "suspect.confirmed", "calibration.drift_discovered"):
                tbl[(et, kind)] = _rule(principal="any")
            elif et in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
                if kind == "interface_boundary":
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        dual_party=True,
                        check_holds=True,
                        check_verified_safety=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind in ("hold_item", "change_request", "rejected_alternative"):
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        check_holds=True,
                        check_verified_safety=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                else:
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        check_holds=True,
                        check_verified_safety=True,
                        free_data_keys=_DEFAULT_FREE_META,
                    )
            elif et in ("entity.revised", "status.changed"):
                if kind == "interface_boundary":
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        dual_party=True,
                        check_holds=True,
                        check_conflicts=True,
                        check_verified_safety=True,
                        protect_tier_downgrade=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                        require_authentic_approvals=True,
                    )
                elif kind == "hold_item":
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        roles=("admin", "reviewer"),
                        check_conflicts=True,
                        protect_tier_downgrade=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                    )
                elif kind == "rejected_alternative":
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        check_holds=True,
                        check_conflicts=True,
                        check_verified_safety=True,
                        protect_tier_downgrade=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                        governed_store_only=True,
                    )
                elif kind == "change_request":
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        dual_party=True,
                        check_holds=True,
                        check_conflicts=True,
                        check_verified_safety=True,
                        protect_tier_downgrade=True,
                        free_data_keys=_GOVERNED_FREE_KEYS[kind],
                        require_authentic_approvals=True,
                    )
                else:
                    tbl[(et, kind)] = _rule(
                        principal="token_bound_human_on_protected",
                        dual_party=True,
                        check_holds=True,
                        check_conflicts=True,
                        check_verified_safety=True,
                        protect_tier_downgrade=True,
                        free_data_keys=_DEFAULT_FREE_META,
                        require_authentic_approvals=True,
                    )
    return tbl


AUTHORITY_TABLE = _build_authority_table()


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
        # Unknown/missing entity: if subject doesn't exist, let downstream existence check report it,
        # or map to domain_entity only if entity-scoped event has no kind yet.
        if ent is None:
            return t, "domain_entity"
    if kind in SCHEMA_ENTITY_KINDS:
        return t, kind
    # Custom domain-plugin or manifest-declared kinds registered via available_entity_kinds() map to "domain_entity"
    from .plugins import available_entity_kinds
    if kind and (kind in core.ENTITY_KINDS or kind in available_entity_kinds()):
        return t, "domain_entity"
    return t, None


def lookup_authority_rule(event_type, scope):
    """Return the AuthorityRule dict for (event_type, scope), or None (DENY) if unlisted."""
    if not event_type or not scope:
        return None
    return AUTHORITY_TABLE.get((event_type, scope))


def evaluate_authority_table(st, ev, *, before=None, after=None, record_err=None):
    """Evaluate one event against AUTHORITY_TABLE. Unlisted (event_type, kind) is DENIED fail-closed."""
    from .gov_conflicts import store_has_governance
    from .gov_rules import blocking_hold_items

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

    gov_store = store_has_governance(st)
    if rule["governed_store_only"] and not gov_store:
        return errs

    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
    role = ev.get("role")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    # Store-scoped and policy.authority rules enforced directly from table data
    if scope in ("store", "policy.authority") and rule["principal"] == "token_bound_human":
        allowed_roles = rule["roles"]
        role_ok = (allowed_roles is None) or (role in allowed_roles) or can_control_holds(role)
        if not role_ok:
            _emit(
                "FR-22.authority_role_denied",
                f"[FR-22.authority_role_denied] role '{role}' cannot perform '{t}' on '{sid}'; allowed={sorted(allowed_roles)}",
            )
        if ptype != "human" or assurance != "token_bound":
            for code, msg in check_human_principal(ev, sid, f"{t} ({scope})", trigger=f"authority_table:{t}"):
                _emit(code, msg)

    # Waiver targets must also respect open first-class holds
    if t == "waiver.granted" and rule["check_holds"]:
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

    # Tier-downgrade / safety-tier stripping protection on ANY entity revision (even Preliminary!)
    if rule["protect_tier_downgrade"] and t == "entity.revised" and before is not None and after is not None:
        if ent_requires_human(before) and not ent_requires_human(after):
            trig = ent_human_trigger(before) or "governance_tier"
            for code, msg in check_human_principal(ev, sid, "strip/downgrade governance tier", trigger=trig):
                _emit(code, msg)
        elif ent_requires_human(before):
            b_data, a_data = before.get("data") or {}, after.get("data") or {}
            for tier_key in ("governance_tier", "safety_tier", "safety_class"):
                if b_data.get(tier_key) != a_data.get(tier_key):
                    trig = ent_human_trigger(before) or f"data.{tier_key}"
                    for code, msg in check_human_principal(ev, sid, f"modify {tier_key}", trigger=trig):
                        _emit(code, msg)

    return errs
