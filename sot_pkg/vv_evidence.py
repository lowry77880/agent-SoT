"""Independent, evidence-backed requirement verification (SE-1, verification policy v1).

Checks run on new writes only. Replay stores results deterministically and leaves
historical legacy verifications unchanged.
"""
import copy

from . import core
from .core import SotError, sha

POLICY_VERSION = 1
METHODS = ("analysis", "inspection", "demonstration", "test")
CREATES = frozenset({"project.defined", "entity.created", "requirement.defined", "decision.recorded"})
MUTATES = CREATES | {"entity.revised"}
PASS = frozenset({"pass", "passed", "verified"})
CONTROL = frozenset({"hold", "sealed"})
ALLOWED = {
    "analysis": {"predicate", "calc", "waiver"},
    "inspection": {"inspection", "waiver"},
    "demonstration": {"demonstration", "waiver"},
    "test": {"test", "waiver"},
}
ALIASES = {
    "predicates": "predicate", "calculation": "calc", "calc_binding": "calc",
    "calc_run": "calc", "binding": "calc", "test_record": "test",
    "inspection_record": "inspection", "demonstration_record": "demonstration",
}


def _actor(ev_or_prov):
    a = (ev_or_prov or {}).get("actor") or (ev_or_prov or {}).get("role") or ""
    return str(a).strip().casefold()


def _versions(e):
    vs = (e or {}).get("versions") or {}
    return [vs[k] for k in sorted(vs, key=lambda x: int(x) if str(x).isdigit() else 0)]


def _content(data, requirement=False):
    if not isinstance(data, dict):
        return {}
    skip = CONTROL | ({"verification"} if requirement else set())
    out = {k: v for k, v in data.items() if k not in skip}
    if requirement and isinstance(out.get("clause_pointer"), dict):
        cp = out["clause_pointer"]
        out["clause_pointer"] = {"doc_id": cp.get("doc_id"), "quote_sha256": cp.get("quote_sha256")}
    return out


def authors(e, requirement=False):
    """Actors who created or substantively changed an entity."""
    out = set()
    prev = None
    for v in _versions(e):
        cur = (_content(v.get("data"), requirement), v.get("field_provenance") or {})
        if prev is None or cur != prev:
            a = _actor(v.get("provenance"))
            if a:
                out.add(a)
        prev = cur
    return out


def _present(v):
    return v is not None and v != "" and v != [] and v != {}


def _list(v):
    if isinstance(v, str):
        return [v]
    return list(v) if isinstance(v, list) else []


def linked_targets(st, rid, d):
    from .predicates import requirement_targets
    ents = st.get("entities") or {}
    out = list(requirement_targets(d, entities=ents, self_id=rid))
    for a in _list(d.get("allocations")):
        s = a.get("subject") if isinstance(a, dict) else a
        if isinstance(s, str) and s and s not in out and s != rid:
            out.append(s)
    return out


def declared_plans(d):
    if "verification_plan" in d:
        return d["verification_plan"]
    if "verification_method" in d:
        return [{"id": "default", "method": d["verification_method"], "criteria": "all"}]
    legacy = d.get("verification")
    if isinstance(legacy, dict) and legacy.get("method") in METHODS:
        return [{"id": "default", "method": legacy["method"], "criteria": "all"}]
    return []


def validate_plan(d):
    from .predicates import requirement_constraints_with_cases
    plans = declared_plans(d)
    if not isinstance(plans, list) or not plans:
        return ["declare verification_plan[] with a method: analysis, inspection, demonstration or test"]
    errs, ids = [], set()
    n = len(requirement_constraints_with_cases(d))
    for p in plans:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p["id"]:
            errs.append("each verification_plan entry needs a string id")
            continue
        if p["id"] in ids:
            errs.append(f"duplicate verification plan id '{p['id']}'")
        ids.add(p["id"])
        if p.get("method") not in METHODS:
            errs.append(f"invalid verification method {p.get('method')!r}; use analysis, inspection, demonstration or test")
        c = p.get("criteria", "all")
        if c != "all" and not (
            isinstance(c, list) and c and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n for i in c)
        ):
            errs.append(f"verification plan '{p['id']}': criteria must be 'all' or a non-empty list of constraint indexes")
    return errs


def _candidate(v):
    if isinstance(v, dict):
        if v.get("posture") == "candidate":
            return True
        return any(_candidate(x) for x in v.values())
    if isinstance(v, list):
        return any(_candidate(x) for x in v)
    return False


def _field_candidate(data, field):
    if not isinstance(data, dict) or not isinstance(field, str):
        return False
    v = data.get(field.split("@")[0].split(".")[0])
    if isinstance(v, dict):
        if v.get("posture") == "candidate":
            return True
        stage = field.split("@")[1] if "@" in field else v.get("governing")
        stages = v.get("stages")
        if isinstance(stages, dict) and stage in stages:
            s = stages[stage]
            if isinstance(s, dict) and (s.get("posture") == "candidate" or _is_cand(s.get("value"))):
                return True
    return False


def _is_cand(v):
    return isinstance(v, dict) and v.get("posture") == "candidate"


def _policy(st):
    from .governance import load_authority_policy
    return load_authority_policy(st=st)


def _denied(policy, role, action, rid):
    from .governance import _rule_matches
    return any(
        isinstance(r, dict) and str(r.get("effect", "allow")).lower() == "deny"
        and _rule_matches(r, role, action, "requirement", rid, f)
        for r in policy.get("rules") or []
        for f in ("*", "verification")
    )


def authority_problem(st, ev, rid):
    from .governance import check_action_allowed
    role = ev.get("role") or ""
    perms = core.store_permissions().get(role, set())
    if role not in core.store_roles() or not ({"propose", "verify"} & set(perms)):
        return f"role '{role}' is not authorized to verify requirements"
    pol = _policy(st)
    if pol.get("mode") != "enforce":
        return None
    if _denied(pol, role, "verify_requirement", rid):
        return f"role '{role}' explicitly denied 'verify_requirement' on {rid}"
    ok, why = check_action_allowed(pol, role, "verify_requirement", "requirement", rid, "verification")
    if ok:
        return None
    # Existing policies predate verify_requirement: approving roles retain verification authority
    # unless the policy declares a specific verification rule.
    explicit = any(
        isinstance(r, dict) and "verify_requirement" in _list(r.get("actions"))
        for r in pol.get("rules") or []
    )
    if not explicit:
        ok2, _ = check_action_allowed(pol, role, "approve", "requirement", rid, "verification")
        if ok2:
            return None
    return why


def _predicate_eval(st, rid, req):
    from .predicates import (
        CONSTRAINT_OPS, REF_OPS, evaluate_requirement_predicates, format_violation,
        parse_constraint_ref, requirement_constraints_with_cases,
    )
    ents = st["entities"]
    d = req.get("data") or {}
    targets = linked_targets(st, rid, d)
    problems = []
    for key in ("constraints", "cases"):
        if key in d and d[key] is not None and not isinstance(d[key], list):
            problems.append(f"{rid}.{key} must be a list")
    cons = [] if problems else requirement_constraints_with_cases(d)
    raw_count = len(d.get("constraints") or []) if isinstance(d.get("constraints"), list) else 0
    for case in d.get("cases") or [] if isinstance(d.get("cases") or [], list) else []:
        if not isinstance(case, dict):
            problems.append(f"{rid} has an invalid operating case")
        else:
            cs = case.get("constraints") or []
            raw_count += len(cs) if isinstance(cs, list) else 0
    if raw_count != len(cons) and not problems:
        problems.append(f"{rid} has an invalid constraint")
    for c, _ in cons:
        op = c.get("op")
        if op in ("ordered", "ordering"):
            continue
        if not isinstance(c.get("field"), str) or not c.get("field") or op not in CONSTRAINT_OPS:
            problems.append(f"{rid} has an invalid or unsupported constraint: {c!r}")
        elif op == "all_equal" and len(targets) < 2:
            problems.append(f"{rid}: all_equal needs at least two targets")
    for tid in targets:
        if tid not in ents:
            problems.append(f"missing target '{tid}'")
        else:
            for c, _ in cons:
                field = c.get("field")
                if isinstance(c.get("stage"), str) and isinstance(field, str) and "@" not in field:
                    field = f"{field}@{c['stage'].strip()}"
                if _field_candidate(ents[tid].get("data"), field):
                    problems.append(f"{tid}.{field} is an unconfirmed candidate")
    if cons and not targets:
        problems.append(f"{rid} has constraints but no linked targets")
    refs_e, refs_c = [], []
    for c, _ in cons:
        if c.get("op") in REF_OPS:
            kind, ref, _ = parse_constraint_ref(c, c.get("field"), ents)
            if kind == "entity" and ref not in refs_e:
                refs_e.append(ref)
            elif kind == "calc" and ref not in refs_c:
                refs_c.append(ref)
    violations = []
    if cons and targets and not problems:
        rd = dict(d)
        rd.pop("target_kind", None)
        rd["target"] = targets
        shadow = dict(ents)
        shadow[rid] = dict(req, data=rd)
        ignore = [k for k, e in ents.items() if k != rid and isinstance(e, dict) and e.get("kind") == "requirement"]
        violations = evaluate_requirement_predicates(shadow, ignore_requirements=ignore, st=dict(st, entities=shadow), apply_waivers=False)
    return {
        "targets": targets, "constraints": cons, "problems": problems,
        "violations": violations, "ref_entities": refs_e, "ref_calcs": refs_c,
        "format": format_violation,
    }


def _times(ev=None, eval_time=None):
    if eval_time:
        return [eval_time]
    out = [core.now_iso()]
    if ev and ev.get("timestamp"):
        # A backdated event must not revive an expired waiver; a later timestamp is also checked.
        from .waivers import _iso_gt
        if _iso_gt(ev["timestamp"], out[0]):
            out.append(ev["timestamp"])
    return out


def waiver_problem(st, wid, rid, times, raw=None):
    from .predicates import _layer_info, evaluate_requirement_predicates
    from .waivers import _iso_gt, evaluate_waiver_state
    from .governance import check_action_allowed
    w = (st.get("waivers") or {}).get(wid)
    if not w:
        return f"waiver '{wid}' not found"
    if w.get("requirement") != rid:
        return f"waiver '{wid}' does not cover {rid}"
    if w.get("closed"):
        return f"waiver '{wid}' is closed"
    for t in times:
        if w.get("expires_at") and _iso_gt(t, w["expires_at"]):
            return f"waiver '{wid}' expired at {w['expires_at']}"
    granter = _actor(w)
    if w.get("requested_by") and granter == str(w["requested_by"]).strip().casefold():
        return f"waiver '{wid}' was approved by its own requester"
    pol = _policy(st)
    wrole = w.get("role") or ""
    if pol.get("mode") == "enforce" and pol.get("rules"):
        ok, _ = check_action_allowed(pol, wrole, "waive_requirement", "requirement", rid, "*")
        if not ok:
            return f"waiver '{wid}' was not granted by a role authorized to waive requirements"
    elif pol.get("mode") != "enforce":
        if "verify" not in core.store_permissions().get(wrole, set()):
            return f"waiver '{wid}' was not granted by a verifying role"
    req = st["entities"].get(rid) or {}
    d = req.get("data") or {}
    floors = set(core.store_code_layers())
    from .predicates import requirement_constraints_with_cases
    is_floor = _layer_info(d, floors)[1] or any(
        _layer_info(d, floors, c)[1] for c, _ in requirement_constraints_with_cases(d)
    )
    if is_floor and not pol.get("allow_floor_waivers"):
        return f"waiver '{wid}' cannot cover mandatory floor requirement {rid}"
    if w.get("approval_ref"):
        ap = next((a for a in st.get("approvals") or [] if a.get("event_id") == w["approval_ref"]), None)
        if not ap or ap.get("decision") not in ("approved", "waived") or ap.get("subject") not in (wid, rid):
            return f"waiver '{wid}' has no valid approval '{w['approval_ref']}'"
    if raw is None:
        raw = evaluate_requirement_predicates(st["entities"], st=st, apply_waivers=False)
    for t in times:
        ws = evaluate_waiver_state(st, w, eval_time=t, raw_violations=raw)
        if ws["state"] in ("closed", "expired", "needs_reapproval") or ws.get("basis_reasons"):
            return f"waiver '{wid}' is {ws['state']}" + (
                ": " + "; ".join(ws["basis_reasons"]) if ws.get("basis_reasons") else ""
            )
        if ws["state"] == "ready_to_close" and w.get("conditions"):
            bad = [v for v in raw if v.get("requirement_id") in _list(w.get("conditions"))]
            if bad:
                return f"waiver '{wid}' conditions are not satisfied"
    return None


def _parse_evidence(item):
    if isinstance(item, str) and item:
        if item.startswith("predicate:"):
            return "predicate", item[len("predicate:"):]
        return None, item
    if isinstance(item, dict):
        ref = item.get("ref")
        kind = item.get("kind", item.get("type"))
        if isinstance(ref, str) and ref and (kind is None or isinstance(kind, str)):
            if _candidate(item):
                return "candidate", ref
            if ref.startswith("predicate:") and kind in (None, "predicate", "predicates"):
                ref = ref[len("predicate:"):]
                kind = "predicate"
            return ALIASES.get(kind, kind), ref
    return "invalid", ""


def _find_calc(st, ref):
    bindings = st.get("bindings") or {}
    if ref in bindings:
        return ref, True
    for bid, b in bindings.items():
        runs = b.get("runs") or []
        for i, run in enumerate(runs):
            if run.get("event_id") == ref:
                return bid, i == len(runs) - 1
    return None, False


def _resolve(st, item):
    kind, ref = _parse_evidence(item)
    if kind in ("invalid", "candidate"):
        return kind, ref, None
    actual, obj = None, None
    if kind == "predicate":
        return "predicate", ref, None
    if ref in (st.get("waivers") or {}):
        actual, obj = "waiver", st["waivers"][ref]
    else:
        bid, latest = _find_calc(st, ref)
        if bid is not None:
            actual, obj = "calc", (st["bindings"][bid], latest)
        elif ref in (st.get("entities") or {}):
            obj = st["entities"][ref]
            data = obj.get("data") or {}
            if obj.get("kind") == "document" and isinstance(data, dict):
                actual = data.get("record_type")
    if actual is None:
        return "invalid", ref, None
    if kind is not None and kind not in (actual, "document", "entity"):
        return "mismatch", ref, actual
    return actual, ref, obj


def _calc_related(st, bid, b, rid, evinfo):
    if bid in evinfo["ref_calcs"]:
        return True
    result = b.get("result")
    if isinstance(result, dict):
        declared = result.get("requirement")
        if declared is not None:
            return declared == rid or rid in _list(declared)
    targets = set(evinfo["targets"]) | set(evinfo["ref_entities"])
    from .calcs_dag import binding_state
    try:
        deps = binding_state(st, b).get("depends_on") or []
    except SotError:
        deps = []
    for sel in b.get("inputs") or [{"selector": "*"}]:
        if not isinstance(sel, dict):
            continue
        s = sel.get("selector", "")
        if s == "id:" + rid or rid in _list(sel.get("requirements")):
            return True
        for tid in targets:
            e = st["entities"].get(tid)
            if not e:
                continue
            if s == "*" or s == "id:" + tid or s == "kind:" + str(e.get("kind")):
                return True
            if isinstance(s, str) and s.startswith("tag:") and s[4:] in (e.get("tags") or []):
                return True
        if sel.get("kind") and any((st["entities"].get(t) or {}).get("kind") == sel.get("kind") for t in targets):
            return True
    return any(dp in evinfo["ref_calcs"] for dp in deps)


def _explicit_failure(result):
    if not isinstance(result, dict):
        return False
    containers = [result]
    if isinstance(result.get("summary"), dict):
        containers.append(result["summary"])
    for c in containers:
        for k in ("passed", "pass", "ok", "success"):
            if k in c and c[k] is False:
                return True
        for k in ("status", "result", "result_status", "verdict", "compliance", "outcome"):
            v = c.get(k)
            if isinstance(v, str) and v.lower() in {
                "fail", "failed", "failure", "error", "indeterminate", "non_compliant", "non-compliant"
            }:
                return True
    return False


def _calc_problem(st, bid, b, latest, rid, info):
    from .calcs_dag import binding_state
    if b.get("retired"):
        return f"calculation '{bid}' is retired"
    if b.get("run_state") != "complete" or b.get("result") is None:
        return f"calculation '{bid}' has no completed result"
    if not latest:
        return f"calculation result for '{bid}' has been superseded by a later run"
    bs = binding_state(st, b)
    if bs.get("freshness") != "fresh" or bs.get("live_freshness") != "current" or bs.get("missing_expected_inputs"):
        return f"calculation '{bid}' is not current"
    if _explicit_failure(b.get("result")):
        return f"calculation '{bid}' did not pass"
    if _candidate(b.get("result")):
        return f"calculation '{bid}' is an unconfirmed candidate"
    if not _calc_related(st, bid, b, rid, info):
        return f"calculation '{bid}' is not linked to {rid} or its targets"
    if not info["constraints"]:
        r = b.get("result")
        explicit = False
        if isinstance(r, dict):
            for c in (r, r.get("summary") if isinstance(r.get("summary"), dict) else {}):
                if c.get("passed") is True or c.get("pass") is True or any(
                    str(c.get(k, "")).lower() in ("pass", "passed") for k in ("status", "result", "verdict", "outcome")
                ):
                    explicit = True
        if not explicit:
            return f"calculation '{bid}' needs an explicit passing result for a requirement without predicates"
    return None


def _record_targets(d):
    out = []
    for k in ("targets", "target", "inspected_item", "subject"):
        out.extend(x for x in _list(d.get(k)) if isinstance(x, str))
    return out


def _artifacts(d):
    out = []
    if "artifact_ref" in d:
        out.append(d["artifact_ref"])
    if isinstance(d.get("artifact_refs"), list):
        out.extend(d["artifact_refs"])
    return out


def _instruments(d):
    out = []
    for k in ("instrument", "instrument_id"):
        if isinstance(d.get(k), str):
            out.append(d[k])
    ms = d.get("measurements")
    vals = list(ms.values()) if isinstance(ms, dict) else ms if isinstance(ms, list) else []
    for m in vals:
        if isinstance(m, dict):
            for k in ("instrument", "instrument_id"):
                if isinstance(m.get(k), str):
                    out.append(m[k])
    return list(dict.fromkeys(out))


def _record_problem(st, kind, ref, ent, rid, info, plan):
    from .artifacts import validate_artifact_ref_shape
    d = ent.get("data") or {}
    reqs = _list(d.get("requirement")) + _list(d.get("requirements"))
    if rid not in reqs:
        return f"{kind} record '{ref}' does not identify requirement {rid}"
    if str(d.get("result", d.get("outcome", ""))).lower() not in ("pass", "passed"):
        return f"{kind} record '{ref}' is not a passing result"
    if _candidate(d):
        return f"{kind} record '{ref}' contains an unconfirmed candidate"
    targets = _record_targets(d)
    linked = set(info["targets"])
    ents = st["entities"]
    if linked:
        if not targets or any(t not in linked for t in targets):
            return f"{kind} record '{ref}' must identify the linked target(s) of {rid}"
    for t in targets:
        if t not in ents:
            return f"{kind} record '{ref}' refers to missing target '{t}'"
    arts = _artifacts(d)
    for a in arts:
        errs = validate_artifact_ref_shape(a)
        if errs:
            return f"{kind} record '{ref}': invalid artifact: {errs[0]}"
    if kind == "inspection":
        if not _present(d.get("inspected_item")) or not _present(d.get("revision")):
            return f"inspection record '{ref}' needs inspected_item and revision"
        item = ents.get(d.get("inspected_item")) if isinstance(d.get("inspected_item"), str) else None
        if item:
            idata = item.get("data") or {}
            valid = {str(item.get("version"))}
            if idata.get("revision") is not None:
                valid.add(str(idata["revision"]))
            if str(d["revision"]) not in valid:
                return f"inspection record '{ref}' does not match the current revision of {d['inspected_item']}"
        if not _present(d.get("findings")) and not arts:
            return f"inspection record '{ref}' needs findings or artifact_ref"
    elif kind == "demonstration":
        if not _present(d.get("scenario")):
            return f"demonstration record '{ref}' needs the observed scenario"
        event = d.get("event")
        if event:
            from .snapshots import ensure_events
            found = next((e for e in ensure_events(st) if e.get("event_id") == event), None)
            if not found:
                return f"demonstration record '{ref}' refers to missing event '{event}'"
        elif not arts:
            return f"demonstration record '{ref}' needs an observed event or artifact_ref"
    elif kind == "test":
        for k in ("procedure", "conditions"):
            if not _present(d.get(k)):
                return f"test record '{ref}' needs {k}"
        if plan.get("procedure") and d.get("procedure") != plan.get("procedure"):
            return f"test record '{ref}' does not use planned procedure '{plan.get('procedure')}'"
        if not _present(d.get("measurements")) and not arts:
            return f"test record '{ref}' needs measurements or artifact_ref"
        if "results" in d and not _present(d.get("results")):
            return f"test record '{ref}' needs results"
        if _explicit_failure(d) or _explicit_failure(d.get("results")) or _explicit_failure(d.get("measurements")):
            return f"test record '{ref}' contains a failing result"
        cal = _calibration_problem(st, ent)
        if cal:
            return cal
    return None


def _calibration_problem(st, ent):
    from .temporal import _is_within_calibration, get_instrument_calibration, parse_iso_dt
    d = ent.get("data") or {}
    prov = ent.get("provenance") or {}
    when = d.get("measured_at") or prov.get("timestamp")
    for iid in _instruments(d):
        inst = st["entities"].get(iid)
        if not inst or inst.get("kind") != "instrument":
            return f"test instrument '{iid}' not found"
        cal = get_instrument_calibration(inst)
        if not cal:
            return f"test instrument '{iid}' has no calibration window"
        try:
            dtv = parse_iso_dt(when)
            ok, why = _is_within_calibration(dtv, cal)
        except (SotError, TypeError, ValueError):
            return f"test instrument '{iid}' calibration cannot be checked"
        if not ok:
            return f"test measurement is outside calibration window of '{iid}' ({why})"
        for dr in st.get("calibration_drifts") or []:
            if dr.get("instrument") == iid and dr.get("out_of_tolerance_since"):
                if dtv >= parse_iso_dt(dr["out_of_tolerance_since"]) and (
                    not dr.get("detected_at") or dtv <= parse_iso_dt(dr["detected_at"])
                ):
                    return f"test instrument '{iid}' drifted during the measurement"
    return None


def _coverage(st, wid, info, rid):
    """Whether a waiver covers every target/constraint of a qualitative or whole requirement."""
    from .waivers import waiver_matches_violation
    w = st["waivers"][wid]
    if not w.get("targets"):
        return True
    cons = info["constraints"] or [({"field": None, "op": None}, None)]
    return bool(info["targets"]) and all(
        waiver_matches_violation(w, {
            "requirement_id": rid,
            "target": t,
            "field": (f"{c.get('field')}@{c['stage'].strip()}" if isinstance(c.get("stage"), str) and c.get("stage").strip() and "@" not in str(c.get("field")) else c.get("field")),
            "case": case,
        })
        for t in info["targets"] for c, case in cons
    )


