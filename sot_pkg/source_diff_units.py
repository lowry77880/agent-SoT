"""v3 Unit normalization, quantity comparison, reword detection, and clarification-query helpers (stdlib only)."""
import math
import re

from .quantities import BUILTIN_UNITS, resolve_unit, to_si

_NUM_UNIT_RE = re.compile(
    r"(?<![A-Za-z0-9_])"
    r"([-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s*"
    r"(?:(psig|psia|psi|barg|bara|bar|kPag|kPaa|kPa|MPag|MPaa|MPa|Pa|"
    r"°F|°C|degF|degC|degK|K|F|C|"
    r"MMSCFD|MMscfd|MMscf|lb/MMscf|mg/Nm3|MTD|mtpd|ppmv|ppm|mol%|%|"
    r"in\.\s*H2O(?:\s*gauge)?|ft\.?|miles?|km|mm|cm|m|in\.?|"
    r"VAC|VDC|kV|V|kW|MW|HP|hp|dBA|dB|"
    r"days/yr|days/year|MM\s*gallons/year|gallons/year|tonnes/year|metric\s+tons/year|tonnes/day)(?![A-Za-z]))?",
    re.IGNORECASE,
)

_MODAL_RE = re.compile(r"\b(shall|must|should|may|will)\b", re.IGNORECASE)
_NEGATION_RE = re.compile(
    r"\b(not|no|never|without|neither|nor|prohibited|forbidden|exempt|excluded|none)\b",
    re.IGNORECASE,
)
_TBD_RE = re.compile(
    r"\b(tbd|tba|to\s+be\s+determined|to\s+be\s+supplied|to\s+be\s+confirmed|"
    r"to\s+be\s+advised|pending|unknown)\b",
    re.IGNORECASE,
)

# Canonical alias map for units commonly written in engineering design bases
_UNIT_ALIASES = {
    "°f": "degF",
    "degf": "degF",
    "f": "degF",
    "°c": "degC",
    "degc": "degC",
    "c": "degC",
    "degk": "K",
    "k": "K",
    "psig": "psig",
    "psia": "psia",
    "psi": "psi",
    "barg": "barg",
    "bara": "bara",
    "bar": "bar",
    "kpa": "kPa",
    "kpag": "kPag",
    "kpaa": "kPaa",
    "mpa": "MPa",
    "pa": "Pa",
    "ft": "ft",
    "m": "m",
    "mm": "mm",
    "cm": "cm",
    "in": "in",
    "km": "km",
    "mile": "mile",
    "miles": "mile",
    "kw": "kW",
    "mw": "MW",
    "hp": "hp",
    "dba": "dBA",
    "db": "dB",
    "vac": "VAC",
    "vdc": "VDC",
    "kv": "kV",
    "v": "V",
    "ppmv": "ppmv",
    "ppm": "ppm",
    "mol%": "mol%",
    "%": "%",
    "lb/mmscf": "lb/MMscf",
    "mmscfd": "MMSCFD",
    "mtd": "MTD",
    "mtpd": "MTD",
    "tonnes/day": "MTD",
    "tonnes/year": "tonnes/year",
    "metric tons/year": "tonnes/year",
    "days/yr": "days/year",
    "days/year": "days/year",
}

# Fallback affine/linear conversions to canonical SI when not in BUILTIN_UNITS
# Format: canonical_unit -> (dimension, scale, offset) where si = val * scale + offset
_FALLBACK_SI = {
    "degF": ("temperature", 5.0 / 9.0, 273.15 - 32.0 * 5.0 / 9.0),
    "degC": ("temperature", 1.0, 273.15),
    "K": ("temperature", 1.0, 0.0),
    "psig": ("pressure_gauge", 6894.757293168, 0.0),
    "barg": ("pressure_gauge", 100000.0, 0.0),
    "kPag": ("pressure_gauge", 1000.0, 0.0),
    "psia": ("pressure_abs", 6894.757293168, 0.0),
    "bara": ("pressure_abs", 100000.0, 0.0),
    "kPaa": ("pressure_abs", 1000.0, 0.0),
    "psi": ("pressure", 6894.757293168, 0.0),
    "bar": ("pressure", 100000.0, 0.0),
    "kPa": ("pressure", 1000.0, 0.0),
    "MPa": ("pressure", 1000000.0, 0.0),
    "Pa": ("pressure", 1.0, 0.0),
    "ft": ("length", 0.3048, 0.0),
    "m": ("length", 1.0, 0.0),
    "mm": ("length", 0.001, 0.0),
    "cm": ("length", 0.01, 0.0),
    "in": ("length", 0.0254, 0.0),
    "km": ("length", 1000.0, 0.0),
    "mile": ("length", 1609.344, 0.0),
    "kW": ("power", 1000.0, 0.0),
    "MW": ("power", 1000000.0, 0.0),
    "hp": ("power", 745.699872, 0.0),
    "ppmv": ("concentration", 1.0, 0.0),
    "ppm": ("concentration", 1.0, 0.0),
    "mol%": ("concentration", 10000.0, 0.0),
    "%": ("fraction", 0.01, 0.0),
    "lb/MMscf": ("moisture_content", 1.0, 0.0),
    "MMSCFD": ("vol_flow", 1.0, 0.0),
    "MTD": ("mass_flow", 1.0, 0.0),
    "tonnes/year": ("annual_mass_flow", 1.0, 0.0),
    "days/year": ("time_ratio", 1.0, 0.0),
    "dBA": ("sound_level", 1.0, 0.0),
    "dB": ("sound_level", 1.0, 0.0),
    "VAC": ("voltage", 1.0, 0.0),
    "VDC": ("voltage", 1.0, 0.0),
    "kV": ("voltage", 1000.0, 0.0),
    "V": ("voltage", 1.0, 0.0),
}


def canonical_unit(unit_str):
    """Map raw unit text to a canonical unit token."""
    raw = re.sub(r"\s+", " ", str(unit_str or "").strip()).rstrip(".")
    if not raw:
        return ""
    low = raw.lower()
    if low in _UNIT_ALIASES:
        return _UNIT_ALIASES[low]
    if low.startswith("in. h2o") or low.startswith("in h2o"):
        return "in_H2O_g" if "gauge" in low else "in_H2O"
    return raw


def normalize_quantity(val, unit_str):
    """Convert (val, unit_str) to (si_val, dimension, canonical_unit_name)."""
    cu = canonical_unit(unit_str)
    if not cu:
        return float(val), "dimensionless", ""
    # Prefer fallback table for clean consistent dimensions (temperature, gauge vs abs pressure, etc.)
    if cu in _FALLBACK_SI:
        dim, scale, offset = _FALLBACK_SI[cu]
        return float(val) * scale + offset, dim, cu
    try:
        udef = resolve_unit(cu, BUILTIN_UNITS)
        si_v, _si_u = to_si({"v": float(val), "unit": udef["unit"]}, BUILTIN_UNITS)
        return float(si_v), str(udef.get("dimension") or cu), udef["unit"]
    except Exception:
        return float(val), cu.lower(), cu


def unit_dimension(unit_str):
    """Return physical dimension name for a unit string."""
    _, dim, _ = normalize_quantity(1.0, unit_str)
    return dim


def extract_num_units(text):
    """Extract list of (float_value, raw_unit_lower) tuples from text."""
    out = []
    for num_s, unit_s in _NUM_UNIT_RE.findall(str(text or "")):
        try:
            val = float(num_s.replace(",", ""))
        except ValueError:
            continue
        u = re.sub(r"\s+", " ", (unit_s or "").strip()).lower().rstrip(".")
        out.append((val, u))
    return out


def templatize_quantities(text):
    """Replace numeric+unit spans with dimension placeholders for unit-agnostic clause matching."""
    def _repl(m):
        u = (m.group(2) or "").strip()
        if u:
            dim = unit_dimension(u)
            return f" <qty:{dim}> "
        return " <num> "
    return _NUM_UNIT_RE.sub(_repl, str(text or ""))


def _si_equivalent(si_a, si_b, dim):
    """Return True if two SI values in the same dimension are numerically equivalent within engineering rounding."""
    if dim == "temperature":
        # 1-decimal °F <-> °C rounding (e.g., 80 °F = 26.67 °C rounded to 26.7 °C -> ~0.04 K diff)
        return abs(si_a - si_b) <= 0.15
    denom = max(abs(si_a), abs(si_b), 1e-9)
    return abs(si_a - si_b) / denom <= 0.01


def compare_quantities(nums_a, nums_b):
    """Compare two extracted (val, unit) lists with unit normalization.

    Returns dict:
      same: bool (exact same values and canonical units)
      unit_change: bool (at least one unit changed within same dimension)
      numerically_equivalent: bool (same dimensions and SI-equivalent values)
      normalized_before / normalized_after: lists of dicts
    """
    norm_a = []
    for v, u in nums_a:
        si_v, dim, cu = normalize_quantity(v, u)
        norm_a.append({"value": v, "unit": cu or u, "si_value": round(si_v, 6), "dimension": dim})
    norm_b = []
    for v, u in nums_b:
        si_v, dim, cu = normalize_quantity(v, u)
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


def extract_modals(text):
    return [m.lower() for m in _MODAL_RE.findall(str(text or ""))]


def extract_negations(text):
    return [m.lower() for m in _NEGATION_RE.findall(str(text or ""))]


def is_tbd_text(text):
    return bool(_TBD_RE.search(str(text or "")))


def classify_clause_change(quote_a, quote_b, similarity_fn):
    """Classify a matched Rev A -> Rev B clause pair.

    Returns (classification, detail) where classification is one of:
      'unchanged', 'cosmetic_edit', 'source_changed'
    """
    na = re.sub(r"\s+", " ", str(quote_a or "")).strip()
    nb = re.sub(r"\s+", " ", str(quote_b or "")).strip()
    if na == nb:
        return "unchanged", {"reason": "exact_match", "substantive": False}
    if na.lower() == nb.lower():
        return "cosmetic_edit", {"classification": "reword", "reason": "case_only", "substantive": False}

    nums_a = extract_num_units(na)
    nums_b = extract_num_units(nb)
    qcmp = compare_quantities(nums_a, nums_b)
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

    sim = similarity_fn(na, nb)
    return "cosmetic_edit", {
        "classification": "reword",
        "reason": "reword",
        "similarity": round(sim, 3),
        "substantive": False,
    }


def check_discrepancy_resolved(quote_a1, quote_a2, quote_b1, quote_b2):
    """Return (resolved: bool, agreed_values: list) if conflicting values in Rev A now agree in Rev B."""
    def _by_dim(text):
        m = {}
        for v, u in extract_num_units(text):
            if not u:
                continue
            si_v, dim, cu = normalize_quantity(v, u)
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
        # Did Rev A have at least one value in quote_a1 not SI-equivalent to any value in quote_a2?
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
        # Check if all values in dim now match between quote_b1 and quote_b2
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
    if na == nb:
        return False
    if is_tbd_text(nb):
        return False
    # Concrete replacement: either new numeric values appeared or TBD phrase was replaced by non-empty content
    return len(nb) >= 4


def check_open_clarification_queries(
    ents, doc_id, rev_a, rev_b, b_by_sec, clauses_b, changed_reqs,
    match_fn, similarity_fn, unit_sim_fn, make_cp_fn, norm_ws_fn,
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
                cls1, det1 = classify_clause_change(cp.get("quote") or "", cb1["quote"], similarity_fn)

        cb2, sc2, _ = (None, 0.0, False)
        cls2, det2 = ("unchanged", {})
        if ccp and ccp.get("doc_id") == doc_id:
            cb2, sc2, _ = match_fn(ccp.get("quote") or "", norm_ws_fn(ccp.get("section") or "").lower(), b_by_sec, clauses_b)
            if cb2 is not None and sc2 >= 0.30:
                cls2, det2 = classify_clause_change(ccp.get("quote") or "", cb2["quote"], similarity_fn)

        # Case 1: Two-clause discrepancy resolved in Rev B
        if cp and ccp and cb1 is not None and cb2 is not None and sc1 >= 0.30 and sc2 >= 0.30:
            resolved, agreed = check_discrepancy_resolved(
                cp.get("quote") or "", ccp.get("quote") or "", cb1["quote"], cb2["quote"]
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
