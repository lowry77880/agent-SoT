"""Deliverable review chain & assumption review queue (stdlib only).

Implements the physical engineering deliverable review lifecycle:
    Draft -> Checked -> Issued for Review -> Approved -> Issued (IFD | IFC)

All transitions are append-only events enforced through the single mandatory
commit gate (commit_gate.prepare_and_gate_events -> run_v2_precommit_checks).
"""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .core import SotError, sha
from .gov_principals import get_principal_context, log_bypass_attempt

__all__ = [
    "REVIEW_STATUSES",
    "ISSUE_PURPOSES",
    "CHECK_RESULTS",
    "APPROVAL_STAGES",
    "ASSUMPTION_DECISIONS",
    "NON_DELIVERABLE_KINDS",
    "REVIEW_EVENT_TYPES",
    "is_deliverable",
    "get_deliverable",
    "deliverable_content_hash",
    "deliverable_version_tag",
    "get_deliverable_originators",
    "get_deliverable_review_status",
    "list_deliverable_assumptions",
    "evaluate_completeness_gate",
    "apply_review_event",
    "on_content_event",
    "check_review_events",
    "compute_issued_downstream_suspect_items",
    "build_review_queue",
    "render_review_queue_md",
]

REVIEW_STATUSES = ("Draft", "Checked", "Issued for Review", "Approved", "Issued")
ISSUE_PURPOSES = ("IFD", "IFC")
CHECK_RESULTS = ("pass", "return_with_comments")
APPROVAL_STAGES = ("checker", "approver")
ASSUMPTION_DECISIONS = ("accepted", "returned")

NON_DELIVERABLE_KINDS = frozenset({
    "requirement",
    "decision",
    "issue",
    "change_request",
    "rejected_alternative",
    "hold_item",
    "interface_boundary",
    "missing_input",
})

REVIEW_EVENT_TYPES = (
    "review.checked",
    "review.issued_for_review",
    "review.approved",
    "review.issued",
    "review.assumption_dispositioned",
)

_METADATA_ONLY_KEYS = frozenset({"maturity_level", "completed_gates", "aliases", "page_coverage"})
_APPROVED_CR_STATUSES = frozenset({"approved", "implemented", "closed"})


def _deny(rule, ev, msg):
    log_bypass_attempt(rule, ev, msg)
    raise SotError(msg)


def _review_store(st, *, create=False):
    rs = st.get("review_state")
    if isinstance(rs, dict) and rs:
        return rs
    if not create:
        return {"deliverables": {}, "assumptions": {}}
    rs = {"deliverables": {}, "assumptions": {}}
    st["review_state"] = rs
    return rs


def get_deliverable(st, subject):
    """Return (obj, kind, is_binding) if subject is a deliverable entity or calc binding, else (None, None, False)."""
    if not subject:
        return None, None, False
    bindings = st.get("bindings") or {}
    if subject in bindings and isinstance(bindings[subject], dict):
        b = bindings[subject]
        if not b.get("retired"):
            return b, "calculation", True
    ents = st.get("entities") or {}
    ent = ents.get(subject)
    if isinstance(ent, dict):
        kind = ent.get("kind") or "entity"
        if kind not in NON_DELIVERABLE_KINDS:
            return ent, kind, False
    return None, None, False


def is_deliverable(st, subject):
    obj, _, _ = get_deliverable(st, subject)
    return obj is not None


def deliverable_content_hash(obj, is_binding):
    """Deterministic hash of the deliverable's technical content."""
    if is_binding:
        payload = {
            "engine": obj.get("engine"),
            "input_set": obj.get("input_set"),
            "inputs": obj.get("inputs"),
            "result": obj.get("result"),
            "assumptions": obj.get("assumptions"),
        }
    else:
        data = obj.get("data") if isinstance(obj.get("data"), dict) else {}
        clean_data = {k: v for k, v in data.items() if k not in _METADATA_ONLY_KEYS}
        payload = {
            "kind": obj.get("kind"),
            "title": obj.get("title"),
            "data": clean_data,
            "refs": obj.get("refs") or [],
            "tags": obj.get("tags") or [],
        }
    return sha(payload)


def deliverable_version_tag(obj, is_binding):
    if is_binding:
        runs = obj.get("runs") or []
        return max(1, len(runs))
    return int(obj.get("version") or 1)


def _is_content_revision(ev):
    """Return True if an entity.revised event modifies deliverable content (not metadata-only keys)."""
    if ev.get("type") in ("calc.bound", "calc.run_recorded"):
        return True
    if ev.get("type") != "entity.revised":
        return False
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if any(k in p for k in ("title", "refs", "tags", "field_provenance")):
        return True
    data = p.get("data")
    if isinstance(data, dict) and data:
        if any(k not in _METADATA_ONLY_KEYS for k in data):
            return True
        return False
    return True


def get_deliverable_originators(st, subject):
    """Return sorted list of all actors who authored current content since the last approved version."""
    obj, _, is_binding = get_deliverable(st, subject)
    if obj is None:
        return []
    rs = _review_store(st)
    rec = (rs.get("deliverables") or {}).get(subject) or {}
    actors = set()

    if rec.get("originators_since_approved") is not None:
        for a in rec.get("originators_since_approved") or []:
            if isinstance(a, str) and a.strip():
                actors.add(a.strip())
        if actors:
            return sorted(actors)

    last_app_ver = int(rec.get("last_approved_version") or 0)
    if is_binding:
        runs = obj.get("runs") or []
        if last_app_ver == 0:
            prov_actor = (obj.get("provenance") or {}).get("actor")
            if isinstance(prov_actor, str) and prov_actor.strip():
                actors.add(prov_actor.strip())
        for idx, run in enumerate(runs, start=1):
            if idx > last_app_ver:
                ra = (run.get("provenance") or {}).get("actor") if isinstance(run, dict) else None
                if isinstance(ra, str) and ra.strip():
                    actors.add(ra.strip())
        if not actors:
            prov_actor = (obj.get("provenance") or {}).get("actor")
            if isinstance(prov_actor, str) and prov_actor.strip():
                actors.add(prov_actor.strip())
    else:
        vers = obj.get("versions") or {}
        for vkey, vsnap in sorted(vers.items(), key=lambda kv: int(kv[0]) if str(kv[0]).isdigit() else 0):
            vnum = int(vkey) if str(vkey).isdigit() else 1
            if vnum > last_app_ver:
                va = (vsnap.get("provenance") or {}).get("actor") if isinstance(vsnap, dict) else None
                if isinstance(va, str) and va.strip():
                    actors.add(va.strip())
        if not actors:
            pa = (obj.get("provenance") or {}).get("actor")
            if isinstance(pa, str) and pa.strip():
                actors.add(pa.strip())
    return sorted(actors)


def get_deliverable_review_status(st, subject):
    """Return full review state dict for a deliverable (defaulting to Draft if never reviewed)."""
    obj, kind, is_binding = get_deliverable(st, subject)
    if obj is None:
        return None
    rs = _review_store(st)
    rec = copy.deepcopy((rs.get("deliverables") or {}).get(subject) or {})
    status = rec.get("status") or "Draft"
    cur_hash = deliverable_content_hash(obj, is_binding)
    cur_ver = deliverable_version_tag(obj, is_binding)
    return {
        "subject": subject,
        "kind": kind,
        "is_binding": is_binding,
        "status": status,
        "version": cur_ver,
        "content_hash": cur_hash,
        "originators": get_deliverable_originators(st, subject),
        "check": rec.get("check"),
        "checker_approval": rec.get("checker_approval"),
        "approver_approval": rec.get("approver_approval"),
        "issued": rec.get("issued"),
        "last_approved_version": rec.get("last_approved_version"),
        "last_reset": rec.get("last_reset"),
        "history": rec.get("history") or [],
    }


def _assumption_store_key(subject, key):
    return f"{subject}::{key}"


def list_deliverable_assumptions(st, subject):
    """Collect every assumption on a deliverable (field-level assumed provenance + data.assumptions list)."""
    obj, _, is_binding = get_deliverable(st, subject)
    if obj is None:
        return []
    rs = _review_store(st)
    disp_map = rs.get("assumptions") or {}
    out = []

    if is_binding:
        raw_list = list(obj.get("assumptions") or [])
        res = obj.get("result") if isinstance(obj.get("result"), dict) else {}
        for x in (res.get("assumptions") or []):
            if x not in raw_list:
                raw_list.append(x)
        for idx, item in enumerate(raw_list):
            akey = f"assumptions[{idx}]"
            vhash = sha({"key": akey, "value": item})
            raw_d = disp_map.get(_assumption_store_key(subject, akey))
            disp = _resolve_disposition(raw_d, vhash)
            out.append({
                "subject": subject,
                "key": akey,
                "source_type": "binding_list",
                "field": akey,
                "value": item,
                "rationale": "",
                "value_hash": vhash,
                "disposition": disp,
            })
        return out

    edata = obj.get("data") if isinstance(obj.get("data"), dict) else {}
    fp = obj.get("field_provenance")
    if not isinstance(fp, dict) or not fp:
        fp = edata.get("_provenance") if isinstance(edata.get("_provenance"), dict) else {}

    for fk, entry in sorted(fp.items()):
        if not isinstance(entry, dict):
            continue
        kind_s = str(entry.get("kind") or entry.get("status") or entry.get("origin") or "").strip().lower()
        if kind_s == "assumed":
            val = edata.get(fk)
            vhash = sha({"key": fk, "value": val})
            raw_d = disp_map.get(_assumption_store_key(subject, fk))
            disp = _resolve_disposition(raw_d, vhash)
            out.append({
                "subject": subject,
                "key": fk,
                "source_type": "field",
                "field": fk,
                "value": val,
                "rationale": entry.get("rationale") or "",
                "value_hash": vhash,
                "disposition": disp,
            })

    alist = edata.get("assumptions") if isinstance(edata.get("assumptions"), list) else []
    for idx, item in enumerate(alist):
        akey = f"assumptions[{idx}]"
        vhash = sha({"key": akey, "value": item})
        raw_d = disp_map.get(_assumption_store_key(subject, akey))
        disp = _resolve_disposition(raw_d, vhash)
        out.append({
            "subject": subject,
            "key": akey,
            "source_type": "entity_list",
            "field": akey,
            "value": item,
            "rationale": "",
            "value_hash": vhash,
            "disposition": disp,
        })
    return out


def _resolve_disposition(raw_d, cur_vhash):
    if not isinstance(raw_d, dict):
        return None
    d = copy.deepcopy(raw_d)
    if d.get("value_hash") and d["value_hash"] != cur_vhash:
        d["stale"] = True
        d["effective_state"] = "stale"
    else:
        d["stale"] = False
        d["effective_state"] = d.get("decision")
    return d


def apply_review_event(st, ev):
    """Apply a review.* event deterministically into st['review_state']."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    rs = _review_store(st, create=True)
    delivs = rs.setdefault("deliverables", {})
    assumps = rs.setdefault("assumptions", {})

    if t == "review.assumption_dispositioned":
        akey = p.get("assumption_key")
        if not akey:
            return
        assumps[_assumption_store_key(sid, akey)] = {
            "subject": sid,
            "assumption_key": akey,
            "decision": p.get("decision"),
            "basis": p.get("basis", ""),
            "value_hash": p.get("value_hash"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "principal_type": ev.get("principal_type"),
            "actor_assurance": ev.get("actor_assurance"),
            "timestamp": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
        }
        return

    obj, kind, is_binding = get_deliverable(st, sid)
    rec = delivs.setdefault(sid, {
        "status": "Draft",
        "kind": kind,
        "is_binding": is_binding,
        "originators_since_approved": None,
        "last_approved_version": 0,
        "check": None,
        "checker_approval": None,
        "approver_approval": None,
        "issued": None,
        "last_reset": None,
        "history": [],
    })
    cur_ver = deliverable_version_tag(obj, is_binding) if obj is not None else 1
    cur_hash = deliverable_content_hash(obj, is_binding) if obj is not None else None
    if rec.get("originators_since_approved") is None and obj is not None:
        rec["originators_since_approved"] = get_deliverable_originators(st, sid)

    entry = {
        "event_id": ev.get("event_id"),
        "type": t,
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "timestamp": ev.get("timestamp"),
    }

    if t == "review.checked":
        res = p.get("result")
        rec["check"] = {
            "result": res,
            "basis": p.get("basis", ""),
            "comments": list(p.get("comments") or []),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "target_version": cur_ver,
            "content_hash": cur_hash,
        }
        if res == "pass":
            rec["status"] = "Checked"
        else:
            rec["status"] = "Draft"
            rec["checker_approval"] = None
            rec["approver_approval"] = None
        entry["result"] = res
    elif t == "review.issued_for_review":
        rec["status"] = "Issued for Review"
        rec["issued_for_review"] = {
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "target_version": cur_ver,
            "content_hash": cur_hash,
        }
    elif t == "review.approved":
        stage = p.get("stage")
        sign = {
            "stage": stage,
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "principal_type": ev.get("principal_type"),
            "actor_assurance": ev.get("actor_assurance"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale", ""),
            "event_id": ev.get("event_id"),
            "target_version": cur_ver,
            "content_hash": cur_hash,
        }
        if stage == "checker":
            rec["checker_approval"] = sign
        elif stage == "approver":
            rec["approver_approval"] = sign
            rec["status"] = "Approved"
            rec["last_approved_version"] = cur_ver
        entry["stage"] = stage
    elif t == "review.issued":
        rec["status"] = "Issued"
        rec["issued"] = {
            "purpose": p.get("purpose"),
            "baseline_id": p.get("baseline_id"),
            "extends_baseline": p.get("extends_baseline"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "target_version": cur_ver,
            "content_hash": cur_hash,
        }
        entry["purpose"] = p.get("purpose")
        entry["baseline_id"] = p.get("baseline_id")

    rec.setdefault("history", []).append(entry)


def on_content_event(st, ev):
    """Automatically reset review status to Draft on any content edit after Checked."""
    rs = st.get("review_state")
    if not isinstance(rs, dict):
        return
    delivs = rs.get("deliverables")
    if not isinstance(delivs, dict):
        return
    sid = ev.get("subject")
    if sid not in delivs:
        return
    if not _is_content_revision(ev):
        return
    rec = delivs[sid]
    prev_status = rec.get("status") or "Draft"
    actor = ev.get("actor")

    if prev_status in ("Approved", "Issued"):
        rec["originators_since_approved"] = [actor] if actor else []
    else:
        orig = list(rec.get("originators_since_approved") or [])
        if actor and actor not in orig:
            orig.append(actor)
        rec["originators_since_approved"] = sorted(orig)

    if prev_status != "Draft":
        rec["status"] = "Draft"
        rec["check"] = None
        rec["checker_approval"] = None
        rec["approver_approval"] = None
        rec["last_reset"] = {
            "from_status": prev_status,
            "event_id": ev.get("event_id"),
            "actor": actor,
            "timestamp": ev.get("timestamp"),
            "reason": f"content edit ({ev.get('type')}) automatically reset status from {prev_status} to Draft",
        }
        rec.setdefault("history", []).append({
            "event_id": ev.get("event_id"),
            "type": "review.auto_reset_draft",
            "from_status": prev_status,
            "actor": actor,
            "timestamp": ev.get("timestamp"),
        })


def _require_token_human(ev, sid, action_desc, st=None):
    from .signoff_registry import is_effective_human_principal
    if ev.get("test_mode") or is_effective_human_principal(st, ev):
        return
    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance")
    if assurance != "token_bound" or ptype != "human":
        _deny(
            "FR-29.human_principal_required", ev,
            f"[FR-29.human_principal_required] {action_desc} on '{sid}' requires a token-bound human principal "
            f"(got actor={ev.get('actor')!r}, principal_type={ptype!r}, actor_assurance={assurance!r})",
        )


def check_review_events(base_st, sealed_list, mdoc=None):
    """Commit-gate enforcer for all review.* events and post-Issued calc binding edits."""
    if not sealed_list:
        return
    # Fast-path: check if any event in the batch is a review event or a content edit on an issued binding
    delivs_in_base = ((base_st.get("review_state") or {}).get("deliverables") or {})
    relevant = any(
        ev.get("type") in REVIEW_EVENT_TYPES
        or (ev.get("type") in ("calc.bound", "calc.run_recorded") and ev.get("subject") in delivs_in_base)
        for ev in sealed_list
    )
    if not relevant:
        return

    from .core import apply_event
    work_st = _lazy_copy(base_st)

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        actor = ev.get("actor")

        # Post-Issued change control for calculation bindings (entities are already enforced by governance.py)
        if t in ("calc.bound", "calc.run_recorded"):
            rec = ((work_st.get("review_state") or {}).get("deliverables") or {}).get(sid)
            if rec and rec.get("status") == "Issued":
                cr_ref = p.get("change_request_ref") or ev.get("change_request")
                ents = work_st.get("entities") or {}
                cr_ent = ents.get(cr_ref) if cr_ref else None
                cr_st = str(((cr_ent.get("data") or {}).get("cr_status") or "")).lower() if cr_ent else ""
                if not cr_ref or not cr_ent or cr_ent.get("kind") != "change_request" or cr_st not in _APPROVED_CR_STATUSES:
                    _deny(
                        "FR-29.issued_requires_cr", ev,
                        f"[FR-29.issued_requires_cr] issued calculation '{sid}' requires an approved change_request_ref before modification",
                    )
            apply_event(work_st, ev)
            continue

        if t not in REVIEW_EVENT_TYPES:
            apply_event(work_st, ev)
            continue

        obj, kind, is_binding = get_deliverable(work_st, sid)
        if obj is None:
            _deny(
                "FR-29.invalid_deliverable", ev,
                f"[FR-29.invalid_deliverable] '{sid}' does not exist or is not a reviewable deliverable",
            )
        rinfo = get_deliverable_review_status(work_st, sid)
        cur_status = rinfo["status"]
        originators = rinfo["originators"]

        if t == "review.checked":
            res = p.get("result")
            basis = p.get("basis")
            if res not in CHECK_RESULTS:
                _deny("FR-29.invalid_check", ev, f"[FR-29.invalid_check] result must be one of {CHECK_RESULTS}, got {res!r}")
            if not isinstance(basis, str) or not basis.strip():
                _deny("FR-29.missing_basis", ev, "[FR-29.missing_basis] review.checked requires a non-empty basis describing what was independently re-derived")
            if actor in originators:
                _deny(
                    "FR-29.self_check_denied", ev,
                    f"[FR-29.self_check_denied] actor '{actor}' is an originator of '{sid}' ({originators}) and cannot check their own work",
                )
            if res == "pass" and cur_status != "Draft":
                _deny(
                    "FR-29.invalid_transition", ev,
                    f"[FR-29.invalid_transition] review.checked (pass) requires status 'Draft', got '{cur_status}' on '{sid}'",
                )
            if res == "return_with_comments" and cur_status not in ("Draft", "Checked", "Issued for Review"):
                _deny(
                    "FR-29.invalid_transition", ev,
                    f"[FR-29.invalid_transition] review.checked (return_with_comments) not allowed from status '{cur_status}' on '{sid}'",
                )

        elif t == "review.issued_for_review":
            if cur_status != "Checked":
                _deny(
                    "FR-29.invalid_transition", ev,
                    f"[FR-29.invalid_transition] review.issued_for_review requires status 'Checked', got '{cur_status}' on '{sid}'",
                )
            gate = evaluate_completeness_gate(work_st, sid)
            if not gate["ok"]:
                reasons = "; ".join(b["message"] for b in gate["blockers"])
                _deny(
                    "FR-29.completeness_gate_blocked", ev,
                    f"[FR-29.completeness_gate_blocked] '{sid}' failed completeness gate for Issued for Review: {reasons}",
                )

        elif t == "review.approved":
            _require_token_human(ev, sid, "review.approved", st=work_st)
            stage = p.get("stage")
            if stage not in APPROVAL_STAGES:
                _deny("FR-29.invalid_stage", ev, f"[FR-29.invalid_stage] approval stage must be 'checker' or 'approver', got {stage!r}")
            if cur_status != "Issued for Review":
                _deny(
                    "FR-29.invalid_transition", ev,
                    f"[FR-29.invalid_transition] review.approved requires status 'Issued for Review', got '{cur_status}' on '{sid}'",
                )
            if actor in originators:
                _deny(
                    "FR-29.originator_approval_denied", ev,
                    f"[FR-29.originator_approval_denied] actor '{actor}' is an originator of '{sid}' and cannot approve it",
                )
            chk_app = rinfo.get("checker_approval")
            if stage == "checker":
                if chk_app is not None:
                    _deny(
                        "FR-29.duplicate_checker_approval", ev,
                        f"[FR-29.duplicate_checker_approval] '{sid}' already has human checker approval from '{chk_app.get('actor')}'",
                    )
            elif stage == "approver":
                in_tm = bool(isinstance(work_st, dict) and work_st.get("test_mode"))
                eff_chk = chk_app
                if eff_chk is None and in_tm:
                    chk_rec = rinfo.get("check")
                    if isinstance(chk_rec, dict) and chk_rec.get("result") == "pass" and chk_rec.get("actor") not in originators:
                        eff_chk = chk_rec
                if eff_chk is None:
                    _deny(
                        "FR-29.checker_approval_required", ev,
                        f"[FR-29.checker_approval_required] '{sid}' requires {'checker approval or passing independent check' if in_tm else 'human checker approval'} before approver sign-off",
                    )
                if eff_chk.get("actor") == actor:
                    _deny(
                        "FR-29.same_checker_and_approver", ev,
                        f"[FR-29.same_checker_and_approver] approver '{actor}' must be different from checker '{eff_chk.get('actor')}' on '{sid}'",
                    )

        elif t == "review.issued":
            _require_token_human(ev, sid, "review.issued", st=work_st)
            purpose = p.get("purpose")
            if purpose not in ISSUE_PURPOSES:
                _deny("FR-29.invalid_purpose", ev, f"[FR-29.invalid_purpose] issue purpose must be one of {ISSUE_PURPOSES}, got {purpose!r}")
            if cur_status != "Approved":
                _deny(
                    "FR-29.invalid_transition", ev,
                    f"[FR-29.invalid_transition] review.issued requires status 'Approved', got '{cur_status}' on '{sid}'",
                )

        elif t == "review.assumption_dispositioned":
            _require_token_human(ev, sid, "review.assumption_dispositioned", st=work_st)
            if actor in originators:
                _deny(
                    "FR-29.originator_assumption_denied", ev,
                    f"[FR-29.originator_assumption_denied] actor '{actor}' is an originator of '{sid}' and cannot disposition its assumptions",
                )
            decision = p.get("decision")
            basis = p.get("basis")
            akey = p.get("assumption_key")
            if decision not in ASSUMPTION_DECISIONS:
                _deny("FR-29.invalid_decision", ev, f"[FR-29.invalid_decision] decision must be 'accepted' or 'returned', got {decision!r}")
            if not isinstance(basis, str) or not basis.strip():
                _deny("FR-29.missing_basis", ev, "[FR-29.missing_basis] assumption disposition requires a non-empty basis")
            assumps = list_deliverable_assumptions(work_st, sid)
            matched = [a for a in assumps if a["key"] == akey]
            if not matched:
                avail = [a["key"] for a in assumps]
                _deny(
                    "FR-29.unknown_assumption", ev,
                    f"[FR-29.unknown_assumption] assumption '{akey}' not found on '{sid}' (available: {avail})",
                )

        apply_event(work_st, ev)



from .review_queue import (  # noqa: E402
    build_review_queue,
    compute_issued_downstream_suspect_items,
    evaluate_completeness_gate,
    render_review_queue_md,
)
