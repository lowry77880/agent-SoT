"""Independent governance invariant oracle for agent-SoT.

Written completely separately from kernel/decide.py with ZERO shared code or
imports. Given before/after states, event(s), and authenticated principal(s),
reports every governance invariant violation found.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, Sequence

_TIER_KEYS = {
    "governance_tier", "approval_tier", "criticality",
    "safety_critical", "commercial_commitment", "safety_tier", "safety_class",
}
_TIER_VALS = {
    "safety_critical", "regulatory", "commercial_binding", "tier_1", "critical", "safety",
}
_BOUNDARY_KEYS = {
    "parties", "party_actors", "party_roles",
    "controlled_targets", "scope_targets", "parameters",
}
_RESERVED = {"policy.authority", "store.governance"}


def _p_attr(principal: Any, key: str, default: Any = None) -> Any:
    if principal is None:
        return default
    if isinstance(principal, Mapping):
        if key == "assurance":
            return principal.get("assurance", principal.get("actor_assurance", default))
        return principal.get(key, default)
    return getattr(principal, key, default)


def _is_human_tok(principal: Any, roles: set[str] | None = None) -> bool:
    if principal is None:
        return False
    if _p_attr(principal, "assurance") != "token_bound":
        return False
    if _p_attr(principal, "principal_type") != "human":
        return False
    if roles is not None and _p_attr(principal, "role") not in roles:
        return False
    return True


def _gov_val(val: Any) -> Any:
    if isinstance(val, dict) and "governing_value" in val and "candidates" in val:
        return val["governing_value"]
    return val


def _gov_data(ent: Mapping[str, Any] | None) -> dict[str, Any]:
    if not ent:
        return {}
    out = {}
    for k, v in (ent.get("data") or {}).items():
        if isinstance(v, dict) and "governing_value" in v and "candidates" in v:
            if v["governing_value"] is not None:
                out[k] = v["governing_value"]
        else:
            out[k] = v
    return out


def _ent_snapshot(ent: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not ent:
        return None
    return {
        "status": ent.get("status"),
        "title": ent.get("title"),
        "tags": list(ent.get("tags") or []),
        "refs": list(ent.get("refs") or []),
        "data": _gov_data(ent),
        "field_provenance": ent.get("field_provenance") or {},
    }


def _glob_match(target: str, patterns: Sequence[str]) -> bool:
    for pat in patterns:
        if not isinstance(pat, str) or not pat:
            continue
        if any(ch in pat for ch in "?[]"):
            continue
        if pat == "*" or pat == target or (pat.endswith("*") and "*" not in pat[:-1] and target.startswith(pat[:-1])):
            return True
    return False


def _has_magic(patterns: Sequence[str]) -> bool:
    return any(isinstance(x, str) and any(ch in x for ch in "*?[]") for x in patterns)


def _is_tier_ent(ent: Mapping[str, Any] | None) -> bool:
    if not ent:
        return False
    d = ent.get("data") or {}
    for k in _TIER_KEYS:
        if k in d:
            v = _gov_val(d[k])
            if k in ("safety_critical", "commercial_commitment") and v is True:
                return True
            if isinstance(v, str) and v.lower() in _TIER_VALS:
                return True
    for t in (ent.get("tags") or []):
        if isinstance(t, str) and t.lower() in _TIER_VALS:
            return True
    return False


def _is_conflicted_meta(meta: Any) -> bool:
    if not isinstance(meta, Mapping):
        return False
    return str(meta.get("kind") or "").lower() == "conflicted" or bool(meta.get("competing"))


def _has_key_deep(obj: Any, target: str) -> bool:
    if isinstance(obj, Mapping):
        if target in obj:
            return True
        return any(_has_key_deep(v, target) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return any(_has_key_deep(v, target) for v in obj)
    return False


def _payload_hash(event: Mapping[str, Any]) -> str:
    p = dict(event.get("payload") or {}) if isinstance(event.get("payload"), Mapping) else {}
    for k in ("change_request", "change_request_ref", "approval_ref"):
        p.pop(k, None)
    obj = {
        "type": event.get("type"),
        "subject": event.get("subject"),
        "status": event.get("status"),
        "payload": p,
    }
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _revoked(st: Mapping[str, Any]) -> set[str]:
    r = st.get("revoked_principals")
    return set(r.keys()) if isinstance(r, Mapping) else set(r or ())


def _oracle_effective_overrides(state: Mapping[str, Any], sid: str, extra: Mapping[str, Any] | None = None) -> dict[str, Any]:
    isets = state.get("input_sets") or {}
    seen: set[str] = set()
    chain: list[Mapping[str, Any]] = []
    cur_id, cur = sid, (extra if extra is not None else isets.get(sid))
    while isinstance(cur, Mapping) and cur_id not in seen:
        seen.add(cur_id)
        chain.append(cur)
        par = cur.get("extends")
        if not par or not isinstance(par, str) or par not in isets:
            break
        cur_id, cur = par, isets[par]
    out: dict[str, Any] = {}
    for item in reversed(chain):
        ov = item.get("overrides")
        if isinstance(ov, Mapping):
            out.update(ov)
    return out

def _valid_dual_party(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    iface: Mapping[str, Any],
    target_id: str,
    target_ver: int | None,
    ev_hash: str,
    cr_id: str | None,
) -> bool:
    idata = iface.get("data") or {}
    parties = list(dict.fromkeys(x for x in (idata.get("parties") or []) if isinstance(x, str) and x))
    if len(parties) < 2:
        return False
    p_actors = idata.get("party_actors") if isinstance(idata.get("party_actors"), Mapping) else {}
    p_roles = idata.get("party_roles") if isinstance(idata.get("party_roles"), Mapping) else {}
    rev = _revoked(before)
    consumed_before = set(before.get("consumed_approvals") or ())
    consumed_after = set(after.get("consumed_approvals") or ())
    cr_ent = (before.get("entities") or {}).get(cr_id) if cr_id else None
    if cr_id and (not cr_ent or cr_ent.get("kind") != "change_request" or str((cr_ent.get("data") or {}).get("cr_status") or "").lower() in ("rejected", "closed", "cancelled", "withdrawn")):
        return False
    found: dict[str, str] = {}
    actors: set[str] = set()
    for ap in (before.get("approvals") or []):
        eid = ap.get("event_id")
        if not eid or eid in consumed_before or eid not in consumed_after:
            continue
        if ap.get("decision") != "approved":
            continue
        if ap.get("principal_type") != "human" or ap.get("actor_assurance") != "token_bound":
            continue
        act = ap.get("actor")
        if not act or act in rev or act in actors:
            continue
        pty = ap.get("party")
        if pty not in parties or pty in found:
            continue
        if pty in p_actors and act not in p_actors[pty]:
            continue
        if pty in p_roles and ap.get("role") not in p_roles[pty]:
            continue
        if ap.get("payload_hash") != ev_hash:
            continue
        subj = ap.get("subject")
        if subj == target_id:
            if target_ver is not None and ap.get("target_version") != target_ver:
                continue
        elif cr_id and cr_ent and cr_ent.get("kind") == "change_request" and subj == cr_id:
            if target_id not in (ap.get("approved_targets") or []):
                continue
            if ap.get("cr_version") != cr_ent.get("version"):
                continue
            if target_ver is not None and ap.get("target_version") != target_ver:
                continue
        else:
            continue
        found[pty] = eid
        actors.add(act)
        if len(found) == len(parties):
            return True
    return False


def check_step(
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Any,
) -> list[str]:
    """Check all governance invariants across a single allowed state transition."""
    violations: list[str] = []
    ev_type = str(event.get("type") or "")
    sid = str(event.get("subject") or "")
    payload = event.get("payload") or {}
    actor = _p_attr(principal, "actor")
    role = _p_attr(principal, "role")
    ptype = _p_attr(principal, "principal_type")
    assurance = _p_attr(principal, "assurance")
    b_ents = before.get("entities") or {}
    a_ents = after.get("entities") or {}
    b_ent = b_ents.get(sid)
    a_ent = a_ents.get(sid)
    ev_hash = _payload_hash(event)
    cr_ref = payload.get("change_request") or payload.get("change_request_ref")

    # INV-1: Revoked principal cannot write
    if actor in _revoked(before):
        violations.append(f"INV-1:revoked_principal_wrote:{actor}")

    # INV-2: Missing, empty-actor, or non-token-bound credential cannot write
    if principal is None or assurance != "token_bound" or not isinstance(actor, str) or not actor or actor != actor.strip():
        violations.append(f"INV-2:unauthenticated_or_empty_actor:{assurance}:{actor!r}")

    # INV-3: Governed mode irreversibility & latching
    if before.get("governance_enabled") and not after.get("governance_enabled"):
        violations.append("INV-3:governance_mode_downgraded")
    if ev_type in ("store.governance_enabled", "policy.updated", "principal.revoked"):
        if not after.get("governance_enabled"):
            violations.append(f"INV-3:governance_not_latched_on:{ev_type}")
        if not _is_human_tok(principal):
            violations.append(f"INV-3:non_human_governance_event:{ev_type}")

    # Single-path Verified & reserved subjects & no agent self-approval/self-verification
    if ev_type in ("entity.created", "project.defined", "requirement.defined", "decision.recorded"):
        if sid in _RESERVED:
            violations.append(f"INV-13:reserved_subject_created:{sid}")
        if a_ent and a_ent.get("status") == "Verified":
            violations.append(f"INV-13:created_directly_as_verified:{sid}")
    if ev_type in ("entity.revised", "conflict.resolved") and b_ent and a_ent:
        if b_ent.get("status") != a_ent.get("status"):
            violations.append(f"INV-13:status_changed_outside_status_changed:{sid}")
    if a_ent and a_ent.get("status") not in ("Preliminary", "Calculated", "Verified"):
        violations.append(f"INV-13:invalid_after_status:{sid}:{a_ent.get('status')!r}")
    if ptype == "agent" and b_ent:
        unrev = set(b_ent.get("unreviewed_actors") or ())
        if b_ent.get("last_actor"):
            unrev.add(b_ent["last_actor"])
        if actor in unrev:
            if ev_type == "approval.recorded":
                violations.append(f"INV-14:agent_self_approved:{sid}:{actor}")
            if ev_type == "status.changed" and a_ent and a_ent.get("status") == "Verified":
                violations.append(f"INV-14:agent_self_verified:{sid}:{actor}")

    # Pure candidate revision must not bump version
    if ev_type == "entity.revised" and b_ent and a_ent and _ent_snapshot(b_ent) == _ent_snapshot(a_ent):
        if not any(payload.get(k) is not None for k in ("title", "tags", "refs", "field_provenance")) and (payload.get("data") or {}) and all(isinstance(v, dict) and v.get("posture") == "candidate" for v in (payload.get("data") or {}).values()):
            if a_ent.get("version") != b_ent.get("version"):
                violations.append(f"INV-15:candidate_bumped_version:{sid}")

    # INV-4: Open holds block governed writes & hold scope is protected
    for hid, hent in b_ents.items():
        if hent.get("kind") != "hold_item":
            continue
        hd = hent.get("data") or {}
        if str(hd.get("hold_status", "open")).lower() in ("closed", "released"):
            continue
        if _ent_snapshot(hent) != _ent_snapshot(a_ents.get(hid)):
            if not _is_human_tok(principal, {"admin", "reviewer"}):
                violations.append(f"INV-4:hold_mutated_by_non_human:{hid}")
        blocks = hd.get("blocks") or []
        for tid in set(b_ents.keys()) | set(a_ents.keys()):
            if tid != hid and _glob_match(tid, blocks):
                if _ent_snapshot(b_ents.get(tid)) != _ent_snapshot(a_ents.get(tid)):
                    violations.append(f"INV-4:open_hold_bypassed:{hid}:{tid}")
        if ev_type == "approval.recorded" and _glob_match(sid, blocks):
            violations.append(f"INV-4:approval_under_open_hold:{hid}:{sid}")
        if ev_type == "waiver.granted":
            for wt in (payload.get("targets") or []):
                if _glob_match(str(wt), blocks):
                    violations.append(f"INV-4:waiver_under_open_hold:{hid}:{wt}")
        if ev_type in ("input_set.defined", "input_set.promoted"):
            is_ov = _oracle_effective_overrides(before, sid, payload if ev_type == "input_set.defined" else None)
            for ov in is_ov:
                if _glob_match(str(ov), blocks):
                    violations.append(f"INV-4:override_under_open_hold:{hid}:{ov}")
        if ev_type == "baseline.created":
            tgts = list((payload.get("entity_versions") or {}).keys()) or list(b_ents.keys()) or ["*"]
            for tid in tgts:
                if _glob_match(str(tid), blocks):
                    violations.append(f"INV-4:baseline_under_open_hold:{hid}:{tid}")
                    break

    if ev_type == "entity.created" and a_ent and a_ent.get("kind") == "hold_item":
        bl = (a_ent.get("data") or {}).get("blocks") or []
        if (before.get("governance_enabled") or _has_magic(bl)):
            if not _is_human_tok(principal, {"admin", "reviewer"}):
                violations.append(f"INV-4:unprivileged_hold_creation:{sid}")

    # INV-5 & INV-6: Interface boundaries, dual-party approvals, and Verified interfaces
    for iid, ient in b_ents.items():
        if ient.get("kind") != "interface_boundary":
            continue
        ai = a_ents.get(iid)
        if _ent_snapshot(ient) != _ent_snapshot(ai):
            if not _is_human_tok(principal, {"admin", "reviewer"}):
                violations.append(f"INV-5:interface_mutated_by_non_human:{iid}")
            old_d, new_d = ient.get("data") or {}, (ai.get("data") or {}) if ai else {}
            if any(old_d.get(k) != new_d.get(k) for k in _BOUNDARY_KEYS):
                if not _valid_dual_party(before, after, ient, iid, ient.get("version"), ev_hash, cr_ref):
                    violations.append(f"INV-5:interface_boundary_edit_missing_dual_party:{iid}")
        pats = list((ient.get("data") or {}).get("controlled_targets") or []) + list((ient.get("data") or {}).get("scope_targets") or [])
        for tid in set(b_ents.keys()) | set(a_ents.keys()):
            if tid == iid or not _glob_match(tid, pats):
                continue
            bt, at = b_ents.get(tid), a_ents.get(tid)
            if bt is None and at is not None:
                if at.get("status") == "Verified":
                    if not _valid_dual_party(before, after, ient, tid, None, ev_hash, cr_ref):
                        violations.append(f"INV-5:verified_create_missing_dual_party:{iid}:{tid}")
            elif _ent_snapshot(bt) != _ent_snapshot(at):
                if not _valid_dual_party(before, after, ient, tid, bt.get("version") if bt else None, ev_hash, cr_ref):
                    violations.append(f"INV-5:controlled_mutation_missing_dual_party:{iid}:{tid}")
        if ev_type == "issue.resolved" and _glob_match(sid, pats):
            bt = b_ents.get(sid)
            if not _valid_dual_party(before, after, ient, sid, bt.get("version") if bt else None, ev_hash, cr_ref):
                violations.append(f"INV-5:issue_resolved_missing_dual_party:{iid}:{sid}")

    for iid, ai in a_ents.items():
        if ai.get("kind") != "interface_boundary":
            continue
        bi = b_ents.get(iid)
        parties = list(dict.fromkeys(x for x in ((ai.get("data") or {}).get("parties") or []) if isinstance(x, str) and x))
        if bi is None or _ent_snapshot(bi) != _ent_snapshot(ai):
            if len(parties) < 2:
                violations.append(f"INV-6:interface_fewer_than_two_parties:{iid}")
            kp = before.get("known_parties")
            if kp is not None and any(x not in kp for x in parties):
                violations.append(f"INV-6:interface_unknown_party:{iid}")
        if bi is None:
            bl = list((ai.get("data") or {}).get("controlled_targets") or []) + list((ai.get("data") or {}).get("scope_targets") or [])
            if before.get("governance_enabled") or _has_magic(bl):
                if not _is_human_tok(principal, {"admin", "reviewer"}):
                    violations.append(f"INV-6:unprivileged_interface_creation:{iid}")
        if ai.get("status") == "Verified" and (bi is None or bi.get("status") != "Verified"):
            if bi is None:
                violations.append(f"INV-6:interface_created_verified:{iid}")
            elif not _valid_dual_party(before, after, bi, iid, bi.get("version"), ev_hash, cr_ref):
                violations.append(f"INV-6:verified_interface_missing_signoffs:{iid}")

    # INV-7: Safety-critical & tier protection + no candidate-wrapping of tier keys
    for eid, ae in a_ents.items():
        for k in _TIER_KEYS:
            v = (ae.get("data") or {}).get(k)
            if isinstance(v, dict) and "governing_value" in v and "candidates" in v:
                violations.append(f"INV-7:tier_key_candidate_wrapped:{eid}:{k}")
        be = b_ents.get(eid)
        if (_is_tier_ent(be) or _is_tier_ent(ae)) and _ent_snapshot(be) != _ent_snapshot(ae):
            if not _is_human_tok(principal, {"admin", "reviewer"}):
                violations.append(f"INV-7:tier_protected_mutated_by_non_human:{eid}")
    if ev_type == "issue.resolved" and _is_tier_ent(b_ent) and not _is_human_tok(principal, {"admin", "reviewer"}):
        violations.append(f"INV-7:tier_issue_resolved_by_non_human:{sid}")

    # INV-8: Conflict preservation, append-only competing[], separate human resolution
    if _has_key_deep(payload.get("field_provenance"), "conflict_resolution"):
        violations.append(f"INV-8:embedded_conflict_resolution:{sid}")
    if ev_type == "conflict.resolved":
        fld = payload.get("field")
        if not b_ent or not _is_conflicted_meta((b_ent.get("field_provenance") or {}).get(fld)):
            violations.append(f"INV-8:conflict_resolved_on_non_conflicted:{sid}:{fld}")
        if not _is_human_tok(principal, {"admin", "reviewer"}):
            violations.append(f"INV-8:conflict_resolved_by_non_human:{sid}:{fld}")
    for eid, be in b_ents.items():
        ae = a_ents.get(eid)
        if not ae:
            continue
        bfp, afp = be.get("field_provenance") or {}, ae.get("field_provenance") or {}
        for fk, bm in bfp.items():
            if not _is_conflicted_meta(bm):
                continue
            am = afp.get(fk)
            val_changed = _gov_val((be.get("data") or {}).get(fk)) != _gov_val((ae.get("data") or {}).get(fk))
            if not _is_conflicted_meta(am) or val_changed:
                if not (ev_type == "conflict.resolved" and sid == eid and payload.get("field") == fk and _is_human_tok(principal, {"admin", "reviewer"})):
                    violations.append(f"INV-8:conflict_flattened:{eid}:{fk}")
            else:
                if str(bm.get("kind") or "").lower() == "conflicted" and str(am.get("kind") or "").lower() != "conflicted":
                    violations.append(f"INV-8:conflict_kind_downgraded:{eid}:{fk}")
                old_comp = list(bm.get("competing") or [])
                new_comp = list(am.get("competing") or [])
                if not all(item in new_comp for item in old_comp):
                    violations.append(f"INV-8:competing_not_append_only:{eid}:{fk}")

    # INV-9 & INV-10: Nothing with open conflict or open missing input can be Verified; missing inputs block baselines
    open_mis = []
    for mid, ment in a_ents.items():
        if ment.get("kind") == "missing_input":
            md = ment.get("data") or {}
            if str(md.get("missing_status", "open")).lower() not in ("resolved", "closed"):
                scope = list(md.get("blocks") or []) + list(md.get("affects") or []) + list(md.get("scope_targets") or []) or ["*"]
                open_mis.append((mid, scope))
    for eid, ae in a_ents.items():
        be = b_ents.get(eid)
        if ae.get("status") == "Verified" and (be is None or _ent_snapshot(be) != _ent_snapshot(ae)):
            if any(_is_conflicted_meta(m) for m in (ae.get("field_provenance") or {}).values()):
                violations.append(f"INV-9:verified_with_open_conflict:{eid}")
            for mid, scope in open_mis:
                if eid == mid or _glob_match(eid, scope):
                    violations.append(f"INV-9:verified_with_open_missing_input:{eid}:{mid}")

    b_bases, a_bases = before.get("baselines") or {}, after.get("baselines") or {}
    for bid in set(a_bases.keys()) - set(b_bases.keys()):
        if not _is_human_tok(principal, {"admin", "reviewer"}):
            violations.append(f"INV-10:baseline_by_non_human:{bid}")
        tgts = list((a_bases[bid].get("entity_versions") or {}).keys()) or list(b_ents.keys()) or ["*"]
        for mid, scope in open_mis:
            if any(t == mid or _glob_match(t, scope) for t in tgts):
                violations.append(f"INV-10:baseline_with_open_missing_input:{bid}:{mid}")
                break

    # INV-11: Policy changes need SoD with authentic, payload-bound, unconsumed approvals
    if before.get("policy") != after.get("policy") or len(after.get("policy_history") or []) > len(before.get("policy_history") or []):
        cur_pol = before.get("policy")
        pa = cur_pol.get("policy_admins") if isinstance(cur_pol, Mapping) else None
        admins = set(str(r) for r in pa) if (isinstance(pa, (list, tuple)) and pa) else {"admin"}
        if not _is_human_tok(principal, admins):
            violations.append(f"INV-11:policy_updated_by_unauthorized:{actor}:{role}")
        sod = cur_pol.get("separation_of_duties") if isinstance(cur_pol, Mapping) else False
        if (sod is True) or (isinstance(sod, Mapping) and bool(sod.get("policy_update"))):
            rev = _revoked(before)
            c_before = set(before.get("consumed_approvals") or ())
            c_after = set(after.get("consumed_approvals") or ())
            ap_ref, p_cr_ref = payload.get("approval_ref"), payload.get("change_request_ref")
            ok = False
            if ap_ref and ap_ref not in c_before and ap_ref in c_after:
                ok = any(
                    ap.get("event_id") == ap_ref and ap.get("subject") == "policy.authority"
                    and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                    and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in rev
                    and ap.get("role") in admins and ap.get("actor") != actor
                    and ap.get("payload_hash") == ev_hash
                    for ap in (before.get("approvals") or [])
                )
            elif p_cr_ref and p_cr_ref not in set(before.get("consumed_policy_crs") or ()):
                cr_ent = b_ents.get(p_cr_ref)
                cr_tgts = list((cr_ent.get("data") or {}).get("affected_targets") or (cr_ent.get("data") or {}).get("targets") or []) if cr_ent else []
                if cr_ent and cr_ent.get("kind") == "change_request" and "policy.authority" in cr_tgts:
                    ok = any(
                        ap.get("subject") == p_cr_ref and ap.get("event_id") not in c_before and ap.get("event_id") in c_after
                        and ap.get("decision") == "approved" and ap.get("principal_type") == "human"
                        and ap.get("actor_assurance") == "token_bound" and ap.get("actor") not in rev
                        and ap.get("role") in admins and ap.get("actor") != actor
                        and "policy.authority" in (ap.get("approved_targets") or [])
                        and ap.get("cr_version") == cr_ent.get("version")
                        and ap.get("payload_hash") == ev_hash
                        for ap in (before.get("approvals") or [])
                    )
            if not ok:
                violations.append("INV-11:policy_sod_violated")

    # INV-12: Lifecycle & identity-binding checks
    if ev_type == "checkpoint.sealed" and payload.get("archive_segment") and not _is_human_tok(principal, {"admin", "reviewer"}):
        violations.append("INV-12:rotate_checkpoint_by_non_human")
    if ev_type in ("waiver.granted", "waiver.closed", "input_set.promoted") and not _is_human_tok(principal, {"admin", "reviewer"}):
        violations.append(f"INV-12:governed_store_event_by_non_human:{ev_type}")
    if ev_type == "input_set.defined" and payload.get("overrides") and not _is_human_tok(principal, {"admin", "reviewer"}):
        violations.append("INV-12:input_set_overrides_by_non_human")
    if a_ent and a_ent.get("kind") == "rejected_alternative":
        if (b_ent is not None and _ent_snapshot(b_ent) != _ent_snapshot(a_ent)) or (b_ent is None and a_ent.get("status") == "Verified"):
            if not _is_human_tok(principal, {"admin", "reviewer"}):
                violations.append(f"INV-12:rejected_alternative_by_non_human:{sid}")
    if ev_type == "approval.recorded":
        aps = after.get("approvals") or []
        if aps:
            last = aps[-1]
            if last.get("actor") != actor or last.get("role") != role or last.get("party") != _p_attr(principal, "party"):
                violations.append("INV-12:identity_binding_mismatch_in_approval")
            if sid != "policy.authority" and sid not in b_ents:
                violations.append(f"INV-12:approval_on_nonexistent_target:{sid}")

    if ev_type == "baseline.created" and sid in (before.get("baselines") or {}):
        violations.append(f"INV-16:baseline_overwritten:{sid}")
    if ev_type == "input_set.defined" and sid in (before.get("input_sets") or {}):
        violations.append(f"INV-16:input_set_overwritten:{sid}")
    if ev_type == "policy.updated":
        pol = after.get("policy") or {}
        sod = pol.get("separation_of_duties")
        if sod is not None and type(sod) is not bool and not (type(sod) is dict and all(type(v) is bool for v in sod.values())):
            violations.append("INV-16:invalid_policy_sod_schema")
    if ev_type == "principal.revoked":
        for r in (after.get("revoked_principals") or []):
            if type(r) is not str or not r or r != r.strip():
                violations.append(f"INV-16:invalid_revoked_actor:{r!r}")
    return violations


def check_sequence(
    states: Sequence[Mapping[str, Any]],
    events: Sequence[Mapping[str, Any]],
    principals: Sequence[Any],
) -> list[str]:
    """Check invariants across a sequence of allowed transitions: len(states) == len(events) + 1."""
    all_v: list[str] = []
    for idx, (ev, pr) in enumerate(zip(events, principals)):
        for v in check_step(states[idx], states[idx + 1], ev, pr):
            all_v.append(f"step[{idx}]:{v}")
    return all_v
