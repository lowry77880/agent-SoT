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
