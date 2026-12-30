"""After-state governance invariant checker for the clean-room kernel.

Checks all governance invariants on the diff between `before` and `after`
states, regardless of which event caused the transition. Also provides the
single shared approval selector used by `apply_event` and `check_invariants`.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Sequence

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
CLOSED_CR_STATUSES = frozenset({"rejected", "closed", "cancelled", "withdrawn"})
VALID_STATUSES = frozenset({"Preliminary", "Calculated", "Verified"})
VALID_ROLES = frozenset({"admin", "reviewer", "contributor", "observer", "system"})
HR = ("admin", "reviewer")


def canonical_payload_hash(event: Mapping[str, Any]) -> str:
    """SHA-256 over canonical strict JSON (no NaN, sorted keys, exact types)."""
    p = dict(event.get("payload") or {}) if type(event.get("payload")) is dict else {}
    for k in ("change_request", "change_request_ref", "approval_ref"):
        p.pop(k, None)
    body = {"type": event.get("type"), "subject": event.get("subject"), "status": event.get("status"), "payload": p}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _valid_pat(pat: Any) -> bool:
    return type(pat) is str and bool(pat) and pat == pat.strip() and not any(c in pat for c in "?[]") and ("*" not in pat or pat == "*" or (pat.endswith("*") and "*" not in pat[:-1]))


def matches_any(target: str, patterns: Sequence[str]) -> bool:
    return any(_valid_pat(pat) and (pat == "*" or pat == target or (pat.endswith("*") and target.startswith(pat[:-1]))) for pat in patterns)


def _is_cand_wrapper(val: Any) -> bool:
    return type(val) is dict and "governing_value" in val and "candidates" in val


def _unwrap(val: Any) -> Any:
    return val["governing_value"] if _is_cand_wrapper(val) else val


def _gov_data(ent: Mapping[str, Any] | None) -> dict[str, Any]:
    if not ent:
        return {}
    out: dict[str, Any] = {}
    for k, v in (ent.get("data") or {}).items():
        if _is_cand_wrapper(v):
            if v["governing_value"] is not None:
                out[k] = v["governing_value"]
        else:
            out[k] = v
    return out


def _ent_snap(ent: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not ent:
        return None
    return {
        "status": ent.get("status"), "title": ent.get("title"),
        "tags": list(ent.get("tags") or []), "refs": list(ent.get("refs") or []),
        "data": _gov_data(ent), "field_provenance": ent.get("field_provenance") or {},
    }


def is_tier_protected(ent: Mapping[str, Any] | None) -> bool:
    if not ent:
        return False
    d = ent.get("data") or {}
    for k in TIER_DATA_KEYS:
        if k in d:
            u = _unwrap(d[k])
            if (k in ("safety_critical", "commercial_commitment") and u is True) or (type(u) is str and u.lower() in HUMAN_REQUIRED_TIERS):
                return True
    return any(type(t) is str and t.lower() in HUMAN_REQUIRED_TIERS for t in (ent.get("tags") or ()))


def is_field_conflicted(meta: Any) -> bool:
    return isinstance(meta, Mapping) and (str(meta.get("kind") or "").lower() == "conflicted" or bool(meta.get("competing")))


def revoked_set(state: Mapping[str, Any]) -> set[str]:
    r = state.get("revoked_principals")
    return set(r.keys()) if isinstance(r, Mapping) else set(r or ())


def policy_admins(state: Mapping[str, Any]) -> tuple[str, ...]:
    pol = state.get("policy")
    pa = pol.get("policy_admins") if isinstance(pol, Mapping) else None
    return tuple(str(r) for r in pa) if (type(pa) is list and pa) else ("admin",)


def effective_input_set_overrides(state: Mapping[str, Any], sid: str, extra_def: Mapping[str, Any] | None = None) -> tuple[dict[str, Any], bool]:
    """Cycle-safe resolution of input_set `extends` inheritance chain -> (merged_overrides, ok)."""
    isets = state.get("input_sets") or {}
    chain: list[Mapping[str, Any]] = []
    seen: set[str] = set()
    cur_id: str | None = sid
    cur_obj: Mapping[str, Any] | None = extra_def if extra_def is not None else isets.get(sid)
    while cur_obj is not None:
        if cur_id in seen:
            return {}, False
        seen.add(cur_id)
        chain.append(cur_obj)
        parent = cur_obj.get("extends")
        if not parent:
            break
        if type(parent) is not str or parent not in isets:
            return {}, False
        cur_id, cur_obj = parent, isets[parent]
    merged: dict[str, Any] = {}
    for item in reversed(chain):
        ov = item.get("overrides")
        if type(ov) is dict:
            merged.update(ov)
    return merged, True


def open_holds_for(state: Mapping[str, Any], target: str, exclude_self: bool = True) -> list[str]:
    return [
        eid for eid, ent in (state.get("entities") or {}).items()
        if (not exclude_self or eid != target) and ent.get("kind") == "hold_item"
        and str((ent.get("data") or {}).get("hold_status", "open")).lower() not in ("closed", "released")
        and matches_any(target, (ent.get("data") or {}).get("blocks") or [])
    ]


def open_missing_inputs_for(state: Mapping[str, Any], target: str) -> list[str]:
    hits: list[str] = []
    for eid, ent in (state.get("entities") or {}).items():
        if ent.get("kind") != "missing_input":
            continue
        d = ent.get("data") or {}
        if str(d.get("missing_status", "open")).lower() in ("resolved", "closed"):
            continue
        scope = list(d.get("blocks") or []) + list(d.get("affects") or []) + list(d.get("scope_targets") or []) or ["*"]
        if eid == target or matches_any(target, scope):
            hits.append(eid)
    return hits


def controlling_interfaces(state: Mapping[str, Any], target: str) -> list[dict[str, Any]]:
    return [
        ent for ent in (state.get("entities") or {}).values()
        if ent.get("id") != target and ent.get("kind") == "interface_boundary"
        and matches_any(target, list((ent.get("data") or {}).get("controlled_targets") or []) + list((ent.get("data") or {}).get("scope_targets") or []))
    ]


def find_dual_party_approvals(
    state: Mapping[str, Any], iface: Mapping[str, Any], target_id: str,
    target_ver: int | None, ev_hash: str, cr_id: str | None,
) -> list[str] | None:
    """Select exact unconsumed approvals covering all interface parties, bound to target, version, payload_hash, party_actors/roles, and non-rejected CR."""
    idata = iface.get("data") or {}
    req_parties = list(dict.fromkeys(x for x in (idata.get("parties") or []) if type(x) is str and x))
    if len(req_parties) < 2:
        return None
    p_actors = idata.get("party_actors") if type(idata.get("party_actors")) is dict else {}
    p_roles = idata.get("party_roles") if type(idata.get("party_roles")) is dict else {}
    revoked, consumed = revoked_set(state), set(state.get("consumed_approvals") or ())
    cr_ent = (state.get("entities") or {}).get(cr_id) if cr_id else None
    if cr_id:
        if not cr_ent or cr_ent.get("kind") != "change_request":
            return None
        if str((cr_ent.get("data") or {}).get("cr_status") or "").lower() in CLOSED_CR_STATUSES:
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


def find_policy_sod_approval(state: Mapping[str, Any], event: Mapping[str, Any], actor: str | None) -> tuple[str | None, str | None]:
    """Return (approval_event_id, used_cr_id) for policy SoD, or (None, None)."""
    if not actor:
        return None, None
    payload = event.get("payload") or {}
    ev_hash = canonical_payload_hash(event)
    admins, revoked, consumed = policy_admins(state), revoked_set(state), set(state.get("consumed_approvals") or ())
    ap_ref, p_cr_ref = payload.get("approval_ref"), payload.get("change_request_ref")
    if ap_ref:
        for ap in (state.get("approvals") or []):
            if (ap.get("event_id") == ap_ref and ap_ref not in consumed
                    and ap.get("subject") == "policy.authority" and ap.get("decision") == "approved"
                    and ap.get("principal_type") == "human" and ap.get("actor_assurance") == "token_bound"
                    and ap.get("actor") not in revoked and ap.get("role") in admins
                    and ap.get("actor") != actor and ap.get("payload_hash") == ev_hash):
                return ap_ref, None
    elif p_cr_ref and p_cr_ref not in set(state.get("consumed_policy_crs") or ()):
        cr_ent = (state.get("entities") or {}).get(p_cr_ref)
        if cr_ent and cr_ent.get("kind") == "change_request":
            if str((cr_ent.get("data") or {}).get("cr_status") or "").lower() in CLOSED_CR_STATUSES:
                return None, None
            cr_tgts = list((cr_ent.get("data") or {}).get("affected_targets") or (cr_ent.get("data") or {}).get("targets") or [])
            if "policy.authority" in cr_tgts:
                for ap in (state.get("approvals") or []):
                    eid = ap.get("event_id")
                    if (eid and eid not in consumed and ap.get("subject") == p_cr_ref
                            and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                            and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in revoked
                            and ap.get("role") in admins and ap.get("actor") != actor
                            and "policy.authority" in (ap.get("approved_targets") or [])
                            and ap.get("cr_version") == cr_ent.get("version")
                            and ap.get("payload_hash") == ev_hash):
                        return eid, p_cr_ref
    return None, None


def collect_approvals_for_event(state: Mapping[str, Any], event: Mapping[str, Any], actor: str | None) -> tuple[list[str], str | None]:
    """Collect approval event_ids (and optional policy CR id) to consume when applying event."""
    t, sid, payload = event["type"], event["subject"], event.get("payload") or {}
    ev_hash = canonical_payload_hash(event)
    cr_ref = payload.get("change_request") or payload.get("change_request_ref")
    b_ents = state.get("entities") or {}
    before = b_ents.get(sid)
    used: list[str] = []

    if t == "policy.updated":
        cur_pol = state.get("policy")
        sod = cur_pol.get("separation_of_duties") if isinstance(cur_pol, Mapping) else False
        if (sod is True) or (isinstance(sod, Mapping) and bool(sod.get("policy_update"))):
            ap_id, used_cr = find_policy_sod_approval(state, event, actor)
            if ap_id:
                return [ap_id], used_cr
        return [], None

    if t in ("input_set.defined", "input_set.promoted"):
        ov, ok = effective_input_set_overrides(state, sid, payload if t == "input_set.defined" else None)
        if ok:
            for tid in ov:
                tgt = b_ents.get(tid)
                for iface in controlling_interfaces(state, tid):
                    aps = find_dual_party_approvals(state, iface, tid, tgt.get("version") if tgt else None, ev_hash, cr_ref)
                    if aps:
                        used.extend(aps)
        return used, None

    if t in ("entity.revised", "status.changed", "conflict.resolved", "issue.resolved"):
        if before and before.get("kind") == "interface_boundary":
            if t == "status.changed" or (t == "entity.revised" and any(k in (payload.get("data") or {}) for k in BOUNDARY_PROTECTED_KEYS)):
                aps = find_dual_party_approvals(state, before, sid, before.get("version"), ev_hash, cr_ref)
                if aps:
                    used.extend(aps)
        for iface in controlling_interfaces(state, sid):
            aps = find_dual_party_approvals(state, iface, sid, before.get("version") if before else None, ev_hash, cr_ref)
            if aps:
                used.extend(aps)
    return used, None


def _is_tok_human(p: Any, roles: Sequence[str] | None = None) -> bool:
    return bool(p and p.assurance == "token_bound" and p.principal_type == "human" and (roles is None or p.role in roles))


# ---------------------------------------------------------------- after-state invariant gate
def check_invariants(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    event: Mapping[str, Any],
    p: Any,
) -> list[str]:
    """Check every governance invariant on the diff (before -> after), regardless of event channel."""
    reasons: list[str] = []
    t, sid, payload = event["type"], event["subject"], event.get("payload") or {}
    b_ents, a_ents = before.get("entities") or {}, after.get("entities") or {}
    b_ent, a_ent = b_ents.get(sid), a_ents.get(sid)
    ev_hash = canonical_payload_hash(event)
    cr_ref = payload.get("change_request") or payload.get("change_request_ref")
    c_before, c_after = set(before.get("consumed_approvals") or ()), set(after.get("consumed_approvals") or ())

    # 1. Governed mode irreversibility
    if before.get("governance_enabled") and not after.get("governance_enabled"):
        reasons.append("governance_mode_downgraded")

    # 2. Entity-level diff checks (catches ALL channels: status, holds, dual-party, tiers, conflicts, missing inputs, self-verify)
    for eid in sorted(set(b_ents.keys()) | set(a_ents.keys())):
        be, ae = b_ents.get(eid), a_ents.get(eid)
        snap_b, snap_a = _ent_snap(be), _ent_snap(ae)
        pure_cand = (eid == sid and t == "entity.revised" and be is not None
                     and not any(k in payload and payload[k] is not None for k in ("title", "tags", "refs", "field_provenance"))
                     and (event.get("status") is None or event.get("status") == be.get("status"))
                     and type(payload.get("data")) is dict and bool(payload.get("data"))
                     and all(type(v) is dict and v.get("posture") == "candidate" and "value" in v for v in payload["data"].values()))
        changed = (snap_b != snap_a) or (eid == sid and t in ("entity.revised", "status.changed", "conflict.resolved") and not pure_cand)

        # Closed status vocabulary on every resulting entity
        if ae is not None and ae.get("status") not in VALID_STATUSES:
            reasons.append(f"invalid_after_status:{eid}:{ae.get('status')!r}")

        # Single path to status changes & Verified
        if be is None and ae is not None and ae.get("status") == "Verified":
            reasons.append(f"verified_only_via_status_changed:{eid}")
        if be is not None and ae is not None and be.get("status") != ae.get("status"):
            if t != "status.changed":
                reasons.append(f"status_change_only_via_status_changed:{eid}")
            elif p.role not in HR:
                reasons.append(f"status_change_role_denied:{p.role}")

        # Tier protection & no candidate-wrapping of tier keys
        if ae is not None:
            for k in TIER_DATA_KEYS:
                if _is_cand_wrapper((ae.get("data") or {}).get(k)):
                    reasons.append(f"tier_key_candidate_wrapped:{eid}:{k}")
        if changed and (is_tier_protected(be) or is_tier_protected(ae)):
            if not _is_tok_human(p, HR):
                reasons.append(f"tier_protection_human_required:{eid}")

        # Open holds block governing mutations (and hold scope protected)
        if changed:
            if be is not None and be.get("kind") == "hold_item" and not _is_tok_human(p, HR):
                reasons.append(f"hold_scope_protected:{eid}")
            if bh := open_holds_for(before, eid, exclude_self=True):
                reasons.append(f"hold_blocks_write:{eid}:{','.join(bh)}")

        # Interface boundaries: party validation, boundary edit protection, Verified sign-offs, and controlled targets
        if ae is not None and ae.get("kind") == "interface_boundary" and (be is None or changed):
            parties = (ae.get("data") or {}).get("parties") or []
            if len(set(parties)) < 2:
                reasons.append(f"interface_requires_two_distinct_parties:{eid}")
            kp = before.get("known_parties")
            if kp is not None and any(x not in kp for x in parties):
                reasons.append(f"unknown_interface_party:{eid}")
            for pm_k in ("party_actors", "party_roles"):
                pm = (ae.get("data") or {}).get(pm_k)
                if type(pm) is dict and any(k not in parties for k in pm):
                    reasons.append(f"unknown_party_in_{pm_k}:{eid}")
            if be is not None and changed:
                if not _is_tok_human(p, HR):
                    reasons.append(f"interface_mutated_by_non_human:{eid}")
                old_d, new_d = be.get("data") or {}, ae.get("data") or {}
                if any(old_d.get(k) != new_d.get(k) for k in BOUNDARY_PROTECTED_KEYS):
                    aps = find_dual_party_approvals(before, be, eid, be.get("version"), ev_hash, cr_ref)
                    if not aps or not all(a in c_after and a not in c_before for a in aps):
                        reasons.append(f"dual_party_boundary_edit_required:{eid}")
            if ae.get("status") == "Verified" and (be is None or be.get("status") != "Verified"):
                if be is None:
                    reasons.append(f"verified_interface_requires_signoffs:{eid}")
                else:
                    aps = find_dual_party_approvals(before, be, eid, be.get("version"), ev_hash, cr_ref)
                    if not aps or not all(a in c_after and a not in c_before for a in aps):
                        reasons.append(f"verified_interface_requires_signoffs:{eid}")

        if changed:
            for iface in controlling_interfaces(before, eid):
                if be is None and (ae is None or ae.get("status") != "Verified"):
                    continue
                aps = find_dual_party_approvals(before, iface, eid, be.get("version") if be else None, ev_hash, cr_ref)
                if not aps or not all(a in c_after and a not in c_before for a in aps):
                    reasons.append(f"dual_party_approval_required:{iface['id']}:{eid}")

        # Open conflicts: preserve competing[] append-only & kind=="conflicted", separate human conflict.resolved
        if be is not None and ae is not None:
            bfp, afp = be.get("field_provenance") or {}, ae.get("field_provenance") or {}
            for fk, bm in bfp.items():
                if not is_field_conflicted(bm):
                    continue
                am = afp.get(fk)
                val_changed = _unwrap((be.get("data") or {}).get(fk)) != _unwrap((ae.get("data") or {}).get(fk))
                if not is_field_conflicted(am) or val_changed:
                    if not (t == "conflict.resolved" and sid == eid and payload.get("field") == fk and _is_tok_human(p, HR)):
                        reasons.append(f"conflict_flattening_blocked:{eid}:{fk}")
                else:
                    if str(bm.get("kind") or "").lower() == "conflicted" and str(am.get("kind") or "").lower() != "conflicted":
                        reasons.append(f"conflict_kind_downgrade_blocked:{eid}:{fk}")
                    old_comp = list(bm.get("competing") or [])
                    new_comp = list(am.get("competing") or [])
                    if not all(item in new_comp for item in old_comp):
                        reasons.append(f"conflict_competing_append_only:{eid}:{fk}")

        # After-state Verified checks (open conflict OR open missing input blocks Verified)
        if ae is not None and ae.get("status") == "Verified" and (be is None or changed):
            if any(is_field_conflicted(m) for m in (ae.get("field_provenance") or {}).values()):
                reasons.append(f"verified_blocked_by_open_conflict:{eid}")
            if bmi := open_missing_inputs_for(after, eid):
                reasons.append(f"verified_blocked_by_open_missing_input:{eid}:{','.join(bmi)}")

        # Agent self-verification using FULL unreviewed author history (no laundering!)
        if be is not None and ae is not None and ae.get("status") == "Verified" and be.get("status") != "Verified":
            if p.principal_type == "agent":
                unrev = set(be.get("unreviewed_actors") or ())
                if be.get("last_actor"):
                    unrev.add(be["last_actor"])
                if p.actor in unrev:
                    reasons.append(f"agent_self_verification_forbidden:{eid}:{p.actor}")

    # 3. Event-specific state checks (approvals, conflicts, issues, input_sets, baselines, waivers, policy)
    if t == "conflict.resolved":
        fld = payload.get("field")
        if not b_ent or not is_field_conflicted((b_ent.get("field_provenance") or {}).get(fld)):
            reasons.append(f"conflict_not_open:{fld}")

    if t == "approval.recorded":
        if sid != "policy.authority":
            if bh := open_holds_for(before, sid, exclude_self=True):
                reasons.append(f"hold_blocks_approval:{sid}:{','.join(bh)}")
            if p.principal_type == "agent" and b_ent is not None:
                unrev = set(b_ent.get("unreviewed_actors") or ())
                if b_ent.get("last_actor"):
                    unrev.add(b_ent["last_actor"])
                if p.actor in unrev:
                    reasons.append(f"agent_self_approval_forbidden:{sid}:{p.actor}")

    if t == "issue.resolved":
        if bh := open_holds_for(before, sid, exclude_self=True):
            reasons.append(f"hold_blocks_write:{sid}:{','.join(bh)}")
        if is_tier_protected(b_ent) and not _is_tok_human(p, HR):
            reasons.append(f"tier_protection_human_required:{sid}")
        for iface in controlling_interfaces(before, sid):
            aps = find_dual_party_approvals(before, iface, sid, b_ent.get("version") if b_ent else None, ev_hash, cr_ref)
            if not aps or not all(a in c_after and a not in c_before for a in aps):
                reasons.append(f"dual_party_approval_required:{iface['id']}:{sid}")

    if t in ("input_set.defined", "input_set.promoted"):
        ov, ok = effective_input_set_overrides(before, sid, payload if t == "input_set.defined" else None)
        if not ok:
            reasons.append(f"invalid_input_set_extends:{sid}")
        else:
            if ov and not _is_tok_human(p, HR):
                reasons.append("human_reviewer_required_for_overrides")
            for ov_id in ov:
                if bh := open_holds_for(before, ov_id, exclude_self=False):
                    reasons.append(f"hold_blocks_override:{ov_id}:{','.join(bh)}")
                if is_tier_protected(b_ents.get(ov_id)) and not _is_tok_human(p, HR):
                    reasons.append(f"human_required_for_tier_override:{ov_id}")
                for iface in controlling_interfaces(before, ov_id):
                    tgt = b_ents.get(ov_id)
                    aps = find_dual_party_approvals(before, iface, ov_id, tgt.get("version") if tgt else None, ev_hash, cr_ref)
                    if not aps or not all(a in c_after and a not in c_before for a in aps):
                        reasons.append(f"dual_party_approval_required:{iface['id']}:{ov_id}")

    if t == "baseline.created":
        ev_vers = payload.get("entity_versions")
        if ev_vers is not None:
            for tid, ver in ev_vers.items():
                if tid not in b_ents:
                    reasons.append(f"baseline_unknown_entity:{tid}")
                elif type(ver) is not int or ver < 1:
                    reasons.append(f"baseline_invalid_version:{tid}")
        targets = list((ev_vers or {}).keys()) or list(b_ents.keys()) or ["*"]
        for tid in targets:
            if bh := open_holds_for(before, tid, exclude_self=False):
                reasons.append(f"hold_blocks_baseline:{tid}:{','.join(bh)}")
                break
            if bmi := open_missing_inputs_for(before, tid):
                reasons.append(f"baseline_blocked_by_missing_input:{tid}:{','.join(bmi)}")
                break

    if t == "waiver.granted":
        for tid in (payload.get("targets") or []):
            if bh := open_holds_for(before, tid, exclude_self=False):
                reasons.append(f"hold_blocks_target:{tid}:{','.join(bh)}")

    if before.get("policy") != after.get("policy") or len(after.get("policy_history") or []) > len(before.get("policy_history") or []):
        cur_pol = before.get("policy")
        sod = cur_pol.get("separation_of_duties") if isinstance(cur_pol, Mapping) else False
        if (sod is True) or (isinstance(sod, Mapping) and bool(sod.get("policy_update"))):
            ap_id, _ = find_policy_sod_approval(before, event, p.actor)
            if not ap_id or ap_id in c_before or ap_id not in c_after:
                reasons.append("policy_sod_approval_required")

    return reasons
