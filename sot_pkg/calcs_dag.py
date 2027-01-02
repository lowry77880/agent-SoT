"""Calculation dependency DAG, binding freshness, inheritance, execution, and atomic simulate."""
import concurrent.futures
import copy
import json
import os
import re
import subprocess
import sys

from . import core
from .plugins import evaluate_invariants, get_calcs_dir
from .core import (
    HeadConflictError,
    PERMISSIONS,
    STATUSES,
    SchemaValidationError,
    SotError,
    _evidence,
    _get_path,
    canonical,
    check_expected_head,
    check_expected_subject_versions,
    enforce_leases,
    lease_diagnostics,
    respect_leases_enabled,
    log_write_lock,
    snapshot_path,
    write_snapshot,
    check_role,
    default_input_set,
    filter_warnings_since,
    load_events,
    now_iso,
    read_json,
    replay,
    resolve,
    resolve_head,
    rfc7396_merge,
    seal,
    sha,
)

def _match_calc_bindings(st, set_id, target, exclude_id=None):
    cross = "/" in target and "@" not in target
    if cross:
        req_set, _, req_target = target.partition("/")
        if req_set not in (st.get("input_sets") or {}):
            raise SotError(f"[INV-25.unknown_input_set] cross-input-set selector 'calc:{target}' references unknown input_set '{req_set}'")
        set_id, target = req_set, req_target
    norm = target.replace("-", "_")
    matches = []
    for bid, ob in st["bindings"].items():
        if bid == exclude_id or ob.get("retired") or ob.get("input_set") != set_id:
            continue
        ename = (ob.get("engine") or {}).get("name") or ""
        if bid == target or ename == target or ename.replace("-", "_") == norm:
            matches.append(ob)
    matches.sort(key=lambda x: x["id"])
    if cross:
        if not matches:
            raise SotError(f"[INV-25.unknown_calc_binding] cross-input-set selector 'calc:{set_id}/{target}' matched no active binding")
        if len(matches) > 1:
            raise SotError(f"[INV-25.ambiguous_selector] cross-input-set selector 'calc:{set_id}/{target}' is ambiguous: {[m['id'] for m in matches]}")
    return matches


def normalize_input_selector(sel):
    """Single canonical extractor for a binding input selector (string or dict)."""
    if isinstance(sel, str):
        return sel
    if isinstance(sel, dict):
        return str(sel.get("selector") or sel.get("id") or sel.get("entity") or "")
    return ""


def calc_dependencies(st, b):
    dep_ids, unresolved = [], []
    for sel in b.get("inputs") or []:
        s = normalize_input_selector(sel)
        if not s.startswith("calc:"):
            continue
        from .cases import parse_calc_selector
        _ps = parse_calc_selector(s)
        target = _ps["target"] if _ps else s[5:]
        if _ps and _ps.get("mode") is not None:
            _direct = (st.get("bindings") or {}).get(target)
            if isinstance(_direct, dict) and not _direct.get("retired") and _direct["id"] != b["id"]:
                matches = [_direct]
            else:
                _norm = target.replace("-", "_")
                matches = sorted(
                    [ob for bid, ob in (st.get("bindings") or {}).items()
                     if bid != b["id"] and not ob.get("retired") and ob.get("case_set")
                     and (((ob.get("engine") or {}).get("name") or "").replace("-", "_") == _norm)],
                    key=lambda x: x["id"],
                )
        else:
            matches = _match_calc_bindings(st, b["input_set"], target, exclude_id=b["id"])
        if not matches:
            unresolved.append(target)
        else:
            for m in matches:
                if m["id"] not in dep_ids:
                    dep_ids.append(m["id"])
    return dep_ids, unresolved


def select_inputs(snap, selectors, st=None, exclude_binding_id=None, current_case_id=None):
    from .set_bindings import evaluate_set_aggregate, is_set_query_selector, resolve_set_members
    ents = snap["entities"]
    picked = {}
    set_ents = st["entities"] if (st is not None and isinstance(st.get("entities"), dict)) else ents
    for idx, sel in enumerate(selectors or [{"selector": "*"}]):
        if isinstance(sel, str):
            sel = {"selector": sel}
        if is_set_query_selector(sel):
            res = resolve_set_members(set_ents, sel)
            norm = res["selector"]
            entry = {
                "selector": norm,
                "members": res["members"],
                "member_count": res["member_count"],
                "membership_hash": res["membership_hash"],
            }
            if norm.get("op"):
                entry["aggregate"] = evaluate_set_aggregate(set_ents, sel, st=st)
            picked[f"set:{idx}:{norm['kind']}"] = entry
            continue
        s = sel.get("selector") or sel.get("id") or sel.get("entity") or "*"
        fields = sel.get("fields")
        if s.startswith("calc:") or (st is not None and s in (st.get("bindings") or {})):
            if st is not None:
                from .cases_dag import select_multicase_calc_input
                _mc_hit = select_multicase_calc_input(st, snap, sel, exclude_binding_id=exclude_binding_id, current_case_id=current_case_id)
                if _mc_hit is not None:
                    picked[_mc_hit[0]] = _mc_hit[1]
                    continue
                target = s[5:] if s.startswith("calc:") else s
                for mb in _match_calc_bindings(st, snap["input_set"], target, exclude_id=exclude_binding_id):
                    res = mb.get("result")
                    res_val = {f: _get_path(res or {}, f) for f in fields} if fields else res
                    picked[f"calc:{mb['id']}"] = {
                        "binding_id": mb["id"],
                        "engine": mb.get("engine"),
                        "input_hash": mb.get("input_hash"),
                        "run_state": mb.get("run_state"),
                        "result": res_val,
                    }
            continue
        for eid, e in ents.items():
            ok = (s == "*" or s == eid or (s.startswith("kind:") and e["kind"] == s[5:]) or
                  (s.startswith("id:") and eid == s[3:]) or
                  (s.startswith("tag:") and s[4:] in (e.get("tags") or [])) or
                  (s == "requirements" and e["kind"] == "requirement"))
            if not ok:
                continue
            if fields:
                picked[eid] = {f: (_get_path(e, f) if _get_path(e, f) is not None else (_get_path(e.get("data") or {}, f) if not str(f).startswith("data.") else None)) for f in fields}
            elif exclude_binding_id and st is not None:
                from .governed_reads import is_governed_reads_active
                from .calc_qual import binding_own_output_fields
                _own_flds = binding_own_output_fields(st, exclude_binding_id).get(eid) or set()
                if is_governed_reads_active(st):
                    _edata = {k: v for k, v in (e.get("data") or {}).items() if k not in _own_flds and v is not None}
                    picked[eid] = {"data": _edata}
                else:
                    picked[eid] = {"version": e["version"], "data": e["data"]}
            else:
                picked[eid] = {"version": e["version"], "data": e["data"]}
            if e["kind"] == "requirement" and eid in snap["requirements"]:
                picked[eid]["resolved_requirements"] = {
                    k: v["effective"] for k, v in snap["requirements"][eid]["parameters"].items()}
    return {k: picked[k] for k in sorted(picked)}


def _expected_present(snap, dotted):
    eid, _, path = dotted.partition(":")
    e = snap["entities"].get(eid)
    return e is not None and (not path or _get_path(e["data"], path) is not None)


def compute_binding_input_hash(st, input_set, selectors, exclude_binding_id=None, read_mode=None, explicit=False):
    """Single canonical input-hash function shared by bind-calc, record-run, recompute, binding_state, check-stale, and validate."""
    from .governed_reads import is_governed_reads_active, resolve_store_state_for_mode
    eff_st = st
    if is_governed_reads_active(st):
        b_rm = read_mode or "governing"
        if st.get("_read_mode") != b_rm:
            cache = st.setdefault("_gr_mode_cache", {})
            if b_rm not in cache:
                cache[b_rm] = resolve_store_state_for_mode(st, read_mode=b_rm)
            eff_st = cache[b_rm]
    snap = resolve(eff_st, input_set)
    picked_snap = checked_select_inputs(snap, selectors, st=eff_st, exclude_binding_id=exclude_binding_id, explicit=explicit) if explicit else select_inputs(snap, selectors, st=eff_st, exclude_binding_id=exclude_binding_id)
    live_snap = resolve_head(eff_st)
    picked_live = select_inputs(live_snap, selectors, st=eff_st, exclude_binding_id=exclude_binding_id)
    cur_in = sha(picked_snap) if picked_snap or not picked_live else sha(picked_live)
    return cur_in, sha(picked_live), snap, eff_st


def binding_state(st, b, _seen=None):
    seen = set() if _seen is None else set(_seen)
    if b["id"] in seen:
        raise SotError(f"calc dependency cycle involving {b['id']}")
    seen.add(b["id"])
    from .cases_dag import is_multicase_binding, multicase_binding_state
    if not b.get("retired") and is_multicase_binding(b):
        return multicase_binding_state(st, b, _seen=seen)
    if b.get("retired"):
        return {
            "binding": b["id"], "input_set": b["input_set"], "engine": b["engine"],
            "run_state": b.get("run_state"), "status": b["status"], "freshness": "retired",
            "pinned_freshness": "retired", "live_freshness": "retired",
            "retired": True, "superseded_by": b.get("superseded_by"),
            "depends_on": [], "stale_upstream": [], "live_stale_upstream": [],
            "recorded_input_hash": b.get("input_hash"), "current_input_hash": b.get("input_hash"),
            "live_input_hash": b.get("input_hash"),
            "recorded_input_set_hash": b.get("input_set_hash"), "current_input_set_hash": b.get("input_set_hash"),
            "missing_expected_inputs": [],
        }
    from .governed_reads import is_governed_reads_active
    gr_active = is_governed_reads_active(st)
    cur_in, live_in, snap, eff_st = compute_binding_input_hash(st, b["input_set"], b["inputs"], exclude_binding_id=b["id"], read_mode=b.get("read_mode"))
    if gr_active and b.get("input_hash") and b["input_hash"] != cur_in:
        _leg_cur, _leg_live, _, _ = compute_binding_input_hash(st, b["input_set"], b["inputs"], exclude_binding_id=None, read_mode=b.get("read_mode"))
        if b["input_hash"] in (_leg_cur, _leg_live):
            cur_in = live_in = b["input_hash"]
    missing = [x for x in b.get("expects", []) if not _expected_present(snap, x)]
    dep_ids, unresolved = calc_dependencies(st, b)
    stale_upstream = []
    live_stale_upstream = []
    if not b.get("retired"):
        for did in dep_ids:
            dbs = binding_state(st, st["bindings"][did], _seen=seen)
            if dbs["freshness"] != "fresh":
                stale_upstream.append(did)
            if dbs.get("live_freshness") != "current":
                live_stale_upstream.append(did)
        for ut in unresolved:
            missing.append(f"calc:{ut}")
    if b.get("retired"):
        freshness = "retired"
        live_freshness = "retired"
    else:
        from .calc_qual import binding_calc_qual_state
        _cqs = binding_calc_qual_state(st, b)
        if (_cqs.get("withdrawn") or (gr_active and b.get("suspect"))):
            freshness = "suspect"
        elif _cqs.get("stale_on_adoption"):
            freshness = "stale"
        elif b.get("input_hash") and b["input_hash"] != cur_in:
            freshness = "stale"
        elif stale_upstream:
            freshness = "stale"
        elif b.get("run_state") != "complete":
            freshness = "unrun"
        elif b.get("suspect"):
            freshness = "suspect"
        else:
            freshness = "fresh"
        if b.get("run_state") != "complete":
            live_freshness = "unrun"
        elif (b.get("input_hash") and b["input_hash"] != live_in) or live_stale_upstream:
            live_freshness = "not_current"
        elif b.get("suspect"):
            live_freshness = "suspect"
        else:
            live_freshness = "current"
    from .set_bindings import is_set_query_selector
    has_set_q = any(is_set_query_selector(sel) for sel in (b.get("inputs") or []))
    out = {"binding": b["id"], "input_set": b["input_set"], "engine": b["engine"],
            "run_state": b.get("run_state"), "status": b["status"], "freshness": freshness,
            "pinned_freshness": freshness, "live_freshness": live_freshness,
            "retired": bool(b.get("retired")), "superseded_by": b.get("superseded_by"),
            "depends_on": dep_ids, "stale_upstream": stale_upstream,
            "live_stale_upstream": live_stale_upstream,
            "recorded_input_hash": b.get("input_hash"), "current_input_hash": cur_in,
            "live_input_hash": live_in,
            "recorded_input_set_hash": b.get("input_set_hash"), "current_input_set_hash": snap["input_set_hash"],
            "missing_expected_inputs": missing, "stale_on_adoption": bool(_cqs.get("stale_on_adoption")) if not b.get("retired") else False, "suspect": bool(b.get("suspect")), "suspect_reason": b.get("suspect_reason")}
    if has_set_q:
        is_set_stale = (freshness == "stale" and not stale_upstream)
        out["stale_set_membership"] = is_set_stale
        if is_set_stale:
            out["stale_reason"] = "stale_set_membership"
    if not b.get("retired") and _cqs:
        out["calc_qualification"] = _cqs
        out["provisional"] = bool(_cqs.get("provisional"))
        out["provisional_reasons"] = list(_cqs.get("provisional_reasons") or [])
        if _cqs.get("stale_on_adoption"):
            out["stale_on_adoption"] = True
            out["stale_reason"] = "calculator_version_adopted"
        if _cqs.get("withdrawn"):
            out["suspect"] = True
            out["suspect_reason"] = b.get("suspect_reason") or f"calculator {_cqs['calculator_id']}@{_cqs['calculator_version']} withdrawn"
    return out


# ---------------------------------------------------------------- materialize
def topo_levels_bindings(st, bindings_list):
    """Group bindings into deterministic topological DAG levels (independent within each level)."""
    tmap = {b["id"]: b for b in bindings_list}
    deps_map = {}
    for bid in sorted(tmap):
        deps, _ = calc_dependencies(st, tmap[bid])
        deps_map[bid] = {d for d in deps if d in tmap and d != bid}
    remaining = set(tmap.keys())
    levels = []
    while remaining:
        ready = sorted(bid for bid in remaining if not (deps_map[bid] & remaining))
        if not ready:
            raise SotError(f"calc dependency cycle involving {sorted(remaining)[0]}")
        levels.append([tmap[bid] for bid in ready])
        remaining -= set(ready)
    return levels


_topo_levels_bindings = topo_levels_bindings


def _topo_sort_bindings(st, bindings_list):
    return [b for lvl in topo_levels_bindings(st, bindings_list) for b in lvl]


def _resolve_workers(max_workers, count):
    if count <= 1:
        return 1
    if max_workers is not None and max_workers > 0:
        return min(max_workers, count)
    return min(max(1, min(os.cpu_count() or 4, 8)), count)


def _run_level_parallel(st, snap, level_bindings, fallback_calcs=None, max_workers=None):
    """Execute independent calc bindings in a DAG level concurrently, returning results in input order."""
    if not level_bindings:
        return []
    workers = _resolve_workers(max_workers, len(level_bindings))
    if workers <= 1:
        return [_execute_calc_script(st, snap, b, fallback_calcs=fallback_calcs) for b in level_bindings]
    results = [None] * len(level_bindings)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = {
            pool.submit(_execute_calc_script, st, snap, b, fallback_calcs): idx
            for idx, b in enumerate(level_bindings)
        }
        for fut in concurrent.futures.as_completed(futs):
            results[futs[fut]] = fut.result()
    return results


def _inherited_binding_id(parent_bid, parent_set_id, new_set_id, engine_name, existing_ids):
    p_sfx = parent_set_id.replace("-", "_")
    n_sfx = new_set_id.replace("-", "_")
    if parent_bid.endswith("." + p_sfx):
        cand = parent_bid[:-len(p_sfx)] + n_sfx
    elif engine_name:
        cand = f"calc.{engine_name.replace('-', '_')}.{n_sfx}"
    else:
        cand = f"{parent_bid}.{n_sfx}"
    if cand not in existing_ids:
        return cand
    i = 2
    while f"{cand}_{i}" in existing_ids:
        i += 1
    return f"{cand}_{i}"


def build_inherited_binding_events(st, parent_set_id, new_set_id, new_set_event_id,
                                   role, actor, rationale, timestamp, status="Preliminary"):
    """Build calc.bound events inheriting all active bindings from parent_set_id onto new_set_id."""
    parent_active = [b for b in st["bindings"].values()
                     if b["input_set"] == parent_set_id and not b.get("retired")]
    if not parent_active:
        return [], {}
    ordered = _topo_sort_bindings(st, parent_active)
    existing_ids = set(st["bindings"].keys())
    id_map = {}
    for pb in ordered:
        ename = (pb.get("engine") or {}).get("name") or ""
        cid = _inherited_binding_id(pb["id"], parent_set_id, new_set_id, ename, existing_ids)
        id_map[pb["id"]] = cid
        existing_ids.add(cid)
    snap = resolve(st, new_set_id)
    events_out = []
    for pb in ordered:
        cid = id_map[pb["id"]]
        new_inputs = []
        for sel in copy.deepcopy(pb.get("inputs") or []):
            s = sel.get("selector", "")
            if s.startswith("calc:"):
                tgt = s[5:]
                if tgt in id_map:
                    sel["selector"] = "calc:" + id_map[tgt]
            new_inputs.append(sel)
        eng = copy.deepcopy(pb.get("engine") or {})
        eng_ref = f"{eng.get('path') or eng.get('name')}@{eng.get('version')}"
        parents = []
        for pid in (new_set_event_id, pb["history"][-1] if pb.get("history") else None):
            if pid and pid not in parents:
                parents.append(pid)
        payload = {
            "purpose": pb.get("purpose", ""),
            "engine": eng,
            "inputs": new_inputs,
            "expects": copy.deepcopy(pb.get("expects") or []),
            "input_set_hash": snap["input_set_hash"],
            "input_hash": sha(select_inputs(snap, new_inputs, st=st, exclude_binding_id=cid)),
            "run_state": "pending_run",
            "result": None,
        }
        ev = {
            "type": "calc.bound",
            "subject": cid,
            "actor": actor,
            "role": role,
            "timestamp": timestamp,
            "rationale": f"{rationale} (inherited from {pb['id']} on {parent_set_id})",
            "evidence": [{"kind": "calc_spec", "ref": eng_ref, "note": f"inherited from {pb['id']}"}],
            "parents": parents,
            "input_set": new_set_id,
            "status": status,
            "payload": payload,
        }
        events_out.append(ev)
    return events_out, id_map



_PASS_KEY_RE = re.compile(
    r"^(pass|passes|passed|ok|compliant|overall_pass|overall_passes|is_compliant)$"
    r"|^(pass_|passes_|meets_|all_.*_pass|erv_meets_)"
    r"|(_passes$|_pass$|_passed$|_ok$|_compliant$|_consistent$)"
)
_FAIL_STATUS_VALS = {"fail", "failed", "error", "non_compliant", "non-compliant"}


def _extract_calc_failures(binding_id, engine_name, result):
    failures = []
    if not isinstance(result, dict):
        return failures
    summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
    def _detail_for(k):
        notes = []
        if "main_velocity_fps" in summary and "max_cold_velocity_fps" in summary:
            v, lim = summary["main_velocity_fps"], summary["max_cold_velocity_fps"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v > lim:
                notes.append(f"main_velocity_fps={v} > max_cold_velocity_fps={lim}")
        if "critical_branch_velocity_fps" in summary and "max_hot_velocity_fps" in summary:
            v, lim = summary["critical_branch_velocity_fps"], summary["max_hot_velocity_fps"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v > lim:
                notes.append(f"critical_branch_velocity_fps={v} > max_hot_velocity_fps={lim}")
        if "residual_pressure_psi" in summary and "min_residual_pressure_psi" in summary:
            v, lim = summary["residual_pressure_psi"], summary["min_residual_pressure_psi"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v < lim:
                notes.append(f"residual_pressure_psi={v} < min_residual_pressure_psi={lim}")
        for dk, dv in summary.items():
            if dk.endswith("_dcr") and isinstance(dv, (int, float)) and dv > 1.0:
                notes.append(f"{dk}={dv} > 1.0")
        return "; ".join(notes) if notes else f"{k}=False"
    for container_name, container in (("summary", summary), ("root", result)):
        for k, v in container.items():
            if container_name == "root" and k in ("summary", "details", "engine", "assumptions"):
                continue
            if isinstance(v, bool) and v is False and _PASS_KEY_RE.search(k):
                failures.append({
                    "binding": binding_id,
                    "engine": engine_name,
                    "field": k,
                    "value": v,
                    "detail": _detail_for(k),
                })
            elif isinstance(v, str) and k.lower() in ("status", "result_status", "verdict", "compliance"):
                if v.lower() in _FAIL_STATUS_VALS:
                    failures.append({
                        "binding": binding_id,
                        "engine": engine_name,
                        "field": k,
                        "value": v,
                        "detail": f"{k}={v}",
                    })
    return failures


def _normalize_sim_evidence(items, default_ref):
    out = []
    for it in items or []:
        if isinstance(it, str):
            out.extend(_evidence([it]))
        elif isinstance(it, dict) and it.get("kind") and it.get("ref"):
            out.append(it)
    return out or [{"kind": "statement", "ref": default_ref}]


def _entity_only_inputs_hash(snap, selectors):
    ent_sels = [s for s in (selectors or [{"selector": "*"}]) if not s.get("selector", "").startswith("calc:")]
    return sha(select_inputs(snap, ent_sels))


def _execute_calc_script(st, snap, b, fallback_calcs=None):
    calcs_dir, _ = get_calcs_dir()
    eng = b.get("engine") or {}
    epath = eng.get("path")
    script_abs = os.path.realpath(os.path.join(core.ROOT, epath)) if epath else None
    if script_abs and not script_abs.startswith(calcs_dir + os.sep):
        return None, None, f"script_not_in_calcs:{epath}"
    if not script_abs or not os.path.isfile(script_abs):
        from .cases_dag import _resolve_calculator_script
        script_abs = _resolve_calculator_script(st, eng.get("name"), calculator_id=b.get("calculator_id"), calculator_version=b.get("calculator_version"))
    if not script_abs or not os.path.isfile(script_abs):
        return None, None, "no_engine_path" if not epath else f"script_not_in_calcs:{epath}"
    calcs_ctx = dict(fallback_calcs or {})
    for ob in st["bindings"].values():
        if ob["id"] == b["id"] or ob.get("retired") or ob["input_set"] != b["input_set"] or ob.get("run_state") != "complete":
            continue
        entry = {"binding_id": ob["id"], "engine": ob.get("engine"), "input_hash": ob.get("input_hash"),
                 "status": ob.get("status"), "result": ob.get("result")}
        calcs_ctx[ob["id"]] = entry
        oname = (ob.get("engine") or {}).get("name")
        if oname:
            calcs_ctx[oname] = entry
            calcs_ctx[oname.replace("-", "_")] = entry
    from .quantities import QuantityError, build_unit_table, prepare_calc_inputs, tag_calc_outputs
    unit_table = build_unit_table(st)
    mdoc = {}
    mp = os.path.join(core.ROOT, "manifest.json")
    if os.path.isfile(mp):
        try:
            mdoc = core.read_json(mp)
        except Exception:
            mdoc = {}
    sel_inputs = checked_select_inputs(snap, b.get("inputs"), st=st, exclude_binding_id=b["id"])
    if b.get("inputs"):
        if not sel_inputs:
            return None, None, (
                f"[INV-24.missing_declared_inputs] binding '{b['id']}' declared inputs "
                f"{[s.get('selector') for s in (b.get('inputs') or [])]} but 0 inputs resolved"
            )
        for _sel in (b.get("inputs") or []):
            _sstr = _sel.get("selector") if isinstance(_sel, dict) else str(_sel)
            if _sstr and _sstr.startswith("calc:") and _sstr.endswith("@cases"):
                _val = sel_inputs.get(_sstr) or sel_inputs.get(_sstr[len("calc:"):].split("@", 1)[0])
                if isinstance(_val, dict) and (not _val or ("cases" in _val and not _val.get("cases"))):
                    return None, None, (
                        f"[INV-24.missing_declared_inputs] binding '{b['id']}' selector '{_sstr}' resolved 0 cases"
                    )
    snap_for_calc = dict(
        snap,
        calcs=calcs_ctx,
        inputs=sel_inputs,
        selected_inputs=sel_inputs,
        _deprecated_aliases={"selected_inputs": "inputs"},
    )
    if b.get("input_contracts"):
        try:
            snap_for_calc["typed_inputs"] = prepare_calc_inputs(
                snap, b["input_contracts"], unit_table=unit_table, mdoc=mdoc
            )
        except QuantityError as ex:
            return None, None, f"calc input contract error on {b['id']}: {ex}"
    proc = subprocess.run([sys.executable, script_abs], input=json.dumps(snap_for_calc, ensure_ascii=False),
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return None, None, f"external calc {epath} failed (exit {proc.returncode}): {proc.stderr.strip()}"
    result = json.loads(proc.stdout)
    if b.get("output_contract"):
        try:
            result = tag_calc_outputs(result, b["output_contract"], unit_table=unit_table)
        except QuantityError as ex:
            return None, None, f"calc output contract error on {b['id']}: {ex}"
    res_eng = result.get("engine") if isinstance(result, dict) else {}
    eng_name = (res_eng or {}).get("name") or eng.get("name") or b["id"]
    eng_ver = (res_eng or {}).get("version") or eng.get("version") or "0.0.0"
    return result, {"name": eng_name, "version": eng_ver, **({"path": epath} if epath else {})}, None


def _simulate_subjects(patch):
    """Subjects a simulate change-set would write (entities, revisions, bindings, new input set)."""
    out = []
    for key, fld in (("entities", "id"), ("revisions", "subject"), ("bindings", "id")):
        for item in patch.get(key) or []:
            if isinstance(item, dict) and item.get(fld):
                out.append(str(item[fld]))
    nis = patch.get("new_input_set")
    if isinstance(nis, dict) and nis.get("id"):
        out.append(str(nis["id"]))
    elif isinstance(nis, str) and nis:
        out.append(nis)
    return out


_SIM_LIST_KEYS = ("entities", "revisions", "bindings", "issues", "evidence")


def _simulate_shape_errors(patch):
    """Container-shape checks that must pass before run_simulate dereferences items."""
    if not isinstance(patch, dict):
        return [{"path": "$", "keyword": "type", "message": "patch must be a JSON object", "got": type(patch).__name__}]
    out = []
    for key in _SIM_LIST_KEYS:
        v = patch.get(key)
        if v is None:
            continue
        if not isinstance(v, list):
            out.append({"path": f"$.{key}", "keyword": "type", "message": f"'{key}' must be an array",
                        "got": type(v).__name__, "hint": f"Wrap items in a list: \"{key}\": [{{...}}]"})
            continue
        if key == "evidence":
            continue
        for i, item in enumerate(v):
            if not isinstance(item, dict):
                out.append({"path": f"$.{key}[{i}]", "keyword": "type", "message": f"'{key}' items must be objects",
                            "got": type(item).__name__})
    for key in ("new_input_set", "expected_subject_versions"):
        v = patch.get(key)
        if v is not None and not isinstance(v, (dict, str) if key == "new_input_set" else dict):
            out.append({"path": f"$.{key}", "keyword": "type", "message": f"'{key}' has the wrong type", "got": type(v).__name__})
    r = patch.get("role")
    if r is not None and not isinstance(r, str):
        out.append({"path": "$.role", "keyword": "type", "message": "'role' must be a string", "got": type(r).__name__})
    return out


# Re-exported from simulate.py for backward compatibility
from .simulate import (  # noqa: E402,F401
    _allowed_roles,
    run_simulate,
)


def checked_select_inputs(snap, selectors, st=None, exclude_binding_id=None, explicit=False):
    """Select calc inputs and reject any explicit selector that matches zero entities/bindings."""
    from .set_bindings import is_set_query_selector
    if explicit:
        for sel in (selectors or []):
            if not isinstance(sel, dict) or is_set_query_selector(sel):
                continue
            s = str(sel.get("selector") or "").strip()
            if s == "*":
                continue
            if not select_inputs(snap, [sel], st=st, exclude_binding_id=exclude_binding_id) and (
                st is None or not select_inputs(resolve_head(st), [sel], st=st, exclude_binding_id=exclude_binding_id)
            ):
                if s.startswith("calc:") and st is not None:
                    from .cases import parse_calc_selector
                    _ps = parse_calc_selector(s)
                    if _ps and _ps.get("mode") is None:
                        _tb = (st.get("bindings") or {}).get(_ps["target"])
                        if isinstance(_tb, dict) and _tb.get("case_set") and not _tb.get("retired"):
                            raise SotError(
                                f"[INV-25.ambiguous_selector] selector '{s}' targets multi-case binding '{_tb['id']}' "
                                "without specifying @envelope, @case:<id>, @cases, or @current"
                            )
                raise SotError(
                    f"bind-calc --input selector '{s}' resolved to 0 items "
                    "(valid syntax: '*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'requirements', 'calc:<binding_id>')"
                )
    picked = select_inputs(snap, selectors, st=st, exclude_binding_id=exclude_binding_id)
    if not picked and st is not None:
        live_picked = select_inputs(resolve_head(st), selectors, st=st, exclude_binding_id=exclude_binding_id)
        if live_picked:
            return live_picked
    return picked
