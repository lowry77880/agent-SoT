"""Multi-case binding hashing, freshness, selector resolution, and selective execution (§3.14, INV-25). Stdlib-only."""
import copy
import json
import os
import subprocess
import sys

from .calc_qual import binding_calc_qual_state, check_validity_envelope, resolve_calculator_version
from .cases import (
    apply_case_overlay,
    compute_binding_envelope,
    ensure_cases_state,
    is_cases_active,
    parse_calc_selector,
    resolve_case_id,
    resolve_case_set_members,
)
from .core import SotError, _get_path, resolve, resolve_head, sha
from .governed_reads import is_governed_reads_active, resolve_store_state_for_mode
from .plugins import get_calcs_dir


def is_multicase_binding(b):
    return isinstance(b, dict) and bool(b.get("case_set"))


def _resolve_base_snap_for_binding(st, b):
    eff_st = st
    b_rm = b.get("read_mode") or "governing"
    if is_governed_reads_active(st):
        if st.get("_read_mode") != b_rm:
            cache = st.setdefault("_gr_mode_cache", {})
            ckey = (b_rm, len(st.get("events") or ()), len(((st.get("cases") or {}).get("cases") or {})))
            if ckey not in cache:
                cache[ckey] = resolve_store_state_for_mode(st, read_mode=b_rm)
            eff_st = cache[ckey]
    snap = resolve(eff_st, b["input_set"])
    live = resolve_head(eff_st)
    merged_ents = {**live["entities"], **snap["entities"]}
    merged_snap = {**snap, "entities": merged_ents}
    return eff_st, merged_snap


def _case_snap(st, base_snap, case_id):
    ents = apply_case_overlay(st, base_snap["entities"], case_id)
    if ents is base_snap["entities"]:
        return {**base_snap, "operating_case": resolve_case_id(st, case_id)}
    return {
        "input_set": base_snap["input_set"],
        "entities": ents,
        "requirements": base_snap.get("requirements") or {},
        "operating_case": resolve_case_id(st, case_id),
    }


def compute_case_input_hash(st, b, case_id, base_eff_st=None, base_snap=None):
    """Compute field-scoped deterministic input hash for (binding, case_id) reusing select_inputs and sha()."""
    from .calcs_dag import select_inputs
    if base_eff_st is None or base_snap is None:
        base_eff_st, base_snap = _resolve_base_snap_for_binding(st, b)
    cid = resolve_case_id(st, case_id) or case_id
    csnap = _case_snap(st, base_snap, cid)
    picked = select_inputs(
        csnap,
        b.get("inputs"),
        st=base_eff_st,
        exclude_binding_id=b["id"],
        current_case_id=cid,
    )
    payload = {
        "case_id": cid,
        "inputs": picked,
        "code_sha256": b.get("code_sha256") or (b.get("engine") or {}).get("code_sha256"),
    }
    return sha(payload), picked, csnap


def select_multicase_calc_input(st, snap, sel, exclude_binding_id=None, current_case_id=None):
    """Resolve a multi-case calc: selector (@envelope, @case:<id>, @cases, @current) into (key, payload) or None."""
    s = sel if isinstance(sel, str) else (sel.get("selector") or sel.get("id") or sel.get("entity") or "")
    parsed = parse_calc_selector(s)
    if not parsed or parsed["mode"] is None:
        return None
    target = parsed["target"]
    mode = parsed["mode"]
    field = parsed["field"]
    fields = sel.get("fields") if isinstance(sel, dict) else None
    from .calcs_dag import _match_calc_bindings
    matches = _match_calc_bindings(st, snap["input_set"], target, exclude_id=exclude_binding_id)
    if not matches:
        # Multi-case @envelope/@case/@cases/@current resolve regardless of consumer input_set
        ob = (st.get("bindings") or {}).get(target)
        if isinstance(ob, dict) and not ob.get("retired") and ob["id"] != exclude_binding_id:
            matches = [ob]
        else:
            norm = target.replace("-", "_")
            matches = sorted(
                [b for bid, b in (st.get("bindings") or {}).items()
                 if bid != exclude_binding_id and not b.get("retired") and b.get("case_set")
                 and (((b.get("engine") or {}).get("name") or "").replace("-", "_") == norm)],
                key=lambda x: x["id"],
            )
    if len(matches) > 1:
        raise SotError(f"[INV-25.ambiguous_selector] multi-case selector '{s}' matches multiple bindings: {[m['id'] for m in matches]}")
    if not matches:
        raise SotError(f"[INV-25.unknown_case] multi-case selector '{s}' matches no active binding '{target}'")
    mb = matches[0]
    mst = multicase_binding_state(st, mb) if is_multicase_binding(mb) else None
    env = (mst or {}).get("envelope") or compute_binding_envelope(st, mb)

    if mode == "envelope":
        if field:
            fentry = (env.get("outputs") or {}).get(field)
            fhash = (env.get("field_hashes") or {}).get(field)
            return f"calc:{mb['id']}@envelope:{field}", {
                "binding_id": mb["id"],
                "selector_mode": "envelope",
                "field": field,
                "field_hash": fhash,
                "complete": bool(fentry.get("complete")) if isinstance(fentry, dict) else False,
                "value": fentry.get("value") if isinstance(fentry, dict) else None,
                "unit": fentry.get("unit") if isinstance(fentry, dict) else None,
                "governing_cases": fentry.get("governing_cases") if isinstance(fentry, dict) else [],
                "tie": bool(fentry.get("tie")) if isinstance(fentry, dict) else False,
            }
        outs = env.get("outputs") or {}
        if fields:
            outs = {f: outs.get(f) for f in fields}
        return f"calc:{mb['id']}@envelope", {
            "binding_id": mb["id"],
            "selector_mode": "envelope",
            "envelope_hash": env.get("envelope_hash"),
            "membership_hash": env.get("membership_hash"),
            "status": env.get("status"),
            "complete": env.get("complete"),
            "outputs": outs,
        }

    if mode == "cases":
        cr = mb.get("case_results") or {}
        members = (env or {}).get("members") or sorted(cr.keys())
        data = {}
        for cid in members:
            crun = cr.get(cid)
            if isinstance(crun, dict):
                res = crun.get("result")
                if fields and isinstance(res, dict):
                    res = {f: _get_path(res, f) for f in fields}
                data[cid] = {"case_input_hash": crun.get("case_input_hash"), "result": res}
        return f"calc:{mb['id']}@cases", {
            "binding_id": mb["id"],
            "selector_mode": "cases",
            "membership_hash": (env or {}).get("membership_hash"),
            "cases": data,
        }

    # mode == "case" or mode == "current"
    cid = resolve_case_id(st, parsed["case_id"]) if mode == "case" else (resolve_case_id(st, current_case_id) if current_case_id else None)
    crun = (mb.get("case_results") or {}).get(cid) if cid else None
    res = crun.get("result") if isinstance(crun, dict) else None
    if field and isinstance(res, dict):
        res_out = _get_path(res, field)
    elif fields and isinstance(res, dict):
        res_out = {f: _get_path(res, f) for f in fields}
    else:
        res_out = res
    key = f"calc:{mb['id']}@case:{cid}" + (f":{field}" if field else "")
    return key, {
        "binding_id": mb["id"],
        "selector_mode": mode,
        "case_id": cid,
        "case_input_hash": crun.get("case_input_hash") if isinstance(crun, dict) else None,
        "result": res_out,
    }


def multicase_binding_state(st, b, _seen=None):
    """Compute per-case freshness, per-case calc_qual validity, and derived envelope for a multi-case binding."""
    mem_info = resolve_case_set_members(st, b["case_set"])
    members = mem_info["members"]
    from .cases import effective_binding_membership_hash
    cur_mhash = effective_binding_membership_hash(st, b)
    rec_mhash = b.get("last_run_membership_hash")
    membership_stale = bool(rec_mhash and rec_mhash != cur_mhash)
    base_eff_st, base_snap = _resolve_base_snap_for_binding(st, b)
    cqs = binding_calc_qual_state(st, b)
    withdrawn = cqs.get("status") == "withdrawn"
    case_results = b.get("case_results") or {}
    cs = ensure_cases_state(st)
    na_map = {**((cs.get("na_dispositions") or {}).get(b["id"]) or {}), **(b.get("na_cases") or {})}

    case_freshness = {}
    case_details = {}
    for cid in members:
        if cid in na_map:
            case_freshness[cid] = "na"
            case_details[cid] = {"freshness": "na", "na": na_map[cid]}
            continue
        cur_h, _, _ = compute_case_input_hash(st, b, cid, base_eff_st=base_eff_st, base_snap=base_snap)
        crun = case_results.get(cid)
        if not isinstance(crun, dict) or crun.get("result") is None:
            case_freshness[cid] = "missing"
            case_details[cid] = {"freshness": "missing", "current_input_hash": cur_h}
            continue
        pinned_calc = b.get("code_sha256") or (b.get("engine") or {}).get("code_sha256")
        recorded_calc = crun.get("calculator_version_hash")
        if withdrawn:
            fstate = "suspect"
        elif (crun.get("case_input_hash") != cur_h
              or (pinned_calc and recorded_calc and recorded_calc != pinned_calc)
              or (crun.get("read_mode") or "governing") != (b.get("read_mode") or "governing")):
            fstate = "stale"
        else:
            fstate = "fresh"
        case_freshness[cid] = fstate
        case_details[cid] = {
            "freshness": fstate,
            "recorded_input_hash": crun.get("case_input_hash"),
            "current_input_hash": cur_h,
            "validity_envelope_check": crun.get("validity_envelope_check"),
            "provisional": bool(crun.get("provisional")),
            "read_mode": crun.get("read_mode"),
            "event_id": crun.get("event_id"),
        }

    env = compute_binding_envelope(st, b, case_freshness=case_freshness)
    any_stale = any(v == "stale" for v in case_freshness.values())
    any_missing = any(v == "missing" for v in case_freshness.values())
    if withdrawn:
        overall = "suspect"
    elif any_stale or any_missing or membership_stale:
        overall = "stale"
    else:
        overall = "fresh"

    return {
        "binding": b["id"],
        "input_set": b["input_set"],
        "case_set": b["case_set"],
        "engine": b["engine"],
        "run_state": b.get("run_state"),
        "status": b["status"],
        "freshness": overall,
        "pinned_freshness": overall,
        "live_freshness": overall,
        "recorded_input_hash": b.get("input_hash"),
        "current_input_hash": env.get("envelope_hash"),
        "live_input_hash": env.get("envelope_hash"),
        "retired": bool(b.get("retired")),
        "superseded_by": b.get("superseded_by"),
        "depends_on": [],
        "stale_upstream": [],
        "live_stale_upstream": [],
        "recorded_input_set_hash": b.get("input_set_hash"),
        "current_input_set_hash": base_snap.get("input_set_hash"),
        "recorded_membership_hash": rec_mhash,
        "current_membership_hash": cur_mhash,
        "membership_stale": membership_stale,
        "missing_expected_inputs": [],
        "stale_on_adoption": bool(cqs.get("stale_on_adoption")) if cqs else False,
        "suspect": bool(b.get("suspect")) or withdrawn,
        "suspect_reason": b.get("suspect_reason"),
        "provisional": bool((cqs or {}).get("provisional")) or bool(env.get("provisional_cases")),
        "provisional_reasons": list((cqs or {}).get("provisional_reasons") or []),
        "calc_qualification": cqs,
        "cases": case_details,
        "envelope": env,
    }


def _extract_flat_calc_inputs(picked):
    """Flatten picked entity data dicts into a single param dict for validity_envelope checking."""
    flat = {}
    for _, val in sorted((picked or {}).items()):
        if isinstance(val, dict):
            data = val.get("data") if isinstance(val.get("data"), dict) else val
            for k, v in data.items():
                if k not in flat:
                    flat[k] = v
    return flat


def execute_multicase_binding(st, b, only_cases=None, fallback_calcs=None):
    """Execute only stale/missing cases (or requested only_cases) for a multi-case binding.

    Returns list of run dicts suitable for a single atomic calc.case_run_recorded event payload.
    """
    mst = multicase_binding_state(st, b)
    base_eff_st, base_snap = _resolve_base_snap_for_binding(st, b)
    ename = (b.get("engine") or {}).get("name") or ""
    script = _resolve_calculator_script(st, ename, calculator_id=b.get("calculator_id"), calculator_version=b.get("calculator_version"))
    if not script:
        raise SotError(f"calc script not found for multi-case binding '{b['id']}' (engine='{ename}', calculator_id={b.get('calculator_id')!r})")

    want_cases = None
    if only_cases:
        want_cases = {resolve_case_id(st, c) or c for c in only_cases}

    # Resolve calculator validity envelope if qualified/registered (including adopted library versions)
    cver_rec = None
    if b.get("calculator_id"):
        cver_rec = resolve_calculator_version(st, b["calculator_id"], b.get("calculator_version"))
        if isinstance(cver_rec, dict) and not cver_rec.get("validity_envelope") and cver_rec.get("library_path"):
            try:
                from .calc_qual import resolve_library_store
                _lib_info = resolve_library_store(cver_rec.get("library_path"), cver_rec.get("library_store_id"))
                _lib_v = resolve_calculator_version(_lib_info.get("state"), b["calculator_id"], b.get("calculator_version") or cver_rec.get("version"))
                if isinstance(_lib_v, dict):
                    cver_rec = {**cver_rec, **_lib_v}
            except Exception:
                pass

    runs_out = []
    skipped_fresh = []
    for cid, cinfo in sorted((mst.get("cases") or {}).items()):
        if cinfo.get("freshness") == "na":
            continue
        if want_cases is not None and cid not in want_cases:
            continue
        if want_cases is None and cinfo.get("freshness") == "fresh":
            skipped_fresh.append(cid)
            continue
        cur_h, picked, _ = compute_case_input_hash(st, b, cid, base_eff_st=base_eff_st, base_snap=base_snap)
        if b.get("inputs") and not picked:
            raise SotError(
                f"[INV-25.missing_declared_inputs] multi-case binding '{b['id']}' case '{cid}' "
                f"resolved 0 declared inputs for selectors {[s.get('selector') for s in (b.get('inputs') or [])]}"
            )
        for _sel in (b.get("inputs") or []):
            _sstr = _sel.get("selector") if isinstance(_sel, dict) else str(_sel)
            if _sstr and _sstr.startswith("calc:") and _sstr.endswith("@cases"):
                _bid_ref = _sstr[len("calc:"):].split("@", 1)[0]
                _val = picked.get(_sstr) or picked.get(_bid_ref)
                if isinstance(_val, dict) and (not _val or ("cases" in _val and not _val.get("cases"))):
                    raise SotError(
                        f"[INV-25.missing_declared_inputs] multi-case binding '{b['id']}' case '{cid}' "
                        f"selector '{_sstr}' resolved 0 cases"
                    )
        proc_in = json.dumps({
            "binding_id": b["id"],
            "case_id": cid,
            "inputs": picked,
            "selected_inputs": picked,
            "_deprecated_aliases": {"selected_inputs": "inputs"},
        })
        p = subprocess.run([sys.executable, script], input=proc_in, text=True, capture_output=True)
        if p.returncode != 0:
            raise SotError(f"calc '{ename}' failed for case '{cid}': {p.stderr.strip() or p.stdout.strip()}")
        try:
            res = json.loads(p.stdout)
        except json.JSONDecodeError as exc:
            raise SotError(f"calc '{ename}' returned invalid JSON for case '{cid}': {exc}") from exc
        venv = {"in_envelope": True, "violations": []}
        flat_in = _extract_flat_calc_inputs(picked)
        if isinstance(cver_rec, dict) and cver_rec.get("validity_envelope"):
            venv = check_validity_envelope(cver_rec["validity_envelope"], flat_in, st=base_eff_st)
        rm = b.get("read_mode") or "governing"
        runs_out.append({
            "case_id": cid,
            "result": res,
            "case_input_hash": cur_h,
            "read_mode": rm,
            "calculator_version_hash": b.get("code_sha256") or (b.get("engine") or {}).get("code_sha256"),
            "validity_envelope_check": venv,
            "provisional": bool((not venv.get("in_envelope", True)) or rm == "head"),
            "run_state": "fresh",
        })
    return runs_out, skipped_fresh


_RULE_ENV_CACHE = {}


def _resolve_calculator_script(st, ename, calculator_id=None, calculator_version=None):
    """Resolve an executable Python script for a calculator from library store, version metadata, or store calcs_dir."""
    calcs_dir, _ = get_calcs_dir()
    short = ename[len("calculator:"):] if ename.startswith("calculator:") else ename
    cid = calculator_id or (ename if ename.startswith("calculator:") else None)
    search_dirs = []
    if cid:
        try:
            from .calc_qual import resolve_calculator_version, resolve_library_store
            vrec = resolve_calculator_version(st, cid, calculator_version)
            if isinstance(vrec, dict):
                for pk in ("code_path", "script_path", "entrypoint", "source_path"):
                    sp = vrec.get(pk)
                    if isinstance(sp, str) and os.path.isfile(sp):
                        return sp
            lib_path = (vrec.get("library_path") if isinstance(vrec, dict) else None) or os.environ.get("SOT_CALC_LIBRARY_PATH")
            if isinstance(lib_path, str) and lib_path and os.path.isdir(lib_path):
                search_dirs.extend([
                    os.path.join(lib_path, "calcs"),
                    os.path.join(lib_path, "calculators"),
                    lib_path,
                ])
        except Exception:
            pass
    search_dirs.append(calcs_dir)
    names = [short, short.replace("-", "_"), short.replace("_", "-")]
    if ename != short:
        names.extend([ename, ename.replace("-", "_")])
    for d in search_dirs:
        if not d or not os.path.isdir(d):
            continue
        for nm in names:
            cand = os.path.join(d, nm if nm.endswith(".py") else f"{nm}.py")
            if os.path.isfile(cand):
                return cand
    return None


def evaluate_rule_envelope(st, binding, field_name, rule, participating, case_results):
    """Deterministically evaluate a qualified op:'rule' envelope calculator over participating case results."""
    if not isinstance(rule, dict) or not participating:
        return None, None
    rule_calc_id = rule.get("rule_calc") or rule.get("calculator_id") or rule.get("calculator")
    rule_ver = rule.get("calculator_version") or rule.get("version")
    if not rule_calc_id:
        return None, None
    from .calc_qual import resolve_calculator_version
    from .quantities import build_unit_table, convert_quantity, is_quantity, normalize_quantity_dict
    if "@" in str(rule_calc_id) and not rule_ver:
        rule_calc_id, rule_ver = str(rule_calc_id).split("@", 1)
    vrec = resolve_calculator_version(st, rule_calc_id, rule_ver)
    lib_candidates = []
    if isinstance(vrec, dict) and vrec.get("library_path"):
        lib_candidates.append((vrec.get("library_path"), vrec.get("library_store_id")))
    for _ad in ((st.get("v3_calc_qual") or {}).get("adoptions") or {}).values():
        if isinstance(_ad, dict) and _ad.get("library_path"):
            lib_candidates.append((_ad.get("library_path"), _ad.get("library_store_id")))
    for _cv in ((st.get("v3_calc_qual") or {}).get("versions") or {}).values():
        if isinstance(_cv, dict) and _cv.get("library_path"):
            lib_candidates.append((_cv.get("library_path"), _cv.get("library_store_id")))
    _env_lib = os.environ.get("SOT_CALC_LIBRARY_PATH")
    if _env_lib:
        lib_candidates.append((_env_lib, None))
    resolved_lib_path = (vrec or {}).get("library_path") if isinstance(vrec, dict) else None
    if not isinstance(vrec, dict) or str(vrec.get("status") or "").lower() != "qualified":
        from .calc_qual import resolve_library_store
        seen_libs = set()
        for _lp, _lsid in lib_candidates:
            if not _lp or _lp in seen_libs:
                continue
            seen_libs.add(_lp)
            try:
                _lib_info = resolve_library_store(_lp, _lsid)
                _lib_v = resolve_calculator_version(_lib_info.get("state"), rule_calc_id, rule_ver or ((vrec or {}).get("version") if isinstance(vrec, dict) else None))
                if isinstance(_lib_v, dict) and str(_lib_v.get("status") or "").lower() == "qualified":
                    vrec = {**(vrec if isinstance(vrec, dict) else {}), **_lib_v, "library_path": _lp}
                    resolved_lib_path = _lp
                    break
            except Exception:
                continue
    if not isinstance(vrec, dict) or str(vrec.get("status") or "").lower() not in ("qualified", "deprecated"):
        return None, None
    script = _resolve_calculator_script(st, str(rule_calc_id), calculator_id=str(rule_calc_id), calculator_version=rule_ver or vrec.get("version"))
    if not script and resolved_lib_path:
        short_nm = str(rule_calc_id).split(":", 1)[-1]
        for _sub in ("calcs", "calculators", ""):
            for _nm in (short_nm, short_nm.replace("-", "_"), short_nm.replace("_", "-")):
                _cand = os.path.join(resolved_lib_path, _sub, f"{_nm}.py") if _sub else os.path.join(resolved_lib_path, f"{_nm}.py")
                if os.path.isfile(_cand):
                    script = _cand
                    break
            if script:
                break
    if not script:
        return None, None
    case_payload = {cid: (case_results.get(cid) or {}).get("result") for cid in participating}
    case_inputs = {cid: (case_results.get(cid) or {}).get("calc_inputs") or {} for cid in participating}
    target_unit = rule.get("unit")
    ut = build_unit_table(st) if isinstance(st, dict) else None
    per_case_vals = {}
    values_list = []
    for cid in participating:
        raw_res = case_payload.get(cid)
        fv = _get_path(raw_res, field_name) if isinstance(raw_res, dict) else None
        if fv is None:
            continue
        fv_norm = normalize_quantity_dict(fv)
        if target_unit and is_quantity(fv_norm) and fv_norm.get("unit") != target_unit:
            try:
                fv_norm = convert_quantity(fv_norm, target_unit, unit_table=ut)
            except Exception:
                pass
        per_case_vals[cid] = fv_norm
        values_list.append(fv_norm)
    req_obj = {
        "binding_id": binding.get("id"),
        "field": field_name,
        "rule": rule,
        "values": values_list,
        "per_case_values": per_case_vals,
        "cases": case_payload,
        "case_results": case_payload,
        "inputs": {
            "values": values_list,
            "per_case_values": per_case_vals,
            "cases": case_payload,
            "case_inputs": case_inputs,
        },
        "case_inputs": case_inputs,
        "participating_cases": list(participating),
    }
    ckey = (str(rule_calc_id), str(vrec.get("version") or ""), str(vrec.get("code_sha256") or ""), sha(req_obj))
    if ckey in _RULE_ENV_CACHE:
        return _RULE_ENV_CACHE[ckey]
    p = subprocess.run([sys.executable, script], input=json.dumps(req_obj), text=True, capture_output=True)
    if p.returncode != 0:
        return None, None
    try:
        raw_out = json.loads(p.stdout)
    except json.JSONDecodeError:
        return None, None
    gov = None
    val = raw_out
    if isinstance(raw_out, dict):
        if isinstance(raw_out.get("governing_cases"), list):
            gov = sorted(str(x) for x in raw_out["governing_cases"])
        if field_name in raw_out:
            val = raw_out[field_name]
        elif "value" in raw_out and "unit" not in raw_out:
            val = raw_out["value"]
        elif "result" in raw_out and "unit" not in raw_out:
            val = raw_out["result"]
        elif not is_quantity(normalize_quantity_dict(raw_out)):
            data_keys = [k for k in raw_out if k not in ("governing_cases", "unit", "tie", "complete")]
            if len(data_keys) == 1:
                val = raw_out[data_keys[0]]
    val = normalize_quantity_dict(val)
    if isinstance(val, (int, float)) and not isinstance(val, bool) and target_unit:
        val = {"v": float(val), "unit": target_unit}
    if target_unit and is_quantity(val) and val.get("unit") != target_unit:
        try:
            ut = build_unit_table(st)
            val = convert_quantity(val, target_unit, unit_table=ut)
        except Exception:
            return None, None
    _RULE_ENV_CACHE[ckey] = (val, gov)
    return val, gov


def resolve_multicase_selector_read(st, selector, input_set=None, *, read_mode=None):
    """Single canonical read-side resolver for calc:<id>@case:... / @envelope:... targets honoring baseline:/governing/head."""
    from .governed_reads import (
        _get_baseline_state,
        active_acceptances_for,
        ensure_gr_state,
        is_governed_reads_active,
        parse_read_mode,
    )
    from .cases import parse_calc_selector, resolve_case_id

    rm_raw = str(read_mode or "").strip()
    eff_st = st
    bmeta = None
    if rm_raw.startswith("baseline:"):
        bid = rm_raw[len("baseline:"):].strip()
        eff_st, bmeta = _get_baseline_state(st, bid)
        snap = {"input_set": input_set or eff_st.get("default_input_set")}
        hit = select_multicase_calc_input(eff_st, snap, selector)
        if not hit:
            from .governed_reads_envelope import absent_from_baseline_record
            return absent_from_baseline_record(selector, bid, bmeta)
        key, payload = hit
        return {
            "selector": selector,
            "key": key,
            "value": payload,
            "read_mode": f"baseline:{bid}",
            "baseline_id": bid,
            "governing_source": {
                "kind": "baseline",
                "id": bid,
                "event_id": (bmeta or {}).get("event_id"),
                "seq": (bmeta or {}).get("event_seq"),
                "state_hash": (bmeta or {}).get("state_hash"),
            },
        }

    snap = {"input_set": input_set or st.get("default_input_set")}
    hit = select_multicase_calc_input(st, snap, selector)
    if not hit:
        raise SotError(f"[INV-25.unknown_case] selector '{selector}' did not match a multi-case binding")
    key, payload = hit
    out = {"selector": selector, "key": key, "value": payload}
    if not is_governed_reads_active(st):
        return out

    mode = parse_read_mode(read_mode, st=st)
    out["read_mode"] = mode
    parsed = parse_calc_selector(selector)
    target_bid = parsed.get("target") if isinstance(parsed, dict) else None
    sel_mode = parsed.get("mode") if isinstance(parsed, dict) else None
    gr = ensure_gr_state(st)
    is_accepted = False
    if target_bid and sel_mode == "case":
        cid = resolve_case_id(st, parsed.get("case_id")) or parsed.get("case_id")
        is_accepted = bool(active_acceptances_for(gr, target_bid, "result", op_case=cid))
    elif target_bid and sel_mode == "envelope":
        is_accepted = bool(active_acceptances_for(gr, target_bid, "envelope", op_case="@envelope"))
    else:
        is_accepted = bool(active_acceptances_for(gr, target_bid, "envelope", op_case="@envelope")) if target_bid else True

    if mode == "governing" and not is_accepted:
        out["value"] = None
        out["status"] = "candidate-only"
        out["inline_status"] = "candidate-only"
        out["inline_statuses"] = ["candidate-only"]
        out["pending_proposals"] = [{"selector": selector, "value": payload}]
        out["pending_proposals_count"] = 1
        out["root_causes"] = [{
            "kind": "candidate_only",
            "id": selector,
            "reason": f"no accepted governing value yet for '{selector}'",
        }]
        return out

    if mode == "head" and not is_accepted:
        out["provisional"] = True
        out["status"] = "provisional"
        out["inline_status"] = "provisional"
        out["inline_statuses"] = ["provisional"]
        out["root_causes"] = [{
            "kind": "unaccepted_head",
            "id": selector,
            "reason": f"head value for '{selector}' has not been accepted as governing",
        }]
        return out

    return out


def binding_as_governed_entity(st, binding_id, operating_case=None):
    """Synthesize a governed-read entity view for a calculation binding (single-case or multi-case)."""
    bnd = (st.get("bindings") or {}).get(binding_id)
    if not isinstance(bnd, dict):
        return None
    bdata = {}
    if bnd.get("case_set"):
        from .cases import compute_binding_envelope, resolve_case_id
        env = compute_binding_envelope(st, bnd)
        bdata["envelope"] = env.get("outputs") or {}
        for ef, eo in (env.get("outputs") or {}).items():
            bdata[f"envelope:{ef}"] = eo.get("value") if isinstance(eo, dict) else eo
        cid = resolve_case_id(st, operating_case) if operating_case and operating_case != "@envelope" else None
        cr = ((bnd.get("case_results") or {}).get(cid) or {}).get("result") if cid else None
        if isinstance(cr, dict):
            bdata.update(cr)
            bdata["result"] = cr
    elif isinstance(bnd.get("result"), dict):
        bdata.update(bnd["result"])
        bdata["result"] = bnd["result"]
    return {
        "id": binding_id,
        "kind": "calc_binding",
        "version": len(bnd.get("history") or []) or 1,
        "status": bnd.get("status") or "Calculated",
        "data": bdata,
    }
