"""Inline status_flags, coverage_warnings[], and read enrichment (FR-13, FR-18, QA-03, QA-05).

Every point read on an entity attaches:
  - status_flags: sorted list of active canonical flags from:
      ("stale", "conflicted", "held", "candidate-only", "superseded")
  - field_status_flags: optional {field: [flag, ...]} when specific fields carry flags
  - coverage_warnings: list of structured warnings for unparsed artifact pages,
      candidate-only values, $absent fields, open holds, or active conflicts
  - field_caveats: inline footnotes/caveats from field_provenance and $context_values (when present)
  - context_fields_summary: summary of $context_values fields (when present)
  - resolved_from_alias: alias/typo resolution metadata (when resolved via alias/typo)
"""
from .caveats import extract_entity_caveats
from .context_values import (
    apply_context_filter_to_data,
    entity_context_summaries,
    parse_context_filter,
)
from .coverage import find_related_coverage_warnings, summarize_page_coverage
from .provenance import is_provenance_conflicted

__all__ = [
    "CANONICAL_STATUS_FLAGS",
    "compute_entity_status_flags",
    "compute_entity_coverage_warnings",
    "enrich_entity_read",
]

CANONICAL_STATUS_FLAGS = ("stale", "conflicted", "held", "candidate-only", "superseded")


def _safe_suspect_items(st):
    try:
        from .governance import compute_suspect_items
        return compute_suspect_items(st) or []
    except Exception:
        return []


def _has_open_hold(st, entity_id, entity_body):
    """Detect whether an entity is held via status, data.holds/data.hold, open hold issues, or hold entities."""
    status = str(entity_body.get("status") or "").strip().lower()
    if status == "held":
        return True
    data = entity_body.get("data") if isinstance(entity_body, dict) else {}
    if isinstance(data, dict):
        if data.get("held") is True:
            return True
        h = data.get("hold")
        if isinstance(h, dict) and str(h.get("state") or "open").lower() not in ("cleared", "closed", "resolved"):
            return True
        if isinstance(h, str) and h.strip():
            return True
        holds = data.get("holds")
        if isinstance(holds, list):
            for item in holds:
                if isinstance(item, str) and item.strip():
                    return True
                if isinstance(item, dict) and str(item.get("state") or "open").lower() not in ("cleared", "closed", "resolved"):
                    return True
    for iss in (st.get("issues") or []):
        if iss.get("state", "open") != "open":
            continue
        if entity_id in (iss.get("affects") or []):
            cat = str(iss.get("category") or iss.get("kind") or "").lower()
            summ = str(iss.get("summary") or "").lower()
            if cat == "hold" or "hold" in (iss.get("tags") or []) or summ.startswith("hold:") or "[hold]" in summ:
                return True
    # Check first-class hold_item entities via gov_rules.blocking_hold_items (FR-25 blocks[])
    from .gov_rules import blocking_hold_items
    if blocking_hold_items(st, entity_id):
        return True
    # Forward-compatible check for hold_item / hold entities from governance branch
    for other_id, other in (st.get("entities") or {}).items():
        if other_id == entity_id or not isinstance(other, dict):
            continue
        okind = str(other.get("kind") or "").lower()
        if okind not in ("hold", "hold_item"):
            continue
        odata = other.get("data") if isinstance(other.get("data"), dict) else {}
        hstate = str(odata.get("hold_state") or odata.get("state") or other.get("status") or "open").lower()
        if hstate in ("cleared", "closed", "resolved", "released"):
            continue
        affects = odata.get("affects") or odata.get("subjects") or []
        if isinstance(affects, str):
            affects = [affects]
        if entity_id in affects or odata.get("subject") == entity_id or odata.get("target") == entity_id:
            return True
    return False


def _is_superseded(st, entity_id, entity_body):
    """Detect whether an entity has been superseded."""
    status = str(entity_body.get("status") or "").strip().lower()
    if status == "superseded":
        return True
    data = entity_body.get("data") if isinstance(entity_body, dict) else {}
    if isinstance(data, dict):
        if data.get("superseded_by"):
            return True
        if str(data.get("req_status") or "").strip().lower() == "superseded":
            return True
    for other_id, other in (st.get("entities") or {}).items():
        if other_id == entity_id or not isinstance(other, dict):
            continue
        odata = other.get("data") if isinstance(other.get("data"), dict) else {}
        sup = odata.get("supersedes")
        if sup == entity_id or (isinstance(sup, list) and entity_id in sup):
            return True
    return False


def compute_entity_status_flags(st, entity_id, entity_body, suspect_items=None):
    """Compute (status_flags, field_status_flags) for an entity.

    status_flags is a sorted list containing any active flags from:
      stale, conflicted, held, candidate-only, superseded.
    """
    flags = set()
    field_flags = {}

    def _add_ff(fk, fl):
        if fk:
            field_flags.setdefault(fk, set()).add(fl)

    # 1. Stale (suspect propagation items or stale calc bindings referencing this entity)
    sus = suspect_items if suspect_items is not None else _safe_suspect_items(st)
    for item in sus:
        if item.get("subject") == entity_id:
            flags.add("stale")
            if item.get("field"):
                _add_ff(item["field"], "stale")
    from .calcs_dag import binding_state
    for b in (st.get("bindings") or {}).values():
        if b.get("retired"):
            continue
        b_inputs = b.get("inputs") or {}
        refs_ent = any(
            isinstance(v, str) and (v == entity_id or v.startswith(entity_id + "."))
            for v in (b_inputs.values() if isinstance(b_inputs, dict) else [])
        ) or b.get("subject") == entity_id
        if refs_ent:
            try:
                if binding_state(st, b) == "stale":
                    flags.add("stale")
            except Exception:
                pass

    # 2. Conflicted (field_provenance kind=='conflicted', open conflict issues, or competing candidates)
    fp = entity_body.get("field_provenance") if isinstance(entity_body, dict) else {}
    if isinstance(fp, dict):
        for fk, fv in fp.items():
            if is_provenance_conflicted(fv):
                flags.add("conflicted")
                _add_ff(fk, "conflicted")
    for iss in (st.get("issues") or []):
        if iss.get("state", "open") != "open":
            continue
        if entity_id in (iss.get("affects") or []):
            cat = str(iss.get("category") or iss.get("kind") or "").lower()
            summ = str(iss.get("summary") or "").lower()
            if cat == "conflict" or "conflict" in summ or "discrepancy" in summ:
                flags.add("conflicted")

    # 3. Candidate-only & competing candidates
    data = entity_body.get("data") if isinstance(entity_body, dict) else {}
    candidate_only_fields = []
    governing_fields = []
    if isinstance(data, dict):
        for fk, fv in data.items():
            if fk.startswith("_"):
                continue
            if isinstance(fv, dict) and "$candidates" in fv:
                cands = fv.get("$candidates") or []
                active_cands = [c for c in cands if isinstance(c, dict) and c.get("status", "unconfirmed") == "unconfirmed"]
                has_gov = "value" in fv or "governing" in fv
                if not has_gov and active_cands:
                    candidate_only_fields.append(fk)
                    _add_ff(fk, "candidate-only")
                elif has_gov:
                    governing_fields.append(fk)
                # Multiple distinct unconfirmed candidate values on same field -> conflicted
                distinct_vals = {repr(c.get("value")) for c in active_cands if "value" in c}
                if len(distinct_vals) > 1:
                    flags.add("conflicted")
                    _add_ff(fk, "conflicted")
            else:
                governing_fields.append(fk)
    if candidate_only_fields and not governing_fields:
        flags.add("candidate-only")
    elif candidate_only_fields:
        flags.add("candidate-only")

    # 4. Held
    if _has_open_hold(st, entity_id, entity_body):
        flags.add("held")

    # 5. Superseded
    if _is_superseded(st, entity_id, entity_body):
        flags.add("superseded")

    ordered = [f for f in CANONICAL_STATUS_FLAGS if f in flags]
    ff_out = {fk: [f for f in CANONICAL_STATUS_FLAGS if f in fset] for fk, fset in sorted(field_flags.items())}
    return ordered, ff_out


def compute_entity_coverage_warnings(st, entity_id, entity_body, status_flags=None, field_status_flags=None):
    """Compute coverage_warnings[] for an entity read (QA-05, FR-18)."""
    warnings = list(find_related_coverage_warnings(st, entity_id, entity_body))
    data = entity_body.get("data") if isinstance(entity_body, dict) else {}

    # Check $absent fields (explicitly unextracted / unknown)
    absent_fields = []
    if isinstance(data, dict):
        for fk, fv in sorted(data.items()):
            if isinstance(fv, dict) and "$absent" in fv:
                reason = fv.get("$absent")
                if reason not in ("not_applicable", "n/a"):
                    absent_fields.append({"field": fk, "reason": reason})
    if absent_fields:
        warnings.append({
            "code": "absent_fields_present",
            "entity_id": entity_id,
            "fields": absent_fields,
            "message": f"{entity_id} has {len(absent_fields)} unextracted/absent field(s): "
                       + ", ".join(x["field"] for x in absent_fields),
        })

    # Candidate-only fields warning
    cand_fields = [fk for fk, fls in (field_status_flags or {}).items() if "candidate-only" in fls]
    if cand_fields:
        warnings.append({
            "code": "candidate_only_fields",
            "entity_id": entity_id,
            "fields": cand_fields,
            "message": f"{entity_id} has {len(cand_fields)} provisional candidate-only field(s) not yet confirmed as governing: "
                       + ", ".join(cand_fields),
        })

    if status_flags and "held" in status_flags:
        from .gov_rules import blocking_hold_items
        bholds = [hid for hid, _ in blocking_hold_items(st, entity_id)]
        w = {
            "code": "entity_held",
            "entity_id": entity_id,
            "message": f"{entity_id} has an active HOLD; values may be subject to change pending hold clearance.",
        }
        if bholds:
            w["hold_ids"] = bholds
        warnings.append(w)

    if status_flags and "conflicted" in status_flags:
        warnings.append({
            "code": "active_conflict",
            "entity_id": entity_id,
            "message": f"{entity_id} has an active unresolved conflict.",
        })

    return warnings


def enrich_entity_read(st, entity_id, entity_body, resolved_from_alias=None, context_filter=None, suspect_items=None):
    """Return an enriched copy of entity_body with inline status_flags, coverage_warnings, caveats, context, and alias info."""
    body = dict(entity_body)
    sflags, fflags = compute_entity_status_flags(st, entity_id, body, suspect_items=suspect_items)
    body["status_flags"] = sflags
    if fflags:
        body["field_status_flags"] = fflags
    body["coverage_warnings"] = compute_entity_coverage_warnings(
        st, entity_id, body, status_flags=sflags, field_status_flags=fflags
    )

    # Inline caveats (FR-03)
    caveats = extract_entity_caveats(body)
    if caveats:
        body["field_caveats"] = caveats

    # Page coverage summary if this entity is a document/artifact with page_coverage (FR-18)
    data = body.get("data")
    if isinstance(data, dict) and isinstance(data.get("page_coverage"), list):
        body["page_coverage_summary"] = summarize_page_coverage(data["page_coverage"])

    # Context-qualified values (FR-02)
    ctx_sum = entity_context_summaries(data)
    if ctx_sum:
        body["context_fields_summary"] = ctx_sum
        if context_filter:
            filt = parse_context_filter(context_filter)
            body["context_filter"] = filt
            body["data"] = apply_context_filter_to_data(data, filt)

    # Alias resolution metadata (FR-05)
    if resolved_from_alias:
        body["resolved_from_alias"] = resolved_from_alias

    return body
