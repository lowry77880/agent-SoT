"""Clean-room governance kernel for agent-SoT (stdlib only).

Single pure entry point:
    decide(state, event, principal) -> Decision(allow: bool, reasons: list[str])

1. Strict boundary validator runs before any rule (exact types, no stripping,
   no unknown governed payload keys, no illegal candidate/conflict_resolution
   keys, literal-or-suffix-* patterns only; rejects cleanly, never crashes).
2. All authorization rules live as declarative data in RULES with a closed
   vocabulary validated at import time. Identity fields inside events are
   ignored; only `principal` counts.
"""
from __future__ import annotations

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
RESERVED_SUBJECTS = frozenset({"policy.authority", "store.governance"})
VALID_SCOPES = frozenset({"domain", "policy", "store"}) | SPECIAL_ENTITY_KINDS
VALID_ROLES = frozenset({"admin", "reviewer", "contributor", "observer", "system"})
VALID_STATUSES = frozenset({"Preliminary", "Calculated", "Verified"})

VALID_PRINCIPAL = frozenset({
    "token_bound", "token_bound_human", "human_if_protected",
    "human_if_rotate", "human_if_overrides", "human_if_governed_or_wildcard",
})
VALID_HOLDS = frozenset({
    "none", "block_target", "block_overrides", "block_targets_list",
    "block_baseline", "block_input_set_overrides", "protect_hold",
})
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

ALLOWED_PAYLOAD_KEYS: dict[str, frozenset[str]] = {
    "project.defined": frozenset({"kind", "title", "data", "tags", "refs", "field_provenance", "change_request", "change_request_ref"}),
    "requirement.defined": frozenset({"kind", "title", "data", "tags", "refs", "field_provenance", "change_request", "change_request_ref"}),
    "decision.recorded": frozenset({"kind", "title", "data", "tags", "refs", "field_provenance", "change_request", "change_request_ref"}),
    "entity.created": frozenset({"kind", "title", "data", "tags", "refs", "field_provenance", "change_request", "change_request_ref"}),
    "entity.revised": frozenset({"title", "data", "tags", "refs", "field_provenance", "change_request", "change_request_ref"}),
    "status.changed": frozenset({"status", "change_request", "change_request_ref"}),
    "conflict.resolved": frozenset({"field", "value", "basis", "source", "resolved_by", "change_request", "change_request_ref"}),
    "approval.recorded": frozenset({"decision", "scope", "conditions", "target_version", "change_request", "change_request_ref", "payload_hash", "party"}),
    "policy.updated": frozenset({"policy", "approval_ref", "change_request_ref"}),
    "store.governance_enabled": frozenset(),
    "principal.revoked": frozenset({"revoked_actor", "actor", "reason"}),
    "checkpoint.sealed": frozenset({"sealed_through_event", "sealed_through_seq", "sealed_through_hash", "state_hash", "event_count", "archive_segment", "sig_alg", "key_id", "signature"}),
    "baseline.created": frozenset({"title", "description", "input_set", "seq", "state_hash", "entity_versions", "change_control"}),
    "input_set.defined": frozenset({"kind", "title", "description", "extends", "members", "overrides"}),
    "input_set.promoted": frozenset(),
    "waiver.granted": frozenset({"requirement", "targets", "basis", "conditions", "text_conditions", "residual_risk", "requested_by", "approval_ref", "expires_at", "review_by"}),
    "waiver.closed": frozenset({"fixing_cr"}),
    "issue.raised": frozenset({"severity", "summary", "title", "affects", "refs", "data"}),
    "issue.resolved": frozenset({"resolved_by", "summary", "change_request", "change_request_ref"}),
    "calc.bound": frozenset({"purpose", "input_set", "engine", "inputs", "expects", "input_set_hash", "input_hash", "run_state", "result", "input_contracts", "output_contract"}),
    "calc.run_recorded": frozenset({"engine", "input_hash", "input_set_hash", "result", "run_state"}),
    "calc.retired": frozenset({"superseded_by"}),
    "view.defined": frozenset({"renderer", "input_set", "select", "format", "description"}),
    "view.updated": frozenset({"renderer", "input_set", "select", "format", "description"}),
    "suspect.confirmed": frozenset({"field", "source_id", "confirmed_revision"}),
    "unit.defined": frozenset({"unit", "dimension", "si_unit", "scale", "offset", "kind", "ref", "aliases"}),
    "calibration.drift_discovered": frozenset({"instrument", "out_of_tolerance_since", "detected_at", "drift", "reason"}),
    "vv.recorded": frozenset({"kind", "method", "result", "targets", "evidence", "summary"}),
    "reference.recorded": frozenset({"document", "ref", "targets", "note"}),
}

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

def _r(principal="token_bound", roles=("admin", "reviewer", "contributor"), holds="none", dual_party="none",
       conflicts="none", missing_inputs="none", tier_guard="none", policy_sod="none",
       approval_guard="none", creation_guard="none") -> dict[str, Any]:
    return {"principal": principal, "roles": roles, "holds": holds, "dual_party": dual_party,
            "conflicts": conflicts, "missing_inputs": missing_inputs, "tier_guard": tier_guard,
            "policy_sod": policy_sod, "approval_guard": approval_guard, "creation_guard": creation_guard}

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
    ("approval.recorded", "hold_item"): _r("token_bound_human", HR, "block_target", "none", "none", "none", "none", "none", "validate_target"),

    ("entity.created", "interface_boundary"): _r("human_if_governed_or_wildcard", HR, "block_target", "on_verified_interface", "block_verified", "block_verified", "protect", "none", "none", "validate_interface"),
    ("entity.revised", "interface_boundary"): _r("token_bound_human", HR, "block_target", "on_boundary_edit", "preserve_open", "block_verified", "protect", "none", "none", "validate_interface"),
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
    ("baseline.created", "store"): _r("token_bound_human", HR, "block_baseline", "none", "none", "block_baseline"),
    ("input_set.defined", "store"): _r("human_if_overrides", ARC, "block_overrides", "none", "none", "none", "protect"),
    ("input_set.promoted", "store"): _r("token_bound_human", HR, "block_input_set_overrides", "none", "none", "none", "protect"),
    ("waiver.granted", "store"): _r("token_bound_human", HR, "block_targets_list"),
    ("waiver.closed", "store"): _r("token_bound_human", HR),
    ("issue.raised", "store"): _r("token_bound", ARC),
    ("issue.resolved", "store"): _r("human_if_protected", HR, "block_target", "on_controlled", "none", "none", "protect"),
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
    if set(ALLOWED_PAYLOAD_KEYS.keys()) != EVENT_TYPES:
        raise ValueError("ALLOWED_PAYLOAD_KEYS must match EVENT_TYPES")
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
    p = dict(event.get("payload") or {}) if isinstance(event.get("payload"), Mapping) else {}
    for k in ("change_request", "change_request_ref", "approval_ref"):
        p.pop(k, None)
    body = {"type": event.get("type"), "subject": event.get("subject"), "status": event.get("status"), "payload": p}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()

def _exact_str(val: Any) -> bool:
    return type(val) is str and bool(val) and val == val.strip()

def _is_str_list(val: Any) -> bool:
    return type(val) is list and all(_exact_str(x) for x in val)

def _valid_pattern(pat: Any) -> bool:
    return _exact_str(pat) and not any(ch in pat for ch in "?[]") and ("*" not in pat or pat == "*" or (pat.endswith("*") and "*" not in pat[:-1]))

def _matches_any(target: str, patterns: Sequence[str]) -> bool:
    return any(_valid_pattern(pat) and (pat == "*" or pat == target or (pat.endswith("*") and target.startswith(pat[:-1]))) for pat in patterns)

def _has_wildcard(patterns: Sequence[str]) -> bool:
    return any(isinstance(x, str) and ("*" in x or "?" in x or "[" in x or "]" in x) for x in patterns)

def _is_cand_envelope(val: Any) -> bool:
    return type(val) is dict and val.get("posture") == "candidate" and "value" in val and set(val.keys()).issubset(CANDIDATE_ALLOWED_KEYS)

def _is_cand_wrapper(val: Any) -> bool:
    return isinstance(val, Mapping) and "governing_value" in val and "candidates" in val

def _unwrap(val: Any) -> Any:
    return val["governing_value"] if _is_cand_wrapper(val) else val

def _contains_key_recursive(obj: Any, target_key: str) -> bool:
    if isinstance(obj, Mapping):
        return target_key in obj or any(_contains_key_recursive(v, target_key) for v in obj.values())
    return isinstance(obj, (list, tuple)) and any(_contains_key_recursive(v, target_key) for v in obj)

def _contains_cand_wrapper_recursive(obj: Any) -> bool:
    if _is_cand_wrapper(obj):
        return True
    if isinstance(obj, Mapping):
        return any(_contains_cand_wrapper_recursive(v) for v in obj.values())
    return isinstance(obj, (list, tuple)) and any(_contains_cand_wrapper_recursive(v) for v in obj)

def _norm_principal(principal: Principal | Mapping[str, Any] | None) -> tuple[Principal | None, list[str]]:
    if principal is None:
        return None, []
    if isinstance(principal, Principal):
        a, r, pt, asr, pty = principal.actor, principal.role, principal.principal_type, principal.assurance, principal.party
    elif type(principal) is dict:
        a, r, pt, pty = principal.get("actor"), principal.get("role"), principal.get("principal_type"), principal.get("party")
        asr = principal.get("assurance") if "assurance" in principal else principal.get("actor_assurance")
    else:
        return None, ["invalid_principal_type"]
    errs: list[str] = []
    if not _exact_str(a):
        errs.append("invalid_principal_actor")
    if not (_exact_str(r) and r in VALID_ROLES):
        errs.append("invalid_principal_role")
    if pt not in ("human", "agent"):
        errs.append("invalid_principal_kind")
    if asr not in ("token_bound", "self_asserted"):
        errs.append("invalid_principal_assurance")
    if pty is not None and not _exact_str(pty):
        errs.append("invalid_principal_party")
    if errs:
        return None, errs
    return Principal(a, r, pt, asr, pty), []

def _validate_boundary(event: Any, principal: Any) -> tuple[Principal | None, list[str]]:
    """Strict boundary validation before any rule runs. Rejects cleanly, never crashes."""
    errs: list[str] = []
    p, p_errs = _norm_principal(principal)
    errs.extend(p_errs)
    if type(event) is not dict:
        return p, errs + ["invalid_event_type_container"]
    ev_type = event.get("type")
    if not (_exact_str(ev_type) and ev_type in EVENT_TYPES):
        return p, errs + [f"unknown_event_type:{ev_type!r}"]
    sid = event.get("subject")
    if not _exact_str(sid):
        errs.append("invalid_subject")
    if "status" in event and event["status"] is not None:
        if not (_exact_str(event["status"]) and event["status"] in VALID_STATUSES):
            errs.append(f"invalid_status:{event['status']!r}")
    payload = event.get("payload", {})
    if type(payload) is not dict:
        return p, errs + ["invalid_payload_type"]
    unknown_keys = set(payload.keys()) - ALLOWED_PAYLOAD_KEYS[ev_type]
    if unknown_keys:
        errs.append(f"unknown_payload_keys:{','.join(sorted(map(str, unknown_keys)))}")

    # Strict field-level type checks on payload
    for sk in ("kind", "title", "field", "decision", "approval_ref", "change_request", "change_request_ref", "payload_hash", "revoked_actor", "status"):
        if sk in payload and payload[sk] is not None and not _exact_str(payload[sk]):
            errs.append(f"invalid_str_field:{sk}")
    if "target_version" in payload and payload["target_version"] is not None:
        if type(payload["target_version"]) is not int or payload["target_version"] < 1:
            errs.append("invalid_target_version")
    for dk in ("data", "field_provenance", "overrides", "entity_versions", "policy"):
        if dk in payload and payload[dk] is not None and type(payload[dk]) is not dict:
            errs.append(f"invalid_dict_field:{dk}")
    for lk in ("tags", "refs", "targets"):
        if lk in payload and payload[lk] is not None and not _is_str_list(payload[lk]):
            errs.append(f"invalid_list_field:{lk}")

    # No conflict_resolution anywhere in field_provenance
    fp = payload.get("field_provenance")
    if type(fp) is dict and _contains_key_recursive(fp, "conflict_resolution"):
        errs.append("embedded_conflict_resolution_forbidden")

    # No pre-wrapped candidate dicts anywhere in data or conflict.resolved value
    data = payload.get("data")
    if type(data) is dict:
        if _contains_cand_wrapper_recursive(data):
            errs.append("prewrapped_candidate_forbidden")
        for pat_key in ("blocks", "controlled_targets", "scope_targets", "affects"):
            if pat_key in data and data[pat_key] is not None:
                if type(data[pat_key]) is not list or not all(_valid_pattern(x) for x in data[pat_key]):
                    errs.append(f"invalid_pattern_list:{pat_key}")
        for sl_key in ("parties", "affected_targets", "targets"):
            if sl_key in data and data[sl_key] is not None and not _is_str_list(data[sl_key]):
                errs.append(f"invalid_data_list:{sl_key}")
        for st_key in ("cr_status", "hold_status", "missing_status"):
            if st_key in data and data[st_key] is not None and not _exact_str(data[st_key]):
                errs.append(f"invalid_data_str:{st_key}")
        for pm_key in ("party_actors", "party_roles"):
            if pm_key in data and data[pm_key] is not None:
                pm = data[pm_key]
                if type(pm) is not dict or not all(_exact_str(k) and _is_str_list(v) for k, v in pm.items()):
                    errs.append(f"invalid_party_mapping:{pm_key}")
    if ev_type == "conflict.resolved" and "value" in payload:
        if _contains_cand_wrapper_recursive(payload["value"]) or _is_cand_envelope(payload["value"]):
            errs.append("candidate_forbidden_in_conflict_resolved")
    if ev_type != "entity.revised" and type(data) is dict and any(_is_cand_envelope(v) for v in data.values()):
        errs.append("candidate_only_allowed_in_entity_revised")

    return p, errs

def _is_token_human(p: Principal | None) -> bool:
    return bool(p and p.assurance == "token_bound" and p.principal_type == "human")

def _is_pure_candidate_revision(before: Mapping[str, Any] | None, event: Mapping[str, Any]) -> bool:
    if event.get("type") != "entity.revised" or before is None or before.get("kind") in SPECIAL_ENTITY_KINDS:
        return False
    p = event.get("payload") or {}
    if any(k in p and p[k] is not None for k in ("title", "tags", "refs", "field_provenance")):
        return False
    if event.get("status") is not None and event.get("status") != before.get("status"):
        return False
    data = p.get("data")
    return type(data) is dict and bool(data) and all((k not in TIER_DATA_KEYS) and _is_cand_envelope(v) for k, v in data.items())

def _is_tier_protected_data(data: Mapping[str, Any] | None, tags: Sequence[str] | None) -> bool:
    if isinstance(data, Mapping):
        for k in TIER_DATA_KEYS:
            if k in data:
                u = _unwrap(data[k])
                if (k in ("safety_critical", "commercial_commitment") and u is True) or (isinstance(u, str) and u.lower() in HUMAN_REQUIRED_TIERS):
                    return True
    return any(isinstance(t, str) and t.lower() in HUMAN_REQUIRED_TIERS for t in (tags or ()))

def _ent_tier_protected(ent: Mapping[str, Any] | None) -> bool:
    return bool(ent and _is_tier_protected_data(ent.get("data"), ent.get("tags")))

def _open_holds_for(state: Mapping[str, Any], target: str) -> list[str]:
    return [
        eid for eid, ent in (state.get("entities") or {}).items()
        if eid != target and ent.get("kind") == "hold_item"
        and str((ent.get("data") or {}).get("hold_status", "open")).lower() not in ("closed", "released")
        and _matches_any(target, (ent.get("data") or {}).get("blocks") or [])
    ]

def _open_missing_inputs_for(state: Mapping[str, Any], target: str) -> list[str]:
    return [
        eid for eid, ent in (state.get("entities") or {}).items()
        if ent.get("kind") == "missing_input"
        and str((ent.get("data") or {}).get("missing_status", "open")).lower() not in ("resolved", "closed")
        and (eid == target or _matches_any(target, (ent.get("data") or {}).get("blocks") or (ent.get("data") or {}).get("affects") or (ent.get("data") or {}).get("scope_targets") or ["*"]))
    ]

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

# ---------------------------------------------------------------- shared approval selectors
def find_dual_party_approvals(
    state: Mapping[str, Any], iface: Mapping[str, Any], target_id: str,
    target_ver: int | None, ev_hash: str, cr_id: str | None,
) -> list[str] | None:
    """Select exact unconsumed approvals covering all interface parties, bound to target, version, payload_hash, and party_actors/party_roles."""
    idata = iface.get("data") or {}
    req_parties = list(dict.fromkeys(x for x in (idata.get("parties") or []) if isinstance(x, str) and x))
    if len(req_parties) < 2:
        return None
    p_actors = idata.get("party_actors") if isinstance(idata.get("party_actors"), Mapping) else {}
    p_roles = idata.get("party_roles") if isinstance(idata.get("party_roles"), Mapping) else {}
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
        if party in p_actors and actor not in p_actors[party]:
            continue
        if party in p_roles and ap.get("role") not in p_roles[party]:
            continue
        if ap.get("payload_hash") != ev_hash:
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
        chosen[party] = eid
        used_actors.add(actor)
        if len(chosen) == len(req_parties):
            return list(chosen.values())
    return None

def find_policy_sod_approval(state: Mapping[str, Any], event: Mapping[str, Any], p: Principal | None) -> str | None:
    """Select exact unconsumed policy-admin SoD approval bound to payload_hash, target, and CR version."""
    if p is None:
        return None
    payload = event.get("payload") or {}
    ev_hash = canonical_payload_hash(event)
    admins, revoked, consumed = _policy_admins(state), _revoked_set(state), set(state.get("consumed_approvals") or ())
    ap_ref, p_cr_ref = payload.get("approval_ref"), payload.get("change_request_ref")
    if ap_ref:
        for ap in (state.get("approvals") or []):
            if (ap.get("event_id") == ap_ref and ap_ref not in consumed
                    and ap.get("subject") == "policy.authority" and ap.get("decision") == "approved"
                    and ap.get("principal_type") == "human" and ap.get("actor_assurance") == "token_bound"
                    and ap.get("actor") not in revoked and ap.get("role") in admins
                    and ap.get("actor") != p.actor and ap.get("payload_hash") == ev_hash):
                return ap_ref
    elif p_cr_ref and p_cr_ref not in set(state.get("consumed_policy_crs") or ()):
        cr_ent = (state.get("entities") or {}).get(p_cr_ref)
        cr_tgts = list((cr_ent.get("data") or {}).get("affected_targets") or (cr_ent.get("data") or {}).get("targets") or []) if cr_ent else []
        if cr_ent and cr_ent.get("kind") == "change_request" and "policy.authority" in cr_tgts:
            for ap in (state.get("approvals") or []):
                eid = ap.get("event_id")
                if (eid and eid not in consumed and ap.get("subject") == p_cr_ref
                        and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                        and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in revoked
                        and ap.get("role") in admins and ap.get("actor") != p.actor
                        and "policy.authority" in (ap.get("approved_targets") or [])
                        and ap.get("cr_version") == cr_ent.get("version")
                        and ap.get("payload_hash") == ev_hash):
                    return eid
    return None

def _resolve_scope(state: Mapping[str, Any], event: Mapping[str, Any]) -> tuple[str | None, Mapping[str, Any] | None, str | None]:
    t, sid, p = event["type"], event["subject"], event.get("payload") or {}
    before = (state.get("entities") or {}).get(sid)
    if t == "policy.updated" or (t == "approval.recorded" and sid == "policy.authority"):
        return "policy", None, None
    if t in ("project.defined", "requirement.defined", "decision.recorded"):
        if sid in RESERVED_SUBJECTS:
            return None, before, f"reserved_subject:{sid}"
        k = p.get("kind", {"project.defined": "project", "requirement.defined": "requirement", "decision.recorded": "decision"}[t])
        return ("domain", before, None) if k in DOMAIN_ENTITY_KINDS else (None, before, f"unknown_entity_kind:{k}")
    if t == "entity.created":
        if sid in RESERVED_SUBJECTS:
            return None, before, f"reserved_subject:{sid}"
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

def collect_required_approvals(state: Mapping[str, Any], event: Mapping[str, Any], p: Principal | None) -> tuple[list[str], list[str]]:
    """Shared helper used by BOTH decide() and apply_event() to check and collect approvals to consume."""
    scope, before, err = _resolve_scope(state, event)
    if err or (event["type"], scope) not in RULES:
        return [], []
    rule = RULES[(event["type"], scope)]
    ev_type, sid, payload = event["type"], event["subject"], event.get("payload") or {}
    ev_status = event.get("status")
    eff_status = ev_status if ev_status is not None else (before["status"] if before else "Preliminary")
    pure_cand = _is_pure_candidate_revision(before, event)
    data = payload.get("data") or {}
    ev_hash = canonical_payload_hash(event)
    cr_ref = payload.get("change_request") or payload.get("change_request_ref")
    used: list[str] = []
    missing: list[str] = []

    dp = rule["dual_party"]
    if dp == "on_controlled" and not pure_cand and (ev_type not in ("entity.created", "project.defined", "requirement.defined", "decision.recorded") or eff_status == "Verified"):
        for iface in _controlling_interfaces(state, sid):
            aps = find_dual_party_approvals(state, iface, sid, before["version"] if before else None, ev_hash, cr_ref)
            if aps is None:
                missing.append(f"dual_party_approval_required:{iface['id']}")
            else:
                used.extend(aps)
    elif dp == "on_boundary_edit" and before is not None:
        if any(k in data for k in BOUNDARY_PROTECTED_KEYS):
            aps = find_dual_party_approvals(state, before, sid, before["version"], ev_hash, cr_ref)
            if aps is None:
                missing.append(f"dual_party_boundary_edit_required:{sid}")
            else:
                used.extend(aps)
        if eff_status == "Verified":
            aps = find_dual_party_approvals(state, before, sid, before["version"], ev_hash, cr_ref)
            if aps is None:
                missing.append(f"verified_interface_requires_signoffs:{sid}")
            else:
                used.extend(aps)
        for iface in _controlling_interfaces(state, sid):
            aps = find_dual_party_approvals(state, iface, sid, before["version"], ev_hash, cr_ref)
            if aps is None:
                missing.append(f"dual_party_approval_required:{iface['id']}")
            else:
                used.extend(aps)
    elif dp == "on_verified_interface":
        if eff_status == "Verified":
            if before is None:
                missing.append(f"verified_interface_requires_signoffs:{sid}")
            else:
                aps = find_dual_party_approvals(state, before, sid, before["version"], ev_hash, cr_ref)
                if aps is None:
                    missing.append(f"verified_interface_requires_signoffs:{sid}")
                else:
                    used.extend(aps)
        if ev_type != "entity.created" or eff_status == "Verified":
            for iface in _controlling_interfaces(state, sid):
                aps = find_dual_party_approvals(state, iface, sid, before["version"] if before else None, ev_hash, cr_ref)
                if aps is None:
                    missing.append(f"dual_party_approval_required:{iface['id']}")
                else:
                    used.extend(aps)

    if rule["policy_sod"] == "enforce":
        cur_pol = state.get("policy")
        sod = cur_pol.get("separation_of_duties") if isinstance(cur_pol, Mapping) else False
        if (sod is True) or (isinstance(sod, Mapping) and bool(sod.get("policy_update"))):
            ap_id = find_policy_sod_approval(state, event, p)
            if ap_id is None:
                missing.append("policy_sod_approval_required")
            else:
                used.append(ap_id)

    return used, missing

# ---------------------------------------------------------------- single evaluator
def decide(
    state: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Principal | Mapping[str, Any] | None,
) -> Decision:
    """Pure single-path governance evaluator. Strict boundary check first; ignores identity inside event."""
    p, b_errs = _validate_boundary(event, principal)
    if b_errs:
        return Decision(False, b_errs)
    if p is not None and p.actor in _revoked_set(state):
        return Decision(False, [f"revoked_principal:{p.actor}"])

    ev_type, sid, payload = event["type"], event["subject"], event.get("payload") or {}
    scope, before, scope_err = _resolve_scope(state, event)
    if scope_err:
        return Decision(False, [scope_err])
    rule = RULES.get((ev_type, scope))
    if rule is None:
        return Decision(False, [f"default_deny:{ev_type}:{scope}"])

    reasons: list[str] = []
    ev_status = event.get("status")
    eff_status = ev_status if ev_status is not None else (before["status"] if before else "Preliminary")
    is_create = ev_type in ("project.defined", "entity.created", "requirement.defined", "decision.recorded")

    # Existence & single-path Verified preconditions
    if is_create and before is not None:
        reasons.append(f"entity_already_exists:{sid}")
    if is_create and ev_status == "Verified":
        reasons.append("verified_only_via_status_changed")
    if ev_type == "entity.revised" and ev_status is not None and before is not None and ev_status != before.get("status"):
        reasons.append("status_change_only_via_status_changed")
    if ev_type == "conflict.resolved" and ev_status is not None and before is not None and ev_status != before.get("status"):
        reasons.append("status_change_only_via_status_changed")
    if ev_type == "input_set.promoted" and sid not in (state.get("input_sets") or {}):
        reasons.append(f"unknown_input_set:{sid}")
    if ev_type == "waiver.closed" and sid not in (state.get("waivers") or {}):
        reasons.append(f"unknown_waiver:{sid}")

    pure_cand = _is_pure_candidate_revision(before, event)
    data = payload.get("data") or {}
    tags = payload.get("tags")
    patch_fp = payload.get("field_provenance") or {}

    # 1. Roles
    allowed_roles = _policy_admins(state) if rule["roles"] == "policy_admins" else rule["roles"]
    if p is None or p.role not in allowed_roles:
        reasons.append(f"role_denied:{p.role if p else None}")

    # 2. Principal assurance, human-only, and no agent self-approval/self-verification
    pr = rule["principal"]
    if p is None or p.assurance != "token_bound":
        reasons.append("token_bound_required")
    else:
        if p.principal_type == "agent" and before is not None and before.get("last_actor") == p.actor:
            if ev_type == "approval.recorded":
                reasons.append("agent_self_approval_forbidden")
            elif ev_type == "status.changed" and eff_status == "Verified":
                reasons.append("agent_self_verification_forbidden")
        if pr == "token_bound_human" and p.principal_type != "human":
            reasons.append("human_principal_required")
        elif pr == "human_if_rotate" and payload.get("archive_segment") and p.principal_type != "human":
            reasons.append("human_required_for_rotate")
        elif pr == "human_if_overrides" and payload.get("overrides") and (p.principal_type != "human" or p.role not in HR):
            reasons.append("human_reviewer_required_for_overrides")
        elif pr == "human_if_governed_or_wildcard":
            pats = list(data.get("blocks") or []) + list(data.get("controlled_targets") or []) + list(data.get("scope_targets") or [])
            if (state.get("governance_enabled") or _has_wildcard(pats)) and p.principal_type != "human":
                reasons.append("human_required_for_governed_creation")
        elif pr == "human_if_protected" and not pure_cand:
            protected = (
                _ent_tier_protected(before) or _is_tier_protected_data(data, tags)
                or (ev_type == "approval.recorded" and bool(_controlling_interfaces(state, sid)))
                or (ev_type == "issue.resolved" and (_ent_tier_protected(before) or bool(_controlling_interfaces(state, sid))))
            )
            if protected and (p.principal_type != "human" or p.role not in HR):
                reasons.append("human_required_for_protected_entity")

    # 3. Tier guard (shared across data, tags, overrides, and conflict.resolved)
    if scope in SPECIAL_ENTITY_KINDS and any(_is_cand_envelope(v) for v in data.values()):
        reasons.append("candidate_forbidden_on_governed_kind")
    if rule["tier_guard"] == "protect":
        for k in TIER_DATA_KEYS:
            if k in data and _is_cand_envelope(data[k]):
                reasons.append(f"tier_key_candidate_forbidden:{k}")
        if ev_type == "input_set.defined" and payload.get("overrides"):
            for ov_id in payload["overrides"]:
                if _ent_tier_protected((state.get("entities") or {}).get(ov_id)) and not _is_token_human(p):
                    reasons.append(f"human_required_for_tier_override:{ov_id}")
        elif ev_type == "input_set.promoted" and sid in (state.get("input_sets") or {}):
            for ov_id in ((state["input_sets"][sid].get("overrides")) or {}):
                if _ent_tier_protected((state.get("entities") or {}).get(ov_id)) and not _is_token_human(p):
                    reasons.append(f"human_required_for_tier_override:{ov_id}")
        elif not pure_cand:
            b_tags = (before.get("tags") or []) if before else []
            tier_touched = (
                _ent_tier_protected(before) or any(k in data for k in TIER_DATA_KEYS)
                or (ev_type == "conflict.resolved" and payload.get("field") in TIER_DATA_KEYS)
                or (tags is not None and (
                    any(t.lower() in HUMAN_REQUIRED_TIERS for t in b_tags if isinstance(t, str))
                    or any(t.lower() in HUMAN_REQUIRED_TIERS for t in tags)
                ))
            )
            if tier_touched and not (_is_token_human(p) and p.role in HR):
                reasons.append("tier_protection_human_required")

    # 4. Holds (unified across all target-touching event types)
    hr = rule["holds"]
    if hr == "block_target" and not pure_cand:
        if bh := _open_holds_for(state, sid):
            reasons.append(f"hold_blocks_write:{','.join(bh)}")
    elif hr == "block_overrides" and payload.get("overrides"):
        for ov_id in payload["overrides"]:
            if bh := _open_holds_for(state, str(ov_id)):
                reasons.append(f"hold_blocks_override:{ov_id}:{','.join(bh)}")
    elif hr == "block_input_set_overrides" and sid in (state.get("input_sets") or {}):
        for ov_id in ((state["input_sets"][sid].get("overrides")) or {}):
            if bh := _open_holds_for(state, str(ov_id)):
                reasons.append(f"hold_blocks_override:{ov_id}:{','.join(bh)}")
    elif hr == "block_targets_list":
        for tid in (payload.get("targets") or []):
            if bh := _open_holds_for(state, tid):
                reasons.append(f"hold_blocks_target:{tid}:{','.join(bh)}")
    elif hr == "block_baseline":
        for tid in (list((payload.get("entity_versions") or {}).keys()) or list((state.get("entities") or {}).keys()) or ["*"]):
            if bh := _open_holds_for(state, str(tid)):
                reasons.append(f"hold_blocks_baseline:{tid}:{','.join(bh)}")
                break
    elif hr == "protect_hold":
        if not (_is_token_human(p) and p.role in HR):
            reasons.append("hold_scope_protected")
        if bh := _open_holds_for(state, sid):
            reasons.append(f"hold_blocks_write:{','.join(bh)}")

    # 5. Dual-party & Policy SoD approvals (shared helper)
    _, ap_missing = collect_required_approvals(state, event, p)
    reasons.extend(ap_missing)

    # 6. Conflicts (delta + after-state Verified check)
    cr, prev_fp = rule["conflicts"], (before.get("field_provenance") or {}) if before else {}
    if cr == "preserve_open":
        for fk, prev_meta in prev_fp.items():
            if not _is_field_conflicted(prev_meta):
                continue
            if fk in data and not _is_cand_envelope(data[fk]):
                reasons.append(f"conflict_flattening_blocked:{fk}")
            if fk in patch_fp:
                nm = patch_fp[fk]
                if nm is None or not _is_field_conflicted(nm):
                    reasons.append(f"conflict_flattening_blocked:{fk}")
                elif str(prev_meta.get("kind") or "").lower() == "conflicted" and str(nm.get("kind") or "").lower() != "conflicted":
                    reasons.append(f"conflict_kind_downgrade_blocked:{fk}")
                elif not all(item in list(nm.get("competing") or []) for item in list(prev_meta.get("competing") or [])):
                    reasons.append(f"conflict_competing_append_only:{fk}")
    elif cr == "require_open":
        fld = payload.get("field")
        if not fld or not _is_field_conflicted(prev_fp.get(fld)):
            reasons.append(f"conflict_not_open:{fld}")

    # Validate resulting after-state for Verified entities (even when status is omitted!)
    if cr in ("block_verified", "preserve_open", "require_open") and eff_status == "Verified":
        eff_fp = dict(prev_fp)
        if cr == "require_open":
            eff_fp.pop(payload.get("field"), None)
        else:
            for fk, fv in patch_fp.items():
                eff_fp.pop(fk, None) if fv is None else eff_fp.__setitem__(fk, fv)
        if _has_open_conflict(eff_fp):
            reasons.append(f"verified_blocked_by_open_conflict:{sid}")

    # 7. Missing inputs (after-state check when eff_status == Verified)
    mi = rule["missing_inputs"]
    if mi == "block_verified" and eff_status == "Verified" and not pure_cand:
        cur_ms = str(data.get("missing_status", (before.get("data") or {}).get("missing_status", "open") if before else "open")).lower()
        if scope == "missing_input" and cur_ms not in ("resolved", "closed"):
            reasons.append(f"verified_blocked_by_open_missing_input:{sid}")
        elif bmi := _open_missing_inputs_for(state, sid):
            reasons.append(f"verified_blocked_by_open_missing_input:{','.join(bmi)}")
    elif mi == "block_baseline":
        for tid in (list((payload.get("entity_versions") or {}).keys()) or list((state.get("entities") or {}).keys()) or ["*"]):
            if bmi := _open_missing_inputs_for(state, str(tid)):
                reasons.append(f"baseline_blocked_by_missing_input:{tid}:{','.join(bmi)}")
                break

    # 8. Approval target guard
    if rule["approval_guard"] == "validate_target" and scope != "policy" and before is None:
        reasons.append(f"approval_target_must_exist:{sid}")

    # 9. Interface & CR validation (runs on BOTH create and revise for interfaces)
    cg = rule["creation_guard"]
    if cg == "validate_interface":
        eff_parties = data["parties"] if "parties" in data else ((before.get("data") or {}).get("parties") or [] if before else [])
        if is_create or "parties" in data:
            if len(set(eff_parties)) < 2:
                reasons.append("interface_requires_two_distinct_parties")
            if (kp := state.get("known_parties")) is not None and (unknown := [x for x in eff_parties if x not in kp]):
                reasons.append(f"unknown_interface_party:{','.join(unknown)}")
        for pm_k in ("party_actors", "party_roles"):
            if pm_k in data and isinstance(data[pm_k], Mapping):
                bad = [k for k in data[pm_k] if k not in eff_parties]
                if bad:
                    reasons.append(f"unknown_party_in_{pm_k}:{','.join(bad)}")
    elif cg == "validate_cr":
        if str(data.get("cr_status") or "").lower() == "approved" and not (_is_token_human(p) and p.role in HR):
            reasons.append("human_required_for_approved_cr")

    return Decision(len(reasons) == 0, reasons)
