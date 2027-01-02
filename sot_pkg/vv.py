"""Independent requirement verification writes, replay and staleness (SE-1)."""
import copy

from . import core
from .core import SotError, sha
from .vv_evidence import *  # noqa: F401,F403
from .vv_evidence import POLICY_VERSION, METHODS, CREATES, MUTATES, PASS, CONTROL, ALLOWED, ALIASES
from .vv_evidence import _actor, _versions, _content, authors, _present, _list, linked_targets, declared_plans
from .vv_evidence import validate_plan, _candidate, _field_candidate, _is_cand, _policy, _denied, authority_problem
from .vv_evidence import _predicate_eval, _times, waiver_problem, _parse_evidence, _find_calc, _resolve, _calc_related, _explicit_failure
from .vv_evidence import _calc_problem, _record_targets, _artifacts, _instruments, _record_problem, _calibration_problem, _coverage


def check_claim(st, ev, independent=True):
    """Validate a vv.recorded claim against state before applying it. Returns errors."""
    rid = ev.get("subject")
    p = ev.get("payload")
    from .subject_registry import subject_allows
    ok_sub, sub_rec, sub_err = subject_allows(st, rid, "verify")
    if not ok_sub:
        return [sub_err or f"vv.recorded subject '{rid}' must be an existing requirement or calc binding"]
    if not isinstance(p, dict):
        return ["vv.recorded payload must be an object"]
    if sub_rec["category"] == "binding":
        errs = []
        allowed_b = {"purpose", "plan_id", "method", "result", "outcome", "evidence", "targets", "cases", "data", "binding_id", "operating_case"}
        if set(p) - allowed_b:
            errs.append("vv.recorded contains unsupported payload fields; verifier and version pins are recorded by the store")
        return errs
    req = sub_rec["record"]
    errs = []
    if set(p) - {"purpose", "plan_id", "method", "result", "evidence", "targets", "cases", "data", "operating_case"}:
        errs.append("vv.recorded contains unsupported payload fields; verifier and version pins are recorded by the store")
    if "data" in p:
        errs.append("vv.recorded fields belong directly in the payload, not in data")
    if p.get("purpose", "verification") != "verification":
        errs.append("vv.recorded currently supports purpose 'verification' for requirements")
    result = p.get("result")
    if result not in ("pass", "fail", "indeterminate", "waived"):
        errs.append("vv.recorded result must be pass, fail, indeterminate or waived")
    if ev.get("input_set") not in (None, "@head"):
        errs.append("vv.recorded verifies current head state; omit input_set")
    if ev.get("effective_at") or ev.get("effective_until"):
        errs.append("vv.recorded verifies current state and cannot set effective-time bounds")
    d = req.get("data") or {}
    if str(d.get("req_status", "")).lower() in ("superseded", "retired") or d.get("superseded_by"):
        errs.append(f"{rid} is superseded or retired")
    auth = authority_problem(st, ev, rid)
    if auth:
        errs.append(auth)
    from .preflight import entity_hold_checks
    from .gov_rules import check_hold_item_blocks_verification
    for _, reason, _ in entity_hold_checks(rid, req):
        errs.append(f"hold/seal violation: {reason}")
    errs.extend(check_hold_item_blocks_verification(st, rid, req))
    perrs = validate_plan(d)
    if perrs:
        return errs + perrs
    plans = declared_plans(d)
    pid = p.get("plan_id")
    if pid is None and len(plans) == 1:
        pid = plans[0]["id"]
    plan = next((x for x in plans if x["id"] == pid), None)
    if plan is None:
        return errs + [f"unknown or missing verification plan_id {pid!r} for {rid}"]
    method = p.get("method")
    if method not in METHODS:
        errs.append(f"invalid verification method {method!r}; use analysis, inspection, demonstration or test")
    elif method != plan.get("method"):
        errs.append(f"verification method '{method}' differs from planned method '{plan.get('method')}' for {rid}")
    evidence = p.get("evidence", [])
    if not isinstance(evidence, list):
        return errs + ["vv.recorded evidence must be a list of stored evidence references"]
    if result not in ("pass", "waived") or errs:
        return errs
    if not evidence:
        return [f"{rid}: marking verified requires evidence matching method '{method}'"]

    info = _predicate_eval(st, rid, req)
    errs.extend(info["problems"])
    for key, allowed in (("targets", set(info["targets"])),):
        if key in p:
            supplied = _list(p[key])
            if not set(supplied) <= allowed or set(supplied) != allowed:
                errs.append(f"vv.recorded {key} must cover exactly the linked targets of {rid}")
    if "cases" in p:
        required = {c for _, c in info["constraints"] if c}
        if set(_list(p["cases"])) != required:
            errs.append(f"vv.recorded cases must cover exactly the operating cases of {rid}")

    verifier = _actor(ev)
    if not verifier:
        errs.append("verification requires an identified verifier")
    forbidden = {}

    def add_authors(e, why, requirement=False):
        if e:
            for a in authors(e, requirement=requirement):
                forbidden.setdefault(a, why)

    add_authors(req, f"author of {rid}", requirement=True)
    for tid in info["targets"] + info["ref_entities"]:
        add_authors(st["entities"].get(tid), f"designer of {tid}")

    times = _times(ev)
    waivers, cited = [], []
    predicate_indexes = set()
    from .waivers import waiver_matches_violation

    for item in evidence:
        kind, ref, obj = _resolve(st, item)
        if kind == "candidate":
            errs.append(f"evidence '{ref}' is an unconfirmed candidate")
            continue
        if kind == "invalid":
            errs.append(f"evidence {item!r} is not a stored predicate, calculation, verification record or waiver")
            continue
        if kind == "mismatch":
            errs.append(f"evidence '{ref}' is not of the declared evidence kind (stored as {obj})")
            continue
        cited.append(kind)
        if kind not in ALLOWED[method]:
            errs.append(f"evidence '{ref}' ({kind}) does not match verification method '{method}'")
            continue
        if kind == "predicate":
            base, sep, idx = ref.partition("#")
            if base != rid:
                errs.append(f"predicate evidence '{ref}' does not belong to {rid}")
                continue
            if not info["constraints"]:
                errs.append(f"{rid} has no predicates to cite as evidence")
                continue
            if sep:
                if not idx.isdigit() or int(idx) >= len(info["constraints"]):
                    errs.append(f"predicate evidence '{ref}' has an invalid constraint index")
                    continue
                predicate_indexes.add(int(idx))
            else:
                predicate_indexes.update(range(len(info["constraints"])))
        elif kind == "calc":
            b, latest = obj
            bid, _ = _find_calc(st, ref)
            problem = _calc_problem(st, bid, b, latest, rid, info)
            if problem:
                errs.append(problem)
            for run in (b.get("runs") or [])[-1:]:
                a = _actor(run.get("provenance"))
                forbidden.setdefault(a, f"author of calculation {bid}")
            a = _actor(b.get("provenance"))
            forbidden.setdefault(a, f"author of calculation {bid}")
        elif kind == "waiver":
            problem = waiver_problem(st, ref, rid, times)
            if problem:
                errs.append(problem)
            else:
                waivers.append(ref)
        else:
            problem = _record_problem(st, kind, ref, obj, rid, info, plan)
            if problem:
                errs.append(problem)
            add_authors(obj, f"author of evidence {ref}")

    if method == "analysis" and "predicate" in cited and "calc" not in cited:
        criteria = plan.get("criteria", "all")
        needed = set(range(len(info["constraints"]))) if criteria == "all" else set(criteria)
        missing = needed - predicate_indexes
        if missing:
            errs.append(f"predicate evidence does not cover constraint indexes {sorted(missing)}")

    for v in info["violations"]:
        if not any(waiver_matches_violation(st["waivers"][w], v) for w in waivers):
            detail = info["format"](v)
            errs.append(f"cannot verify {rid}: linked predicate is failing or indeterminate: {detail}")

    covered = set()
    for pl in plans:
        c = pl.get("criteria", "all")
        covered.update(range(len(info["constraints"])) if c == "all" else c)
    uncovered = set(range(len(info["constraints"]))) - covered
    if uncovered:
        if not waivers or not all(
            any(waiver_matches_violation(st["waivers"][w], {
                "requirement_id": rid, "target": t,
                "field": info["constraints"][i][0].get("field"),
                "case": info["constraints"][i][1],
            }) for w in waivers)
            for i in uncovered for t in info["targets"]
        ):
            errs.append(f"verification plan for {rid} does not cover constraint indexes {sorted(uncovered)}")

    if cited and all(k == "waiver" for k in cited) and waivers:
        if not info["violations"] and not any(_coverage(st, w, info, rid) for w in waivers):
            errs.append(f"cited waiver does not cover all of {rid}")
    if result == "waived" and not waivers:
        errs.append(f"{rid}: a waived result requires a valid approved waiver")

    if independent and verifier in forbidden:
        errs.append(
            f"separation of duties: verifier '{ev.get('actor') or ev.get('role')}' is the {forbidden[verifier]}; "
            "an independent verifier is required"
        )
    return list(dict.fromkeys(errs))


def _entity_pin(e, requirement=False):
    if not e:
        return None
    seq = None
    prev = None
    for v in _versions(e):
        cur = {
            "data": _content(v.get("data"), requirement),
            "field_provenance": v.get("field_provenance") or {},
        }
        if prev is None or cur != prev:
            seq = v.get("event_id")
        prev = cur
    current = {
        "data": _content(e.get("data"), requirement),
        "field_provenance": e.get("field_provenance") or {},
    }
    return sha({"changed_at": seq, "content": current})


def fingerprint(st, rid, evidence):
    """Hash the requirement and every object its verification depends on."""
    ents = st.get("entities") or {}
    bindings = st.get("bindings") or {}
    waivers = st.get("waivers") or {}
    req = ents.get(rid)
    if not req:
        return {"requirement": None}
    d = req.get("data") or {}
    pins = {"requirement": _entity_pin(req, requirement=True)}
    entity_ids = list(linked_targets(st, rid, d))
    calc_ids = []
    waiver_ids = []
    from .predicates import REF_OPS, parse_constraint_ref, requirement_constraints_with_cases
    for c, _ in requirement_constraints_with_cases(d):
        if c.get("op") in REF_OPS:
            k, ref, _ = parse_constraint_ref(c, c.get("field"), ents)
            if k == "entity":
                entity_ids.append(ref)
            elif k == "calc":
                calc_ids.append(ref)
    src = d.get("source")
    doc = src.get("document") if isinstance(src, dict) else src if isinstance(src, str) else None
    if isinstance(doc, str) and doc:
        entity_ids.append(doc)
    for p in declared_plans(d) if isinstance(declared_plans(d), list) else []:
        if isinstance(p, dict) and isinstance(p.get("procedure"), str) and p["procedure"] in ents:
            entity_ids.append(p["procedure"])
    for item in evidence if isinstance(evidence, list) else []:
        kind, ref, obj = _resolve(st, item)
        if kind == "calc":
            bid, _ = _find_calc(st, ref)
            calc_ids.append(bid)
        elif kind == "waiver":
            waiver_ids.append(ref)
        elif ref in ents and kind != "predicate":
            entity_ids.append(ref)
            rd = ents[ref].get("data") or {}
            entity_ids.extend(_instruments(rd))
            proc = rd.get("procedure")
            if isinstance(proc, str) and proc in ents:
                entity_ids.append(proc)
    seen_calcs = set()
    while calc_ids:
        bid = calc_ids.pop(0)
        if bid in seen_calcs:
            continue
        seen_calcs.add(bid)
        b = bindings.get(bid)
        if not b:
            pins["calc:" + str(bid)] = None
            continue
        pins["calc:" + bid] = sha({
            "history": b.get("history"), "result": b.get("result"),
            "run_state": b.get("run_state"), "retired": b.get("retired"),
            "input_hash": b.get("input_hash"),
        })
        from .calcs_dag import calc_dependencies
        try:
            deps, _ = calc_dependencies(st, b)
            calc_ids.extend(deps)
        except (SotError, KeyError, TypeError):
            pass
    for wid in waiver_ids:
        w = waivers.get(wid)
        pins["waiver:" + wid] = sha(w) if w else None
        if w:
            for cond in _list(w.get("conditions")):
                if isinstance(cond, str):
                    entity_ids.append(cond)
            basis = w.get("basis") if isinstance(w.get("basis"), dict) else {}
            bid = basis.get("calc_binding") or basis.get("binding")
            if isinstance(bid, str):
                b = bindings.get(bid)
                pins["calc:" + bid] = sha({"history": b.get("history"), "result": b.get("result")}) if b else None
    instruments = set()
    for eid in dict.fromkeys(entity_ids):
        if eid == rid:
            continue
        pins["entity:" + eid] = _entity_pin(ents.get(eid), requirement=(ents.get(eid) or {}).get("kind") == "requirement")
        if (ents.get(eid) or {}).get("kind") == "instrument":
            instruments.add(eid)
    for dr in st.get("calibration_drifts") or []:
        if dr.get("instrument") in instruments:
            pins.setdefault("calibration_drifts", []).append(dr.get("event_id") or sha(dr))
    return pins


def apply_vv_event(st, ev):
    rid = ev.get("subject")
    from .subject_registry import subject_allows
    ok_sub, sub_rec, sub_err = subject_allows(st, rid, "verify")
    p = ev.get("payload") or {}
    if not ok_sub or not isinstance(p, dict):
        st["errors"].append(f"{ev.get('event_id')}: {sub_err or 'invalid vv.recorded subject'}")
        return st
    if sub_rec["category"] == "binding":
        bnd = sub_rec["record"]
        rec = {
            "event_id": ev.get("event_id"), "subject": rid, "actor": ev.get("actor"), "role": ev.get("role"),
            "timestamp": ev.get("timestamp"), "method": p.get("method"), "result": p.get("result") or p.get("outcome") or "pass",
            "purpose": p.get("purpose"), "rationale": ev.get("rationale"), "evidence": list(ev.get("evidence") or []),
        }
        bnd.setdefault("verifications", []).append(rec)
        if str(rec["result"]).lower() in ("pass", "passed", "verified", "ok"):
            bnd["verified"] = True
            bnd["verified_event_id"] = ev.get("event_id")
            bnd["status"] = "Verified"
        st.setdefault("vv_records", []).append(rec)
        return st
    req = sub_rec["record"]
    plans = declared_plans(req.get("data") or {})
    pid = p.get("plan_id")
    if pid is None and isinstance(plans, list) and len(plans) == 1 and isinstance(plans[0], dict):
        pid = plans[0].get("id")
    evidence = copy.deepcopy(p.get("evidence") or [])
    result = p.get("result")
    waiver_used = any(_resolve(st, item)[0] == "waiver" for item in evidence) if isinstance(evidence, list) else False
    rec = {
        "policy_version": POLICY_VERSION,
        "event_id": ev.get("event_id"),
        "seq": ev.get("seq"),
        "purpose": p.get("purpose", "verification"),
        "plan_id": pid,
        "method": p.get("method"),
        "result": result,
        "waiver_used": waiver_used,
        "evidence": evidence,
        "verifier": ev.get("actor") or ev.get("role"),
        "actor_assurance": ev.get("actor_assurance", "self_asserted"),
        "timestamp": ev.get("timestamp"),
        "requirement_version": req.get("version"),
        "pins": fingerprint(st, rid, evidence) if result in ("pass", "waived") else {},
    }
    # Copy-on-write callers copy the subject entity before applying.
    req["vv_results"] = {**(req.get("vv_results") or {}), str(pid): rec}
    return st


def _is_verified_claim(data):
    if not isinstance(data, dict):
        return False
    v = data.get("verification")
    if isinstance(v, dict):
        if str(v.get("status", "")).strip().lower() in PASS:
            return True
        if v.get("posture") == "candidate":
            return _is_verified_claim({"verification": v.get("value")}) or str(v.get("value", "")).lower() in PASS
    elif isinstance(v, str) and v.strip().lower() in PASS:
        return True
    return str(data.get("req_status", "")).strip().lower() in PASS


def _relevant(ev):
    t = ev.get("type")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t == "vv.recorded":
        return True
    if t in MUTATES:
        d = p.get("data") if isinstance(p.get("data"), dict) else {}
        return (
            any(k in d for k in ("verification", "verification_plan", "verification_method", "req_status"))
            or ev.get("status") == "Verified"
        )
    if t == "status.changed":
        return ev.get("status") == "Verified"
    if t == "input_set.defined":
        return bool(p.get("overrides"))
    if t == "suspect.confirmed":
        return p.get("field") in (None, "", "*", "verification")
    return False


def check_verification_events(base_st, events, historical_import=False):
    """Shared write-time verification gate. Historical replay does not call this."""
    events = list(events or [])
    if not any(_relevant(e) for e in events):
        return []
    from .snapshots import clone_state_shallow, cow_apply
    st = clone_state_shallow(base_st)
    if isinstance(base_st.get("policy"), dict):
        st["policy"] = base_st["policy"]
    copied = set()
    errors = []
    recorded = []

    for i, ev in enumerate(events):
        t, sid = ev.get("type"), ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        ents = st.get("entities") or {}
        before = ents.get(sid)
        errs = []
        try:
            if t == "vv.recorded":
                errs.extend(check_claim(st, ev))
                cow_apply(st, ev, copied)
                if p.get("result") in ("pass", "waived"):
                    recorded.append((i, copy.deepcopy(ev)))
                errors.extend(f"verification violation: {sid}: {e}" for e in errs)
                continue

            if t in MUTATES or t == "status.changed":
                d = p.get("data") if isinstance(p.get("data"), dict) else {}
                default_kind = {"requirement.defined": "requirement", "project.defined": "project"}.get(t, "decision")
                kind = before.get("kind") if before else p.get("kind", default_kind)
                if kind == "requirement":
                    old = (before or {}).get("data") or {}
                    claims = False
                    if "verification" in d and _is_verified_claim({"verification": d.get("verification")}):
                        claims = before is None or d.get("verification") != old.get("verification") or not historical_import
                        if historical_import and before is not None and d.get("verification") == old.get("verification"):
                            claims = False
                    if "req_status" in d and str(d.get("req_status", "")).strip().lower() in PASS:
                        claims = True
                    if claims and not historical_import:
                        errs.append(
                            "new verified claims must use an independent vv.recorded event with evidence; "
                            "the legacy verification object cannot mark a requirement verified"
                        )
                    elif claims and historical_import:
                        # Historical legacy records remain importable, but only before this requirement
                        # has entered the new verification policy.
                        if (before or {}).get("vv_results") or "verification_plan" in old or "verification_plan" in d:
                            errs.append("legacy verification cannot override a requirement under verification policy v1")
                    if ev.get("status") == "Verified" and (before is None or before.get("status") != "Verified"):
                        if not historical_import:
                            errs.append("setting a requirement to Verified requires an independent vv.recorded event with evidence")
                    cow_apply(st, ev, copied)
                    after = (st.get("entities") or {}).get(sid) or {}
                    ad = after.get("data") or {}
                    if any(k in d and d[k] is not None for k in ("verification_plan", "verification_method")):
                        errs.extend(validate_plan(ad))
                else:
                    cow_apply(st, ev, copied)
            else:
                if t == "input_set.defined" and isinstance(p.get("overrides"), dict):
                    for target, patch in p["overrides"].items():
                        ent = ents.get(target)
                        if ent and ent.get("kind") == "requirement" and isinstance(patch, dict):
                            normalized = {
                                str(k).split(".")[-1]: v for k, v in patch.items()
                            }
                            if any(k.split(".")[0] in ("verification", "verification_plan", "verification_method") or
                                   k.startswith("data.verification") for k in map(str, patch)):
                                if _is_verified_claim(normalized) or any(
                                    "verification_plan" in str(k) or "verification_method" in str(k) for k in patch
                                ) or any(str(v).lower() in PASS for k, v in patch.items() if str(k).endswith("verification.status")):
                                    errs.append(f"input-set override cannot mark {target} verified or change its verification plan")
                            if str(patch.get("req_status", patch.get("data.req_status", ""))).lower() in PASS:
                                errs.append(f"input-set override cannot mark {target} verified")
                if t == "suspect.confirmed" and before and before.get("vv_results"):
                    if p.get("field") in (None, "", "*", "verification"):
                        errs.append("confirm-suspect cannot restore a verification; record a new independent vv.recorded event")
                cow_apply(st, ev, copied)
        except (SotError, TypeError, ValueError, KeyError, AttributeError) as ex:
            errs.append(f"invalid verification write: {ex}")
            errors.extend(f"verification violation: {sid}: {e}" for e in errs)
            break
        errors.extend(f"verification violation: {sid}: {e}" for e in errs)

    # An atomic batch must not finish by invalidating a verification it just recorded.
    if not errors:
        for i, ev in recorded:
            if i == len(events) - 1:
                continue
            req = st["entities"].get(ev["subject"]) or {}
            for rec in (req.get("vv_results") or {}).values():
                if rec.get("event_id") == ev.get("event_id"):
                    changed = changed_pins(st, ev["subject"], rec)
                    if changed:
                        errors.append(
                            f"verification violation: {ev['subject']}: later events in the same batch change "
                            f"verification evidence ({', '.join(changed)})"
                        )
    return list(dict.fromkeys(errors))


def check_imported_verification(local, new):
    """Check replicated events with the same verification rules as local writes."""
    if not any(_relevant(e) for e in new):
        return
    errors = check_verification_events(core.replay(local), new)
    if errors:
        raise SotError("event validation failed (log unchanged):" + "".join("\n  " + e for e in errors))


def changed_pins(st, rid, rec):
    old = rec.get("pins") or {}
    # Include previously pinned objects even if a cited object was deleted and can no longer be resolved.
    now = fingerprint(st, rid, rec.get("evidence") or [])
    changed = [k for k in sorted(set(old) | set(now)) if old.get(k) != now.get(k)]
    return changed


def result_state(st, rid, rec, eval_time=None):
    result = rec.get("result")
    if result not in ("pass", "waived"):
        return {"fail": "failed", "indeterminate": "indeterminate"}.get(result, "unverified"), []
    reasons = [f"{k} changed since verification" for k in changed_pins(st, rid, rec)]
    req = st["entities"].get(rid)
    if req and not reasons:
        info = _predicate_eval(st, rid, req)
        from .waivers import waiver_matches_violation
        times = [eval_time or core.now_iso()]
        waivers = []
        for item in rec.get("evidence") or []:
            kind, ref, obj = _resolve(st, item)
            if kind == "waiver":
                problem = waiver_problem(st, ref, rid, times)
                if problem:
                    reasons.append(problem)
                else:
                    waivers.append(ref)
            elif kind == "calc":
                bid, latest = _find_calc(st, ref)
                b, latest = obj
                problem = _calc_problem(st, bid, b, latest, rid, info)
                if problem:
                    reasons.append(problem)
        reasons.extend(info["problems"])
        for v in info["violations"]:
            if not any(waiver_matches_violation(st["waivers"][w], v) for w in waivers):
                reasons.append("linked predicate is failing or indeterminate: " + info["format"](v))
    if reasons:
        return "stale", reasons
    return ("waived" if result == "waived" or rec.get("waiver_used") else "verified"), []


def verification_suspect_items(st, eval_time=None):
    items = []
    for rid, req in sorted((st.get("entities") or {}).items()):
        if req.get("kind") != "requirement" or not req.get("vv_results"):
            continue
        for pid, rec in sorted(req["vv_results"].items()):
            state, reasons = result_state(st, rid, rec, eval_time=eval_time)
            if state == "stale":
                items.append({
                    "kind": "requirement_verification",
                    "subject": rid,
                    "field": "verification",
                    "source_id": rec.get("event_id"),
                    "cited_revision": f"v{rec.get('requirement_version')}",
                    "current_revision": f"v{req.get('version')}",
                    "plan_id": pid,
                    "reason": f"verification {rec.get('event_id')} of {rid} is suspect: " + "; ".join(reasons),
                    "confirm_cmd": f"sot.py propose --type vv.recorded --subject {rid} --role <reviewer> --payload <new verification>",
                })
    return items


def effective_verification(st, rid, default, eval_time=None):
    req = (st.get("entities") or {}).get(rid) or {}
    results = req.get("vv_results")
    if not results:
        return default
    plans = declared_plans(req.get("data") or {})
    entries = []
    ids = [p.get("id") for p in plans if isinstance(p, dict)] if isinstance(plans, list) else []
    for pid in ids:
        rec = results.get(str(pid))
        if rec:
            state, _ = result_state(st, rid, rec, eval_time=eval_time)
        else:
            state = "unverified"
        entries.append((pid, rec, state))
    states = [s for _, _, s in entries]
    if states and all(s in ("verified", "waived") for s in states):
        status = "waived" if "waived" in states else "passed"
    elif "failed" in states:
        status = "failed"
    elif "stale" in states:
        status = "stale"
    elif "indeterminate" in states:
        status = "indeterminate"
    else:
        status = "unverified"
    evidence = []
    for _, rec, _ in entries:
        if rec:
            evidence.extend(rec.get("evidence") or [])
    methods = [p.get("method") for p in plans if isinstance(p, dict)] if isinstance(plans, list) else []
    return {
        "method": methods[0] if len(methods) == 1 else methods,
        "status": status,
        "evidence": evidence,
        "plans": [
            {"plan_id": pid, "state": state, "event_id": rec.get("event_id") if rec else None,
             "verifier": rec.get("verifier") if rec else None}
            for pid, rec, state in entries
        ],
    }
