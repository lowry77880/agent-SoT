"""Governance CLI handlers: baseline, cr, approve, impact, confirm-suspect."""

import json
import sys

from .core import (
    SotError,
    cached_state,
    check_role,
    compute_state_hash,
    default_input_set,
    now_iso,
    state_head,
)
from .governance import (
    APPROVAL_DECISIONS,
    CR_STATUSES,
    CR_TRANSITIONS,
    baseline_drift,
    compute_impact_analysis,
    render_baselines_data,
    render_changes_data,
    render_waivers_data,
)
from .schema_check import append_event, append_events_batch


def _csv_list(val):
    if not val:
        return []
    if isinstance(val, (list, tuple)):
        out = []
        for item in val:
            out.extend([x.strip() for x in str(item).split(",") if x.strip()])
        return out
    return [x.strip() for x in str(val).split(",") if x.strip()]


def cmd_baseline(a):
    action = getattr(a, "baseline_cmd", None) or "list"
    st = cached_state()
    if action == "list":
        data = render_baselines_data(st, st)
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    if action == "create":
        check_role(a.role, "propose")
        bid = a.id
        if not bid:
            raise SotError("baseline create requires an id (e.g. baseline.feed_v1)")
        if bid in (st.get("baselines") or {}):
            raise SotError(f"baseline '{bid}' already exists")
        head_id, _, head_seq, _ = state_head(st)
        actor = a.actor or f"{a.role}.agent"
        fk_norm = str(getattr(a, "freeze_kind", None) or "").strip().lower()
        cc_mode = getattr(a, "change_control", None)
        cc_defaulted = False
        if str(cc_mode or "").lower() == "off" and fk_norm in ("handover", "handover_freeze"):
            if not str(getattr(a, "rationale", None) or "").strip():
                raise SotError(
                    "[INV-06.handover_change_control_off_requires_rationale] "
                    "handover baseline with --change-control off requires a non-empty --rationale"
                )
        cc_obj = None
        if cc_mode:
            cc_obj = {
                "mode": cc_mode,
                "kinds": _csv_list(getattr(a, "kinds", None)) or ["*"],
                "fields": _csv_list(getattr(a, "fields", None)) or ["*"],
                "subjects": _csv_list(getattr(a, "subjects", None)) or ["*"],
            }
            if cc_defaulted:
                cc_obj["defaulted"] = True
            if str(cc_mode).lower() == "off" and fk_norm in ("handover", "handover_freeze"):
                cc_obj["explicit_off"] = True
                cc_obj["off_rationale"] = str(getattr(a, "rationale", None) or "").strip()
            if getattr(a, "discipline", None):
                cc_obj["discipline"] = a.discipline
        payload = {
            "title": getattr(a, "title", None) or bid,
            "description": getattr(a, "description", None) or "",
            "input_set": getattr(a, "input_set", None) or default_input_set(st),
            "seq": head_seq + 1,
            "state_hash": compute_state_hash(st),
            "entity_versions": {k: v.get("version", 1) for k, v in sorted(st.get("entities", {}).items())},
        }
        if cc_obj:
            payload["change_control"] = cc_obj
        if getattr(a, "freeze_kind", None):
            payload["freeze_kind"] = a.freeze_kind
        req_parties = _csv_list(getattr(a, "required_parties", None))
        if req_parties:
            payload["required_parties"] = req_parties
        raw_bs = getattr(a, "bound_sources", None)
        if raw_bs:
            s_bs = str(raw_bs).strip()
            if s_bs.startswith("["):
                payload["bound_sources"] = json.loads(s_bs)
            else:
                bs_list = []
                for tok in _csv_list(s_bs):
                    if "@" in tok:
                        d_id, rev = tok.split("@", 1)
                        bs_list.append({"doc_id": d_id.strip(), "revision": rev.strip()})
                    else:
                        bs_list.append({"doc_id": tok})
                payload["bound_sources"] = bs_list
        ev = {
            "type": "baseline.created",
            "subject": bid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": [{"kind": "baseline", "ref": bid}],
            "parents": [head_id] if head_id else [],
            "input_set": payload["input_set"],
            "status": "Verified" if "verify" in getattr(a, "_perms", set()) else "Preliminary",
            "payload": payload,
        }
        from .calc_qual import capture_handover_qualification_evidence, compute_governing_closure, is_calc_qual_active
        if payload.get("freeze_kind") == "handover_freeze" and is_calc_qual_active(st):
            qev_recs = capture_handover_qualification_evidence(st)
            expl_calcs = compute_governing_closure(st)["exploratory_bindings"]
            qev_ev = {
                "type": "calculator.qualification_evidence_captured",
                "subject": bid,
                "actor": actor,
                "role": a.role,
                "timestamp": now_iso(),
                "rationale": f"Capture calculator qualification evidence at handover freeze '{bid}'.",
                "evidence": [{"kind": "baseline", "ref": bid}],
                "parents": [head_id] if head_id else [],
                "input_set": payload["input_set"],
                "status": ev["status"],
                "payload": {"baseline_id": bid, "records": qev_recs, "exploratory_calcs": expl_calcs},
            }
            sealed_batch = append_events_batch([ev, qev_ev], dry_run=getattr(a, "dry_run", False), expected_head=getattr(a, "expected_head", None))
            sealed = sealed_batch[0]
        else:
            sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_head=getattr(a, "expected_head", None))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "baseline_id": bid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    if action == "drift":
        drift = baseline_drift(st, a.id)
        print(json.dumps(drift, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown baseline action '{action}'")


def cmd_cr(a):
    action = getattr(a, "cr_cmd", None) or "list"
    st = cached_state()
    if action == "list":
        data = render_changes_data(st, st)
        if getattr(a, "status", None):
            data["change_requests"] = [c for c in data["change_requests"] if c["cr_status"] == a.status]
            data["count"] = len(data["change_requests"])
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    if action == "create":
        check_role(a.role, "propose")
        cid = a.id
        if cid in st.get("entities", {}):
            raise SotError(f"change request '{cid}' already exists")
        targets = _csv_list(getattr(a, "targets", None))
        cr_fields = _csv_list(getattr(a, "fields", None))
        actor = a.actor or f"{a.role}.agent"
        impact = compute_impact_analysis(st, targets, fields=cr_fields or None) if targets else None
        data = {
            "cr_status": "proposed",
            "requester": actor,
            "rationale": a.rationale,
            "affected_targets": (
                [{"subject": t, "fields": cr_fields} for t in targets] if cr_fields else targets
            ),
            "impact_analysis": impact,
            "linked_events": [],
        }
        if cr_fields:
            data["approved_fields"] = cr_fields
        if getattr(a, "expires_at", None):
            data["expires_at"] = a.expires_at
        ev = {
            "type": "entity.created",
            "subject": cid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": [{"kind": "change_request", "ref": cid}],
            "parents": [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {
                "kind": "change_request",
                "title": getattr(a, "title", None) or cid,
                "data": data,
                "refs": targets,
            },
        }
        esv = {cid: ent.get("version", 1)} if (ev.get("type") == "entity.revised" and "cid" in locals() and "ent" in locals() and isinstance(ent, dict)) else None
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_subject_versions=esv)
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "cr_id": cid, "impact_summary": (impact or {}).get("summary"), "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    if action == "assess":
        check_role(a.role, "propose")
        cid = a.id
        ent = st.get("entities", {}).get(cid)
        if not ent or ent.get("kind") != "change_request":
            raise SotError(f"unknown change_request '{cid}'")
        d = ent.get("data") or {}
        targets = [t["subject"] if isinstance(t, dict) else str(t) for t in (d.get("affected_targets") or [])]
        impact = compute_impact_analysis(st, targets)
        actor = a.actor or f"{a.role}.agent"
        cur_status = d.get("cr_status", "proposed")
        next_status = "assessed" if "assessed" in CR_TRANSITIONS.get(cur_status, set()) else cur_status
        ev = {
            "type": "entity.revised",
            "subject": cid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": [{"kind": "change_request", "ref": cid}],
            "parents": [ent["history"][-1]] if ent.get("history") else [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"data": {"cr_status": next_status, "impact_analysis": impact}},
        }
        esv = {cid: ent.get("version", 1)} if (ev.get("type") == "entity.revised" and "cid" in locals() and "ent" in locals() and isinstance(ent, dict)) else None
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_subject_versions=esv)
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "cr_id": cid, "cr_status": next_status, "impact_analysis": impact, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    if action == "transition":
        check_role(a.role, "propose")
        cid = a.id
        ent = st.get("entities", {}).get(cid)
        if not ent or ent.get("kind") != "change_request":
            raise SotError(f"unknown change_request '{cid}'")
        d = ent.get("data") or {}
        cur_status = d.get("cr_status", "proposed")
        to_status = a.to
        if to_status not in CR_STATUSES:
            raise SotError(f"invalid CR status '{to_status}'. Valid: {', '.join(CR_STATUSES)}")
        allowed = CR_TRANSITIONS.get(cur_status, set())
        if to_status not in allowed:
            raise SotError(f"cannot transition CR '{cid}' from '{cur_status}' to '{to_status}' (allowed: {sorted(allowed)})")
        actor = a.actor or f"{a.role}.agent"
        ev = {
            "type": "entity.revised",
            "subject": cid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": [{"kind": "change_request", "ref": cid}],
            "parents": [ent["history"][-1]] if ent.get("history") else [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"data": {"cr_status": to_status}},
        }
        esv = {cid: ent.get("version", 1)} if (ev.get("type") == "entity.revised" and "cid" in locals() and "ent" in locals() and isinstance(ent, dict)) else None
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_subject_versions=esv)
        out = {"appended": not getattr(a, "dry_run", False), "cr_id": cid, "from": cur_status, "to": to_status, "event": sealed}
        if to_status == "rejected":
            cr_links = st.get("cr_links") or {}
            linked = sorted(set(list(d.get("linked_events") or []) + list(cr_links.get(cid) or [])))
            if linked:
                warn_msg = (
                    f"CR '{cid}' has {len(linked)} linked implemented event(s) ({', '.join(linked)}) "
                    f"that remain in materialized state and require reversal or review"
                )
                out["warnings"] = [warn_msg]
                out["linked_events"] = linked
                print(f"WARN: {warn_msg}", file=sys.stderr)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown cr action '{action}'")


def cmd_approve(a):
    check_role(a.role, "propose")
    st = cached_state()
    sid = a.subject
    from .subject_registry import subject_allows
    ok_sub, sub_rec, sub_err = subject_allows(st, sid, "approve")
    if not ok_sub:
        raise SotError(sub_err or f"unknown subject '{sid}' for approval")
    ent = sub_rec["record"] if sub_rec["category"] == "entity" else None
    bl = sub_rec["record"] if sub_rec["category"] == "baseline" else None
    is_pol = sub_rec["category"] == "policy"
    decision = str(a.decision).lower()
    if decision not in APPROVAL_DECISIONS:
        raise SotError(f"invalid approval decision '{decision}'. Valid: {', '.join(APPROVAL_DECISIONS)}")
    actor = a.actor or f"{a.role}.agent"
    parents = []
    target_version = None
    if ent:
        if ent.get("history"):
            parents = [ent["history"][-1]]
        target_version = ent.get("version")
    elif bl and bl.get("event_id"):
        parents = [bl["event_id"]]
    payload = {"decision": decision}
    if getattr(a, "scope", None):
        payload["scope"] = a.scope
    if getattr(a, "conditions", None):
        payload["conditions"] = a.conditions
    if target_version is not None:
        payload["target_version"] = target_version
    if getattr(a, "party", None):
        payload["party"] = a.party
    if getattr(a, "change_request", None):
        payload["change_request"] = a.change_request
    if getattr(a, "payload_hash", None):
        payload["payload_hash"] = a.payload_hash
    ev = {
        "type": "approval.recorded",
        "subject": sid,
        "actor": actor,
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": [{"kind": "approval", "ref": f"{sid}:{decision}"}],
        "parents": parents,
        "input_set": None,
        "status": "Preliminary",
        "payload": payload,
    }
    sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
    print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": sid, "decision": decision, "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_impact(a):
    if getattr(a, "role", None):
        check_role(a.role, "read")
    st = cached_state()
    targets = _csv_list(a.subject)
    fields = _csv_list(getattr(a, "field", None)) or None
    res = compute_impact_analysis(st, targets, fields=fields)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_confirm_suspect(a):
    check_role(a.role, "propose")
    st = cached_state()
    sid = a.subject
    if sid not in st.get("entities", {}):
        raise SotError(f"unknown entity '{sid}'")
    ent = st["entities"][sid]
    actor = a.actor or f"{a.role}.agent"
    payload = {
        "source_id": a.source,
        "confirmed_revision": str(a.revision),
    }
    if getattr(a, "field", None):
        payload["field"] = a.field
    ev = {
        "type": "suspect.confirmed",
        "subject": sid,
        "actor": actor,
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": [{"kind": "document", "ref": f"{a.source}@{a.revision}"}],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": "Preliminary",
        "payload": payload,
    }
    sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
    print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": sid, "field": getattr(a, "field", None), "source_id": a.source, "confirmed_revision": str(a.revision), "event": sealed}, indent=2, ensure_ascii=False))
    return 0


__all__ = ["cmd_baseline", "cmd_cr", "cmd_approve", "cmd_impact", "cmd_confirm_suspect"]


def cmd_waiver(a):
    action = getattr(a, "waiver_cmd", None) or "list"
    st = cached_state()
    if action == "list":
        data = render_waivers_data(st, st, eval_time=getattr(a, "eval_time", None))
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    if action == "grant":
        check_role(a.role, "propose")
        wid = a.id
        if not wid:
            raise SotError("waiver grant requires an id (e.g. waiver.pipe_max_flow)")
        if wid in (st.get("waivers") or {}):
            raise SotError(f"waiver '{wid}' already exists")
        req_id = a.requirement
        if req_id not in (st.get("entities") or {}):
            raise SotError(f"unknown requirement '{req_id}'")
        residual_risk = (getattr(a, "residual_risk", None) or "").strip()
        if not residual_risk:
            raise SotError("waiver grant requires a non-empty --residual-risk")
        expires_at = getattr(a, "expires_at", None)
        review_by = getattr(a, "review_by", None)
        if not expires_at and not review_by:
            raise SotError("waiver grant requires either --expires-at or --review-by")
        targets = []
        if getattr(a, "targets", None):
            try:
                parsed_t = json.loads(a.targets)
                targets = parsed_t if isinstance(parsed_t, list) else [parsed_t]
            except json.JSONDecodeError:
                targets = [{"subject": t} for t in _csv_list(a.targets)]
        elif getattr(a, "subject", None):
            t_obj = {"subject": a.subject}
            if getattr(a, "field", None):
                t_obj["field"] = a.field
            if getattr(a, "cases", None):
                t_obj["cases"] = _csv_list(a.cases)
            targets = [t_obj]
        basis = {}
        if getattr(a, "basis", None):
            try:
                basis = json.loads(a.basis)
            except json.JSONDecodeError as ex:
                raise SotError(f"invalid --basis JSON: {ex}")
        if not isinstance(basis, dict):
            raise SotError("--basis must be a JSON object")
        basis.setdefault("requirement_version", st["entities"][req_id].get("version", 1))
        actor = a.actor or f"{a.role}.agent"
        head_id = state_head(st)[0]
        payload = {
            "requirement": req_id,
            "targets": targets,
            "basis": basis,
            "conditions": _csv_list(getattr(a, "conditions", None)),
            "text_conditions": _csv_list(getattr(a, "text_conditions", None)),
            "residual_risk": residual_risk,
            "requested_by": getattr(a, "requested_by", None),
            "approval_ref": getattr(a, "approval_ref", None),
            "expires_at": expires_at,
            "review_by": review_by,
        }
        ev = {
            "type": "waiver.granted",
            "subject": wid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": [{"kind": "waiver", "ref": f"{wid}:{req_id}"}],
            "parents": [head_id] if head_id else [],
            "input_set": None,
            "status": "Preliminary",
            "payload": payload,
        }
        esv = {cid: ent.get("version", 1)} if (ev.get("type") == "entity.revised" and "cid" in locals() and "ent" in locals() and isinstance(ent, dict)) else None
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_subject_versions=esv)
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "waiver_id": wid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    if action == "close":
        check_role(a.role, "propose")
        wid = a.id
        if wid not in (st.get("waivers") or {}):
            raise SotError(f"unknown waiver '{wid}'")
        actor = a.actor or f"{a.role}.agent"
        head_id = state_head(st)[0]
        fixing_cr = getattr(a, "fixing_cr", None)
        evidence = [{"kind": "waiver", "ref": f"{wid}:closed"}]
        if fixing_cr:
            evidence.append({"kind": "change_request", "ref": fixing_cr})
        ev = {
            "type": "waiver.closed",
            "subject": wid,
            "actor": actor,
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": evidence,
            "parents": [head_id] if head_id else [],
            "input_set": None,
            "status": "Verified" if "verify" in getattr(a, "_perms", set()) else "Preliminary",
            "payload": {"fixing_cr": fixing_cr},
        }
        esv = {cid: ent.get("version", 1)} if (ev.get("type") == "entity.revised" and "cid" in locals() and "ent" in locals() and isinstance(ent, dict)) else None
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False), expected_subject_versions=esv)
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "waiver_id": wid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown waiver action '{action}'")
