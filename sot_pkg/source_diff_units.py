"""v3 Unit normalization (governed quantity table), never-cosmetic change classifier, and query helpers (stdlib only)."""
import math
import re

from .quantities import BUILTIN_UNITS, build_unit_table, resolve_unit, to_si

# Extra prose / design-basis aliases mapped to canonical BUILTIN_UNITS names
_PROSE_UNIT_ALIASES = {
    "°f": "degF", "degf": "degF", "f": "degF",
    "°c": "degC", "degc": "degC", "c": "degC",
    "°r": "degR", "degr": "degR", "degk": "K", "k": "K",
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "millimeter": "mm", "millimeters": "mm", "millimetre": "mm", "millimetres": "mm",
    "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "foot": "ft", "feet": "ft",
    "inch": "in", "inches": "in",
    "yard": "yd", "yards": "yd",
    "mile": "mi", "miles": "mi",
    "liter": "L", "liters": "L", "litre": "L", "litres": "L",
    "gallon": "gal", "gallons": "gal", "barrel": "bbl", "barrels": "bbl",
    "kilogram": "kg", "kilograms": "kg", "kgs": "kg",
    "gram": "g", "grams": "g", "milligram": "mg", "milligrams": "mg",
    "pound": "lb", "pounds": "lb", "lbs": "lb", "lbm": "lb",
    "tonne": "t", "tonnes": "t", "metric ton": "t", "metric tons": "t",
    "kg/hr": "kg/h", "lb/hr": "lb/h", "lbs/hr": "lb/h", "lbs/h": "lb/h",
    "t/hr": "t/h", "t/day": "t/d", "mtd": "t/d", "mtpd": "t/d", "tonnes/day": "t/d",
    "metric tons/day": "t/d", "tonnes/hr": "t/h", "tonnes/h": "t/h",
    "m3/hr": "m3/h", "l/min": "L/min", "l/s": "L/s", "l/sec": "L/s",
    "sec": "s", "secs": "s", "second": "s", "seconds": "s",
    "mins": "min", "minute": "min", "minutes": "min",
    "hr": "h", "hrs": "h", "hour": "h", "hours": "h",
    "day": "d", "days": "d", "year": "yr", "years": "yr",
    "short ton": "short_ton", "short tons": "short_ton",
    "tonnes/year": "t/yr", "metric tons/year": "t/yr", "t/yr": "t/yr", "tpy": "t/yr",
    "days/yr": "days/year", "days/year": "days/year",
    "mmscfd": "MMSCFD", "mmscf": "MMscf", "lb/mmscf": "lb/MMscf",
    "mg/nm3": "mg/Nm3", "dba": "dBA", "db": "dB", "vac": "VAC", "vdc": "VDC",
}

# Domain units not in BUILTIN_UNITS: canonical -> (dimension_key, scale, offset)
_EXTRA_SI = {
    "short_ton": ("mass", 907.18474, 0.0),
    "t/yr": ("mass_flow", 1000.0 / (365.25 * 86400.0), 0.0),
    "lb/MMscf": ("moisture_content", 1.0, 0.0),
    "mg/Nm3": ("mass_concentration", 1.0, 0.0),
    "MMSCFD": ("standard_volumetric_flow", 1.0, 0.0),
    "MMscf": ("standard_volume", 1.0, 0.0),
    "days/year": ("time_ratio", 1.0, 0.0),
    "dBA": ("sound_level", 1.0, 0.0),
    "dB": ("sound_level", 1.0, 0.0),
    "VAC": ("voltage", 1.0, 0.0),
    "VDC": ("voltage", 1.0, 0.0),
    "in_H2O_g": ("pressure:gauge", 249.08891, 0.0),
    "in_H2O": ("pressure", 249.08891, 0.0),
}

_SINGLE_CHAR_UNITS = ("A", "V", "W", "K", "L", "N", "J", "C", "F", "R", "m", "g", "s", "h", "d", "t", "%")


def _build_num_unit_regex(unit_table=None):
    """Build numeric+unit regex covering all BUILTIN_UNITS, governed store units, and prose aliases."""
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    multi = set(_PROSE_UNIT_ALIASES.keys()) | set(_EXTRA_SI.keys()) | {
        "in. h2o gauge", "in. h2o", "in h2o gauge", "in h2o",
        "mm gallons/year", "gallons/year",
    }
    for uname, udef in tbl.items():
        if len(uname) > 1:
            multi.add(uname)
        for al in (udef.get("aliases") or ()):
            if len(al) > 1:
                multi.add(al)
    # Exclude bare "in" from blind case-insensitive multi-char list; handle it with a lookahead below
    multi.discard("in")
    multi.discard("1")
    multi_sorted = sorted(multi, key=len, reverse=True)
    multi_alt = "|".join(re.escape(u).replace(r"\ ", r"\s+") for u in multi_sorted)
    single_alt = "|".join(re.escape(u) for u in _SINGLE_CHAR_UNITS)
    in_alt = r"in\.(?![A-Za-z])|in(?=(?:\s|$|[,;.)]))(?!\s+(?:the|a|an|rev|section|table|this|that|our|its|normal|all)\b)"
    pattern = (
        r"(?<![A-Za-z0-9_])"
        r"([-+]?\d+(?:,\d{3})*(?:\.\d+)?)"
        r"(?:\s*("
        + f"(?i:{multi_alt})|{in_alt}|{single_alt}"
        + r")(?![A-Za-z0-9_/]))?"
    )
    return re.compile(pattern)


_NUM_UNIT_RE = _build_num_unit_regex(BUILTIN_UNITS)

_STANDALONE_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_/])(?i:"
    r"psig|psia|psi|barg|bara|bar|kpag|kpaa|kpa|mpag|mpaa|mpa|atm|"
    r"degf|degc|degk|°f|°c|mmscfd|lb/mmscf|mg/nm3|mtd|mtpd|ppmv|ppmw|ppm|mol%|wt%|vol%|"
    r"kg/s|kg/h|kg/hr|lb/h|lb/hr|lb/s|t/h|t/d|m3/s|m3/h|m3/hr|l/s|l/min|gpm|cfm|"
    r"kilograms?|grams?|pounds?|lbs?|tonnes?|metric\s+tons?|short\s+tons?|kg|mg|"
    r"meters?|metres?|feet|foot|inches|inch|miles?|km|mm|cm|ft|yd|"
    r"kw|mw|gw|mwe|kwe|mwth|kwth|hp|btu/h|btu|kwh|mj|gj|kj|"
    r"vac|vdc|kv|dba|db|hz|khz|mhz"
    r")(?![A-Za-z0-9_/])"
)

_NUMBER_WORD_RE = re.compile(
    r"(?<![A-Za-z])("
    r"zero|one|two|three|four|five|six|seven|eight|nine|ten|"
    r"eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|million|billion|"
    r"dozens?|score|half|halves|quarters?|thirds?|"
    r"single|double|triple|quadruple|dual|twin|pairs?|both|once|twice|thrice|sole|multiple|"
    r"first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth"
    r")(?![A-Za-z])",
    re.IGNORECASE,
)

_MODAL_RE = re.compile(
    r"\b(shall|must|should|may|will|can|could|would|ought|"
    r"required|require|requires|mandatory|optional|recommended|permitted)\b",
    re.IGNORECASE,
)

_NEGATION_RE = re.compile(
    r"(?<![A-Za-z])(not|no|never|without|neither|nor|prohibited|forbidden|exempt|excluded|none|non(?=-|\b))(?![A-Za-z])",
    re.IGNORECASE,
)

_COMPARISON_RE = re.compile(
    r"\b("
    r"not\s+to\s+exceed|not\s+exceed|not\s+less\s+than|not\s+more\s+than|"
    r"no\s+less\s+than|no\s+more\s+than|at\s+least|at\s+most|"
    r"greater\s+than|less\s+than|more\s+than|fewer\s+than|equal\s+to|up\s+to|"
    r"or\s+more|or\s+less|or\s+higher|or\s+lower|or\s+greater|or\s+fewer|"
    r"minimum|maximum|min|max|above|below|over|under|exceed|exceeds|exceeding|"
    r"between|within|equals|limit|cap|floor|ceiling|nominal|target"
    r")\b",
    re.IGNORECASE,
)

_TBD_RE = re.compile(
    r"\b(tbd|tba|to\s+be\s+determined|to\s+be\s+supplied|to\s+be\s+confirmed|"
    r"to\s+be\s+advised|pending|unknown)\b",
    re.IGNORECASE,
)


def _lookup_unit_case_insensitive(name, unit_table):
    """Resolve unit name against unit_table (exact first, then case-insensitive canonical/alias)."""
    try:
        return resolve_unit(name, unit_table)
    except Exception:
        pass
    low = name.lower()
    for uname, udef in unit_table.items():
        if uname.lower() == low:
            return udef
        for al in (udef.get("aliases") or ()):
            if str(al).lower() == low:
                return udef
    return None


def canonical_unit(unit_str, unit_table=None):
    """Map raw unit text to a canonical unit token."""
    raw = re.sub(r"\s+", " ", str(unit_str or "").strip()).rstrip(".")
    if not raw:
        return ""
    low = raw.lower()
    if low.startswith("in. h2o") or low.startswith("in h2o"):
        return "in_H2O_g" if "gauge" in low else "in_H2O"
    if low in _PROSE_UNIT_ALIASES:
        return _PROSE_UNIT_ALIASES[low]
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    udef = _lookup_unit_case_insensitive(raw, tbl)
    if udef is not None:
        return udef["unit"]
    return raw


def _dimension_key(udef):
    """Build a conversion-safe dimension key separating gauge vs abs pressure and abs vs delta temp."""
    dim = str(udef.get("dimension") or "")
    kind = str(udef.get("kind") or "linear")
    ref = udef.get("ref")
    if dim == "pressure":
        if ref in ("gauge", "absolute"):
            return f"pressure:{ref}"
        if kind == "delta":
            return "pressure:delta"
        return "pressure"
    if dim == "temperature":
        return f"temperature:{kind}"
    return dim


def normalize_quantity(val, unit_str, unit_table=None):
    """Convert (val, unit_str) to (si_val, dimension_key, canonical_unit_name) via governed quantity table."""
    tbl = unit_table if unit_table is not None else BUILTIN_UNITS
    cu = canonical_unit(unit_str, unit_table=tbl)
    if not cu:
        return float(val), "dimensionless", ""
    udef = _lookup_unit_case_insensitive(cu, tbl)
    if udef is not None:
        try:
            si_v, _si_u, _ud = to_si({"v": float(val), "unit": udef["unit"]}, unit_table=tbl)
            return float(si_v), _dimension_key(udef), udef["unit"]
        except Exception:
            pass
    if cu in _EXTRA_SI:
        dim, scale, offset = _EXTRA_SI[cu]
        return float(val) * scale + offset, dim, cu
    return float(val), cu.lower(), cu


def unit_dimension(unit_str, unit_table=None):
    """Return physical dimension key for a unit string."""
    _, dim, _ = normalize_quantity(1.0, unit_str, unit_table=unit_table)
    return dim


def extract_num_units(text, unit_table=None):
    """Extract list of (float_value, raw_unit_lower) tuples from text."""
    rx = _NUM_UNIT_RE if unit_table is None else _build_num_unit_regex(unit_table)
    out = []
    for num_s, unit_s in rx.findall(str(text or "")):
        try:
            val = float(num_s.replace(",", ""))
        except ValueError:
            continue
        u = re.sub(r"\s+", " ", (unit_s or "").strip()).rstrip(".")
        out.append((val, u))
    return out


def templatize_quantities(text, unit_table=None):
    """Replace numeric+unit spans with dimension placeholders for unit-agnostic clause matching."""
    rx = _NUM_UNIT_RE if unit_table is None else _build_num_unit_regex(unit_table)

    def _repl(m):
        u = (m.group(2) or "").strip()
        if u:
            dim = unit_dimension(u, unit_table=unit_table)
            return f" <qty:{dim}> "
        return " <num> "

    return rx.sub(_repl, str(text or ""))


def _si_equivalent(si_a, si_b, dim):
    """Return True if two SI values in the same dimension are numerically equivalent within engineering rounding."""
    if dim.startswith("temperature"):
        return abs(si_a - si_b) <= 0.15
    denom = max(abs(si_a), abs(si_b), 1e-9)
    return abs(si_a - si_b) / denom <= 0.01


def compare_quantities(nums_a, nums_b, unit_table=None):
    """Compare two extracted (val, unit) lists with governed unit normalization."""
    norm_a = []
    for v, u in nums_a:
        si_v, dim, cu = normalize_quantity(v, u, unit_table=unit_table)
        norm_a.append({"value": v, "unit": cu or u, "si_value": round(si_v, 6), "dimension": dim})
    norm_b = []
    for v, u in nums_b:
        si_v, dim, cu = normalize_quantity(v, u, unit_table=unit_table)
        norm_b.append({"value": v, "unit": cu or u, "si_value": round(si_v, 6), "dimension": dim})

    if len(norm_a) != len(norm_b):
        return {
            "same": False,
            "unit_change": False,
            "numerically_equivalent": False,
            "normalized_before": norm_a,
            "normalized_after": norm_b,
        }

    same_all = True
    any_unit_change = False
    all_equiv = True
    for a, b in zip(norm_a, norm_b):
        if a["dimension"] != b["dimension"]:
            same_all = False
            all_equiv = False
            continue
        if a["unit"] != b["unit"]:
            any_unit_change = True
            same_all = False
        if not math.isclose(a["value"], b["value"], rel_tol=1e-9, abs_tol=1e-9):
            same_all = False
        if not _si_equivalent(a["si_value"], b["si_value"], a["dimension"]):
            all_equiv = False

    return {
        "same": same_all,
        "unit_change": any_unit_change,
        "numerically_equivalent": all_equiv,
        "normalized_before": norm_a,
        "normalized_after": norm_b,
    }


def extract_number_words(text):
    return [m.lower() for m in _NUMBER_WORD_RE.findall(str(text or ""))]


def extract_modals(text):
    return [m.lower() for m in _MODAL_RE.findall(str(text or ""))]


def extract_negations(text):
    return [m.lower() for m in _NEGATION_RE.findall(str(text or ""))]


def extract_comparisons(text):
    return [re.sub(r"\s+", " ", m.lower()).strip() for m in _COMPARISON_RE.findall(str(text or ""))]


def extract_standalone_units(text, unit_table=None):
    return [canonical_unit(m, unit_table=unit_table) for m in _STANDALONE_UNIT_RE.findall(str(text or ""))]


def is_tbd_text(text):
    return bool(_TBD_RE.search(str(text or "")))


def classify_clause_change(quote_a, quote_b, similarity_fn, *, is_table=False, unit_table=None):
    """Classify a matched Rev A -> Rev B clause pair.

    Never-cosmetic guarantee: any change to numbers, number words, units, modal verbs,
    negations, comparison words, or table cell values is classified substantive (never 'reword').
    """
    na = re.sub(r"\s+", " ", str(quote_a or "")).strip()
    nb = re.sub(r"\s+", " ", str(quote_b or "")).strip()
    if na == nb:
        return "unchanged", {"reason": "exact_match", "substantive": False}
    if not is_table and na.lower() == nb.lower():
        return "cosmetic_edit", {"classification": "reword", "reason": "case_only", "substantive": False}

    # 1. Numbers & governed unit conversions
    nums_a = extract_num_units(na, unit_table=unit_table)
    nums_b = extract_num_units(nb, unit_table=unit_table)
    qcmp = compare_quantities(nums_a, nums_b, unit_table=unit_table)
    if not qcmp["same"]:
        if qcmp["unit_change"] and qcmp["numerically_equivalent"]:
            return "source_changed", {
                "reason": "unit_change_equivalent",
                "unit_change": True,
                "numerically_equivalent": True,
                "before_values": nums_a,
                "after_values": nums_b,
                "normalized_before": qcmp["normalized_before"],
                "normalized_after": qcmp["normalized_after"],
                "scope_or_threshold_changed": False,
                "substantive": True,
            }
        if qcmp["unit_change"]:
            return "source_changed", {
                "reason": "value_and_unit_change",
                "unit_change": True,
                "numerically_equivalent": False,
                "before_values": nums_a,
                "after_values": nums_b,
                "normalized_before": qcmp["normalized_before"],
                "normalized_after": qcmp["normalized_after"],
                "scope_or_threshold_changed": True,
                "substantive": True,
            }
        return "source_changed", {
            "reason": "quantitative_change",
            "unit_change": False,
            "numerically_equivalent": False,
            "before_values": nums_a,
            "after_values": nums_b,
            "normalized_before": qcmp["normalized_before"],
            "normalized_after": qcmp["normalized_after"],
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 2. Standalone unit tokens changed (even without a preceding number)
    su_a = extract_standalone_units(na, unit_table=unit_table)
    su_b = extract_standalone_units(nb, unit_table=unit_table)
    if su_a != su_b:
        return "source_changed", {
            "reason": "unit_changed",
            "before_units": su_a,
            "after_units": su_b,
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 3. Number words (one..twenty, dozen, single/double, five-stage -> six-stage, etc.)
    nw_a = extract_number_words(na)
    nw_b = extract_number_words(nb)
    if nw_a != nw_b:
        return "source_changed", {
            "reason": "number_word_changed",
            "before_number_words": nw_a,
            "after_number_words": nw_b,
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 4. Modal verbs
    modals_a = extract_modals(na)
    modals_b = extract_modals(nb)
    if modals_a != modals_b:
        return "source_changed", {
            "reason": "modal_verb_changed",
            "before_modals": modals_a,
            "after_modals": modals_b,
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 5. Negations / polarity
    negs_a = sorted(extract_negations(na))
    negs_b = sorted(extract_negations(nb))
    if negs_a != negs_b:
        return "source_changed", {
            "reason": "obligation_polarity_changed",
            "before_negations": negs_a,
            "after_negations": negs_b,
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 6. Comparison words (min/max, at least, not exceed, above/below, etc.)
    comp_a = extract_comparisons(na)
    comp_b = extract_comparisons(nb)
    if comp_a != comp_b:
        return "source_changed", {
            "reason": "comparison_word_changed",
            "before_comparisons": comp_a,
            "after_comparisons": comp_b,
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    # 7. Table cell values: never cosmetic
    if is_table:
        return "source_changed", {
            "reason": "table_cell_changed",
            "scope_or_threshold_changed": True,
            "substantive": True,
        }

    sim = similarity_fn(na, nb)
    return "cosmetic_edit", {
        "classification": "reword",
        "reason": "reword",
        "similarity": round(sim, 3),
        "substantive": False,
    }


def check_discrepancy_resolved(quote_a1, quote_a2, quote_b1, quote_b2, unit_table=None):
    """Return (resolved: bool, agreed_values: list) if conflicting values in Rev A now agree in Rev B."""
    def _by_dim(text):
        m = {}
        for v, u in extract_num_units(text, unit_table=unit_table):
            if not u:
                continue
            si_v, dim, cu = normalize_quantity(v, u, unit_table=unit_table)
            m.setdefault(dim, []).append({"value": v, "unit": cu, "si_value": si_v})
        return m

    da1, da2 = _by_dim(quote_a1), _by_dim(quote_a2)
    db1, db2 = _by_dim(quote_b1), _by_dim(quote_b2)
    shared_dims = set(da1.keys()) & set(da2.keys())
    if not shared_dims:
        return False, []

    agreed = []
    saw_conflict_in_a = False
    for dim in sorted(shared_dims):
        vals_a1 = da1[dim]
        vals_a2 = da2[dim]
        a_conflict = any(
            not any(_si_equivalent(x["si_value"], y["si_value"], dim) for y in vals_a2)
            for x in vals_a1
        ) or any(
            not any(_si_equivalent(y["si_value"], x["si_value"], dim) for x in vals_a1)
            for y in vals_a2
        )
        if not a_conflict:
            continue
        saw_conflict_in_a = True
        vals_b1 = db1.get(dim) or []
        vals_b2 = db2.get(dim) or []
        if not vals_b1 or not vals_b2:
            return False, []
        b_match_1 = all(any(_si_equivalent(x["si_value"], y["si_value"], dim) for y in vals_b2) for x in vals_b1)
        b_match_2 = all(any(_si_equivalent(y["si_value"], x["si_value"], dim) for x in vals_b1) for y in vals_b2)
        if b_match_1 and b_match_2:
            agreed.extend(vals_b1)
        else:
            return False, []

    return (saw_conflict_in_a and bool(agreed)), agreed


def check_tbd_filled(quote_a, quote_b, query_text=""):
    """Return True if a TBD/placeholder clause in Rev A was replaced by a concrete value/statement in Rev B."""
    was_tbd = is_tbd_text(quote_a) or is_tbd_text(query_text)
    if not was_tbd:
        return False
    na = re.sub(r"\s+", " ", str(quote_a or "")).strip()
    nb = re.sub(r"\s+", " ", str(quote_b or "")).strip()
    if na == nb or is_tbd_text(nb):
        return False
    return len(nb) >= 4


def check_open_clarification_queries(
    ents, doc_id, rev_a, rev_b, b_by_sec, clauses_b, changed_reqs,
    match_fn, similarity_fn, unit_sim_fn, make_cp_fn, norm_ws_fn,
    unit_table=None,
):
    """Evaluate open clarification_query entities against Rev B for resolutions or touched clauses."""
    updates = []
    changed_secs = {norm_ws_fn(c.get("section") or "").lower() for c in changed_reqs}
    for qid, ent in sorted(ents.items()):
        if ent.get("kind") != "clarification_query":
            continue
        d = ent.get("data") or {}
        if str(d.get("status") or "open").lower() != "open":
            continue
        cp = d.get("clause_pointer") if isinstance(d.get("clause_pointer"), dict) else None
        ccp = d.get("conflicting_clause_pointer") if isinstance(d.get("conflicting_clause_pointer"), dict) else None
        touches_doc = (cp and cp.get("doc_id") == doc_id) or (ccp and ccp.get("doc_id") == doc_id)
        if not touches_doc:
            continue

        cb1, sc1, _ = (None, 0.0, False)
        cls1, det1 = ("unchanged", {})
        if cp and cp.get("doc_id") == doc_id:
            cb1, sc1, _ = match_fn(cp.get("quote") or "", norm_ws_fn(cp.get("section") or "").lower(), b_by_sec, clauses_b)
            if cb1 is not None and sc1 >= 0.30:
                is_t1 = cb1.get("kind") in ("table_row", "table_cell") or (cb1.get("kind") != "prose" and str(cb1.get("section") or "").lower().startswith("table "))
                cls1, det1 = classify_clause_change(cp.get("quote") or "", cb1["quote"], similarity_fn, is_table=is_t1, unit_table=unit_table)

        cb2, sc2, _ = (None, 0.0, False)
        cls2, det2 = ("unchanged", {})
        if ccp and ccp.get("doc_id") == doc_id:
            cb2, sc2, _ = match_fn(ccp.get("quote") or "", norm_ws_fn(ccp.get("section") or "").lower(), b_by_sec, clauses_b)
            if cb2 is not None and sc2 >= 0.30:
                is_t2 = cb2.get("kind") in ("table_row", "table_cell") or (cb2.get("kind") != "prose" and str(cb2.get("section") or "").lower().startswith("table "))
                cls2, det2 = classify_clause_change(ccp.get("quote") or "", cb2["quote"], similarity_fn, is_table=is_t2, unit_table=unit_table)

        # Case 1: Two-clause discrepancy resolved in Rev B
        if cp and ccp and cb1 is not None and cb2 is not None and sc1 >= 0.30 and sc2 >= 0.30:
            resolved, agreed = check_discrepancy_resolved(
                cp.get("quote") or "", ccp.get("quote") or "", cb1["quote"], cb2["quote"],
                unit_table=unit_table,
            )
            if resolved and (cls1 != "unchanged" or cls2 != "unchanged"):
                ev_cb = cb2 if cls2 != "unchanged" else cb1
                updates.append({
                    "query_id": qid,
                    "action": "propose_close_clarification_query",
                    "resolution_kind": "discrepancy_resolved",
                    "governed": True,
                    "reason": f"Conflicting values from {rev_a} now agree in {rev_b}",
                    "agreed_values": agreed,
                    "primary_clause_pointer": make_cp_fn(doc_id, rev_b, cb1),
                    "conflicting_clause_pointer": make_cp_fn(doc_id, rev_b, cb2),
                    "evidence_clause_pointer": make_cp_fn(doc_id, rev_b, ev_cb),
                })
                continue

        # Case 2: TBD / placeholder filled in Rev B
        qtext = f"{ent.get('title') or ''} {d.get('question') or ''}"
        if cp and cb1 is not None and sc1 >= 0.25 and cls1 != "unchanged":
            if check_tbd_filled(cp.get("quote") or "", cb1["quote"], query_text=qtext):
                updates.append({
                    "query_id": qid,
                    "action": "propose_close_clarification_query",
                    "resolution_kind": "tbd_filled",
                    "governed": True,
                    "reason": f"TBD/placeholder clause from {rev_a} is populated in {rev_b}",
                    "rev_a_quote": cp.get("quote"),
                    "rev_b_quote": cb1["quote"],
                    "evidence_clause_pointer": make_cp_fn(doc_id, rev_b, cb1),
                })
                continue

        # Case 3: Changed clause touches an open clarification query
        touched = False
        ev_cb = None
        detail = None
        if cls1 != "unchanged" and cb1 is not None and sc1 >= 0.30:
            touched, ev_cb, detail = True, cb1, det1
        elif cls2 != "unchanged" and cb2 is not None and sc2 >= 0.30:
            touched, ev_cb, detail = True, cb2, det2
        elif cp and norm_ws_fn(cp.get("section") or "").lower() in changed_secs:
            for ch in changed_reqs:
                if norm_ws_fn(ch.get("section") or "").lower() == norm_ws_fn(cp.get("section") or "").lower():
                    if unit_sim_fn(cp.get("quote") or "", ch.get("rev_a_quote") or "") >= 0.35:
                        touched = True
                        ev_cb = {
                            "section": ch["section"], "page": ch["page"],
                            "line_start": ch["line_start"], "line_end": ch["line_end"],
                            "quote": ch["rev_b_quote"], "quote_sha256": ch["rev_b_quote_sha256"],
                        }
                        detail = {"touched_requirement": ch["req_id"], "reason": ch.get("reason")}
                        break
        if touched and ev_cb is not None:
            updates.append({
                "query_id": qid,
                "action": "review_open_clarification_query",
                "resolution_kind": "touched_by_revision",
                "governed": True,
                "reason": f"Open clarification query clause changed in {rev_b}",
                "evidence_clause_pointer": make_cp_fn(doc_id, rev_b, ev_cb),
                "change_detail": detail,
            })
    return updates
