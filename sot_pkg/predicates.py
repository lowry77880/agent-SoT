"""Machine-enforced requirement-to-entity predicate evaluation (v1.1–v1.4).

Evaluates declarative `target` / `target_kind` + `constraints` on requirement entities against
target entity `data` fields. Supports:
  - Dotted paths
  - Scalar/set ops: <=, <, >=, >, ==, !=, in, not_in
  - Presence ops (v1.4): exists, non_empty
  - Cross-entity ops (v1.4): eq_ref, all_equal
  - Wildcard / kind targeting (v1.4): target_kind, target patterns like "pipeline_section.*" or "*"
  - Delta-violation / monotonic-repair diffing (v1.4): diff_requirement_violations()
Used by simulate, propose, and validate.
"""
import fnmatch

from .core import SotError, store_code_layers

__all__ = [
    "CONSTRAINT_OPS",
    "RequirementViolationError",
    "get_dotted",
    "eval_constraint_op",
    "requirement_targets",
    "evaluate_requirement_predicates",
    "violation_key",
    "diff_requirement_violations",
    "format_violation",
]

CONSTRAINT_OPS = (
    "<=", "<", ">=", ">", "==", "!=", "in", "not_in",
    "exists", "non_empty", "eq_ref", "all_equal",
)


class RequirementViolationError(SotError):
    """Raised when a proposed entity create/revision introduces or worsens an active floor-layer violation."""

    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations or [])
        summary = "; ".join(format_violation(v) for v in self.violations[:3])
        super().__init__(f"requirement violation on {subject}: {summary}")


def get_dotted(obj, path):
    """Traverse a dotted path inside a nested dict. Returns (found, value)."""
    if not isinstance(path, str) or not path:
        return False, None
    cur = obj
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _strict_eq(a, b):
    """Equality that does not conflate bool with int (True != 1, False != 0)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


def _is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def eval_constraint_op(actual, op, expected, found=True):
    """Evaluate one single-entity predicate (actual <op> expected). Returns (passed, reason_or_none)."""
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
            introduced.append(v)
        else:
            prev = before_map[k]
            is_touched = (touched is None) or (v.get("target") in touched)
            val_changed = (
                bool(v.get("missing")) != bool(prev.get("missing"))
                or not _strict_eq(v.get("actual"), prev.get("actual"))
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


def evaluate_requirement_predicates(entities, floors=None, only_targets=None, ignore_requirements=None):
    """Evaluate active requirement constraints against target entity data.

    Returns a deterministic list of violation dicts sorted by (requirement_id, target, field).
    """
    if not isinstance(entities, dict):
        return []
    floor_set = set(store_code_layers()) if floors is None else set(floors)
    target_filter = set(only_targets) if only_targets is not None else None
    ignore_set = set(ignore_requirements) if ignore_requirements else set()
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
        constraints = rdata.get("constraints")
        if not isinstance(constraints, list) or not constraints:
            continue
        targets = requirement_targets(rdata, entities=entities, self_id=rid)
        if not targets:
            continue
        existing_targets = [tid for tid in targets if isinstance(entities.get(tid), dict)]
        if not existing_targets:
            continue

        for c in constraints:
            if not isinstance(c, dict):
                continue
            field = c.get("field")
            op = c.get("op")
            expected = c.get("value")
            if not isinstance(field, str) or not field or not isinstance(op, str):
                continue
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
                    if c.get("message"):
                        v["message"] = str(c["message"])
                    violations.append(v)
                continue

            if op == "eq_ref":
                ref_eid, ref_field = _resolve_eq_ref(c, field, entities)
                ref_ent = entities.get(ref_eid) if ref_eid else None
                ref_found, ref_val = (
                    get_dotted(ref_ent.get("data") if isinstance(ref_ent.get("data"), dict) else {}, ref_field)
                    if isinstance(ref_ent, dict)
                    else (False, None)
                )
                for tid in existing_targets:
                    if target_filter is not None and tid not in target_filter:
                        continue
                    edata = entities[tid].get("data") if isinstance(entities[tid].get("data"), dict) else {}
                    found, actual = get_dotted(edata, field)
                    if not ref_found:
                        passed = False
                        reason = f"reference {ref_eid}.{ref_field} is missing"
                    elif not found:
                        passed = False
                        reason = f"field is missing (expected == {ref_eid}.{ref_field} ({ref_val!r}))"
                    elif _strict_eq(actual, ref_val):
                        passed = True
                        reason = None
                    else:
                        passed = False
                        reason = f"got {actual!r}, expected == {ref_eid}.{ref_field} ({ref_val!r})"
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
                passed, reason = eval_constraint_op(actual, op, expected, found=found)
                if not passed:
                    v = {
                        "requirement_id": rid,
                        "layer": layer_name,
                        "is_floor": is_floor,
                        "target": tid,
                        "field": field,
                        "op": op,
                        "expected": expected,
                        "actual": actual,
                        "missing": not found,
                        "reason": reason,
                    }
                    if c.get("message"):
                        v["message"] = str(c["message"])
                    violations.append(v)

    violations.sort(key=lambda v: (v["requirement_id"], v["target"], v["field"], v["op"]))
    return violations


def build_simulate_requirement_checks(base_snap, target_snap, touched_subjects, canonical_fn):
    """Build (requirement_checks, req_ok, base_req_viols) using delta-violation semantics."""
    base_req_viols = evaluate_requirement_predicates(base_snap["entities"])
    after_req_viols = evaluate_requirement_predicates(target_snap["entities"])
    vdiff = diff_requirement_violations(base_req_viols, after_req_viols, touched_subjects=touched_subjects)
    viols_by_req, blocking_by_req, resolved_by_req = {}, {}, {}
    for v in after_req_viols:
        viols_by_req.setdefault(v["requirement_id"], []).append(v)
    for v in vdiff["blocking"]:
        blocking_by_req.setdefault(v["requirement_id"], []).append(v)
    for v in vdiff["resolved"]:
        resolved_by_req.setdefault(v["requirement_id"], []).append(v)
    requirement_checks, req_ok = [], True
    for rid, r_after in sorted(target_snap["requirements"].items()):
        r_before = base_snap["requirements"].get(rid)
        before_c = {canonical_fn(c) for c in (r_before["conflicts"] if r_before else [])}
        after_c = r_after["conflicts"]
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
