"""v3 Phase 3 inspection finding lifecycle: finding.opened -> finding.fix_submitted -> finding.accepted (stdlib only)."""
import copy

from .core import SotError
from .lifecycle_v3 import bump_entity_version
from .v3_registry import is_v3_store


def _resolve_evidence_payload(p, sim_ents, label):
    ev_id = str(p.get("evidence_id") or "").strip()
    if ev_id:
        ent = sim_ents.get(ev_id)
        if not ent or ent.get("kind") != "evidence":
            raise SotError(f"[INV-09.invalid_evidence] {label} evidence_id '{ev_id}' is not a registered evidence entity")
        art = (ent.get("data") or {}).get("artifact") or {}
        sha = str(art.get("sha256") or "").strip()
        if not sha:
            raise SotError(f"[INV-09.missing_evidence_hash] evidence entity '{ev_id}' has no artifact sha256")
        return {"evidence_id": ev_id, "sha256": sha, "uri": art.get("uri")}
    art = p.get("evidence_artifact")
    if isinstance(art, dict) and str(art.get("sha256") or "").strip():
        return {
            "evidence_id": None,
            "sha256": str(art["sha256"]).strip(),
            "uri": str(art.get("uri") or "").strip(),
            "mime": art.get("mime"),
        }
    raise SotError(f"[INV-09.evidence_required] {label} requires evidence_id or evidence_artifact with sha256")


def open_findings(st):
    """Return list of finding entities that are not yet accepted."""
    out = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") == "finding":
            state = (ent.get("data") or {}).get("state", "open")
            if state != "accepted":
                out.append({"finding_id": eid, "state": state, "target_entity": (ent.get("data") or {}).get("target_entity")})
    return out


def check_finding_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for inspection finding lifecycle and reviewer SoD."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = copy.deepcopy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        is_human = ev.get("principal_type") == "human" and ev.get("actor_assurance") == "token_bound"

        if t == "entity.created":
            sim_ents[sid] = {"id": sid, "kind": p.get("kind"), "data": copy.deepcopy(p.get("data") or {})}
        elif t == "entity.revised":
            ent = sim_ents.get(sid)
            if ent and ent.get("kind") == "finding":
                new_state = (p.get("data") or {}).get("state")
                if new_state in ("accepted", "closed"):
                    raise SotError(
                        f"[INV-09.use_finding_accepted] finding '{sid}' cannot be closed via entity.revised; "
                        "use finding.accepted with an independent human reviewer"
                    )
        elif t == "finding.opened":
            if sid in sim_ents:
                raise SotError(f"[INV-09.duplicate_finding] finding '{sid}' already exists")
            target = str(p.get("target_entity") or "").strip()
            if not target or target not in sim_ents:
                raise SotError(f"[INV-09.unknown_target] finding.opened target_entity '{target}' does not exist")
            claim = str(p.get("claim") or "").strip()
            if not claim:
                raise SotError(f"[INV-09.missing_claim] finding.opened on '{sid}' requires a non-empty claim")
            ev_rec = _resolve_evidence_payload(p, sim_ents, "finding.opened")
            sim_ents[sid] = {
                "id": sid,
                "kind": "finding",
                "data": {"state": "open", "target_entity": target, "claim": claim, "opening_evidence": ev_rec, "fix_evidence": None},
            }
        elif t == "finding.fix_submitted":
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "finding":
                raise SotError(f"[INV-09.unknown_finding] finding.fix_submitted targets unknown finding '{sid}'")
            edata = ent.get("data") or {}
            if edata.get("state") != "open":
                raise SotError(
                    f"[INV-09.invalid_finding_state] finding '{sid}' is in state '{edata.get('state')}', expected 'open'"
                )
            ev_rec = _resolve_evidence_payload(p, sim_ents, "finding.fix_submitted")
            edata["state"] = "fix_submitted"
            edata["fix_evidence"] = ev_rec
            edata["fix_submitter"] = ev.get("actor")
        elif t == "finding.accepted":
            if not is_human:
                raise SotError(
                    f"[INV-09.human_reviewer_required] finding.accepted on '{sid}' requires a token-bound human reviewer"
                )
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "finding":
                raise SotError(f"[INV-09.unknown_finding] finding.accepted targets unknown finding '{sid}'")
            edata = ent.get("data") or {}
            if edata.get("state") != "fix_submitted" or not edata.get("fix_evidence"):
                raise SotError(
                    f"[INV-09.fix_evidence_required] finding '{sid}' cannot be accepted without submitted fix evidence "
                    f"(current state: '{edata.get('state')}')"
                )
            if str(ev.get("actor") or "") == str(edata.get("fix_submitter") or ""):
                raise SotError(
                    f"[INV-09.sod_reviewer_is_submitter] reviewer '{ev.get('actor')}' cannot accept their own fix on '{sid}'"
                )
            edata["state"] = "accepted"


def apply_finding_event(st, ev):
    """Apply finding.opened, finding.fix_submitted, finding.accepted to state. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ents = st.setdefault("entities", {})

    if t == "finding.opened":
        target = str(p.get("target_entity") or "").strip()
        tent = ents.get(target) or {}
        ev_rec = _resolve_evidence_payload(p, ents, "finding.opened")
        ents[sid] = {
            "id": sid,
            "kind": "finding",
            "title": p.get("title") or f"Finding {sid}",
            "version": 1,
            "status": "Draft",
            "data": {
                "target_entity": target,
                "target_version": p.get("target_version") or tent.get("version", 1),
                "claim": str(p.get("claim") or "").strip(),
                "opening_evidence": ev_rec,
                "fix_evidence": None,
                "fix_summary": None,
                "opened_by": ev.get("actor"),
                "opened_at": ev.get("timestamp"),
                "fix_submitter": None,
                "fix_submitted_at": None,
                "accepted_by": None,
                "accepted_at": None,
                "state": "open",
            },
            "versions": {"1": {"data": {"state": "open", "target_entity": target}}},
            "provenance": {"actor": ev.get("actor"), "role": ev.get("role"), "event_id": ev.get("event_id")},
            "history": [ev.get("event_id")],
        }
        return True

    if t == "finding.fix_submitted":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: finding.fix_submitted for unknown '{sid}'")
            return True
        ev_rec = _resolve_evidence_payload(p, ents, "finding.fix_submitted")
        d = ent.setdefault("data", {})
        d["fix_evidence"] = ev_rec
        d["fix_summary"] = str(p.get("fix_summary") or ev.get("rationale") or "").strip()
        d["fix_submitter"] = ev.get("actor")
        d["fix_submitted_at"] = ev.get("timestamp")
        d["state"] = "fix_submitted"
        bump_entity_version(ent, ev)
        return True

    if t == "finding.accepted":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: finding.accepted for unknown '{sid}'")
            return True
        d = ent.setdefault("data", {})
        d["accepted_by"] = ev.get("actor")
        d["accepted_at"] = ev.get("timestamp")
        d["acceptance_note"] = str(p.get("acceptance_note") or ev.get("rationale") or "").strip()
        d["state"] = "accepted"
        ent["status"] = "Verified"
        bump_entity_version(ent, ev)
        return True

    return False
