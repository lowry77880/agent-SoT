"""Phase 5 Slice 1: Standard requirement.defined spatial limit resolution with store unit conversion (INV-21)."""
import math

from .core import resolve_requirement
from .predicates import requirement_constraints_with_cases, requirement_targets
from .quantities import build_unit_table, convert_quantity
from .spatial_math import to_metres

ENDPOINT_TOL_FIELDS = frozenset({
    "endpoint_tolerance", "endpoint_tolerance_m", "route_endpoint_tolerance", "tolerance_m", "tolerance",
})
CLASH_GAP_FIELDS = frozenset({
    "min_clash_gap", "min_clash_gap_m", "clash_gap", "clash_gap_m",
})
CLEARANCE_GAP_FIELDS = frozenset({
    "min_clearance_gap", "min_clearance_gap_m", "clearance_gap", "clearance_margin", "clearance_margin_m",
})
SLOPE_FIELDS = frozenset({
    "min_slope", "slope", "line_slope", "pipe_slope", "minimum_slope",
})
GENERIC_GAP_FIELDS = frozenset({"min_gap_m", "min_gap"})

SPATIAL_CHECK_CONSTRAINT_FIELDS = (
    ENDPOINT_TOL_FIELDS | CLASH_GAP_FIELDS | CLEARANCE_GAP_FIELDS | SLOPE_FIELDS
)


def qty_to_metres(val, unit=None, unit_table=None):
    """Convert a length quantity (number, {value, unit}, or (val, unit)) to metres via sot_pkg.quantities."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, dict) and "value" in val:
        u = val.get("unit") or unit
        v = val.get("value")
        return qty_to_metres(v, unit=u, unit_table=unit_table)
    if not isinstance(val, (int, float)) or not math.isfinite(float(val)):
        return None
    v = float(val)
    if not unit or str(unit).strip().lower() in ("m", "meter", "meters", "metre", "metres"):
        return v
    try:
        conv = convert_quantity({"value": v, "unit": str(unit).strip()}, "m", unit_table=unit_table)
        return float(conv["value"])
    except Exception:
        try:
            return to_metres(v, str(unit).strip(), "spatial_limit")
        except Exception:
            return None


def slope_to_ratio(val, unit=None):
    """Convert a slope limit (ratio, %, percent, mm/m, m/m, in/ft) to a dimensionless ratio (drop/horiz)."""
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, dict) and "value" in val:
        return slope_to_ratio(val.get("value"), unit=val.get("unit") or unit)
    if not isinstance(val, (int, float)) or not math.isfinite(float(val)):
        return None
    v = float(val)
    u = str(unit or "").strip().lower()
    if u in ("%", "pct", "percent", "percentage"):
        return v / 100.0
    if u in ("mm/m", "mm_per_m"):
        return v / 1000.0
    if u in ("cm/m",):
        return v / 100.0
    if u in ("in/ft", "in_per_ft"):
        return v / 12.0
    if u in ("", "m/m", "ratio", "1", "dimensionless", "unitless"):
        return v
    return v


def _classify_field(fname, cat=""):
    f = str(fname or "").strip().lower()
    if f in ENDPOINT_TOL_FIELDS:
        return "endpoint_tolerance_m"
    if f in CLASH_GAP_FIELDS:
        return "min_clash_gap_m"
    if f in CLEARANCE_GAP_FIELDS:
        return "min_clearance_gap_m"
    if f in SLOPE_FIELDS:
        return "min_slope"
    if f in GENERIC_GAP_FIELDS:
        if cat == "clash":
            return "min_clash_gap_m"
        if cat == "clearance":
            return "min_clearance_gap_m"
        if cat == "spatial":
            return "both_gaps"
    return None


def _extract_req_limit_entries(ent, unit_table):
    """Extract list of (limit_key, float_value) from a requirement entity's constraints[], parameters, and legacy keys."""
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    cat = str(d.get("spatial_check") or d.get("category") or "").strip().lower()
    out = []

    # 1. Standard constraints[] (with optional unit on constraint or {value, unit} quantity)
    for c, _case in requirement_constraints_with_cases(d):
        if not isinstance(c, dict):
            continue
        lk = _classify_field(c.get("field"), cat)
        if not lk:
            continue
        val = c.get("value")
        u = c.get("unit")
        if lk == "min_slope":
            num = slope_to_ratio(val, unit=u)
        else:
            num = qty_to_metres(val, unit=u, unit_table=unit_table)
        if num is not None and num >= 0.0:
            if lk == "both_gaps":
                out.append(("min_clash_gap_m", num))
                out.append(("min_clearance_gap_m", num))
            else:
                out.append((lk, num))

    # 2. Standard parameters dict (scalar, {value, unit}, or layered requirement via resolve_requirement)
    params = d.get("parameters") if isinstance(d.get("parameters"), dict) else {}
    resolved = None
    for pname, pdef in params.items():
        lk = _classify_field(pname, cat)
        if not lk:
            continue
        u = pdef.get("unit") if isinstance(pdef, dict) else None
        raw_val = None
        if isinstance(pdef, dict):
            if "value" in pdef:
                raw_val = pdef
            else:
                if resolved is None:
                    resolved = resolve_requirement(ent)
                eff = (resolved.get("parameters") or {}).get(pname, {}).get("effective")
                if isinstance(eff, dict) and eff.get("value") is not None:
                    raw_val = eff["value"]
        else:
            raw_val = pdef
        if raw_val is None:
            continue
        num = slope_to_ratio(raw_val, unit=u) if lk == "min_slope" else qty_to_metres(raw_val, unit=u, unit_table=unit_table)
        if num is not None and num >= 0.0:
            if lk == "both_gaps":
                out.append(("min_clash_gap_m", num))
                out.append(("min_clearance_gap_m", num))
            else:
                out.append((lk, num))

    # 3. Backwards-compatible legacy top-level keys when spatial_check/category is explicitly declared
    if cat in ("route_connection", "clash", "clearance", "slope", "spatial"):
        if d.get("tolerance_m") is not None and cat in ("route_connection", "spatial"):
            v = qty_to_metres(d["tolerance_m"], unit_table=unit_table)
            if v is not None and v >= 0.0:
                out.append(("endpoint_tolerance_m", v))
        if d.get("min_gap_m") is not None:
            v = qty_to_metres(d["min_gap_m"], unit_table=unit_table)
            if v is not None and v >= 0.0:
                if cat in ("clash", "spatial"):
                    out.append(("min_clash_gap_m", v))
                if cat in ("clearance", "spatial"):
                    out.append(("min_clearance_gap_m", v))
        if d.get("min_slope") is not None and cat in ("slope", "spatial"):
            v = slope_to_ratio(d["min_slope"])
            if v is not None and v >= 0.0:
                out.append(("min_slope", v))

    return out


def requirement_has_spatial_limits(ent, unit_table=None):
    """Return True iff this requirement entity defines any spatial check limit."""
    if not isinstance(ent, dict) or ent.get("kind") != "requirement":
        return False
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    if d.get("deleted") or d.get("status") in ("superseded", "deleted"):
        return False
    return bool(_extract_req_limit_entries(ent, unit_table))


def _req_scope(d, ents, eid):
    """Return ('global', set()) if requirement is store-wide, else ('targeted', {entity_ids...})."""
    raw = d.get("applies_to")
    raw_t = d.get("target") or d.get("targets")
    if not raw and not raw_t:
        return "global", set()
    # Check wildcard / kind-level targeting
    items = []
    for src in (raw, raw_t):
        if isinstance(src, str) and src.strip():
            items.append(src.strip())
        elif isinstance(src, list):
            items.extend(str(x).strip() for x in src if str(x or "").strip())
    if any(x in ("*", "all", "store", "project") for x in items):
        return "global", set()
    tids = set(requirement_targets(d, entities=ents, self_id=eid))
    # Also include raw strings that might reference entity IDs directly
    for x in items:
        if x in ents:
            tids.add(x)
    # If all items were kind names (e.g. "pipe_route", "process_line") and no specific entity IDs were named
    if items and all(x not in ents for x in items):
        return "global", tids
    return ("targeted", tids) if tids else ("global", set())


def resolve_spatial_limits(st, entity_id=None, line_id=None, entity_ids=()):
    """Read spatial tolerances/limits from active versioned requirements (constraints[] & parameters) with unit conversion.

    Targeted requirements (matching entity_id, line_id, or entity_ids) override store-wide requirements.
    Returns limits dict including 'sources' and 'requirement_ids' (list of contributing requirement IDs).
    """
    ents = st.get("entities") or {}
    unit_table = build_unit_table(st)
    match_ids = {x for x in (entity_id, line_id, *(entity_ids or ())) if isinstance(x, str) and x}
    limits = {
        "endpoint_tolerance_m": 0.01,
        "min_clash_gap_m": 0.0,
        "min_clearance_gap_m": 0.0,
        "min_slope": None,
        "sources": {
            "endpoint_tolerance_m": "default_template",
            "min_clash_gap_m": "default_template",
            "min_clearance_gap_m": "default_template",
            "min_slope": "default_template",
        },
        "requirement_ids": [],
    }
    req_ids = set()
    global_entries = []
    targeted_entries = []
    for eid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "requirement":
            continue
        d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if d.get("deleted") or d.get("status") in ("superseded", "deleted"):
            continue
        entries = _extract_req_limit_entries(ent, unit_table)
        if not entries:
            continue
        scope, tids = _req_scope(d, ents, eid)
        if scope == "global":
            global_entries.append((eid, entries))
        elif match_ids and (tids & match_ids):
            targeted_entries.append((eid, entries))

    for eid, entries in global_entries + targeted_entries:
        for lk, val in entries:
            limits[lk] = val
            limits["sources"][lk] = f"requirement:{eid}"
            req_ids.add(eid)
    limits["requirement_ids"] = sorted(req_ids)
    return limits
