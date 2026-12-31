"""Coexisting lifecycle stages per entity field (v2.0-alpha Increment 2, RFC Pivot 2).

Any entity field may hold a staged envelope:
  {
    "governing": "purchased",
    "stages": {
      "design":    {"v": 10.0, "unit": "mm", "tol": {"abs": 0.2}, "provenance": {...}},
      "purchased": {"v": 9.8,  "unit": "mm", "provenance": {...}},
      "as_built":  {"v": 9.6,  "unit": "mm", "provenance": {...}}
    }
  }

Design invariants:
- Disjoint from typed quantities: is_stage_envelope() requires both "governing" (str)
  and "stages" (dict), while is_quantity() requires "v" and "unit". They compose cleanly.
- Zero overhead on v1 stores: plain fields pass through unchanged.
- Governing stage changes are governed writes (authority + change-control checked).
- Stage divergence beyond tolerance surfaces as structured review items.
- Hook for Increment 3 (S5 artifacts / S9 set bindings): unwrap_stage_value() is the
  single resolution entry point used by predicates, calcs, views, and context-pack.
"""
import copy

from .core import SotError, canonical, store_permissions
from .quantities import (
    _field_spec_for,
    _is_num,
    build_unit_table,
    format_quantity,
    is_quantity,
    load_field_schemas,
    quantity_band_si,
    to_si,
    validate_quantity,
)

__all__ = [
    "DEFAULT_LIFECYCLE_STAGES",
    "StageError",
    "store_lifecycle_stages",
    "is_stage_envelope",
    "stage_entry_value",
    "stage_entry_provenance",
    "make_stage_entry",
    "unwrap_stage_value",
    "split_stage_selector",
    "format_stage_compact",
    "stage_summary_dict",
    "validate_stage_envelope",
    "merge_stage_into_field",
    "check_stage_events",
    "check_stage_divergence",
    "entity_stage_summaries",
]

DEFAULT_LIFECYCLE_STAGES = ("design", "specified", "purchased", "as_built")
V3_DEFAULT_LIFECYCLE_STAGES = ("concept", "design", "specified", "purchased", "as_built", "as_operated", "decommissioned")


class StageError(SotError):
    """Raised when a staged write violates stage vocabulary or governing-stage governance."""
    def __init__(self, subject, violations):
        self.subject = subject
        self.violations = list(violations)
        summary = "; ".join(v.get("message", str(v)) if isinstance(v, dict) else str(v) for v in self.violations)
        super().__init__(f"stage violation on {subject}: {summary}")


def store_lifecycle_stages(mdoc=None):
    """Return configured lifecycle stage list from manifest.json, or default stages."""
    if isinstance(mdoc, dict):
        raw = mdoc.get("lifecycle_stages")
        if isinstance(raw, list) and raw:
            out = [str(s).strip() for s in raw if isinstance(s, str) and s.strip()]
            if out:
                return out
    from .v3_registry import is_v3_store
    if is_v3_store(None, mdoc):
        return list(V3_DEFAULT_LIFECYCLE_STAGES)
    return list(DEFAULT_LIFECYCLE_STAGES)


def is_stage_envelope(val):
    """Return True iff val is a v2 lifecycle stage envelope {governing, stages}."""
    return (
        isinstance(val, dict)
        and isinstance(val.get("governing"), str)
        and bool(val.get("governing"))
        and isinstance(val.get("stages"), dict)
        and "v" not in val
    )


def stage_entry_value(entry):
    """Extract the underlying engineering value (quantity or scalar) from one stage entry."""
    if isinstance(entry, dict):
        if "value" in entry and "v" not in entry:
            return entry["value"]
        if "v" in entry and "unit" in entry and "provenance" in entry:
            return {k: v for k, v in entry.items() if k != "provenance"}
    return entry


def stage_entry_provenance(entry):
    """Extract per-stage provenance dict if present on a stage entry."""
    if isinstance(entry, dict) and isinstance(entry.get("provenance"), dict):
        return entry["provenance"]
    return None


def make_stage_entry(value, provenance=None):
    """Build a compact stage entry preserving quantity shape and optional per-stage provenance."""
    val_copy = copy.deepcopy(value)
    if provenance is not None:
        prov_copy = copy.deepcopy(provenance)
        if is_quantity(val_copy):
            val_copy["provenance"] = prov_copy
            return val_copy
        return {"value": val_copy, "provenance": prov_copy}
    return val_copy


def split_stage_selector(path):
    """Split 'field@stage' -> ('field', 'stage'), or ('field', None) when no stage suffix."""
    if not isinstance(path, str) or "@" not in path or path.startswith("@"):
        return path, None
    head, _, tail = path.rpartition("@")
    if head and tail and "." not in tail and "/" not in tail:
        return head, tail
    return path, None


def unwrap_stage_value(val, stage=None):
    """Resolve a possibly staged field to (found, value, resolved_stage, provenance).

    For plain v1 values:
      - stage is None -> (True, val, None, None)
      - stage is set  -> (False, None, stage, None)
    For staged envelopes:
      - stage is None -> resolves governing stage
      - stage is set  -> resolves that named stage
    """
    if not is_stage_envelope(val):
        if stage is None:
            return True, val, None, None
        return False, None, stage, None
    target_stage = stage if stage is not None else val["governing"]
    stages = val["stages"]
    if target_stage not in stages:
        return False, None, target_stage, None
    entry = stages[target_stage]
    return True, stage_entry_value(entry), target_stage, stage_entry_provenance(entry)


def _fmt_scalar_or_qty(v):
    if is_quantity(v):
        return format_quantity(v)
    return v if isinstance(v, str) else canonical(v)


def format_stage_compact(val):
    """Compact one-line representation: governing value + short sibling stage summary."""
    if not is_stage_envelope(val):
        return _fmt_scalar_or_qty(val)
    gov = val["governing"]
    stages = val["stages"]
    gov_val = stage_entry_value(stages[gov]) if gov in stages else None
    others = [
        f"{s}={_fmt_scalar_or_qty(stage_entry_value(stages[s]))}"
        for s in stages
        if s != gov
    ]
    base = _fmt_scalar_or_qty(gov_val)
    if others:
        return f"{base} [governing={gov}; {', '.join(others)}]"
    return f"{base} [governing={gov}]"


def stage_summary_dict(val):
    """Compact JSON summary for read/context-pack/diff on staged fields."""
    gov = val["governing"]
    stages = val["stages"]
    gov_entry = stages.get(gov)
    return {
        "governing": gov,
        "value": stage_entry_value(gov_entry) if gov_entry is not None else None,
        "stages": {s: _fmt_scalar_or_qty(stage_entry_value(e)) for s, e in stages.items()},
    }


def entity_stage_summaries(data):
    """Return {field: stage_summary_dict} for any staged fields in entity data; empty for v1."""
    if not isinstance(data, dict):
        return {}
    out = {}
    for k, v in data.items():
        if is_stage_envelope(v):
            out[k] = stage_summary_dict(v)
    return out


def validate_stage_envelope(val, allowed_stages=None, unit_table=None, field_spec=None, mdoc=None, path=""):
    """Validate structure, stage vocabulary, and per-stage quantity values."""
    errs = []
    label = path or "field"
    if not is_stage_envelope(val):
        return [f"{label}: expected stage envelope {{governing, stages}}"]
    stages = val["stages"]
    gov = val["governing"]
    if not stages:
        errs.append(f"{label}: stages map must not be empty")
    if gov not in stages:
        errs.append(f"{label}: governing stage '{gov}' is not present in stages ({', '.join(sorted(stages))})")
    allowed_set = set(allowed_stages) if allowed_stages else None
    if allowed_set is not None:
        if gov not in allowed_set:
            errs.append(
                f"{label}: governing stage '{gov}' is not in allowed lifecycle_stages {sorted(allowed_set)}"
            )
        for s in sorted(stages):
            if s not in allowed_set:
                errs.append(
                    f"{label}: unknown stage '{s}' (allowed lifecycle_stages: {', '.join(allowed_stages)})"
                )
    for s, entry in stages.items():
        sval = stage_entry_value(entry)
        if is_quantity(sval) or field_spec:
            qerrs = validate_quantity(
                sval,
                unit_table=unit_table,
                field_spec=field_spec,
                field_path=f"{label}@{s}",
            )
            errs.extend(qerrs)
        sprov = stage_entry_provenance(entry)
        if isinstance(entry, dict) and "provenance" in entry and sprov is None:
            errs.append(f"{label}@{s}: provenance must be a JSON object")
    return errs


def merge_stage_into_field(existing, stage, value, provenance=None, set_governing=False, allowed_stages=None):
    """Merge a stage-targeted write into an existing field value without clobbering sibling stages.

    Returns (new_envelope, governing_changed).
    """
    allowed = list(allowed_stages) if allowed_stages else list(DEFAULT_LIFECYCLE_STAGES)
    if stage not in allowed:
        raise SotError(
            f"unknown lifecycle stage '{stage}'. Allowed stages: {', '.join(allowed)} "
            f"(configure manifest.lifecycle_stages to customize)."
        )
    entry = make_stage_entry(value, provenance=provenance)
    if is_stage_envelope(existing):
        env = copy.deepcopy(existing)
        prev_gov = env["governing"]
        env["stages"][stage] = entry
        if set_governing:
            env["governing"] = stage
        return env, (env["governing"] != prev_gov)
    if existing is None:
        return {"governing": stage, "stages": {stage: entry}}, False
    # Upgrading an existing plain v1 field into a staged envelope: keep prior value at default stage
    default_stage = allowed[0]
    stages_map = {}
    if stage != default_stage:
        stages_map[default_stage] = copy.deepcopy(existing)
    stages_map[stage] = entry
    new_gov = stage if set_governing else default_stage
    return {"governing": new_gov, "stages": stages_map}, (set_governing and new_gov != default_stage)


def check_stage_events(base_st, sealed_events, mdoc=None):
    """Validate stage envelopes and governing-stage transitions on candidate events.

    Returns list of violation dicts.
    """
    violations = []
    allowed = store_lifecycle_stages(mdoc)
    unit_table = build_unit_table(base_st)
    fschemas = load_field_schemas(mdoc)
    perms = store_permissions()

    # Track entity data across batch
    ent_data = {eid: copy.deepcopy(e.get("data") or {}) for eid, e in (base_st.get("entities") or {}).items()}
    ent_kind = {eid: e.get("kind", "") for eid, e in (base_st.get("entities") or {}).items()}

    for ev in sealed_events:
        t = ev.get("type")
        if t not in ("entity.created", "entity.revised", "project.defined", "requirement.defined", "decision.recorded"):
            continue
        sid = ev.get("subject")
        p = ev.get("payload") or {}
        pdata = p.get("data") or {}
        if not isinstance(pdata, dict):
            continue
        kind = p.get("kind") or ent_kind.get(sid, "")
        prev_data = ent_data.get(sid, {})
        role = ev.get("role", "")
        role_ops = perms.get(role, set())

        for fk, fval in pdata.items():
            if not is_stage_envelope(fval):
                continue
            spec = _field_spec_for(fschemas, kind, fk)
            errs = validate_stage_envelope(
                fval,
                allowed_stages=allowed,
                unit_table=unit_table,
                field_spec=spec,
                mdoc=mdoc,
                path=f"{sid}.{fk}",
            )
            for msg in errs:
                violations.append({
                    "event_id": ev.get("event_id"),
                    "subject": sid,
                    "field": fk,
                    "rule": "stage_schema",
                    "message": msg,
                })
            prev_val = prev_data.get(fk)
            if is_stage_envelope(prev_val) and prev_val.get("governing") != fval.get("governing"):
                # Governing stage switch is a governed action:
                # requires either 'verify' permission on role, an explicit change_request, or governed_stage_switch flag with authorized role
                has_cr = bool(ev.get("change_request") or p.get("change_request"))
                explicit_switch = bool(p.get("governing_switch") or has_cr)
                if "verify" not in role_ops and not has_cr:
                    violations.append({
                        "event_id": ev.get("event_id"),
                        "subject": sid,
                        "field": fk,
                        "rule": "governing_stage_governance",
                        "from_stage": prev_val.get("governing"),
                        "to_stage": fval.get("governing"),
                        "message": (
                            f"role '{role}' cannot switch governing stage on {sid}.{fk} "
                            f"('{prev_val.get('governing')}' -> '{fval.get('governing')}'); "
                            f"requires a role with 'verify' permission or an approved --change-request"
                        ),
                    })
                elif not explicit_switch and not (ev.get("rationale") or "").strip():
                    violations.append({
                        "event_id": ev.get("event_id"),
                        "subject": sid,
                        "field": fk,
                        "rule": "governing_stage_rationale",
                        "message": f"switching governing stage on {sid}.{fk} requires a rationale",
                    })
        # Update shadow state for batch
        merged = copy.deepcopy(prev_data)
        for fk, fval in pdata.items():
            if fval is None:
                merged.pop(fk, None)
            else:
                merged[fk] = copy.deepcopy(fval)
        ent_data[sid] = merged
        ent_kind[sid] = kind
    return violations


def _tolerance_si_for_field(ref_val, field_name, mdoc, unit_table):
    """Determine tolerance half-width in SI units from quantity tol or manifest stage_divergence_tolerance."""
    if is_quantity(ref_val) and ref_val.get("tol"):
        lo, hi, _, _ = quantity_band_si(ref_val, unit_table=unit_table, mdoc=mdoc)
        half = (hi - lo) / 2.0
        if half >= 0:
            return half
    cfg = (mdoc or {}).get("stage_divergence_tolerance") if isinstance(mdoc, dict) else None
    if not isinstance(cfg, dict):
        return None
    spec = cfg.get(field_name) if isinstance(cfg.get(field_name), dict) else cfg
    if not isinstance(spec, dict):
        return None
    if "abs" in spec and _is_num(spec["abs"]):
        if spec.get("unit") and is_quantity(ref_val):
            # Convert absolute tolerance in spec.unit to SI scale
            q_tol = {"v": float(spec["abs"]), "unit": spec["unit"]}
            try:
                return abs(to_si(q_tol, unit_table=unit_table, mdoc=mdoc)[0])
            except Exception:
                return abs(float(spec["abs"]))
        return abs(float(spec["abs"]))
    if "rel" in spec and _is_num(spec["rel"]):
        if is_quantity(ref_val):
            ref_si = to_si(ref_val, unit_table=unit_table, mdoc=mdoc)[0]
            return abs(ref_si * float(spec["rel"]))
        if _is_num(ref_val):
            return abs(float(ref_val) * float(spec["rel"]))
    return None


def _value_to_comparable_si(val, unit_table, mdoc):
    if is_quantity(val):
        si_v, si_u, udef = to_si(val, unit_table=unit_table, mdoc=mdoc)
        return True, si_v, udef["dimension"], si_u
    if _is_num(val):
        return True, float(val), None, None
    return False, None, None, None


def check_stage_divergence(st, snap=None, mdoc=None, unit_table=None):
    """Find staged fields whose stages diverge beyond tolerance; returns structured review items."""
    items = []
    ents = (snap.get("entities") if isinstance(snap, dict) else None) or (st.get("entities") or {})
    ut = unit_table if unit_table is not None else build_unit_table(st)
    for eid in sorted(ents):
        ent = ents[eid]
        data = ent.get("data") if isinstance(ent, dict) else None
        if not isinstance(data, dict):
            continue
        for fk in sorted(data):
            val = data[fk]
            if not is_stage_envelope(val):
                continue
            stages = val["stages"]
            if len(stages) < 2:
                continue
            gov = val["governing"]
            # Choose primary reference stage: 'design' if present, else governing
            ref_stage = "design" if "design" in stages else gov
            ref_val = stage_entry_value(stages[ref_stage])
            ok_ref, ref_si, ref_dim, ref_u = _value_to_comparable_si(ref_val, ut, mdoc)
            if not ok_ref:
                continue
            tol_si = _tolerance_si_for_field(ref_val, fk, mdoc, ut)
            if tol_si is None and gov != ref_stage and gov in stages:
                tol_si = _tolerance_si_for_field(stage_entry_value(stages[gov]), fk, mdoc, ut)
            if tol_si is None:
                continue
            for other_stage in sorted(stages):
                if other_stage == ref_stage:
                    continue
                other_val = stage_entry_value(stages[other_stage])
                ok_oth, oth_si, oth_dim, _ = _value_to_comparable_si(other_val, ut, mdoc)
                if not ok_oth or (ref_dim and oth_dim and ref_dim != oth_dim):
                    continue
                delta = abs(oth_si - ref_si)
                if delta > tol_si + 1e-12:
                    items.append({
                        "kind": "stage_divergence",
                        "severity": "warning",
                        "subject": eid,
                        "field": fk,
                        "governing_stage": gov,
                        "reference_stage": ref_stage,
                        "divergent_stage": other_stage,
                        "reference_value": ref_val,
                        "divergent_value": other_val,
                        "delta_si": round(delta, 9),
                        "tolerance_si": round(tol_si, 9),
                        "si_unit": ref_u,
                        "summary": (
                            f"{eid}.{fk}: stage '{other_stage}' ({_fmt_scalar_or_qty(other_val)}) "
                            f"diverges from '{ref_stage}' ({_fmt_scalar_or_qty(ref_val)}) "
                            f"by {round(delta, 6)}{(' ' + ref_u) if ref_u else ''} "
                            f"(tolerance {round(tol_si, 6)}{(' ' + ref_u) if ref_u else ''})"
                        ),
                    })
    return items
