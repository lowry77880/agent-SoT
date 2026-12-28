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
    rfc7396_merge,
    seal,
    sha,
)

def _match_calc_bindings(st, set_id, target, exclude_id=None):
    norm = target.replace("-", "_")
    matches = []
    for bid, ob in st["bindings"].items():
        if bid == exclude_id or ob.get("retired") or ob.get("input_set") != set_id:
            continue
        ename = (ob.get("engine") or {}).get("name") or ""
        if bid == target or ename == target or ename.replace("-", "_") == norm:
            matches.append(ob)
    matches.sort(key=lambda x: x["id"])
    return matches


def calc_dependencies(st, b):
    dep_ids, unresolved = [], []
    for sel in b.get("inputs") or []:
        s = sel.get("selector", "")
        if not s.startswith("calc:"):
            continue
        target = s[5:]
        matches = _match_calc_bindings(st, b["input_set"], target, exclude_id=b["id"])
        if not matches:
            unresolved.append(target)
        else:
            for m in matches:
                if m["id"] not in dep_ids:
                    dep_ids.append(m["id"])
    return dep_ids, unresolved


def select_inputs(snap, selectors, st=None, exclude_binding_id=None):
    ents = snap["entities"]
    picked = {}
    for sel in selectors or [{"selector": "*"}]:
        s = sel.get("selector", "*")
        fields = sel.get("fields")
        if s.startswith("calc:"):
            if st is not None:
                target = s[5:]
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
            ok = (s == "*" or (s.startswith("kind:") and e["kind"] == s[5:]) or
                  (s.startswith("id:") and eid == s[3:]) or
                  (s.startswith("tag:") and s[4:] in (e.get("tags") or [])) or
                  (s == "requirements" and e["kind"] == "requirement"))
            if not ok:
                continue
            picked[eid] = {f: _get_path(e, f) for f in fields} if fields else {"version": e["version"], "data": e["data"]}
            if e["kind"] == "requirement" and eid in snap["requirements"]:
                picked[eid]["resolved_requirements"] = {
                    k: v["effective"] for k, v in snap["requirements"][eid]["parameters"].items()}
    return {k: picked[k] for k in sorted(picked)}


def _expected_present(snap, dotted):
    eid, _, path = dotted.partition(":")
    e = snap["entities"].get(eid)
    return e is not None and (not path or _get_path(e["data"], path) is not None)


def binding_state(st, b, _seen=None):
    seen = set() if _seen is None else set(_seen)
    if b["id"] in seen:
        raise SotError(f"calc dependency cycle involving {b['id']}")
    seen.add(b["id"])
    if b.get("retired"):
        return {
            "binding": b["id"], "input_set": b["input_set"], "engine": b["engine"],
            "run_state": b.get("run_state"), "status": b["status"], "freshness": "retired",
            "retired": True, "superseded_by": b.get("superseded_by"),
            "depends_on": [], "stale_upstream": [],
            "recorded_input_hash": b.get("input_hash"), "current_input_hash": b.get("input_hash"),
            "recorded_input_set_hash": b.get("input_set_hash"), "current_input_set_hash": b.get("input_set_hash"),
            "missing_expected_inputs": [],
        }
    snap = resolve(st, b["input_set"])
    cur_in = sha(select_inputs(snap, b["inputs"], st=st, exclude_binding_id=b["id"]))
    missing = [x for x in b.get("expects", []) if not _expected_present(snap, x)]
    dep_ids, unresolved = calc_dependencies(st, b)
    stale_upstream = []
    if not b.get("retired"):
        for did in dep_ids:
            dbs = binding_state(st, st["bindings"][did], _seen=seen)
            if dbs["freshness"] != "fresh":
                stale_upstream.append(did)
        for ut in unresolved:
            missing.append(f"calc:{ut}")
    if b.get("retired"):
        freshness = "retired"
    elif b.get("input_hash") and b["input_hash"] != cur_in:
        freshness = "stale"
    elif stale_upstream:
        freshness = "stale"
    elif b.get("run_state") != "complete":
        freshness = "unrun"
    else:
        freshness = "fresh"
    return {"binding": b["id"], "input_set": b["input_set"], "engine": b["engine"],
            "run_state": b.get("run_state"), "status": b["status"], "freshness": freshness,
            "retired": bool(b.get("retired")), "superseded_by": b.get("superseded_by"),
            "depends_on": dep_ids, "stale_upstream": stale_upstream,
            "recorded_input_hash": b.get("input_hash"), "current_input_hash": cur_in,
            "recorded_input_set_hash": b.get("input_set_hash"), "current_input_set_hash": snap["input_set_hash"],
            "missing_expected_inputs": missing}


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
    if not epath:
        return None, None, "no_engine_path"
    script_abs = os.path.realpath(os.path.join(core.ROOT, epath))
    if not script_abs.startswith(calcs_dir + os.sep) or not os.path.isfile(script_abs):
        return None, None, f"script_not_in_calcs:{epath}"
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
    snap_for_calc = dict(snap, calcs=calcs_ctx)
    proc = subprocess.run([sys.executable, script_abs], input=json.dumps(snap_for_calc, ensure_ascii=False),
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return None, None, f"external calc {epath} failed (exit {proc.returncode}): {proc.stderr.strip()}"
    result = json.loads(proc.stdout)
    res_eng = result.get("engine") if isinstance(result, dict) else {}
    eng_name = (res_eng or {}).get("name") or eng.get("name") or b["id"]
    eng_ver = (res_eng or {}).get("version") or eng.get("version") or "0.0.0"
    return result, {"name": eng_name, "version": eng_ver, "path": epath}, None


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


def _allowed_roles():
    """Roles accepted by simulate: manifest roles + generic roles + system (dynamic, domain-neutral)."""
    from .core import GENERIC_ROLES, manifest
    roles = list(manifest().get("roles") or [])
    return roles + [r for r in list(GENERIC_ROLES) + ["system"] if r not in roles]


def run_simulate(patch, cli_role=None, commit=False, allow_warnings=False, expected_head=None, expected_subject_versions=None, max_workers=None, respect_leases=False):
    from .schema_check import _schema_dir, validate, validate_event_schema, validate_json_schema
    from .views import materialize
    """Evaluate a structured JSON change-set in memory; commit atomically only if clean."""
    schema_errors = []
    sim_schema_path = os.path.join(_schema_dir(), "simulate.schema.json")
    if os.path.isfile(sim_schema_path):
        vs = validate_json_schema(patch, read_json(sim_schema_path), "$")
        if vs:
            schema_errors.extend(vs)
    pre = _simulate_shape_errors(patch)
    if pre:
        # Structural violations (wrong container types) fail closed before any field access.
        seen = {e.get("path") for e in schema_errors}
        schema_errors.extend(e for e in pre if e["path"] not in seen)
        return {"ok": False, "committed": False, "rebased": False, "pre_validation": True,
                "error": "patch failed simulate.schema.json structural pre-validation",
                "schema_errors": schema_errors}

    base_events = load_events()
    eff_expected_head = expected_head or (patch.get("expected_head") if isinstance(patch, dict) else None)
    check_expected_head(base_events, eff_expected_head)
    base_head_hash = base_events[-1]["hash"] if base_events else None
    base_head_id = base_events[-1]["event_id"] if base_events else None
    base_st = replay(base_events)
    eff_expected_subjects = {}
    if isinstance(patch, dict):
        if isinstance(patch.get("expected_subject_versions"), dict):
            for k, v in patch["expected_subject_versions"].items():
                if v is not None:
                    eff_expected_subjects[str(k)] = int(v)
        for rev in (patch.get("revisions") or []):
            if isinstance(rev, dict) and rev.get("subject") and rev.get("expected_version") is not None:
                eff_expected_subjects[str(rev["subject"])] = int(rev["expected_version"])
    if expected_subject_versions:
        for k, v in expected_subject_versions.items():
            if v is not None:
                eff_expected_subjects[str(k)] = int(v)
    if eff_expected_subjects:
        check_expected_subject_versions(base_st, eff_expected_subjects)

    role = cli_role or patch.get("role")
    if not role:
        raise SotError("simulate requires 'role' in patch JSON or --role on CLI")
    if role not in _allowed_roles():
        raise SotError(f"unknown role '{role}' for this store. Known roles: {', '.join(_allowed_roles())}")
    check_role(role, "propose")
    actor = patch.get("actor") or f"{role}.agent"
    leases_enforced = respect_leases_enabled(respect_leases or patch.get("respect_leases"))
    if leases_enforced:
        enforce_leases(_simulate_subjects(patch), actor)
    lease_diag = lease_diagnostics(_simulate_subjects(patch), actor, leases_enforced)
    rationale = str(patch.get("rationale") or "").strip()
    if not rationale:
        schema_errors.append({"path": "$.rationale", "keyword": "required", "message": "rationale is required"})
        rationale = "(missing rationale)"

    base_set_req = patch.get("base_input_set") or "default"
    base_set_id = default_input_set(base_st) if base_set_req == "default" else base_set_req
    if base_set_id not in base_st["input_sets"]:
        raise SotError(f"unknown base_input_set '{base_set_id}'")
    base_snap = resolve(base_st, base_set_id)

    new_is_spec = patch.get("new_input_set")
    promote_default = bool(patch.get("promote_default", False))
    if isinstance(new_is_spec, dict) and new_is_spec.get("promote_default"):
        promote_default = True
    recompute_affected = bool(patch.get("recompute_affected", True))
    recompute_all = bool(patch.get("recompute_all", False))

    if promote_default:
        check_role(role, "promote")

    ts = now_iso()
    base_ev_evidence = _normalize_sim_evidence(patch.get("evidence"), f"simulate:{base_set_id}")
    cand_events = list(base_events)
    new_sealed = []

    def _stage(ev_body):
        s = seal(ev_body, cand_events[-1] if cand_events else None)
        try:
            validate_event_schema(s)
        except SchemaValidationError as ex:
            for v in ex.violations:
                schema_errors.append(dict(v, event_id=s["event_id"], event_type=s.get("type")))
        cand_events.append(s)
        new_sealed.append(s)
        return s

    touched_entities = {}
    for ent in patch.get("entities") or []:
        sid = ent.get("subject")
        st_val = ent.get("status", "Preliminary")
        if st_val == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        etype = ent.get("type") or {"requirement": "requirement.defined", "project": "project.defined",
                                    "decision": "decision.recorded"}.get(ent.get("kind"), "entity.created")
        pl = {"kind": ent.get("kind"), "data": ent.get("data", {})}
        for opt in ("title", "refs", "tags"):
            if opt in ent and ent[opt] is not None:
                pl[opt] = ent[opt]
        s = _stage({
            "type": etype, "subject": sid, "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence, "parents": [],
            "input_set": None, "status": st_val, "payload": pl,
        })
        touched_entities[sid] = (1, s["event_id"])

    sim_st = replay(cand_events)
    for rev in patch.get("revisions") or []:
        sid = rev.get("subject")
        st_val = rev.get("status", "Preliminary")
        if st_val == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        prev_e = sim_st["entities"].get(sid)
        parents = [prev_e["history"][-1]] if prev_e and prev_e.get("history") else []
        raw_rev_data = rev.get("data", {})
        if prev_e and isinstance(raw_rev_data, dict):
            merged_rev_data = {}
            prev_data = prev_e.get("data") or {}
            for rk, rv in raw_rev_data.items():
                if isinstance(rv, dict) and isinstance(prev_data.get(rk), dict):
                    merged_rev_data[rk] = rfc7396_merge(prev_data[rk], rv)
                else:
                    merged_rev_data[rk] = copy.deepcopy(rv)
        else:
            merged_rev_data = copy.deepcopy(raw_rev_data)
        pl = {"data": merged_rev_data}
        for opt in ("title", "refs", "tags"):
            if opt in rev and rev[opt] is not None:
                pl[opt] = rev[opt]
        s = _stage({
            "type": "entity.revised", "subject": sid, "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence, "parents": parents,
            "input_set": None, "status": st_val, "payload": pl,
        })
        next_ver = (prev_e["version"] + 1) if prev_e else 1
        touched_entities[sid] = (next_ver, s["event_id"])
        sim_st = replay(cand_events)

    ephemeral_set = False
    parent_to_child = {}
    retire_parent_bindings = False
    if isinstance(new_is_spec, dict):
        target_set_id = new_is_spec["id"]
        ext = new_is_spec.get("extends", base_set_id)
        if ext == "default":
            ext = base_set_id
        inherit_bindings = new_is_spec.get("inherit_bindings", bool(ext))
        retire_parent_bindings = bool(new_is_spec.get("retire_parent_bindings", False))
        members = new_is_spec.get("members")
        if ext:
            if members is None or members == "*":
                members = {eid: ver for eid, (ver, _) in touched_entities.items()} if touched_entities else "*"
            elif isinstance(members, dict):
                merged = dict(members)
                for eid, (ver, _) in touched_entities.items():
                    merged.setdefault(eid, ver)
                members = merged
        elif members is None:
            members = "*"
        is_parents = []
        if ext and ext in sim_st["input_sets"]:
            is_parents.append(sim_st["input_sets"][ext]["event_id"])
        for _, eid_ev in touched_entities.values():
            if eid_ev not in is_parents:
                is_parents.append(eid_ev)
        is_status = new_is_spec.get("status", "Preliminary")
        if is_status == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        is_ev = _stage({
            "type": "input_set.defined",
            "subject": target_set_id,
            "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence,
            "parents": is_parents, "input_set": None, "status": is_status,
            "payload": {
                "kind": new_is_spec.get("kind", "scenario"),
                "title": new_is_spec.get("title", target_set_id),
                "description": new_is_spec.get("description", ""),
                "extends": ext,
                "members": members,
                "overrides": new_is_spec.get("overrides", {}),
            },
        })
        sim_st = replay(cand_events)
        if inherit_bindings and ext and ext in sim_st["input_sets"]:
            check_role(role, "bind-calc")
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_st, ext, target_set_id, is_ev["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                _stage(iev)
            sim_st = replay(cand_events)
    else:
        target_set_id = base_set_id
        if touched_entities:
            ephemeral_set = True
            eval_set_id = f"__sim_{base_set_id}"
            sim_eval_events = list(cand_events)
            eph_is = seal({
                "type": "input_set.defined", "subject": eval_set_id,
                "actor": actor, "role": role, "timestamp": ts,
                "rationale": rationale, "evidence": base_ev_evidence,
                "parents": [base_st["input_sets"][base_set_id]["event_id"]],
                "input_set": None, "status": "Preliminary",
                "payload": {
                    "kind": "scenario", "title": eval_set_id, "description": "ephemeral simulation set",
                    "extends": base_set_id,
                    "members": {eid: ver for eid, (ver, _) in touched_entities.items()},
                    "overrides": {},
                },
            }, sim_eval_events[-1] if sim_eval_events else None)
            sim_eval_events.append(eph_is)
            sim_eval_st = replay(sim_eval_events)
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_eval_st, base_set_id, eval_set_id, eph_is["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                sim_eval_events.append(seal(iev, sim_eval_events[-1]))
            sim_eval_st = replay(sim_eval_events)
        else:
            eval_set_id = base_set_id
            sim_eval_st = sim_st

    if not ephemeral_set:
        eval_set_id = target_set_id
        sim_eval_st = sim_st

    target_snap = resolve(sim_eval_st, eval_set_id) if eval_set_id in sim_eval_st["input_sets"] else base_snap

    new_binding_ids = set()
    for bspec in patch.get("bindings") or []:
        check_role(role, "bind-calc")
        bid = bspec["id"]
        b_status = bspec.get("status", "Preliminary")
        if b_status == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        raw_inputs = bspec.get("inputs") or []
        norm_inputs = []
        for inp in raw_inputs:
            if isinstance(inp, str):
                norm_inputs.append({"selector": inp})
            elif isinstance(inp, dict):
                norm_inputs.append(inp)
        eng_path = bspec.get("path")
        if not eng_path:
            cand_rel = f"calcs/{bspec['tool'].replace('-', '_')}.py"
            if os.path.isfile(os.path.join(core.ROOT, cand_rel)):
                eng_path = cand_rel
        eng_obj = {"name": bspec["tool"], "version": bspec["tool_version"]}
        if eng_path:
            eng_obj["path"] = eng_path
        b_parents = []
        if eval_set_id in sim_eval_st["input_sets"]:
            b_parents.append(sim_eval_st["input_sets"][eval_set_id]["event_id"])
        b_ev = {
            "type": "calc.bound",
            "subject": bid,
            "actor": actor,
            "role": role,
            "timestamp": ts,
            "rationale": rationale,
            "evidence": [{"kind": "calc_spec", "ref": f"{eng_obj['name']}@{eng_obj['version']}"}],
            "parents": b_parents,
            "input_set": eval_set_id,
            "status": b_status,
            "payload": {
                "purpose": bspec.get("purpose", ""),
                "engine": eng_obj,
                "inputs": norm_inputs,
                "expects": list(bspec.get("expects") or []),
                "input_set_hash": target_snap["input_set_hash"],
                "input_hash": sha(select_inputs(target_snap, norm_inputs, st=sim_eval_st, exclude_binding_id=bid)),
                "run_state": "pending_run",
                "result": None,
            },
        }
        if not ephemeral_set:
            _stage(b_ev)
            sim_st = replay(cand_events)
            sim_eval_st = sim_st
        else:
            sim_eval_events.append(seal(b_ev, sim_eval_events[-1]))
            sim_eval_st = replay(sim_eval_events)
        new_binding_ids.add(bid)
    requirement_checks = []
    req_ok = True
    for rid, r_after in sorted(target_snap["requirements"].items()):
        r_before = base_snap["requirements"].get(rid)
        before_c = {canonical(c) for c in (r_before["conflicts"] if r_before else [])}
        after_c = r_after["conflicts"]
        new_c = [c for c in after_c if canonical(c) not in before_c]
        ok_r = len(after_c) == 0
        if not ok_r:
            req_ok = False
        requirement_checks.append({
            "id": rid,
            "ok": ok_r,
            "conflicts": after_c,
            "new_conflicts": new_c,
        })

    child_to_parent = {v: k for k, v in parent_to_child.items()}
    base_by_engine = {}
    base_calcs_ctx = {}
    for ob in base_st["bindings"].values():
        if ob.get("retired") or ob["input_set"] != base_set_id:
            continue
        ename = (ob.get("engine") or {}).get("name")
        if ename:
            base_by_engine[ename] = ob
        if ob.get("run_state") == "complete":
            entry = {"binding_id": ob["id"], "engine": ob.get("engine"), "input_hash": ob.get("input_hash"),
                     "status": ob.get("status"), "result": ob.get("result")}
            base_calcs_ctx[ob["id"]] = entry
            if ename:
                base_calcs_ctx[ename] = entry
                base_calcs_ctx[ename.replace("-", "_")] = entry

    active_eval_bindings = [b for b in sim_eval_st["bindings"].values()
                            if b["input_set"] == eval_set_id and not b.get("retired")]
    ordered_eval = _topo_sort_bindings(sim_eval_st, active_eval_bindings) if active_eval_bindings else []

    affected_ids = set()
    if recompute_affected or recompute_all:
        for b in ordered_eval:
            pb = base_st["bindings"].get(child_to_parent.get(b["id"], ""))
            if pb is None:
                pb = base_by_engine.get((b.get("engine") or {}).get("name"))
            deps, _ = calc_dependencies(sim_eval_st, b)
            is_inherited_pending = (
                not ephemeral_set
                and b["id"] in child_to_parent
                and b.get("run_state") in ("pending", "pending_run")
            )
            is_aff = (
                recompute_all
                or pb is None
                or pb.get("run_state") != "complete"
                or is_inherited_pending
                or any(d in affected_ids for d in deps)
            )
            if not is_aff:
                if _entity_only_inputs_hash(target_snap, b["inputs"]) != _entity_only_inputs_hash(base_snap, pb["inputs"]):
                    is_aff = True
            if is_aff or b["id"] in new_binding_ids:
                affected_ids.add(b["id"])

    calc_diffs = {}
    calc_failures = []
    executed_ids = set()

    def _run_level_in_sim(level_bindings):
        nonlocal sim_st, sim_eval_st
        if not level_bindings:
            return
        check_role(role, "bind-calc")
        outcomes = _run_level_parallel(
            sim_eval_st, target_snap, level_bindings,
            fallback_calcs=base_calcs_ctx, max_workers=max_workers,
        )
        staged_any = False
        for b, (res, eng_info, err) in zip(level_bindings, outcomes):
            if err:
                calc_failures.append({"binding": b["id"], "engine": (b.get("engine") or {}).get("name"),
                                      "field": "execution", "value": False, "detail": err})
                continue
            fails = _extract_calc_failures(b["id"], eng_info["name"], res)
            calc_failures.extend(fails)
            pb = base_st["bindings"].get(child_to_parent.get(b["id"], ""))
            if pb is None:
                pb = base_by_engine.get(eng_info["name"])
            old_sum = ((pb.get("result") or {}).get("summary") or {}) if pb else {}
            new_sum = (res.get("summary") or {}) if isinstance(res, dict) else {}
            changed = {}
            for k in sorted(set(old_sum.keys()) | set(new_sum.keys())):
                if old_sum.get(k) != new_sum.get(k):
                    changed[k] = {"before": old_sum.get(k), "after": new_sum.get(k)}
            calc_diffs[b["id"]] = {
                "engine": f"{eng_info['name']}@{eng_info['version']}",
                "passed": len(fails) == 0,
                "changed": changed,
            }
            executed_ids.add(b["id"])
            run_payload = {
                "purpose": b.get("purpose", ""),
                "engine": eng_info,
                "inputs": b["inputs"],
                "expects": b.get("expects", []),
                "input_set_hash": target_snap["input_set_hash"],
                "input_hash": sha(select_inputs(target_snap, b["inputs"], st=sim_eval_st, exclude_binding_id=b["id"])),
                "run_state": "complete",
                "result": res,
            }
            run_ev = {
                "type": "calc.run_recorded",
                "subject": b["id"],
                "actor": actor, "role": role, "timestamp": ts,
                "rationale": rationale,
                "evidence": [{"kind": "calc_run", "ref": f"{eng_info['path']}@{eng_info['version']}"}],
                "parents": [b["history"][-1]],
                "input_set": eval_set_id,
                "status": "Calculated",
                "payload": run_payload,
            }
            if not ephemeral_set:
                _stage(run_ev)
            else:
                sim_eval_events.append(seal(run_ev, sim_eval_events[-1]))
            staged_any = True
        if staged_any:
            if not ephemeral_set:
                sim_st = replay(cand_events)
                sim_eval_st = sim_st
            else:
                sim_eval_st = replay(sim_eval_events)

    levels_eval = _topo_levels_bindings(sim_eval_st, active_eval_bindings) if active_eval_bindings else []
    for lvl in levels_eval:
        lvl_aff = [sim_eval_st["bindings"][b["id"]] for b in lvl if b["id"] in affected_ids]
        _run_level_in_sim(lvl_aff)

    if commit and not ephemeral_set and not calc_failures and not schema_errors:
        for lvl in levels_eval:
            lvl_rem = [
                sim_eval_st["bindings"][b["id"]]
                for b in lvl
                if b["id"] not in executed_ids and sim_eval_st["bindings"][b["id"]].get("run_state") != "complete"
            ]
            _run_level_in_sim(lvl_rem)

    if not ephemeral_set and promote_default and target_set_id in sim_st["input_sets"]:
        _stage({
            "type": "input_set.promoted",
            "subject": target_set_id,
            "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale,
            "evidence": [{"kind": "decision", "ref": f"promote:{target_set_id}"}],
            "parents": [sim_st["input_sets"][target_set_id]["event_id"]],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"previous_default": default_input_set(base_st)},
        })
        sim_st = replay(cand_events)
    if not ephemeral_set and retire_parent_bindings and parent_to_child:
        for pbid, cbid in sorted(parent_to_child.items()):
            pb = sim_st["bindings"].get(pbid)
            if pb and not pb.get("retired"):
                _stage({
                    "type": "calc.retired",
                    "subject": pbid,
                    "actor": actor, "role": role, "timestamp": ts,
                    "rationale": f"Superseded by {cbid} on {target_set_id}",
                    "evidence": [{"kind": "binding", "ref": cbid}],
                    "parents": [pb["history"][-1], sim_st["bindings"][cbid]["history"][-1]],
                    "input_set": pb["input_set"],
                    "status": pb["status"],
                    "payload": {"superseded_by": cbid},
                })
        sim_st = replay(cand_events)

    staged_issues = []
    if ephemeral_set and commit and patch.get("bindings"):
        # Cycle 35: never silently drop bindings evaluated only on the ephemeral __sim_ set.
        schema_errors.append({"path": "$.bindings", "keyword": "dependentRequired",
                              "message": "bindings alongside entity edits need 'new_input_set' to commit "
                                         "(they were evaluated on an ephemeral set only)",
                              "hint": "Add new_input_set: {id: ...} or submit the bindings in a separate change-set"})
    if patch.get("issues"):  # issues are input-set independent: stage them for entity-only change-sets too
        for ispec in patch.get("issues") or []:
            iid = ispec["id"]
            act = ispec["action"]
            i_status = ispec.get("status", "Preliminary")
            if i_status == "Verified" and "verify" not in PERMISSIONS[role]:
                raise SotError(f"role '{role}' may not set status Verified")
            if act == "open":
                _stage({
                    "type": "issue.raised",
                    "subject": iid,
                    "actor": actor,
                    "role": role,
                    "timestamp": ts,
                    "rationale": rationale,
                    "evidence": base_ev_evidence,
                    "parents": [],
                    "input_set": target_set_id,
                    "status": i_status,
                    "payload": {
                        "summary": ispec.get("summary", rationale),
                        "affects": list(ispec.get("affects") or []),
                        "severity": ispec.get("severity", "warning"),
                    },
                })
                staged_issues.append({"id": iid, "action": "open"})
            elif act == "resolve":
                existing = next((x for x in sim_st["issues"] if x["id"] == iid), None)
                i_parents = [existing["event_id"]] if existing and existing.get("event_id") else []
                res_payload = {"summary": ispec.get("summary", rationale)}
                if ispec.get("resolved_by"):
                    res_payload["resolved_by"] = ispec["resolved_by"]
                _stage({
                    "type": "issue.resolved",
                    "subject": iid,
                    "actor": actor,
                    "role": role,
                    "timestamp": ts,
                    "rationale": rationale,
                    "evidence": base_ev_evidence,
                    "parents": i_parents,
                    "input_set": target_set_id,
                    "status": i_status,
                    "payload": res_payload,
                })
                staged_issues.append({"id": iid, "action": "resolve"})
            sim_st = replay(cand_events)

    val_errors, val_all_warnings = validate(sim_st)
    # Also enforce declarative cross-field invariants on the simulated target/ephemeral set
    # even when it has no active bindings yet (e.g. ephemeral entity edit or new scenario without bindings).
    sim_inv_st = sim_eval_st if ephemeral_set else sim_st
    sim_inv_sets = [eval_set_id] if eval_set_id in sim_inv_st["input_sets"] else []
    if sim_inv_sets:
        for sev, msg in evaluate_invariants(sim_inv_st, only_input_sets=sim_inv_sets):
            if sev == "error":
                if msg not in val_errors:
                    val_errors.append(msg)
            else:
                if msg not in val_all_warnings:
                    val_all_warnings.append(msg)
    new_warnings, _ = filter_warnings_since(sim_st, val_all_warnings, base_head_id) if base_head_id else (val_all_warnings, [])
    blocking_warnings = [] if allow_warnings else (new_warnings if commit else [])

    ok = (
        len(schema_errors) == 0
        and len(val_errors) == 0
        and len(calc_failures) == 0
        and req_ok
        and len(blocking_warnings) == 0
    )

    def _try_disjoint_rebase(latest):
        latest_head_id = latest[-1]["event_id"] if latest else None
        latest_head_hash = latest[-1]["hash"] if latest else None
        if len(latest) < len(base_events):
            raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
        if base_events and latest[len(base_events) - 1]["hash"] != base_head_hash:
            raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)

        concurrent_evs = latest[len(base_events):]
        written_subjects = {s["subject"] for s in new_sealed}
        protected_subjects = set(written_subjects) | {base_set_id, target_set_id}
        for cev in concurrent_evs:
            ctype = cev.get("type")
            csub = cev.get("subject")
            if csub in protected_subjects:
                raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
            if ctype == "checkpoint.sealed":
                raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
            if promote_default and ctype == "input_set.promoted":
                raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)

        rebased_events = list(latest)
        rebased_sealed = []
        id_map = {}
        for s in new_sealed:
            ev_copy = copy.deepcopy(s)
            old_id = ev_copy["event_id"]
            if ev_copy.get("parents"):
                ev_copy["parents"] = [id_map.get(pid, pid) for pid in ev_copy["parents"]]
            for k in ("seq", "event_id", "prev_hash", "hash"):
                ev_copy.pop(k, None)
            rs = seal(ev_copy, rebased_events[-1] if rebased_events else None)
            id_map[old_id] = rs["event_id"]
            rebased_events.append(rs)
            rebased_sealed.append(rs)

        rebased_st = replay(rebased_events)
        if eval_set_id in rebased_st["input_sets"]:
            rebased_snap = resolve(rebased_st, eval_set_id)
            for rs in rebased_sealed:
                if rs.get("type") == "calc.run_recorded":
                    pl = rs.get("payload") or {}
                    cur_ih = sha(select_inputs(rebased_snap, pl.get("inputs") or [], st=rebased_st, exclude_binding_id=rs["subject"]))
                    if cur_ih != pl.get("input_hash"):
                        raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
                    if rebased_snap["input_set_hash"] != pl.get("input_set_hash"):
                        raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)

        rb_errors, rb_all_warnings = validate(rebased_st)
        if rb_errors:
            raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
        if not allow_warnings and latest_head_id:
            rb_new_w, _ = filter_warnings_since(rebased_st, rb_all_warnings, latest_head_id)
            if rb_new_w:
                raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
        return rebased_sealed, rebased_st, latest_head_id

    committed = False
    committed_event_ids = []
    rebased = False
    rebased_from_head = None
    rebased_onto_head = None
    if commit and ok:
        with log_write_lock():
            latest = load_events()
            if eff_expected_head:
                check_expected_head(latest, eff_expected_head)
            if eff_expected_subjects:
                check_expected_subject_versions(replay(latest), eff_expected_subjects)
            latest_head_hash = latest[-1]["hash"] if latest else None
            to_write = new_sealed
            final_st = sim_st
            if latest_head_hash != base_head_hash:
                if eff_expected_subjects and not eff_expected_head:
                    to_write, final_st, onto_id = _try_disjoint_rebase(latest)
                    rebased = True
                    rebased_from_head = base_head_id
                    rebased_onto_head = onto_id
                else:
                    check_expected_head(latest, eff_expected_head or base_head_hash)
            with open(core.LOG, "a", encoding="utf-8") as f:
                for s in to_write:
                    f.write(json.dumps(s, ensure_ascii=False) + "\n")
                f.flush()
                os.fsync(f.fileno())
            if os.path.isfile(snapshot_path(core.LOG)):
                write_snapshot(final_st, core.LOG)
            materialize(final_st)
        committed = True
        committed_event_ids = [s["event_id"] for s in to_write]

    res_out = {
        "ok": ok,
        "committed": committed,
        "rebased": rebased,
        "base_input_set": base_set_id,
        "target_input_set": target_set_id,
        "schema_errors": schema_errors,
        "validation_errors": val_errors,
        "validation_warnings": new_warnings,
        "requirement_checks": requirement_checks,
        "calc_diffs": calc_diffs,
        "calc_failures": calc_failures,
        "inherited_bindings": sorted(parent_to_child.values()),
        "new_bindings": sorted(new_binding_ids),
        "staged_issues": staged_issues,
        "candidate_events_count": len(new_sealed),
        "committed_event_ids": committed_event_ids,
        "lease_diagnostics": lease_diag,
    }
    if rebased:
        res_out["rebased_from_head"] = rebased_from_head
        res_out["rebased_onto_head"] = rebased_onto_head
    return res_out


