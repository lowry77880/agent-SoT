"""Machine-enforced requirement-to-entity predicate evaluation (v1.1).

Evaluates declarative `target` + `constraints` on requirement entities against
target entity `data` fields (supporting dotted paths and <=, <, >=, >, ==, !=, in, not_in).
Used by simulate, propose, and validate.
"""
from .core import SotError, store_code_layers

__all__ = [
    "CONSTRAINT_OPS",
    "RequirementViolationError",
    "get_dotted",
    "eval_constraint_op",
    "requirement_targets",
    "evaluate_requirement_predicates",
    "format_violation",
]

CONSTRAINT_OPS = ("<=", "<", ">=", ">", "==", "!=", "in", "not_in")


class RequirementViolationError(SotError):
    """Raised when a proposed entity create/revision violates an active floor-layer requirement."""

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
    """Evaluate one predicate (actual <op> expected). Returns (passed, reason_or_none)."""
    if op not in CONSTRAINT_OPS:
        return False, f"unsupported operator '{op}'"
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


def requirement_targets(req_data):
    """Extract target entity id list from requirement data ('target' or fallback 'applies_to')."""
    if not isinstance(req_data, dict):
        return []
    raw = req_data.get("target")
    if isinstance(raw, str) and raw:
        return [raw]
    if isinstance(raw, list):
        return [t for t in raw if isinstance(t, str) and t]
    applies = req_data.get("applies_to")
    if isinstance(applies, list):
        return [t for t in applies if isinstance(t, str) and t]
    return []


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


def format_violation(v):
    """Format one entity-constraint violation dict as a concise string."""
    layer_tag = f"[{v['layer']}]" if v.get("layer") else "[requirement]"
    base = (
        f"{v['requirement_id']} {layer_tag} on {v['target']}.{v['field']}: "
        f"{v.get('reason') or f'got {v.get("actual")!r}, expected {v["op"]} {v.get("expected")!r}'}"
    )
    if v.get("message"):
        return f"{base} ({v['message']})"
    return base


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
        targets = requirement_targets(rdata)
        if not targets:
            continue
        for tid in targets:
            if target_filter is not None and tid not in target_filter:
                continue
            ent = entities.get(tid)
            if not isinstance(ent, dict):
                continue
            edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
            for c in constraints:
                if not isinstance(c, dict):
                    continue
                field = c.get("field")
                op = c.get("op")
                expected = c.get("value")
                if not isinstance(field, str) or not field or not isinstance(op, str):
                    continue
                found, actual = get_dotted(edata, field)
                passed, reason = eval_constraint_op(actual, op, expected, found=found)
                if not passed:
                    layer_name, is_floor = _layer_info(rdata, floor_set, constraint=c)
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
    return violations
