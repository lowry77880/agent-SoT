"""Write preflight check: may-write (v2.0-alpha Increment 2).

Answers whether a role/actor may write to subject[.field] (optionally targeting a
lifecycle stage or switching the governing stage) WITHOUT appending any event.
Reuses existing authority_policy, change_control, stage governance, status/hold,
and lease checks.
"""
import copy

from .core import (
    SotError,
    cached_state,
    list_leases,
    manifest,
    now_iso,
    seal,
    store_permissions,
    store_roles,
)
from .governance import (
    apply_simulate_governance_checks,
    check_authority_events,
    check_change_control_events,
    load_active_baselines,
)
from .stages import (
    check_stage_events,
    is_stage_envelope,
    merge_stage_into_field,
    split_stage_selector,
    store_lifecycle_stages,
)

__all__ = ["may_write_preflight", "parse_target_subject_field"]

_LOCKED_STATUSES = frozenset({"Sealed", "Archived", "Retired", "Hold", "OnHold"})


def parse_target_subject_field(st, target):
    """Split 'subject.field[@stage]' into (subject, field_or_None, stage_or_None).

    Entity IDs themselves contain dots (e.g. 'assembly.transfer_pipe'), so we match the
    longest existing entity ID prefix first, falling back to kind.name + field.
    """
    raw, stage = split_stage_selector(str(target or "").strip())
    if not raw:
        raise SotError("may-write requires a target like '<subject>' or '<subject>.<field>'")
    ents = st.get("entities") or {}
    if raw in ents:
        return raw, None, stage
    # Longest matching entity ID prefix
    parts = raw.split(".")
    for i in range(len(parts) - 1, 0, -1):
        cand = ".".join(parts[:i])
        if cand in ents:
            return cand, ".".join(parts[i:]), stage
    # Fallback for non-existent subject: kind.name.field -> (kind.name, field)
    if len(parts) >= 3:
        return ".".join(parts[:2]), ".".join(parts[2:]), stage
    return raw, None, stage


def may_write_preflight(
    target,
    role=None,
    actor=None,
    stage=None,
    set_governing=False,
    change_request=None,
    st=None,
    mdoc=None,
):
    """Evaluate write permission without mutating the store.

    Returns dict with decision in {'allowed', 'needs_change_request', 'denied'},
    reasons, hints, active_baselines, and matching_crs.
    """
    st = st if st is not None else cached_state()
    if mdoc is None:
        try:
            mdoc = manifest()
        except Exception:
            mdoc = {}
    subject, field, parsed_stage = parse_target_subject_field(st, target)
    eff_stage = stage or parsed_stage
    ents = st.get("entities") or {}
    ent = ents.get(subject)
    exists = ent is not None

    reasons = []
    hints = []
    decision = "allowed"

    def _escalate(new_dec):
        nonlocal decision
        rank = {"allowed": 0, "needs_change_request": 1, "denied": 2}
        if rank[new_dec] > rank[decision]:
            decision = new_dec

    # 1. Role / permission check
    known_roles = store_roles()
    perms = store_permissions()
    eff_role = role or (known_roles[0] if known_roles else "engineer")
    eff_actor = actor or f"{eff_role}.agent"
    if role is not None and role not in known_roles:
        _escalate("denied")
        reasons.append(f"unknown role '{role}' (known roles: {', '.join(known_roles)})")
        hints.append(f"Pass one of the store's declared roles: {', '.join(known_roles)}")
    elif "propose" not in perms.get(eff_role, set()):
        _escalate("denied")
        reasons.append(f"role '{eff_role}' lacks 'propose' permission in manifest.role_permissions")
        hints.append("Use a role granted 'propose' permission to write to this store.")

    # 2. Entity status / hold-point check (shared with commit-time enforcement)
    if exists:
        for _, reason, hint in entity_hold_checks(subject, ent):
            _escalate("denied")
            reasons.append(reason)
            hints.append(hint)
    from .gov_rules import blocking_hold_items, matching_interface_boundaries
    for hid, hent in blocking_hold_items(st, subject, field):
        hd = hent.get("data") or {}
        _escalate("denied")
        reasons.append(f"[FR-25.hold_blocks_write] open {hd.get('hold_kind', 'HOLD')} '{hid}' (owner={hd.get('owner')}) blocks '{subject}'")
        hints.append(f"Close hold_item '{hid}' via an authorized reviewer before approving/finalizing '{subject}'.")
    for bid, bent in matching_interface_boundaries(st, subject, field):
        parties = (bent.get("data") or {}).get("parties") or []
        _escalate("needs_change_request")
        reasons.append(f"[FR-08.dual_party_approval_required] interface_boundary '{bid}' requires dual-party approval from {parties}")
        hints.append(f"Record approvals from all parties ({', '.join(parties)}) before modifying '{subject}'.")
    from .missing_inputs import blocking_missing_inputs
    for mid, ment in blocking_missing_inputs(st, subject, field):
        md = ment.get("data") or {}
        if str(status or "").strip().lower() in ("verified", "approved", "baselined", "closed"):
            _escalate("denied")
        reasons.append(f"[FR-28.missing_input_blocks_verified] open missing_input '{mid}' (target={md.get('target_id')}, cited by {md.get('citing_doc')} p.{md.get('citing_page')}) affects '{subject}'")
        hints.append(f"Register document '{md.get('target_id')}' or have a human principal rule '{mid}' out of scope with a written basis.")

    # 3. Active lease check (informational / conflict guard)
    try:
        leases, _ = list_leases()
    except Exception:
        leases = []
    for ls in leases:
        if ls.get("subject") == subject and ls.get("holder") and ls.get("holder") != eff_actor:
            _escalate("denied")
            reasons.append(f"subject '{subject}' is currently leased by '{ls.get('holder')}' until {ls.get('expires_at')}")
            hints.append("Wait for lease expiry, coordinate with holder, or use --force if authorized.")

    # 4. Build synthetic candidate event and run real authority + stage + change-control checks
    allowed_stages = store_lifecycle_stages(mdoc)
    if eff_stage and eff_stage not in allowed_stages:
        _escalate("denied")
        reasons.append(f"unknown lifecycle stage '{eff_stage}' (allowed: {', '.join(allowed_stages)})")
        hints.append(f"Choose one of: {', '.join(allowed_stages)}")

    cand_data = {}
    if field:
        prev_val = (ent.get("data") or {}).get(field) if exists else None
        if eff_stage and eff_stage in allowed_stages:
            merged, _ = merge_stage_into_field(
                prev_val,
                eff_stage,
                "__preflight__",
                set_governing=bool(set_governing),
                allowed_stages=allowed_stages,
            )
            cand_data[field] = merged
        elif set_governing and is_stage_envelope(prev_val):
            env = copy.deepcopy(prev_val)
            cand_data[field] = env
        else:
            cand_data[field] = "__preflight__"
    else:
        cand_data = {"_preflight": True}

    cand = {
        "type": "entity.revised" if exists else "entity.created",
        "subject": subject,
        "actor": eff_actor,
        "role": eff_role,
        "timestamp": now_iso(),
        "rationale": "may-write preflight check",
        "evidence": [{"kind": "statement", "ref": "preflight"}],
        "parents": [ent["history"][-1]] if (exists and ent.get("history")) else [],
        "input_set": None,
        "status": ent.get("status", "Preliminary") if exists else "Preliminary",
        "payload": {
            "kind": ent.get("kind", subject.split(".")[0]) if exists else subject.split(".")[0],
            "data": cand_data,
        },
    }
    if change_request:
        cand["change_request"] = change_request
    sealed_cand = seal(cand, {"seq": st.get("head_seq", 0), "hash": st.get("head_hash")})

    # Authority policy + SoD check
    auth_viols, _ = check_authority_events(st, [sealed_cand], mdoc=mdoc)
    for v in auth_viols:
        _escalate("denied")
        msg = v.get("message") or v.get("reason") or str(v)
        reasons.append(f"authority_policy: {msg}")
        hints.append("Use a role authorized by authority_policy for this action/kind/field (or separate actor for SoD).")

    # Stage governing switch check
    stage_viols = check_stage_events(st, [sealed_cand], mdoc=mdoc)
    for v in stage_viols:
        if v.get("rule") == "governing_stage_governance":
            _escalate("needs_change_request" if "propose" in perms.get(eff_role, set()) else "denied")
            reasons.append(f"stage_governance: {v['message']}")
            hints.append("Switch governing stage with a verifying role or pass an approved --change-request.")
        elif v.get("rule") != "stage_schema":
            _escalate("denied")
            reasons.append(f"stage_governance: {v['message']}")

    # Change control / active baseline check
    cc_viols, _ = check_change_control_events(st, [sealed_cand], mdoc=mdoc)
    for v in cc_viols:
        _escalate("needs_change_request")
        msg = v.get("message") or v.get("reason") or str(v)
        reasons.append(f"change_control: {msg}")
        hints.append("Create and approve a change request (cr create / cr transition --to approved) and pass --change-request <cr_id>.")

    active_bls = [b.get("baseline_id") or b.get("id") for b in load_active_baselines(st, mdoc=mdoc)]
    matching_crs = []
    for eid, e in sorted(ents.items()):
        if e.get("kind") == "change_request":
            d = e.get("data") or {}
            st_val = d.get("cr_status") or d.get("state")
            if st_val in ("approved", "implemented"):
                matching_crs.append({"id": eid, "state": st_val, "title": e.get("title")})

    if exists and ent.get("kind") == "requirement" and field in ("verification", "verification.status"):
        from .vv_evidence import _actor, authors
        if _actor({"actor": eff_actor}) in authors(ent, requirement=True):
            _escalate("denied")
            reasons.append(f"separation of duties: actor '{eff_actor}' authored {subject} and cannot verify it")
        hints.append("Record verification with an independent vv.recorded event citing evidence for the declared method.")

    # Deduplicate hints preserving order
    uniq_hints = list(dict.fromkeys(hints))
    return {
        "op": "may-write",
        "subject": subject,
        "field": field,
        "stage": eff_stage,
        "set_governing": bool(set_governing),
        "actor": eff_actor,
        "role": eff_role,
        "exists": exists,
        "decision": decision,
        "reasons": reasons,
        "hints": uniq_hints,
        "active_baselines": active_bls,
        "approved_change_requests": matching_crs,
    }


def _active_holds(ent):
    """Return the individual active hold/seal markers on an entity."""
    active = set()
    if not isinstance(ent, dict):
        return active
    status = ent.get("status")
    if isinstance(status, str) and status in _LOCKED_STATUSES:
        active.add("status:" + status)
    data = ent.get("data") or {}
    if isinstance(data, dict):
        for key in ("hold", "sealed"):
            if data.get(key) is True:
                active.add(key)
    if "hold" in (ent.get("tags") or []):
        active.add("tag")
    return active


def entity_hold_checks(subject, ent):
    """Shared hold/seal decision used by may-write and every governed write path."""
    active = _active_holds(ent)
    checks = []
    for key in sorted(k for k in active if k.startswith("status:")):
        status = key.split(":", 1)[1]
        checks.append((key, f"subject '{subject}' has locked status '{status}'",
                       f"Cannot directly revise a '{status}' subject; clear hold or open a governed revision."))
    if active & {"hold", "sealed"}:
        checks.append(("flags", f"subject '{subject}' has an active hold/sealed flag",
                       "Clear the hold flag via an authorized reviewer before writing."))
    if "tag" in active:
        checks.append(("tag", f"subject '{subject}' is tagged 'hold'",
                       "Remove the 'hold' tag via an authorized reviewer before writing."))
    return checks


def can_control_holds(role):
    return {"propose", "verify"} <= store_permissions().get(role, set())


_CREATE_TYPES = frozenset({"project.defined", "entity.created", "requirement.defined", "decision.recorded"})
_MUTATE_TYPES = _CREATE_TYPES | {"entity.revised", "status.changed"}
_APPROVED_CR = frozenset({"approved", "implemented", "verified"})


def _hold_content(ent):
    data = dict(ent.get("data") or {})
    fp = dict(ent.get("field_provenance") or {})
    for key in ("hold", "sealed"):
        data.pop(key, None)
        fp.pop(key, None)
    tags = ent.get("tags") or []
    return {
        "kind": ent.get("kind"), "title": ent.get("title"), "refs": ent.get("refs") or [],
        "tags": [t for t in tags if t != "hold"] if isinstance(tags, list) else tags,
        "data": data, "field_provenance": fp,
    }


def _is_control_only(before, after, ev):
    if ev.get("type") not in ("entity.revised", "status.changed"):
        return False
    if _active_holds(before) == _active_holds(after):
        return False
    if ev.get("effective_at") or ev.get("effective_until"):
        return False
    old_status, new_status = before.get("status"), after.get("status")
    if old_status != new_status and old_status not in _LOCKED_STATUSES and new_status not in _LOCKED_STATUSES:
        return False
    p_data = (ev.get("payload") or {}).get("data") or {}
    for key in ("hold", "sealed"):
        if key in p_data and p_data[key] is not None and not isinstance(p_data[key], bool):
            return False
    return _hold_content(before) == _hold_content(after)


def preserve_hold_control_status(st, etype, subject, payload, status, explicit):
    """An omitted status on a reviewer's standalone hold change preserves the entity's status."""
    if explicit or etype != "entity.revised":
        return status
    ent = (st.get("entities") or {}).get(subject)
    if not ent or not isinstance(payload, dict):
        return status
    current = ent.get("status", status)
    data = payload.get("data") or {}
    touches = isinstance(data, dict) and any(k in data for k in ("hold", "sealed"))
    if "tags" in payload and isinstance(payload["tags"], list):
        touches = touches or (("hold" in payload["tags"]) != ("hold" in (ent.get("tags") or [])))
    if not touches or current in _LOCKED_STATUSES:
        return status
    after = copy.deepcopy(ent)
    ad = dict(after.get("data") or {})
    for k, v in (data.items() if isinstance(data, dict) else []):
        if v is None:
            ad.pop(k, None)
        else:
            ad[k] = v
    after["data"] = ad
    for k in ("title", "refs", "tags"):
        if k in payload:
            after[k] = payload[k]
    # Only preserve status for writes whose payload is limited to hold controls.
    if isinstance(data, dict) and any(k not in ("hold", "sealed") for k in data):
        return status
    if _hold_content(ent) != _hold_content(after):
        return status
    return current


def _cr_hold_checks(st, cr):
    from fnmatch import fnmatchcase
    from .governance import _cr_target_entries
    ents = st.get("entities") or {}
    found = []
    seen = set()
    for pat, _ in _cr_target_entries(cr):
        pat = str(pat)
        if any(c in pat for c in "*?["):
            targets = [eid for eid in ents if fnmatchcase(eid, pat)]
        elif pat in ents:
            targets = [pat]
        else:
            subject, field, _ = parse_target_subject_field(st, pat)
            targets = [subject] if subject in ents and field else []
        for eid in targets:
            if eid not in seen:
                seen.add(eid)
                found.extend(entity_hold_checks(eid, ents[eid]))
    return found


def check_hold_events(base_st, events):
    """Check new events sequentially against the state at commit time. Replay does not call this."""
    from .snapshots import clone_state_shallow, cow_apply
    errors = []
    st = base_st
    copied = set()
    cloned = False

    def deny(checks, extra=""):
        reason = "; ".join(c[1] for c in checks)
        errors.append(
            f"hold/seal violation: {reason}.{extra} "
            "A reviewer with 'propose' and 'verify' permissions must place or release holds in a separate control-only write."
        )

    for i, ev in enumerate(events):
        t, sid = ev.get("type"), ev.get("subject")
        p = ev.get("payload") or {}
        if not isinstance(p, dict):
            p = {}
        ents = st.get("entities") or {}
        before = ents.get(sid)
        if not cloned and (len(events) > 1 or t in _MUTATE_TYPES):
            st = clone_state_shallow(base_st)
            copied = set()
            cloned = True

        if t == "approval.recorded" and p.get("decision", "approved") != "rejected":
            checks = entity_hold_checks(sid, before)
            if before and before.get("kind") == "change_request":
                checks = checks + _cr_hold_checks(st, before)
            if checks:
                deny(checks, " Approved changes and approvals do not override holds.")
        elif t == "input_set.defined":
            overrides = p.get("overrides") or {}
            if isinstance(overrides, dict):
                for target, patch in overrides.items():
                    if patch:
                        checks = entity_hold_checks(target, ents.get(target))
                        if checks:
                            deny(checks, " Input-set overrides cannot substitute values for held entities.")

        if t in _MUTATE_TYPES:
            cow_apply(st, ev, copied)
            after = (st.get("entities") or {}).get(sid)
            if t == "status.changed" and before is None:
                after = None
            if before is not None and after is not None:
                old, new = _active_holds(before), _active_holds(after)
                checks = entity_hold_checks(sid, before)
                if old or (new - old):
                    added = []
                    if new - old:
                        added = entity_hold_checks(sid, after)
                    if not (can_control_holds(ev.get("role")) and _is_control_only(before, after, ev)):
                        deny(checks or added)
            # Change-request approvals are checked against the resulting CR.
            if after is not None and after.get("kind") == "change_request" and t in (_CREATE_TYPES | {"entity.revised"}):
                ad = after.get("data") or {}
                pd = p.get("data") or {}
                if isinstance(ad, dict) and isinstance(pd, dict) and ad.get("cr_status") in _APPROVED_CR:
                    transitioned = before is None or "cr_status" in pd or "affected_targets" in pd
                    if transitioned:
                        checks = _cr_hold_checks(st, after)
                        if checks:
                            deny(checks, f" Change request '{sid}' cannot advance while a target is held.")
        elif cloned and i < len(events) - 1:
            cow_apply(st, ev, copied)
    return list(dict.fromkeys(errors))


def enforce_hold_events(base_st, events):
    from .vv import check_verification_events
    from .gov_rules import enforce_cr_governance_events
    errors = check_hold_events(base_st, events)
    if errors:
        raise SotError("event validation failed (log unchanged):" + "".join("\n  " + e for e in errors))
    enforce_cr_governance_events(base_st, events)
    verrs = check_verification_events(base_st, events)
    if verrs:
        raise SotError("event validation failed (log unchanged):" + "".join("\n  " + e for e in verrs))


def apply_simulate_checks(base_st, new_sealed, mdoc, val_errors, val_all_warnings):
    apply_simulate_governance_checks(base_st, new_sealed, mdoc, val_errors, val_all_warnings)
    val_errors.extend(e for e in check_hold_events(base_st, new_sealed) if e not in val_errors)
    from .vv import check_verification_events
    from .gov_rules import check_cr_governance_events
    val_errors.extend(e for e in check_verification_events(base_st, new_sealed) if e not in val_errors)
    val_errors.extend(e for e in check_cr_governance_events(base_st, new_sealed, log_bypasses=False) if e not in val_errors)
