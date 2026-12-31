"""v1.8 Scoped waivers, operating/load cases, and derived waiver coverage states. Pure Python stdlib."""

from datetime import datetime, timezone
import fnmatch

from . import core


def _parse_iso_dt(val):
    """Parse ISO-8601 date or datetime string (Python 3.10+ compatible) to UTC datetime."""
    if not val or not isinstance(val, str):
        return None
    s = val.strip()
    if not s:
        return None
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        s = s + "T23:59:59+00:00"
    elif s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _iso_gt(a, b):
    da = _parse_iso_dt(a)
    db = _parse_iso_dt(b)
    if da is None or db is None:
        return False
    return da > db


def _unwrap_scalar(val):
    if isinstance(val, dict) and "value" in val:
        return val["value"]
    return val


def waiver_matches_violation(waiver, v):
    """Return True if a waiver's scope covers violation v."""
    if not isinstance(waiver, dict) or not isinstance(v, dict):
        return False
    if waiver.get("requirement") != v.get("requirement_id"):
        return False
    targets = waiver.get("targets") or []
    if not targets:
        return True
    v_sub = v.get("target") or ""
    v_fld = v.get("field")
    v_case = v.get("case")
    for t in targets:
        if isinstance(t, str):
            if t == v_sub or fnmatch.fnmatchcase(v_sub, t):
                return True
            continue
        if not isinstance(t, dict):
            continue
        ts = t.get("subject") or "*"
        if ts != "*" and ts != v_sub and not fnmatch.fnmatchcase(v_sub, str(ts)):
            continue
        tf = t.get("field")
        if tf and tf != "*" and tf != v_fld:
            continue
        tcases = t.get("cases")
        if isinstance(tcases, str):
            tcases = [tcases]
        if tcases:
            if v_case not in tcases:
                continue
        return True
    return False


def evaluate_waiver_state(st, waiver, eval_time=None, raw_violations=None):
    """Derive waiver coverage state and diagnostics from the log and an explicit eval_time.

    States: 'closed' | 'expired' | 'needs_reapproval' | 'ready_to_close' | 'active'.
    """
    from .calcs_dag import binding_state
    from .predicates import (
        _strict_eq,
        evaluate_requirement_predicates,
        extract_binding_output,
        get_dotted,
    )

    now_s = eval_time or core.now_iso()
    ents = st.get("entities") or {}
    bindings = st.get("bindings") or {}

    if waiver.get("closed"):
        return {
            "id": waiver["id"],
            "state": "closed",
            "requirement": waiver.get("requirement"),
            "targets": waiver.get("targets") or [],
            "basis": waiver.get("basis") or {},
            "conditions": waiver.get("conditions") or [],
            "text_conditions": waiver.get("text_conditions") or [],
            "residual_risk": waiver.get("residual_risk", ""),
            "expires_at": waiver.get("expires_at"),
            "review_by": waiver.get("review_by"),
            "actor": waiver.get("actor"),
            "role": waiver.get("role"),
            "requested_by": waiver.get("requested_by"),
            "approval_ref": waiver.get("approval_ref"),
            "fixing_cr": waiver.get("fixing_cr"),
            "closed_by": waiver.get("closed_by"),
            "closed_at": waiver.get("closed_at"),
            "basis_reasons": [],
            "condition_violations": [],
            "review_due": False,
        }

    if raw_violations is None:
        raw_violations = evaluate_requirement_predicates(
            ents, st=st, apply_waivers=False, eval_time=now_s
        )

    scoped_viols = [v for v in raw_violations if waiver_matches_violation(waiver, v)]
    cond_ids = [c for c in (waiver.get("conditions") or []) if isinstance(c, str) and c]
    cond_viols = [v for v in raw_violations if v.get("requirement_id") in cond_ids]

    expires_at = waiver.get("expires_at")
    review_by = waiver.get("review_by")
    is_expired = bool(expires_at and _iso_gt(now_s, expires_at))
    review_due = bool(review_by and _iso_gt(now_s, review_by))

    basis = waiver.get("basis") if isinstance(waiver.get("basis"), dict) else {}
    basis_reasons = []
    req_id = waiver.get("requirement")
    req_ent = ents.get(req_id) if req_id else None

    pinned_req_ver = basis.get("requirement_version")
    if pinned_req_ver is not None and req_ent and int(req_ent.get("version", 1)) != int(pinned_req_ver):
        basis_reasons.append(
            f"requirement {req_id} changed from v{pinned_req_ver} to v{req_ent.get('version', 1)}"
        )

    bid = basis.get("calc_binding") or basis.get("binding")
    out_key = basis.get("output")
    pinned_required = _unwrap_scalar(basis.get("required"))
    if bid:
        b = bindings.get(bid)
        if not b or b.get("retired"):
            basis_reasons.append(f"pinned calc binding '{bid}' is missing or retired")
        else:
            bs = binding_state(st, b)
            if bs.get("live_freshness") != "current":
                basis_reasons.append(
                    f"pinned calc binding '{bid}' is {bs.get('live_freshness')} against live state"
                )
            elif out_key and pinned_required is not None:
                found_o, cur_req_val = extract_binding_output(b.get("result"), out_key)
                if not found_o:
                    basis_reasons.append(f"pinned calc output '{bid}.{out_key}' is missing")
                elif not _strict_eq(cur_req_val, pinned_required):
                    basis_reasons.append(
                        f"pinned calc output {bid}.{out_key} changed from {pinned_required!r} to {cur_req_val!r}"
                    )

    pinned_actual = _unwrap_scalar(basis.get("actual"))
    if pinned_actual is not None:
        for t in waiver.get("targets") or []:
            if isinstance(t, dict) and t.get("subject") and t.get("field"):
                tent = ents.get(t["subject"])
                if tent:
                    found_a, cur_act = get_dotted(tent.get("data") or {}, t["field"])
                    if not found_a or not _strict_eq(cur_act, pinned_actual):
                        basis_reasons.append(
                            f"actual value {t['subject']}.{t['field']} changed from {pinned_actual!r} to {cur_act!r}"
                        )

    for s in basis.get("sources") or []:
        if not isinstance(s, dict):
            continue
        doc_id = s.get("document")
        cited_rev = s.get("revision")
        if doc_id and cited_rev is not None:
            dent = ents.get(doc_id)
            if dent and dent.get("kind") == "document":
                cur_rev = (dent.get("data") or {}).get("revision")
                if cur_rev is not None and str(cur_rev) != str(cited_rev):
                    basis_reasons.append(
                        f"pinned source {doc_id} revised from {cited_rev} to {cur_rev}"
                    )

    from .spatial_migrate import waiver_covers_active_spatial_clash
    covers_clash = waiver_covers_active_spatial_clash(st, waiver)
    if not scoped_viols and req_ent is not None and not covers_clash:
        state = "ready_to_close"
    elif is_expired:
        state = "expired"
    elif cond_viols or basis_reasons:
        state = "needs_reapproval"
    else:
        state = "active"

    return {
        "id": waiver["id"],
        "state": state,
        "requirement": req_id,
        "targets": waiver.get("targets") or [],
        "basis": basis,
        "conditions": cond_ids,
        "text_conditions": waiver.get("text_conditions") or [],
        "residual_risk": waiver.get("residual_risk", ""),
        "expires_at": expires_at,
        "review_by": review_by,
        "actor": waiver.get("actor"),
        "role": waiver.get("role"),
        "requested_by": waiver.get("requested_by"),
        "approval_ref": waiver.get("approval_ref"),
        "basis_reasons": basis_reasons,
        "condition_violations": [
            {"requirement_id": cv["requirement_id"], "target": cv["target"], "field": cv["field"], "reason": cv["reason"]}
            for cv in cond_viols
        ],
        "review_due": review_due and state == "active",
    }


def evaluate_all_waivers(st, eval_time=None, raw_violations=None):
    """Evaluate all waivers in st using one consistent eval_time."""
    now_s = eval_time or core.now_iso()
    waivers = st.get("waivers") or {}
    if not waivers:
        return {}
    if raw_violations is None:
        from .predicates import evaluate_requirement_predicates
        raw_violations = evaluate_requirement_predicates(
            st.get("entities") or {}, st=st, apply_waivers=False, eval_time=now_s
        )
    return {
        wid: evaluate_waiver_state(st, w, eval_time=now_s, raw_violations=raw_violations)
        for wid, w in sorted(waivers.items())
    }


def is_violation_waived(st, violation, eval_time=None, raw_violations=None):
    """Return True iff an active scoped waiver covers violation."""
    waivers = st.get("waivers") or {}
    if not waivers:
        return False
    now_s = eval_time or core.now_iso()
    for w in waivers.values():
        if w.get("closed"):
            continue
        if not waiver_matches_violation(w, violation):
            continue
        ev = evaluate_waiver_state(st, w, eval_time=now_s, raw_violations=raw_violations)
        if ev["state"] == "active":
            return True
    return False


def render_waivers_data(st, snap=None, eval_time=None):
    now_s = eval_time or core.now_iso()
    evaluated = evaluate_all_waivers(st, eval_time=now_s)
    rows = list(evaluated.values())
    counts = {
        "total": len(rows),
        "active": sum(1 for r in rows if r["state"] == "active"),
        "needs_reapproval": sum(1 for r in rows if r["state"] == "needs_reapproval"),
        "expired": sum(1 for r in rows if r["state"] == "expired"),
        "ready_to_close": sum(1 for r in rows if r["state"] == "ready_to_close"),
        "closed": sum(1 for r in rows if r["state"] == "closed"),
    }
    return {"eval_time": now_s, "summary": counts, "waivers": rows}


def render_waivers_md(st, snap=None, vs=None):
    data = render_waivers_data(st, snap=snap)
    s = data["summary"]
    lines = [
        "# Scoped Waivers & Residual Risk",
        f"Total: **{s['total']}** | Active: **{s['active']}** | Needs reapproval: **{s['needs_reapproval']}** | "
        f"Expired: **{s['expired']}** | Ready to close: **{s['ready_to_close']}** | Closed: **{s['closed']}**",
        "",
    ]
    if not data["waivers"]:
        lines.append("_No scoped waivers recorded._")
        return lines
    for w in data["waivers"]:
        t_parts = []
        for t in w["targets"]:
            if isinstance(t, dict):
                s_lbl = t.get("subject", "*")
                if t.get("field"):
                    s_lbl += "." + str(t["field"])
                if t.get("cases"):
                    s_lbl += " [" + ",".join(t["cases"]) + "]"
                t_parts.append(s_lbl)
            else:
                t_parts.append(str(t))
        t_str = ", ".join(t_parts) or "*"
        lines.append(f"- **`{w['id']}`** [{w['state']}] on `{w['requirement']}` ({t_str})")
        lines.append(f"  - Approver: {w.get('actor')} ({w.get('role')}) | Expires: {w.get('expires_at') or '-'} | Review by: {w.get('review_by') or '-'}")
        lines.append(f"  - Residual risk: {w.get('residual_risk') or '-'}")
        if w.get("conditions"):
            lines.append("  - Conditions: " + ", ".join(w["conditions"]))
        if w.get("basis_reasons"):
            lines.append("  - Basis changes: " + "; ".join(w["basis_reasons"]))
        if w.get("condition_violations"):
            lines.append(f"  - Condition violations: {len(w['condition_violations'])}")
    return lines
