"""Clean-room governance rules: FR-16, FR-25, FR-08 and unified commit-time gate (stdlib only)."""
from fnmatch import fnmatchcase

from .core import SotError
from .gov_principals import (
    HUMAN_REQUIRED_TIERS,
    MATURITY_LEVELS,
    PRINCIPAL_TYPES,
    apply_principal_defaults,
    audit_log_path,
    check_human_principal,
    clear_principal_context,
    ent_requires_human,
    get_principal_context,
    list_subsystem_maturity,
    log_bypass_attempt,
    read_bypass_audit,
    resolve_token_principal,
    set_principal_context,
    validate_maturity_fields,
)

HOLD_KINDS = ("HOLD", "TBC", "TBD", "deferred_next_phase")
HOLD_CLOSED_STATUSES = frozenset({"closed", "resolved", "cleared", "superseded", "withdrawn"})
_CLOSED_OR_APPROVED_STATUSES = frozenset({
    "approved", "authoritative", "afc", "closed", "resolved", "verified", "issued", "baseline",
})
_APPROVED_CR_STATUSES = frozenset({"approved", "implemented", "closed"})
_CREATE_TYPES = frozenset({"project.defined", "entity.created", "requirement.defined", "decision.recorded"})
_MUTATE_TYPES = _CREATE_TYPES | frozenset({"entity.revised", "status.changed"})


def _matches_target(pattern, subject, field=None):
    pat = str(pattern or "").strip()
    if not pat or not subject:
        return False
    if pat == subject or (field and pat == f"{subject}.{field}"):
        return True
    if "." in pat and pat.startswith(subject + ".") and field is None:
        return True
    if any(c in pat for c in "*?["):
        return fnmatchcase(subject, pat) or bool(field and fnmatchcase(f"{subject}.{field}", pat))
    return False


def _cr_targets(st, cr_ent):
    from .governance import _cr_target_entries
    ents = st.get("entities") or {}
    out, seen = [], set()
    for pat, _ in _cr_target_entries(cr_ent):
        pat_s = str(pat)
        if any(c in pat_s for c in "*?["):
            matched = [eid for eid in ents if fnmatchcase(eid, pat_s)]
        elif pat_s in ents:
            matched = [pat_s]
        else:
            prefix = pat_s.rsplit(".", 1)[0] if "." in pat_s else pat_s
            matched = [prefix] if prefix in ents else [pat_s]
        for eid in matched:
            if eid not in seen:
                seen.add(eid)
                out.append(eid)
    return out


# ---------------- FR-16: Rejected Alternatives ----------------

def validate_rejected_alternative_data(sid, data):
    errs = []
    if not isinstance(data, dict):
        return [f"[FR-16.schema] rejected_alternative '{sid}' requires a data object"]
    for req_str in ("option", "decider", "phase", "decision_ref"):
        v = data.get(req_str)
        if not isinstance(v, str) or not v.strip():
            errs.append(f"[FR-16.schema] rejected_alternative '{sid}' missing non-empty string field '{req_str}'")
    reason = data.get("reason")
    if isinstance(reason, str):
        if not reason.strip():
            errs.append(f"[FR-16.schema] rejected_alternative '{sid}' missing non-empty 'reason'")
    elif isinstance(reason, list):
        if not reason or not all(isinstance(x, str) and x.strip() for x in reason):
            errs.append(f"[FR-16.schema] rejected_alternative '{sid}' 'reason' list must contain non-empty strings")
    else:
        errs.append(f"[FR-16.schema] rejected_alternative '{sid}' missing 'reason' (string or list of strings)")
    ev_refs = data.get("evidence_refs")
    if not isinstance(ev_refs, list) or not ev_refs or not all(isinstance(x, str) and x.strip() for x in ev_refs):
        errs.append(f"[FR-16.schema] rejected_alternative '{sid}' requires non-empty list 'evidence_refs'")
    reopen = data.get("reopen_conditions")
    if not isinstance(reopen, list) or not all(isinstance(x, str) and x.strip() for x in reopen):
        errs.append(f"[FR-16.schema] rejected_alternative '{sid}' requires list of strings 'reopen_conditions'")
    return errs


def query_rejected_alternatives(st, subject=None, subsystem=None, decision=None, topic=None, phase=None, query=None):
    """Query first-class rejected_alternative entities by subject, subsystem, decision, topic, phase, or text."""
    ents = st.get("entities") or {}
    results = []
    q_low = query.lower().strip() if isinstance(query, str) and query.strip() else None
    for sid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "rejected_alternative":
            continue
        d = ent.get("data") or {}
        if decision and d.get("decision_ref") != decision:
            continue
        if phase and str(d.get("phase", "")).lower() != phase.lower():
            continue
        if subsystem:
            sub_low = subsystem.lower()
            sub_vals = [str(d.get("subsystem", "")).lower(), str(d.get("topic", "")).lower()]
            sub_vals.extend(str(t).lower() for t in (ent.get("tags") or []))
            sub_vals.extend(str(r).lower() for r in (ent.get("refs") or []))
            if not any(sub_low in v for v in sub_vals if v):
                continue
        if topic:
            hay = " ".join([
                str(d.get("topic", "")), str(d.get("subsystem", "")), str(d.get("option", "")),
                str(ent.get("title", "")), " ".join(str(t) for t in (ent.get("tags") or [])),
            ]).lower()
            if topic.lower() not in hay:
                continue
        if subject:
            dec_ent = ents.get(d.get("decision_ref") or "")
            dec_refs = (dec_ent.get("refs") or []) if isinstance(dec_ent, dict) else []
            dec_targets = ((dec_ent.get("data") or {}).get("targets") or []) if isinstance(dec_ent, dict) else []
            if not (sid == subject or d.get("decision_ref") == subject or d.get("subsystem") == subject
                    or subject in (ent.get("refs") or []) or subject in dec_refs or subject in dec_targets):
                continue
        if q_low:
            reason_s = d.get("reason") if isinstance(d.get("reason"), str) else " ".join(d.get("reason") or [])
            hay = " ".join([
                sid, str(ent.get("title", "")), str(d.get("option", "")), str(reason_s),
                str(d.get("subsystem", "")), str(d.get("topic", "")), str(d.get("decision_ref", "")),
                " ".join(str(x) for x in (d.get("reopen_conditions") or [])),
                " ".join(str(x) for x in (d.get("evidence_refs") or [])),
            ]).lower()
            if q_low not in hay:
                continue
        results.append({
            "subject": sid, "title": ent.get("title"), "status": ent.get("status"),
            "option": d.get("option"), "reason": d.get("reason"),
            "evidence_refs": d.get("evidence_refs") or [], "decider": d.get("decider"),
            "phase": d.get("phase"), "reopen_conditions": d.get("reopen_conditions") or [],
            "decision_ref": d.get("decision_ref"), "subsystem": d.get("subsystem"), "topic": d.get("topic"),
        })
    return results


# ---------------- FR-25: First-Class Hold Items ----------------

def validate_hold_item_data(sid, data):
    errs = []
    if not isinstance(data, dict):
        return [f"[FR-25.schema] hold_item '{sid}' requires a data object"]
    blocks = data.get("blocks")
    if not isinstance(blocks, list) or not blocks or not all(isinstance(x, str) and x.strip() for x in blocks):
        errs.append(f"[FR-25.schema] hold_item '{sid}' requires non-empty list 'blocks'")
    hk = data.get("hold_kind", "HOLD")
    if hk not in HOLD_KINDS:
        errs.append(f"[FR-25.schema] hold_item '{sid}' invalid hold_kind {hk!r}; expected one of {list(HOLD_KINDS)}")
    owner = data.get("owner")
    if not isinstance(owner, str) or not owner.strip():
        errs.append(f"[FR-25.schema] hold_item '{sid}' requires non-empty string 'owner'")
    return errs


def is_hold_item_open(ent):
    if not isinstance(ent, dict) or ent.get("kind") != "hold_item":
        return False
    d = ent.get("data") or {}
    hs = str(d.get("hold_status", "open")).strip().lower()
    st_s = str(ent.get("status", "")).strip().lower()
    return hs not in HOLD_CLOSED_STATUSES and st_s not in HOLD_CLOSED_STATUSES


def blocking_hold_items(st, subject, field=None):
    """Return list of (hold_id, hold_entity) for open hold_items whose blocks[] match subject."""
    ents = st.get("entities") or {}
    found = []
    for hid, ent in sorted(ents.items()):
        if not is_hold_item_open(ent):
            continue
        blocks = (ent.get("data") or {}).get("blocks") or []
        if any(_matches_target(pat, subject, field) for pat in blocks):
            found.append((hid, ent))
    return found


def check_hold_item_blocks_verification(st, rid, req):
    """Return FR-25 error messages if any open hold_item blocks verification of requirement rid."""
    errs, seen = [], set()
    targets = [rid]
    if isinstance(req, dict):
        targets.extend(r for r in (req.get("refs") or []) if isinstance(r, str))
        t = (req.get("data") or {}).get("target")
        if isinstance(t, str):
            targets.append(t)
        elif isinstance(t, list):
            targets.extend(x for x in t if isinstance(x, str))
    for tgt in targets:
        for hid, hent in blocking_hold_items(st, tgt):
            if (hid, tgt) in seen:
                continue
            seen.add((hid, tgt))
            hd = hent.get("data") or {}
            phase = hd.get("closure_phase") or hd.get("required_by_phase") or "unspecified"
            errs.append(
                f"[FR-25.hold_blocks_verification] open {hd.get('hold_kind', 'HOLD')} '{hid}' "
                f"(owner={hd.get('owner')}, closure_phase={phase}) blocks verification of '{rid}' via target '{tgt}'"
            )
    return errs


# ---------------- FR-08: Interface Boundaries & Dual-Party Approval ----------------

def validate_interface_boundary_data(sid, data):
    errs = []
    if not isinstance(data, dict):
        return [f"[FR-08.interface_boundary_schema] interface_boundary '{sid}' requires a data object"]
    parties = data.get("parties")
    if not isinstance(parties, list) or len({str(p).strip() for p in parties if isinstance(p, str) and p.strip()}) < 2:
        errs.append(f"[FR-08.interface_boundary_schema] interface_boundary '{sid}' requires 'parties' with at least 2 distinct organizations")
    targets = data.get("controlled_targets") or data.get("parameters") or data.get("scope_targets")
    if not isinstance(targets, list) or not targets or not all(isinstance(x, str) and x.strip() for x in targets):
        errs.append(f"[FR-08.interface_boundary_schema] interface_boundary '{sid}' requires non-empty list 'controlled_targets'")
    return errs


def matching_interface_boundaries(st, subject, field=None):
    """Return list of (boundary_id, boundary_entity) whose controlled_targets match subject."""
    ents = st.get("entities") or {}
    found = []
    for bid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "interface_boundary":
            continue
        if str(ent.get("status", "")).lower() in ("superseded", "retired"):
            continue
        d = ent.get("data") or {}
        targets = d.get("controlled_targets") or d.get("parameters") or d.get("scope_targets") or []
        if any(_matches_target(pat, subject, field) for pat in targets):
            found.append((bid, ent))
    return found


def requires_human_approval(st, subject, ent=None):
    """True when approving/finalizing subject requires a token-bound human principal."""
    ents = st.get("entities") or {}
    cur = ent if ent is not None else ents.get(subject)
    if ent_requires_human(cur):
        return True
    if isinstance(cur, dict) and cur.get("kind") == "change_request":
        for tid in _cr_targets(st, cur):
            if ent_requires_human(ents.get(tid)) or matching_interface_boundaries(st, tid):
                return True
    return bool(matching_interface_boundaries(st, subject))


def _resolve_approval_party(rec_or_ev, boundary_data):
    p = rec_or_ev.get("payload") or {}
    party = p.get("party") or rec_or_ev.get("party")
    if isinstance(party, str) and party.strip():
        return party.strip()
    actor, role = rec_or_ev.get("actor"), rec_or_ev.get("role")
    for key, val in (("party_actors", actor), ("party_roles", role)):
        mapping = boundary_data.get(key) or {}
        if isinstance(mapping, dict) and val:
            for pname, vals in mapping.items():
                if isinstance(vals, list) and val in vals:
                    return str(pname)
    return None


def _check_dual_party(st, target_sid, cr_id=None, field=None):
    errs = []
    bounds = matching_interface_boundaries(st, target_sid, field=field)
    if not bounds:
        return errs
    subj_set = {s for s in (cr_id, target_sid) if s}
    for bid, bent in bounds:
        bd = bent.get("data") or {}
        req_parties = {str(p).strip() for p in (bd.get("parties") or []) if isinstance(p, str) and p.strip()}
        by_party, by_actor = {}, {}
        for rec in (st.get("approvals") or []):
            if rec.get("subject") not in subj_set or rec.get("decision", "approved") != "approved":
                continue
            party = _resolve_approval_party(rec, bd)
            if party and party in req_parties:
                actor = rec.get("actor") or rec.get("role") or "unknown"
                by_party[party] = actor
                by_actor.setdefault(actor, set()).add(party)
        missing = sorted(req_parties - set(by_party.keys()))
        if missing:
            errs.append((
                "FR-08.dual_party_approval_required",
                f"[FR-08.dual_party_approval_required] interface_boundary '{bid}' controls '{target_sid}'; "
                f"approved parties={sorted(by_party.keys())}, missing required approvals from {missing}",
            ))
        for actor, pset in by_actor.items():
            if len(pset) > 1:
                errs.append((
                    "FR-08.distinct_party_approvers_required",
                    f"[FR-08.distinct_party_approvers_required] actor '{actor}' cannot approve for multiple parties "
                    f"{sorted(pset)} on interface_boundary '{bid}'",
                ))
    return errs


# ---------------- Unified Write-Time Enforcement ----------------

def check_cr_governance_events(base_st, events, log_bypasses=False):
    """Validate FR-16, FR-25, FR-22, FR-08, FR-26 across a batch of new events."""
    from .preflight import can_control_holds
    from .snapshots import clone_state_shallow, cow_apply

    errors, st, copied, cloned = [], base_st, set(), False

    def record_err(rule, msg, ev):
        if msg not in errors:
            errors.append(msg)
        if log_bypasses:
            log_bypass_attempt(rule, ev, msg)

    for i, ev in enumerate(events):
        t, sid = ev.get("type"), ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        ents = st.get("entities") or {}
        before = ents.get(sid)

        if not cloned and (len(events) > 1 or t in _MUTATE_TYPES or t == "approval.recorded"):
            st = clone_state_shallow(base_st)
            copied = set()
            cloned = True

        if t == "approval.recorded" and p.get("decision", "approved") != "rejected":
            for hid, hent in blocking_hold_items(st, sid):
                hd = hent.get("data") or {}
                record_err("FR-25.hold_blocks_approval",
                           f"[FR-25.hold_blocks_approval] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks approval of '{sid}'", ev)
            if isinstance(before, dict) and before.get("kind") == "change_request":
                for tid in _cr_targets(st, before):
                    for hid, hent in blocking_hold_items(st, tid):
                        hd = hent.get("data") or {}
                        record_err("FR-25.hold_blocks_approval",
                                   f"[FR-25.hold_blocks_approval] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks approval of CR '{sid}' targeting '{tid}'", ev)
            if requires_human_approval(st, sid, before):
                for rule, msg in check_human_principal(ev, sid, "approval"):
                    record_err(rule, msg, ev)
            party = p.get("party") or ev.get("party")
            if party and ev.get("actor"):
                for rec in (st.get("approvals") or []):
                    if rec.get("subject") == sid and rec.get("decision", "approved") == "approved" and rec.get("actor") == ev.get("actor"):
                        prev_party = rec.get("party")
                        if prev_party and prev_party != party:
                            record_err("FR-08.distinct_party_approvers_required",
                                       f"[FR-08.distinct_party_approvers_required] actor '{ev.get('actor')}' already approved '{sid}' for party '{prev_party}' and cannot also approve for '{party}'", ev)

        elif t == "issue.resolved":
            for hid, hent in blocking_hold_items(st, sid):
                hd = hent.get("data") or {}
                record_err("FR-25.hold_blocks_closure",
                           f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks resolving issue '{sid}'", ev)

        elif t == "vv.recorded" and p.get("result") in ("pass", "waived"):
            for msg in check_hold_item_blocks_verification(st, sid, before):
                record_err("FR-25.hold_blocks_verification", msg, ev)

        elif t in ("stage.written", "governing.set") and (t == "governing.set" or p.get("set_governing")):
            cr_id = p.get("change_request") or ev.get("change_request")
            for rule, msg in _check_dual_party(st, sid, cr_id=cr_id, field=p.get("field")):
                record_err(rule, msg, ev)

        if t in _MUTATE_TYPES:
            cow_apply(st, ev, copied)
            after = (st.get("entities") or {}).get(sid)
            if t == "status.changed" and before is None:
                after = None
            if after is not None:
                kind, ad = after.get("kind"), after.get("data") or {}
                if kind == "rejected_alternative":
                    for msg in validate_rejected_alternative_data(sid, ad):
                        record_err("FR-16.schema", msg, ev)
                elif kind == "hold_item":
                    for msg in validate_hold_item_data(sid, ad):
                        record_err("FR-25.schema", msg, ev)
                    if before is not None and is_hold_item_open(before) and not is_hold_item_open(after):
                        if not can_control_holds(ev.get("role")):
                            record_err("FR-25.hold_release_unauthorized",
                                       f"[FR-25.hold_release_unauthorized] role '{ev.get('role')}' cannot close/release hold_item '{sid}'; requires reviewer with 'propose' and 'verify' permissions", ev)
                elif kind == "interface_boundary":
                    for msg in validate_interface_boundary_data(sid, ad):
                        record_err("FR-08.interface_boundary_schema", msg, ev)
                for msg in validate_maturity_fields(sid, ad):
                    record_err("FR-26.invalid_maturity_level" if "maturity_level" in msg else "FR-26.invalid_gate", msg, ev)

                new_status = str(after.get("status", "")).strip().lower()
                old_status = str(before.get("status", "")).strip().lower() if before else ""
                if new_status in _CLOSED_OR_APPROVED_STATUSES and new_status != old_status and kind != "hold_item":
                    for hid, hent in blocking_hold_items(st, sid):
                        hd = hent.get("data") or {}
                        record_err("FR-25.hold_blocks_closure",
                                   f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks transitioning '{sid}' to status '{after.get('status')}'", ev)
                    if requires_human_approval(st, sid, after):
                        for rule, msg in check_human_principal(ev, sid, f"status transition to '{after.get('status')}'"):
                            record_err(rule, msg, ev)

                if t == "entity.revised" and before is not None and isinstance(p.get("data"), dict) and p.get("data") and kind != "interface_boundary":
                    cr_id = p.get("change_request") or ev.get("change_request")
                    for rule, msg in _check_dual_party(st, sid, cr_id=cr_id):
                        record_err(rule, msg, ev)

                if kind == "change_request" and isinstance(ad, dict):
                    cr_st = str(ad.get("cr_status", "")).strip().lower()
                    pd = p.get("data") or {}
                    transitioned = before is None or (isinstance(pd, dict) and ("cr_status" in pd or "affected_targets" in pd))
                    if cr_st in _APPROVED_CR_STATUSES and transitioned:
                        for tid in _cr_targets(st, after):
                            for hid, hent in blocking_hold_items(st, tid):
                                hd = hent.get("data") or {}
                                record_err("FR-25.hold_blocks_closure",
                                           f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks CR '{sid}' advancing to '{cr_st}' on target '{tid}'", ev)
                            for rule, msg in _check_dual_party(st, tid, cr_id=sid):
                                record_err(rule, msg, ev)
                        if requires_human_approval(st, sid, after):
                            for rule, msg in check_human_principal(ev, sid, f"change_request transition to '{cr_st}'"):
                                record_err(rule, msg, ev)
        elif cloned and i < len(events) - 1:
            cow_apply(st, ev, copied)

    return list(dict.fromkeys(errors))


def enforce_cr_governance_events(base_st, events):
    """Enforce FR-16/FR-25/FR-22/FR-08/FR-26 at commit time, logging bypass attempts on failure."""
    errors = check_cr_governance_events(base_st, events, log_bypasses=True)
    if errors:
        raise SotError("governance rule violation (log unchanged):" + "".join("\n  " + e for e in errors))
