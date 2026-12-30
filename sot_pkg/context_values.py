"""Context-qualified engineering values on a single entity field (FR-02).

Allows a single parameter on one entity to hold distinct values for different
operating modes, design cases, lifecycle periods, ambient conditions, or physical
boundaries without creating separate entities:

  {
    "$context_values": [
      {
        "context": {"mode": "normal", "case": "initial_maop", "period": "Year 1"},
        "value": {"v": 182, "unit": "barg", "verbatim": "182 barg"},
        "caveats": [{"text": "Initial operating basis prior to uprating"}],
        "provenance": {"kind": "sourced", "sources": [{"document": "K02", "table": "4.12"}]}
      },
      {
        "context": {"mode": "upset", "case": "uprated_mip", "period": "post-Year 10"},
        "value": {"v": 250.5, "unit": "barg", "verbatim": "250.5 barg"}
      }
    ]
  }

Unfiltered reads return ALL applicable qualified slots with their qualifiers.
Filtered reads (--context mode=normal,period=Year 1) return only matching slots.
"""
import copy
import json

from .core import SotError
from .quantities import is_quantity, looks_like_quantity, validate_quantity
from .caveats import normalize_caveats_list

__all__ = [
    "STANDARD_QUALIFIER_KEYS",
    "ContextValueError",
    "is_context_envelope",
    "normalize_context_dict",
    "context_key",
    "parse_context_filter",
    "validate_context_envelope",
    "filter_context_values",
    "merge_context_value",
    "entity_context_summaries",
    "apply_context_filter_to_data",
]

STANDARD_QUALIFIER_KEYS = ("mode", "case", "period", "ambient", "boundary")


class ContextValueError(SotError):
    """Raised on malformed context-qualified value envelopes or qualifiers."""


def is_context_envelope(val):
    """Return True iff val is a context-qualified value envelope {'$context_values': [...]}."""
    return (
        isinstance(val, dict)
        and isinstance(val.get("$context_values"), list)
        and "v" not in val
        and "stages" not in val
    )


def normalize_context_dict(ctx):
    """Normalize a context qualifier dict to sorted {str: str}."""
    if not isinstance(ctx, dict) or not ctx:
        raise ContextValueError("context qualifier must be a non-empty object (e.g. {'mode': 'normal', 'case': 'initial'})")
    out = {}
    for k, v in sorted(ctx.items()):
        ks = str(k).strip()
        vs = str(v).strip()
        if not ks or not vs:
            raise ContextValueError(f"context qualifier key/value must be non-empty strings, got {k!r}={v!r}")
        out[ks] = vs
    return out


def context_key(ctx):
    """Deterministic canonical string key for a context qualifier dict."""
    norm = normalize_context_dict(ctx)
    return json.dumps(norm, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def parse_context_filter(raw):
    """Parse 'mode=normal,period=Year 1' or JSON object string into a qualifier dict."""
    if raw is None:
        return None
    if isinstance(raw, dict):
        return normalize_context_dict(raw)
    s = str(raw).strip()
    if not s:
        return None
    if s.startswith("{"):
        try:
            parsed = json.loads(s)
        except json.JSONDecodeError as ex:
            raise ContextValueError(f"invalid --context JSON: {ex}") from ex
        return normalize_context_dict(parsed)
    out = {}
    for part in s.split(","):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ContextValueError(f"invalid --context item {part!r}; expected key=value")
        k, v = part.split("=", 1)
        out[k.strip()] = v.strip()
    return normalize_context_dict(out)


def validate_context_envelope(val, field="", unit_table=None):
    """Validate a $context_values envelope; return list of error strings."""
    pfx = f"{field}: " if field else ""
    if not is_context_envelope(val):
        return [f"{pfx}expected {{'$context_values': [...]}}"]
    slots = val["$context_values"]
    if not slots:
        return [f"{pfx}$context_values must contain at least one qualified slot"]
    errs = []
    seen = set()
    for idx, slot in enumerate(slots):
        spfx = f"{pfx}$context_values[{idx}]: "
        if not isinstance(slot, dict):
            errs.append(f"{spfx}slot must be an object {{context, value, ...}}")
            continue
        try:
            ck = context_key(slot.get("context"))
            if ck in seen:
                errs.append(f"{spfx}duplicate context qualifier {slot.get('context')}")
            seen.add(ck)
        except ContextValueError as ex:
            errs.append(f"{spfx}{ex}")
        if "value" not in slot:
            errs.append(f"{spfx}missing required 'value'")
        else:
            sv = slot["value"]
            if looks_like_quantity(sv):
                errs.extend(validate_quantity(sv, unit_table=unit_table, field_path=f"{spfx}value"))
        if "caveats" in slot and slot["caveats"] is not None:
            _, c_errs, _ = normalize_caveats_list(f"{field}[{idx}]", slot["caveats"])
            errs.extend(c_errs)
    return errs


def _context_matches(slot_ctx, filt):
    if not filt:
        return True
    if not isinstance(slot_ctx, dict):
        return False
    for k, v in filt.items():
        if k not in slot_ctx:
            return False
        if str(slot_ctx[k]).strip().lower() != str(v).strip().lower():
            return False
    return True


def filter_context_values(env, filt=None):
    """Return matching slots from a $context_values envelope (all slots when filt is None)."""
    if not is_context_envelope(env):
        return []
    slots = env["$context_values"]
    if not filt:
        return copy.deepcopy(slots)
    return [copy.deepcopy(s) for s in slots if _context_matches(s.get("context"), filt)]


def merge_context_value(existing, context, value, provenance=None, caveats=None):
    """Upsert one context-qualified slot into an existing field value (or fresh envelope)."""
    norm_ctx = normalize_context_dict(context)
    ck = context_key(norm_ctx)
    if is_context_envelope(existing):
        slots = copy.deepcopy(existing["$context_values"])
    elif existing is None:
        slots = []
    else:
        slots = [{"context": {"case": "default"}, "value": copy.deepcopy(existing)}]
    new_slot = {"context": norm_ctx, "value": copy.deepcopy(value)}
    if provenance is not None:
        new_slot["provenance"] = copy.deepcopy(provenance)
    if caveats:
        norm_c, errs, _ = normalize_caveats_list("context_value", caveats)
        if errs:
            raise ContextValueError("; ".join(errs))
        new_slot["caveats"] = norm_c
    replaced = False
    for i, s in enumerate(slots):
        try:
            if context_key(s.get("context")) == ck:
                slots[i] = new_slot
                replaced = True
                break
        except ContextValueError:
            continue
    if not replaced:
        slots.append(new_slot)
    return {"$context_values": slots}


def entity_context_summaries(data):
    """Return compact summary of context-qualified fields on an entity."""
    if not isinstance(data, dict):
        return {}
    out = {}
    for fk, fv in data.items():
        if is_context_envelope(fv):
            out[fk] = {
                "slot_count": len(fv["$context_values"]),
                "contexts": [s.get("context") for s in fv["$context_values"] if isinstance(s, dict)],
            }
    return out


def apply_context_filter_to_data(data, filt):
    """Return a copy of data with $context_values fields filtered by filt."""
    if not isinstance(data, dict) or not filt:
        return data
    out = {}
    for fk, fv in data.items():
        if is_context_envelope(fv):
            matched = filter_context_values(fv, filt)
            out[fk] = {"$context_values": matched, "matched_count": len(matched)}
        else:
            out[fk] = fv
    return out
