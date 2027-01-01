"""In-memory transactional change-set simulation (run_simulate).

Split out of sot_pkg/calcs_dag.py in Cycle 36; re-exported by sot_pkg.calcs_dag and sot.py.
"""
import copy
import json
import os

from . import calcs_dag as _calcs_dag, core
from .core import (
    HeadConflictError, STATUSES, SchemaValidationError, SotError, advance_state_cache, cached_state,
    canonical, _evidence, check_expected_head, check_expected_head_state,
    check_expected_subject_versions, check_role, clone_state_shallow, cow_apply,
    default_input_set, enforce_leases, filter_warnings_since, lease_diagnostics, load_events,
    log_write_lock, now_iso, read_json, replay, resolve, resolve_head, respect_leases_enabled,
    rfc7396_merge, seal, sha, snapshot_path, state_head, state_head_prev, store_permissions,
    store_roles, write_snapshot,
)
from .calcs_dag import (
    _SIM_LIST_KEYS, _entity_only_inputs_hash, _extract_calc_failures,
    _normalize_sim_evidence, _simulate_shape_errors,
    _simulate_subjects, binding_state, build_inherited_binding_events,
    _topo_sort_bindings, calc_dependencies, select_inputs, topo_levels_bindings as _topo_levels_bindings,
)
from .plugins import evaluate_invariants
from .preflight import apply_simulate_checks, enforce_hold_events, preserve_hold_control_status

__all__ = ["_allowed_roles", "run_simulate"]

def _allowed_roles():
    """Roles accepted by simulate (single shared store-vocabulary lookup)."""
    return store_roles()

def run_simulate(patch, cli_role=None, commit=False, allow_warnings=False, expected_head=None, expected_subject_versions=None, max_workers=None, respect_leases=False):
    from .schema_check import load_store_schema, validate, validate_event_schema, validate_json_schema
    from .views import materialize
    """Evaluate a structured JSON change-set in memory; commit atomically only if clean."""
    schema_errors = []
    sim_schema_doc = load_store_schema("simulate.schema.json")
    if sim_schema_doc is not None:
        vs = validate_json_schema(patch, sim_schema_doc, "$")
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

    base_st = cached_state()
    eff_expected_head = expected_head or (patch.get("expected_head") if isinstance(patch, dict) else None)
    check_expected_head_state(base_st, eff_expected_head)
    base_head_id, base_head_hash, base_head_seq, base_event_count = state_head(base_st)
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
    check_role(role, "propose" if commit else "read")
    actor = patch.get("actor") or (__import__("sot_pkg.gov_principals", fromlist=["get_principal_context"]).get_principal_context().get("actor")) or f"{role}.agent"
    leases_enforced = respect_leases_enabled(respect_leases or patch.get("respect_leases"))
    item_actors = {}
    for _it in (patch.get("entities") or []) + (patch.get("revisions") or []):
        if isinstance(_it, dict) and _it.get("subject"):
            _ir = _it.get("role") or role
            if _ir not in _allowed_roles(): raise SotError(f"unknown role '{_ir}' for this store. Known roles: {', '.join(_allowed_roles())}")
            check_role(_ir, "propose" if commit else "read")
            item_actors[_it["subject"]] = _it.get("actor") or (actor if _ir == role else f"{_ir}.agent")
    if leases_enforced:
        by_act = {}
        for _s in _simulate_subjects(patch): by_act.setdefault(item_actors.get(_s, actor), []).append(_s)
        [enforce_leases(_ss, _a) for _a, _ss in by_act.items()]
    lease_diag = lease_diagnostics(_simulate_subjects(patch), actor, leases_enforced)
    rationale = str(patch.get("rationale") or "").strip()
    if not rationale:
        schema_errors.append({"path": "$.rationale", "keyword": "required", "message": "rationale is required"})
        rationale = "(missing rationale)"

    base_set_req = patch.get("base_input_set") or "@head"
    if base_set_req == "@head":
        base_set_id = "@head"
        base_snap = resolve_head(base_st)
    else:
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

    if commit and promote_default:
        check_role(role, "promote")

    ts = now_iso()
    base_ev_evidence = _normalize_sim_evidence(patch.get("evidence"), f"simulate:{base_set_id}")
    sim_st = clone_state_shallow(base_st)
    sim_copied = set()
    last_sealed = state_head_prev(base_st)
    new_sealed = []

    def _stage(ev_body):
        nonlocal last_sealed
        if commit:
            from .commit_gate import enforce_principal_identity
            ev_body, _ = enforce_principal_identity(ev_body, base_st, is_import=False)
        s = seal(ev_body, last_sealed)
        try:
            validate_event_schema(s)
        except SchemaValidationError as ex:
            for v in ex.violations:
                schema_errors.append(dict(v, event_id=s["event_id"], event_type=s.get("type")))
        last_sealed = s
        new_sealed.append(s)
        cow_apply(sim_st, s, sim_copied)
        return s

    touched_entities = {}
    for ent in patch.get("entities") or []:
        sid = ent.get("subject")
        e_role = ent.get("role") or role
        e_actor = ent.get("actor") or (actor if e_role == role else f"{e_role}.agent")
        st_val = ent.get("status", "Preliminary")
        if st_val == "Verified" and "verify" not in store_permissions().get(e_role, set()): raise SotError(f"role '{e_role}' may not set status Verified")
        etype = ent.get("type") or {"requirement": "requirement.defined", "project": "project.defined",
                                    "decision": "decision.recorded"}.get(ent.get("kind"), "entity.created")
        pl = {"kind": ent.get("kind"), "data": ent.get("data", {})}
        pl.update({k: ent[k] for k in ("title", "refs", "tags", "field_provenance") if ent.get(k) is not None})
        s = _stage({
            "type": etype, "subject": sid, "actor": e_actor, "role": e_role, "timestamp": ts,
            "rationale": ent.get("rationale") or rationale, "evidence": base_ev_evidence, "parents": [],
            "input_set": None, "status": st_val, "payload": pl,
        })
        touched_entities[sid] = (1, s["event_id"])

    for rev in patch.get("revisions") or []:
        sid = rev.get("subject")
        r_role = rev.get("role") or role
        r_actor = rev.get("actor") or (actor if r_role == role else f"{r_role}.agent")
        st_val = preserve_hold_control_status(sim_st, "entity.revised", sid, rev, rev.get("status", "Preliminary"), "status" in rev)
        if st_val == "Verified" and "verify" not in store_permissions().get(r_role, set()): raise SotError(f"role '{r_role}' may not set status Verified")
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
        pl.update({k: rev[k] for k in ("title", "refs", "tags", "field_provenance", "decision_ref") if rev.get(k) is not None})
        if rev.get("change_request_ref") or patch.get("change_request_ref"):
            pl["change_request_ref"] = rev.get("change_request_ref") or patch.get("change_request_ref")
        s = _stage({
            "type": "entity.revised", "subject": sid, "actor": r_actor, "role": r_role, "timestamp": ts,
            "rationale": rev.get("rationale") or rationale, "evidence": base_ev_evidence, "parents": parents,
            "input_set": None, "status": st_val, "payload": pl,
        })
        next_ver = (prev_e["version"] + 1) if prev_e else 1
        touched_entities[sid] = (next_ver, s["event_id"])

    ephemeral_set = False
    parent_to_child = {}
    retire_parent_bindings = False
    if isinstance(new_is_spec, dict):
        target_set_id = new_is_spec["id"]
        ext = new_is_spec.get("extends", base_set_id)
        if ext in ("default", "@head"):
            ext = default_input_set(base_st) if base_set_id == "@head" else base_set_id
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
        if is_status == "Verified" and "verify" not in store_permissions().get(role, set()):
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
        if inherit_bindings and ext and ext in sim_st["input_sets"]:
            if commit:
                check_role(role, "bind-calc")
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_st, ext, target_set_id, is_ev["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                _stage(iev)
    else:
        target_set_id = base_set_id
        if touched_entities and base_set_id != "@head":
            ephemeral_set = True
            eval_set_id = f"__sim_{base_set_id}"
            sim_eval_st = clone_state_shallow(sim_st)
            eval_copied = set()
            eval_last = last_sealed
            def _stage_eval(ev_body):
                nonlocal eval_last
                se = seal(ev_body, eval_last)
                eval_last = se
                cow_apply(sim_eval_st, se, eval_copied)
                return se
            eph_is = _stage_eval({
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
            })
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_eval_st, base_set_id, eval_set_id, eph_is["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                _stage_eval(iev)
        else:
            eval_set_id = base_set_id
            sim_eval_st = sim_st

    if not ephemeral_set:
        eval_set_id = target_set_id
        sim_eval_st = sim_st

    target_snap = resolve_head(sim_eval_st) if eval_set_id == "@head" else (resolve(sim_eval_st, eval_set_id) if eval_set_id in sim_eval_st["input_sets"] else base_snap)

    new_binding_ids = set()
    for bspec in patch.get("bindings") or []:
        if commit:
            check_role(role, "bind-calc")
        bid = bspec["id"]
        b_status = bspec.get("status", "Preliminary")
        if b_status == "Verified" and "verify" not in store_permissions().get(role, set()):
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
        from .calc_qual import resolve_calculator_version; _scid = bspec.get("calculator_id") or (bspec["tool"] if str(bspec["tool"]).startswith("calculator:") else None); _screc = resolve_calculator_version(st, _scid, bspec.get("calculator_version") or bspec["tool_version"]) if _scid else None; _scsha = bspec.get("code_sha256") or (_screc or {}).get("code_sha256"); eng_obj = {"name": bspec["tool"], "version": bspec["tool_version"], **({"code_sha256": _scsha} if _scsha else {})}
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
            sim_eval_st = sim_st
        else:
            _stage_eval(b_ev)
        new_binding_ids.add(bid)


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
        outcomes = _calcs_dag._run_level_parallel(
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
                sim_eval_st = sim_st
            else:
                _stage_eval(run_ev)
            staged_any = True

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

    from .predicates import build_simulate_requirement_checks
    requirement_checks, req_ok, base_req_viols = build_simulate_requirement_checks(
        base_snap, target_snap, set(touched_entities.keys()) | set(executed_ids), canonical, base_st=base_st, target_st=sim_eval_st, binding_aliases=parent_to_child)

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
            if i_status == "Verified" and "verify" not in store_permissions().get(role, set()):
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
                    "input_set": None if target_set_id == "@head" else target_set_id,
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
                    "input_set": None if target_set_id == "@head" else target_set_id,
                    "status": i_status,
                    "payload": res_payload,
                })
                staged_issues.append({"id": iid, "action": "resolve"})

    from .provenance import check_field_provenance_events
    try: mdoc = read_json(os.path.join(core.ROOT, "manifest.json"))
    except (OSError, json.JSONDecodeError): mdoc = {}
    val_errors, val_all_warnings = validate(
        sim_st, new_events=new_sealed, base_head_seq=base_head_seq, base_head_hash=base_head_hash,
        base_req_violations=base_req_viols, touched_subjects={s["subject"] for s in new_sealed},
    )
    for fv in check_field_provenance_events(base_st, new_sealed, mdoc):
        msg = f"field provenance violation: {fv['message']}"
        if msg not in val_errors: val_errors.append(msg)
    apply_simulate_checks(base_st, new_sealed, mdoc, val_errors, val_all_warnings)
    # Also enforce declarative cross-field invariants on the simulated target/ephemeral set
    # even when it has no active bindings yet (e.g. ephemeral entity edit or new scenario without bindings).
    sim_inv_st = sim_eval_st if ephemeral_set else sim_st
    sim_inv_sets = [eval_set_id] if (eval_set_id == "@head" or eval_set_id in sim_inv_st["input_sets"]) else []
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
        if len(latest) < base_event_count:
            raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)
        if base_event_count and latest[base_event_count - 1]["hash"] != base_head_hash:
            raise HeadConflictError(base_head_hash, latest_head_hash, latest_head_id)

        concurrent_evs = latest[base_event_count:]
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
            latest_st = cached_state()
            if eff_expected_head:
                check_expected_head_state(latest_st, eff_expected_head)
            if eff_expected_subjects:
                check_expected_subject_versions(latest_st, eff_expected_subjects)
            _, latest_head_hash, _, _ = state_head(latest_st)
            to_write = new_sealed
            final_st = sim_st
            if latest_head_hash != base_head_hash:
                latest = load_events()
                if eff_expected_subjects and not eff_expected_head:
                    to_write, final_st, onto_id = _try_disjoint_rebase(latest)
                    rebased = True
                    rebased_from_head = base_head_id
                    rebased_onto_head = onto_id
                else:
                    check_expected_head(latest, eff_expected_head or base_head_hash)
            from .commit_gate import commit_already_locked
            raw_to_write = [
                {k: v for k, v in s.items() if k not in ("seq", "event_id", "prev_hash", "hash")}
                for s in to_write
            ]
            written_sealed, final_st = commit_already_locked(latest_st, raw_to_write, dry_run=False)
        committed = True
        committed_event_ids = [s["event_id"] for s in written_sealed]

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
