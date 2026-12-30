"""Deny-by-default governed allowlists, FR-12 conflict.resolved & use-time validation, and FR-08 sign-off validation."""
import copy
import os

from . import core
from .candidate_ops import is_candidate_only_field_update
from .gov_principals import get_principal_context, is_principal_revoked
from .preflight import can_control_holds
from .provenance import is_provenance_conflicted

__all__ = [
    "GOVERNED_FREE_DATA_KEYS",
    "is_disallowed_governed_edit",
    "is_approval_record_authentic",
    "apply_conflict_resolved_event",
    "has_verified_conflict_resolution",
    "validate_conflict_resolved_event",
    "check_conflict_flattening_revision",
    "check_conflict_flattening_field",
    "interface_party_signoffs",
    "check_verified_interface_signoffs_for_entity",
    "audit_verified_interface_signoffs",
    "store_has_governance",
    "check_input_set_governance",
]

# Explicit allowlist of freely editable non-governance data keys per governed entity kind.
# Every other data key (and any field_provenance or status change) is protected by default.
GOVERNED_FREE_DATA_KEYS = {
    "interface_boundary": frozenset({"notes", "note", "description", "summary", "aliases", "caveats", "tags"}),
    "hold_item": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "change_request": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
    "rejected_alternative": frozenset({"notes", "note", "description", "summary", "aliases", "caveats"}),
}


def is_disallowed_governed_edit(kind, before, p, new_status, old_status):
    """Return True if a revision to a governed kind touches ANY key outside its explicit free allowlist."""
    free_keys = GOVERNED_FREE_DATA_KEYS.get(kind)
    if free_keys is None or before is None:
        return False
    if new_status != old_status:
        return True
    if p.get("field_provenance"):
        return True
    if "title" in p and p.get("title") != before.get("title"):
        return True
    if "refs" in p and p.get("refs") != before.get("refs"):
        return True
    p_data = p.get("data") if isinstance(p.get("data"), dict) else {}
    b_data = before.get("data") or {}
    for k, v in p_data.items():
        if v is None:
            if k in b_data and k not in free_keys:
                return True
        elif b_data.get(k) != v and k not in free_keys:
            return True
    return False


def is_approval_record_authentic(st, rec):
    """Validate at USE time that a stored approval record came from a non-revoked token-bound human."""
    if not isinstance(rec, dict):
        return False
    if rec.get("decision", "approved") != "approved":
        return False
    if rec.get("principal_type") != "human":
        return False
    if rec.get("actor_assurance") != "token_bound":
        return False
    actor = rec.get("actor")
    if not actor or is_principal_revoked(actor=actor, st=st) is not None:
        return False
    return True


def _has_valid_resolution_fields(res):
    if not isinstance(res, dict):
        return ["resolved_by", "basis", "source"]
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
    return missing


def apply_conflict_resolved_event(st, ev):
    """Replay a first-class conflict.resolved event into st['conflict_resolutions'] and update entity state."""
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    field = p.get("field")
    rec = {
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "timestamp": ev.get("timestamp"),
        "subject": sid,
        "field": field,
        "resolved_by": p.get("resolved_by") or ev.get("actor"),
        "basis": p.get("basis") or ev.get("rationale"),
        "source": p.get("source"),
        "sources": p.get("sources"),
        "value": copy.deepcopy(p.get("value")) if "value" in p else None,
        "has_value": "value" in p,
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "principal_type": ev.get("principal_type"),
        "actor_assurance": ev.get("actor_assurance"),
    }
    st.setdefault("conflict_resolutions", []).append(rec)

    ent = (st.get("entities") or {}).get(sid)
    if isinstance(ent, dict) and isinstance(field, str) and field:
        if "value" in p:
            ent.setdefault("data", {})[field] = copy.deepcopy(p["value"])
        fp = ent.setdefault("field_provenance", {})
        prev_meta = fp.get(field) if isinstance(fp.get(field), dict) else {}
        new_meta = copy.deepcopy(prev_meta)
        if prev_meta.get("competing"):
            new_meta["resolved_competing"] = copy.deepcopy(prev_meta["competing"])
        new_meta.pop("competing", None)
        new_meta["kind"] = "sourced"
        new_meta["basis"] = "decided"
        src = p.get("source")
        if p.get("sources") and isinstance(p["sources"], list):
            new_meta["sources"] = copy.deepcopy(p["sources"])
        elif isinstance(src, dict):
            new_meta["sources"] = [copy.deepcopy(src)]
        elif isinstance(src, str) and src.strip():
            new_meta["sources"] = [{"document": src.strip()}]
        new_meta["conflict_resolution_event"] = ev.get("event_id")
        fp[field] = new_meta
        ver = ent.get("version", 1) + 1
        ent["version"] = ver
        ent.setdefault("history", []).append(ev.get("event_id"))
        ent.setdefault("versions", {})[str(ver)] = {
            "version": ver,
            "status": ent.get("status"),
            "data": copy.deepcopy(ent.get("data")),
            "title": ent.get("title"),
            "refs": list(ent.get("refs") or []),
            "tags": list(ent.get("tags") or []),
            "provenance": core._prov_of(ev),
            "event_id": ev.get("event_id"),
            "field_provenance": copy.deepcopy(fp),
        }


def has_verified_conflict_resolution(st, sid, field):
    """Validate at USE time that a conflict.resolved event from a non-revoked token-bound human exists."""
    for rec in reversed(st.get("conflict_resolutions") or []):
        if rec.get("subject") != sid or rec.get("field") != field:
            continue
        if rec.get("principal_type") != "human" or rec.get("actor_assurance") != "token_bound":
            continue
        actor = rec.get("actor")
        if not actor or is_principal_revoked(actor=actor, st=st) is not None:
            continue
        if _has_valid_resolution_fields(rec):
            continue
        return rec
    return None


def validate_conflict_resolved_event(st, before, ev):
    """Validate a conflict.resolved event at commit time."""
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    field = p.get("field")
    errs = []
    if not isinstance(before, dict):
        return [f"[FR-12.conflict_flattening_blocked] conflict.resolved target '{sid}' does not exist"]
    if not (isinstance(field, str) and field.strip()):
        return [f"[FR-12.conflict_flattening_blocked] conflict.resolved on '{sid}' requires payload.field"]
    prev_fmeta = (before.get("field_provenance") or {}).get(field)
    if not is_provenance_conflicted(prev_fmeta):
        return [f"[FR-12.conflict_not_open] '{sid}.{field}' is not currently conflicted; conflict.resolved only applies to open conflicts"]
    from .gov_rules import _check_dual_party, blocking_hold_items
    for hid, hent in blocking_hold_items(st, sid, field=field):
        hd = hent.get("data") or {}
        errs.append(f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks conflict.resolved on '{sid}.{field}'")
    cr_id = p.get("change_request") or p.get("change_request_ref") or ev.get("change_request")
    for _, msg in _check_dual_party(st, sid, cr_id=cr_id, field=field, ev=ev, before=before):
        errs.append(msg)
    missing = _has_valid_resolution_fields(p)
    if missing:
        errs.append(
            f"[FR-12.conflict_flattening_blocked] conflict.resolved for '{sid}.{field}' missing required field(s): {', '.join(missing)}"
        )
    role = ev.get("role")
    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
    perms = core.store_permissions().get(role, set())
    if not (can_control_holds(role) or "verify" in perms or "resolve_conflict" in perms):
        errs.append(
            f"[FR-12.conflict_flattening_blocked] role '{role}' is not authorized to resolve conflict on '{sid}.{field}'; requires reviewer or admin"
        )
    if ptype != "human" or assurance != "token_bound":
        errs.append(
            f"[FR-12.conflict_flattening_blocked] principal '{ev.get('actor')}' (principal_type={ptype!r}, assurance={assurance!r}) "
            f"cannot resolve conflict on '{sid}.{field}'; requires token-bound human reviewer/admin principal"
        )
    return errs


def check_conflict_flattening_field(st, before, p, ev, sid, fld):
    if not isinstance(before, dict) or not fld:
        return None
    prev_fmeta = (before.get("field_provenance") or {}).get(fld)
    if is_provenance_conflicted(prev_fmeta) and not has_verified_conflict_resolution(st, sid, fld):
        return (
            f"[FR-12.conflict_flattening_blocked] '{sid}.{fld}' has an open conflict; "
            f"resolve it with a token-bound human 'conflict.resolved' event before overwriting"
        )
    return None


def check_conflict_flattening_revision(st, before, p, ev, sid):
    """Block any entity.revised that flattens an open conflict OR injects conflict_resolution into field_provenance."""
    if not isinstance(before, dict):
        return []
    before_fp = before.get("field_provenance") or {}
    before_data = before.get("data") or {}
    p_data = p.get("data") if isinstance(p.get("data"), dict) else {}
    p_fp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
    errs = []

    # Reject any attempt to inject conflict_resolution into field_provenance via entity.revised
    for fk, new_meta in p_fp.items():
        if isinstance(new_meta, dict) and "conflict_resolution" in new_meta:
            errs.append(
                f"[FR-12.conflict_flattening_blocked] cannot embed 'conflict_resolution' inside field_provenance on '{sid}.{fk}'; "
                f"use a dedicated token-bound human 'conflict.resolved' event"
            )
    if p.get("conflict_resolution") is not None:
        errs.append(
            f"[FR-12.conflict_flattening_blocked] cannot resolve open conflict via embedded payload.conflict_resolution on '{sid}'; "
            f"use a dedicated token-bound human 'conflict.resolved' event"
        )

    for fk, prev_meta in before_fp.items():
        if not is_provenance_conflicted(prev_meta):
            continue
        if has_verified_conflict_resolution(st, sid, fk):
            continue
        data_touched = fk in p_data and p_data.get(fk) != before_data.get(fk)
        if data_touched and is_candidate_only_field_update(before_data.get(fk), p_data.get(fk)):
            data_touched = False
        fp_touched = False
        if fk in p_fp:
            new_meta = p_fp.get(fk)
            if new_meta is None:
                fp_touched = True
            elif isinstance(new_meta, dict):
                prev_comp = prev_meta.get("competing") or []
                new_comp = new_meta.get("competing") or []
                prev_canon = [core.canonical(x) for x in prev_comp]
                new_canon = [core.canonical(x) for x in new_comp]
                missing_prior = any(c not in new_canon for c in prev_canon)
                if not is_provenance_conflicted(new_meta) or len(new_comp) < len(prev_comp):
                    fp_touched = True
                elif missing_prior:
                    errs.append(
                        f"[FR-12.conflict_competing_append_only] '{sid}.{fk}' competing[] entries are append-only; "
                        f"cannot replace or alter existing competing values without a verified 'conflict.resolved' event"
                    )
        if data_touched or fp_touched:
            errs.append(
                f"[FR-12.conflict_flattening_blocked] '{sid}.{fk}' has an open conflict with competing values; "
                f"cannot overwrite or flatten without a verified token-bound human 'conflict.resolved' event"
            )
    return errs


def interface_party_signoffs(st, bid, bent):
    """Return per-party sign-off summary, validating at USE time that each approval is human + token_bound + not revoked + valid CR target."""
    from .gov_rules import _cr_targets, _event_seq, _matches_target, _resolve_approval_party
    bd = (bent.get("data") or {}) if isinstance(bent, dict) else {}
    parties = [str(p).strip() for p in (bd.get("parties") or []) if isinstance(p, str) and p.strip()]
    targets = list(bd.get("controlled_targets") or bd.get("parameters") or bd.get("scope_targets") or [])
    ents = st.get("entities") or {}
    out = {p: None for p in parties}
    for rec in (st.get("approvals") or []):
        if not is_approval_record_authentic(st, rec):
            continue
        subj = rec.get("subject")
        matched = (subj == bid) or any(_matches_target(pat, subj) for pat in targets)
        if not matched and isinstance(ents.get(subj), dict) and ents[subj].get("kind") == "change_request":
            cr_ent = ents[subj]
            rec_seq = _event_seq(rec)
            cr_hist = cr_ent.get("history") or []
            cr_first_seq = _event_seq({"event_id": cr_hist[0]}) if cr_hist else None
            # CR must have existed BEFORE the approval was recorded
            if cr_first_seq is None or (rec_seq is not None and rec_seq <= cr_first_seq):
                continue
            snap_targets = rec.get("approved_targets")
            eff_targets = snap_targets if isinstance(snap_targets, list) and snap_targets else _cr_targets(st, cr_ent)
            if snap_targets is not None and not snap_targets:
                continue
            matched = any(any(_matches_target(pat, tid) for pat in targets) for tid in eff_targets)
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
            "actor_assurance": rec.get("actor_assurance"),
            "timestamp": rec.get("timestamp"),
            "subject": subj,
            "event_id": rec.get("event_id"),
            "target_version": rec.get("target_version"),
            "change_request": rec.get("change_request"),
            "payload_hash": rec.get("payload_hash"),
            "active_for_current_version": active,
        }
    return out


def check_verified_interface_signoffs_for_entity(st, sid, ent, interface_party_signoffs_fn):
    """Return error tuple if interface_boundary lacks complete dual-party sign-offs, else None."""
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


def store_has_governance(st):
    """Return True if the store has a token registry, revocations, or any governed entity."""
    if st.get("revoked_principals") or os.environ.get("SOT_PRINCIPAL_TOKEN") or os.environ.get("SOT_PRINCIPALS_FILE"):
        return True
    if core.ROOT and any(os.path.isfile(os.path.join(core.ROOT, p)) for p in ("principals.json", "tokens.json", os.path.join("governance", "principals.json"))):
        return True
    for ent in (st.get("entities") or {}).values():
        if not isinstance(ent, dict):
            continue
        if ent.get("kind") in ("interface_boundary", "hold_item"):
            return True
        from .gov_principals import ent_requires_human
        if ent_requires_human(ent):
            return True
    return False


def check_input_set_governance(st, ev):
    """Require token-bound human admin/reviewer for input_set.promoted and governed input_set.defined."""
    t = ev.get("type")
    if t not in ("input_set.defined", "input_set.promoted"):
        return []
    if not store_has_governance(st):
        return []
    ctx = get_principal_context()
    ptype = ev.get("principal_type") or ctx.get("principal_type")
    assurance = ev.get("actor_assurance") or ctx.get("actor_assurance") or core.get_actor_assurance()
    role = ev.get("role")
    errs = []
    if t == "input_set.promoted":
        if assurance != "token_bound" or ptype != "human" or not can_control_holds(role):
            errs.append((
                "FR-22.governed_input_set_requires_token_human",
                f"[FR-22.governed_input_set_requires_token_human] '{t}' on governed store requires a token-bound human reviewer/admin principal "
                f"(got actor={ev.get('actor')!r}, role={role!r}, principal_type={ptype!r}, assurance={assurance!r})",
            ))
    elif t == "input_set.defined":
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        overrides = p.get("overrides") if isinstance(p.get("overrides"), dict) else {}
        has_overrides = any(bool(v) for v in overrides.values())
        if has_overrides:
            from .gov_rules import blocking_hold_items
            for target, patch in overrides.items():
                if not patch:
                    continue
                for hid, hent in blocking_hold_items(st, target):
                    hd = hent.get("data") or {}
                    errs.append((
                        "FR-25.hold_blocks_write",
                        f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks input_set.defined override on '{target}'",
                    ))
            if assurance != "token_bound" or ptype != "human" or not can_control_holds(role):
                errs.append((
                    "FR-22.governed_input_set_requires_token_human",
                    f"[FR-22.governed_input_set_requires_token_human] '{t}' with overrides on governed store requires a token-bound human reviewer/admin principal "
                    f"(got actor={ev.get('actor')!r}, role={role!r}, principal_type={ptype!r}, assurance={assurance!r})",
                ))
        else:
            has_auth_store = bool(st.get("revoked_principals")) or bool(os.environ.get("SOT_PRINCIPAL_TOKEN") or os.environ.get("SOT_PRINCIPALS_FILE")) or (
                bool(core.ROOT) and any(os.path.isfile(os.path.join(core.ROOT, fp)) for fp in ("principals.json", "tokens.json", os.path.join("governance", "principals.json")))
            )
            if has_auth_store and (assurance != "token_bound" or not can_control_holds(role)):
                errs.append((
                    "FR-22.governed_input_set_requires_token_human",
                    f"[FR-22.governed_input_set_requires_token_human] '{t}' on governed store requires a token-bound reviewer/admin principal "
                    f"(got actor={ev.get('actor')!r}, role={role!r}, principal_type={ptype!r}, assurance={assurance!r})",
                ))
    return errs
