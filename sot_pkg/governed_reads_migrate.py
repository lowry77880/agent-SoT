"""Governed Reads (v3 §3.12, INV-23): opt-in migration planner for existing v3 stores."""
import copy

from .core import SotError, load_events, replay
from .governed_reads_events import SKIP_HISTORY_FIELDS, _extract_val_unit, _is_v3, ensure_gr_state


def _baseline_is_frozen(bs):
    if not isinstance(bs, dict):
        return False
    return (
        bs.get("freeze_state") == "frozen"
        or bs.get("state") == "frozen"
        or bs.get("status") == "accepted"
    )


def _all_conditions_closed(ev, p, all_evts):
    """Return True iff a conditional approval's conditions are all explicitly closed."""
    if p.get("conditions_closed") is True:
        return True
    if str(p.get("condition_status") or "").strip().lower() in ("closed", "satisfied", "met"):
        return True
    conds = p.get("conditions")
    if isinstance(conds, list) and conds:
        if all(
            isinstance(c, dict)
            and (
                c.get("closed") is True
                or str(c.get("status") or c.get("state") or "").strip().lower()
                in ("closed", "satisfied", "met", "verified")
            )
            for c in conds
        ):
            return True
    # Check if a later event explicitly closed this conditional approval's conditions
    ev_id = ev.get("event_id")
    ev_seq = ev.get("seq") or 0
    sid = ev.get("subject")
    for later in all_evts:
        if (later.get("seq") or 0) <= ev_seq:
            continue
        lt = later.get("type")
        lp = later.get("payload") if isinstance(later.get("payload"), dict) else {}
        if lt == "approval.recorded" and later.get("subject") == sid:
            ldec = str(lp.get("decision") or "").strip().lower()
            if ldec == "approved" and (
                lp.get("closes_approval") == ev_id
                or lp.get("supersedes_approval") == ev_id
                or (ev_id and ev_id in (later.get("parents") or []))
            ):
                return True
        if lt == "approval.dispositioned":
            is_closed = (
                lp.get("conditions_closed") is True
                or str(lp.get("condition_status") or "").lower() == "closed"
                or str(lp.get("disposition") or "").lower() == "conditions_closed"
            )
            if is_closed:
                if later.get("subject") == sid or lp.get("closes_approval") == ev_id or lp.get("target_subject") == sid:
                    return True
                if ev_id and ev_id in (later.get("parents") or []):
                    return True
    return False


def _approval_decision_status(ev, p, all_evts):
    """Classify an approval.recorded event as ('approved', reason), ('open_conditional', reason), or ('rejected', reason)."""
    dec = str(p.get("decision") or "").strip().lower()
    if dec == "approved":
        return "approved", None
    if dec == "conditional":
        if _all_conditions_closed(ev, p, all_evts):
            return "approved", "conditional_all_closed"
        return "open_conditional", "conditional_approval_with_open_conditions"
    if dec == "rejected":
        return "rejected", "rejected_approval"
    return "rejected", f"unsupported_decision:{dec or 'none'}"


def _entity_snapshot_for_version(st, all_evts, ev, sid, target_ver):
    """Return the entity data dict and exact version tied to an approval event."""
    ent = (st.get("entities") or {}).get(sid)
    if not isinstance(ent, dict):
        return None, None
    if target_ver is not None:
        vers = ent.get("versions") if isinstance(ent.get("versions"), dict) else {}
        snap = vers.get(str(target_ver)) or vers.get(target_ver)
        if isinstance(snap, dict) and isinstance(snap.get("data"), dict):
            return snap["data"], int(target_ver)
    # Fallback: replay up to the approval event seq to capture the exact version at approval time
    sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= (ev.get("seq") or 0)]
    ast = replay(sub_evts)
    aent = (ast.get("entities") or {}).get(sid) or {}
    if not isinstance(aent, dict) or not isinstance(aent.get("data"), dict):
        return None, None
    aver = aent.get("version", 1)
    if target_ver is not None and int(target_ver) != int(aver):
        return None, None
    return aent["data"], aver


def plan_governed_reads_migration(st):
    """Dry-run plan for opt-in migration on an existing v3 store.

    Infers acceptance ONLY from:
      1. Signed / frozen baselines (freeze_state == 'frozen' / state == 'frozen' / status == 'accepted')
      2. Explicit version-pinned approvals where decision == 'approved', or decision == 'conditional'
         whose conditions are all closed (rejected records NEVER count; open conditionals go to migration_debt)
      3. review.approved / requirement.agreed tied to exact versions.
    Never treats a value as accepted merely because it is current.
    """
    if not _is_v3(st):
        raise SotError("[INV-23.v3_store_required] governed-reads migrate applies only to v3 stores")
    gr = ensure_gr_state(st)
    inferred_by_key = {}
    conditional_debt_reasons = {}

    all_evts = st.get("events")
    if not isinstance(all_evts, list):
        try:
            all_evts = load_events()
        except Exception:
            all_evts = []

    # 1. Signed / frozen immutable baselines
    for bid, bs in sorted((st.get("baselines") or {}).items()):
        if not _baseline_is_frozen(bs):
            continue
        bseq = bs.get("seq") if bs.get("seq") is not None else bs.get("event_seq")
        if bseq is None:
            continue
        sub_evts = [e for e in all_evts if (e.get("seq") or 0) <= int(bseq)]
        bst = replay(sub_evts)
        for eid, ent in sorted((bst.get("entities") or {}).items()):
            if ent.get("kind") in ("project", "document", "finding", "import_debt", "missing_input"):
                continue
            d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
            for fk, fv in sorted(d.items()):
                if fk in SKIP_HISTORY_FIELDS:
                    continue
                val, unit = _extract_val_unit(fv)
                inferred_by_key[(eid, fk)] = {
                    "entity_id": eid,
                    "field": fk,
                    "value": copy.deepcopy(val),
                    "unit": unit,
                    "raw": copy.deepcopy(fv),
                    "entity_version": ent.get("version", 1),
                    "source_kind": "baseline",
                    "baseline_id": bid,
                    "source_event_id": bs.get("event_id"),
                    "approved_at": bs.get("frozen_at") or bs.get("ts"),
                }

    # 2. Explicit version-pinned approvals / review.approved / requirement.agreed
    for ev in all_evts:
        et = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if et not in ("review.approved", "requirement.agreed", "approval.recorded"):
            continue
        ent = (st.get("entities") or {}).get(sid)
        if not isinstance(ent, dict):
            continue
        if et == "approval.recorded":
            status, reason = _approval_decision_status(ev, p, all_evts)
            if status == "rejected":
                continue
            if status == "open_conditional":
                conditional_debt_reasons[sid] = reason
                continue

        target_ver = p.get("target_version")
        if target_ver is None:
            target_ver = p.get("entity_version")
        if target_ver is None:
            target_ver = p.get("version")

        snap_data, exact_ver = _entity_snapshot_for_version(st, all_evts, ev, sid, target_ver)
        if not isinstance(snap_data, dict):
            continue
        for fk, fv in sorted(snap_data.items()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            val, unit = _extract_val_unit(fv)
            inferred_by_key[(sid, fk)] = {
                "entity_id": sid,
                "field": fk,
                "value": copy.deepcopy(val),
                "unit": unit,
                "raw": copy.deepcopy(fv),
                "entity_version": exact_ver or 1,
                "source_kind": et,
                "source_event_id": ev.get("event_id"),
                "approved_by": ev.get("actor"),
                "approved_role": ev.get("role"),
                "approved_at": ev.get("ts") or ev.get("timestamp"),
            }

    inferred = [inferred_by_key[k] for k in sorted(inferred_by_key.keys())]
    inferred_keys = set(inferred_by_key.keys())

    # 3. Remaining entity fields without a valid acceptance/baseline become migration_debt
    debt = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") in ("project", "document", "finding", "import_debt", "missing_input"):
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        for fk, fv in sorted(d.items()):
            if fk in SKIP_HISTORY_FIELDS:
                continue
            has_existing_acc = bool((gr["acceptances"].get(eid) or {}).get(fk))
            if (eid, fk) not in inferred_keys and not has_existing_acc:
                hist = (gr["field_history"].get(eid) or {}).get(fk) or []
                debt.append({
                    "entity_id": eid,
                    "field": fk,
                    "latest_event_id": hist[-1]["event_id"] if hist else None,
                    "value": copy.deepcopy(_extract_val_unit(fv)[0]),
                    "reason": conditional_debt_reasons.get(eid) or "no_version_pinned_acceptance_or_signed_baseline",
                })

    return {
        "inferred_acceptances": inferred,
        "migration_debt": debt,
        "summary": {
            "inferred_count": len(inferred),
            "migration_debt_count": len(debt),
        },
    }
