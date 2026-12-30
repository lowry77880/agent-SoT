"""FR-12 conflict-flattening prevention and FR-08 Verified interface sign-off audit helpers."""
from .candidate_ops import is_candidate_only_field_update
from .gov_principals import get_principal_context
from .preflight import can_control_holds
from .provenance import is_provenance_conflicted

__all__ = [
    "interface_party_signoffs",
    "audit_verified_interface_signoffs",
    "check_verified_interface_signoffs_for_entity",
    "extract_conflict_resolution",
    "validate_conflict_resolution",
    "check_conflict_flattening_revision",
    "check_conflict_flattening_field",
]


def check_verified_interface_signoffs_for_entity(st, sid, ent, interface_party_signoffs_fn):
    """Return error message string if interface_boundary lacks complete dual-party sign-offs, else None."""
    bd = ent.get("data") or {}
    parties = [str(p).strip() for p in (bd.get("parties") or []) if isinstance(p, str) and p.strip()]
    signoffs = interface_party_signoffs_fn(st, sid, ent)
    missing = [p for p in parties if not signoffs.get(p)]
    actors = {s.get("actor") for s in signoffs.values() if isinstance(s, dict) and s.get("actor")}
    distinct_short = (not missing) and (len(actors) < len(parties))
    if len(parties) < 2 or missing or distinct_short:
        if len(parties) < 2:
            reason = "requires at least 2 distinct parties"
        elif missing:
            reason = f"missing sign-offs from required parties: {', '.join(missing)}"
        else:
            reason = f"requires distinct approver actors per party (found {len(actors)} actor(s) for {len(parties)} parties)"
        return (
            f"[FR-08.verified_interface_requires_signoffs] interface_boundary '{sid}' "
            f"cannot be in status '{ent.get('status')}' without complete dual-party sign-offs ({reason})",
            parties,
            missing,
            signoffs,
        )
    return None


def audit_verified_interface_signoffs(st, closed_statuses, interface_party_signoffs_fn):
    """Return violations for Verified/approved interface_boundary entities missing required party sign-offs."""
    violations = []
    for sid, ent in sorted((st.get("entities") or {}).items()):
        if not isinstance(ent, dict) or ent.get("kind") != "interface_boundary":
            continue
        status = str(ent.get("status", "")).strip()
        if status.lower() not in closed_statuses:
            continue
        res = check_verified_interface_signoffs_for_entity(st, sid, ent, interface_party_signoffs_fn)
        if res is not None:
            msg, parties, missing, signoffs = res
            violations.append({
                "subject": sid,
                "status": status,
                "parties": parties,
                "missing_parties": missing,
                "party_signoffs": signoffs,
                "message": msg,
            })
    return violations


def extract_conflict_resolution(p, field):
    if not isinstance(p, dict):
        return None
    fp = p.get("field_provenance")
    if isinstance(fp, dict) and isinstance(fp.get(field), dict):
        res = fp[field].get("conflict_resolution")
        if res is not None:
            return res
    cr = p.get("conflict_resolution")
    if isinstance(cr, dict):
        if field in cr and isinstance(cr[field], dict):
            return cr[field]
        return cr
    return None


def validate_conflict_resolution(res, ev, sid, field):
    """Validate explicit conflict-resolution record and principal authorization."""
    if not isinstance(res, dict):
        return (
            f"[FR-12.conflict_flattening_blocked] '{sid}.{field}' has an open conflict with competing values; "
            f"cannot overwrite or flatten without an explicit conflict_resolution record "
            f"{{resolved_by, basis, source}} by an authorized principal"
        )
    resolved_by = res.get("resolved_by")
    basis = res.get("basis") or res.get("rationale")
    source = res.get("source")
    sources = res.get("sources")
    has_source = (
        (isinstance(source, str) and bool(source.strip()))
        or (isinstance(source, dict) and isinstance(source.get("document"), str) and bool(source["document"].strip()))
        or (isinstance(sources, list) and len(sources) > 0)
    )
    missing = []
    if not (isinstance(resolved_by, str) and resolved_by.strip()):
        missing.append("resolved_by")
    if not (isinstance(basis, str) and basis.strip()):
        missing.append("basis")
    if not has_source:
        missing.append("source")
    if missing:
        return (
            f"[FR-12.conflict_flattening_blocked] conflict_resolution for '{sid}.{field}' is incomplete; "
            f"missing required field(s): {', '.join(missing)}"
        )
    from . import core
    role = ev.get("role")
    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
    if not can_control_holds(role):
        return (
            f"[FR-12.conflict_flattening_blocked] role '{role}' is not authorized to resolve open conflict "
            f"on '{sid}.{field}'; requires reviewer or admin principal"
        )
    if ptype != "human" or assurance != "token_bound":
        return (
            f"[FR-12.conflict_flattening_blocked] principal '{ev.get('actor')}' "
            f"(principal_type={ptype!r}, assurance={assurance!r}) cannot resolve open conflict "
            f"on '{sid}.{field}'; requires token-bound human reviewer/admin principal"
        )
    return None


def check_conflict_flattening_field(before, p, ev, sid, fld):
    if not isinstance(before, dict) or not fld:
        return None
    prev_fmeta = (before.get("field_provenance") or {}).get(fld)
    if is_provenance_conflicted(prev_fmeta) and not (isinstance(prev_fmeta, dict) and isinstance(prev_fmeta.get("conflict_resolution"), dict)):
        res = extract_conflict_resolution(p, fld)
        return validate_conflict_resolution(res, ev, sid, fld)
    return None


def check_conflict_flattening_revision(before, p, ev, sid):
    """Return list of error strings if an entity.revised payload flattens an open conflict without resolution."""
    if not isinstance(before, dict):
        return []
    before_fp = before.get("field_provenance") or {}
    before_data = before.get("data") or {}
    p_data = p.get("data") if isinstance(p.get("data"), dict) else {}
    p_fp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
    errs = []
    for fk, prev_meta in before_fp.items():
        if not is_provenance_conflicted(prev_meta):
            continue
        if isinstance(prev_meta, dict) and isinstance(prev_meta.get("conflict_resolution"), dict):
            continue
        data_touched = fk in p_data and p_data.get(fk) != before_data.get(fk)
        if data_touched and is_candidate_only_field_update(before_data.get(fk), p_data.get(fk)):
            data_touched = False
        fp_flattens = False
        if fk in p_fp:
            new_meta = p_fp.get(fk)
            if new_meta is None:
                fp_flattens = True
            elif isinstance(new_meta, dict):
                prev_comp = prev_meta.get("competing") or []
                new_comp = new_meta.get("competing") or []
                if not is_provenance_conflicted(new_meta) or len(new_comp) < len(prev_comp):
                    fp_flattens = True
        if not (data_touched or fp_flattens):
            continue
        res = extract_conflict_resolution(p, fk)
        err = validate_conflict_resolution(res, ev, sid, fk)
        if err:
            errs.append(err)
    return errs


def interface_party_signoffs(st, bid, bent):
    from .gov_rules import _cr_targets, _event_seq, _matches_target, _resolve_approval_party
    """Return per-party sign-off summary (actor, timestamp, subject, target_version, active) for an interface_boundary."""
    bd = (bent.get("data") or {}) if isinstance(bent, dict) else {}
    parties = [str(p).strip() for p in (bd.get("parties") or []) if isinstance(p, str) and p.strip()]
    targets = list(bd.get("controlled_targets") or bd.get("parameters") or bd.get("scope_targets") or [])
    ents = st.get("entities") or {}
    out = {p: None for p in parties}
    for rec in (st.get("approvals") or []):
        if rec.get("decision", "approved") != "approved":
            continue
        subj = rec.get("subject")
        matched = (subj == bid) or any(_matches_target(pat, subj) for pat in targets)
        if not matched and isinstance(ents.get(subj), dict) and ents[subj].get("kind") == "change_request":
            matched = any(any(_matches_target(pat, tid) for pat in targets) for tid in _cr_targets(st, ents[subj]))
        if not matched:
            continue
        party = _resolve_approval_party(rec, bd)
        if party not in out:
            continue
        cur_ent = ents.get(subj)
        active = True
        if isinstance(cur_ent, dict):
            tv = rec.get("target_version")
            if tv is not None and tv != cur_ent.get("version"):
                active = False
            rec_seq = _event_seq(rec)
            hist = cur_ent.get("history") or []
            if rec_seq is not None and hist:
                last_seq = _event_seq({"event_id": hist[-1]})
                if last_seq is not None and rec_seq <= last_seq:
                    active = False
        out[party] = {
            "party": party,
            "actor": rec.get("actor"),
            "role": rec.get("role"),
            "principal_type": rec.get("principal_type"),
            "timestamp": rec.get("timestamp"),
            "subject": subj,
            "event_id": rec.get("event_id"),
            "target_version": rec.get("target_version"),
            "change_request": rec.get("change_request"),
            "payload_hash": rec.get("payload_hash"),
            "active_for_current_version": active,
        }
    return out
