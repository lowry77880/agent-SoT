"""Machine-enforced requirement-to-entity predicate evaluation (v1.1–v1.4).

Evaluates declarative `target` / `target_kind` + `constraints` on requirement entities against
target entity `data` fields. Supports:
  - Dotted paths
  - Scalar/set ops: <=, <, >=, >, ==, !=, in, not_in
  - Presence ops (v1.4): exists, non_empty
  - Cross-entity & calc-bound ops (v1.4–v1.7.1): eq_ref, gte_ref, lte_ref, gt_ref, lt_ref, all_equal
  - Wildcard / kind targeting (v1.4): target_kind, target patterns like "pipeline_section.*" or "*"
  - Delta-violation / monotonic-repair diffing (v1.4): diff_requirement_violations()
Used by simulate, propose, and validate.
"""
import fnmatch

import os
from . import core
from .core import SotError, read_json, store_code_layers
_SPATIAL_SKIP_FIELDS = frozenset({"endpoint_tolerance", "endpoint_tolerance_m", "route_endpoint_tolerance", "tolerance_m", "tolerance", "min_clash_gap", "min_clash_gap_m", "clash_gap", "clash_gap_m", "min_clearance_gap", "min_clearance_gap_m", "clearance_gap", "clearance_margin", "clearance_margin_m", "min_slope", "slope", "line_slope", "pipe_slope", "minimum_slope"})
from .quantities import build_unit_table, eval_quantity_predicate, is_quantity

__all__ = [
    "CONSTRAINT_OPS",
    "REF_OPS",
    "RequirementViolationError",
    "get_dotted",
    "extract_binding_output",
    "parse_constraint_ref",
    "eval_constraint_op",
    "requirement_targets",
    "evaluate_requirement_predicates",
    "violation_key",
    "diff_requirement_violations",
    "format_violation",
]

REF_OPS = ("eq_ref", "gte_ref", "lte_ref", "gt_ref", "lt_ref")

_REF_OP_SYMBOLS = {
    "eq_ref": "==",
    "gte_ref": ">=",
    "lte_ref": "<=",
    "gt_ref": ">",
    "lt_ref": "<",
}

CONSTRAINT_OPS = (
    "<=", "<", ">=", ">", "==", "!=", "in", "not_in",
    "exists", "non_empty", "eq_ref", "gte_ref", "lte_ref", "gt_ref", "lt_ref", "all_equal",
)


class RequirementViolationError(SotError):
    """Raised when a proposed entity create/revision introduces or worsens an active floor-layer violation."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations or [])
        summary = "; ".join(format_violation(v) for v in self.violations[:3])
        super().__init__(f"requirement violation on {subject}: {summary}")


def get_dotted(obj, path):
    """Traverse a dotted path (optionally 'field@stage') via unified FieldClaim layer. Returns (found, value)."""
    if not isinstance(path, str) or not path:
        return False, None
    from .claims import resolve_value
    ok, val, _ = resolve_value(obj, path, include_candidates=False)
    return ok, val


def _strict_eq(a, b):
    """Equality that does not conflate bool with int (True != 1, False != 0)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _load_manifest_doc():
    mp = os.path.join(core.ROOT, "manifest.json")
    if os.path.isfile(mp):
        try:
            doc = read_json(mp)
            return doc if isinstance(doc, dict) else {}
        except Exception:
            return {}
    return {}


def eval_constraint_op_detail(actual, op, expected, found=True, unit_table=None, mdoc=None):
    """Evaluate one single-entity predicate. Returns (status, reason_or_none) where status is pass|fail|indeterminate."""
    if op in ("<=", "<", ">=", ">", "==", "!=") and found and (is_quantity(actual) or is_quantity(expected)):
        res = eval_quantity_predicate(actual, op, expected, unit_table=unit_table, mdoc=mdoc)
        return res["status"], res["reason"]
    ok, reason = eval_constraint_op(actual, op, expected, found=found)
    return ("pass" if ok else "fail"), reason


def eval_constraint_op(actual, op, expected, found=True, unit_table=None, mdoc=None):
    """Evaluate one single-entity predicate (actual <op> expected). Returns (passed, reason_or_none)."""
    if op in ("<=", "<", ">=", ">", "==", "!=") and found and (is_quantity(actual) or is_quantity(expected)):
        res = eval_quantity_predicate(actual, op, expected, unit_table=unit_table, mdoc=mdoc)
        return (res["status"] == "pass"), res["reason"]
    if op not in CONSTRAINT_OPS:
        return False, f"unsupported operator '{op}'"
    if op == "exists":
        want = True if expected is None else bool(expected)
        present = bool(found and actual is not None)
        if want:
            return (present, None if present else "field is missing (expected exists)")
        return (not present, None if not present else f"field is present ({actual!r}) but expected not to exist")
    if op == "non_empty":
        if not found or actual is None:
            return False, "field is missing (expected non_empty)"
        if isinstance(actual, str):
            ok = len(actual.strip()) > 0
        elif isinstance(actual, (list, dict)):
            ok = len(actual) > 0
        else:
            ok = True
        return (ok, None if ok else f"got empty value {actual!r}, expected non_empty")
    if op == "==":
        if not found:
            return False, f"field is missing (expected == {expected!r})"
        return (_strict_eq(actual, expected), None if _strict_eq(actual, expected) else f"got {actual!r}, expected == {expected!r}")
    if op == "!=":
        if not found:
            return True, None
        ok = not _strict_eq(actual, expected)
        return (ok, None if ok else f"got {actual!r}, expected != {expected!r}")
    if op == "in":
        if not isinstance(expected, list):
            return False, f"'in' constraint value must be a list, got {type(expected).__name__}"
        if not found:
            return False, f"field is missing (expected in {expected!r})"
        ok = any(_strict_eq(actual, item) for item in expected)
        return (ok, None if ok else f"got {actual!r}, expected one of {expected!r}")
    if op == "not_in":
        if not isinstance(expected, list):
            return False, f"'not_in' constraint value must be a list, got {type(expected).__name__}"
        if not found:
            return True, None
        ok = not any(_strict_eq(actual, item) for item in expected)
        return (ok, None if ok else f"got {actual!r}, must not be in {expected!r}")
    # Ordering ops: <=, <, >=, >
    if not found or actual is None:
        return False, f"field is missing (expected {op} {expected!r})"
    if _is_num(actual) and _is_num(expected):
        a, b = actual, expected
    elif isinstance(actual, str) and isinstance(expected, str):
        a, b = actual, expected
    else:
        return False, f"cannot compare {actual!r} {op} {expected!r}"
    if op == "<=":
        ok = a <= b
    elif op == "<":
        ok = a < b
    elif op == ">=":
        ok = a >= b
    else:
        ok = a > b
    return (ok, None if ok else f"got {actual!r}, expected {op} {expected!r}")


def requirement_targets(req_data, entities=None, self_id=None):
    """Extract target entity id list from requirement data.

    Supports:
      - 'target': entity id, list of ids, or wildcard patterns (e.g. 'pipeline_section.*', '*')
      - 'target_kind': entity kind string or list of kinds (matches all entities of those kinds)
      - 'applies_to': legacy fallback list of entity ids
    """
    if not isinstance(req_data, dict):
        return []
    raw_targets = []
    raw = req_data.get("target")
    if isinstance(raw, str) and raw:
        raw_targets.append(raw)
    elif isinstance(raw, list):
        raw_targets.extend(t for t in raw if isinstance(t, str) and t)
    elif "target_kind" not in req_data:
        applies = req_data.get("applies_to")
        if isinstance(applies, list):
            raw_targets.extend(t for t in applies if isinstance(t, str) and t)

    out = []
    seen = set()

    def _add(tid):
        if tid and tid != self_id and tid not in seen:
            seen.add(tid)
            out.append(tid)

    for t in raw_targets:
        if any(ch in t for ch in ("*", "?", "[")):
            if isinstance(entities, dict):
                for eid in sorted(entities.keys()):
                    if fnmatch.fnmatchcase(eid, t):
                        _add(eid)
        else:
            _add(t)

    tk = req_data.get("target_kind")
    if tk and isinstance(entities, dict):
        kinds = [tk] if isinstance(tk, str) else ([k for k in tk if isinstance(k, str)] if isinstance(tk, list) else [])
        if kinds:
            kind_set = set(kinds)
            for eid in sorted(entities.keys()):
                ent = entities[eid]
                if isinstance(ent, dict) and ent.get("kind") in kind_set:
                    _add(eid)
    return out


def _layer_info(req_data, floors, constraint=None):
    """Resolve (layer_name, is_floor) for a constraint on a requirement entity."""
    c_layer = constraint.get("layer") if isinstance(constraint, dict) else None
    if isinstance(c_layer, str) and c_layer:
        return c_layer, (c_layer in floors)
    d_layer = req_data.get("layer") if isinstance(req_data, dict) else None
    if isinstance(d_layer, str) and d_layer:
        return d_layer, (d_layer in floors)
    layers = req_data.get("layers") if isinstance(req_data, dict) else None
    if isinstance(layers, list) and layers:
        names = [L.get("layer") for L in layers if isinstance(L, dict) and isinstance(L.get("layer"), str)]
        for ln in names:
            if ln in floors:
                return ln, True
        if names:
            return names[-1], False
    return None, False


def _resolve_eq_ref(constraint, default_field, entities):
    """Resolve (ref_entity_id, ref_field) for an eq_ref constraint."""
    if isinstance(constraint.get("ref_entity"), str) and constraint["ref_entity"]:
        return constraint["ref_entity"], constraint.get("ref_field") or default_field
    val = constraint.get("value")
    if not isinstance(val, str) or not val:
        return None, None
    if ":" in val:
        ent_id, _, fpath = val.partition(":")
        return ent_id, (fpath or default_field)
    if val in entities:
        return val, default_field
    # Match longest known entity id prefix followed by "."
    best = None
    for eid in entities:
        if val.startswith(eid + ".") and (best is None or len(eid) > len(best)):
            best = eid
    if best is not None:
        return best, val[len(best) + 1:]
    # Fallback: first two dotted segments are entity id (kind.name)
    parts = val.split(".")
    if len(parts) >= 3:
        return ".".join(parts[:2]), ".".join(parts[2:])
    return val, default_field


def extract_binding_output(result, output_key):
    """Extract (found, value) from a calc binding result dict.

    Checks dotted path directly on result first, then falls back to result['summary']
    when output_key has no dots so both 'min_pipe_id_in' and 'summary.min_pipe_id_in' work.
    """
    if not isinstance(result, dict) or not isinstance(output_key, str) or not output_key:
        return False, None
    found, val = get_dotted(result, output_key)
    if found:
        return True, val
    if "." not in output_key and isinstance(result.get("summary"), dict):
        found, val = get_dotted(result["summary"], output_key)
        if found:
            return True, val
    return False, None


def parse_constraint_ref(constraint, default_field, entities):
    """Parse a *_ref constraint reference.

    Returns:
      ("calc", binding_id, output_key)   for calc binding result references
      ("entity", entity_id, field_path)  for entity field references
      (None, None, None)                 if unparseable
    """
    if not isinstance(constraint, dict):
        return None, None, None
    val = constraint.get("value")
    if isinstance(val, dict) and isinstance(val.get("binding"), str) and val["binding"]:
        out_key = val.get("output") or val.get("field") or default_field
        return "calc", val["binding"], str(out_key)
    if isinstance(constraint.get("ref_binding"), str) and constraint["ref_binding"]:
        out_key = constraint.get("ref_output") or constraint.get("ref_field") or default_field
        return "calc", constraint["ref_binding"], str(out_key)
    if isinstance(val, str) and val.startswith("calc:"):
        rest = val[5:]
        if ":" in rest:
            bid, _, out_key = rest.partition(":")
            return "calc", bid, (out_key or default_field)
        return "calc", rest, default_field
    if isinstance(val, dict) and isinstance(val.get("entity"), str) and val["entity"]:
        return "entity", val["entity"], str(val.get("field") or default_field)
    ref_eid, ref_field = _resolve_eq_ref(constraint, default_field, entities)
    if ref_eid:
        return "entity", ref_eid, ref_field
    return None, None, None


def _eval_ref_comparison(actual, op, ref_val, ref_label, tolerance=None, unit_table=None, mdoc=None):
    """Evaluate actual <op> ref_val for one of REF_OPS. Returns (passed, reason_or_none)."""
    sym = _REF_OP_SYMBOLS[op]
    if is_quantity(actual) or is_quantity(ref_val):
        res = eval_quantity_predicate(actual, sym, ref_val, unit_table=unit_table, mdoc=mdoc)
        return (res["status"] == "pass"), res["reason"]
    tol = float(tolerance) if (_is_num(tolerance) and tolerance >= 0) else 0.0
    if op == "eq_ref":
        if tol > 0 and _is_num(actual) and _is_num(ref_val):
            ok = abs(actual - ref_val) <= tol
        else:
            ok = _strict_eq(actual, ref_val)
        return (ok, None if ok else f"got {actual!r}, expected == {ref_label} ({ref_val!r})")
    if _is_num(actual) and _is_num(ref_val):
        if op == "gte_ref":
            ok = (actual + tol) >= ref_val
        elif op == "lte_ref":
            ok = (actual - tol) <= ref_val
        elif op == "gt_ref":
            ok = (actual + tol) > ref_val
        else:
            ok = (actual - tol) < ref_val
        return (ok, None if ok else f"got {actual!r}, expected {sym} {ref_label} ({ref_val!r})")
    if isinstance(actual, str) and isinstance(ref_val, str):
        if op == "gte_ref":
            ok = actual >= ref_val
        elif op == "lte_ref":
            ok = actual <= ref_val
        elif op == "gt_ref":
            ok = actual > ref_val
        else:
            ok = actual < ref_val
        return (ok, None if ok else f"got {actual!r}, expected {sym} {ref_label} ({ref_val!r})")
    return False, f"cannot compare {actual!r} {sym} {ref_label} ({ref_val!r})"


def format_violation(v):
    """Format one entity-constraint violation dict as a concise string."""
    layer_tag = f"[{v['layer']}]" if v.get("layer") else "[requirement]"
    default_reason = f"got {v.get('actual')!r}, expected {v['op']} {v.get('expected')!r}"
    base = (
        f"{v['requirement_id']} {layer_tag} on {v['target']}.{v['field']}: "
        f"{v.get('reason') or default_reason}"
    )
    if v.get("message"):
        return f"{base} ({v['message']})"
    return base


def violation_key(v):
    """Deterministic identity key for a single requirement violation."""
    return (
        v.get("requirement_id"),
        v.get("target"),
        v.get("field"),
        v.get("op"),
    )


def diff_requirement_violations(before_viols, after_viols, touched_subjects=None):
    """Compute delta-violation / monotonic-repair diff between before and after violation lists.

    Returns dict:
      - introduced: violations present in after but not before
      - worsened:   pre-existing violations on a touched subject whose value changed without fixing
      - resolved:   violations present in before but not after
      - remaining:  pre-existing violations unchanged (or on untouched subjects)
      - blocking:   introduced + worsened
    """
    before_map = {violation_key(v): v for v in (before_viols or [])}
    after_map = {violation_key(v): v for v in (after_viols or [])}
    touched = set(touched_subjects) if touched_subjects is not None else None

    introduced = []
    worsened = []
    remaining = []
    resolved = [v for k, v in before_map.items() if k not in after_map]

    for k, v in after_map.items():
        if k not in before_map:
            if touched is not None and v.get("requirement_id") in touched and v.get("target") not in touched:
                remaining.append(v)
            else:
                introduced.append(v)
        else:
            prev = before_map[k]
            is_touched = (
                (touched is None)
                or (v.get("target") in touched)
                or (v.get("ref_target") in touched)
                or (v.get("ref_binding") in touched)
            )
            val_changed = (
                bool(v.get("missing")) != bool(prev.get("missing"))
                or bool(v.get("unverified")) != bool(prev.get("unverified"))
                or not _strict_eq(v.get("actual"), prev.get("actual"))
                or not _strict_eq(v.get("expected"), prev.get("expected"))
            )
            if is_touched and val_changed:
                worsened.append(v)
            else:
                remaining.append(v)

    return {
        "introduced": introduced,
        "worsened": worsened,
        "resolved": resolved,
        "remaining": remaining,
        "blocking": introduced + worsened,
    }


def requirement_constraints_with_cases(rdata):
    """Yield (constraint_dict, case_name_or_none) from data.constraints and optional data.cases."""
    if not isinstance(rdata, dict):
        return []
    out = []
    for c in rdata.get("constraints") or []:
        if isinstance(c, dict):
            cname = c.get("case")
            out.append((c, str(cname) if cname else None))
    for case_obj in rdata.get("cases") or []:
        if not isinstance(case_obj, dict):
            continue
        cname = case_obj.get("name") or case_obj.get("case")
        cname_s = str(cname) if cname else None
        for c in case_obj.get("constraints") or []:
            if isinstance(c, dict):
                out.append((c, str(c.get("case")) if c.get("case") else cname_s))
    return out


def evaluate_requirement_predicates(entities, floors=None, only_targets=None, ignore_requirements=None, bindings=None, st=None, binding_aliases=None, apply_waivers=True, eval_time=None):
    """Evaluate active requirement constraints against target entity data (and calc bindings).

    Returns a deterministic list of violation dicts sorted by (requirement_id, target, field).
    """
    if not isinstance(entities, dict):
        return []
    floor_set = set(store_code_layers()) if floors is None else set(floors)
    target_filter = set(only_targets) if only_targets is not None else None
    unit_table = build_unit_table(st)
    mdoc = _load_manifest_doc()
    ignore_set = set(ignore_requirements) if ignore_requirements else set()
    if bindings is None and isinstance(st, dict):
        bindings = st.get("bindings") or {}
    freshness_cache = {}

    def _calc_freshness(bid, b):
        if b is None:
            return "missing"
        if b.get("retired"):
            return "retired"
        if bid in freshness_cache:
            return freshness_cache[bid]
        if isinstance(st, dict) and st.get("input_sets") and b.get("input_set") in st["input_sets"]:
            from .calcs_dag import binding_state, select_inputs
            from .core import sha
            bs = binding_state(st, b)
            fr = bs["freshness"]
            if fr == "fresh" and b.get("input_hash") and b.get("inputs"):
                eval_snap = {"entities": entities, "requirements": {}}
                cur_eval_hash = sha(select_inputs(eval_snap, b["inputs"], st=st, exclude_binding_id=bid))
                if cur_eval_hash != b["input_hash"] or (entities is st.get("entities") and bs.get("live_freshness") == "not_current"):
                    fr = "not_current"
        else:
            fr = "fresh" if (b.get("run_state") == "complete" and b.get("result") is not None) else "unrun"
        freshness_cache[bid] = fr
        return fr

    violations = []
    for rid in sorted(entities.keys()):
        if rid in ignore_set:
            continue
        req = entities[rid]
        if not isinstance(req, dict) or req.get("kind") != "requirement":
            continue
        rdata = req.get("data")
        if not isinstance(rdata, dict):
            continue
        constraints_with_cases = requirement_constraints_with_cases(rdata)
        if not constraints_with_cases:
            continue
        targets = requirement_targets(rdata, entities=entities, self_id=rid)
        if not targets:
            continue
        existing_targets = [tid for tid in targets if isinstance(entities.get(tid), dict)]
        if not existing_targets:
            continue

        for c, case_name in constraints_with_cases:
            if not isinstance(c, dict):
                continue
            field = c.get("field")
            op = c.get("op")
            expected = c.get("value")
            if op in ("ordered", "ordering"):
                from .set_bindings import evaluate_ordering_constraint
                layer_name, is_floor = _layer_info(rdata, floor_set, constraint=c)
                violations.extend(evaluate_ordering_constraint(rid, c, case_name, layer_name, is_floor, existing_targets, entities, target_filter=target_filter, st=st))
                continue
            if not isinstance(field, str) or not field or not isinstance(op, str):
                continue
            if isinstance(c.get("stage"), str) and c["stage"].strip() and "@" not in field:
                field = f"{field}@{c['stage'].strip()}"
            layer_name, is_floor = _layer_info(rdata, floor_set, constraint=c)

            if op == "all_equal":
                if len(existing_targets) < 2:
                    continue
                vals = []
                for tid in existing_targets:
                    edata = entities[tid].get("data") if isinstance(entities[tid].get("data"), dict) else {}
                    found, actual = get_dotted(edata, field)
                    vals.append((tid, found, actual))
                found_vals = [a for (_, f, a) in vals if f]
                if len(found_vals) == len(vals) and all(_strict_eq(a, found_vals[0]) for a in found_vals[1:]):
                    continue
                # Pick reference value: explicit value if provided, else unique majority among found values, else first found
                if expected is not None:
                    ref_val = expected
                elif found_vals:
                    # Count occurrences using strict equality
                    buckets = []
                    for fv in found_vals:
                        placed = False
                        for b in buckets:
                            if _strict_eq(b[0], fv):
                                b[1] += 1
                                placed = True
                                break
                        if not placed:
                            buckets.append([fv, 1])
                    buckets.sort(key=lambda b: -b[1])
                    ref_val = buckets[0][0]
                else:
                    ref_val = None
                for tid, found, actual in vals:
                    if target_filter is not None and tid not in target_filter:
                        continue
                    if found and ref_val is not None and _strict_eq(actual, ref_val):
                        continue
                    reason = (
                        f"field is missing (expected all_equal == {ref_val!r} across {len(existing_targets)} targets)"
                        if not found
                        else f"got {actual!r}, expected all_equal == {ref_val!r} across {existing_targets}"
                    )
                    v = {
                        "requirement_id": rid,
                        "layer": layer_name,
                        "is_floor": is_floor,
                        "target": tid,
                        "field": field,
                        "op": op,
                        "expected": ref_val,
                        "actual": actual,
                        "missing": not found,
                        "reason": reason,
                    }
                    if case_name:
                        v["case"] = case_name
                    if c.get("message"):
                        v["message"] = str(c["message"])
                    violations.append(v)
                continue

            if op in REF_OPS:
                sym = _REF_OP_SYMBOLS[op]
                tol = c.get("tolerance")
                ref_kind, ref_id, ref_key = parse_constraint_ref(c, field, entities)
                if ref_kind == "calc":
                    eval_bid = binding_aliases.get(ref_id, ref_id) if isinstance(binding_aliases, dict) else ref_id
                    b = bindings.get(eval_bid) if isinstance(bindings, dict) else None
                    freshness = _calc_freshness(eval_bid, b)
                    ref_label = f"{ref_id}.{ref_key}"
                    if freshness != "fresh":
                        for tid in existing_targets:
                            if target_filter is not None and tid not in target_filter:
                                continue
                            edata = entities[tid].get("data") if isinstance(entities[tid].get("data"), dict) else {}
                            found, actual = get_dotted(edata, field)
                            if freshness == "not_current":
                                reason = f"unverified (calc not current): binding {ref_id} is valid for its pinned input set but not current against live state; recompute to verify {sym} {ref_label}"
                            elif freshness == "stale":
                                reason = f"unverified (calc stale): binding {ref_id} is stale; recompute to verify {sym} {ref_label}"
                            elif freshness == "unrun":
                                reason = f"unverified (calc unrun): binding {ref_id} has not been run yet"
                            elif freshness == "retired":
                                reason = f"unverified (calc retired): binding {ref_id} is retired"
                            else:
                                reason = f"unverified (calc missing): binding {ref_id} not found"
                            v = {
                                "requirement_id": rid,
                                "layer": layer_name,
                                "is_floor": is_floor,
                                "target": tid,
                                "field": field,
                                "op": op,
                                "expected": None,
                                "ref_binding": ref_id,
                                "ref_output": ref_key,
                                "unverified": True,
                                "binding_state": freshness,
                                "actual": actual,
                                "missing": not found,
                                "reason": reason,
                            }
                            if case_name:
                                v["case"] = case_name
                            if c.get("message"):
                                v["message"] = str(c["message"])
                            violations.append(v)
                        continue
                    ref_found, ref_val = extract_binding_output(b.get("result"), ref_key)
                    for tid in existing_targets:
                        if target_filter is not None and tid not in target_filter:
                            continue
                        edata = entities[tid].get("data") if isinstance(entities[tid].get("data"), dict) else {}
                        found, actual = get_dotted(edata, field)
                        if not ref_found:
                            passed = False
                            reason = f"calc output {ref_label} is missing"
                        elif not found:
                            passed = False
                            reason = f"field is missing (expected {sym} {ref_label} ({ref_val!r}))"
                        else:
                            passed, reason = _eval_ref_comparison(actual, op, ref_val, ref_label, tolerance=tol, unit_table=unit_table, mdoc=mdoc)
                        if not passed:
                            v = {
                                "requirement_id": rid,
                                "layer": layer_name,
                                "is_floor": is_floor,
                                "target": tid,
                                "field": field,
                                "op": op,
                                "expected": ref_val,
                                "ref_binding": ref_id,
                                "ref_output": ref_key,
                                "actual": actual,
                                "missing": not found,
                                "reason": reason,
                            }
                            if case_name:
                                v["case"] = case_name
                            if c.get("message"):
                                v["message"] = str(c["message"])
                            violations.append(v)
                    continue

                ref_eid, ref_field = (ref_id, ref_key) if ref_kind == "entity" else (None, None)
                ref_ent = entities.get(ref_eid) if ref_eid else None
                ref_found, ref_val = (
                    get_dotted(ref_ent.get("data") if isinstance(ref_ent.get("data"), dict) else {}, ref_field)
                    if isinstance(ref_ent, dict)
                    else (False, None)
                )
                ref_label = f"{ref_eid}.{ref_field}"
                for tid in existing_targets:
                    if target_filter is not None and tid not in target_filter:
                        continue
                    edata = entities[tid].get("data") if isinstance(entities[tid].get("data"), dict) else {}
                    found, actual = get_dotted(edata, field)
                    if not ref_found:
                        passed = False
                        reason = f"reference {ref_label} is missing"
                    elif not found:
                        passed = False
                        reason = f"field is missing (expected {sym} {ref_label} ({ref_val!r}))"
                    else:
                        passed, reason = _eval_ref_comparison(actual, op, ref_val, ref_label, tolerance=tol, unit_table=unit_table, mdoc=mdoc)
                    if not passed:
                        v = {
                            "requirement_id": rid,
                            "layer": layer_name,
                            "is_floor": is_floor,
                            "target": tid,
                            "field": field,
                            "op": op,
                            "expected": ref_val,
                            "ref_target": ref_eid,
                            "ref_field": ref_field,
                            "actual": actual,
                            "missing": not found,
                            "reason": reason,
                        }
                        if case_name:
                            v["case"] = case_name
                        if c.get("message"):
                            v["message"] = str(c["message"])
                        violations.append(v)
                continue

            for tid in existing_targets:
                if target_filter is not None and tid not in target_filter:
                    continue
                ent = entities[tid]
                edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
                found, actual = get_dotted(edata, field)
                if not found and op not in ("exists", "non_empty") and str(field or "").strip().lower() in _SPATIAL_SKIP_FIELDS:
                    continue
                status, reason = eval_constraint_op_detail(actual, op, expected, found=found, unit_table=unit_table, mdoc=mdoc)
                if status != "pass":
                    v = {"requirement_id": rid, "layer": layer_name, "is_floor": is_floor, "target": tid, "field": field,
                         "op": op, "expected": expected, "actual": actual, "missing": not found, "reason": reason}
                    if status == "indeterminate":
                        v["status"] = "indeterminate"
                        v["indeterminate"] = True
                    if case_name:
                        v["case"] = case_name
                    if c.get("message"):
                        v["message"] = str(c["message"])
                    violations.append(v)

    if apply_waivers and isinstance(st, dict) and st.get("waivers"):
        from .governance import is_violation_waived
        violations = [v for v in violations if not is_violation_waived(st, v, eval_time=eval_time)]
    violations.sort(key=lambda v: (v["requirement_id"], v["target"], v["field"], v["op"], v.get("case") or ""))
    return violations


def build_simulate_requirement_checks(base_snap, target_snap, touched_subjects, canonical_fn, base_st=None, target_st=None, binding_aliases=None):
    """Build (requirement_checks, req_ok, base_req_viols) using delta-violation semantics."""
    base_req_viols = evaluate_requirement_predicates(base_snap["entities"], st=base_st)
    after_req_viols = evaluate_requirement_predicates(target_snap["entities"], st=target_st, binding_aliases=binding_aliases)
    vdiff = diff_requirement_violations(base_req_viols, after_req_viols, touched_subjects=touched_subjects)
    viols_by_req, blocking_by_req, resolved_by_req = {}, {}, {}
    for v in after_req_viols:
        viols_by_req.setdefault(v["requirement_id"], []).append(v)
    for v in vdiff["blocking"]:
        blocking_by_req.setdefault(v["requirement_id"], []).append(v)
    for v in vdiff["resolved"]:
        resolved_by_req.setdefault(v["requirement_id"], []).append(v)
    requirement_checks, req_ok = [], True
    all_rids = sorted(
        set(target_snap["requirements"].keys())
        | set(viols_by_req.keys())
        | set(blocking_by_req.keys())
        | set(resolved_by_req.keys())
    )
    for rid in all_rids:
        r_after = target_snap["requirements"].get(rid)
        r_before = base_snap["requirements"].get(rid)
        before_c = {canonical_fn(c) for c in (r_before["conflicts"] if r_before else [])}
        after_c = r_after["conflicts"] if r_after else []
        new_c = [c for c in after_c if canonical_fn(c) not in before_c]
        ent_v = viols_by_req.get(rid, [])
        new_ent_v = blocking_by_req.get(rid, [])
        res_ent_v = resolved_by_req.get(rid, [])
        ok_r = (len(new_c) == 0) and (len(new_ent_v) == 0)
        if not ok_r:
            req_ok = False
        requirement_checks.append({
            "id": rid, "ok": ok_r, "conflicts": after_c, "new_conflicts": new_c,
            "entity_violations": ent_v, "new_entity_violations": new_ent_v,
            "resolved_entity_violations": res_ent_v,
        })
    return requirement_checks, req_ok, base_req_viols
