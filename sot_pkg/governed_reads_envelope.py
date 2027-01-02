"""Unified governed-reads response envelope builder and canonical item key helper (v3 §3.12, INV-23)."""
import copy


def canonical_item_key(view_id, raw_key):
    """Normalize a view item key to ONE canonical form everywhere (strips optional '<view_id>:' prefix)."""
    s = str(raw_key or "").strip()
    prefix = f"{view_id}:"
    if view_id and s.startswith(prefix):
        return s[len(prefix):]
    return s


def build_governed_envelope(resolved_entity):
    """Extract the canonical governed-reads envelope fields from a resolved entity dict."""
    if not isinstance(resolved_entity, dict):
        return {}
    gov_fields = copy.deepcopy(resolved_entity.get("governed_fields") or {})
    pending_by_field = {
        fk: copy.deepcopy(fr.get("pending_proposals") or [])
        for fk, fr in gov_fields.items()
        if isinstance(fr, dict) and fr.get("pending_proposals")
    }
    return {
        "read_mode": resolved_entity.get("read_mode"),
        "governed_fields": gov_fields,
        "inline_status": resolved_entity.get("inline_status", "none"),
        "inline_statuses": list(resolved_entity.get("inline_statuses") or []),
        "pending_proposals_count": int(resolved_entity.get("pending_proposals_count") or 0),
        "pending_proposals": pending_by_field,
    }


def attach_governed_envelope(st, entity_id, rec, *, read_mode=None, stage=None, operating_case=None, compact=False):
    """Attach the ONE canonical governed-reads envelope to any entity read record (read, query, batch-get, context-pack, MCP).

    No-op when governed reads is not active on the store (preserves v1/v2/unmigrated outputs byte-for-byte).
    """
    from .governed_reads import is_governed_reads_active, resolve_entity_read

    if not isinstance(rec, dict) or not is_governed_reads_active(st):
        return rec
    # Reuse already-resolved entity if present with matching mode; else resolve via shared resolver
    if (
        isinstance(rec.get("governed_fields"), dict)
        and rec.get("read_mode")
        and (read_mode is None or rec.get("read_mode") == read_mode)
    ):
        resolved = rec
    else:
        eff_mode = read_mode or st.get("_read_mode")
        resolved = resolve_entity_read(
            st, entity_id, read_mode=eff_mode, stage=stage, operating_case=operating_case, compact=compact
        )
        if resolved is None:
            return rec
    env = build_governed_envelope(resolved)
    out = dict(rec)
    out.update(env)
    return out


import re

DEFAULT_ACCEPTOR_ROLES = ("approver", "admin")

# Documented subset of Python format-spec allowed for display_only.definition.format
# Examples: ".1f", ".0f", ",.2f", ".3g", "+.2f", "04d", or "{:.1f}" / "{:.1f} kPa"
DISPLAY_FORMAT_SPEC_RE = re.compile(r"^[+-]?0?\d*(?:,\d*)?(?:\.\d+)?[fFgGeEd]$")
DISPLAY_BRACED_FMT_RE = re.compile(r"^[^\{\}]*\{:(?:[+-]?0?\d*(?:,\d*)?(?:\.\d+)?[fFgGeEd])\}[^\{\}]*$")


def is_valid_display_format(fmt):
    if not isinstance(fmt, str) or not fmt.strip():
        return False
    s = fmt.strip()
    return bool(DISPLAY_FORMAT_SPEC_RE.match(s) or DISPLAY_BRACED_FMT_RE.match(s))


def get_acceptor_roles(st):
    """Return allowed acceptor roles from store policy governed_reads.acceptor_roles (default: approver, admin)."""
    pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
    gr_pol = pol.get("governed_reads") if isinstance(pol.get("governed_reads"), dict) else {}
    roles = gr_pol.get("acceptor_roles")
    if isinstance(roles, list) and roles:
        return frozenset(str(r).strip().lower() for r in roles if str(r).strip())
    return frozenset(DEFAULT_ACCEPTOR_ROLES)


def convert_and_format_display_value(st, raw_val, raw_unit, target_unit=None, target_prec=None, target_fmt=None):
    """Convert raw_val/raw_unit into target_unit, apply precision and Python format-spec subset. Returns (val, unit, formatted)."""
    from .quantities import build_unit_table, convert_quantity

    u = raw_unit
    num_val = raw_val
    is_qty_dict = isinstance(raw_val, dict) and ("v" in raw_val or "value" in raw_val) and "unit" in raw_val
    if is_qty_dict:
        num_val = raw_val.get("v", raw_val.get("value"))
        if not u:
            u = raw_val.get("unit")

    val = num_val
    if target_unit and num_val is not None and u and str(u) != str(target_unit):
        try:
            conv = convert_quantity({"v": num_val, "unit": u}, str(target_unit), unit_table=build_unit_table(st))
            val = conv.get("v", conv.get("value"))
            u = conv.get("unit", str(target_unit))
        except Exception:
            pass

    if target_prec is not None and isinstance(val, (int, float)) and not isinstance(val, bool):
        prec = int(target_prec)
        val = round(val, prec)
        if prec == 0:
            val = int(val)

    formatted = None
    if target_fmt and val is not None:
        fs = str(target_fmt).strip()
        try:
            if DISPLAY_FORMAT_SPEC_RE.match(fs):
                num_str = format(val, fs)
                formatted = f"{num_str} {u}".strip() if u else num_str
            elif DISPLAY_BRACED_FMT_RE.match(fs):
                formatted = fs.format(val)
            else:
                formatted = f"{val} {u}".strip() if u else str(val)
        except Exception:
            formatted = f"{val} {u}".strip() if u else str(val)
    elif val is not None and (target_prec is not None or target_unit):
        num_str = f"{val:.{int(target_prec)}f}" if (target_prec is not None and isinstance(val, (int, float))) else str(val)
        formatted = f"{num_str} {u}".strip() if u else num_str
    return val, u, formatted


def absent_from_baseline_record(entity_id, baseline_id, bmeta=None, *, field=None, compact=False):
    """Canonical absent-from-baseline record for post-baseline entities across all read surfaces."""
    bm = bmeta if isinstance(bmeta, dict) else {}
    mode = f"baseline:{baseline_id}"
    reason = f"entity '{entity_id}' did not exist in baseline '{baseline_id}'"
    gov_src = {"kind": "baseline", "id": baseline_id, "event_id": bm.get("event_id"), "seq": bm.get("event_seq")}
    if field is not None:
        res = {
            "entity_id": entity_id,
            "field": field,
            "value": None,
            "unit": None,
            "exists_in_baseline": False,
            "baseline_id": baseline_id,
            "read_mode": mode,
            "fact_version": None,
            "governing_source": gov_src,
            "fact_ref": None,
            "status": "absent_from_baseline",
            "statuses": ["absent_from_baseline"],
            "root_causes": [{"kind": "absent_from_baseline", "id": entity_id, "baseline_id": baseline_id, "reason": reason}],
            "pending_proposals": [],
        }
        return {k: res[k] for k in ("entity_id", "field", "value", "unit", "exists_in_baseline", "baseline_id", "read_mode", "status", "statuses", "root_causes")} if compact else res
    return {
        "id": entity_id,
        "entity_id": entity_id,
        "exists_in_baseline": False,
        "baseline_id": baseline_id,
        "read_mode": mode,
        "status": "absent_from_baseline",
        "inline_status": "absent_from_baseline",
        "inline_statuses": ["absent_from_baseline"],
        "governing_source": gov_src,
        "data": {},
        "governed_fields": {},
        "pending_proposals_count": 0,
        "pending_proposals": {},
        "reason": reason,
    }


def attach_calc_binding_envelope(st, b_out):
    """Attach governed-reads inline status and root_causes for calculator qualification on a calc binding read."""
    from .calc_qual import binding_calc_qual_state
    cqs = binding_calc_qual_state(st, b_out)
    if not cqs:
        return b_out
    statuses = []
    root_causes = []
    if cqs.get("withdrawn"):
        statuses.append("suspect")
        root_causes.append({
            "kind": "version_withdrawn",
            "calculator_id": cqs["calculator_id"],
            "version": cqs["calculator_version"],
            "reason": cqs.get("withdrawal_reason") or "calculator version withdrawn",
        })
    if cqs.get("stale_on_adoption"):
        statuses.append("stale")
        root_causes.append({
            "kind": "calculator_version_adopted",
            "calculator_id": cqs["calculator_id"],
            "pinned_version": cqs["calculator_version"],
            "adopted_version": cqs.get("adopted_version"),
            "reason": f"project adopted {cqs['calculator_id']}@{cqs.get('adopted_version')}",
        })
    for pr in (cqs.get("provisional_reasons") or []):
        if "provisional" not in statuses:
            statuses.append("provisional")
        root_causes.append({
            "kind": pr,
            "calculator_id": cqs["calculator_id"],
            "version": cqs["calculator_version"],
            "reason": (
                f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} is not adopted in this project"
                if pr == "unadopted_calculator"
                else (
                    f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} status is '{cqs.get('qualification_status')}'"
                    if pr == "unqualified_calculator"
                    else "; ".join(v.get("reason", str(v)) for v in (cqs.get("envelope_violations") or []))
                )
            ),
        })
    if cqs.get("deprecated") and not cqs.get("withdrawn"):
        statuses.append("deprecated")
        root_causes.append({
            "kind": "version_deprecated",
            "severity": "info",
            "calculator_id": cqs["calculator_id"],
            "version": cqs["calculator_version"],
            "reason": f"calculator {cqs['calculator_id']}@{cqs['calculator_version']} is deprecated (existing adoptions remain valid, no suspect flag)",
        })
    out = dict(b_out)
    out["calc_qualification"] = cqs
    out["provisional"] = bool(out.get("provisional") or cqs.get("provisional"))
    out["inline_status"] = statuses[0] if statuses else "none"
    out["inline_statuses"] = statuses
    if cqs.get("stale_on_adoption") and b_out.get("rerun_proposals"):
        out["pending_rerun_proposals"] = b_out.get("rerun_proposals")
    out["root_causes"] = root_causes
    return out


def head_provisional_status(gr, entity_id, field, latest, *, stage=None, operating_case=None):
    """Return (statuses, causes) marking an unaccepted head value provisional."""
    from .governed_reads import active_acceptances_for
    active_accs = active_acceptances_for(gr, entity_id, field, stage=stage, op_case=operating_case)
    if active_accs:
        if latest is None:
            return [], []
        acc_targets = {a.get("target_event_id") for a in active_accs if a.get("target_event_id")}
        max_acc_seq = max((a.get("seq") or 0) for a in active_accs)
        if latest.get("event_id") in acc_targets or (latest.get("seq") or 0) <= max_acc_seq:
            return [], []
    return (
        ["provisional"],
        [{
            "kind": "unaccepted_head",
            "id": f"{entity_id}.{field}",
            "field": field,
            "reason": "head value has not been accepted as governing",
        }],
    )


def _accepted_calc_result(binding_id, gov, runs):
    """Resolve the accepted result snapshot for a calc binding from its governing acceptance."""
    if gov.get("value") is not None:
        return copy.deepcopy(gov["value"])
    target_ev = gov.get("target_event_id")
    gov_seq = gov.get("seq")
    for r in reversed(runs or []):
        if target_ev and r.get("event_id") == target_ev and r.get("result") is not None:
            return copy.deepcopy(r["result"])
    if gov_seq is not None:
        from . import core
        try:
            evs = core.load_events()
        except Exception:
            evs = []
        best = None
        for ev in evs:
            if ev.get("subject") != binding_id:
                continue
            ev_seq = ev.get("seq")
            if ev_seq is not None and ev_seq > gov_seq:
                break
            if ev.get("type") in ("calc.bound", "calc.recomputed", "calc.run_recorded"):
                res = (ev.get("payload") or {}).get("result")
                if res is not None:
                    best = res
            if target_ev and ev.get("event_id") == target_ev:
                res = (ev.get("payload") or {}).get("result")
                if res is not None:
                    return copy.deepcopy(res)
        if best is not None:
            return copy.deepcopy(best)
    return None


def resolve_calc_binding_read(st, binding_id, *, read_mode=None, compact=False):
    """Resolve a calc binding read honoring baseline:<id>, governing, and head read modes."""
    from .core import hydrate_binding
    from .calcs_dag import binding_state
    from .governed_reads import (
        _get_baseline_state,
        active_acceptances_for,
        ensure_gr_state,
        is_governed_reads_active,
        parse_read_mode,
    )

    gr_active = is_governed_reads_active(st)
    rm_raw = str(read_mode or "").strip()
    if rm_raw.startswith("baseline:"):
        bid = rm_raw[len("baseline:"):].strip()
        bst, bmeta = _get_baseline_state(st, bid)
        if binding_id not in (bst.get("bindings") or {}):
            return absent_from_baseline_record(binding_id, bid, bmeta, compact=compact)
        b = hydrate_binding(bst, binding_id)
        out = attach_calc_binding_envelope(bst, dict(b, state=binding_state(bst, b)))
        if b.get("case_set"):
            from .cases import compute_binding_envelope
            out["envelope"] = compute_binding_envelope(bst, b)
            out["experimental"] = True
        out["read_mode"] = f"baseline:{bid}"
        out["baseline_id"] = bid
        out["governing_source"] = {
            "kind": "baseline",
            "id": bid,
            "event_id": (bmeta or {}).get("event_id"),
            "seq": (bmeta or {}).get("event_seq"),
            "state_hash": (bmeta or {}).get("state_hash"),
        }
        return out

    if binding_id not in (st.get("bindings") or {}):
        return None
    b = hydrate_binding(st, binding_id)
    out = attach_calc_binding_envelope(st, dict(b, state=binding_state(st, b)))
    if b.get("case_set"):
        out["experimental"] = True
    if not gr_active:
        return out

    mode = parse_read_mode(read_mode, st=st)
    out["read_mode"] = mode
    gr = ensure_gr_state(st)
    # Default read_mode on a governed-reads store is 'governing' and always enforces governing semantics.

    if b.get("case_set"):
        from .cases import compute_binding_envelope
        env = compute_binding_envelope(st, b)
        out["envelope"] = env
        out["experimental"] = True
        env_accs = active_acceptances_for(gr, binding_id, "envelope", op_case="@envelope")
        if mode == "governing":
            if not env_accs:
                out["envelope_governing"] = None
                out["envelope_status"] = "candidate-only"
                statuses = list(out.get("inline_statuses") or [])
                if "candidate-only" not in statuses:
                    statuses.append("candidate-only") if statuses else statuses.insert(0, "candidate-only")
                out["inline_status"] = statuses[0]
                out["inline_statuses"] = statuses
            # Filter per-case results to accepted cases only under governing mode
            gov_cases = {}
            pending_cases = {}
            for cid, crec in (b.get("case_results") or {}).items():
                caccs = active_acceptances_for(gr, binding_id, "result", op_case=cid)
                if caccs:
                    gov_cases[cid] = crec
                else:
                    pending_cases[cid] = crec
            if pending_cases:
                out["case_results"] = gov_cases
                out["pending_case_results"] = pending_cases
                out["pending_proposals_count"] = len(pending_cases) + (0 if env_accs else 1)
            return out
        if mode == "head":
            if not env_accs:
                out["provisional"] = True
                statuses = list(out.get("inline_statuses") or [])
                if "provisional" not in statuses:
                    statuses.insert(0, "provisional")
                out["inline_status"] = statuses[0]
                out["inline_statuses"] = statuses
            return out
        return out

    accs = active_acceptances_for(gr, binding_id, "result")
    runs = out.get("runs") or []
    latest_run = runs[-1] if runs else {}
    latest_ev_id = latest_run.get("event_id")

    if mode == "governing":
        if not accs:
            orig_res = copy.deepcopy(out.get("result"))
            out["result"] = None
            statuses = list(out.get("inline_statuses") or [])
            if "candidate-only" not in statuses:
                statuses.append("candidate-only") if statuses else statuses.insert(0, "candidate-only")
            out["inline_status"] = statuses[0]
            out["inline_statuses"] = statuses
            causes = list(out.get("root_causes") or [])
            causes.append({
                "kind": "candidate_only",
                "id": f"{binding_id}.result",
                "field": "result",
                "reason": "no accepted calculation result yet",
            })
            out["root_causes"] = causes
            pending = [{"event_id": latest_ev_id, "value": orig_res, "status": out.get("status")}] if orig_res is not None else []
            out["pending_proposals"] = {"result": pending} if pending else {}
            out["pending_proposals_count"] = len(pending)
            return out
        gov = accs[-1]
        head_res = copy.deepcopy(out.get("result"))
        acc_res = _accepted_calc_result(binding_id, gov, runs)
        if acc_res is not None:
            out["result"] = acc_res
            if head_res is not None and head_res != acc_res:
                pending = [{"event_id": latest_ev_id, "value": head_res, "status": out.get("status")}]
                out["pending_proposals"] = {"result": pending}
                out["pending_proposals_count"] = len(pending)
        out["governing_source"] = {
            "kind": gov.get("kind") or "acceptance",
            "id": gov.get("event_id"),
            "event_id": gov.get("event_id"),
            "seq": gov.get("seq"),
            "actor": gov.get("actor"),
        }
        return out

    if mode == "head":
        acc_targets = {a.get("target_event_id") for a in accs if a.get("target_event_id")}
        is_accepted = bool(accs) and (not latest_ev_id or latest_ev_id in acc_targets)
        if not is_accepted:
            out["provisional"] = True
            statuses = list(out.get("inline_statuses") or [])
            if "provisional" not in statuses:
                statuses.insert(0, "provisional")
            out["inline_status"] = statuses[0]
            out["inline_statuses"] = statuses
            causes = list(out.get("root_causes") or [])
            causes.append({
                "kind": "unaccepted_head",
                "id": f"{binding_id}.result",
                "field": "result",
                "reason": "head calculation result has not been accepted as governing",
            })
            out["root_causes"] = causes
        return out

    return out
