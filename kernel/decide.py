"""Clean-room governance kernel for agent-SoT (stdlib only).

Single pure entry point:
    decide(state, event, principal) -> Decision(allow: bool, reasons: list[str])

All rules are declarative data in RULES with a closed vocabulary validated at
import time. Identity fields inside events are ignored; only `principal` counts.
"""
from __future__ import annotations

import fnmatch
import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

# ---------------------------------------------------------------- closed vocab
EVENT_TYPES = frozenset({
    "project.defined", "entity.created", "entity.revised", "requirement.defined",
    "input_set.defined", "calc.bound", "calc.run_recorded", "view.defined",
    "status.changed", "decision.recorded", "issue.raised", "issue.resolved",
    "calc.retired", "view.updated", "input_set.promoted", "checkpoint.sealed",
    "baseline.created", "approval.recorded", "suspect.confirmed", "waiver.granted",
    "waiver.closed", "unit.defined", "calibration.drift_discovered", "policy.updated",
    "vv.recorded", "principal.revoked", "conflict.resolved",
    "store.governance_enabled", "reference.recorded",
})
DOMAIN_ENTITY_KINDS = frozenset({
    "project", "site", "assembly", "wall", "opening", "space", "material",
    "system", "requirement", "decision", "issue", "document", "instrument",
})
SPECIAL_ENTITY_KINDS = frozenset({
    "hold_item", "interface_boundary", "change_request",
    "rejected_alternative", "missing_input",
})
ENTITY_KINDS = DOMAIN_ENTITY_KINDS | SPECIAL_ENTITY_KINDS
VALID_SCOPES = frozenset({"domain", "policy", "store"}) | SPECIAL_ENTITY_KINDS
VALID_ROLES = frozenset({"admin", "reviewer", "contributor", "observer", "system"})
VALID_STATUSES = frozenset({"Preliminary", "Calculated", "Verified"})

VALID_PRINCIPAL = frozenset({
    "token_bound", "token_bound_human", "human_if_protected",
    "human_if_rotate", "human_if_overrides", "human_if_governed_or_wildcard",
})
VALID_HOLDS = frozenset({"none", "block_target", "block_overrides", "block_targets_list", "protect_hold"})
VALID_DUAL_PARTY = frozenset({"none", "on_controlled", "on_boundary_edit", "on_verified_interface"})
VALID_CONFLICTS = frozenset({"none", "preserve_open", "require_open", "block_verified"})
VALID_MISSING_INPUTS = frozenset({"none", "block_verified", "block_baseline"})
VALID_TIER_GUARD = frozenset({"none", "protect"})
VALID_POLICY_SOD = frozenset({"none", "enforce"})
VALID_APPROVAL_GUARD = frozenset({"none", "validate_target"})
VALID_CREATION_GUARD = frozenset({"none", "validate_interface", "validate_cr"})

TIER_DATA_KEYS = frozenset({
    "governance_tier", "approval_tier", "criticality",
    "safety_critical", "commercial_commitment", "safety_tier", "safety_class",
})
HUMAN_REQUIRED_TIERS = frozenset({
    "safety_critical", "regulatory", "commercial_binding", "tier_1", "critical", "safety",
})
BOUNDARY_PROTECTED_KEYS = frozenset({
    "parties", "party_actors", "party_roles", "controlled_targets", "scope_targets", "parameters",
})
CANDIDATE_ALLOWED_KEYS = frozenset({"posture", "value", "rationale", "source", "evidence", "author"})
REQUIRED_RULE_KEYS = frozenset({
    "principal", "roles", "holds", "dual_party", "conflicts",
    "missing_inputs", "tier_guard", "policy_sod", "approval_guard", "creation_guard",
})


@dataclass(frozen=True)
class Principal:
    actor: str
    role: str
    principal_type: str  # "human" | "agent"
    assurance: str       # "token_bound" | "self_asserted"
    party: str | None = None


@dataclass(frozen=True)
class Decision:
    allow: bool
    reasons: list[str]


def _r(
    principal: str = "token_bound",
    roles: tuple[str, ...] | str = ("admin", "reviewer", "contributor"),
    holds: str = "none",
    dual_party: str = "none",
    conflicts: str = "none",
    missing_inputs: str = "none",
    tier_guard: str = "none",
    policy_sod: str = "none",
    approval_guard: str = "none",
    creation_guard: str = "none",
) -> dict[str, Any]:
    return {
        "principal": principal, "roles": roles, "holds": holds, "dual_party": dual_party,
        "conflicts": conflicts, "missing_inputs": missing_inputs, "tier_guard": tier_guard,
        "policy_sod": policy_sod, "approval_guard": approval_guard, "creation_guard": creation_guard,
    }


HR = ("admin", "reviewer")
ARC = ("admin", "reviewer", "contributor")

# ---------------------------------------------------------------- rule table
RULES: dict[tuple[str, str], dict[str, Any]] = {
    ("project.defined", "domain"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("requirement.defined", "domain"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("decision.recorded", "domain"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("entity.created", "domain"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("entity.revised", "domain"): _r("human_if_protected", ARC, "block_target", "on_controlled", "preserve_open", "block_verified", "protect"),
    ("status.changed", "domain"): _r("human_if_protected", HR, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("conflict.resolved", "domain"): _r("token_bound_human", HR, "block_target", "on_controlled", "require_open", "block_verified", "protect"),
    ("approval.recorded", "domain"): _r("human_if_protected", HR, "block_target", "none", "none", "none", "protect", "none", "validate_target"),

    ("entity.created", "hold_item"): _r("human_if_governed_or_wildcard", HR, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("entity.revised", "hold_item"): _r("token_bound_human", HR, "protect_hold", "on_controlled", "preserve_open", "block_verified", "protect"),
    ("status.changed", "hold_item"): _r("token_bound_human", HR, "protect_hold", "on_controlled", "block_verified", "block_verified", "protect"),
    ("approval.recorded", "hold_item"): _r("token_bound_human", HR, "none", "none", "none", "none", "none", "none", "validate_target"),

    ("entity.created", "interface_boundary"): _r("human_if_governed_or_wildcard", HR, "none", "on_verified_interface", "block_verified", "block_verified", "protect", "none", "none", "validate_interface"),
    ("entity.revised", "interface_boundary"): _r("token_bound_human", HR, "block_target", "on_boundary_edit", "preserve_open", "block_verified", "protect"),
    ("status.changed", "interface_boundary"): _r("token_bound_human", HR, "block_target", "on_verified_interface", "block_verified", "block_verified", "protect"),
    ("approval.recorded", "interface_boundary"): _r("token_bound_human", HR, "block_target", "none", "none", "none", "none", "none", "validate_target"),

    ("entity.created", "change_request"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect", "none", "none", "validate_cr"),
    ("entity.revised", "change_request"): _r("token_bound_human", HR, "block_target", "on_controlled", "preserve_open", "block_verified", "protect"),
    ("status.changed", "change_request"): _r("token_bound_human", HR, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("approval.recorded", "change_request"): _r("token_bound_human", HR, "block_target", "none", "none", "none", "none", "none", "validate_target"),

    ("entity.created", "rejected_alternative"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("entity.revised", "rejected_alternative"): _r("token_bound_human", HR, "block_target", "on_controlled", "preserve_open", "block_verified", "protect"),
    ("status.changed", "rejected_alternative"): _r("token_bound_human", HR, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("approval.recorded", "rejected_alternative"): _r("token_bound_human", HR, "block_target", "none", "none", "none", "none", "none", "validate_target"),

    ("entity.created", "missing_input"): _r("human_if_protected", ARC, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("entity.revised", "missing_input"): _r("token_bound_human", HR, "block_target", "on_controlled", "preserve_open", "block_verified", "protect"),
    ("status.changed", "missing_input"): _r("token_bound_human", HR, "block_target", "on_controlled", "block_verified", "block_verified", "protect"),
    ("approval.recorded", "missing_input"): _r("token_bound_human", HR, "block_target", "none", "none", "none", "none", "none", "validate_target"),

    ("policy.updated", "policy"): _r("token_bound_human", "policy_admins", "none", "none", "none", "none", "none", "enforce"),
    ("approval.recorded", "policy"): _r("token_bound_human", "policy_admins", "none", "none", "none", "none", "none", "none", "validate_target"),

    ("store.governance_enabled", "store"): _r("token_bound_human", ("admin",)),
    ("principal.revoked", "store"): _r("token_bound_human", ("admin",)),
    ("checkpoint.sealed", "store"): _r("human_if_rotate", HR),
    ("baseline.created", "store"): _r("token_bound_human", HR, "none", "none", "none", "block_baseline"),
    ("input_set.defined", "store"): _r("human_if_overrides", ARC, "block_overrides", "none", "none", "none", "protect"),
    ("input_set.promoted", "store"): _r("token_bound_human", HR),
    ("waiver.granted", "store"): _r("token_bound_human", HR, "block_targets_list"),
    ("waiver.closed", "store"): _r("token_bound_human", HR),
    ("issue.raised", "store"): _r("token_bound", ARC),
    ("issue.resolved", "store"): _r("token_bound", HR, "block_target"),
    ("calc.bound", "store"): _r("token_bound", ARC),
    ("calc.run_recorded", "store"): _r("token_bound", ARC),
    ("calc.retired", "store"): _r("token_bound", HR),
    ("view.defined", "store"): _r("token_bound", ARC),
    ("view.updated", "store"): _r("token_bound", ARC),
    ("suspect.confirmed", "store"): _r("token_bound", HR),
    ("unit.defined", "store"): _r("token_bound", ARC),
    ("calibration.drift_discovered", "store"): _r("token_bound", ARC),
    ("vv.recorded", "store"): _r("token_bound", ARC),
    ("reference.recorded", "store"): _r("token_bound", ARC),
}


def _validate_rules() -> None:
    """Fail closed at import time if any rule key or value is outside closed vocab."""
    vocabs = (
        ("principal", VALID_PRINCIPAL), ("holds", VALID_HOLDS), ("dual_party", VALID_DUAL_PARTY),
        ("conflicts", VALID_CONFLICTS), ("missing_inputs", VALID_MISSING_INPUTS),
        ("tier_guard", VALID_TIER_GUARD), ("policy_sod", VALID_POLICY_SOD),
        ("approval_guard", VALID_APPROVAL_GUARD), ("creation_guard", VALID_CREATION_GUARD),
    )
    for key, rule in RULES.items():
        if not (isinstance(key, tuple) and len(key) == 2 and key[0] in EVENT_TYPES and key[1] in VALID_SCOPES):
            raise ValueError(f"invalid rule key: {key!r}")
        if set(rule.keys()) != REQUIRED_RULE_KEYS:
            raise ValueError(f"invalid rule keys for {key!r}")
        roles = rule["roles"]
        if roles != "policy_admins" and not (isinstance(roles, tuple) and roles and all(r in VALID_ROLES for r in roles)):
            raise ValueError(f"invalid roles {roles!r} in {key!r}")
        for field, vocab in vocabs:
            if rule[field] not in vocab:
                raise ValueError(f"unknown {field}={rule[field]!r} in {key!r}")


_validate_rules()

# ---------------------------------------------------------------- pure helpers
def canonical_payload_hash(event: Mapping[str, Any]) -> str:
    """SHA-256 hash binding an approval to event type, subject, status, and mutation payload."""
    p = dict(event.get("payload") or {})
    for k in ("change_request", "change_request_ref", "approval_ref"):
        p.pop(k, None)
    body = {"type": event.get("type"), "subject": event.get("subject"), "status": event.get("status"), "payload": p}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def _norm_principal(principal: Principal | Mapping[str, Any] | None) -> Principal | None:
    if principal is None or isinstance(principal, Principal):
        return principal
    return Principal(
        actor=str(principal.get("actor") or ""), role=str(principal.get("role") or ""),
        principal_type=str(principal.get("principal_type") or ""),
        assurance=str(principal.get("assurance") or principal.get("actor_assurance") or "self_asserted"),
        party=principal.get("party"),
    )


def _is_token_human(p: Principal | None) -> bool:
    return bool(p and p.assurance == "token_bound" and p.principal_type == "human")


def _unwrap(val: Any) -> Any:
    return val["governing_value"] if (isinstance(val, dict) and "governing_value" in val and "candidates" in val) else val


def _is_cand_envelope(val: Any) -> bool:
    return isinstance(val, dict) and val.get("posture") == "candidate" and "value" in val and set(val.keys()).issubset(CANDIDATE_ALLOWED_KEYS)


def _is_pure_candidate_revision(before: Mapping[str, Any] | None, event: Mapping[str, Any]) -> bool:
    if event.get("type") != "entity.revised" or before is None or before.get("kind") in SPECIAL_ENTITY_KINDS:
        return False
    p = event.get("payload") or {}
    if any(k in p and p[k] is not None for k in ("title", "tags", "refs", "field_provenance")):
        return False
    if event.get("status") is not None and event.get("status") != before.get("status"):
        return False
    data = p.get("data")
    return isinstance(data, dict) and bool(data) and all((k not in TIER_DATA_KEYS) and _is_cand_envelope(v) for k, v in data.items())


def _is_tier_protected_data(data: Mapping[str, Any] | None, tags: Sequence[str] | None) -> bool:
    if isinstance(data, Mapping):
        for k in TIER_DATA_KEYS:
            if k in data:
                u = _unwrap(data[k])
                if (k in ("safety_critical", "commercial_commitment") and u is True) or (isinstance(u, str) and u.strip().lower() in HUMAN_REQUIRED_TIERS):
                    return True
    return any(isinstance(t, str) and t.strip().lower() in HUMAN_REQUIRED_TIERS for t in (tags or ()))


def _ent_tier_protected(ent: Mapping[str, Any] | None) -> bool:
    return bool(ent and _is_tier_protected_data(ent.get("data"), ent.get("tags")))


def _matches_any(target: str, patterns: Sequence[str]) -> bool:
    return any(isinstance(pat, str) and pat and (pat == target or fnmatch.fnmatchcase(target, pat)) for pat in patterns)


def _open_holds_for(state: Mapping[str, Any], target: str) -> list[str]:
    return [
        eid for eid, ent in (state.get("entities") or {}).items()
        if eid != target and ent.get("kind") == "hold_item"
        and str((ent.get("data") or {}).get("hold_status", "open")).strip().lower() not in ("closed", "released")
        and _matches_any(target, (ent.get("data") or {}).get("blocks") or [])
    ]


def _open_missing_inputs_for(state: Mapping[str, Any], target: str) -> list[str]:
    hits = []
    for eid, ent in (state.get("entities") or {}).items():
        if ent.get("kind") != "missing_input":
            continue
        d = ent.get("data") or {}
        if str(d.get("missing_status", "open")).strip().lower() in ("resolved", "closed"):
            continue
        scope = d.get("blocks") or d.get("affects") or d.get("scope_targets") or ["*"]
        if eid == target or _matches_any(target, scope):
            hits.append(eid)
    return hits


def _controlling_interfaces(state: Mapping[str, Any], target: str) -> list[dict[str, Any]]:
    return [
        ent for ent in (state.get("entities") or {}).values()
        if ent.get("id") != target and ent.get("kind") == "interface_boundary"
        and _matches_any(target, list((ent.get("data") or {}).get("controlled_targets") or []) + list((ent.get("data") or {}).get("scope_targets") or []))
    ]


def _is_field_conflicted(meta: Any) -> bool:
    return isinstance(meta, Mapping) and (str(meta.get("kind") or "").lower() == "conflicted" or bool(meta.get("competing")))


def _has_open_conflict(fp: Mapping[str, Any] | None) -> bool:
    return isinstance(fp, Mapping) and any(_is_field_conflicted(v) for v in fp.values())


def _policy_admins(state: Mapping[str, Any]) -> tuple[str, ...]:
    pol = state.get("policy")
    pa = pol.get("policy_admins") if isinstance(pol, Mapping) else None
    return tuple(str(r) for r in pa) if (isinstance(pa, (list, tuple)) and pa) else ("admin",)


def _revoked_set(state: Mapping[str, Any]) -> set[str]:
    r = state.get("revoked_principals")
    return set(r.keys()) if isinstance(r, Mapping) else set(r or ())


def _find_dual_party_approvals(
    state: Mapping[str, Any], iface: Mapping[str, Any], target_id: str,
    target_ver: int | None, ev_hash: str | None, cr_id: str | None,
) -> list[str] | None:
    req_parties = list(dict.fromkeys(x for x in ((iface.get("data") or {}).get("parties") or []) if isinstance(x, str) and x))
    if len(req_parties) < 2:
        return None
    revoked, consumed = _revoked_set(state), set(state.get("consumed_approvals") or ())
    cr_ent = (state.get("entities") or {}).get(cr_id) if cr_id else None
    if cr_id and (not cr_ent or cr_ent.get("kind") != "change_request"):
        return None
    chosen: dict[str, str] = {}
    used_actors: set[str] = set()
    for ap in (state.get("approvals") or []):
        eid, actor, party = ap.get("event_id"), ap.get("actor"), ap.get("party")
        if (not eid or eid in consumed or ap.get("decision") != "approved"
                or ap.get("principal_type") != "human" or ap.get("actor_assurance") != "token_bound"
                or not actor or actor in revoked or actor in used_actors
                or party not in req_parties or party in chosen):
            continue
        ap_subj = ap.get("subject")
        if ap_subj == target_id:
            if target_ver is not None and ap.get("target_version") != target_ver:
                continue
        elif cr_id and ap_subj == cr_id:
            if target_id not in (ap.get("approved_targets") or []) or ap.get("cr_version") != cr_ent.get("version"):
                continue
            if target_ver is not None and ap.get("target_version") != target_ver:
                continue
        else:
            continue
        if ev_hash is not None and ap.get("payload_hash") != ev_hash:
            continue
        chosen[party] = eid
        used_actors.add(actor)
        if len(chosen) == len(req_parties):
            return list(chosen.values())
    return None


def _resolve_scope(state: Mapping[str, Any], event: Mapping[str, Any]) -> tuple[str | None, Mapping[str, Any] | None, str | None]:
    t, sid, p = event.get("type"), event.get("subject") or "", event.get("payload") or {}
    before = (state.get("entities") or {}).get(sid)
    if t == "policy.updated" or (t == "approval.recorded" and sid == "policy.authority"):
        return "policy", None, None
    if t in ("project.defined", "requirement.defined", "decision.recorded"):
        k = p.get("kind", {"project.defined": "project", "requirement.defined": "requirement", "decision.recorded": "decision"}[t])
        return ("domain", before, None) if k in DOMAIN_ENTITY_KINDS else (None, before, f"unknown_entity_kind:{k}")
    if t == "entity.created":
        k = p.get("kind")
        if k in DOMAIN_ENTITY_KINDS:
            return "domain", before, None
        return (k, before, None) if k in SPECIAL_ENTITY_KINDS else (None, before, f"unknown_entity_kind:{k}")
    if t in ("entity.revised", "status.changed", "conflict.resolved", "approval.recorded"):
        if before is None:
            return None, None, f"unknown_subject:{sid}"
        k = before.get("kind")
        if k in DOMAIN_ENTITY_KINDS:
            return "domain", before, None
        return (k, before, None) if k in SPECIAL_ENTITY_KINDS else (None, before, f"unknown_entity_kind:{k}")
    return "store", before, None


# ---------------------------------------------------------------- single evaluator
def decide(
    state: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Principal | Mapping[str, Any] | None,
) -> Decision:
    """Pure single-path governance evaluator. Ignores identity fields inside event."""
    reasons: list[str] = []
    p = _norm_principal(principal)
    if p is not None and p.actor in _revoked_set(state):
        return Decision(False, [f"revoked_principal:{p.actor}"])
    ev_type = event.get("type")
    if ev_type not in EVENT_TYPES:
        return Decision(False, [f"unknown_event_type:{ev_type}"])
    scope, before, scope_err = _resolve_scope(state, event)
    if scope_err:
        return Decision(False, [scope_err])
    rule = RULES.get((ev_type, scope))
    if rule is None:
        return Decision(False, [f"default_deny:{ev_type}:{scope}"])

    sid, payload, ev_status = str(event.get("subject") or ""), event.get("payload") or {}, event.get("status")
    if ev_status is not None and ev_status not in VALID_STATUSES:
        reasons.append(f"invalid_status:{ev_status}")
    if ev_type in ("project.defined", "entity.created", "requirement.defined", "decision.recorded") and before is not None:
        reasons.append(f"entity_already_exists:{sid}")
    if ev_type == "input_set.promoted" and sid not in (state.get("input_sets") or {}):
        reasons.append(f"unknown_input_set:{sid}")
    if ev_type == "waiver.closed" and sid not in (state.get("waivers") or {}):
        reasons.append(f"unknown_waiver:{sid}")

    pure_cand = _is_pure_candidate_revision(before, event)
    data = payload.get("data") if isinstance(payload.get("data"), Mapping) else {}
    tags = payload.get("tags") if isinstance(payload.get("tags"), list) else None
    patch_fp = payload.get("field_provenance") if isinstance(payload.get("field_provenance"), Mapping) else {}

    # 1. Roles
    allowed_roles = _policy_admins(state) if rule["roles"] == "policy_admins" else rule["roles"]
    if p is None or p.role not in allowed_roles:
        reasons.append(f"role_denied:{p.role if p else None}")

    # 2. Principal assurance & human-only requirement
    pr = rule["principal"]
    if p is None or p.assurance != "token_bound":
        reasons.append("token_bound_required")
    elif pr == "token_bound_human" and p.principal_type != "human":
        reasons.append("human_principal_required")
    elif pr == "human_if_rotate" and payload.get("archive_segment") and p.principal_type != "human":
        reasons.append("human_required_for_rotate")
    elif pr == "human_if_overrides" and payload.get("overrides") and (p.principal_type != "human" or p.role not in HR):
        reasons.append("human_reviewer_required_for_overrides")
    elif pr == "human_if_governed_or_wildcard":
        pats = list(data.get("blocks") or []) + list(data.get("controlled_targets") or []) + list(data.get("scope_targets") or [])
        if (state.get("governance_enabled") or any(isinstance(x, str) and ("*" in x or "?" in x) for x in pats)) and p.principal_type != "human":
            reasons.append("human_required_for_governed_creation")
    elif pr == "human_if_protected" and not pure_cand:
        protected = (
            _ent_tier_protected(before) or _is_tier_protected_data(data, tags)
            or (ev_type == "entity.created" and scope == "rejected_alternative" and ev_status == "Verified")
            or (ev_type == "approval.recorded" and bool(_controlling_interfaces(state, sid)))
        )
        if protected and (p.principal_type != "human" or p.role not in HR):
            reasons.append("human_required_for_protected_entity")

    # 3. Tier guard
    if rule["tier_guard"] == "protect":
        for k in TIER_DATA_KEYS:
            if k in data and _is_cand_envelope(data[k]):
                reasons.append(f"tier_key_candidate_forbidden:{k}")
        if ev_type == "input_set.defined" and isinstance(payload.get("overrides"), Mapping):
            for ov_id in payload["overrides"]:
                if _ent_tier_protected((state.get("entities") or {}).get(ov_id)) and not _is_token_human(p):
                    reasons.append(f"human_required_for_tier_override:{ov_id}")
        elif not pure_cand:
            tier_touched = (
                _ent_tier_protected(before) or any(k in data for k in TIER_DATA_KEYS)
                or (tags is not None and (
                    any(str(t).lower() in HUMAN_REQUIRED_TIERS for t in (before.get("tags") or []) if isinstance(t, str))
                    or any(str(t).lower() in HUMAN_REQUIRED_TIERS for t in tags if isinstance(t, str))
                ))
            )
            if tier_touched and not (_is_token_human(p) and p.role in HR):
                reasons.append("tier_protection_human_required")

    # 4. Holds
    hr = rule["holds"]
    if hr == "block_target" and not pure_cand:
        if bh := _open_holds_for(state, sid):
            reasons.append(f"hold_blocks_write:{','.join(bh)}")
    elif hr == "block_overrides" and isinstance(payload.get("overrides"), Mapping):
        for ov_id in payload["overrides"]:
            if bh := _open_holds_for(state, ov_id):
                reasons.append(f"hold_blocks_override:{ov_id}:{','.join(bh)}")
    elif hr == "block_targets_list":
        for tid in (payload.get("targets") or []):
            if bh := _open_holds_for(state, str(tid)):
                reasons.append(f"hold_blocks_target:{tid}:{','.join(bh)}")
    elif hr == "protect_hold":
        if not (_is_token_human(p) and p.role in HR):
            reasons.append("hold_scope_protected")
        if bh := _open_holds_for(state, sid):
            reasons.append(f"hold_blocks_write:{','.join(bh)}")

    # 5. Dual-party approvals
    dp, ev_hash = rule["dual_party"], canonical_payload_hash(event)
    cr_ref = payload.get("change_request") or payload.get("change_request_ref")
    if dp == "on_controlled" and not pure_cand and (ev_type != "entity.created" or ev_status == "Verified"):
        for iface in _controlling_interfaces(state, sid):
            if _find_dual_party_approvals(state, iface, sid, before["version"] if before else None, ev_hash, cr_ref) is None:
                reasons.append(f"dual_party_approval_required:{iface['id']}")
    elif dp == "on_boundary_edit" and before is not None:
        if any(k in data for k in BOUNDARY_PROTECTED_KEYS):
            if _find_dual_party_approvals(state, before, sid, before["version"], ev_hash, cr_ref) is None:
                reasons.append(f"dual_party_boundary_edit_required:{sid}")
        if ev_status == "Verified" and _find_dual_party_approvals(state, before, sid, before["version"], None, None) is None:
            reasons.append(f"verified_interface_requires_signoffs:{sid}")
        for iface in _controlling_interfaces(state, sid):
            if _find_dual_party_approvals(state, iface, sid, before["version"], ev_hash, cr_ref) is None:
                reasons.append(f"dual_party_approval_required:{iface['id']}")
    elif dp == "on_verified_interface":
        if ev_status == "Verified":
            if before is None or _find_dual_party_approvals(state, before, sid, before["version"], None, None) is None:
                reasons.append(f"verified_interface_requires_signoffs:{sid}")
        if ev_type != "entity.created" or ev_status == "Verified":
            for iface in _controlling_interfaces(state, sid):
                if _find_dual_party_approvals(state, iface, sid, before["version"] if before else None, ev_hash, cr_ref) is None:
                    reasons.append(f"dual_party_approval_required:{iface['id']}")

    # 6. Conflicts
    cr, prev_fp = rule["conflicts"], (before.get("field_provenance") or {}) if before else {}
    if cr == "preserve_open":
        for fk, fv in patch_fp.items():
            if isinstance(fv, Mapping) and "conflict_resolution" in fv:
                reasons.append(f"embedded_conflict_resolution_forbidden:{fk}")
        for fk, prev_meta in prev_fp.items():
            if not _is_field_conflicted(prev_meta):
                continue
            if fk in data and not _is_cand_envelope(data[fk]):
                reasons.append(f"conflict_flattening_blocked:{fk}")
            if fk in patch_fp:
                nm = patch_fp[fk]
                if nm is None or not _is_field_conflicted(nm):
                    reasons.append(f"conflict_flattening_blocked:{fk}")
                elif not all(item in list(nm.get("competing") or []) for item in list(prev_meta.get("competing") or [])):
                    reasons.append(f"conflict_competing_append_only:{fk}")
    elif cr == "require_open":
        fld = payload.get("field")
        if not fld or not _is_field_conflicted(prev_fp.get(fld)):
            reasons.append(f"conflict_not_open:{fld}")
        if ev_status == "Verified":
            rem_fp = {k: v for k, v in prev_fp.items() if k != fld}
            if _has_open_conflict(rem_fp):
                reasons.append(f"verified_blocked_by_open_conflict:{sid}")
    if cr in ("block_verified", "preserve_open") and ev_status == "Verified":
        eff_fp = dict(prev_fp)
        for fk, fv in patch_fp.items():
            eff_fp.pop(fk, None) if fv is None else eff_fp.__setitem__(fk, fv)
        if _has_open_conflict(eff_fp):
            reasons.append(f"verified_blocked_by_open_conflict:{sid}")

    # 7. Missing inputs
    mi = rule["missing_inputs"]
    if mi == "block_verified" and ev_status == "Verified":
        cur_ms = str(data.get("missing_status", (before.get("data") or {}).get("missing_status", "open") if before else "open")).lower()
        if scope == "missing_input" and cur_ms not in ("resolved", "closed"):
            reasons.append(f"verified_blocked_by_open_missing_input:{sid}")
        elif bmi := _open_missing_inputs_for(state, sid):
            reasons.append(f"verified_blocked_by_open_missing_input:{','.join(bmi)}")
    elif mi == "block_baseline":
        for tid in (list((payload.get("entity_versions") or {}).keys()) or list((state.get("entities") or {}).keys()) or ["*"]):
            if bmi := _open_missing_inputs_for(state, tid):
                reasons.append(f"baseline_blocked_by_missing_input:{tid}:{','.join(bmi)}")
                break

    # 8. Policy Separation of Duties
    if rule["policy_sod"] == "enforce":
        cur_pol = state.get("policy")
        sod = cur_pol.get("separation_of_duties") if isinstance(cur_pol, Mapping) else False
        if (sod is True) or (isinstance(sod, Mapping) and bool(sod.get("policy_update"))):
            admins, revoked, consumed = _policy_admins(state), _revoked_set(state), set(state.get("consumed_approvals") or ())
            ap_ref, p_cr_ref, sod_ok = payload.get("approval_ref"), payload.get("change_request_ref"), False
            if ap_ref:
                sod_ok = any(
                    ap.get("event_id") == ap_ref and ap_ref not in consumed and ap.get("subject") == "policy.authority"
                    and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                    and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in revoked
                    and ap.get("role") in admins and p is not None and ap.get("actor") != p.actor
                    and (ap.get("payload_hash") is None or ap.get("payload_hash") == ev_hash)
                    for ap in (state.get("approvals") or [])
                )
            elif p_cr_ref and p_cr_ref not in set(state.get("consumed_policy_crs") or ()):
                cr_ent = (state.get("entities") or {}).get(p_cr_ref)
                cr_tgts = list((cr_ent.get("data") or {}).get("affected_targets") or (cr_ent.get("data") or {}).get("targets") or []) if cr_ent else []
                if cr_ent and cr_ent.get("kind") == "change_request" and "policy.authority" in cr_tgts:
                    sod_ok = any(
                        ap.get("subject") == p_cr_ref and ap.get("event_id") not in consumed
                        and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                        and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in revoked
                        and ap.get("role") in admins and p is not None and ap.get("actor") != p.actor
                        and "policy.authority" in (ap.get("approved_targets") or [])
                        and ap.get("cr_version") == cr_ent.get("version")
                        for ap in (state.get("approvals") or [])
                    )
            if not sod_ok:
                reasons.append("policy_sod_approval_required")

    # 9. Approval target guard
    if rule["approval_guard"] == "validate_target" and scope != "policy" and before is None:
        reasons.append(f"approval_target_must_exist:{sid}")

    # 10. Creation guards
    cg = rule["creation_guard"]
    if cg == "validate_interface":
        parties = [x for x in (data.get("parties") or []) if isinstance(x, str) and x]
        if len(set(parties)) < 2:
            reasons.append("interface_requires_two_distinct_parties")
        if (kp := state.get("known_parties")) is not None and (unknown := [x for x in parties if x not in kp]):
            reasons.append(f"unknown_interface_party:{','.join(unknown)}")
    elif cg == "validate_cr":
        if (str(data.get("cr_status") or "").lower() == "approved" or ev_status == "Verified") and not (_is_token_human(p) and p.role in HR):
            reasons.append("human_required_for_approved_cr")

    return Decision(len(reasons) == 0, reasons)
