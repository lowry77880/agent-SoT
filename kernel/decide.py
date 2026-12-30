"""Invariant-gated clean-room governance kernel for agent-SoT (stdlib only).

Architecture:
    decide(state, event, principal):
      1. Strict iterative JSON boundary validator (exact types, depth/size cap, cycle-safe).
      2. Small closed-vocabulary per-event permission & precondition table (RULES).
      3. Speculative transition: after = apply_event(copy(state), event, principal).
      4. After-state invariant gate: check_invariants(state, after, event, principal).
    Wrapped so any unexpected internal exception returns Decision(False, ["internal_error"]).
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .apply import SPECIAL_ENTITY_KINDS, apply_event, is_cand_envelope, is_pure_candidate_revision
from .invariants import (
    HR,
    TIER_DATA_KEYS,
    VALID_ROLES,
    VALID_STATUSES,
    canonical_payload_hash,
    check_invariants,
    controlling_interfaces,
    is_tier_protected,
    policy_admins,
    revoked_set,
)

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
ENTITY_KINDS = DOMAIN_ENTITY_KINDS | SPECIAL_ENTITY_KINDS
RESERVED_SUBJECTS = frozenset({"policy.authority", "store.governance"})
VALID_SCOPES = frozenset({"domain", "policy", "store"}) | SPECIAL_ENTITY_KINDS
VALID_PRINCIPAL = frozenset({
    "token_bound", "token_bound_human", "human_if_protected",
    "human_if_rotate", "human_if_overrides", "human_if_governed_or_wildcard",
})
REQUIRED_RULE_KEYS = frozenset({"principal", "roles"})
ARC = ("admin", "reviewer", "contributor")
MAX_JSON_DEPTH = 32
MAX_JSON_NODES = 4096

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


def _p(principal: str = "token_bound", roles: tuple[str, ...] | str = ARC) -> dict[str, Any]:
    return {"principal": principal, "roles": roles}


# Per-event permission table (who may emit which event type/scope); governance properties live in check_invariants.
RULES: dict[tuple[str, str], dict[str, Any]] = {
    ("project.defined", "domain"): _p("human_if_protected", ARC),
    ("requirement.defined", "domain"): _p("human_if_protected", ARC),
    ("decision.recorded", "domain"): _p("human_if_protected", ARC),
    ("entity.created", "domain"): _p("human_if_protected", ARC),
    ("entity.revised", "domain"): _p("human_if_protected", ARC),
    ("status.changed", "domain"): _p("human_if_protected", HR),
    ("conflict.resolved", "domain"): _p("token_bound_human", HR),
    ("approval.recorded", "domain"): _p("human_if_protected", HR),

    ("entity.created", "hold_item"): _p("human_if_governed_or_wildcard", HR),
    ("entity.revised", "hold_item"): _p("token_bound_human", HR),
    ("status.changed", "hold_item"): _p("token_bound_human", HR),
    ("approval.recorded", "hold_item"): _p("token_bound_human", HR),

    ("entity.created", "interface_boundary"): _p("human_if_governed_or_wildcard", HR),
    ("entity.revised", "interface_boundary"): _p("token_bound_human", HR),
    ("status.changed", "interface_boundary"): _p("token_bound_human", HR),
    ("approval.recorded", "interface_boundary"): _p("token_bound_human", HR),

    ("entity.created", "change_request"): _p("human_if_protected", ARC),
    ("entity.revised", "change_request"): _p("token_bound_human", HR),
    ("status.changed", "change_request"): _p("token_bound_human", HR),
    ("approval.recorded", "change_request"): _p("token_bound_human", HR),

    ("entity.created", "rejected_alternative"): _p("human_if_protected", ARC),
    ("entity.revised", "rejected_alternative"): _p("token_bound_human", HR),
    ("status.changed", "rejected_alternative"): _p("token_bound_human", HR),
    ("approval.recorded", "rejected_alternative"): _p("token_bound_human", HR),

    ("entity.created", "missing_input"): _p("human_if_governed_or_wildcard", ARC),
    ("entity.revised", "missing_input"): _p("token_bound_human", HR),
    ("status.changed", "missing_input"): _p("token_bound_human", HR),
    ("approval.recorded", "missing_input"): _p("token_bound_human", HR),

    ("policy.updated", "policy"): _p("token_bound_human", "policy_admins"),
    ("approval.recorded", "policy"): _p("token_bound_human", "policy_admins"),

    ("store.governance_enabled", "store"): _p("token_bound_human", ("admin",)),
    ("principal.revoked", "store"): _p("token_bound_human", ("admin",)),
    ("checkpoint.sealed", "store"): _p("human_if_rotate", HR),
    ("baseline.created", "store"): _p("token_bound_human", HR),
    ("input_set.defined", "store"): _p("human_if_overrides", ARC),
    ("input_set.promoted", "store"): _p("token_bound_human", HR),
    ("waiver.granted", "store"): _p("token_bound_human", HR),
    ("waiver.closed", "store"): _p("token_bound_human", HR),
    ("issue.raised", "store"): _p("token_bound", ARC),
    ("issue.resolved", "store"): _p("human_if_protected", HR),
    ("calc.bound", "store"): _p("token_bound", ARC),
    ("calc.run_recorded", "store"): _p("token_bound", ARC),
    ("calc.retired", "store"): _p("token_bound", HR),
    ("view.defined", "store"): _p("token_bound", ARC),
    ("view.updated", "store"): _p("token_bound", ARC),
    ("suspect.confirmed", "store"): _p("token_bound", HR),
    ("unit.defined", "store"): _p("token_bound", ARC),
    ("calibration.drift_discovered", "store"): _p("token_bound", ARC),
    ("vv.recorded", "store"): _p("token_bound", ARC),
    ("reference.recorded", "store"): _p("token_bound", ARC),
}


def _validate_rules() -> None:
    if set(ALLOWED_PAYLOAD_KEYS.keys()) != EVENT_TYPES:
        raise ValueError("ALLOWED_PAYLOAD_KEYS must match EVENT_TYPES")
    for key, rule in RULES.items():
        if not (isinstance(key, tuple) and len(key) == 2 and key[0] in EVENT_TYPES and key[1] in VALID_SCOPES):
            raise ValueError(f"invalid rule key: {key!r}")
        if set(rule.keys()) != REQUIRED_RULE_KEYS:
            raise ValueError(f"invalid rule keys for {key!r}")
        if rule["principal"] not in VALID_PRINCIPAL:
            raise ValueError(f"unknown principal {rule['principal']!r} in {key!r}")
        roles = rule["roles"]
        if roles != "policy_admins" and not (isinstance(roles, tuple) and roles and all(r in VALID_ROLES for r in roles)):
            raise ValueError(f"invalid roles {roles!r} in {key!r}")


_validate_rules()

# ---------------------------------------------------------------- iterative strict JSON & boundary validator
def _exact_str(val: Any) -> bool:
    return type(val) is str and bool(val) and val == val.strip()


def _is_str_list(val: Any) -> bool:
    return type(val) is list and all(_exact_str(x) for x in val)


def _valid_pattern(pat: Any) -> bool:
    return _exact_str(pat) and not any(c in pat for c in "?[]") and ("*" not in pat or pat == "*" or (pat.endswith("*") and "*" not in pat[:-1]))


def _validate_strict_json(root: Any) -> tuple[bool, str | None]:
    """Iterative (non-recursive) strict JSON validator: exact types, finite floats, str dict keys, bounded depth & size, cycle-safe."""
    stack: list[tuple[Any, int, frozenset[int]]] = [(root, 0, frozenset())]
    nodes = 0
    while stack:
        val, depth, ancestors = stack.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES:
            return False, "json_size_limit_exceeded"
        if depth > MAX_JSON_DEPTH:
            return False, "json_depth_limit_exceeded"
        tv = type(val)
        if tv in (str, int, bool) or val is None:
            continue
        if tv is float:
            if not math.isfinite(val):
                return False, "non_finite_float_forbidden"
            continue
        oid = id(val)
        if oid in ancestors:
            return False, "circular_reference_forbidden"
        next_anc = ancestors | {oid}
        if tv is list:
            for item in val:
                stack.append((item, depth + 1, next_anc))
        elif tv is dict:
            for k, v in val.items():
                if type(k) is not str:
                    return False, "non_str_dict_key_forbidden"
                stack.append((v, depth + 1, next_anc))
        else:
            return False, f"non_json_type:{tv.__name__}"
    return True, None


def _has_key_iter(root: Any, target: str) -> bool:
    stack = [root]
    while stack:
        cur = stack.pop()
        if type(cur) is dict:
            if target in cur:
                return True
            stack.extend(cur.values())
        elif type(cur) is list:
            stack.extend(cur)
    return False


def _has_cand_wrapper_iter(root: Any) -> bool:
    stack = [root]
    while stack:
        cur = stack.pop()
        if type(cur) is dict:
            if "governing_value" in cur and "candidates" in cur:
                return True
            stack.extend(cur.values())
        elif type(cur) is list:
            stack.extend(cur)
    return False


def _norm_principal(principal: Any) -> tuple[Principal | None, list[str]]:
    if principal is None:
        return None, []
    if type(principal) is Principal:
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
    return (None, errs) if errs else (Principal(a, r, pt, asr, pty), [])


def _validate_boundary(event: Any, principal: Any) -> tuple[Principal | None, list[str]]:
    errs: list[str] = []
    p, p_errs = _norm_principal(principal)
    errs.extend(p_errs)
    if type(event) is not dict:
        return p, errs + ["invalid_event_container"]
    ok_json, j_err = _validate_strict_json(event)
    if not ok_json:
        return p, errs + [j_err or "invalid_json"]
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
    if unknown := (set(payload.keys()) - ALLOWED_PAYLOAD_KEYS[ev_type]):
        errs.append(f"unknown_payload_keys:{','.join(sorted(unknown))}")

    # Controlled payload string/int/dict/list checks
    for sk in ("kind", "title", "field", "decision", "approval_ref", "change_request", "change_request_ref", "payload_hash", "revoked_actor", "actor", "party", "extends"):
        if sk in payload and payload[sk] is not None and not _exact_str(payload[sk]):
            errs.append(f"invalid_str_field:{sk}")
    if "status" in payload and payload["status"] is not None:
        if not (_exact_str(payload["status"]) and payload["status"] in VALID_STATUSES):
            errs.append(f"invalid_payload_status:{payload['status']!r}")
        elif event.get("status") is not None and event["status"] != payload["status"]:
            errs.append("conflicting_status_channels")
    if "target_version" in payload and payload["target_version"] is not None:
        if type(payload["target_version"]) is not int or payload["target_version"] < 1:
            errs.append("invalid_target_version")
    for dk in ("data", "field_provenance", "overrides", "entity_versions", "policy"):
        if dk in payload and payload[dk] is not None and type(payload[dk]) is not dict:
            errs.append(f"invalid_dict_field:{dk}")
    for lk in ("tags", "refs", "targets"):
        if lk in payload and payload[lk] is not None and not _is_str_list(payload[lk]):
            errs.append(f"invalid_list_field:{lk}")

    # field_provenance shape + recursive conflict_resolution ban
    fp = payload.get("field_provenance")
    if type(fp) is dict:
        if _has_key_iter(fp, "conflict_resolution"):
            errs.append("embedded_conflict_resolution_forbidden")
        for fk, fv in fp.items():
            if fv is None:
                continue
            if type(fv) is not dict:
                errs.append(f"invalid_field_provenance_entry:{fk}")
            elif "competing" in fv and fv["competing"] is not None and type(fv["competing"]) is not list:
                errs.append(f"invalid_competing_list:{fk}")

    # Policy schema validation & mutual exclusion of approval_ref / change_request_ref
    if ev_type == "policy.updated":
        if payload.get("approval_ref") and payload.get("change_request_ref"):
            errs.append("policy_dual_refs_forbidden")
        pol = payload.get("policy")
        if type(pol) is not dict:
            errs.append("invalid_policy_object")
        else:
            if "mode" in pol and pol["mode"] not in ("off", "warn", "enforce"):
                errs.append("invalid_policy_mode")
            if "policy_admins" in pol:
                pa = pol["policy_admins"]
                if not (_is_str_list(pa) and pa and all(r in VALID_ROLES for r in pa)):
                    errs.append("invalid_policy_admins")
            if "separation_of_duties" in pol:
                sod = pol["separation_of_duties"]
                if type(sod) is not bool and not (type(sod) is dict and all(type(v) is bool for v in sod.values())):
                    errs.append("invalid_policy_sod_schema")

    # Data checks: no pre-wrapped candidates, strict pattern/party/status lists
    data = payload.get("data")
    if type(data) is dict:
        if _has_cand_wrapper_iter(data):
            errs.append("prewrapped_candidate_forbidden")
        if ev_type != "entity.revised" and any(is_cand_envelope(v) for v in data.values()):
            errs.append("candidate_only_allowed_in_entity_revised")
        for k in TIER_DATA_KEYS:
            if k in data and is_cand_envelope(data[k]):
                errs.append(f"tier_key_candidate_forbidden:{k}")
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
        if _has_cand_wrapper_iter(payload["value"]) or is_cand_envelope(payload["value"]):
            errs.append("candidate_forbidden_in_conflict_resolved")

    return p, errs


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


# ---------------------------------------------------------------- invariant-gated evaluator
def _decide_inner(state: Mapping[str, Any], event: Mapping[str, Any], principal: Any) -> Decision:
    p, b_errs = _validate_boundary(event, principal)
    if b_errs:
        return Decision(False, b_errs)
    if p is not None and p.actor in revoked_set(state):
        return Decision(False, [f"revoked_principal:{p.actor}"])

    ev_type, sid, payload = event["type"], event["subject"], event.get("payload") or {}
    scope, before, scope_err = _resolve_scope(state, event)
    if scope_err:
        return Decision(False, [scope_err])
    rule = RULES.get((ev_type, scope))
    if rule is None:
        return Decision(False, [f"default_deny:{ev_type}:{scope}"])

    reasons: list[str] = []
    data = payload.get("data") or {}
    is_create = ev_type in ("project.defined", "entity.created", "requirement.defined", "decision.recorded")

    # Preconditions & immutability
    if is_create and before is not None:
        reasons.append(f"entity_already_exists:{sid}")
    if ev_type == "input_set.defined" and sid in (state.get("input_sets") or {}):
        reasons.append(f"input_set_already_exists:{sid}")
    if ev_type == "input_set.promoted" and sid not in (state.get("input_sets") or {}):
        reasons.append(f"unknown_input_set:{sid}")
    if ev_type == "baseline.created" and sid in (state.get("baselines") or {}):
        reasons.append(f"baseline_already_exists:{sid}")
    if ev_type == "waiver.closed" and sid not in (state.get("waivers") or {}):
        reasons.append(f"unknown_waiver:{sid}")
    if scope in SPECIAL_ENTITY_KINDS and any(is_cand_envelope(v) for v in data.values()):
        reasons.append("candidate_forbidden_on_governed_kind")
    if ev_type == "entity.created" and scope == "interface_boundary" and data.get("parties") is None:
        reasons.append("interface_requires_two_distinct_parties")
    if ev_type == "entity.revised" and scope == "interface_boundary" and "parties" in data and data["parties"] is None:
        reasons.append("interface_requires_two_distinct_parties")
    if ev_type == "entity.created" and scope == "change_request":
        if str(data.get("cr_status") or "").lower() == "approved" and not (p and p.assurance == "token_bound" and p.principal_type == "human" and p.role in HR):
            reasons.append("human_required_for_approved_cr")

    # Per-event permission rules
    allowed_roles = policy_admins(state) if rule["roles"] == "policy_admins" else rule["roles"]
    if p is None or p.role not in allowed_roles:
        reasons.append(f"role_denied:{p.role if p else None}")
    pr = rule["principal"]
    pure_cand = is_pure_candidate_revision(before, event)
    if p is None or p.assurance != "token_bound":
        reasons.append("token_bound_required")
    elif pr == "token_bound_human" and p.principal_type != "human":
        reasons.append("human_principal_required")
    elif pr == "human_if_rotate" and payload.get("archive_segment") and p.principal_type != "human":
        reasons.append("human_required_for_rotate")
    elif pr == "human_if_overrides" and payload.get("overrides") and (p.principal_type != "human" or p.role not in HR):
        reasons.append("human_reviewer_required_for_overrides")
    elif pr == "human_if_governed_or_wildcard":
        pats = list(data.get("blocks") or []) + list(data.get("controlled_targets") or []) + list(data.get("scope_targets") or []) + list(data.get("affects") or [])
        has_wild = any("*" in x for x in pats) or (scope == "missing_input" and not pats)
        if scope == "missing_input":
            if has_wild and (p.principal_type != "human" or p.role not in HR):
                reasons.append("human_required_for_wildcard_missing_input")
        elif (state.get("governance_enabled") or has_wild) and p.principal_type != "human":
            reasons.append("human_required_for_governed_creation")
    elif pr == "human_if_protected" and not pure_cand:
        if ev_type == "approval.recorded" and (is_tier_protected(before) or bool(controlling_interfaces(state, sid))):
            if p.principal_type != "human" or p.role not in HR:
                reasons.append("human_required_for_protected_entity")

    if reasons:
        return Decision(False, reasons)

    # Speculative transition + after-state invariant gate
    after = apply_event(state, event, p)
    inv_reasons = check_invariants(state, after, event, p)
    return Decision(len(inv_reasons) == 0, inv_reasons)


def decide(
    state: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Principal | Mapping[str, Any] | None,
) -> Decision:
    """Pure fail-closed governance gate. Never raises; any internal error becomes Decision(False, ['internal_error'])."""
    try:
        return _decide_inner(state, event, principal)
    except Exception:
        return Decision(False, ["internal_error"])


def decide_batch(
    state: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    principals: Sequence[Principal | Mapping[str, Any] | None],
) -> tuple[Decision, dict[str, Any]]:
    """Evaluate a batch sequentially against evolving state. Atomic: any denial rejects the batch."""
    try:
        if len(events) != len(principals):
            return Decision(False, ["batch_length_mismatch"]), dict(state)
        cur = copy.deepcopy(dict(state))
        for idx, (ev, pr) in enumerate(zip(events, principals)):
            dec = decide(cur, ev, pr)
            if not dec.allow:
                return Decision(False, [f"batch[{idx}]:{r}" for r in dec.reasons]), dict(state)
            cur = apply_event(cur, ev, pr)
        return Decision(True, []), cur
    except Exception:
        return Decision(False, ["internal_error"]), dict(state)
