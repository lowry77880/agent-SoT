"""v3 Fact-once store: $fact_ref resolution, duplicate-fact check (INV-02), audit, and gated merge (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy
import json

from .core import SotError
from .v3_registry import is_v3_store

DEFAULT_PROPERTY_CLASSES = frozenset({
    "design_pressure",
    "design_temperature",
    "operating_pressure",
    "operating_temperature",
    "flow_rate",
    "mass_flow_rate",
    "volumetric_flow_rate",
    "composition",
    "pressure_rating",
    "flange_rating",
    "material_class",
    "nozzle_size",
    "duty",
    "motor_power",
    "water_content",
    "ambient_temperature",
    "wet_bulb_temperature",
    "dry_bulb_temperature",
    "atmospheric_pressure",
    "elevation",
})

_IGNORED_FANOUT_FIELDS = frozenset({
    "title", "description", "notes", "rationale", "status", "kind", "type", "unit", "units",
    "revision", "rev", "doc_id", "role", "owner", "party", "lifecycle_state", "authority_level",
    "verification_method", "v3_flags", "scope", "fact_scope", "stream_scope", "asset_scope",
    "service", "operating_case", "stage", "state", "evidence_type", "claim", "question",
    "client_response", "response_evidence_ref", "deleted", "tombstone", "agreed_by",
    "sheet_id", "line_spec_ref", "loop_ref", "line_ref", "from_object", "from_port",
    "to_object", "to_port", "equipment_type", "valve_type", "fail_position", "function",
    "measured_variable", "fluid_service", "insulation",
    "agreed_at", "agreed_event_id", "clause_pointer", "layers", "constraints", "parameters",
    "verification_plan", "applicability", "revisions", "sections", "bindings", "artifact",
    "tag", "name", "serial_number", "po_number",
    "nominal_size", "size", "rating", "facing", "schedule", "wall_thickness",
    "corrosion_allowance", "nde_class", "temp_limits", "heat_tracing", "material",
    "class_code", "line_number", "loop_id", "display_name", "port_id", "side", "sil_tier",
    "removed_at", "removed_event_id", "removal_reason", "asset_id",
})


def registered_property_classes(st=None, mdoc=None):
    """Return active set of registered physical engineering property classes."""
    classes = set(DEFAULT_PROPERTY_CLASSES)
    for src in (mdoc, (st or {}).get("policy")):
        if isinstance(src, dict):
            extra = src.get("registered_property_classes")
            if isinstance(extra, (list, tuple, set)):
                classes.update(str(x).strip() for x in extra if str(x).strip())
    return frozenset(classes)


def duplicate_fact_policy(st=None, mdoc=None):
    """Return 'error' (v3 default), 'warn', or 'off'."""
    for src in ((st or {}).get("policy"), mdoc):
        if isinstance(src, dict) and src.get("duplicate_fact_policy"):
            return str(src["duplicate_fact_policy"]).strip().lower()
    return "error" if is_v3_store(st, mdoc) else "off"


def is_fact_ref(val):
    """Return True if val is a canonical {'$fact_ref': {'entity': ..., 'field': ...}} pointer."""
    if not isinstance(val, dict) or "$fact_ref" not in val:
        return False
    ref = val["$fact_ref"]
    return isinstance(ref, dict) and isinstance(ref.get("entity"), str) and isinstance(ref.get("field"), str)


def _extract_stage_value(raw, stage=None):
    """Extract a concrete value from a lifecycle stage envelope or plain field."""
    if isinstance(raw, dict) and isinstance(raw.get("stages"), dict):
        st_name = stage or raw.get("governing")
        if st_name and st_name in raw["stages"]:
            entry = raw["stages"][st_name]
            return entry.get("value") if isinstance(entry, dict) and "value" in entry else entry
    return raw


def resolve_fact(st, val, *, _seen=None):
    """Dereference $fact_ref pointers recursively with cycle detection."""
    if not is_fact_ref(val):
        return val
    seen = set(_seen or ())
    cur = val
    while is_fact_ref(cur):
        ref = cur["$fact_ref"]
        eid = ref["entity"]
        fld = ref["field"]
        stg = ref.get("stage")
        key = (eid, fld, stg)
        if key in seen:
            raise SotError(f"[INV-02.fact_ref_cycle] cyclic $fact_ref detected at {eid}.{fld}")
        seen.add(key)
        ent = (st.get("entities") or {}).get(eid)
        if not ent:
            raise SotError(f"[INV-02.fact_ref_unresolved] $fact_ref target entity '{eid}' does not exist")
        edata = ent.get("data") or {}
        if fld not in edata:
            raise SotError(f"[INV-02.fact_ref_unresolved] $fact_ref target '{eid}.{fld}' does not exist")
        cur = _extract_stage_value(edata[fld], stage=stg)
    return cur


def get_entity_field_resolved(st, entity_id, field, stage=None):
    """Read an entity field, resolving lifecycle stages and $fact_ref pointers."""
    ent = (st.get("entities") or {}).get(entity_id)
    if not ent:
        return None
    raw = (ent.get("data") or {}).get(field)
    if raw is None:
        return None
    val = _extract_stage_value(raw, stage=stage)
    return resolve_fact(st, val)


def _entity_scope(ent):
    """Return canonical asset/stream scope string for semantic_key comparison, or None."""
    edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    for k in ("fact_scope", "asset_scope", "stream_scope", "scope", "service"):
        v = edata.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip().lower()
    return None


def _iter_field_entries(ent, field, raw):
    """Yield (stage, operating_case, value, is_ref) tuples for a field (stage envelope or scalar/qty)."""
    edata = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    op_case = str(edata.get("operating_case") or "normal").strip().lower()
    if is_fact_ref(raw):
        yield (raw["$fact_ref"].get("stage") or "design", op_case, raw, True)
        return
    if isinstance(raw, dict) and isinstance(raw.get("stages"), dict):
        for stg_name, stg_obj in raw["stages"].items():
            sv = stg_obj.get("value") if isinstance(stg_obj, dict) and "value" in stg_obj else stg_obj
            if is_fact_ref(sv):
                yield (str(stg_name), op_case, sv, True)
            elif sv is not None:
                yield (str(stg_name), op_case, sv, False)
        return
    if raw is not None:
        stage = str(edata.get("stage") or "design").strip().lower()
        yield (stage, op_case, raw, False)


def _scopes_collide(ent_a, ent_b):
    """True when two distinct entities share the same explicit fact_scope/scope/service."""
    sa, sb = _entity_scope(ent_a), _entity_scope(ent_b)
    if sa and sb:
        return sa == sb
    return False


def _canon_literal_key(val):
    """Stable hashable representation of a literal value for unregistered fan-out audit."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        return json.dumps(float(val))
    if isinstance(val, dict):
        if "v" in val and "unit" in val:
            return json.dumps({"v": float(val["v"]), "unit": str(val["unit"]).strip()}, sort_keys=True)
        return None
    if isinstance(val, str):
        s = val.strip()
        if len(s) >= 2 and any(ch.isdigit() for ch in s):
            return json.dumps(s)
        return None
    return None


def check_duplicate_fact_events(base_st, events, mdoc=None):
    """Commit-gate INV-02 check: block literal copies of registered property classes in same scope."""
    pol = duplicate_fact_policy(base_st, mdoc)
    if pol == "off":
        return []
    reg_classes = registered_property_classes(base_st, mdoc)
    ents = _lazy_copy(base_st.get("entities") or {})
    violations = []

    for ev in events:
        t = ev.get("type")
        if t not in ("entity.created", "entity.revised"):
            continue
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
        if not pdata:
            continue

        # Construct candidate entity envelope
        if t == "entity.revised" and sid in ents:
            cand = copy.deepcopy(ents[sid])
            cand.setdefault("data", {}).update(copy.deepcopy(pdata))
        else:
            cand = {"id": sid, "kind": p.get("kind", "entity"), "data": copy.deepcopy(pdata), "refs": list(p.get("refs") or [])}

        # Validate any $fact_ref values written in this event
        tmp_st = {"entities": {**dict(ents.items()), sid: cand}}
        for fk, fv in pdata.items():
            for _stg, _oc, val, is_ref in _iter_field_entries(cand, fk, fv):
                if is_ref:
                    try:
                        resolve_fact(tmp_st, val)
                    except SotError as exc:
                        violations.append({"code": "INV-02.fact_ref_invalid", "subject": sid, "field": fk, "message": str(exc)})

        # Check registered property classes against existing entities with matching scope
        for fk, fv in pdata.items():
            if fk not in reg_classes or fv is None:
                continue
            for stg, op_case, val, is_ref in _iter_field_entries(cand, fk, fv):
                if is_ref:
                    continue
                for other_id, other_ent in ents.items():
                    if other_id == sid or (other_ent.get("data") or {}).get("deleted"):
                        continue
                    if not _scopes_collide(cand, other_ent):
                        continue
                    odata = other_ent.get("data") or {}
                    if fk not in odata:
                        continue
                    for o_stg, o_oc, _oval, o_is_ref in _iter_field_entries(other_ent, fk, odata[fk]):
                        if o_is_ref:
                            continue
                        if o_stg == stg and o_oc == op_case:
                            scope = _entity_scope(cand)
                            violations.append({
                                "code": "INV-02.duplicate_fact",
                                "subject": sid,
                                "field": fk,
                                "existing_owner": other_id,
                                "semantic_key": [scope, fk, op_case, stg],
                                "message": (
                                    f"[INV-02.duplicate_fact] '{sid}.{fk}' duplicates registered property class "
                                    f"'{fk}' already owned by '{other_id}' for semantic key "
                                    f"({scope}, {fk}, {op_case}, {stg}); use $fact_ref instead of copying"
                                ),
                            })
        ents[sid] = cand

    if pol == "error" and violations:
        raise SotError(violations[0]["message"])
    return violations


def audit_facts(st, mdoc=None):
    """Store-wide collision & fan-out audit (`sot.py fact audit`)."""
    reg_classes = registered_property_classes(st, mdoc)
    ents = st.get("entities") or {}

    reg_index = {}      # (scope, field, op_case, stage) -> list of (eid, val)
    unreg_index = {}    # (field, canon_val_key) -> list of (eid, val)
    broken_refs = []

    for eid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        edata = ent.get("data") or {}
        if edata.get("deleted"):
            continue
        scope = _entity_scope(ent)
        for fk, fv in sorted(edata.items()):
            for stg, op_case, val, is_ref in _iter_field_entries(ent, fk, fv):
                if is_ref:
                    try:
                        resolve_fact(st, val)
                    except SotError as exc:
                        broken_refs.append({"entity": eid, "field": fk, "stage": stg, "error": str(exc)})
                    continue
                if fk in reg_classes and scope:
                    reg_index.setdefault((scope, fk, op_case, stg), []).append({"entity": eid, "value": val})
                elif fk not in _IGNORED_FANOUT_FIELDS and fk not in reg_classes and scope:
                    ck = _canon_literal_key(val)
                    if ck is not None:
                        unreg_index.setdefault((scope, fk, ck), []).append({"entity": eid, "field": fk, "value": val})

    registered_collisions = [
        {
            "semantic_key": {"scope": k[0], "property_class": k[1], "operating_case": k[2], "stage": k[3]},
            "owners": items,
        }
        for k, items in sorted(reg_index.items())
        if len(items) >= 2
    ]

    unregistered_fanout = [
        {
            "scope": k[0],
            "field": k[1],
            "canonical_value": json.loads(k[2]),
            "records": items,
            "count": len(items),
        }
        for k, items in sorted(unreg_index.items())
        if len({x["entity"] for x in items}) >= 2
    ]

    return {
        "ok": not registered_collisions and not broken_refs,
        "registered_collisions": registered_collisions,
        "unregistered_fanout": unregistered_fanout,
        "broken_refs": broken_refs,
        "duplicate_count": len(registered_collisions),
        "fanout_count": len(unregistered_fanout),
    }


def build_fact_merge_event(st, canonical_entity, field, duplicate_entities, *, role, actor, rationale, stage=None):
    """Build a gated `fact.merged` event collapsing duplicate_entities into $fact_ref pointers."""
    ents = st.get("entities") or {}
    if canonical_entity not in ents:
        raise SotError(f"fact merge: unknown canonical entity '{canonical_entity}'")
    if field not in (ents[canonical_entity].get("data") or {}):
        raise SotError(f"fact merge: canonical entity '{canonical_entity}' has no field '{field}'")
    merged_from = []
    for dup in duplicate_entities:
        if dup == canonical_entity:
            continue
        if dup not in ents:
            raise SotError(f"fact merge: unknown duplicate entity '{dup}'")
        merged_from.append({"entity": dup, "field": field})
    if not merged_from:
        raise SotError("fact merge: specify at least one duplicate entity distinct from canonical")
    canon = {"entity": canonical_entity, "field": field}
    if stage:
        canon["stage"] = stage
    return {
        "type": "fact.merged",
        "subject": canonical_entity,
        "role": role,
        "actor": actor or role,
        "rationale": rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": f"fact-merge:{canonical_entity}.{field}"}],
        "payload": {
            "canonical": canon,
            "merged_from": merged_from,
        },
    }
