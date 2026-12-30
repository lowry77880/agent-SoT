"""Dynamic set/collection calc bindings & cross-field ordering predicates (S9, v2.0-alpha.4).

- value_type="set_aggregate" flows through FieldClaim as {"$set_aggregate": {...}}.
- Calc bindings can declare dynamic set-query selectors over entities (kind/where/field/stage/case).
  The binding hashes the sorted member set + member versions + resolved governing values, so adding,
  removing, or revising any matching member automatically marks aggregate calcs stale
  (stale_set_membership). Candidate-only claims are excluded from sets until promoted.
- Unit-checked aggregation composes with quantities.py (sums mixed compatible units such as kW + hp
  in SI and rejects incompatible dimensions).
- Cross-field ordering predicates (op="ordered") enforce multi-field chains such as alarm hierarchies
  (LL < L < H < HH) with optional deadbands (min_gap / gaps), composing with units, stages, and
  candidate posture.
"""
import copy

from .core import SotError, sha
from .quantities import (
    QuantityError,
    build_unit_table,
    convert_quantity,
    is_quantity,
    q_sub,
    resolve_unit,
    to_si,
)

__all__ = [
    "SetBindingError",
    "is_set_aggregate",
    "is_set_query_selector",
    "normalize_set_selector",
    "resolve_set_members",
    "evaluate_set_aggregate",
    "validate_set_aggregates",
    "evaluate_ordering_constraint",
]

_VALID_AGG_OPS = ("sum", "min", "max", "mean", "count")
_VALID_ORD_OPS = ("<", "<=")


class SetBindingError(SotError):
    """Raised on invalid set-query selector, aggregate, or ordering constraint."""


def is_set_aggregate(val):
    """Return True iff val is a canonical {"$set_aggregate": {...}} field value."""
    return isinstance(val, dict) and isinstance(val.get("$set_aggregate"), dict) and "stages" not in val


def is_set_query_selector(sel):
    """Return True iff a calc binding input selector dict uses a dynamic set query."""
    if not isinstance(sel, dict):
        return False
    if isinstance(sel.get("set_query"), dict):
        return True
    if isinstance(sel.get("where"), dict):
        return True
    s = sel.get("selector")
    return isinstance(s, str) and s.startswith("set:")


def normalize_set_selector(sel):
    """Normalize a set-query selector dict into canonical form."""
    if not isinstance(sel, dict):
        raise SetBindingError("set selector must be a JSON object")
    raw = sel.get("set_query") if isinstance(sel.get("set_query"), dict) else sel
    s = raw.get("selector") or sel.get("selector") or ""
    kind = raw.get("kind")
    tag = raw.get("tag")
    if not kind and isinstance(s, str):
        if s.startswith("kind:"):
            kind = s[5:]
        elif s.startswith("set:"):
            kind = s[4:]
        elif s.startswith("tag:"):
            tag = s[4:]
        elif s == "*":
            kind = "*"
    where = raw.get("where")
    if where is not None and not isinstance(where, dict):
        raise SetBindingError("set_query.where must be a JSON object")
    op = raw.get("op") or raw.get("aggregate") or sel.get("aggregate") or sel.get("op")
    if op is not None and op not in _VALID_AGG_OPS:
        raise SetBindingError(f"unsupported set aggregate op '{op}' (expected one of {_VALID_AGG_OPS})")
    return {
        "kind": kind or "*",
        "tag": tag,
        "where": dict(sorted((where or {}).items())),
        "field": raw.get("field") or sel.get("field"),
        "stage": raw.get("stage") or sel.get("stage"),
        "case": raw.get("case") or sel.get("case"),
        "op": op,
        "unit": raw.get("unit") or sel.get("unit"),
    }


def _claim_value_matches(actual, expected):
    if isinstance(expected, list):
        return any(_claim_value_matches(actual, item) for item in expected)
    if is_quantity(actual) and not is_quantity(expected):
        return actual.get("v") == expected
    return actual == expected


def _entity_matches_where(ent, where, stage=None, case=None):
    from .claims import resolve_claim
    for k, expected in (where or {}).items():
        cl = resolve_claim(ent, k, stage=stage, case=case, include_candidates=False)
        if cl is None and stage:
            cl = resolve_claim(ent, k, stage=None, case=case, include_candidates=False)
        if cl is not None and (cl.posture == "governing" or (stage and cl.posture == "historical")):
            if not _claim_value_matches(cl.value, expected):
                return False
            continue
        edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
        if k in edata:
            return False
        if k in ("status", "kind", "title"):
            if not _claim_value_matches(ent.get(k), expected):
                return False
        else:
            return False
    return True


def _governing_data_projection(ent, stage=None, case=None):
    from .claims import resolve_claim
    edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    out = {}
    for k in sorted(edata.keys()):
        cl = resolve_claim(ent, k, stage=stage, case=case, include_candidates=False)
        if cl is not None and cl.posture == "governing":
            out[k] = copy.deepcopy(cl.value)
    return out


def resolve_set_members(entities, selector_spec):
    """Resolve matching governing members for a set-query selector.

    Candidate-only claims and $absent fields are strictly excluded from membership.
    Returns a deterministic dict including sorted members and membership_hash.
    """
    from .claims import extract_candidates, resolve_claim
    norm = normalize_set_selector(selector_spec)
    kind = norm["kind"]
    tag = norm["tag"]
    where = norm["where"]
    field = norm["field"]
    stage = norm["stage"]
    case = norm["case"]

    members = []
    excluded_candidates = []

    for eid in sorted((entities or {}).keys()):
        ent = entities[eid]
        if kind and kind != "*" and ent.get("kind") != kind:
            continue
        if tag and tag not in (ent.get("tags") or []):
            continue
        if not _entity_matches_where(ent, where, stage=stage, case=case):
            edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
            if any(extract_candidates(edata.get(wk)) for wk in where):
                excluded_candidates.append(eid)
            continue
        if field:
            cl = resolve_claim(ent, field, stage=stage, case=case, include_candidates=False)
            if cl is None or not (cl.posture == "governing" or (stage and cl.posture == "historical")):
                edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
                if extract_candidates(edata.get(field)):
                    excluded_candidates.append(eid)
                continue
            members.append({
                "id": eid,
                "version": ent.get("version", 1),
                "value": copy.deepcopy(cl.value),
            })
        else:
            members.append({
                "id": eid,
                "version": ent.get("version", 1),
                "data": _governing_data_projection(ent, stage=stage, case=case),
            })

    hash_basis = {
        "selector": {k: v for k, v in norm.items() if k not in ("op", "unit")},
        "members": members,
    }
    mhash = sha(hash_basis)
    return {
        "selector": norm,
        "members": members,
        "member_count": len(members),
        "excluded_candidates": excluded_candidates,
        "membership_hash": mhash,
    }


def evaluate_set_aggregate(entities, selector_spec, op=None, target_unit=None, unit_table=None, st=None):
    """Evaluate a set aggregate (sum|min|max|mean|count) with SI unit/dimension checking.

    Returns a canonical {"$set_aggregate": {...}} object ready for FieldClaim storage or calc input.
    """
    ut = unit_table if unit_table is not None else build_unit_table(st)
    resolved = resolve_set_members(entities, selector_spec)
    norm = resolved["selector"]
    agg_op = op or norm.get("op") or "sum"
    if agg_op not in _VALID_AGG_OPS:
        raise SetBindingError(f"unsupported set aggregate op '{agg_op}'")
    out_unit = target_unit or norm.get("unit")
    members = resolved["members"]

    inner = {
        "selector": {k: v for k, v in norm.items() if v is not None},
        "op": agg_op,
        "member_count": len(members),
        "members": [{"id": m["id"], "version": m["version"]} for m in members],
        "membership_hash": resolved["membership_hash"],
    }

    if agg_op == "count":
        inner["value"] = len(members)
        return {"$set_aggregate": inner}

    if not norm.get("field"):
        raise SetBindingError(f"set aggregate op '{agg_op}' requires a 'field' in selector")

    vals = [m["value"] for m in members]
    if not vals:
        inner["value"] = {"v": 0.0, "unit": out_unit} if out_unit else 0.0
        return {"$set_aggregate": inner}

    qty_flags = [is_quantity(v) for v in vals]
    if any(qty_flags):
        if not all(qty_flags):
            raise QuantityError(
                f"set_aggregate on '{norm['field']}' mixes typed quantities and unitless numbers"
            )
        si_items = []
        base_dim = None
        base_si_unit = None
        first_unit = None
        for m, q in zip(members, vals):
            u_str = q.get("unit")
            if first_unit is None:
                first_unit = u_str
            si_v, si_u, udef = to_si(q, unit_table=ut)
            if udef.get("kind") == "affine" and agg_op == "sum":
                raise QuantityError(
                    f"set_aggregate 'sum' refused on affine unit '{u_str}' (use delta unit or mean/min/max)"
                )
            if base_dim is None:
                base_dim = udef["dimension"]
                base_si_unit = si_u
            elif udef["dimension"] != base_dim:
                raise QuantityError(
                    f"set_aggregate incompatible dimensions on '{norm['field']}': "
                    f"{m['id']} has '{u_str}' ({udef['dimension']}), expected {base_dim}"
                )
            si_items.append(si_v)

        if agg_op == "sum":
            agg_si = sum(si_items)
        elif agg_op == "min":
            agg_si = min(si_items)
        elif agg_op == "max":
            agg_si = max(si_items)
        else:
            agg_si = sum(si_items) / len(si_items)

        final_unit = out_unit or first_unit or base_si_unit
        if out_unit:
            out_udef = resolve_unit(out_unit, unit_table=ut)
            if out_udef["dimension"] != base_dim:
                raise QuantityError(
                    f"set_aggregate target unit '{out_unit}' ({out_udef['dimension']}) "
                    f"is incompatible with member dimension {base_dim}"
                )
        si_q = {"v": agg_si, "unit": base_si_unit}
        conv_q = convert_quantity(si_q, final_unit, unit_table=ut)
        inner["value"] = {"v": round(float(conv_q["v"]), 9), "unit": final_unit}
        inner["si_value"] = round(float(agg_si), 9)
        inner["si_unit"] = base_si_unit
        return {"$set_aggregate": inner}

    nums = []
    for m, v in zip(members, vals):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise SetBindingError(
                f"set_aggregate '{agg_op}' requires numeric or quantity values; {m['id']}.{norm['field']} is {type(v).__name__}"
            )
        nums.append(float(v))
    if agg_op == "sum":
        res = sum(nums)
    elif agg_op == "min":
        res = min(nums)
    elif agg_op == "max":
        res = max(nums)
    else:
        res = sum(nums) / len(nums)
    inner["value"] = round(res, 9)
    return {"$set_aggregate": inner}


def validate_set_aggregates(st):
    """Validate stored $set_aggregate fields on entities and flag stale_set_membership."""
    from .claims import entity_claims
    errors, warnings = [], []
    entities = st.get("entities") or {}
    for eid in sorted(entities.keys()):
        ent = entities[eid]
        for cl in entity_claims(ent, include_candidates=False):
            if cl.value_type != "set_aggregate":
                continue
            meta = cl.value.get("$set_aggregate") or {}
            sel = meta.get("selector")
            if not isinstance(sel, dict):
                errors.append(f"{eid}.{cl.attribute}: $set_aggregate missing selector object")
                continue
            rec_hash = meta.get("membership_hash")
            if not isinstance(rec_hash, str) or not rec_hash:
                errors.append(f"{eid}.{cl.attribute}: $set_aggregate missing membership_hash")
                continue
            try:
                live = resolve_set_members(entities, sel)
            except SotError as ex:
                errors.append(f"{eid}.{cl.attribute}: $set_aggregate selector error: {ex}")
                continue
            if live["membership_hash"] != rec_hash:
                warnings.append(
                    f"stale_set_membership: {eid}.{cl.attribute} set aggregate membership changed "
                    f"(recorded {rec_hash[:12]} != live {live['membership_hash'][:12]}; "
                    f"live members={live['member_count']})"
                )
    return errors, warnings


def _resolve_ordering_operand(target_id, field_spec, entities, default_stage=None):
    """Resolve one field in an ordering constraint (supports local fields and entity.field refs)."""
    from .claims import resolve_claim
    from .stages import split_stage_selector

    base_spec, inline_stage = split_stage_selector(field_spec)
    stage = inline_stage or default_stage

    target_ent = entities.get(target_id)
    if target_ent is not None:
        cl = resolve_claim(target_ent, base_spec, stage=stage, include_candidates=False)
        if cl is not None and (cl.posture == "governing" or (stage and cl.posture == "historical")):
            return True, cl.value, field_spec

    if "." in base_spec:
        parts = base_spec.split(".")
        for i in range(len(parts) - 1, 0, -1):
            cand_eid = ".".join(parts[:i])
            if cand_eid in entities:
                rem_field = ".".join(parts[i:])
                cl = resolve_claim(entities[cand_eid], rem_field, stage=stage, include_candidates=False)
                if cl is not None and (cl.posture == "governing" or (stage and cl.posture == "historical")):
                    return True, cl.value, field_spec
                return False, None, field_spec
    return False, None, field_spec


def _compare_ordered_pair(left_val, right_val, op_sym, gap=None, unit_table=None):
    """Compare left_val < right_val (or <=) with optional minimum gap, composing with quantities."""
    lq, rq = is_quantity(left_val), is_quantity(right_val)
    if lq or rq:
        if not (lq and rq):
            return False, f"cannot compare typed quantity with unitless value ({left_val!r} vs {right_val!r})"
        try:
            diff_q = q_sub(right_val, left_val, unit_table=unit_table)
            diff_si, _, diff_udef = to_si(diff_q, unit_table=unit_table)
            if gap is not None:
                if is_quantity(gap):
                    gap_si, _, gap_udef = to_si(gap, unit_table=unit_table)
                    if gap_udef["dimension"] != diff_udef["dimension"]:
                        return False, f"gap unit {gap.get('unit')} incompatible with {diff_udef['dimension']}"
                else:
                    gap_si = float(gap)
                ok = (diff_si >= gap_si - 1e-12) if op_sym == "<=" else (diff_si >= gap_si - 1e-12 and diff_si > 0)
                if not ok:
                    return False, f"{left_val} {op_sym} {right_val} violates minimum deadband/gap {gap}"
                return True, ""
            ok = (diff_si > 0) if op_sym == "<" else (diff_si >= -1e-12)
            if not ok:
                return False, f"ordering violated: {left_val} is not {op_sym} {right_val}"
            return True, ""
        except QuantityError as ex:
            return False, str(ex)

    if isinstance(left_val, bool) or isinstance(right_val, bool) or not isinstance(left_val, (int, float)) or not isinstance(right_val, (int, float)):
        return False, f"non-numeric ordering operands ({left_val!r} vs {right_val!r})"
    diff = float(right_val) - float(left_val)
    if gap is not None:
        g = float(gap["v"]) if is_quantity(gap) else float(gap)
        ok = (diff >= g - 1e-12) if op_sym == "<=" else (diff >= g - 1e-12 and diff > 0)
        if not ok:
            return False, f"{left_val} {op_sym} {right_val} violates minimum deadband/gap {gap}"
        return True, ""
    ok = (float(left_val) < float(right_val)) if op_sym == "<" else (float(left_val) <= float(right_val))
    if not ok:
        return False, f"ordering violated: {left_val} is not {op_sym} {right_val}"
    return True, ""


def evaluate_ordering_constraint(
    rid, c, case_name, layer_name, is_floor, existing_targets, entities, target_filter=None, unit_table=None, st=None
):
    """Evaluate a cross-field ordering constraint (op='ordered'|'ordering') across target entities."""
    fields = c.get("fields")
    if not isinstance(fields, list) or len(fields) < 2:
        return []
    ut = unit_table if unit_table is not None else build_unit_table(st)
    strict = c.get("strict", True)
    default_sym = "<" if strict else "<="
    ops = c.get("operators")
    if isinstance(ops, list) and len(ops) == len(fields) - 1:
        pair_ops = [o if o in _VALID_ORD_OPS else default_sym for o in ops]
    else:
        pair_ops = [default_sym] * (len(fields) - 1)

    min_gap = c.get("min_gap")
    gaps = c.get("gaps") if isinstance(c.get("gaps"), list) else None
    allow_missing = bool(c.get("allow_missing", False))
    default_stage = c.get("stage").strip() if isinstance(c.get("stage"), str) and c["stage"].strip() else None
    chain_label = " ".join(
        f"{fields[i]} {pair_ops[i]}" for i in range(len(fields) - 1)
    ) + f" {fields[-1]}"

    violations = []
    for tid in existing_targets:
        if target_filter is not None and tid not in target_filter:
            continue
        resolved = [
            _resolve_ordering_operand(tid, f, entities, default_stage=default_stage)
            for f in fields
        ]
        missing_fields = [lbl for (found, _, lbl) in resolved if not found]
        if missing_fields and not allow_missing:
            v = {
                "requirement_id": rid,
                "layer": layer_name,
                "is_floor": is_floor,
                "target": tid,
                "field": chain_label,
                "op": "ordered",
                "expected": chain_label,
                "actual": {lbl: (val if found else None) for (found, val, lbl) in resolved},
                "missing": True,
                "reason": f"ordering check '{chain_label}' missing governing field(s): {', '.join(missing_fields)}",
            }
            if case_name:
                v["case"] = case_name
            if c.get("message"):
                v["message"] = str(c["message"])
            violations.append(v)
            continue

        present = [(i, val, lbl) for i, (found, val, lbl) in enumerate(resolved) if found]
        for idx in range(len(present) - 1):
            i_l, val_l, lbl_l = present[idx]
            i_r, val_r, lbl_r = present[idx + 1]
            sym = pair_ops[i_l] if i_r == i_l + 1 else default_sym
            pair_gap = (gaps[i_l] if (gaps and i_l < len(gaps) and gaps[i_l] is not None) else min_gap)
            ok, reason = _compare_ordered_pair(val_l, val_r, sym, gap=pair_gap, unit_table=ut)
            if not ok:
                v = {
                    "requirement_id": rid,
                    "layer": layer_name,
                    "is_floor": is_floor,
                    "target": tid,
                    "field": f"{lbl_l} {sym} {lbl_r}",
                    "op": "ordered",
                    "expected": chain_label,
                    "actual": {lbl_l: val_l, lbl_r: val_r},
                    "missing": False,
                    "reason": f"ordering invariant '{chain_label}' failed on ({lbl_l}, {lbl_r}): {reason}",
                }
                if case_name:
                    v["case"] = case_name
                if c.get("message"):
                    v["message"] = str(c["message"])
                violations.append(v)
    return violations
