"""v3 Phase 3 inspection finding lifecycle: finding.opened -> finding.fix_submitted -> finding.accepted (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .core import SotError
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .v3_registry import is_v3_store


def _resolve_one_evidence_id(ev_id, sim_ents, label):
    ent = sim_ents.get(ev_id)
    if not ent or ent.get("kind") != "evidence":
        raise SotError(f"[INV-09.invalid_evidence] {label} evidence_id '{ev_id}' is not a registered evidence entity")
    art = (ent.get("data") or {}).get("artifact") or {}
    sha = str(art.get("sha256") or "").strip()
    if not sha:
        raise SotError(f"[INV-09.missing_evidence_hash] evidence entity '{ev_id}' has no artifact sha256")
    return {"evidence_id": ev_id, "sha256": sha, "uri": art.get("uri")}


def _resolve_one_artifact(art, label):
    if not isinstance(art, dict) or not str(art.get("sha256") or "").strip():
        raise SotError(f"[INV-09.evidence_required] {label} evidence_artifact must be an object with non-empty sha256")
    return {
        "evidence_id": None,
        "sha256": str(art["sha256"]).strip(),
        "uri": str(art.get("uri") or "").strip(),
        "mime": art.get("mime"),
    }


def _resolve_evidence_list(p, sim_ents, label):
    """Resolve one or more evidence items from evidence_id(s) and/or evidence_artifact(s)."""
    items = []
    ev_id = p.get("evidence_id")
    if isinstance(ev_id, str) and ev_id.strip():
        items.append(_resolve_one_evidence_id(ev_id.strip(), sim_ents, label))
    elif isinstance(ev_id, list):
        for eid in ev_id:
            if str(eid or "").strip():
                items.append(_resolve_one_evidence_id(str(eid).strip(), sim_ents, label))
    for eid in (p.get("evidence_ids") or []):
        if str(eid or "").strip():
            items.append(_resolve_one_evidence_id(str(eid).strip(), sim_ents, label))
    art = p.get("evidence_artifact")
    if isinstance(art, dict):
        items.append(_resolve_one_artifact(art, label))
    elif isinstance(art, list):
        for a in art:
            items.append(_resolve_one_artifact(a, label))
    arts = p.get("evidence_artifacts")
    if isinstance(arts, list):
        for a in arts:
            items.append(_resolve_one_artifact(a, label))
    if not items:
        raise SotError(f"[INV-09.evidence_required] {label} requires evidence_id or evidence_artifact with sha256")
    return items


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
    sim_ents = _lazy_copy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        from .signoff_registry import is_effective_human_principal
        is_human = is_effective_human_principal(base_st, ev)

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
            ev_items = _resolve_evidence_list(p, sim_ents, "finding.opened")
            sim_ents[sid] = {
                "id": sid,
                "kind": "finding",
                "data": {
                    "state": "open", "target_entity": target, "claim": claim,
                    "opening_evidence": ev_items[0], "opening_evidence_artifacts": ev_items,
                    "fix_evidence": None, "fix_evidence_artifacts": [],
                },
            }
        elif t == "finding.fix_submitted":
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "finding":
                raise SotError(f"[INV-09.unknown_finding] finding.fix_submitted targets unknown finding '{sid}'")
            edata = ent.get("data") or {}
            if edata.get("state") == "accepted":
                raise SotError(f"[INV-09.finding_already_accepted] finding '{sid}' is already accepted")
            ev_items = _resolve_evidence_list(p, sim_ents, "finding.fix_submitted")
            edata["state"] = "fix_submitted"
            edata["fix_evidence"] = ev_items[0]
            edata["fix_evidence_artifacts"] = ev_items
            edata["fix_submitter"] = ev.get("actor")
        elif t == "finding.accepted":
            if not is_human:
                raise SotError(
                    f"[INV-09.human_acceptance_required] finding.accepted on '{sid}' "
                    "requires a token-bound human reviewer"
                )
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "finding":
                raise SotError(f"[INV-09.unknown_finding] finding.accepted targets unknown finding '{sid}'")
            edata = ent.get("data") or {}
            if edata.get("state") != "fix_submitted" or not edata.get("fix_evidence"):
                raise SotError(
                    f"[INV-09.fix_evidence_required] finding '{sid}' cannot be accepted before fix evidence is submitted"
                )
            submitter = str(edata.get("fix_submitter") or "").strip()
            actor = str(ev.get("actor") or "").strip()
            if submitter and actor and submitter == actor:
                raise SotError(
                    f"[INV-09.sod_reviewer_is_submitter] reviewer '{actor}' cannot accept their own fix submission on '{sid}'"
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
        ev_items = _resolve_evidence_list(p, ents, "finding.opened")
        fdata = {
            "target_entity": target,
            "claim": str(p.get("claim") or "").strip(),
            "opening_evidence": ev_items[0],
            "opening_evidence_artifacts": ev_items,
            "fix_evidence": None,
            "fix_evidence_artifacts": [],
            "fix_summary": None,
            "opened_by": ev.get("actor"),
            "opened_at": ev.get("timestamp"),
            "fix_submitter": None,
            "fix_submitted_at": None,
            "accepted_by": None,
            "accepted_at": None,
            "state": "open",
        }
        ents[sid] = make_initial_entity(
            sid,
            "finding",
            str(p.get("title") or f"Finding on {target}"),
            "Preliminary",
            fdata,
            ev,
            refs=[target] if target else [],
        )
        return True

    if t == "finding.fix_submitted":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: finding.fix_submitted for unknown '{sid}'")
            return True
        ev_items = _resolve_evidence_list(p, ents, "finding.fix_submitted")
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        d["fix_evidence"] = ev_items[0]
        d["fix_evidence_artifacts"] = ev_items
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
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        d["accepted_by"] = ev.get("actor")
        d["accepted_at"] = ev.get("timestamp")
        d["acceptance_note"] = str(p.get("acceptance_note") or ev.get("rationale") or "").strip()
        d["state"] = "accepted"
        ent["status"] = "Verified"
        bump_entity_version(ent, ev)
        return True

    return False
