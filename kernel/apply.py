"""Deterministic state transition and sequential batch evaluator for the kernel."""
from __future__ import annotations

import copy
from typing import Any, Mapping, Sequence

from .invariants import collect_approvals_for_event, revoked_set

CANDIDATE_ALLOWED_KEYS = frozenset({"posture", "value", "rationale", "source", "evidence", "author"})
SPECIAL_ENTITY_KINDS = frozenset({
    "hold_item", "interface_boundary", "change_request",
    "rejected_alternative", "missing_input",
})


def is_cand_envelope(val: Any) -> bool:
    return type(val) is dict and val.get("posture") == "candidate" and "value" in val and set(val.keys()).issubset(CANDIDATE_ALLOWED_KEYS)


def is_pure_candidate_revision(before: Mapping[str, Any] | None, event: Mapping[str, Any]) -> bool:
    if event.get("type") != "entity.revised" or before is None or before.get("kind") in SPECIAL_ENTITY_KINDS:
        return False
    p = event.get("payload") or {}
    if any(k in p and p[k] is not None for k in ("title", "tags", "refs", "field_provenance")):
        return False
    if event.get("status") is not None and event.get("status") != before.get("status"):
        return False
    data = p.get("data")
    return type(data) is dict and bool(data) and all(is_cand_envelope(v) for v in data.values())


def _principal_fields(principal: Any) -> tuple[str | None, str | None, str | None, str, str | None]:
    if principal is None:
        return None, None, None, "self_asserted", None
    if isinstance(principal, Mapping):
        return (
            principal.get("actor"), principal.get("role"), principal.get("principal_type"),
            principal.get("assurance") if "assurance" in principal else principal.get("actor_assurance", "self_asserted"),
            principal.get("party"),
        )
    return principal.actor, principal.role, principal.principal_type, principal.assurance, principal.party


def apply_event(
    state: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Any,
) -> dict[str, Any]:
    """Apply an event to a deep copy of state, stamping attribution strictly from principal."""
    st = copy.deepcopy(dict(state))
    actor, role, ptype, assurance, party = _principal_fields(principal)
    t, sid = event["type"], str(event["subject"])
    payload = copy.deepcopy(event.get("payload") or {})
    seq = int(st.get("head_seq", 0)) + 1
    ev_id = str(event.get("event_id") or f"evt-{seq:04d}")
    ev_status = event.get("status")
    ents = st.setdefault("entities", {})

    # Consume exact approvals selected by the shared invariant helper
    used_aps, used_pol_cr = collect_approvals_for_event(st, event, actor)
    if used_aps:
        st["consumed_approvals"] = sorted(set(st.get("consumed_approvals") or ()) | set(used_aps))
    if used_pol_cr:
        st.setdefault("consumed_policy_crs", [])
        if used_pol_cr not in st["consumed_policy_crs"]:
            st["consumed_policy_crs"].append(used_pol_cr)

    if t in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
        default_k = {"project.defined": "project", "requirement.defined": "requirement", "decision.recorded": "decision"}.get(t, "system")
        ents[sid] = {
            "id": sid, "kind": payload.get("kind", default_k), "version": 1,
            "status": ev_status or "Preliminary",
            "title": payload.get("title", sid), "tags": list(payload.get("tags") or []),
            "refs": list(payload.get("refs") or []), "data": copy.deepcopy(payload.get("data") or {}),
            "field_provenance": copy.deepcopy(payload.get("field_provenance") or {}),
            "last_actor": actor,
            "unreviewed_actors": [actor] if (actor and ptype == "agent") else [],
            "last_seq": seq, "history": [ev_id],
        }
    elif t == "entity.revised":
        e = ents[sid]
        pure_cand = is_pure_candidate_revision(e, event)
        before_snap = copy.deepcopy((e.get("data"), e.get("title"), e.get("tags"), e.get("refs"), e.get("field_provenance"), e.get("status")))
        if ev_status is not None:
            e["status"] = ev_status
        for k, v in (payload.get("data") or {}).items():
            if v is None:
                e["data"].pop(k, None)
            elif is_cand_envelope(v):
                cv = copy.deepcopy(v)
                if actor:
                    cv["author"] = {"actor": actor, "role": role, "event_id": ev_id}
                cur = e["data"].get(k)
                if isinstance(cur, dict) and "governing_value" in cur and "candidates" in cur:
                    cur["candidates"].append(cv)
                else:
                    e["data"][k] = {"governing_value": cur, "candidates": [cv]}
            else:
                e["data"][k] = copy.deepcopy(v)
        for fk in ("title", "tags", "refs"):
            if fk in payload and payload[fk] is not None:
                e[fk] = copy.deepcopy(payload[fk])
        fp = e.setdefault("field_provenance", {})
        for fk, fv in (payload.get("field_provenance") or {}).items():
            fp.pop(fk, None) if fv is None else fp.__setitem__(fk, copy.deepcopy(fv))
        after_snap = (e.get("data"), e.get("title"), e.get("tags"), e.get("refs"), e.get("field_provenance"), e.get("status"))
        if not pure_cand and after_snap != before_snap:
            e["version"] = int(e.get("version", 1)) + 1
            e["last_actor"] = actor
            unrev = list(e.get("unreviewed_actors") or [])
            if actor and actor not in unrev:
                unrev.append(actor)
            e["unreviewed_actors"] = unrev
        e["last_seq"] = seq
        e.setdefault("history", []).append(ev_id)
    elif t == "status.changed":
        new_st = ev_status if ev_status is not None else payload.get("status")
        if new_st is not None:
            ents[sid]["status"] = new_st
        if new_st == "Verified" and ptype == "human" and assurance == "token_bound":
            ents[sid]["unreviewed_actors"] = []
        ents[sid]["last_seq"] = seq
        ents[sid].setdefault("history", []).append(ev_id)
    elif t == "conflict.resolved":
        e, fld = ents[sid], payload["field"]
        e["version"] = int(e.get("version", 1)) + 1
        e["last_actor"] = actor
        e["last_seq"] = seq
        if ev_status is not None:
            e["status"] = ev_status
        if "value" in payload:
            e["data"][fld] = copy.deepcopy(payload["value"])
        e.setdefault("field_provenance", {})[fld] = {
            "kind": "sourced", "basis": payload.get("basis", "decided"),
            "resolved_by": actor, "event_id": ev_id,
        }
        e.setdefault("history", []).append(ev_id)
    elif t == "approval.recorded":
        ent = ents.get(sid)
        is_cr = bool(ent and ent.get("kind") == "change_request" and sid != "policy.authority")
        ap_tgts = list((ent.get("data") or {}).get("affected_targets") or (ent.get("data") or {}).get("targets") or []) if is_cr else ([sid] if (ent or sid == "policy.authority") else [])
        tver = payload.get("target_version")
        if tver is None and ent and not is_cr:
            tver = ent["version"]
        if ent and ptype == "human" and assurance == "token_bound":
            ent["unreviewed_actors"] = []
        st.setdefault("approvals", []).append({
            "event_id": ev_id, "seq": seq, "subject": sid, "decision": payload.get("decision", "approved"),
            "target_version": tver, "cr_version": ent["version"] if is_cr else None,
            "payload_hash": payload.get("payload_hash"), "approved_targets": ap_tgts,
            "actor": actor, "role": role, "principal_type": ptype,
            "actor_assurance": assurance, "party": party,
        })
    elif t == "store.governance_enabled":
        st["governance_enabled"] = True
    elif t == "principal.revoked":
        tgt = payload.get("revoked_actor") or payload.get("actor") or sid
        st["revoked_principals"] = sorted(revoked_set(st) | {str(tgt)})
        st["governance_enabled"] = True
    elif t == "policy.updated":
        st["policy"] = copy.deepcopy(payload.get("policy") or {})
        st.setdefault("policy_history", []).append({"event_id": ev_id, "seq": seq, "actor": actor, "policy": copy.deepcopy(st["policy"])})
        st["governance_enabled"] = True
    elif t == "input_set.defined":
        st.setdefault("input_sets", {})[sid] = copy.deepcopy(payload)
    elif t == "input_set.promoted":
        st["default_input_set"] = sid
    elif t == "baseline.created":
        st.setdefault("baselines", {})[sid] = {"id": sid, "event_id": ev_id, "entity_versions": payload.get("entity_versions")}
    elif t == "waiver.granted":
        st.setdefault("waivers", {})[sid] = {"id": sid, "targets": list(payload.get("targets") or []), "closed": False}
    elif t == "waiver.closed":
        st["waivers"][sid]["closed"] = True
    elif t == "checkpoint.sealed":
        st.setdefault("checkpoints", []).append({"event_id": ev_id, "archive_segment": payload.get("archive_segment")})

    st["head_seq"] = seq
    return st
