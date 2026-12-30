"""Deterministic state transition and sequential batch evaluator for the kernel."""
from __future__ import annotations

import copy
from typing import Any, Mapping, Sequence

from .decide import (
    Decision,
    Principal,
    _is_cand_envelope,
    _is_pure_candidate_revision,
    _norm_principal,
    _revoked_set,
    collect_required_approvals,
    decide,
)


def apply_event(
    state: Mapping[str, Any],
    event: Mapping[str, Any],
    principal: Principal | Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Apply an ALREADY-ALLOWED event to a deep copy of state, stamping attribution strictly from principal."""
    st = copy.deepcopy(dict(state))
    p, _ = _norm_principal(principal)
    t = event["type"]
    sid = str(event["subject"])
    payload = copy.deepcopy(event.get("payload") or {})
    seq = int(st.get("head_seq", 0)) + 1
    ev_id = str(event.get("event_id") or f"evt-{seq:04d}")
    ev_status = event.get("status")
    ents = st.setdefault("entities", {})

    # Consume exact approvals selected by the shared kernel helper
    used_aps, _ = collect_required_approvals(st, event, p)
    if used_aps:
        st["consumed_approvals"] = sorted(set(st.get("consumed_approvals") or ()) | set(used_aps))
    if t == "policy.updated" and payload.get("change_request_ref"):
        p_cr = payload["change_request_ref"]
        st.setdefault("consumed_policy_crs", [])
        if p_cr not in st["consumed_policy_crs"]:
            st["consumed_policy_crs"].append(p_cr)

    if t in ("project.defined", "entity.created", "requirement.defined", "decision.recorded"):
        default_k = {"project.defined": "project", "requirement.defined": "requirement", "decision.recorded": "decision"}.get(t, "system")
        data = copy.deepcopy(payload.get("data") or {})
        for cv in data.values():
            if _is_cand_envelope(cv) and p:
                cv["author"] = {"actor": p.actor, "role": p.role, "event_id": ev_id}
        ents[sid] = {
            "id": sid, "kind": payload.get("kind", default_k), "version": 1,
            "status": ev_status or "Preliminary",
            "title": payload.get("title", sid), "tags": list(payload.get("tags") or []),
            "refs": list(payload.get("refs") or []), "data": data,
            "field_provenance": copy.deepcopy(payload.get("field_provenance") or {}),
            "last_actor": p.actor if p else None,
            "last_seq": seq, "history": [ev_id],
        }
    elif t == "entity.revised":
        e = ents[sid]
        pure_cand = _is_pure_candidate_revision(e, event)
        if not pure_cand:
            e["version"] = int(e.get("version", 1)) + 1
            e["last_actor"] = p.actor if p else None
        e["last_seq"] = seq
        if ev_status is not None:
            e["status"] = ev_status
        for k, v in (payload.get("data") or {}).items():
            if v is None:
                e["data"].pop(k, None)
            elif _is_cand_envelope(v):
                cv = copy.deepcopy(v)
                if p:
                    cv["author"] = {"actor": p.actor, "role": p.role, "event_id": ev_id}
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
        e.setdefault("history", []).append(ev_id)
    elif t == "status.changed":
        ents[sid]["status"] = ev_status or payload.get("status") or ents[sid]["status"]
        ents[sid]["last_seq"] = seq
        ents[sid].setdefault("history", []).append(ev_id)
    elif t == "conflict.resolved":
        e, fld = ents[sid], payload["field"]
        e["version"] = int(e.get("version", 1)) + 1
        e["last_actor"] = p.actor if p else None
        e["last_seq"] = seq
        if ev_status is not None:
            e["status"] = ev_status
        if "value" in payload:
            e["data"][fld] = copy.deepcopy(payload["value"])
        e.setdefault("field_provenance", {})[fld] = {
            "kind": "sourced", "basis": payload.get("basis", "decided"),
            "resolved_by": p.actor if p else None, "event_id": ev_id,
        }
        e.setdefault("history", []).append(ev_id)
    elif t == "approval.recorded":
        ent = ents.get(sid)
        is_cr = bool(ent and ent.get("kind") == "change_request" and sid != "policy.authority")
        ap_tgts = list((ent.get("data") or {}).get("affected_targets") or (ent.get("data") or {}).get("targets") or []) if is_cr else ([sid] if (ent or sid == "policy.authority") else [])
        tver = payload.get("target_version")
        if tver is None and ent and not is_cr:
            tver = ent["version"]
        st.setdefault("approvals", []).append({
            "event_id": ev_id, "seq": seq, "subject": sid, "decision": payload.get("decision", "approved"),
            "target_version": tver, "cr_version": ent["version"] if is_cr else None,
            "payload_hash": payload.get("payload_hash"), "approved_targets": ap_tgts,
            "actor": p.actor if p else None, "role": p.role if p else None,
            "principal_type": p.principal_type if p else None,
            "actor_assurance": p.assurance if p else "self_asserted",
            "party": p.party if p else None,
        })
    elif t == "store.governance_enabled":
        st["governance_enabled"] = True
    elif t == "principal.revoked":
        tgt = payload.get("revoked_actor") or payload.get("actor") or sid
        st["revoked_principals"] = sorted(_revoked_set(st) | {str(tgt)})
        st["governance_enabled"] = True
    elif t == "policy.updated":
        st["policy"] = copy.deepcopy(payload.get("policy") or {})
        st.setdefault("policy_history", []).append({"event_id": ev_id, "seq": seq, "actor": p.actor if p else None, "policy": copy.deepcopy(st["policy"])})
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


def decide_batch(
    state: Mapping[str, Any],
    events: Sequence[Mapping[str, Any]],
    principals: Sequence[Principal | Mapping[str, Any] | None],
) -> tuple[Decision, dict[str, Any]]:
    """Evaluate a batch sequentially against evolving state. Atomic: any denial rejects the batch."""
    if len(events) != len(principals):
        raise ValueError("events and principals must have equal length")
    cur = copy.deepcopy(dict(state))
    for idx, (ev, pr) in enumerate(zip(events, principals)):
        dec = decide(cur, ev, pr)
        if not dec.allow:
            return Decision(False, [f"batch[{idx}]:{r}" for r in dec.reasons]), dict(state)
        cur = apply_event(cur, ev, pr)
    return Decision(True, []), cur
