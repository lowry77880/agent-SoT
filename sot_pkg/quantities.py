"""Typed engineering quantities, governed unit table, affine/delta math, tolerances & uncertainty (v2.0-alpha).

Zero external dependencies (Python 3.10+ stdlib only).

Quantity value shape (stored as written in events.jsonl for source fidelity):
  {
    "v": 235,                          # required JSON int/float (never bool or str)
    "unit": "barg",                    # required unit name/alias in built-in + governed unit table
    "tol": {"abs": 5},                 # optional engineering tolerance (abs | rel | plus/minus | min/max)
    "unc": {"u_std": 0.55, "k": 2, "type": "B"},  # optional measurement uncertainty (S1, distinct from tol)
    "case": "max",                     # optional operating case tag
    "atm_ref": {"v": 1.01325, "unit": "bara"}     # optional per-value atmospheric ref for gauge<->abs pressure
  }

Dual storage design decision:
  Events persist only the quantity as written (source fidelity, compact append-only log).
  Normalized SI values are computed deterministically on read/validate/materialize against the
  store's governed unit table (built-in defaults + unit.defined events) and atm_ref.
"""
import json
import math
import os
import re

from . import core
from .core import SotError

__all__ = [
    "QuantityError",
    "UnknownUnitError",
    "DimensionMismatchError",
    "UnitConversionError",
    "BUILTIN_UNITS",
    "QUANTITY_KEYS",
    "build_unit_table",
    "resolve_unit",
    "units_for_dimension",
    "looks_like_quantity",
    "is_quantity",
    "parse_number",
    "parse_quantity",
    "validate_quantity",
    "validate_unit_definition",
    "extract_atm_ref_pa",
    "to_si",
    "to_si_for_mul_div",
    "convert_quantity",
    "q_add",
    "q_sub",
    "quantity_band_si",
    "eval_quantity_predicate",
    "format_quantity",
    "normalized_entity_quantities",
    "load_field_schemas",
    "validate_entity_quantities",
    "prepare_calc_inputs",
    "tag_calc_outputs",
]

QUANTITY_KEYS = frozenset({"v", "unit", "tol", "unc", "case", "atm_ref"})
_TOL_KEYS = frozenset({"abs", "rel", "plus", "minus", "min", "max"})
_UNC_KEYS = frozenset({"u_std", "abs", "expanded", "k", "type"})
_UNC_TYPES = frozenset({"A", "B", "combined"})
_UNIT_KINDS = frozenset({"linear", "absolute", "delta"})
_PRESSURE_REFS = frozenset({"gauge", "absolute"})


class QuantityError(SotError):
    """Base error for typed quantity parsing, validation, or arithmetic."""


class UnknownUnitError(QuantityError):
    """Raised when a unit name is not in the built-in or governed store unit table."""


class DimensionMismatchError(QuantityError):
    """Raised when a quantity has the wrong physical dimension or kind (absolute vs delta)."""


class UnitConversionError(QuantityError):
    """Raised when two units cannot be converted (e.g. barg vs bara without atm_ref)."""


def _u(unit, dimension, si_unit, scale, offset=0.0, kind="linear", ref=None, aliases=()):
    return {
        "unit": unit,
        "dimension": dimension,
        "si_unit": si_unit,
        "scale": float(scale),
        "offset": float(offset),
        "kind": kind,
        "ref": ref,
        "aliases": list(aliases),
    }


_BUILTIN_LIST = [
    # Pressure (SI: Pa)
    _u("Pa", "pressure", "Pa", 1.0),
    _u("kPa", "pressure", "Pa", 1e3),
    _u("MPa", "pressure", "Pa", 1e6),
    _u("bar", "pressure", "Pa", 1e5),
    _u("psi", "pressure", "Pa", 6894.757293168),
    _u("atm", "pressure", "Pa", 101325.0),
    # Absolute pressure
    _u("Paa", "pressure", "Pa", 1.0, kind="absolute", ref="absolute"),
    _u("kPaa", "pressure", "Pa", 1e3, kind="absolute", ref="absolute"),
    _u("MPaa", "pressure", "Pa", 1e6, kind="absolute", ref="absolute"),
    _u("bara", "pressure", "Pa", 1e5, kind="absolute", ref="absolute"),
    _u("psia", "pressure", "Pa", 6894.757293168, kind="absolute", ref="absolute"),
    # Gauge pressure
    _u("Pag", "pressure", "Pa", 1.0, kind="absolute", ref="gauge"),
    _u("kPag", "pressure", "Pa", 1e3, kind="absolute", ref="gauge"),
    _u("MPag", "pressure", "Pa", 1e6, kind="absolute", ref="gauge"),
    _u("barg", "pressure", "Pa", 1e5, kind="absolute", ref="gauge"),
    _u("psig", "pressure", "Pa", 6894.757293168, kind="absolute", ref="gauge"),
    # Delta pressure (pressure drop)
    _u("dPa", "pressure", "Pa", 1.0, kind="delta", aliases=("delta_Pa",)),
    _u("dkPa", "pressure", "Pa", 1e3, kind="delta", aliases=("delta_kPa",)),
    _u("dbar", "pressure", "Pa", 1e5, kind="delta", aliases=("delta_bar",)),
    _u("dpsi", "pressure", "Pa", 6894.757293168, kind="delta", aliases=("delta_psi",)),
    # Length (SI: m)
    _u("m", "length", "m", 1.0),
    _u("mm", "length", "m", 1e-3),
    _u("cm", "length", "m", 1e-2),
    _u("km", "length", "m", 1e3),
    _u("in", "length", "m", 0.0254),
    _u("ft", "length", "m", 0.3048),
    _u("yd", "length", "m", 0.9144),
    _u("mi", "length", "m", 1609.344),
    _u("mil", "length", "m", 2.54e-5),
    # Area (SI: m2)
    _u("m2", "area", "m2", 1.0),
    _u("mm2", "area", "m2", 1e-6),
    _u("cm2", "area", "m2", 1e-4),
    _u("ft2", "area", "m2", 0.09290304),
    _u("in2", "area", "m2", 0.00064516),
    # Volume (SI: m3)
    _u("m3", "volume", "m3", 1.0),
    _u("L", "volume", "m3", 1e-3),
    _u("mL", "volume", "m3", 1e-6),
    _u("ft3", "volume", "m3", 0.028316846592),
    _u("gal", "volume", "m3", 0.003785411784),
    _u("bbl", "volume", "m3", 0.158987294928),
    # Temperature — absolute (SI: K)
    _u("K", "temperature", "K", 1.0, offset=0.0, kind="absolute"),
    _u("degC", "temperature", "K", 1.0, offset=273.15, kind="absolute", aliases=("°C", "C")),
    _u("degF", "temperature", "K", 5.0 / 9.0, offset=459.67 * 5.0 / 9.0, kind="absolute", aliases=("°F", "F")),
    _u("degR", "temperature", "K", 5.0 / 9.0, offset=0.0, kind="absolute", aliases=("°R", "R")),
    # Temperature — delta (SI: dK)
    _u("dK", "temperature", "dK", 1.0, offset=0.0, kind="delta", aliases=("delta_K", "ΔK")),
    _u("ddegC", "temperature", "dK", 1.0, offset=0.0, kind="delta", aliases=("delta_degC", "Δ°C", "dC")),
    _u("ddegF", "temperature", "dK", 5.0 / 9.0, offset=0.0, kind="delta", aliases=("delta_degF", "Δ°F", "dF")),
    # Mass (SI: kg)
    _u("kg", "mass", "kg", 1.0),
    _u("g", "mass", "kg", 1e-3),
    _u("mg", "mass", "kg", 1e-6),
    _u("t", "mass", "kg", 1e3, aliases=("tonne",)),
    _u("lb", "mass", "kg", 0.45359237, aliases=("lbm",)),
    # Mass flow (SI: kg/s)
    _u("kg/s", "mass_flow", "kg/s", 1.0),
    _u("kg/h", "mass_flow", "kg/s", 1.0 / 3600.0),
    _u("t/h", "mass_flow", "kg/s", 1000.0 / 3600.0),
    _u("t/d", "mass_flow", "kg/s", 1000.0 / 86400.0),
    _u("Mt/yr", "mass_flow", "kg/s", 1e9 / (365.25 * 86400.0)),
    _u("lb/h", "mass_flow", "kg/s", 0.45359237 / 3600.0),
    _u("lb/s", "mass_flow", "kg/s", 0.45359237),
    # Volumetric flow (SI: m3/s)
    _u("m3/s", "volumetric_flow", "m3/s", 1.0),
    _u("m3/h", "volumetric_flow", "m3/s", 1.0 / 3600.0),
    _u("L/s", "volumetric_flow", "m3/s", 1e-3),
    _u("L/min", "volumetric_flow", "m3/s", 1e-3 / 60.0),
    _u("gpm", "volumetric_flow", "m3/s", 0.003785411784 / 60.0),
    _u("cfm", "volumetric_flow", "m3/s", 0.028316846592 / 60.0),
    # Density (SI: kg/m3)
    _u("kg/m3", "density", "kg/m3", 1.0),
    _u("g/cm3", "density", "kg/m3", 1000.0),
    _u("lb/ft3", "density", "kg/m3", 16.01846337396),
    # Velocity (SI: m/s)
    _u("m/s", "velocity", "m/s", 1.0),
    _u("ft/s", "velocity", "m/s", 0.3048),
    _u("km/h", "velocity", "m/s", 1.0 / 3.6),
    _u("mph", "velocity", "m/s", 0.44704),
    # Energy (SI: J)
    _u("J", "energy", "J", 1.0),
    _u("kJ", "energy", "J", 1e3),
    _u("MJ", "energy", "J", 1e6),
    _u("GJ", "energy", "J", 1e9),
    _u("Wh", "energy", "J", 3600.0),
    _u("kWh", "energy", "J", 3.6e6),
    _u("BTU", "energy", "J", 1055.05585262),
    # Power (SI: W)
    _u("W", "power", "W", 1.0),
    _u("kW", "power", "W", 1e3),
    _u("MW", "power", "W", 1e6),
    _u("BTU/h", "power", "W", 1055.05585262 / 3600.0),
    _u("hp", "power", "W", 745.69987158227),
    # Specific heat (SI: J/(kg*K))
    _u("J/(kg*K)", "specific_heat", "J/(kg*K)", 1.0),
    _u("kJ/(kg*K)", "specific_heat", "J/(kg*K)", 1e3, aliases=("kJ/(kg*dK)",)),
    _u("BTU/(lb*degF)", "specific_heat", "J/(kg*K)", 4186.8),
    # Time (SI: s)
    _u("s", "time", "s", 1.0),
    _u("min", "time", "s", 60.0),
    _u("h", "time", "s", 3600.0),
    _u("d", "time", "s", 86400.0),
    _u("yr", "time", "s", 31557600.0),
    # Force (SI: N)
    _u("N", "force", "N", 1.0),
    _u("kN", "force", "N", 1e3),
    _u("lbf", "force", "N", 4.4482216152605),
    _u("kip", "force", "N", 4448.2216152605),
    # Concentration (SI: fraction)
    _u("fraction", "concentration", "fraction", 1.0),
    _u("%", "concentration", "fraction", 1e-2, aliases=("pct",)),
    _u("ppm", "concentration", "fraction", 1e-6),
    _u("ppb", "concentration", "fraction", 1e-9),
    _u("mol%", "concentration", "fraction", 1e-2),
    _u("wt%", "concentration", "fraction", 1e-2),
    # Electrical
    _u("V", "voltage", "V", 1.0),
    _u("mV", "voltage", "V", 1e-3),
    _u("kV", "voltage", "V", 1e3),
    _u("A", "current", "A", 1.0),
    _u("mA", "current", "A", 1e-3),
    _u("kA", "current", "A", 1e3),
    _u("Hz", "frequency", "Hz", 1.0),
    _u("kHz", "frequency", "Hz", 1e3),
    _u("MHz", "frequency", "Hz", 1e6),
    # Dimensionless
    _u("1", "dimensionless", "1", 1.0, aliases=("ratio",)),
]

BUILTIN_UNITS = {entry["unit"]: entry for entry in _BUILTIN_LIST}


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def build_unit_table(st=None):
    """Return merged unit table (built-in defaults + governed unit.defined entries from state)."""
    table = dict(BUILTIN_UNITS)
    if isinstance(st, dict):
        for uname, udef in (st.get("units") or {}).items():
            if isinstance(udef, dict) and udef.get("unit"):
                table[uname] = udef
    # Build alias lookup map attached via helper
    return table


def resolve_unit(unit_name, unit_table=None):
    """Resolve a canonical unit name or alias to its unit definition dict."""
    if not isinstance(unit_name, str) or not unit_name.strip():
        raise UnknownUnitError("unit must be a non-empty string")
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    name = unit_name.strip()
    if name in tbl:
        return tbl[name]
    for entry in tbl.values():
        if name in (entry.get("aliases") or ()):
            return entry
    raise UnknownUnitError(
        f"unknown unit '{name}'. Use a built-in unit or define it via 'sot.py define-unit {name} --dimension <dim> --scale <factor>'."
    )


def units_for_dimension(dimension, unit_table=None, kind=None):
    """List canonical unit names for a given dimension (and optional kind)."""
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    out = []
    for uname, entry in tbl.items():
        if entry.get("dimension") == dimension:
            if kind is None or entry.get("kind") == kind:
                out.append(uname)
    return out


def looks_like_quantity(obj):
    """True if obj is a dict attempting to represent a quantity ({v, unit, ...})."""
    return isinstance(obj, dict) and "v" in obj and "unit" in obj


def is_quantity(obj):
    """True if obj is a well-shaped quantity dict ({v: num, unit: str, ...})."""
    if not looks_like_quantity(obj):
        return False
    if not _is_num(obj["v"]) or not isinstance(obj["unit"], str) or not obj["unit"].strip():
        return False
    return set(obj.keys()).issubset(QUANTITY_KEYS)


_PLAIN_NUM_RE = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")


def parse_number(raw, locale=None):
    """Parse a number or numeric string with strict locale rules.

    Never guesses on decimal commas or space thousands separators:
      - locale=None: accepts only plain JSON-style numbers (e.g. '10.5', '-46');
        rejects '1,005' or '1 309 900' with an actionable error.
      - locale='comma' (or 'eu'): comma is decimal separator, spaces are thousands separators
        ('1,005' -> 1.005, '1 309 900' -> 1309900.0).
      - locale='dot' (or 'en'): dot is decimal separator, commas/spaces are thousands separators
        ('1,005' -> 1005.0, '1,005.25' -> 1005.25).
    """
    if _is_num(raw):
        return float(raw)
    if not isinstance(raw, str):
        raise QuantityError(f"expected numeric value, got {type(raw).__name__}")
    s = raw.strip()
    if not s:
        raise QuantityError("empty numeric string")
    loc = locale.lower().strip() if isinstance(locale, str) and locale.strip() else None
    if loc is None:
        if "," in s:
            raise QuantityError(
                f"ambiguous numeric string {raw!r}: contains comma (could be decimal comma or thousands separator). "
                "Pass an explicit locale ('comma' or 'dot') or store a JSON number."
            )
        if re.search(r"\d[\s\u00a0\u202f]\d", s):
            raise QuantityError(
                f"ambiguous numeric string {raw!r}: contains space separator. "
                "Pass an explicit locale ('comma' or 'dot') or store a JSON number."
            )
        if not _PLAIN_NUM_RE.match(s):
            raise QuantityError(f"invalid numeric string {raw!r}")
        val = float(s)
    elif loc in ("comma", "eu", "de", "fr"):
        # Remove space thousands separators
        cleaned = re.sub(r"[\s\u00a0\u202f]", "", s)
        if "." in cleaned and "," in cleaned:
            # e.g. 1.234,56 -> remove dot thousands, comma -> dot
            if cleaned.rfind(".") > cleaned.rfind(","):
                raise QuantityError(f"invalid comma-locale numeric string {raw!r}")
            cleaned = cleaned.replace(".", "").replace(",", ".")
        elif "," in cleaned:
            if cleaned.count(",") > 1:
                raise QuantityError(f"invalid comma-locale numeric string {raw!r}: multiple commas")
            cleaned = cleaned.replace(",", ".")
        if not _PLAIN_NUM_RE.match(cleaned):
            raise QuantityError(f"invalid comma-locale numeric string {raw!r}")
        val = float(cleaned)
    elif loc in ("dot", "en", "us", "uk"):
        cleaned = re.sub(r"[\s\u00a0\u202f]", "", s)
        if "," in cleaned:
            # Validate standard 3-digit grouping if comma present
            parts = cleaned.split(".")
            if len(parts) > 2:
                raise QuantityError(f"invalid dot-locale numeric string {raw!r}")
            int_part = parts[0].lstrip("+-")
            groups = int_part.split(",")
            if len(groups) > 1 and not (1 <= len(groups[0]) <= 3 and all(len(g) == 3 and g.isdigit() for g in groups[1:])):
                raise QuantityError(f"invalid dot-locale grouping in {raw!r}")
            cleaned = cleaned.replace(",", "")
        if not _PLAIN_NUM_RE.match(cleaned):
            raise QuantityError(f"invalid dot-locale numeric string {raw!r}")
        val = float(cleaned)
    else:
        raise QuantityError(f"unsupported number locale {locale!r}; expected 'comma' or 'dot'")
    if not math.isfinite(val):
        raise QuantityError(f"non-finite numeric value {raw!r}")
    return val


_QTY_STR_RE = re.compile(r"^\s*([+-]?[\d\s\u00a0\u202f.,eE+-]+?)\s+([A-Za-z°Δ%μ1][^\s]*)\s*$")


def parse_quantity(raw, locale=None, unit_table=None):
    """Parse a quantity string such as '235 barg' or '1,005 barg' (with explicit locale)."""
    if isinstance(raw, dict):
        errs = validate_quantity(raw, unit_table=unit_table)
        if errs:
            raise QuantityError("; ".join(errs))
        return dict(raw)
    if not isinstance(raw, str):
        raise QuantityError(f"cannot parse quantity from {type(raw).__name__}")
    # Support multi-word pressure notation like "1,005 bar g" -> unit "barg"
    s = raw.strip()
    m_bg = re.match(r"^(.+?)\s+(bar|psi|kPa|MPa)\s+([ga])\s*$", s)
    if m_bg:
        num_str, u_str = m_bg.group(1), m_bg.group(2) + m_bg.group(3)
    else:
        m = _QTY_STR_RE.match(s)
        if not m:
            raise QuantityError(f"cannot parse quantity string {raw!r}; expected '<number> <unit>'")
        num_str, u_str = m.group(1), m.group(2)
    val = parse_number(num_str, locale=locale)
    udef = resolve_unit(u_str, unit_table=unit_table)
    return {"v": val, "unit": udef["unit"]}


def validate_unit_definition(payload):
    """Validate a unit.defined event payload. Returns list of error strings."""
    errs = []
    if not isinstance(payload, dict):
        return ["unit.defined payload must be an object"]
    u = payload.get("unit")
    if not isinstance(u, str) or not u.strip():
        errs.append("unit.defined requires non-empty string 'unit'")
    dim = payload.get("dimension")
    if not isinstance(dim, str) or not dim.strip():
        errs.append("unit.defined requires non-empty string 'dimension'")
    scale = payload.get("scale")
    if not _is_num(scale) or scale <= 0:
        errs.append("unit.defined requires positive numeric 'scale'")
    offset = payload.get("offset", 0.0)
    if not _is_num(offset):
        errs.append("unit.defined 'offset' must be numeric")
    kind = payload.get("kind", "linear")
    if kind not in _UNIT_KINDS:
        errs.append(f"unit.defined 'kind' must be one of {sorted(_UNIT_KINDS)}, got {kind!r}")
    ref = payload.get("ref")
    if ref is not None and ref not in _PRESSURE_REFS:
        errs.append(f"unit.defined 'ref' must be one of {sorted(_PRESSURE_REFS)} or null, got {ref!r}")
    aliases = payload.get("aliases", [])
    if not isinstance(aliases, list) or not all(isinstance(a, str) and a.strip() for a in aliases):
        errs.append("unit.defined 'aliases' must be a list of non-empty strings")
    return errs


def validate_quantity(q, unit_table=None, field_spec=None, field_path=""):
    """Validate a quantity dict (and optional schema field_spec). Returns list of error strings."""
    pfx = f"{field_path}: " if field_path else ""
    errs = []
    if not isinstance(q, dict):
        return [f"{pfx}quantity must be an object {{v, unit, ...}}"]
    unknown = set(q.keys()) - QUANTITY_KEYS
    if unknown:
        errs.append(f"{pfx}unknown quantity key(s) {sorted(unknown)}; allowed: {sorted(QUANTITY_KEYS)}")
    v = q.get("v")
    if isinstance(v, str):
        errs.append(
            f"{pfx}quantity 'v' must be a JSON number, got string {v!r} "
            "(parse strings with an explicit number locale before writing)"
        )
    elif not _is_num(v):
        errs.append(f"{pfx}quantity 'v' must be a finite number, got {v!r}")
    u = q.get("unit")
    udef = None
    if not isinstance(u, str) or not u.strip():
        errs.append(f"{pfx}quantity 'unit' must be a non-empty string")
    else:
        try:
            udef = resolve_unit(u, unit_table=unit_table)
        except UnknownUnitError as ex:
            errs.append(f"{pfx}{ex}")
    if "tol" in q and q["tol"] is not None:
        tol = q["tol"]
        if not isinstance(tol, dict) or not tol:
            errs.append(f"{pfx}quantity 'tol' must be a non-empty object")
        else:
            bad_t = set(tol.keys()) - _TOL_KEYS
            if bad_t:
                errs.append(f"{pfx}unknown tol key(s) {sorted(bad_t)}; allowed: {sorted(_TOL_KEYS)}")
            for k in ("abs", "rel", "plus", "minus"):
                if k in tol and (not _is_num(tol[k]) or tol[k] < 0):
                    errs.append(f"{pfx}tol.{k} must be a non-negative number")
            if ("min" in tol) != ("max" in tol):
                errs.append(f"{pfx}tol 'min' and 'max' must be provided together")
            elif "min" in tol:
                if not _is_num(tol["min"]) or not _is_num(tol["max"]):
                    errs.append(f"{pfx}tol.min and tol.max must be numbers")
                elif tol["min"] > tol["max"]:
                    errs.append(f"{pfx}tol.min ({tol['min']}) > tol.max ({tol['max']})")
    if "unc" in q and q["unc"] is not None:
        unc = q["unc"]
        if not isinstance(unc, dict) or not unc:
            errs.append(f"{pfx}quantity 'unc' must be a non-empty object")
        else:
            bad_u = set(unc.keys()) - _UNC_KEYS
            if bad_u:
                errs.append(f"{pfx}unknown unc key(s) {sorted(bad_u)}; allowed: {sorted(_UNC_KEYS)}")
            if not any(k in unc for k in ("u_std", "abs", "expanded")):
                errs.append(f"{pfx}unc requires one of 'u_std', 'abs', or 'expanded'")
            for k in ("u_std", "abs", "expanded"):
                if k in unc and (not _is_num(unc[k]) or unc[k] < 0):
                    errs.append(f"{pfx}unc.{k} must be a non-negative number")
            if "k" in unc and (not _is_num(unc["k"]) or unc["k"] <= 0):
                errs.append(f"{pfx}unc.k (coverage factor) must be a positive number")
            if "type" in unc and unc["type"] not in _UNC_TYPES:
                errs.append(f"{pfx}unc.type must be one of {sorted(_UNC_TYPES)}, got {unc['type']!r}")
    if "case" in q and q["case"] is not None and (not isinstance(q["case"], str) or not q["case"].strip()):
        errs.append(f"{pfx}quantity 'case' must be a non-empty string")
    if "atm_ref" in q and q["atm_ref"] is not None:
        try:
            _parse_atm_ref_pa(q["atm_ref"], unit_table=unit_table)
        except QuantityError as ex:
            errs.append(f"{pfx}invalid atm_ref: {ex}")
    if udef is not None and isinstance(field_spec, dict):
        req_dim = field_spec.get("dimension")
        if req_dim and udef["dimension"] != req_dim:
            examples = ", ".join(units_for_dimension(req_dim, unit_table=unit_table)[:6])
            hint = f"; use a {req_dim} unit such as {examples}" if examples else ""
            errs.append(
                f"{pfx}wrong dimension '{udef['dimension']}' (unit '{u}') for field declared as '{req_dim}'{hint}"
            )
        req_kind = field_spec.get("kind")
        if req_kind and udef["kind"] != req_kind:
            examples = ", ".join(units_for_dimension(udef["dimension"], unit_table=unit_table, kind=req_kind)[:5])
            hint = f" (e.g. {examples})" if examples else ""
            errs.append(
                f"{pfx}wrong quantity kind '{udef['kind']}' (unit '{u}'); field requires '{req_kind}'{hint}"
            )
        req_ref = field_spec.get("ref")
        if req_ref and udef.get("ref") != req_ref:
            errs.append(
                f"{pfx}wrong pressure reference '{udef.get('ref')}' (unit '{u}'); field requires '{req_ref}'"
            )
    return errs


def _parse_atm_ref_pa(atm_ref, unit_table=None):
    """Parse an atmospheric reference (quantity dict or positive number in bara/Pa) into Pa."""
    if atm_ref is None:
        return None
    if isinstance(atm_ref, dict) and "v" in atm_ref and "unit" in atm_ref:
        udef = resolve_unit(atm_ref["unit"], unit_table=unit_table)
        if udef["dimension"] != "pressure" or udef.get("ref") == "gauge":
            raise QuantityError("atm_ref must be an absolute pressure (e.g. {'v': 1.01325, 'unit': 'bara'})")
        val = atm_ref["v"]
        if not _is_num(val) or val <= 0:
            raise QuantityError("atm_ref value must be positive")
        return val * udef["scale"]
    if _is_num(atm_ref) and atm_ref > 0:
        # Heuristic: <= 10 is bara, > 1000 is Pa; prefer explicit quantity dict
        return float(atm_ref) * 1e5 if atm_ref <= 10.0 else float(atm_ref)
    raise QuantityError(f"atm_ref must be a pressure quantity like {{'v': 1.01325, 'unit': 'bara'}}, got {atm_ref!r}")


def extract_atm_ref_pa(q_a=None, q_b=None, atm_ref=None, mdoc=None, unit_table=None):
    """Resolve atmospheric reference in Pa from per-value atm_ref, explicit arg, or manifest."""
    for candidate in (
        q_a.get("atm_ref") if isinstance(q_a, dict) else None,
        q_b.get("atm_ref") if isinstance(q_b, dict) else None,
        atm_ref,
        mdoc.get("atm_ref") if isinstance(mdoc, dict) else None,
    ):
        if candidate is not None:
            return _parse_atm_ref_pa(candidate, unit_table=unit_table)
    return None


def _tol_bounds_native(q):
    """Return (low, high) in q's native unit from q['v'] and optional q['tol']."""
    v = float(q["v"])
    tol = q.get("tol")
    if not isinstance(tol, dict) or not tol:
        return v, v
    if "min" in tol and "max" in tol:
        return float(tol["min"]), float(tol["max"])
    low, high = v, v
    if "abs" in tol:
        d = float(tol["abs"])
        low, high = v - d, v + d
    elif "rel" in tol:
        d = abs(v) * float(tol["rel"])
        low, high = v - d, v + d
    elif "plus" in tol or "minus" in tol:
        low = v - float(tol.get("minus", 0.0))
        high = v + float(tol.get("plus", 0.0))
    return low, high


def _unc_half_native(q):
    """Return expanded uncertainty half-width U in q's native unit (0.0 if absent)."""
    unc = q.get("unc")
    if not isinstance(unc, dict) or not unc:
        return 0.0
    if "expanded" in unc:
        return float(unc["expanded"])
    if "abs" in unc:
        return float(unc["abs"])
    if "u_std" in unc:
        k = float(unc.get("k", 2.0))
        return float(unc["u_std"]) * k
    return 0.0


def to_si(q, unit_table=None, atm_ref=None, mdoc=None, require_absolute_pressure=False):
    """Convert quantity q to canonical SI value. Returns (si_val, si_unit, udef).

    For gauge pressure (barg/psig):
      - If require_absolute_pressure=True (or atm_ref is needed for abs comparison), adds atm_ref_pa
        and raises UnitConversionError if atm_ref is not declared.
      - Otherwise returns gauge Pa with si_unit='Pag' so gauge-only normalization stays explicit.
    """
    udef = resolve_unit(q["unit"], unit_table=unit_table)
    v = float(q["v"])
    if udef["dimension"] == "pressure" and udef.get("ref") == "gauge":
        val_pa = v * udef["scale"]
        if require_absolute_pressure:
            ref_pa = extract_atm_ref_pa(q_a=q, atm_ref=atm_ref, mdoc=mdoc, unit_table=unit_table)
            if ref_pa is None:
                raise UnitConversionError(
                    f"cannot convert gauge pressure '{q['v']} {q['unit']}' to absolute pressure without a declared atm_ref "
                    "(set manifest.json 'atm_ref': {'v': 1.01325, 'unit': 'bara'} or per-value 'atm_ref')"
                )
            return val_pa + ref_pa, "Paa", udef
        return val_pa, "Pag", udef
    if udef["dimension"] == "pressure" and udef.get("ref") == "absolute":
        return v * udef["scale"], "Paa", udef
    si_val = v * udef["scale"] + udef["offset"]
    return si_val, udef["si_unit"], udef


def to_si_for_mul_div(q, unit_table=None, atm_ref=None, mdoc=None):
    """Convert quantity to absolute SI for multiplication/division (e.g. PV=nRT forces degC/degF -> K)."""
    return to_si(q, unit_table=unit_table, atm_ref=atm_ref, mdoc=mdoc, require_absolute_pressure=True)


def _check_pressure_refs(udef_a, udef_b, q_a=None, q_b=None, atm_ref=None, mdoc=None, unit_table=None):
    """Validate pressure reference compatibility. Returns (offset_a_pa, offset_b_pa) to bring both to a common base."""
    ra, rb = udef_a.get("ref"), udef_b.get("ref")
    if ra == rb:
        return 0.0, 0.0
    if ra is None or rb is None:
        raise UnitConversionError(
            f"ambiguous pressure base: cannot compare '{udef_a['unit']}' (ref={ra or 'unspecified'}) "
            f"with '{udef_b['unit']}' (ref={rb or 'unspecified'}). Use explicit gauge ('barg'/'psig') or absolute ('bara'/'psia') units."
        )
    # One is gauge, one is absolute: require atm_ref
    ref_pa = extract_atm_ref_pa(q_a=q_a, q_b=q_b, atm_ref=atm_ref, mdoc=mdoc, unit_table=unit_table)
    if ref_pa is None:
        raise UnitConversionError(
            f"cannot convert between gauge ('{udef_a['unit']}') and absolute ('{udef_b['unit']}') pressure "
            "without a declared atm_ref (set manifest.json 'atm_ref': {'v': 1.01325, 'unit': 'bara'} or per-value 'atm_ref')"
        )
    return (ref_pa if ra == "gauge" else 0.0), (ref_pa if rb == "gauge" else 0.0)


def convert_quantity(q, target_unit, unit_table=None, atm_ref=None, mdoc=None):
    """Convert quantity dict q to target_unit, preserving tol (converted), unc (scaled), and case."""
    src = resolve_unit(q["unit"], unit_table=unit_table)
    dst = resolve_unit(target_unit, unit_table=unit_table)
    if src["dimension"] != dst["dimension"]:
        raise DimensionMismatchError(
            f"cannot convert '{q['unit']}' ({src['dimension']}) to '{target_unit}' ({dst['dimension']})"
        )
    off_src, off_dst = 0.0, 0.0
    if src["dimension"] == "pressure" and src["kind"] != "delta" and dst["kind"] != "delta":
        off_src, off_dst = _check_pressure_refs(src, dst, q_a=q, atm_ref=atm_ref, mdoc=mdoc, unit_table=unit_table)
    elif src["kind"] != dst["kind"]:
        raise DimensionMismatchError(
            f"cannot convert {src['kind']} unit '{q['unit']}' to {dst['kind']} unit '{target_unit}' "
            "(absolute readings and delta changes are distinct quantity kinds)"
        )

    def _conv_point(val):
        si = float(val) * src["scale"] + src["offset"] + off_src
        return (si - dst["offset"] - off_dst) / dst["scale"]

    out = {"v": _conv_point(q["v"]), "unit": dst["unit"]}
    scale_ratio = src["scale"] / dst["scale"]
    if isinstance(q.get("tol"), dict) and q["tol"]:
        t = q["tol"]
        nt = {}
        if "min" in t and "max" in t:
            nt["min"] = _conv_point(t["min"])
            nt["max"] = _conv_point(t["max"])
        elif "abs" in t:
            nt["abs"] = float(t["abs"]) * scale_ratio
        elif "rel" in t:
            nt["rel"] = float(t["rel"])
        elif "plus" in t or "minus" in t:
            if "plus" in t:
                nt["plus"] = float(t["plus"]) * scale_ratio
            if "minus" in t:
                nt["minus"] = float(t["minus"]) * scale_ratio
        out["tol"] = nt
    if isinstance(q.get("unc"), dict) and q["unc"]:
        u = dict(q["unc"])
        for k in ("u_std", "abs", "expanded"):
            if k in u:
                u[k] = float(u[k]) * scale_ratio
        out["unc"] = u
    if q.get("case"):
        out["case"] = q["case"]
    if q.get("atm_ref"):
        out["atm_ref"] = q["atm_ref"]
    return out


def _delta_unit_for(udef, unit_table=None):
    """Find a matching delta unit for an absolute unit (e.g. degC -> ddegC, degF -> ddegF, K -> dK)."""
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    preferred = {
        "degC": "ddegC",
        "degF": "ddegF",
        "K": "dK",
        "barg": "dbar",
        "bara": "dbar",
        "psig": "dpsi",
        "psia": "dpsi",
        "kPag": "dkPa",
        "kPaa": "dkPa",
        "Pag": "dPa",
        "Paa": "dPa",
    }.get(udef["unit"])
    if preferred and preferred in tbl:
        return tbl[preferred]
    for entry in tbl.values():
        if entry["dimension"] == udef["dimension"] and entry["kind"] == "delta" and math.isclose(entry["scale"], udef["scale"]):
            return entry
    return _u("d" + udef["unit"], udef["dimension"], udef["si_unit"], udef["scale"], offset=0.0, kind="delta")


def q_sub(a, b, unit_table=None, atm_ref=None, mdoc=None):
    """Subtract two quantities with strict affine/delta rules.

    abs - abs -> delta
    abs - delta -> abs
    delta - delta -> delta
    linear - linear -> linear
    delta - abs -> QuantityError
    """
    ua = resolve_unit(a["unit"], unit_table=unit_table)
    ub = resolve_unit(b["unit"], unit_table=unit_table)
    if ua["dimension"] != ub["dimension"]:
        raise DimensionMismatchError(f"cannot subtract {ub['dimension']} ('{b['unit']}') from {ua['dimension']} ('{a['unit']}')")
    ka, kb = ua["kind"], ub["kind"]
    if ka == "delta" and kb == "absolute":
        raise QuantityError(f"cannot subtract absolute quantity ('{b['unit']}') from delta quantity ('{a['unit']}')")
    if ka == "absolute" and kb == "absolute":
        off_a, off_b = 0.0, 0.0
        if ua["dimension"] == "pressure":
            off_a, off_b = _check_pressure_refs(ua, ub, q_a=a, q_b=b, atm_ref=atm_ref, mdoc=mdoc, unit_table=unit_table)
        si_a = float(a["v"]) * ua["scale"] + ua["offset"] + off_a
        si_b = float(b["v"]) * ub["scale"] + ub["offset"] + off_b
        du = _delta_unit_for(ua, unit_table=unit_table)
        return {"v": (si_a - si_b) / du["scale"], "unit": du["unit"]}
    if ka == "absolute" and kb == "delta":
        delta_in_a = float(b["v"]) * ub["scale"] / ua["scale"]
        return {"v": float(a["v"]) - delta_in_a, "unit": ua["unit"]}
    # delta - delta or linear - linear
    b_in_a = convert_quantity(b, ua["unit"], unit_table=unit_table, atm_ref=atm_ref, mdoc=mdoc)
    return {"v": float(a["v"]) - float(b_in_a["v"]), "unit": ua["unit"]}


def q_add(a, b, unit_table=None, atm_ref=None, mdoc=None):
    """Add two quantities with strict affine/delta rules.

    abs + abs -> QuantityError (refused loudly)
    abs + delta -> abs
    delta + abs -> abs
    delta + delta -> delta
    linear + linear -> linear
    """
    ua = resolve_unit(a["unit"], unit_table=unit_table)
    ub = resolve_unit(b["unit"], unit_table=unit_table)
    if ua["dimension"] != ub["dimension"]:
        raise DimensionMismatchError(f"cannot add {ua['dimension']} ('{a['unit']}') and {ub['dimension']} ('{b['unit']}')")
    ka, kb = ua["kind"], ub["kind"]
    if ka == "absolute" and kb == "absolute":
        raise QuantityError(
            f"cannot add two absolute {ua['dimension']} quantities ('{a['v']} {a['unit']}' + '{b['v']} {b['unit']}'); "
            "add a delta quantity instead (e.g. ddegC/ddegF/dK)"
        )
    if ka == "absolute" and kb == "delta":
        delta_in_a = float(b["v"]) * ub["scale"] / ua["scale"]
        return {"v": float(a["v"]) + delta_in_a, "unit": ua["unit"]}
    if ka == "delta" and kb == "absolute":
        delta_in_b = float(a["v"]) * ua["scale"] / ub["scale"]
        return {"v": float(b["v"]) + delta_in_b, "unit": ub["unit"]}
    b_in_a = convert_quantity(b, ua["unit"], unit_table=unit_table, atm_ref=atm_ref, mdoc=mdoc)
    return {"v": float(a["v"]) + float(b_in_a["v"]), "unit": ua["unit"]}


def quantity_band_si(q, unit_table=None, atm_ref=None, mdoc=None, extra_offset_pa=0.0):
    """Return (tol_min_si, tol_max_si, unc_half_si, udef) for a quantity."""
    udef = resolve_unit(q["unit"], unit_table=unit_table)
    low_n, high_n = _tol_bounds_native(q)
    tol_min = low_n * udef["scale"] + udef["offset"] + extra_offset_pa
    tol_max = high_n * udef["scale"] + udef["offset"] + extra_offset_pa
    unc_half = _unc_half_native(q) * udef["scale"]
    return tol_min, tol_max, unc_half, udef


def eval_quantity_predicate(actual, op, expected, unit_table=None, atm_ref=None, mdoc=None):
    """Evaluate a requirement predicate (actual <op> expected) when at least one side is a quantity.

    Returns dict: {"status": "pass" | "fail" | "indeterminate", "reason": str | None}.
    - Tolerance-aware: compares worst-case band edges.
    - Uncertainty-aware (S1 / ISO 14253-1): if guard band straddles the limit, returns status='indeterminate'.
    """
    a_is_q = is_quantity(actual)
    b_is_q = is_quantity(expected)
    if a_is_q != b_is_q:
        return {
            "status": "fail",
            "reason": (
                f"cannot compare typed quantity {format_quantity(actual) if a_is_q else actual!r} "
                f"{op} {format_quantity(expected) if b_is_q else expected!r} (both sides must carry units)"
            ),
        }
    try:
        ua = resolve_unit(actual["unit"], unit_table=unit_table)
        ub = resolve_unit(expected["unit"], unit_table=unit_table)
        if ua["dimension"] != ub["dimension"]:
            return {
                "status": "fail",
                "reason": f"dimension mismatch: {format_quantity(actual)} ({ua['dimension']}) {op} {format_quantity(expected)} ({ub['dimension']})",
            }
        off_a, off_b = 0.0, 0.0
        if ua["dimension"] == "pressure" and ua["kind"] != "delta" and ub["kind"] != "delta":
            off_a, off_b = _check_pressure_refs(ua, ub, q_a=actual, q_b=expected, atm_ref=atm_ref, mdoc=mdoc, unit_table=unit_table)
        elif ua["kind"] != ub["kind"]:
            return {
                "status": "fail",
                "reason": f"kind mismatch: cannot compare {ua['kind']} {format_quantity(actual)} with {ub['kind']} {format_quantity(expected)}",
            }
        a_min, a_max, u_a, _ = quantity_band_si(actual, unit_table=unit_table, extra_offset_pa=off_a)
        b_min, b_max, u_b, _ = quantity_band_si(expected, unit_table=unit_table, extra_offset_pa=off_b)
    except QuantityError as ex:
        return {"status": "fail", "reason": str(ex)}

    scale_mag = max(1.0, abs(a_min), abs(a_max), abs(b_min), abs(b_max))
    eps = 1e-9 * scale_mag
    u_comb = math.hypot(u_a, u_b)
    ad = format_quantity(actual)
    bd = format_quantity(expected)

    if u_comb == 0.0:
        if op == "<=":
            ok = a_max <= b_min + eps
        elif op == "<":
            ok = a_max < b_min - eps
        elif op == ">=":
            ok = a_min >= b_max - eps
        elif op == ">":
            ok = a_min > b_max + eps
        elif op == "==":
            ok = abs(a_min - b_min) <= eps and abs(a_max - b_max) <= eps
        elif op == "!=":
            ok = (a_max < b_min - eps) or (a_min > b_max + eps)
        else:
            return {"status": "fail", "reason": f"unsupported quantity operator '{op}'"}
        if ok:
            return {"status": "pass", "reason": None}
        return {"status": "fail", "reason": f"got {ad}, expected {op} {bd} (worst-case tolerance check failed)"}

    # Guard-band evaluation with measurement uncertainty (ISO 14253-1)
    if op == "<=":
        if a_max + u_comb <= b_min + eps:
            return {"status": "pass", "reason": None}
        if a_min - u_comb > b_max + eps:
            return {"status": "fail", "reason": f"got {ad}, expected <= {bd} (exceeds limit beyond uncertainty band)"}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} straddles limit <= {bd}"}
    if op == "<":
        if a_max + u_comb < b_min - eps:
            return {"status": "pass", "reason": None}
        if a_min - u_comb >= b_max - eps:
            return {"status": "fail", "reason": f"got {ad}, expected < {bd} (exceeds limit beyond uncertainty band)"}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} straddles limit < {bd}"}
    if op == ">=":
        if a_min - u_comb >= b_max - eps:
            return {"status": "pass", "reason": None}
        if a_max + u_comb < b_min - eps:
            return {"status": "fail", "reason": f"got {ad}, expected >= {bd} (below limit beyond uncertainty band)"}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} straddles limit >= {bd}"}
    if op == ">":
        if a_min - u_comb > b_max + eps:
            return {"status": "pass", "reason": None}
        if a_max + u_comb <= b_min + eps:
            return {"status": "fail", "reason": f"got {ad}, expected > {bd} (below limit beyond uncertainty band)"}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} straddles limit > {bd}"}
    if op == "==":
        if (a_max + u_comb < b_min - eps) or (a_min - u_comb > b_max + eps):
            return {"status": "fail", "reason": f"got {ad}, expected == {bd}"}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} vs == {bd}"}
    if op == "!=":
        if (a_max + u_comb < b_min - eps) or (a_min - u_comb > b_max + eps):
            return {"status": "pass", "reason": None}
        return {"status": "indeterminate", "reason": f"indeterminate (guard-band): {ad} vs != {bd}"}
    return {"status": "fail", "reason": f"unsupported quantity operator '{op}'"}


def _fmt_num(x):
    if isinstance(x, int) and not isinstance(x, bool):
        return str(x)
    if isinstance(x, float) and x.is_integer() and abs(x) < 1e12:
        return str(int(x))
    return f"{x:g}"


def format_quantity(q):
    """Compact human/agent display for a quantity dict (e.g. '235 ± 5 barg [max]')."""
    if not is_quantity(q):
        return str(q)
    parts = [_fmt_num(q["v"])]
    tol = q.get("tol")
    if isinstance(tol, dict) and tol:
        if "abs" in tol:
            parts.append(f"± {_fmt_num(tol['abs'])}")
        elif "rel" in tol:
            parts.append(f"± {_fmt_num(tol['rel'] * 100)}%")
        elif "min" in tol and "max" in tol:
            parts.append(f"[{_fmt_num(tol['min'])}..{_fmt_num(tol['max'])}]")
        elif "plus" in tol or "minus" in tol:
            parts.append(f"+{_fmt_num(tol.get('plus', 0))}/-{_fmt_num(tol.get('minus', 0))}")
    parts.append(q["unit"])
    unc = q.get("unc")
    if isinstance(unc, dict) and unc:
        u_half = _unc_half_native(q)
        k = unc.get("k", 2)
        parts.append(f"(±{_fmt_num(u_half)} unc k={_fmt_num(k)})")
    if q.get("case"):
        parts.append(f"[{q['case']}]")
    return " ".join(parts)


def normalized_entity_quantities(data, unit_table=None, mdoc=None):
    """Return compact {field_path: {v, unit, dimension, kind}} SI map for all quantity fields in entity data."""
    out = {}

    def _walk(obj, prefix=""):
        if not isinstance(obj, dict):
            return
        for k, val in obj.items():
            path = f"{prefix}.{k}" if prefix else k
            if is_quantity(val):
                try:
                    si_v, si_u, udef = to_si(val, unit_table=unit_table, mdoc=mdoc)
                    out[path] = {"v": round(si_v, 9), "unit": si_u, "dimension": udef["dimension"], "kind": udef["kind"]}
                except QuantityError as ex:
                    out[path] = {"error": str(ex)}
            elif isinstance(val, dict):
                _walk(val, path)

    _walk(data)
    return out


def load_field_schemas(mdoc=None):
    """Load merged field_schemas from optional schemas/fields.json and manifest.json['field_schemas']."""
    merged = {}
    fpath = os.path.join(core.ROOT, "schemas", "fields.json")
    if os.path.isfile(fpath):
        try:
            doc = core.read_json(fpath)
            if isinstance(doc, dict):
                for kind, fields in doc.items():
                    if isinstance(fields, dict):
                        merged.setdefault(kind, {}).update(fields)
        except (OSError, json.JSONDecodeError):
            pass
    if isinstance(mdoc, dict) and isinstance(mdoc.get("field_schemas"), dict):
        for kind, fields in mdoc["field_schemas"].items():
            if isinstance(fields, dict):
                merged.setdefault(kind, {}).update(fields)
    return merged


def _field_spec_for(field_schemas, entity_kind, field_name):
    for key in (entity_kind, "*"):
        spec = (field_schemas.get(key) or {}).get(field_name)
        if isinstance(spec, dict):
            return spec
    return None


def validate_entity_quantities(st, mdoc=None, touched_subjects=None):
    """Validate all quantity values and dimensioned fields across entities.

    Returns (errors, warnings):
      - Malformed quantities or wrong-dimension/wrong-kind writes are hard errors.
      - Legacy bare numbers on dimensioned fields emit '[info:unitless] ...' warnings
        (does not break validate --strict for untouched legacy entities, consistent with v1.8.1 F-23).
    """
    errors, warnings = [], []
    unit_table = build_unit_table(st)
    field_schemas = load_field_schemas(mdoc)

    for eid, ent in sorted((st.get("entities") or {}).items()):
        data = ent.get("data")
        if not isinstance(data, dict):
            continue
        kind = ent.get("kind", "")

        from .stages import is_stage_envelope, stage_entry_value
        def _walk(obj, prefix=""):
            for k, val in obj.items():
                path = f"{prefix}.{k}" if prefix else k
                spec = _field_spec_for(field_schemas, kind, path)
                if is_stage_envelope(val):
                    for sname, sentry in val["stages"].items():
                        sval = stage_entry_value(sentry)
                        if looks_like_quantity(sval):
                            errors.extend(validate_quantity(sval, unit_table=unit_table, field_spec=spec, field_path=f"{eid}.{path}@{sname}"))
                        elif spec and _is_num(sval):
                            du = spec.get("default_unit")
                            hint = f"; run 'sot.py migrate-units' to upgrade with default_unit '{du}'" if du else ""
                            warnings.append(f"[info:unitless] {eid}.{path}@{sname}: bare number {sval!r} on dimensioned field '{spec.get('dimension')}'{hint}")
                elif looks_like_quantity(val):
                    errs = validate_quantity(val, unit_table=unit_table, field_spec=spec, field_path=f"{eid}.{path}")
                    errors.extend(errs)
                elif spec and _is_num(val):
                    du = spec.get("default_unit")
                    hint = f"; run 'sot.py migrate-units' to upgrade with default_unit '{du}'" if du else ""
                    warnings.append(
                        f"[info:unitless] {eid}.{path}: bare number {val!r} on dimensioned field '{spec.get('dimension')}'{hint}"
                    )
                elif isinstance(val, dict):
                    _walk(val, path)

        _walk(data)
    return errors, warnings


def _resolve_contract_path(snap, path, stage=None):
    """Resolve 'entity_id.field.sub[@stage]' from a resolved snapshot, unwrapping stage envelopes."""
    from .stages import is_stage_envelope, split_stage_selector, unwrap_stage_value
    base_path, path_stage = split_stage_selector(path)
    eff_stage = stage if stage is not None else path_stage
    parts = base_path.split(".")
    entities = snap.get("entities") or {}
    for i in range(len(parts) - 1, 0, -1):
        eid = ".".join(parts[:i])
        if eid in entities:
            cur = entities[eid].get("data") or {}
            for p in parts[i:]:
                if isinstance(cur, dict) and p in cur:
                    cur = cur[p]
                else:
                    return False, None
            if is_stage_envelope(cur):
                ok, val, _, _ = unwrap_stage_value(cur, stage=eff_stage)
                return ok, val
            if eff_stage is not None:
                return False, None
            return True, cur
    return False, None


def prepare_calc_inputs(snap, input_contracts, unit_table=None, atm_ref=None, mdoc=None):
    """Validate and convert declared calc inputs to the calc's expected dimension, kind, and unit.

    Refuses e.g. passing an absolute temperature (20 degC) where a delta temperature is declared.
    Returns dict {var_name: {"v": converted_float, "unit": target_unit, "dimension": dim, "kind": kind, "raw": orig}}.
    """
    if not isinstance(input_contracts, dict) or not input_contracts:
        return {}
    out = {}
    for var_name, spec in input_contracts.items():
        if not isinstance(spec, dict):
            raise QuantityError(f"calc input contract '{var_name}' must be an object")
        path = spec.get("path")
        if not path:
            raise QuantityError(f"calc input contract '{var_name}' missing 'path'")
        found, raw_val = _resolve_contract_path(snap, path, stage=spec.get("stage"))
        if not found or raw_val is None:
            if spec.get("required", True):
                raise QuantityError(f"calc input '{var_name}' ({path}) is missing from snapshot")
            continue
        if not is_quantity(raw_val):
            raise QuantityError(
                f"calc input '{var_name}' ({path}) expected a typed quantity for dimension '{spec.get('dimension')}', got {raw_val!r}"
            )
        src_u = resolve_unit(raw_val["unit"], unit_table=unit_table)
        req_dim = spec.get("dimension")
        if req_dim and src_u["dimension"] != req_dim:
            raise DimensionMismatchError(
                f"calc input '{var_name}' ({path}): expected dimension '{req_dim}', got '{src_u['dimension']}' (unit '{raw_val['unit']}')"
            )
        req_kind = spec.get("kind")
        if req_kind and src_u["kind"] != req_kind:
            raise DimensionMismatchError(
                f"calc input '{var_name}' ({path}): expected kind '{req_kind}' (e.g. delta temperature), "
                f"got '{src_u['kind']}' ('{raw_val['v']} {raw_val['unit']}'). Refused to prevent offset/scale error."
            )
        target_unit = spec.get("unit") or src_u["unit"]
        conv = convert_quantity(raw_val, target_unit, unit_table=unit_table, atm_ref=atm_ref, mdoc=mdoc)
        dst_u = resolve_unit(target_unit, unit_table=unit_table)
        out[var_name] = {
            "v": conv["v"],
            "unit": dst_u["unit"],
            "dimension": dst_u["dimension"],
            "kind": dst_u["kind"],
            "raw": raw_val,
        }
    return out


def tag_calc_outputs(result, output_contract, unit_table=None):
    """Tag or verify calc result outputs against output_contract ({key: {dimension, unit, kind?}})."""
    if not isinstance(result, dict) or not isinstance(output_contract, dict) or not output_contract:
        return result
    out = dict(result)
    summary = dict(out["summary"]) if isinstance(out.get("summary"), dict) else None
    for key, spec in output_contract.items():
        if not isinstance(spec, dict) or not spec.get("unit"):
            continue
        dst_u = resolve_unit(spec["unit"], unit_table=unit_table)
        if spec.get("dimension") and dst_u["dimension"] != spec["dimension"]:
            raise DimensionMismatchError(
                f"output_contract '{key}': unit '{dst_u['unit']}' has dimension '{dst_u['dimension']}', expected '{spec['dimension']}'"
            )
        if spec.get("kind") and dst_u["kind"] != spec["kind"]:
            raise DimensionMismatchError(
                f"output_contract '{key}': unit '{dst_u['unit']}' has kind '{dst_u['kind']}', expected '{spec['kind']}'"
            )
        container = summary if (summary is not None and key in summary) else (out if key in out else None)
        if container is None:
            continue
        val = container[key]
        if _is_num(val):
            container[key] = {"v": val, "unit": dst_u["unit"]}
        elif is_quantity(val):
            src_u = resolve_unit(val["unit"], unit_table=unit_table)
            if src_u["dimension"] != dst_u["dimension"] or src_u["kind"] != dst_u["kind"]:
                raise DimensionMismatchError(
                    f"calc output '{key}' returned '{val['unit']}' ({src_u['dimension']}/{src_u['kind']}), "
                    f"expected {dst_u['dimension']}/{dst_u['kind']}"
                )
    if summary is not None:
        out["summary"] = summary
    return out
