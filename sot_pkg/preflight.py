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

    # 2. Entity status / hold-point check
    if exists:
        status = ent.get("status")
        if status in _LOCKED_STATUSES:
            _escalate("denied")
            reasons.append(f"subject '{subject}' has locked status '{status}'")
            hints.append(f"Cannot directly revise a '{status}' subject; clear hold or open a governed revision.")
        edata = ent.get("data") or {}
        if isinstance(edata, dict) and (edata.get("hold") is True or edata.get("sealed") is True):
            _escalate("denied")
            reasons.append(f"subject '{subject}' has an active hold/sealed flag")
            hints.append("Clear the hold flag via an authorized reviewer before writing.")
        if "hold" in (ent.get("tags") or []):
            _escalate("denied")
            reasons.append(f"subject '{subject}' is tagged 'hold'")
            hints.append("Remove the 'hold' tag via an authorized reviewer before writing.")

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
