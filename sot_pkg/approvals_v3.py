"""v3 Phase 3 regulator approvals, deterministic unit-aware condition checking, human disposition, and pre-expiry alerts (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy
from datetime import datetime, timezone

from .core import SotError
from .lifecycle_v3 import bump_entity_version
from .predicates import eval_constraint_op_detail, evaluate_requirement_predicates, get_dotted
from .quantities import build_unit_table
from .stages import is_stage_envelope, stage_entry_value
from .v3_registry import is_v3_store

VALID_DISPOSITIONS = ("still_covered", "amend", "resubmit")


def _parse_iso_dt(raw):
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        raise SotError(f"[INV-09.invalid_expiry_date] invalid ISO-8601 date/timestamp '{raw}'")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _normalize_qty(val, fallback_unit=None):
    """Normalize stage envelopes and {value, unit} dicts into canonical {v, unit} quantities for unit-aware comparison."""
    if is_stage_envelope(val):
        stages = val.get("stages") or {}
        gov = val.get("governing") or "design"
        if gov in stages:
            val = stage_entry_value(stages[gov])
        elif "design" in stages:
            val = stage_entry_value(stages["design"])
    if isinstance(val, dict):
        if "v" in val and "unit" in val:
            return val
        if "value" in val and "unit" in val and isinstance(val["value"], (int, float)):
            out = {"v": val["value"], "unit": str(val["unit"])}
            for extra in ("tol", "tol_plus", "tol_minus", "unc", "k", "basis"):
                if extra in val:
                    out[extra] = val[extra]
            return out
    if fallback_unit and isinstance(val, (int, float)) and not isinstance(val, bool):
        return {"v": val, "unit": str(fallback_unit)}
    return val


def _evaluate_condition_unit_aware(st, ents, cond_req_id_or_dict, unit_table):
    """Evaluate one approval condition (requirement ID or inline condition dict) with unit-aware comparison.

    Returns list of violation dicts with 'requirement_id' populated.
    """
    violations = []
    if isinstance(cond_req_id_or_dict, dict):
        c = cond_req_id_or_dict
        cid = str(c.get("id") or c.get("requirement_id") or f"inline:{c.get('field')}")
        target = c.get("target")
        targets = [target] if target else list(c.get("targets") or [])
        constraints = [c]
    else:
        cid = str(cond_req_id_or_dict)
        rent = ents.get(cid)
        if not rent or rent.get("kind") != "requirement":
            return []
        rd = rent.get("data") or {}
        targets = []
        if rd.get("target"):
            targets.append(rd["target"])
        for t in (rd.get("targets") or []):
            if t not in targets:
                targets.append(t)
        constraints = list(rd.get("constraints") or [])
        for case_obj in (rd.get("cases") or []):
            if isinstance(case_obj, dict):
                constraints.extend(case_obj.get("constraints") or [])

    for c in constraints:
        if not isinstance(c, dict):
            continue
        field = c.get("field")
        op = c.get("op")
        if not field or not op:
            continue
        c_unit = c.get("unit")
        expected = _normalize_qty(c.get("value"), fallback_unit=c_unit)
        for tid in targets:
            tent = ents.get(tid)
            if not isinstance(tent, dict):
                continue
            tdata = tent.get("data") or {}
            found, raw_actual = get_dotted(tdata, field)
            if not found:
                continue
            actual = _normalize_qty(raw_actual)
            status, reason = eval_constraint_op_detail(actual, op, expected, found=True, unit_table=unit_table)
            if status != "pass":
                violations.append({
                    "requirement_id": cid,
                    "target": tid,
                    "field": field,
                    "op": op,
                    "expected": expected,
                    "actual": actual,
                    "reason": reason,
                })
    return violations


def unsettled_approvals(st):
    """Return list of approval entities that are suspect, expired, or require amendment/resubmission."""
    out = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") != "approval":
            continue
        d = ent.get("data") or {}
        state = str(d.get("state") or "active")
        if state in ("superseded", "revoked"):
            continue
        if state != "active" or d.get("disposition_required"):
            out.append({
                "approval_id": eid,
                "state": state,
                "disposition_required": bool(d.get("disposition_required")),
                "suspect_reason": d.get("suspect_reason"),
            })
    return out


def compute_expiry_alerts(st, as_of=None):
    """Compute pre-expiry and expired alerts for all approval and evidence entities."""
    now = _parse_iso_dt(as_of) if as_of else datetime.now(timezone.utc)
    expired = []
    expiring_soon = []
    active_with_expiry = []

    for eid, ent in sorted((st.get("entities") or {}).items()):
        if ent.get("kind") not in ("approval", "evidence"):
            continue
        d = ent.get("data") or {}
        if d.get("state") in ("superseded", "revoked"):
            continue
        exp_raw = d.get("expires_at")
        if not exp_raw:
            continue
        exp_dt = _parse_iso_dt(exp_raw)
        warn_days = int(d.get("warn_before_days") if d.get("warn_before_days") is not None else 30)
        delta_days = (exp_dt - now).total_seconds() / 86400.0
        rec = {
            "id": eid,
            "kind": ent.get("kind"),
            "title": ent.get("title") or eid,
            "expires_at": exp_raw,
            "warn_before_days": warn_days,
            "days_remaining": round(delta_days, 2),
            "state": d.get("state", "active"),
        }
        if delta_days <= 0:
            rec["alert"] = "expired"
            expired.append(rec)
        elif delta_days <= warn_days:
            rec["alert"] = "expiring_soon"
            expiring_soon.append(rec)
        else:
            rec["alert"] = "ok"
            active_with_expiry.append(rec)

    return {
        "as_of": now.isoformat(),
        "expired": expired,
        "expiring_soon": expiring_soon,
        "active_with_expiry": active_with_expiry,
        "total_alerts": len(expired) + len(expiring_soon),
    }


def check_approval_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for approval entities and approval.dispositioned."""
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
            if p.get("kind") == "approval":
                d = p.get("data") if isinstance(p.get("data"), dict) else {}
                if not d.get("bound_baseline_id") and not d.get("bound_entities"):
                    raise SotError(
                        f"[INV-09.approval_binding_required] approval '{sid}' must specify bound_baseline_id or bound_entities"
                    )
                bl_id = d.get("bound_baseline_id")
                if bl_id and bl_id not in (base_st.get("baselines") or {}):
                    raise SotError(f"[INV-09.unknown_baseline] approval '{sid}' binds to unknown baseline '{bl_id}'")
                sup_id = str(d.get("supersedes") or "").strip()
                if sup_id:
                    sup_ent = sim_ents.get(sup_id)
                    if not sup_ent or sup_ent.get("kind") != "approval":
                        raise SotError(
                            f"[INV-09.unknown_superseded_approval] approval '{sid}' supersedes unknown approval '{sup_id}'"
                        )
                allowed_ckeys = {"id", "requirement_id", "target", "targets", "field", "op", "value", "unit", "description", "notes"}
                for cond in (d.get("approval_conditions") or []):
                    if isinstance(cond, dict):
                        unknown = sorted(set(cond.keys()) - allowed_ckeys)
                        if unknown:
                            raise SotError(
                                f"[INV-09.unknown_condition_key] approval '{sid}' inline condition has unknown key(s): "
                                f"{', '.join(unknown)} (allowed: {', '.join(sorted(allowed_ckeys))})"
                            )
                        ctargets = ([cond["target"]] if cond.get("target") else []) + list(cond.get("targets") or [])
                        if not ctargets or not cond.get("field") or not cond.get("op") or "value" not in cond:
                            raise SotError(
                                f"[INV-09.invalid_approval_condition] approval '{sid}' inline condition requires "
                                "target (or targets), field, op, and value"
                            )
                        continue
                    rent = sim_ents.get(cond)
                    if not rent or rent.get("kind") != "requirement":
                        raise SotError(
                            f"[INV-09.unknown_approval_condition] approval '{sid}' condition '{cond}' "
                            "is not a registered requirement entity"
                        )
                if d.get("expires_at"):
                    _parse_iso_dt(d["expires_at"])
            sim_ents[sid] = {"id": sid, "kind": p.get("kind"), "data": copy.deepcopy(p.get("data") or {})}

        elif t == "approval.dispositioned":
            if not is_human:
                raise SotError(
                    f"[INV-09.human_disposition_required] approval.dispositioned on '{sid}' "
                    "requires a token-bound human principal"
                )
            ent = sim_ents.get(sid)
            is_reg_approval = bool(ent and ent.get("kind") == "approval")
            if not is_reg_approval:
                from .core import ensure_events
                legacy_hit = any(
                    e.get("type") == "approval.recorded" and (e.get("event_id") == sid or e.get("subject") == sid)
                    for e in (ensure_events(base_st) or [])
                )
                if not legacy_hit:
                    raise SotError(f"[INV-09.unknown_approval] approval.dispositioned targets unknown approval '{sid}'")
            disp = str(p.get("disposition") or "").strip()
            if disp not in VALID_DISPOSITIONS:
                raise SotError(
                    f"[INV-09.invalid_disposition] disposition '{disp}' must be one of {', '.join(VALID_DISPOSITIONS)}"
                )
            rat = str(p.get("rationale") or ev.get("rationale") or "").strip()
            if not rat:
                raise SotError(f"[INV-09.missing_rationale] approval.dispositioned on '{sid}' requires a rationale")


def _approval_covers_entity(st, approval_data, entity_id):
    bound = list(approval_data.get("bound_entities") or [])
    if entity_id in bound:
        return True
    scope = list(approval_data.get("covered_scope") or [])
    if entity_id in scope:
        return True
    ents = st.get("entities") or {}
    for cond in (approval_data.get("approval_conditions") or []):
        if isinstance(cond, dict):
            if cond.get("target") == entity_id or entity_id in (cond.get("targets") or []):
                return True
            continue
        rent = ents.get(cond)
        if rent:
            rd = rent.get("data") or {}
            if rd.get("target") == entity_id or entity_id in (rd.get("targets") or []):
                return True
    return False


def evaluate_approvals_for_entity_change(st, changed_entity_id, ev):
    """Deterministic unit-aware check: if change stays within approval_conditions[] keep active; else flag suspect."""
    ents = st.get("entities") or {}
    all_violations = evaluate_requirement_predicates(ents, st=st)
    unit_table = build_unit_table(st)

    for aid, aent in ents.items():
        if aent.get("kind") != "approval":
            continue
        ad_orig = aent.get("data") or {}
        if ad_orig.get("state") in ("superseded", "revoked", "amend_required", "resubmit_required"):
            continue
        cond_list = list(ad_orig.get("approval_conditions") or [])
        covers = _approval_covers_entity(st, ad_orig, changed_entity_id)
        if not covers and not ad_orig.get("bound_baseline_id"):
            continue

        cond_id_set = {c for c in cond_list if isinstance(c, str)}
        violated = []
        seen_keys = set()
        for cond in cond_list:
            for uv in _evaluate_condition_unit_aware(st, ents, cond, unit_table):
                k = (uv.get("requirement_id"), uv.get("target"), uv.get("field"))
                if k not in seen_keys:
                    seen_keys.add(k)
                    violated.append(uv)
        # Keep non-simple predicate violations (e.g. ref ops / all_equal / ordered) from evaluate_requirement_predicates
        for v in all_violations:
            if v.get("requirement_id") in cond_id_set and v.get("op") not in ("<=", "<", ">=", ">", "==", "!="):
                k = (v.get("requirement_id"), v.get("target"), v.get("field"))
                if k not in seen_keys:
                    seen_keys.add(k)
                    violated.append(v)

        out_of_scope = bool(
            ad_orig.get("bound_baseline_id")
            and (ad_orig.get("bound_entities") or ad_orig.get("covered_scope"))
            and not covers
        )
        ad = copy.deepcopy(ad_orig)
        aent["data"] = ad
        check_rec = {
            "event_id": ev.get("event_id"),
            "changed_entity": changed_entity_id,
            "timestamp": ev.get("timestamp"),
            "violated_conditions": sorted({v.get("requirement_id") for v in violated}),
            "out_of_scope": out_of_scope,
            "result": "suspect" if (violated or out_of_scope) else "within_conditions",
        }
        ad.setdefault("condition_checks", []).append(check_rec)

        if violated or out_of_scope:
            ad["state"] = "suspect"
            ad["disposition_required"] = True
            if violated:
                req_list = ", ".join(sorted({v.get("requirement_id") for v in violated}))
                ad["suspect_reason"] = f"change to {changed_entity_id} ({ev.get('event_id')}) violated approval conditions: {req_list}"
            else:
                ad["suspect_reason"] = f"change to {changed_entity_id} ({ev.get('event_id')}) is outside approval covered scope"
            ad["violated_conditions"] = sorted({v.get("requirement_id") for v in violated})
        else:
            if ad.get("state") in (None, "active"):
                ad["state"] = "active"
                ad["disposition_required"] = False


def apply_approval_event(st, ev):
    """Apply approval.dispositioned to state. Returns True if handled."""
    if ev.get("type") != "approval.dispositioned":
        return False
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ent = (st.get("entities") or {}).get(sid)
    if not ent or ent.get("kind") != "approval":
        disp = str(p.get("disposition") or "").strip()
        rat = str(p.get("rationale") or ev.get("rationale") or "").strip()
        st.setdefault("legacy_approval_dispositions", {}).setdefault(sid, []).append({
            "event_id": ev.get("event_id"), "timestamp": ev.get("timestamp"),
            "actor": ev.get("actor"), "role": ev.get("role"), "disposition": disp, "rationale": rat,
        })
        return True
    d = copy.deepcopy(ent.get("data") or {})
    ent["data"] = d
    disp = str(p.get("disposition") or "").strip()
    rat = str(p.get("rationale") or ev.get("rationale") or "").strip()
    rec = {
        "event_id": ev.get("event_id"),
        "disposition": disp,
        "rationale": rat,
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "timestamp": ev.get("timestamp"),
    }
    d.setdefault("disposition_history", []).append(rec)
    d["disposition"] = disp
    d["disposition_rationale"] = rat
    d["disposition_by"] = ev.get("actor")
    d["disposition_at"] = ev.get("timestamp")
    if disp == "still_covered":
        d["state"] = "active"
        d["disposition_required"] = False
        d["suspect_reason"] = None
    elif disp == "amend":
        d["state"] = "amend_required"
        d["disposition_required"] = False
    elif disp == "resubmit":
        d["state"] = "resubmit_required"
        d["disposition_required"] = False
    bump_entity_version(ent, ev)
    return True


def apply_approval_post_event(st, ev):
    """When a replacement approval is created with data.supersedes, settle the prior approval as superseded."""
    if ev.get("type") != "entity.created":
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if p.get("kind") != "approval":
        return
    d = p.get("data") if isinstance(p.get("data"), dict) else {}
    sup_id = str(d.get("supersedes") or "").strip()
    if not sup_id:
        return
    prior = (st.get("entities") or {}).get(sup_id)
    if not prior or prior.get("kind") != "approval":
        return
    pd = copy.deepcopy(prior.get("data") or {})
    prior["data"] = pd
    pd["state"] = "superseded"
    pd["disposition_required"] = False
    pd["suspect_reason"] = None
    pd["superseded_by"] = ev.get("subject")
    pd["superseded_at"] = ev.get("timestamp")
    pd["superseded_event_id"] = ev.get("event_id")
    bump_entity_version(prior, ev)
