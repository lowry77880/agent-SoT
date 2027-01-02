"""Multi-Case Operating Envelopes core data model & deterministic derivation (§3.14, INV-25). Stdlib-only."""
import copy
import re

from .core import SotError, _get_path, _set_path, sha
from .quantities import QuantityError, build_unit_table, convert_quantity, is_quantity, to_si

DEFAULT_CASE_CATEGORIES = (
    "normal",
    "turndown",
    "peak",
    "startup",
    "shutdown",
    "upset",
    "emergency",
    "ambient",
    "feedstock",
)

CASE_LIFECYCLE_STATES = ("draft", "active", "retired")
ENVELOPE_OPS = ("min", "max", "range", "rule")
BUILTIN_NORMAL_CASE_ID = "case.normal"

_CALC_SEL_RE = re.compile(
    r"^calc:(?P<target>[^@:]+)"
    r"(?:@(?P<mode>envelope|cases|current)(?::(?P<field>[^@]+))?"
    r"|@case:(?P<case_id>[^@:]+)(?::(?P<cfield>[^@]+))?)?$"
)


def ensure_cases_state(st):
    """Ensure the v3_cases container exists on replay state."""
    return st.setdefault(
        "v3_cases",
        {
            "migrated": False,
            "migrated_event_id": None,
            "cases": {},
            "aliases": {},
            "case_sets": {},
            "na_dispositions": {},
        },
    )


def is_cases_active(st):
    """Return True iff INV-25 multi-case envelopes have been explicitly activated via cases.migrated."""
    if not isinstance(st, dict):
        return False
    cs = st.get("v3_cases")
    return bool(isinstance(cs, dict) and cs.get("migrated"))


def allowed_case_categories(st):
    """Return optional project vocabulary tuple of allowed operating_case categories, or None when open."""
    pol = (st.get("policy") or {}) if isinstance(st, dict) else {}
    oc = pol.get("operating_cases") if isinstance(pol.get("operating_cases"), dict) else {}
    extra = oc.get("allowed_categories") or oc.get("category_vocabulary") or pol.get("operating_case_categories") or pol.get("case_categories")
    if isinstance(extra, list) and extra:
        out = []
        for item in extra:
            s = str(item).strip()
            if s and s not in out:
                out.append(s)
        return tuple(out)
    return None


def policy_locked_case_fields(st):
    """Single lookup for policy-locked fields that operating cases may not override."""
    pol = (st.get("policy") or {}) if isinstance(st, dict) else {}
    oc = pol.get("operating_cases") if isinstance(pol.get("operating_cases"), dict) else {}
    raw = []
    for src in (oc.get("locked_fields"), pol.get("case_locked_fields"), pol.get("locked_fields")):
        if isinstance(src, (list, tuple, set)):
            raw.extend(src)
    return frozenset(str(x).strip() for x in raw if str(x or "").strip())


def forbidden_override_fields(st):
    """Single lookup for policy-locked / case-invariant fields (operating_cases.locked_fields, forbidden_override_fields, case_locked_fields, locked_fields)."""
    pol = (st.get("policy") or {}) if isinstance(st, dict) else {}
    oc = pol.get("operating_cases") if isinstance(pol.get("operating_cases"), dict) else {}
    out = set(policy_locked_case_fields(st))
    for k in ("forbidden_override_fields", "invariant_fields"):
        vals = oc.get(k) or pol.get(k)
        if isinstance(vals, (list, tuple, set)):
            out.update(str(x).strip() for x in vals if str(x or "").strip())
    return frozenset(out)


def _legacy_forbidden_override_fields(st):
    """Return policy-declared case-invariant field names that overrides may not touch."""
    pol = (st.get("policy") or {}) if isinstance(st, dict) else {}
    raw = pol.get("case_invariant_fields") or []
    return {str(f).strip() for f in raw if str(f).strip()}


def resolve_case_id(st, ref):
    """Resolve a canonical case ID or alias to its canonical operating_case ID, or None."""
    if not isinstance(st, dict) or not isinstance(ref, str) or not ref.strip():
        return None
    key = ref.strip()
    cs = st.get("v3_cases")
    if not isinstance(cs, dict):
        return None
    cases = cs.get("cases") or {}
    if key in cases:
        return key
    alias_hit = (cs.get("aliases") or {}).get(key)
    if alias_hit and alias_hit in cases:
        return alias_hit
    return None


def resolve_case_chain(st, case_id):
    """Return ordered list [root_case_id, ..., case_id] walking extends; raises on cycle or unknown."""
    cs = ensure_cases_state(st)
    cases = cs["cases"]
    cid = resolve_case_id(st, case_id)
    if cid is None:
        raise SotError(f"[INV-25.unknown_case] unknown operating_case '{case_id}'")
    chain = []
    seen = set()
    cur = cid
    while cur is not None:
        if cur in seen:
            raise SotError(f"[INV-25.case_cycle] operating_case extends cycle involving '{cur}'")
        if cur not in cases:
            raise SotError(f"[INV-25.unknown_case] operating_case '{cid}' extends unknown case '{cur}'")
        seen.add(cur)
        chain.append(cur)
        cur = cases[cur].get("extends")
    chain.reverse()
    return chain


def merged_case_overrides(st, case_id):
    """Return {entity_id: {field_path: value}} merged across case_id's extends chain (tombstones removed)."""
    cs = ensure_cases_state(st)
    cases = cs["cases"]
    chain = resolve_case_chain(st, case_id)
    merged = {}
    for cid in chain:
        ov = cases[cid].get("overrides") or {}
        for eid, patch in ov.items():
            if not isinstance(patch, dict):
                continue
            em = merged.setdefault(eid, {})
            for path, val in patch.items():
                if val is None:
                    em.pop(path, None)
                else:
                    em[path] = val
    return {eid: patch for eid, patch in merged.items() if patch}


def apply_case_overlay(st, base_entities, case_id):
    """Shallow-overlay case_id's sparse overrides onto base_entities without deep-copying untouched entities."""
    merged = merged_case_overrides(st, case_id)
    if not merged:
        return base_entities
    out = dict(base_entities)
    for eid, patch in merged.items():
        ent = out.get(eid)
        if not isinstance(ent, dict):
            continue
        ent_copy = dict(ent)
        data_copy = copy.deepcopy(ent.get("data") or {})
        for path, val in patch.items():
            _set_path(data_copy, path, copy.deepcopy(val))
        ent_copy["data"] = data_copy
        ent_copy["operating_case"] = resolve_case_id(st, case_id)
        ent_copy["case_overrides"] = dict(patch)
        out[eid] = ent_copy
    return out


def resolve_case_set_members(st, case_set_id):
    """Resolve active member case IDs and deterministic membership_hash for case_set_id."""
    cs = ensure_cases_state(st)
    cset = cs["case_sets"].get(case_set_id)
    if not isinstance(cset, dict):
        raise SotError(f"[INV-25.unknown_case] unknown case_set '{case_set_id}'")
    cases = cs["cases"]
    mode = cset.get("mode") or "dynamic"
    if mode == "explicit":
        raw_ids = cset.get("case_ids") or []
        members = sorted(
            cid for cid in raw_ids
            if isinstance(cases.get(cid), dict) and cases[cid].get("lifecycle_state") == "active"
        )
    else:
        q = cset.get("query") or {}
        cats = set(q.get("categories") or [])
        scope_f = q.get("scope")
        req_tags = set(q.get("include_tags") or [])
        excl = {
            (item["id"] if isinstance(item, dict) else item)
            for item in (q.get("exclude_cases") or [])
        }
        members = []
        for cid, rec in sorted(cases.items()):
            if rec.get("lifecycle_state") != "active":
                continue
            if cid in excl:
                continue
            if cats and rec.get("category") not in cats:
                continue
            if scope_f and scope_f != "*":
                rec_scope = rec.get("scope", "*")
                if rec_scope != "*":
                    want = {scope_f} if isinstance(scope_f, str) else set(scope_f)
                    have = {rec_scope} if isinstance(rec_scope, str) else set(rec_scope)
                    if not (want & have):
                        continue
            if req_tags and not req_tags.issubset(set(rec.get("tags") or [])):
                continue
            members.append(cid)
        members.sort()
    mhash = sha({"case_set": case_set_id, "mode": mode, "members": members})
    return {"case_set": case_set_id, "mode": mode, "members": members, "membership_hash": mhash}


def parse_calc_selector(sel_str):
    """Parse a calc: selector string into {target, mode, case_id, field} or None if not calc:."""
    if not isinstance(sel_str, str) or not sel_str.startswith("calc:"):
        return None
    m = _CALC_SEL_RE.match(sel_str.strip())
    if not m:
        return None
    mode = m.group("mode")
    case_id = m.group("case_id")
    field = m.group("field") or m.group("cfield")
    if case_id is not None:
        mode = "case"
    return {
        "target": m.group("target"),
        "mode": mode,
        "case_id": case_id,
        "field": field,
    }


def _extract_numeric_or_quantity(raw, st=None):
    """Return (si_value: float, dim_key: tuple, display_val, unit: str|None, atm_ref) or raise SotError."""
    if is_quantity(raw):
        try:
            ut = build_unit_table(st) if isinstance(st, dict) else None
            _si_res = to_si(raw, ut) if ut is not None else to_si(raw)
            si_v, dim = _si_res[0], _si_res[1]
        except QuantityError as exc:
            raise SotError(f"[INV-25.incompatible_envelope_units] {exc}") from exc
        atm_ref = raw.get("atm_ref")
        return float(si_v), (dim, atm_ref), raw, raw.get("unit"), atm_ref
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return float(raw), ("dimensionless", None), raw, None, None
    raise SotError(
        f"[INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got {type(raw).__name__}"
    )


DEFAULT_ENVELOPE_REL_TOL = 1e-9


def _within_envelope_tol(val_si, ref_si, abs_tol=0.0, rel_tol=DEFAULT_ENVELOPE_REL_TOL):
    """Compare two canonical SI floats with documented relative tolerance (default 1e-9) and optional absolute tol."""
    bound = max(float(abs_tol or 0.0), float(rel_tol) * max(abs(val_si), abs(ref_si), 1.0))
    return abs(val_si - ref_si) <= bound


def _format_in_target_unit(display_val, target_unit, st=None):
    if target_unit and is_quantity(display_val):
        try:
            ut = build_unit_table(st) if isinstance(st, dict) else None
            return convert_quantity(display_val, target_unit, ut) if ut is not None else convert_quantity(display_val, target_unit)
        except QuantityError as exc:
            raise SotError(f"[INV-25.incompatible_envelope_units] {exc}") from exc
    return copy.deepcopy(display_val)


def effective_binding_membership_hash(st, binding):
    """Canonical hash of non-N/A participating case_set members for a multi-case binding."""
    cset_id = binding.get("case_set")
    if not cset_id:
        return None
    mem_info = resolve_case_set_members(st, cset_id)
    members = mem_info["members"]
    cs = ensure_cases_state(st)
    na_map = {**((cs.get("na_dispositions") or {}).get(binding.get("id")) or {}), **(binding.get("na_cases") or {})}
    eff_members = [cid for cid in members if cid not in na_map]
    return sha({"case_set": cset_id, "participating_members": eff_members})


def compute_binding_envelope(st, binding, case_freshness=None):
    """Deterministically derive the cross-case envelope for a multi-case calc_binding.

    Never mutates store state. Ties return all tied case IDs in sorted order.
    Missing, stale, or provisional cases are never silently dropped or coerced to zero.
    """
    cset_id = binding.get("case_set")
    if not cset_id:
        return None
    mem_info = resolve_case_set_members(st, cset_id)
    members = mem_info["members"]
    mhash = mem_info["membership_hash"]
    rules = binding.get("envelope_rules") or {}
    case_results = binding.get("case_results") or {}
    na_map = binding.get("na_cases") or {}
    # Also include store-level na_dispositions for this binding
    cs = ensure_cases_state(st)
    store_na = (cs.get("na_dispositions") or {}).get(binding.get("id")) or {}
    effective_na = {**store_na, **na_map}

    eff_mhash = sha({"case_set": cset_id, "participating_members": [cid for cid in members if cid not in effective_na]})
    rec_mhash = binding.get("last_run_membership_hash")
    membership_stale = bool(rec_mhash and rec_mhash != eff_mhash)
    participating = []
    missing_cases = []
    stale_cases = []
    provisional_cases = []
    na_cases = []

    if case_freshness is None and binding.get("input_set"):
        try:
            from .cases_dag import _resolve_base_snap_for_binding, compute_case_input_hash
            from .calc_qual import binding_calc_qual_state
            _base_eff_st, _base_snap = _resolve_base_snap_for_binding(st, binding)
            _cqs = binding_calc_qual_state(st, binding)
            _withdrawn = _cqs.get("status") == "withdrawn"
            _pinned_calc = binding.get("code_sha256") or (binding.get("engine") or {}).get("code_sha256")
            _inferred_freshness = {}
            for _cid in members:
                if _cid in effective_na:
                    continue
                _crun = case_results.get(_cid)
                if not isinstance(_crun, dict) or _crun.get("result") is None:
                    continue
                _cur_h, _, _ = compute_case_input_hash(st, binding, _cid, base_eff_st=_base_eff_st, base_snap=_base_snap)
                _rec_calc = _crun.get("calculator_version_hash")
                if _withdrawn:
                    _inferred_freshness[_cid] = "suspect"
                elif (_crun.get("case_input_hash") != _cur_h
                      or (_pinned_calc and _rec_calc and _rec_calc != _pinned_calc)
                      or (_crun.get("read_mode") or "governing") != (binding.get("read_mode") or "governing")):
                    _inferred_freshness[_cid] = "stale"
                else:
                    _inferred_freshness[_cid] = "fresh"
            case_freshness = _inferred_freshness
        except Exception:
            case_freshness = None

    for cid in members:
        if cid in effective_na:
            na_cases.append(cid)
            continue
        crun = case_results.get(cid)
        if not isinstance(crun, dict) or crun.get("result") is None:
            missing_cases.append(cid)
            continue
        if case_freshness and case_freshness.get(cid) in ("stale", "suspect"):
            stale_cases.append(cid)
        venv = crun.get("validity_envelope_check")
        in_env = True if not isinstance(venv, dict) else bool(venv.get("in_envelope", True))
        is_prov = (crun.get("read_mode") == "head") or (not in_env) or bool(crun.get("provisional"))
        if is_prov:
            provisional_cases.append(cid)
        participating.append(cid)

    complete = bool(
        members
        and not membership_stale
        and not missing_cases
        and not stale_cases
        and not provisional_cases
        and len(participating) > 0
    )

    from .cases_envelope_rules import add_unruled_outputs, has_explicit_op

    outputs = {}
    field_hashes = {}
    for field_name, rule in sorted(rules.items()):
        if not has_explicit_op(rule):
            continue
        op = rule.get("op") if isinstance(rule, dict) else str(rule)
        target_unit = rule.get("unit") if isinstance(rule, dict) else None
        tol = float(rule.get("tol", 0.0)) if isinstance(rule, dict) and rule.get("tol") is not None else 0.0
        rel_tol = float(rule.get("rel_tol", DEFAULT_ENVELOPE_REL_TOL)) if isinstance(rule, dict) and rule.get("rel_tol") is not None else DEFAULT_ENVELOPE_REL_TOL
        if op not in ENVELOPE_OPS:
            raise SotError(f"[INV-25.incompatible_envelope_units] unsupported envelope op '{op}' on '{field_name}'")

        if op == "rule":
            from .cases_dag import evaluate_rule_envelope
            rule_calc_id = (rule.get("rule_calc") or rule.get("calculator_id") or rule.get("calculator")) if isinstance(rule, dict) else None
            rval, rgov = evaluate_rule_envelope(st, binding, field_name, rule, participating, case_results)
            if rval is None:
                rval = (binding.get("rule_envelope_results") or {}).get(field_name)
            fentry = {
                "op": "rule",
                "rule_calc": rule_calc_id,
                "value": copy.deepcopy(rval),
                "governing_cases": list(rgov) if rgov is not None else list(participating),
                "tie": False,
                "complete": complete and (rval is not None),
                "unit": target_unit,
                "missing_cases": list(missing_cases),
                "stale_cases": list(stale_cases),
                "provisional_cases": list(provisional_cases),
                "na_cases": list(na_cases),
            }
            outputs[field_name] = fentry
            field_hashes[field_name] = sha({"field": field_name, "entry": fentry, "membership_hash": mhash})
            continue

        extracted = []
        ref_dim = None
        for cid in participating:
            raw_res = case_results[cid].get("result") or {}
            raw_val = _get_path(raw_res, field_name)
            if raw_val is None:
                if cid not in missing_cases:
                    missing_cases.append(cid)
                continue
            si_v, dim_key, disp_v, unit, _ = _extract_numeric_or_quantity(raw_val, st=st)
            if ref_dim is None:
                ref_dim = dim_key
            elif dim_key != ref_dim:
                raise SotError(
                    f"[INV-25.incompatible_envelope_units] field '{field_name}' has incompatible dimensions/pressure refs "
                    f"across cases: {ref_dim} vs {dim_key} (case '{cid}')"
                )
            extracted.append((cid, si_v, disp_v, unit))

        field_complete = complete and len(extracted) == len(participating) and len(extracted) > 0
        if not extracted:
            fentry = {
                "op": op,
                "value": None,
                "governing_cases": [],
                "tie": False,
                "complete": False,
                "unit": target_unit,
                "missing_cases": sorted(set(missing_cases)),
                "stale_cases": list(stale_cases),
                "provisional_cases": list(provisional_cases),
                "na_cases": list(na_cases),
            }
        elif op in ("min", "max"):
            ext_si = min(x[1] for x in extracted) if op == "min" else max(x[1] for x in extracted)
            winners = [x for x in extracted if _within_envelope_tol(x[1], ext_si, abs_tol=tol, rel_tol=rel_tol)]
            gov_ids = sorted(x[0] for x in winners)
            rep = next(x for x in winners if x[0] == gov_ids[0])
            val_out = _format_in_target_unit(rep[2], target_unit, st=st)
            fentry = {
                "op": op,
                "value": val_out,
                "unit": (val_out.get("unit") if is_quantity(val_out) else rep[3]) or target_unit,
                "governing_cases": gov_ids,
                "tie": len(gov_ids) > 1,
                "rel_tol": rel_tol,
                "complete": field_complete,
                "missing_cases": sorted(set(missing_cases)),
                "stale_cases": list(stale_cases),
                "provisional_cases": list(provisional_cases),
                "na_cases": list(na_cases),
            }
        else:  # range
            lo_si = min(x[1] for x in extracted)
            hi_si = max(x[1] for x in extracted)
            lo_w = [x for x in extracted if _within_envelope_tol(x[1], lo_si, abs_tol=tol, rel_tol=rel_tol)]
            hi_w = [x for x in extracted if _within_envelope_tol(x[1], hi_si, abs_tol=tol, rel_tol=rel_tol)]
            lo_ids = sorted(x[0] for x in lo_w)
            hi_ids = sorted(x[0] for x in hi_w)
            lo_rep = next(x for x in lo_w if x[0] == lo_ids[0])
            hi_rep = next(x for x in hi_w if x[0] == hi_ids[0])
            lo_val = _format_in_target_unit(lo_rep[2], target_unit, st=st)
            hi_val = _format_in_target_unit(hi_rep[2], target_unit, st=st)
            fentry = {
                "op": "range",
                "value": {"min": lo_val, "max": hi_val},
                "unit": (lo_val.get("unit") if is_quantity(lo_val) else lo_rep[3]) or target_unit,
                "governing_cases": sorted(set(lo_ids + hi_ids)),
                "min_cases": lo_ids,
                "max_cases": hi_ids,
                "min_tie": len(lo_ids) > 1,
                "max_tie": len(hi_ids) > 1,
                "tie": len(lo_ids) > 1 or len(hi_ids) > 1,
                "rel_tol": rel_tol,
                "complete": field_complete,
                "missing_cases": sorted(set(missing_cases)),
                "stale_cases": list(stale_cases),
                "provisional_cases": list(provisional_cases),
                "na_cases": list(na_cases),
            }
        outputs[field_name] = fentry
        field_hashes[field_name] = sha({"field": field_name, "entry": fentry, "membership_hash": mhash})

    unruled = add_unruled_outputs(
        st, binding, participating, outputs, field_hashes, mhash,
        missing_cases, stale_cases, provisional_cases, na_cases,
    )
    all_complete = complete and not unruled and all(e.get("complete") for e in outputs.values())
    if provisional_cases:
        status = "provisional"
    elif stale_cases or membership_stale:
        status = "stale"
    elif missing_cases or not all_complete:
        status = "incomplete"
    else:
        status = "complete"

    env_obj = {
        "binding_id": binding.get("id"),
        "case_set": cset_id,
        "membership_hash": eff_mhash,
        "case_set_membership_hash": mhash,
        "recorded_membership_hash": rec_mhash,
        "membership_stale": membership_stale,
        "member_count": len(members),
        "members": members,
        "participating_cases": participating,
        "na_cases": na_cases,
        "missing_cases": sorted(set(missing_cases)),
        "stale_cases": stale_cases,
        "provisional_cases": provisional_cases,
        "complete": all_complete,
        "status": status,
        "outputs": outputs,
        "field_hashes": field_hashes,
    }
    if unruled:
        env_obj["no_envelope_rule_fields"] = sorted(
            f for f, e in outputs.items() if e.get("reason") == "no_envelope_rule"
        )
        if not any(e.get("reason") != "no_envelope_rule" for e in outputs.values()):
            env_obj["reason"] = "no_envelope_rule"
    env_obj["envelope_hash"] = sha({
        "membership_hash": mhash,
        "status": status,
        "complete": all_complete,
        "field_hashes": field_hashes,
    })
    return env_obj
