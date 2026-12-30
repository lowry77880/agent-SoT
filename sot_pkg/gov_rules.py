"""Clean-room governance rules: FR-16, FR-25, FR-08 and unified commit-time gate (stdlib only)."""
from fnmatch import fnmatchcase
import hashlib

from .core import SotError, canonical
from .gov_principals import (
    HUMAN_REQUIRED_TIERS, MATURITY_LEVELS, PRINCIPAL_TYPES, apply_principal_defaults,
    audit_log_path, check_human_principal, clear_principal_context, ent_human_trigger,
    ent_requires_human, get_principal_context, list_subsystem_maturity, log_bypass_attempt,
    read_bypass_audit, resolve_token_principal, set_principal_context, validate_maturity_fields,
)

_METADATA_ONLY_DATA_KEYS = frozenset({"maturity_level", "completed_gates", "aliases", "page_coverage"})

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


def _authority_policy_mode(st):
    """Return active authority_policy mode ('off'|'warn'|'enforce') without failing on minimal stores."""
    try:
        from .governance import load_authority_policy
        pol = load_authority_policy(st=st)
        if isinstance(pol, dict):
            return str(pol.get("mode") or "off").strip().lower()
    except Exception:
        pass
    return "off"


def human_approval_trigger(st, subject, ent=None):
    """Return human-readable reason why subject requires a token-bound human principal, or None."""
    ents = st.get("entities") or {}
    cur = ent if ent is not None else ents.get(subject)
    mode = _authority_policy_mode(st)
    trig = ent_human_trigger(cur, authority_policy_mode=mode)
    if trig:
        return trig
    if isinstance(cur, dict) and cur.get("kind") == "change_request":
        for tid in _cr_targets(st, cur):
            t_trig = ent_human_trigger(ents.get(tid), authority_policy_mode=mode)
            if t_trig:
                return f"CR target '{tid}' ({t_trig})"
            bnds = matching_interface_boundaries(st, tid)
            if bnds:
                return f"CR target '{tid}' controlled by interface_boundary '{bnds[0][0]}'"
    bnds = matching_interface_boundaries(st, subject)
    if bnds:
        return f"interface_boundary '{bnds[0][0]}'"
    return None


def requires_human_approval(st, subject, ent=None):
    """True when approving/finalizing subject requires a token-bound human principal."""
    return human_approval_trigger(st, subject, ent=ent) is not None


def _changed_data_keys(before, p_data):
    if not isinstance(p_data, dict):
        return set()
    b_data = (before.get("data") or {}) if isinstance(before, dict) else {}
    return {k for k, v in p_data.items() if b_data.get(k) != v}


def _is_metadata_only_revision(before, p, new_status, old_status):
    if before is None or new_status != old_status:
        return False
    p_data = p.get("data")
    if not isinstance(p_data, dict):
        return False
    changed = _changed_data_keys(before, p_data)
    if not changed or not (changed <= _METADATA_ONLY_DATA_KEYS):
        return False
    if p.get("field_provenance"):
        return False
    for mk in ("title", "kind", "refs", "tags"):
        if mk in p and p.get(mk) != before.get(mk):
            return False
    return True


def _is_candidate_only_revision(before, p, new_status, old_status):
    if before is None or new_status != old_status or p.get("field_provenance"):
        return False
    for mk in ("title", "kind", "refs", "tags"):
        if mk in p and p.get(mk) != before.get(mk):
            return False
    p_data = p.get("data")
    if not isinstance(p_data, dict):
        return False
    changed = _changed_data_keys(before, p_data)
    if not changed:
        return False
    from .candidate_ops import is_candidate_only_field_update
    b_data = before.get("data") or {}
    for k in changed:
        nv, ov = p_data.get(k), b_data.get(k)
        if is_candidate_only_field_update(ov, nv):
            continue
        if isinstance(nv, dict) and isinstance(nv.get("$candidates"), list) and set(nv.keys()) <= {"$candidates", "value", "governing"}:
            if isinstance(ov, dict) and "$candidates" in ov and nv.get("value") == ov.get("value") and nv.get("governing") == ov.get("governing"):
                continue
            if ov is None and set(nv.keys()) == {"$candidates"}:
                continue
        return False
    return True


def compute_change_payload_hash(ev_or_data):
    """Return canonical SHA-256 hex digest for binding an approval to a specific change payload."""
    if isinstance(ev_or_data, dict) and "type" in ev_or_data and "payload" in ev_or_data:
        p = ev_or_data.get("payload") if isinstance(ev_or_data.get("payload"), dict) else {}
        body = p.get("data") if ev_or_data.get("type") == "entity.revised" and isinstance(p.get("data"), dict) else p
    else:
        body = ev_or_data
    return hashlib.sha256(canonical(body).encode("utf-8")).hexdigest()


def _event_seq(rec_or_ev):
    if not isinstance(rec_or_ev, dict):
        return None
    s = rec_or_ev.get("seq")
    if isinstance(s, int):
        return s
    eid = rec_or_ev.get("event_id")
    if isinstance(eid, str) and eid.startswith("evt-"):
        try:
            return int(eid.split("-", 1)[1])
        except ValueError:
            return None
    return None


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


def _approval_eligibility(st, rec, target_sid, cr_id, ev, before, consumed_ids):
    """Return 'ok', 'payload_mismatch', or 'ineligible' for one approval record (validating authority at USE time)."""
    from .gov_conflicts import is_approval_record_authentic
    if not is_approval_record_authentic(st, rec):
        return "ineligible"
    eid = rec.get("event_id")
    if eid and consumed_ids and eid in consumed_ids:
        return "ineligible"
    subj = rec.get("subject")
    rec_cr = rec.get("change_request")
    is_cr_approval = bool(cr_id and (subj == cr_id or (subj == target_sid and rec_cr == cr_id)))
    is_direct = (subj == target_sid and (not rec_cr or rec_cr == cr_id))
    if not (is_cr_approval or is_direct):
        return "ineligible"
    if is_cr_approval and subj == cr_id:
        cr_ent = (st.get("entities") or {}).get(cr_id)
        if not isinstance(cr_ent, dict) or cr_ent.get("kind") != "change_request":
            return "ineligible"
        cr_hist = cr_ent.get("history") or []
        cr_first_seq = _event_seq({"event_id": cr_hist[0]}) if cr_hist else None
        rec_seq = _event_seq(rec)
        if cr_first_seq is None or (rec_seq is not None and rec_seq <= cr_first_seq):
            return "ineligible"
        snap_targets = rec.get("approved_targets")
        if isinstance(snap_targets, list):
            if not any(_matches_target(pat, target_sid) for pat in snap_targets):
                return "ineligible"
        elif target_sid not in _cr_targets(st, cr_ent):
            return "ineligible"

    # Reject reuse of approvals from an already implemented/closed CR (except when advancing the CR itself)
    if is_cr_approval and ev is not None and ev.get("subject") != cr_id:
        cr_ent = (st.get("entities") or {}).get(cr_id)
        if isinstance(cr_ent, dict):
            cr_st = str((cr_ent.get("data") or {}).get("cr_status", "")).strip().lower()
            if cr_st in ("implemented", "closed"):
                return "ineligible"

    # Bind direct entity approvals to the target's current version and post-last-write sequence (FR-08 3f)
    if before is not None and (ev is None or ev.get("subject") == target_sid):
        tv = rec.get("target_version")
        if is_direct and tv is not None and tv != before.get("version"):
            return "ineligible"
        rec_seq = _event_seq(rec)
        hist = before.get("history") or []
        if rec_seq is not None and hist:
            last_seq = _event_seq({"event_id": hist[-1]})
            if last_seq is not None and rec_seq <= last_seq:
                return "ineligible"

    # Bind to payload_hash when recorded on the approval
    req_hash = rec.get("payload_hash")
    if req_hash and ev is not None and ev.get("type") in ("entity.revised", "stage.written", "governing.set"):
        if compute_change_payload_hash(ev) != req_hash:
            return "payload_mismatch"
    return "ok"


def _check_dual_party(st, target_sid, cr_id=None, field=None, ev=None, before=None, bounds_override=None, consumed_ids=None):
    errs = []
    bounds = bounds_override if bounds_override is not None else matching_interface_boundaries(st, target_sid, field=field)
    if not bounds:
        return errs
    cur_before = before if before is not None else (st.get("entities") or {}).get(target_sid)
    used_ids = set()
    for bid, bent in bounds:
        bd = bent.get("data") or {}
        req_parties = {str(p).strip() for p in (bd.get("parties") or []) if isinstance(p, str) and p.strip()}
        by_party, by_actor, mismatched_parties = {}, {}, set()
        for rec in (st.get("approvals") or []):
            elig = _approval_eligibility(st, rec, target_sid, cr_id, ev, cur_before, consumed_ids)
            if elig == "ineligible":
                continue
            party = _resolve_approval_party(rec, bd)
            if not (party and party in req_parties):
                continue
            if elig == "payload_mismatch":
                mismatched_parties.add(party)
                continue
            actor = rec.get("actor") or rec.get("role") or "unknown"
            by_party[party] = actor
            by_actor.setdefault(actor, set()).add(party)
            if rec.get("event_id"):
                used_ids.add(rec["event_id"])
        for mp in sorted(mismatched_parties - set(by_party.keys())):
            errs.append((
                "FR-08.approval_payload_mismatch",
                f"[FR-08.approval_payload_mismatch] party '{mp}' approval on '{target_sid}' (interface_boundary '{bid}') "
                f"is bound to a different payload_hash and cannot authorize this change",
            ))
        missing = sorted(req_parties - set(by_party.keys()))
        if missing:
            errs.append((
                "FR-08.dual_party_approval_required",
                f"[FR-08.dual_party_approval_required] interface_boundary '{bid}' controls '{target_sid}'; "
                f"active approved parties for this change={sorted(by_party.keys())}, missing required approvals from {missing}",
            ))
        for actor, pset in by_actor.items():
            if len(pset) > 1:
                errs.append((
                    "FR-08.distinct_party_approvers_required",
                    f"[FR-08.distinct_party_approvers_required] actor '{actor}' cannot approve for multiple parties "
                    f"{sorted(pset)} on interface_boundary '{bid}'",
                ))
    if not errs and consumed_ids is not None:
        consumed_ids.update(used_ids)
    return errs


from .gov_conflicts import interface_party_signoffs  # noqa: E402,F401


def audit_verified_interface_signoffs(st):
    from .gov_conflicts import audit_verified_interface_signoffs as _audit
    return _audit(st, _CLOSED_OR_APPROVED_STATUSES, interface_party_signoffs)

# ---------------- Unified Write-Time Enforcement ----------------

def check_cr_governance_events(base_st, events, log_bypasses=False):
    """Validate FR-16, FR-25, FR-22, FR-08, FR-26 across a batch of new events."""
    from .preflight import can_control_holds
    from .snapshots import clone_state_shallow, cow_apply

    errors, st, copied, cloned = [], base_st, set(), False
    consumed_approvals = set()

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

        from .authority import evaluate_authority_table
        if not cloned and (len(events) > 1 or t in _MUTATE_TYPES or t == "approval.recorded"):
            st = clone_state_shallow(base_st)
            copied = set()
            cloned = True
        if t not in _MUTATE_TYPES:
            evaluate_authority_table(st, ev, before=before, after=None, record_err=record_err)

        if t == "approval.recorded" and p.get("decision", "approved") != "rejected":
            if before is None and sid != "policy.authority": record_err("FR-08.approval_target_must_exist", f"[FR-08.approval_target_must_exist] cannot record approval for non-existent subject '{sid}'", ev)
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
            trig = human_approval_trigger(st, sid, before) or (f"kind='{before.get('kind')}'" if isinstance(before, dict) and before.get("kind") in ("interface_boundary", "hold_item") else None)
            if trig:
                for rule, msg in check_human_principal(ev, sid, "approval", trigger=trig):
                    record_err(rule, msg, ev)
            party = p.get("party") or ev.get("party")
            if party and ev.get("actor"):
                for rec in (st.get("approvals") or []):
                    if rec.get("subject") == sid and rec.get("decision", "approved") == "approved" and rec.get("actor") == ev.get("actor"):
                        prev_party = rec.get("party")
                        if prev_party and prev_party != party:
                            record_err("FR-08.distinct_party_approvers_required",
                                       f"[FR-08.distinct_party_approvers_required] actor '{ev.get('actor')}' already approved '{sid}' for party '{prev_party}' and cannot also approve for '{party}'", ev)

        elif t == "principal.revoked":
            if ev.get("role") not in ("admin", "reviewer"):
                record_err("FR-22.revocation_unauthorized", f"[FR-22.revocation_unauthorized] role '{ev.get('role')}' cannot append principal.revoked", ev)
            for rule, msg in check_human_principal(ev, sid, "credential revocation", trigger="principal.revoked"):
                record_err(rule, msg, ev)

        elif t == "conflict.resolved":
            from .gov_conflicts import validate_conflict_resolved_event
            for _cerr in validate_conflict_resolved_event(st, before, ev): record_err("FR-12.conflict_flattening_blocked", _cerr, ev)
        elif t in ("input_set.defined", "input_set.promoted"):
            from .gov_conflicts import check_input_set_governance
            for rule, msg in check_input_set_governance(st, ev): record_err(rule, msg, ev)

        elif t == "issue.resolved":
            for hid, hent in blocking_hold_items(st, sid):
                hd = hent.get("data") or {}
                record_err("FR-25.hold_blocks_closure",
                           f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks resolving issue '{sid}'", ev)

        elif t == "vv.recorded" and p.get("result") in ("pass", "waived"):
            for msg in check_hold_item_blocks_verification(st, sid, before):
                record_err("FR-25.hold_blocks_verification", msg, ev)

        elif t in ("stage.written", "governing.set") and (t == "governing.set" or p.get("set_governing")):
            fld = p.get("field")
            from .gov_conflicts import check_conflict_flattening_field
            _cerr = check_conflict_flattening_field(st, before, p, ev, sid, fld)
            if _cerr:
                record_err("FR-12.conflict_flattening_blocked", _cerr, ev)
            for hid, hent in blocking_hold_items(st, sid, field=fld):
                hd = hent.get("data") or {}
                record_err("FR-25.hold_blocks_write",
                           f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks governing write to '{sid}'", ev)
            cr_id = p.get("change_request") or p.get("change_request_ref") or ev.get("change_request")
            for rule, msg in _check_dual_party(st, sid, cr_id=cr_id, field=fld, ev=ev, before=before, consumed_ids=consumed_approvals):
                record_err(rule, msg, ev)
            if isinstance(before, dict) and str(before.get("status", "")).strip().lower() in _CLOSED_OR_APPROVED_STATUSES:
                trig = human_approval_trigger(st, sid, before)
                if trig:
                    for rule, msg in check_human_principal(ev, sid, f"governing write to verified '{sid}'", trigger=trig):
                        record_err(rule, msg, ev)

        if t in _MUTATE_TYPES:
            cow_apply(st, ev, copied)
            after = (st.get("entities") or {}).get(sid)
            if t == "status.changed" and before is None:
                after = None
            evaluate_authority_table(st, ev, before=before, after=after, record_err=record_err)
            if after is not None:
                kind, ad = after.get("kind"), after.get("data") or {}
                if kind == "rejected_alternative":
                    for msg in validate_rejected_alternative_data(sid, ad):
                        record_err("FR-16.schema", msg, ev)
                    from .gov_conflicts import is_disallowed_governed_edit, store_has_governance
                    if before is not None and (store_has_governance(st) or str(before.get("status", "")).strip().lower() in _CLOSED_OR_APPROVED_STATUSES) and is_disallowed_governed_edit("rejected_alternative", before, p, str(after.get("status", "")).strip().lower(), str(before.get("status", "")).strip().lower()):
                        for rule, msg in check_human_principal(ev, sid, "modify protected rejected_alternative", trigger="kind='rejected_alternative'"): record_err(rule, msg, ev)
                elif kind == "hold_item":
                    for msg in validate_hold_item_data(sid, ad):
                        record_err("FR-25.schema", msg, ev)
                    if before is not None and is_hold_item_open(before):
                        from .gov_conflicts import is_disallowed_governed_edit
                        closing = not is_hold_item_open(after)
                        retiring = str(after.get("status", "")).strip().lower() in ("superseded", "retired")
                        if closing or retiring or is_disallowed_governed_edit("hold_item", before, p, str(after.get("status", "")).strip().lower(), str(before.get("status", "")).strip().lower()):
                            act_desc = "close/release" if closing else ("retire" if retiring else "modify protected field of")
                            if not can_control_holds(ev.get("role")):
                                rule_id = "FR-25.hold_release_unauthorized" if closing else "FR-25.hold_scope_protected"
                                record_err(rule_id, f"[{rule_id}] role '{ev.get('role')}' cannot {act_desc} open hold_item '{sid}'; requires human reviewer/admin with hold-control permissions", ev)
                            for rule, msg in check_human_principal(ev, sid, f"{act_desc} open hold_item", trigger="open hold_item"):
                                record_err(rule, msg, ev)
                elif kind == "interface_boundary":
                    for msg in validate_interface_boundary_data(sid, ad):
                        record_err("FR-08.interface_boundary_schema", msg, ev)
                for msg in validate_maturity_fields(sid, ad):
                    record_err("FR-26.invalid_maturity_level" if "maturity_level" in msg else "FR-26.invalid_gate", msg, ev)

                new_status = str(after.get("status", "")).strip().lower()
                old_status = str(before.get("status", "")).strip().lower() if before else ""
                meta_only = (t == "entity.revised") and _is_metadata_only_revision(before, p, new_status, old_status)
                cand_only = (t == "entity.revised") and _is_candidate_only_revision(before, p, new_status, old_status)
                has_meta_field_change = (t == "entity.revised" and before is not None and any(mk in p and p.get(mk) != before.get(mk) for mk in ("title", "tags", "refs")))
                has_fp_change = (t == "entity.revised" and before is not None and bool(p.get("field_provenance")))
                has_gov_data_change = (
                    t == "entity.revised" and before is not None and not meta_only and not cand_only
                    and ((isinstance(p.get("data"), dict) and bool(_changed_data_keys(before, p.get("data")))) or has_fp_change or has_meta_field_change)
                )

                # FR-25: Holds block closure/verification transitions AND governed data writes (candidate-posture & metadata-only exempt)
                if kind != "hold_item":
                    if new_status in _CLOSED_OR_APPROVED_STATUSES and new_status != old_status:
                        for hid, hent in blocking_hold_items(st, sid):
                            hd = hent.get("data") or {}
                            record_err("FR-25.hold_blocks_closure",
                                       f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks transitioning '{sid}' to status '{after.get('status')}'", ev)
                    elif has_gov_data_change:
                        for hid, hent in blocking_hold_items(st, sid):
                            hd = hent.get("data") or {}
                            record_err("FR-25.hold_blocks_write",
                                       f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks governed data write to '{sid}' (use candidate-posture write or close hold first)", ev)

                # FR-22: Human principal required for entering Verified/approved OR mutating/demoting an already-Verified protected target
                if kind != "hold_item" and not meta_only and not cand_only:
                    entering_approved = new_status in _CLOSED_OR_APPROVED_STATUSES and new_status != old_status
                    mutating_approved = old_status in _CLOSED_OR_APPROVED_STATUSES and (has_gov_data_change or new_status != old_status)
                    if entering_approved or mutating_approved:
                        trig = human_approval_trigger(st, sid, after) or human_approval_trigger(st, sid, before)
                        if trig:
                            action = f"status transition to '{after.get('status')}'" if entering_approved else f"governed revision of '{before.get('status')}' entity"
                            for rule, msg in check_human_principal(ev, sid, action, trigger=trig):
                                record_err(rule, msg, ev)

                from .gov_conflicts import check_conflict_flattening_revision, check_verified_interface_signoffs_for_entity, is_disallowed_governed_edit
                if t == "entity.revised" and before is not None:
                    for _cerr in check_conflict_flattening_revision(st, before, p, ev, sid): record_err("FR-12.conflict_flattening_blocked", _cerr, ev)
                if kind == "interface_boundary" and new_status in _CLOSED_OR_APPROVED_STATUSES:
                    _ires = check_verified_interface_signoffs_for_entity(st, sid, after, interface_party_signoffs)
                    if _ires is not None: record_err("FR-08.verified_interface_requires_signoffs", _ires[0], ev)
                # FR-08: Deny-by-default on interface_boundary self-edits (any field outside free allowlist needs dual-party + human)
                cr_id = p.get("change_request") or p.get("change_request_ref") or ev.get("change_request")
                if kind == "interface_boundary" and before is not None:
                    if is_disallowed_governed_edit("interface_boundary", before, p, new_status, old_status):
                        for rule, msg in check_human_principal(ev, sid, "modify protected interface_boundary", trigger="kind='interface_boundary'"):
                            record_err(rule, msg, ev)
                        for rule, msg in _check_dual_party(
                            st, sid, cr_id=cr_id, ev=ev, before=before,
                            bounds_override=[(sid, before)], consumed_ids=consumed_approvals,
                        ):
                            record_err(rule, msg, ev)
                elif has_gov_data_change:
                    for rule, msg in _check_dual_party(st, sid, cr_id=cr_id, ev=ev, before=before, consumed_ids=consumed_approvals):
                        record_err(rule, msg, ev)

                if kind == "change_request" and isinstance(ad, dict):
                    cr_st = str(ad.get("cr_status", "")).strip().lower()
                    pd = p.get("data") or {}
                    transitioned = before is None or is_disallowed_governed_edit("change_request", before, p, new_status, old_status)
                    if cr_st in _APPROVED_CR_STATUSES and transitioned:
                        for tid in _cr_targets(st, after):
                            for hid, hent in blocking_hold_items(st, tid):
                                hd = hent.get("data") or {}
                                record_err("FR-25.hold_blocks_closure",
                                           f"[FR-25.hold_blocks_closure] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks CR '{sid}' advancing to '{cr_st}' on target '{tid}'", ev)
                            for rule, msg in _check_dual_party(st, tid, cr_id=sid, ev=ev, consumed_ids=consumed_approvals):
                                record_err(rule, msg, ev)
                        trig = human_approval_trigger(st, sid, after)
                        if trig:
                            for rule, msg in check_human_principal(ev, sid, f"change_request transition to '{cr_st}'", trigger=trig):
                                record_err(rule, msg, ev)
        elif cloned and i < len(events) - 1:
            cow_apply(st, ev, copied)

    return list(dict.fromkeys(errors))


def enforce_cr_governance_events(base_st, events):
    """Enforce FR-16/FR-25/FR-22/FR-08/FR-26 at commit time, logging bypass attempts on failure."""
    errors = check_cr_governance_events(base_st, events, log_bypasses=True)
    if errors:
        raise SotError("governance rule violation (log unchanged):" + "".join("\n  " + e for e in errors))
