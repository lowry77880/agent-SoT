"""First-class field-level provenance, canonical item schema & opt-in manifest guards (v1.4–v1.5).

Canonical entity `field_provenance` map keyed by field name:
  {
    "design_pressure_barg": {
      "kind": "sourced" | "assumed" | "conflicted" | "derived",
      "sources": [{"document": "K24", "page": "12", "table": "Table 3", "ref": "Sec 4.2"}],
      "competing": [{"value": 182, "source": "K29 p.14"}],
      "rationale": "...",
      "decision_ref": "decision.wr17_maop_resolution"
    }
  }

Legacy string forms in `sources[]` and `competing[]` (and `doc` key alias) are normalized
on read and write with explicit warnings.

Opt-in manifest.json guards:
  - "require_field_provenance": true | "strict" | "on_write"
      - true / "strict": enforces on writes AND reports any store-wide gaps as validate errors.
      - "on_write": enforces on new/changed fields during writes; validate reports legacy gaps as warnings.
  - "provenance_exempt_keys": ["custom_meta_key", ...]
  - "provenance_exempt_kinds": ["custom_meta_kind", ...]
  - "protect_sourced_fields": "require_decision_ref"
      Rejects overwriting or deleting a field whose previous provenance kind is
      "sourced" unless the write carries a non-empty decision_ref.
"""
import copy

from .core import SotError

__all__ = [
    "FIELD_PROVENANCE_KINDS",
    "DEFAULT_PROVENANCE_EXEMPT_KEYS",
    "DEFAULT_PROVENANCE_EXEMPT_KINDS",
    "CANONICAL_FIELD_PROVENANCE_SCHEMA",
    "FieldProvenanceError",
    "require_provenance_mode",
    "normalize_field_provenance",
    "validate_field_provenance_entry",
    "merge_field_provenance",
    "check_field_provenance_events",
    "validate_store_field_provenance",
    "compact_provenance_tags",
]

FIELD_PROVENANCE_KINDS = ("sourced", "assumed", "conflicted", "derived")
VALUE_ORIGINS = ("specified", "designed", "calculated", "measured", "assumed", "inferred")

DEFAULT_PROVENANCE_EXEMPT_KINDS = frozenset({
    "project", "requirement", "decision", "conflict", "issue", "document", "change_request",
})

DEFAULT_PROVENANCE_EXEMPT_KEYS = frozenset({
    "id", "name", "title", "description", "summary", "notes", "note", "status",
    "domain", "wr_id", "from_station", "to_station", "severity", "category",
    "tags", "location", "station", "section", "equipment_tag", "line_number",
    "fluid", "phase", "owner", "role", "type", "kind", "label", "unit", "units",
    "basis", "scope", "references", "source_docs", "open_questions",
    "assumptions", "conflicts", "resolution", "resolved_by",
})

CANONICAL_FIELD_PROVENANCE_SCHEMA = {
    "type": "object",
    "description": (
        "Optional per-field provenance map keyed by field name. "
        "sources[] items use {document, page?, table?, ref?}; competing[] items use {value, source}."
    ),
    "additionalProperties": {
        "type": ["object", "null"],
        "required": ["kind"],
        "properties": {
            "kind": {
                "enum": list(FIELD_PROVENANCE_KINDS),
                "description": "Provenance category (sourced|assumed|conflicted|derived). For calculated values use kind='derived', origin='calculated'.",
            },
            "origin": {
                "enum": list(VALUE_ORIGINS),
                "description": "Engineering value origin (specified|designed|calculated|measured|assumed|inferred).",
            },
            "specifier": {"type": "string"},
            "approver": {"type": "string"},
            "sources": {
                "type": "array",
                "description": "Canonical source citations: {document, page?, table?, ref?}. Legacy strings are normalized with a warning.",
                "items": {
                    "oneOf": [
                        {"type": "object", "required": ["document"], "properties": {
                            "document": {"type": "string", "minLength": 1}, "revision": {"type": "string"},
                            "clause": {"type": "string"}, "page": {"type": ["string", "integer"]},
                            "table": {"type": "string"}, "ref": {"type": "string"},
                        }},
                        {"type": "string", "minLength": 1},
                    ]
                },
            },
            "competing": {
                "type": "array",
                "description": "Competing values for conflicted fields: {value, source}. Legacy strings are normalized with a warning.",
                "items": {
                    "oneOf": [
                        {"type": "object", "required": ["value", "source"], "properties": {"value": {}, "source": {"type": ["string", "object"]}}},
                        {"type": "string", "minLength": 1},
                    ]
                },
            },
            "basis": {
                "type": "object",
                "description": "Optional calc-to-specified handoff link: {binding, output, value_at_time, run_event_id?}.",
                "required": ["binding", "output"],
                "properties": {
                    "binding": {"type": "string", "minLength": 1},
                    "output": {"type": "string", "minLength": 1},
                    "value_at_time": {},
                    "run_event_id": {"type": "string"},
                },
            },
            "rationale": {"type": "string"}, "decision_ref": {"type": "string"}, "caveats": {"type": "array"},
        },
    },
}

_ENTITY_EVENT_TYPES = (
    "project.defined",
    "entity.created",
    "entity.revised",
    "requirement.defined",
    "decision.recorded",
)


class FieldProvenanceError(SotError):
    """Raised when a write violates field-level provenance rules or manifest guards."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations or [])
        summary = "; ".join(v.get("message", str(v)) for v in self.violations[:3])
        super().__init__(f"field provenance violation on {subject}: {summary}")


def _strict_eq(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def require_provenance_mode(mdoc):
    """Return normalized require_field_provenance mode: None | 'on_write' | 'strict'."""
    if not isinstance(mdoc, dict):
        return None
    raw = mdoc.get("require_field_provenance")
    if raw is True or raw == "strict":
        return "strict"
    if raw == "on_write":
        return "on_write"
    return None


def _exempt_sets(mdoc):
    extra_keys = set(mdoc.get("provenance_exempt_keys") or []) if isinstance(mdoc, dict) else set()
    extra_kinds = set(mdoc.get("provenance_exempt_kinds") or []) if isinstance(mdoc, dict) else set()
    return (DEFAULT_PROVENANCE_EXEMPT_KEYS | extra_keys), (DEFAULT_PROVENANCE_EXEMPT_KINDS | extra_kinds)


def _normalize_source_item(field, idx, item):
    """Normalize one sources[] item to canonical {document, page?, table?, ref?}."""
    if isinstance(item, str):
        s = item.strip()
        if not s:
            return item, [f"field_provenance.{field}.sources[{idx}]: empty source string"], []
        return (
            {"document": s},
            [],
            [f"field_provenance.{field}.sources[{idx}]: legacy string normalized to {{'document': {s!r}}}; use canonical {{document, page?, table?, ref?}}"],
        )
    if isinstance(item, dict):
        out = copy.deepcopy(item)
        warns = []
        if "document" not in out and isinstance(out.get("doc"), str) and out["doc"].strip():
            out["document"] = out.pop("doc")
            warns.append(f"field_provenance.{field}.sources[{idx}]: legacy key 'doc' normalized to 'document'")
        doc = out.get("document")
        if not isinstance(doc, str) or not doc.strip():
            return out, [f"field_provenance.{field}.sources[{idx}]: missing non-empty 'document'"], warns
        return out, [], warns
    return item, [f"field_provenance.{field}.sources[{idx}]: must be {{document, page?, table?, ref?}} object"], []


def _normalize_competing_item(field, idx, item):
    """Normalize one competing[] item to canonical {value, source}."""
    if isinstance(item, str):
        s = item.strip()
        if not s:
            return item, [f"field_provenance.{field}.competing[{idx}]: empty competing string"], []
        return (
            {"value": s, "source": "unspecified"},
            [],
            [f"field_provenance.{field}.competing[{idx}]: legacy string normalized to {{'value': {s!r}, 'source': 'unspecified'}}; use canonical {{value, source}}"],
        )
    if isinstance(item, dict):
        out = copy.deepcopy(item)
        warns = []
        if "source" not in out:
            for alt in ("doc", "document", "ref", "sources"):
                if alt in out and out[alt] is not None:
                    out["source"] = out.pop(alt)
                    warns.append(f"field_provenance.{field}.competing[{idx}]: legacy key '{alt}' normalized to 'source'")
                    break
        errs = []
        if "value" not in out:
            errs.append(f"field_provenance.{field}.competing[{idx}]: missing required 'value'")
        if "source" not in out or out["source"] in (None, ""):
            errs.append(f"field_provenance.{field}.competing[{idx}]: missing required 'source'")
        return out, errs, warns
    return item, [f"field_provenance.{field}.competing[{idx}]: must be {{value, source}} object"], []


def is_provenance_conflicted(entry): return isinstance(entry, dict) and (entry.get("kind") == "conflicted" or (bool(entry.get("competing")) and entry.get("basis") != "decided" and not entry.get("decision_ref")))
def normalize_field_provenance(fp):
    """Normalize a field_provenance dict into canonical form. Returns (normalized_fp, errors, warnings)."""
    if not isinstance(fp, dict):
        return {}, ["field_provenance must be an object"], []
    out, errors, warnings = {}, [], []
    for fk, fv in fp.items():
        if fv is None:
            out[fk] = None
            continue
        if not isinstance(fv, dict):
            errors.append(f"field_provenance.{fk}: entry must be an object")
            continue
        entry = copy.deepcopy(fv)
        from .claims import BASIS_ENUM, ClaimError, basis_to_legacy_kind, map_legacy_basis
        raw_basis = entry.get("basis")
        if isinstance(raw_basis, str):
            b_norm = raw_basis.strip().lower()
            if b_norm not in BASIS_ENUM:
                errors.append(f"field_provenance.{fk}.basis: must be one of {list(BASIS_ENUM)}, got {raw_basis!r}")
            else:
                entry["basis"] = b_norm
                if "kind" not in entry or entry["kind"] is None:
                    entry["kind"] = "conflicted" if (entry.get("competing") and b_norm != "decided" and not entry.get("decision_ref")) else basis_to_legacy_kind(b_norm)
        kind = entry.get("kind")
        if kind not in FIELD_PROVENANCE_KINDS:
            hint = ' (hint: use kind="derived", origin="calculated")' if kind == "calculated" else (f' (hint: {kind!r} belongs in origin, not kind; use kind="sourced" or "derived" with origin={kind!r})' if kind in VALUE_ORIGINS else "")
            errors.append(f"field_provenance.{fk}.kind: must be one of {list(FIELD_PROVENANCE_KINDS)}, got {kind!r}{hint}")
        if "sources" in entry and entry["sources"] is not None:
            if not isinstance(entry["sources"], list):
                errors.append(f"field_provenance.{fk}.sources: must be a list")
            else:
                norm_sources = []
                for idx, item in enumerate(entry["sources"]):
                    ni, errs, ws = _normalize_source_item(fk, idx, item)
                    norm_sources.append(ni)
                    errors.extend(errs)
                    warnings.extend(ws)
                entry["sources"] = norm_sources
        if "competing" in entry and entry["competing"] is not None:
            if not isinstance(entry["competing"], list):
                errors.append(f"field_provenance.{fk}.competing: must be a list")
            else:
                norm_comp = []
                for idx, item in enumerate(entry["competing"]):
                    ni, errs, ws = _normalize_competing_item(fk, idx, item)
                    norm_comp.append(ni)
                    errors.extend(errs)
                    warnings.extend(ws)
                entry["competing"] = norm_comp
        if "rationale" in entry and entry["rationale"] is not None and not isinstance(entry["rationale"], str):
            errors.append(f"field_provenance.{fk}.rationale: must be a string")
        if "decision_ref" in entry and entry["decision_ref"] is not None and not isinstance(entry["decision_ref"], str):
            errors.append(f"field_provenance.{fk}.decision_ref: must be a string")
        if "origin" in entry and entry["origin"] is not None:
            if entry["origin"] not in VALUE_ORIGINS:
                errors.append(f"field_provenance.{fk}.origin: must be one of {list(VALUE_ORIGINS)}, got {entry['origin']!r}")
            elif entry["origin"] == "specified" and not entry.get("sources"):
                warnings.append(f"field_provenance.{fk}: origin='specified' should include at least one source document")
        if "specifier" in entry and entry["specifier"] is not None and not isinstance(entry["specifier"], str):
            errors.append(f"field_provenance.{fk}.specifier: must be a string")
        if "caveats" in entry and entry["caveats"] is not None:
            from .caveats import normalize_caveats_list; _nc, _ce, _cw = normalize_caveats_list(fk, entry["caveats"]); entry["caveats"] = _nc; errors.extend(_ce); warnings.extend(_cw)
        if "approver" in entry and entry["approver"] is not None and not isinstance(entry["approver"], str):
            errors.append(f"field_provenance.{fk}.approver: must be a string")
        if "basis" in entry and entry["basis"] is not None and not isinstance(entry["basis"], str):
            bobj = entry["basis"]
            if not isinstance(bobj, dict):
                errors.append(f"field_provenance.{fk}.basis: must be a basis enum string or calc-basis object")
            else:
                if not isinstance(bobj.get("binding"), str) or not bobj["binding"].strip():
                    errors.append(f"field_provenance.{fk}.basis.binding: must be a non-empty string")
                if not isinstance(bobj.get("output"), str) or not bobj["output"].strip():
                    errors.append(f"field_provenance.{fk}.basis.output: must be a non-empty string")
        elif not isinstance(entry.get("basis"), str) and kind in FIELD_PROVENANCE_KINDS:
            try:
                _, dep_ws = map_legacy_basis(entry)
                for dw in dep_ws:
                    warnings.append(f"[info:legacy-provenance] field_provenance.{fk}: {dw}")
            except ClaimError:
                pass
        out[fk] = entry
    return out, errors, warnings


def validate_field_provenance_entry(field, entry):
    """Validate shape of one field_provenance entry. Returns list of error strings."""
    _, errs, _ = normalize_field_provenance({field: entry})
    return errs


def merge_field_provenance(base_fp, patch_fp, deleted_data_keys=None):
    """Merge patch field_provenance onto base_fp (None deletes an entry)."""
    out = copy.deepcopy(base_fp) if isinstance(base_fp, dict) else {}
    if deleted_data_keys:
        for dk in deleted_data_keys:
            if not (isinstance(patch_fp, dict) and dk in patch_fp):
                out.pop(dk, None)
    if isinstance(patch_fp, dict):
        for k, v in patch_fp.items():
            if v is None:
                out.pop(k, None)
            else:
                out[k] = copy.deepcopy(v)
    return out


def _extract_decision_ref(entry, payload):
    if isinstance(entry, dict) and isinstance(entry.get("decision_ref"), str) and entry["decision_ref"].strip():
        return entry["decision_ref"].strip()
    if isinstance(payload, dict) and isinstance(payload.get("decision_ref"), str) and payload["decision_ref"].strip():
        return payload["decision_ref"].strip()
    return None


def _has_decision_ref(entry, payload):
    return _extract_decision_ref(entry, payload) is not None


def _decision_ref_exists(dref, known_entities, known_event_ids):
    if not dref:
        return False
    return (dref in known_entities) or (dref in known_event_ids)


def _provenance_is_refreshed(prev_entry, patch_fp, field_key):
    """Return True if patch_fp explicitly provides refreshed provenance for a changed field.

    Carried-forward approver/specifier without a new source, rationale, decision_ref, or basis
    does not count as fresh provenance.
    """
    if not isinstance(patch_fp, dict) or field_key not in patch_fp:
        return False
    new_entry = patch_fp.get(field_key)
    if not isinstance(new_entry, dict):
        return False
    if not isinstance(prev_entry, dict):
        return True
    # Compare substantive provenance fields (sources, rationale, decision_ref, basis, kind, origin, competing)
    substantive = ("kind", "origin", "sources", "rationale", "decision_ref", "basis", "competing")
    changed_substantive = any(new_entry.get(k) != prev_entry.get(k) for k in substantive)
    if not changed_substantive:
        return False
    # Reject silently carrying forward previous approver/specifier unless explicitly backed by new source/rationale/decision_ref
    has_new_basis = any(
        new_entry.get(k) != prev_entry.get(k) and new_entry.get(k)
        for k in ("sources", "rationale", "decision_ref", "basis")
    )
    if (
        (prev_entry.get("approver") and new_entry.get("approver") == prev_entry.get("approver"))
        or (prev_entry.get("specifier") and new_entry.get("specifier") == prev_entry.get("specifier"))
    ) and not has_new_basis:
        return False
    return True


def check_field_provenance_events(base_st, sealed_events, mdoc):
    """Check structural validity and opt-in manifest provenance guards on a batch of events.

    Returns a list of violation dicts:
      {"subject": ..., "field": ..., "guard": ..., "message": ...}
    """
    if not sealed_events:
        return []
    req_mode = require_provenance_mode(mdoc)
    exempt_keys, exempt_kinds = _exempt_sets(mdoc)
    protect_sourced = (
        isinstance(mdoc, dict) and mdoc.get("protect_sourced_fields") == "require_decision_ref"
    )

    cur_data, cur_fp, cur_kind = {}, {}, {}
    for eid, e in (base_st.get("entities") or {}).items():
        cur_data[eid] = copy.deepcopy(e.get("data") or {})
        cur_fp[eid] = copy.deepcopy(e.get("field_provenance") or {})
        cur_kind[eid] = e.get("kind")
    known_entities = set(cur_kind.keys())
    known_event_ids = {
        ev.get("event_id") for ev in (base_st.get("events") or []) if isinstance(ev, dict) and ev.get("event_id")
    }
    for e in (base_st.get("entities") or {}).values():
        for h in (e.get("history") or []):
            known_event_ids.add(h)

    violations = []
    for ev in sealed_events:
        if ev.get("event_id"):
            known_event_ids.add(ev["event_id"])
        t = ev.get("type")
        if t not in _ENTITY_EVENT_TYPES:
            continue
        sid = ev.get("subject")
        p = ev.get("payload") or {}
        ekind = cur_kind.get(sid) if t == "entity.revised" else (
            p.get("kind") or {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
        )
        patch_fp = p.get("field_provenance")
        if patch_fp is not None:
            if not isinstance(patch_fp, dict):
                violations.append({
                    "subject": sid, "field": None, "guard": "schema",
                    "message": f"{sid}: field_provenance must be a JSON object",
                })
                patch_fp = {}
            else:
                patch_fp, norm_errs, _ = normalize_field_provenance(patch_fp)
                for err in norm_errs:
                    violations.append({"subject": sid, "field": None, "guard": "schema", "message": f"{sid}: {err}"})

        pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
        prev_data = cur_data.get(sid, {}) if t == "entity.revised" else {}
        prev_fp = cur_fp.get(sid, {}) if t == "entity.revised" else {}
        deleted_keys = [k for k, v in pdata.items() if v is None] if t == "entity.revised" else []
        next_fp = merge_field_provenance(prev_fp, patch_fp, deleted_data_keys=deleted_keys)

        next_data = copy.deepcopy(prev_data)
        for k, v in pdata.items():
            if v is None:
                next_data.pop(k, None)
            else:
                next_data[k] = copy.deepcopy(v)

        if protect_sourced and t == "entity.revised":
            checked_sourced = set(pdata.keys()) | (set(patch_fp.keys()) if isinstance(patch_fp, dict) else set())
            for k in sorted(checked_sourced):
                if k.startswith("_"):
                    continue
                old_entry = prev_fp.get(k)
                if not (isinstance(old_entry, dict) and old_entry.get("kind") == "sourced"):
                    continue
                had_old = k in prev_data
                old_val = prev_data.get(k)
                new_val = pdata.get(k) if k in pdata else old_val
                val_changed = k in pdata and (
                    (new_val is None and had_old)
                    or (new_val is not None and (not had_old or not _strict_eq(new_val, old_val)))
                )
                new_entry = next_fp.get(k)
                prov_downgraded = (
                    not isinstance(new_entry, dict)
                    or new_entry.get("kind") != "sourced"
                )
                from .candidate_ops import is_candidate_only_field_update
                if val_changed and not prov_downgraded and is_candidate_only_field_update(old_val, new_val):
                    val_changed = False
                if val_changed or prov_downgraded:
                    dref = _extract_decision_ref(new_entry, p)
                    if not dref:
                        reason_kind = "overwrite" if val_changed else "downgrade provenance of"
                        violations.append({
                            "subject": sid,
                            "field": k,
                            "guard": "protect_sourced_fields",
                            "message": (
                                f"{sid}.{k}: cannot {reason_kind} sourced field without a non-empty "
                                f"decision_ref (protect_sourced_fields=require_decision_ref)"
                            ),
                        })
                    elif not _decision_ref_exists(dref, known_entities, known_event_ids):
                        violations.append({
                            "subject": sid,
                            "field": k,
                            "guard": "protect_sourced_fields",
                            "message": (
                                f"{sid}.{k}: decision_ref '{dref}' does not reference an existing entity or event "
                                f"(protect_sourced_fields=require_decision_ref)"
                            ),
                        })

        if req_mode and ekind not in exempt_kinds:
            for k, new_val in sorted(pdata.items()):
                if k.startswith("_") or k in exempt_keys or new_val is None:
                    continue
                is_new_or_changed = (
                    t != "entity.revised"
                    or k not in prev_data
                    or not _strict_eq(new_val, prev_data.get(k))
                )
                if not is_new_or_changed:
                    continue
                entry = next_fp.get(k)
                from .candidate_ops import embedded_candidate_provenance_status
                cand_handled, cand_err = embedded_candidate_provenance_status(prev_data.get(k) if t == "entity.revised" else None, new_val)
                if cand_handled:
                    if cand_err is None: continue
                    if not (isinstance(patch_fp, dict) and isinstance(patch_fp.get(k), dict) and patch_fp[k].get("kind") in FIELD_PROVENANCE_KINDS):
                        violations.append({"subject": sid, "field": k, "guard": "require_field_provenance", "message": f"{sid}.{k}: {cand_err} (require_field_provenance={req_mode})"})
                    continue
                if not isinstance(entry, dict) or entry.get("kind") not in FIELD_PROVENANCE_KINDS:
                    violations.append({"subject": sid, "field": k, "guard": "require_field_provenance", "message": f"{sid}.{k}: missing field_provenance entry for new/changed field (require_field_provenance={req_mode})"})
                elif entry.get("kind") == "assumed" and not (
                    isinstance(entry.get("rationale"), str) and entry["rationale"].strip()
                ):
                    violations.append({
                        "subject": sid,
                        "field": k,
                        "guard": "require_field_provenance",
                        "message": (
                            f"{sid}.{k}: field_provenance with kind='assumed' requires a non-empty rationale"
                        ),
                    })
                elif (
                    req_mode == "strict"
                    and t == "entity.revised"
                    and k in prev_data
                    and not _strict_eq(new_val, prev_data.get(k))
                    and isinstance(prev_fp.get(k), dict)
                    and not _provenance_is_refreshed(prev_fp.get(k), patch_fp, k)
                ):
                    violations.append({
                        "subject": sid,
                        "field": k,
                        "guard": "fresh_provenance",
                        "message": (
                            f"{sid}.{k}: field value changed without refreshing field_provenance "
                            f"(provide a new source, rationale, or decision_ref; approver/specifier are not carried forward)"
                        ),
                    })

        cur_data[sid] = next_data
        cur_fp[sid] = next_fp
        cur_kind[sid] = ekind
        known_entities.add(sid)

    return violations


def validate_store_field_provenance(st, mdoc):
    """Validate field_provenance across all entities in materialized state.

    Returns (errors, warnings).
    In require_field_provenance == 'on_write' mode, legacy missing-provenance gaps are
    reported as warnings (not errors). In true/'strict' mode, they are errors.
    """
    errors, warnings = [], []
    req_mode = require_provenance_mode(mdoc)
    exempt_keys, exempt_kinds = _exempt_sets(mdoc)
    protect_sourced = (
        isinstance(mdoc, dict) and mdoc.get("protect_sourced_fields") == "require_decision_ref"
    )

    for eid, e in sorted((st.get("entities") or {}).items()):
        fp = e.get("field_provenance")
        if fp is not None:
            if not isinstance(fp, dict):
                errors.append(f"{eid}: field_provenance must be an object")
                fp = {}
            else:
                _, norm_errs, norm_warns = normalize_field_provenance(fp)
                for err in norm_errs:
                    errors.append(f"{eid}: {err}")
                for w in norm_warns:
                    warnings.append(f"[info:legacy-provenance] {eid}: {w[25:]}" if w.startswith("[info:legacy-provenance] ") else f"{eid}: {w}")
        else:
            fp = {}

        if req_mode and e.get("kind") not in exempt_kinds:
            edata = e.get("data") if isinstance(e.get("data"), dict) else {}
            cutoff_seq = mdoc.get("provenance_cutoff_seq") if isinstance(mdoc, dict) else None
            is_legacy_ent = False
            if req_mode == "on_write":
                if isinstance(cutoff_seq, int):
                    hist = e.get("history") or []
                    last_ev_id = hist[-1] if hist else None
                    ev_seq = None
                    if last_ev_id:
                        for ev_item in (st.get("events") or []):
                            if ev_item.get("event_id") == last_ev_id:
                                ev_seq = ev_item.get("seq")
                                break
                    is_legacy_ent = (ev_seq is not None and ev_seq <= cutoff_seq)
                else:
                    is_legacy_ent = True
            target_bucket = warnings if req_mode == "on_write" else errors
            prefix = "[info:legacy-provenance] " if is_legacy_ent else ""
            for k in sorted(edata.keys()):
                if k.startswith("_") or k in exempt_keys or edata[k] is None:
                    continue
                entry = fp.get(k)
                if not isinstance(entry, dict) or entry.get("kind") not in FIELD_PROVENANCE_KINDS:
                    from .candidate_ops import embedded_candidate_provenance_status
                    ch, ce = embedded_candidate_provenance_status(None, edata[k])
                    if ch and ce is None: continue
                    target_bucket.append(f"{prefix}{eid}.{k}: missing field_provenance entry (require_field_provenance={req_mode})")
                elif entry.get("kind") == "assumed" and not (
                    isinstance(entry.get("rationale"), str) and entry["rationale"].strip()
                ):
                    target_bucket.append(
                        f"{prefix}{eid}.{k}: field_provenance kind='assumed' requires a non-empty rationale"
                    )

        versions = e.get("versions") or {}
        vnums = sorted((int(k) for k in versions.keys() if str(k).isdigit()))
        if len(vnums) >= 2 and e.get("kind") not in exempt_kinds:
            prev_v_last = versions[str(vnums[-2])]
            cur_v_last = versions[str(vnums[-1])]
            prev_fp_l = prev_v_last.get("field_provenance") or {}
            cur_fp_l = cur_v_last.get("field_provenance") or {}
            prev_d_l = prev_v_last.get("data") or {}
            cur_d_l = cur_v_last.get("data") or {}
            for k in sorted(cur_d_l.keys()):
                if k.startswith("_") or k in exempt_keys or cur_d_l[k] is None:
                    continue
                from .candidate_ops import is_candidate_only_field_update
                if k in prev_d_l and not _strict_eq(cur_d_l[k], prev_d_l[k]) and not is_candidate_only_field_update(prev_d_l[k], cur_d_l[k]):
                    old_e = prev_fp_l.get(k)
                    cur_e = cur_fp_l.get(k)
                    if isinstance(old_e, dict) and cur_e == old_e:
                        msg = (
                            f"{eid}@{vnums[-1]}.{k}: value changed without refreshing field_provenance "
                            f"(retained provenance is suspect)"
                        )
                        if req_mode == "strict":
                            errors.append(msg)
                        else:
                            warnings.append(msg)

        if protect_sourced:
            known_ents_val = set((st.get("entities") or {}).keys())
            known_ev_val = {
                ev.get("event_id") for ev in (st.get("events") or []) if isinstance(ev, dict) and ev.get("event_id")
            }
            for ent_v in (st.get("entities") or {}).values():
                for h in (ent_v.get("history") or []):
                    known_ev_val.add(h)
            for idx in range(1, len(vnums)):
                prev_v = versions[str(vnums[idx - 1])]
                cur_v = versions[str(vnums[idx])]
                prev_fp = prev_v.get("field_provenance") or {}
                cur_fp_v = cur_v.get("field_provenance") or {}
                prev_d = prev_v.get("data") or {}
                cur_d = cur_v.get("data") or {}
                for k, old_entry in sorted(prev_fp.items()):
                    if k.startswith("_"):
                        continue
                    if not (isinstance(old_entry, dict) and old_entry.get("kind") == "sourced"):
                        continue
                    from .candidate_ops import is_candidate_only_field_update
                    val_ch = k in prev_d and (k not in cur_d or (not _strict_eq(cur_d.get(k), prev_d.get(k)) and not is_candidate_only_field_update(prev_d.get(k), cur_d.get(k))))
                    new_entry = cur_fp_v.get(k)
                    prov_dg = (not isinstance(new_entry, dict)) or new_entry.get("kind") != "sourced"
                    if val_ch or prov_dg:
                        dref = _extract_decision_ref(new_entry, None)
                        if not dref:
                            errors.append(
                                f"{eid}@{vnums[idx]}.{k}: sourced field modified without decision_ref "
                                f"(protect_sourced_fields=require_decision_ref)"
                            )
                        elif not _decision_ref_exists(dref, known_ents_val, known_ev_val):
                            errors.append(
                                f"{eid}@{vnums[idx]}.{k}: decision_ref '{dref}' does not exist "
                                f"(protect_sourced_fields=require_decision_ref)"
                            )

    return errors, warnings


def compact_provenance_tags(entity):
    """Return compact {field: '[kind]'} map for an entity.

    Reads native entity['field_provenance'] first, with backward-compatible fallback
    to legacy data._provenance (used in v1.3 stores such as White Rose Cycle 1).
    """
    if not isinstance(entity, dict):
        return {}
    fp = entity.get("field_provenance")
    if not isinstance(fp, dict) or not fp:
        edata = entity.get("data")
        if isinstance(edata, dict) and isinstance(edata.get("_provenance"), dict):
            fp = edata["_provenance"]
        else:
            return {}
    tags = {}
    for k in sorted(fp.keys()):
        v = fp[k]
        if isinstance(v, dict):
            kind = v.get("kind") or v.get("status")
            if isinstance(kind, str) and kind:
                tags[k] = f"[{kind}]"
        elif isinstance(v, str) and v:
            tags[k] = f"[{v}]"
    return tags
