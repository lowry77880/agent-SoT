"""Inline footnotes, caveats, and conditional qualifiers on field provenance (FR-03).

Canonical caveat item shape inside field_provenance[field]["caveats"] (or context_values entries):
  {
    "text": "Design pressure applies only to offshore section downstream of Barmston",
    "source_ref": "K02 Table 4.12 Note 1",
    "footnote_id": "Note 1",
    "modifies_basis": true,
    "applies_to": "offshore_pipeline"
  }

Plain strings in caveats[] are normalized to {"text": "<str>"}.
Every entity read automatically surfaces inline caveats without requiring a separate lookup.
"""
import copy

__all__ = [
    "CAVEAT_KEYS",
    "normalize_caveat_item",
    "normalize_caveats_list",
    "extract_entity_caveats",
]

CAVEAT_KEYS = frozenset({"text", "source_ref", "footnote_id", "modifies_basis", "applies_to"})


def normalize_caveat_item(field, idx, item):
    """Normalize one caveat item. Returns (normalized_dict, errors, warnings)."""
    if isinstance(item, str):
        s = item.strip()
        if not s:
            return item, [f"field_provenance.{field}.caveats[{idx}]: empty caveat string"], []
        return {"text": s}, [], []
    if isinstance(item, dict):
        out = copy.deepcopy(item)
        errs = []
        text = out.get("text")
        if not isinstance(text, str) or not text.strip():
            errs.append(f"field_provenance.{field}.caveats[{idx}]: missing non-empty 'text'")
        for k in ("source_ref", "footnote_id", "applies_to"):
            if k in out and out[k] is not None and not isinstance(out[k], str):
                errs.append(f"field_provenance.{field}.caveats[{idx}].{k}: must be a string")
        if "modifies_basis" in out and out["modifies_basis"] is not None and not isinstance(out["modifies_basis"], bool):
            errs.append(f"field_provenance.{field}.caveats[{idx}].modifies_basis: must be a boolean")
        return out, errs, []
    return item, [f"field_provenance.{field}.caveats[{idx}]: must be a string or caveat object {{text, ...}}"], []


def normalize_caveats_list(field, raw_caveats):
    """Normalize a list of caveats on a field provenance entry."""
    if raw_caveats is None:
        return None, [], []
    if not isinstance(raw_caveats, list):
        return raw_caveats, [f"field_provenance.{field}.caveats: must be a list"], []
    norm = []
    errors = []
    warnings = []
    for idx, item in enumerate(raw_caveats):
        ni, errs, ws = normalize_caveat_item(field, idx, item)
        norm.append(ni)
        errors.extend(errs)
        warnings.extend(ws)
    return norm, errors, warnings


def extract_entity_caveats(entity_body):
    """Collect all inline caveats from an entity's field_provenance and context-qualified values.

    Returns a dict {field_name: [caveat_dict, ...]} (empty dict if none).
    """
    if not isinstance(entity_body, dict):
        return {}
    out = {}
    fp = entity_body.get("field_provenance")
    if isinstance(fp, dict):
        for fk, fv in fp.items():
            if isinstance(fv, dict) and isinstance(fv.get("caveats"), list) and fv["caveats"]:
                items = []
                for idx, c in enumerate(fv["caveats"]):
                    ni, errs, _ = normalize_caveat_item(fk, idx, c)
                    items.append(ni if not errs else c)
                if items:
                    out[fk] = items
    data = entity_body.get("data")
    if isinstance(data, dict):
        for fk, fv in data.items():
            if isinstance(fv, dict) and isinstance(fv.get("$context_values"), list):
                ctx_caveats = []
                for slot in fv["$context_values"]:
                    if isinstance(slot, dict) and isinstance(slot.get("caveats"), list):
                        for idx, c in enumerate(slot["caveats"]):
                            ni, errs, _ = normalize_caveat_item(fk, idx, c)
                            item = dict(ni if isinstance(ni, dict) else {"text": str(c)})
                            if isinstance(slot.get("context"), dict) and "context" not in item:
                                item["context"] = slot["context"]
                            ctx_caveats.append(item)
                if ctx_caveats:
                    out.setdefault(fk, []).extend(ctx_caveats)
    return out
