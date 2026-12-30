"""Draft 2020-12 JSON Schema validation, append gates, store validation, and MCP tool contract."""
import datetime as dt
import json
import os
import re

from . import core
from .core import (
    advance_state_cache, cached_state, check_expected_head_state, clone_and_apply, state_head, state_head_prev,
    CODE_LAYERS,
    ENTITY_KINDS,
    EVENT_TYPES,
    EVIDENCE_KINDS,
    LAYERS,
    RENDERERS,
    ROLES,
    STATUSES,
    store_layers,
    store_roles,
    HeadConflictError,
    SchemaValidationError,
    SubjectConflictError,
    check_expected_head,
    check_expected_subject_versions,
    SotError,
    default_input_set,
    ensure_events,
    invalidate_state_cache,
    snapshot_path,
    write_snapshot,
    load_events,
    log_write_lock,
    manifest,
    read_json,
    replay,
    resolve,
    seal,
    sha,
    short,
)
from .calcs_dag import binding_state
from .plugins import available_entity_kinds, available_evidence_kinds, available_renderers, evaluate_invariants, get_calcs_dir, load_invariants, load_plugin_validators, plugin_info
from .predicates import diff_requirement_violations, evaluate_requirement_predicates, format_violation, requirement_targets
from .provenance import FieldProvenanceError, check_field_provenance_events, validate_store_field_provenance

KNOWN_MANIFEST_KEYS = frozenset({
    "name", "version", "title", "description", "domain", "primary_record",
    "default_input_set", "live_index", "status_vocabulary", "requirement_layers",
    "floor_layers", "roles", "role_permissions", "entity_kinds", "agent_contract",
    "supporting_commands", "schemas", "plugins", "calcs_dir", "invariants",
    "require_field_provenance", "protect_sourced_fields",
    "lifecycle_stages", "stage_divergence_tolerance", "calibration_policy",
    "provenance_exempt_keys", "provenance_exempt_kinds",
    "authority_policy", "authority_policy_file", "change_control",
    "atm_ref", "field_schemas",
})

def _schema_dir():
    local = os.path.join(core.ROOT, "schemas")
    if os.path.isdir(local):
        return local
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schemas")


def _json_type_ok(val, t):
    if t == "null":
        return val is None
    if t == "boolean":
        return isinstance(val, bool)
    if t == "integer":
        return isinstance(val, int) and not isinstance(val, bool)
    if t == "number":
        return isinstance(val, (int, float)) and not isinstance(val, bool)
    if t == "string":
        return isinstance(val, str)
    if t == "array":
        return isinstance(val, list)
    if t == "object":
        return isinstance(val, dict)
    return True


def _type_name(val):
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "boolean"
    if isinstance(val, int):
        return "integer"
    if isinstance(val, float):
        return "number"
    if isinstance(val, str):
        return "string"
    if isinstance(val, list):
        return "array"
    if isinstance(val, dict):
        return "object"
    return type(val).__name__



def _resolve_ref(ref, root_schema):
    if not isinstance(ref, str) or not ref.startswith("#/"):
        return None
    cur = root_schema
    for part in ref[2:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur if isinstance(cur, dict) else None


def validate_json_schema(instance, schema, path="$", _root=None):
    """Stdlib Draft 2020-12 subset JSON Schema validator returning structured violations."""
    violations = []
    if not isinstance(schema, dict):
        return violations
    root = schema if _root is None else _root

    if "$ref" in schema:
        target = _resolve_ref(schema["$ref"], root)
        if target is not None:
            violations.extend(validate_json_schema(instance, target, path, root))
            return violations

    if "const" in schema:
        if instance != schema["const"]:
            violations.append({
                "path": path,
                "expected": repr(schema["const"]),
                "got": repr(instance),
                "hint": f"Set {path} to {schema['const']!r}",
            })
            return violations

    if "enum" in schema and instance not in schema["enum"]:
        hint = f"Use one of: {', '.join(str(x) for x in schema['enum'])}"
        if "field_provenance" in path and path.endswith(".kind"):
            from .provenance import VALUE_ORIGINS
            if instance == "calculated": hint = 'Use kind="derived", origin="calculated" ("calculated" belongs in origin, not kind)'
            elif instance in VALUE_ORIGINS: hint = f'{instance!r} belongs in origin, not kind; use kind="sourced" or "derived" with origin={instance!r}'
        violations.append({"path": path, "expected": f"one of {schema['enum']}", "got": repr(instance), "hint": hint})
        return violations

    if "type" in schema:
        allowed = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_json_type_ok(instance, t) for t in allowed):
            violations.append({
                "path": path,
                "expected": " or ".join(allowed),
                "got": _type_name(instance),
                "hint": f"Provide a value of type {' or '.join(allowed)} at {path}",
            })
            return violations

    if "oneOf" in schema:
        matches = sum(1 for sub in schema["oneOf"] if not validate_json_schema(instance, sub, path, root))
        if matches != 1:
            violations.append({"path": path, "expected": "match exactly one schema in oneOf", "got": _type_name(instance), "hint": f"Value at {path} did not match any valid union variant"})
    if "anyOf" in schema:
        if not any(not validate_json_schema(instance, sub, path, root) for sub in schema["anyOf"]):
            violations.append({"path": path, "expected": "match at least one schema in anyOf", "got": _type_name(instance), "hint": f"Value at {path} did not match any valid union variant"})

    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            violations.append({
                "path": path,
                "expected": f"string with minLength >= {schema['minLength']}",
                "got": repr(instance),
                "hint": f"Provide a non-empty string at {path}",
            })
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            violations.append({
                "path": path,
                "expected": f"string with maxLength <= {schema['maxLength']}",
                "got": f"length {len(instance)}",
                "hint": f"Shorten string at {path} to <= {schema['maxLength']} chars",
            })
        if "pattern" in schema and not re.search(schema["pattern"], instance):
            violations.append({
                "path": path,
                "expected": f"string matching /{schema['pattern']}/",
                "got": repr(instance),
                "hint": f"Match pattern {schema['pattern']} at {path}",
            })

    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            violations.append({
                "path": path,
                "expected": f">= {schema['minimum']}",
                "got": repr(instance),
                "hint": f"Use a number >= {schema['minimum']} at {path}",
            })
        if "maximum" in schema and instance > schema["maximum"]:
            violations.append({
                "path": path,
                "expected": f"<= {schema['maximum']}",
                "got": repr(instance),
                "hint": f"Use a number <= {schema['maximum']} at {path}",
            })

    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            violations.append({
                "path": path,
                "expected": f"array with at least {schema['minItems']} item(s)",
                "got": f"length {len(instance)}",
                "hint": f"Include at least {schema['minItems']} item(s) in {path}",
            })
        if "items" in schema:
            for idx, item in enumerate(instance):
                violations.extend(validate_json_schema(item, schema["items"], f"{path}[{idx}]", root))

    if isinstance(instance, dict):
        props = schema.get("properties", {})
        for req_key in schema.get("required", []):
            if req_key not in instance:
                prop_schema = props.get(req_key, {})
                hint = f"Add required field '{req_key}' at {path}"
                if "enum" in prop_schema:
                    hint += f" (one of: {', '.join(str(x) for x in prop_schema['enum'])})"
                elif "type" in prop_schema:
                    hint += f" (type: {prop_schema['type']})"
                violations.append({
                    "path": f"{path}.{req_key}",
                    "expected": "required field",
                    "got": "missing",
                    "hint": hint,
                })
        for k, v in instance.items():
            if k in props:
                violations.extend(validate_json_schema(v, props[k], f"{path}.{k}", root))
            elif "additionalProperties" in schema:
                ap = schema["additionalProperties"]
                if ap is False:
                    violations.append({
                        "path": f"{path}.{k}",
                        "expected": "no additional properties",
                        "got": k,
                        "hint": f"Remove unexpected key '{k}' at {path}",
                    })
                elif isinstance(ap, dict):
                    violations.extend(validate_json_schema(v, ap, f"{path}.{k}", root))

    if "if" in schema and "then" in schema:
        if not validate_json_schema(instance, schema["if"], path, root):
            violations.extend(validate_json_schema(instance, schema["then"], path, root))

    if "allOf" in schema:
        for sub in schema["allOf"]:
            violations.extend(validate_json_schema(instance, sub, path, root))

    return violations

def apply_store_vocabulary(node, roles=None, layers=None, entity_kinds=None):
    """Replace static role/layer/entity-kind enums in a loaded schema with the live store vocabulary."""
    roles = store_roles() if roles is None else roles
    layers = store_layers() if layers is None else layers
    entity_kinds = available_entity_kinds() if entity_kinds is None else entity_kinds
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict):
            for key, vocab in (("role", roles), ("layer", layers)):
                spec = props.get(key)
                if isinstance(spec, dict) and isinstance(spec.get("enum"), list):
                    spec["enum"] = list(vocab)
            if node.get("$id", "").endswith("entity.schema.json"):
                kspec = props.get("kind")
                if isinstance(kspec, dict) and isinstance(kspec.get("enum"), list):
                    kspec["enum"] = list(entity_kinds)
        for v in node.values():
            apply_store_vocabulary(v, roles, layers, entity_kinds)
    elif isinstance(node, list):
        for v in node:
            apply_store_vocabulary(v, roles, layers, entity_kinds)
    return node


def load_store_schema(fname):
    """Read schemas/<fname> with role/layer enums bound to the live store vocabulary (None if absent)."""
    spath = os.path.join(_schema_dir(), fname)
    if not os.path.isfile(spath):
        return None
    return apply_store_vocabulary(read_json(spath))


def validate_event_schema(ev):
    schema = load_store_schema("event.schema.json")
    if schema is None:
        return
    if ev.get("type") == "vv.recorded":  # additive event; older store schemas need no rewrite
        enum = schema.get("properties", {}).get("type", {}).get("enum")
        if isinstance(enum, list) and "vv.recorded" not in enum: enum.append("vv.recorded")
    violations = validate_json_schema(ev, schema, "$")
    if violations:
        raise SchemaValidationError("schemas/event.schema.json", violations)


def _validate_candidate(events_after, ignore_req_violations=None):
    st = replay(events_after)
    errors, _ = validate(st, ignore_req_violations=ignore_req_violations)
    if errors:
        raise SotError("event validation failed (log unchanged):\n  " + "\n  ".join(errors))
    return st


def _prepare_candidate_from_cache(event_list, expected_head=None, expected_subject_versions=None):
    base_st = cached_state()
    check_expected_head_state(base_st, expected_head)
    if expected_subject_versions:
        check_expected_subject_versions(base_st, expected_subject_versions)
    _, base_head_hash, base_head_seq, _ = state_head(base_st)
    prev = state_head_prev(base_st)
    sealed_list = []
    for ev in event_list:
        s = seal(ev, prev)
        validate_event_schema(s)
        sealed_list.append(s)
        prev = s
    ign_reqs = {s["subject"] for s in sealed_list if s.get("type") == "requirement.defined"} or None
    mdoc = {}
    mp = os.path.join(core.ROOT, "manifest.json")
    if os.path.isfile(mp):
        try:
            mdoc = read_json(mp)
        except (OSError, json.JSONDecodeError):
            mdoc = {}
    if isinstance(mdoc, dict) and str(mdoc.get("require_expected_version", "off")).lower() == "enforce" and not expected_subject_versions and not expected_head:
        unguarded = [s["subject"] for s in sealed_list if s.get("type") == "entity.revised"]
        if unguarded: raise SotError(f"stale-read protection: revision of {unguarded[0]} requires --expected-version/--if-match or --expected-head")
    fp_viols = check_field_provenance_events(base_st, sealed_list, mdoc)
    if fp_viols:
        subj = fp_viols[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise FieldProvenanceError(subj, fp_viols)
    from .governance import AuthorityError, ChangeControlError, check_authority_events, check_change_control_events
    auth_errs, _ = check_authority_events(base_st, sealed_list, mdoc)
    if auth_errs:
        subj = auth_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise AuthorityError(subj, auth_errs)
    cc_errs, _ = check_change_control_events(base_st, sealed_list, mdoc)
    if cc_errs:
        subj = cc_errs[0].get("subject") or (sealed_list[0].get("subject") if sealed_list else "unknown")
        raise ChangeControlError(subj, cc_errs)
    from .cli_lifecycle import run_v2_precommit_checks; run_v2_precommit_checks(base_st, sealed_list, mdoc)
    base_req_viols = evaluate_requirement_predicates(base_st["entities"], st=base_st)
    touched_subjects = {s["subject"] for s in sealed_list}
    cand_st = clone_and_apply(base_st, sealed_list)
    errors, _ = validate(
        cand_st,
        ignore_req_violations=ign_reqs,
        new_events=sealed_list,
        base_head_seq=base_head_seq,
        base_head_hash=base_head_hash,
        base_req_violations=base_req_viols,
        touched_subjects=touched_subjects,
    )
    if errors:
        raise SotError("event validation failed (log unchanged):\n  " + "\n  ".join(errors))
    return sealed_list, cand_st


def _append_sealed_locked(event_list, expected_head=None, expected_subject_versions=None):
    from .views import materialize
    with log_write_lock():
        if len(event_list) == 1 and event_list[0].get("tx_id"):
            _tx = event_list[0]["tx_id"]
            for _ex in (cached_state().get("events") or []):
                if _ex.get("tx_id") == _tx:
                    if _ex.get("type") != event_list[0].get("type") or _ex.get("subject") != event_list[0].get("subject"):
                        raise SotError(f"tx_id '{_tx}' already used by {_ex['event_id']} ({_ex['type']} on {_ex['subject']})")
                    return [_ex]
        sealed_list, st = _prepare_candidate_from_cache(
            event_list,
            expected_head=expected_head,
            expected_subject_versions=expected_subject_versions,
        )
        with open(core.LOG, "a", encoding="utf-8") as f:
            for s in sealed_list:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        advance_state_cache(st, core.LOG)
        if os.path.isfile(snapshot_path(core.LOG)):
            write_snapshot(st, core.LOG)
        materialize(st)
        return sealed_list


def append_event(event, dry_run=False, expected_head=None, expected_subject_versions=None):
    if not dry_run: return _append_sealed_locked([event], expected_head=expected_head, expected_subject_versions=expected_subject_versions)[0]
    return _prepare_candidate_from_cache([event], expected_head=expected_head, expected_subject_versions=expected_subject_versions)[0][0]

def append_events_batch(event_list, dry_run=False, expected_head=None, expected_subject_versions=None):
    if not dry_run: return _append_sealed_locked(event_list, expected_head=expected_head, expected_subject_versions=expected_subject_versions)
    return _prepare_candidate_from_cache(event_list, expected_head=expected_head, expected_subject_versions=expected_subject_versions)[0]


# ---------------------------------------------------------------- replay

def validate(st, ignore_req_violations=None, new_events=None, base_head_seq=None, base_head_hash=None,
             base_req_violations=None, touched_subjects=None, verify_artifacts=False):
    errors, warnings = list(st["errors"]), []
    mdoc = {}
    mp = os.path.join(core.ROOT, "manifest.json")
    if os.path.isfile(mp):
        try:
            mdoc = read_json(mp)
            if isinstance(mdoc, dict):
                for mk in sorted(mdoc.keys()):
                    if mk not in KNOWN_MANIFEST_KEYS:
                        if mk == "permissions_by_role":
                            warnings.append(
                                "manifest.json: unknown key 'permissions_by_role' — use 'role_permissions' instead "
                                "(otherwise custom roles silently downgrade to read-only)"
                            )
                        else:
                            warnings.append(f"manifest.json: unknown top-level key '{mk}'")
                m_roles = mdoc.get("roles")
                m_rperms = mdoc.get("role_permissions")
                if isinstance(m_roles, list) and isinstance(m_rperms, dict):
                    declared = set(m_roles)
                    for rk in sorted(m_rperms.keys()):
                        if rk not in declared:
                            warnings.append(
                                f"manifest.json: role_permissions defines '{rk}' which is not listed in manifest.roles"
                            )
        except (OSError, json.JSONDecodeError) as ex:
            errors.append(f"manifest.json: invalid JSON: {ex}")
    schemas_dir = os.path.join(core.ROOT, "schemas")
    if os.path.isdir(schemas_dir):
        for fname in sorted(os.listdir(schemas_dir)):
            if not fname.endswith(".json"):
                continue
            fpath = os.path.join(schemas_dir, fname)
            try:
                doc = read_json(fpath)
                if not isinstance(doc, dict):
                    errors.append(f"schemas/{fname}: schema root must be a JSON object")
                elif fname == "view-spec.schema.json":
                    schema_renderers = doc.get("properties", {}).get("renderer", {}).get("enum")
                    if not isinstance(schema_renderers, list):
                        errors.append("schemas/view-spec.schema.json: missing properties.renderer.enum")
                    else:
                        avail_r = available_renderers()
                        if set(schema_renderers) != set(avail_r):
                            missing = sorted(set(avail_r) - set(schema_renderers))
                            extra = sorted(set(schema_renderers) - set(avail_r))
                            errors.append(
                                f"schemas/view-spec.schema.json: renderer enum drift vs available_renderers() "
                                f"(missing={missing}, extra={extra}); hint: run 'sot.py upgrade-schemas'"
                            )
                # Guard evidence[].kind enum drift across every schema file
                if isinstance(doc, dict):
                    def _check_evidence_enums(node, spath="$"):
                        if isinstance(node, dict):
                            ev_node = node.get("evidence")
                            if isinstance(ev_node, dict) and ev_node.get("type") == "array":
                                items = ev_node.get("items") or {}
                                objs = []
                                if isinstance(items, dict) and "oneOf" in items:
                                    objs = [o for o in items["oneOf"] if isinstance(o, dict) and o.get("type") == "object"]
                                elif isinstance(items, dict):
                                    objs = [items]
                                for obj in objs:
                                    kind_spec = (obj.get("properties") or {}).get("kind")
                                    if isinstance(kind_spec, dict):
                                        enum_vals = kind_spec.get("enum")
                                        if not isinstance(enum_vals, list):
                                            errors.append(f"schemas/{fname}: {spath}.evidence.items.properties.kind missing enum")
                                        elif set(enum_vals) != set(available_evidence_kinds()):
                                            miss = sorted(set(available_evidence_kinds()) - set(enum_vals))
                                            ext = sorted(set(enum_vals) - set(available_evidence_kinds()))
                                            errors.append(
                                                f"schemas/{fname}: evidence[].kind enum drift vs sot.EVIDENCE_KINDS "
                                                f"(missing={miss}, extra={ext}); hint: run 'sot.py upgrade-schemas'"
                                            )
                            for k, v in node.items():
                                _check_evidence_enums(v, f"{spath}.{k}")
                        elif isinstance(node, list):
                            for idx, v in enumerate(node):
                                _check_evidence_enums(v, f"{spath}[{idx}]")
                    _check_evidence_enums(doc)
            except (OSError, json.JSONDecodeError) as ex:
                errors.append(f"schemas/{fname}: invalid JSON: {ex}")
    allowed_roles = set(store_roles())
    if new_events is not None:
        ev_iter = enumerate(new_events, (base_head_seq or 0) + 1)
        prev_hash = base_head_hash
        seen = set()
        prior_cutoff = base_head_seq or 0
        prior_ids = None
    else:
        ev_iter = enumerate(ensure_events(st), 1)
        prev_hash = None
        seen = set()
        prior_cutoff = 0
        prior_ids = None
    for i, ev in ev_iter:
        eid = ev.get("event_id", f"line{i}")
        for f in ("seq", "event_id", "type", "subject", "actor", "role", "timestamp", "rationale",
                  "evidence", "parents", "status", "payload", "prev_hash", "hash"):
            if f not in ev:
                errors.append(f"{eid}: missing field '{f}'")
        if ev.get("seq") != i:
            errors.append(f"{eid}: seq {ev.get('seq')} out of order (expected {i})")
        if ev.get("type") not in EVENT_TYPES:
            errors.append(f"{eid}: unknown type {ev.get('type')}")
        if ev.get("role") not in allowed_roles:
            errors.append(f"{eid}: unknown role {ev.get('role')}")
        if ev.get("status") not in STATUSES:
            errors.append(f"{eid}: status {ev.get('status')!r} not in {STATUSES}")
        if not str(ev.get("rationale", "")).strip():
            errors.append(f"{eid}: empty rationale")
        if not isinstance(ev.get("evidence"), list):
            errors.append(f"{eid}: evidence must be a list")
        elif not ev.get("evidence"):
            warnings.append(f"{eid}: no evidence recorded")
        try:
            dt.datetime.fromisoformat(ev.get("timestamp", ""))
        except (ValueError, TypeError):
            errors.append(f"{eid}: bad timestamp {ev.get('timestamp')!r}")
        for p in ev.get("parents", []) or []:
            if p in seen:
                continue
            if new_events is not None:
                if isinstance(p, str) and p.startswith("evt-") and p[4:].isdigit() and 1 <= int(p[4:]) <= prior_cutoff:
                    continue
                if prior_ids is None:
                    new_ids = {ne.get("event_id") for ne in new_events}
                    prior_ids = {pe.get("event_id") for pe in ensure_events(st) if pe.get("event_id") not in new_ids}
                if p in prior_ids:
                    continue
            errors.append(f"{eid}: parent {p} is not an earlier event")
        if ev.get("prev_hash") != prev_hash:
            errors.append(f"{eid}: prev_hash breaks the chain")
        if sha({k: v for k, v in ev.items() if k != "hash"}) != ev.get("hash"):
            errors.append(f"{eid}: hash mismatch (event altered after append?)")
        iset = ev.get("input_set")
        is_view_default = iset == "default" and ev.get("type") in ("view.defined", "view.updated")
        if iset and not is_view_default and iset not in st["input_sets"]:
            errors.append(f"{eid}: references unknown input set {iset}")
        if ev.get("type") in ("calc.bound", "view.defined") and not iset:
            errors.append(f"{eid}: {ev['type']} must be bound to a named input set")
        seen.add(eid)
        prev_hash = ev.get("hash")
    avail_kinds = available_entity_kinds()
    for eid, e in st["entities"].items():
        if e["kind"] not in avail_kinds:
            errors.append(f"{eid}: unknown kind {e['kind']}")
        for r in e.get("refs") or []:
            if r not in st["entities"]:
                errors.append(f"{eid}: ref {r} does not exist")
        if e["kind"] == "requirement":
            present = []
            allowed_layers = set(store_layers())
            for ly in e["data"].get("layers", []):
                if ly.get("layer") not in allowed_layers:
                    errors.append(f"{eid}: unknown requirement layer {ly.get('layer')}")
                present.append(ly.get("layer"))
                for f in ("role", "actor", "timestamp", "rationale", "evidence"):
                    if f not in ly.get("provenance", {}):
                        errors.append(f"{eid}: layer {ly.get('layer')} missing provenance.{f}")
            for r in e["data"].get("applies_to", []):
                if r not in st["entities"]:
                    errors.append(f"{eid}: applies_to {r} does not exist")
            if "target" in e["data"]:
                for t in requirement_targets(e["data"]):
                    if t not in st["entities"]:
                        errors.append(f"{eid}: target {t} does not exist")
    known_ids = set(st["entities"]) | set(st["bindings"]) | set(st["input_sets"]) | set(st.get("views") or {})
    known_ids |= {i.get("id") for i in st.get("issues") or []}
    for iss in st.get("issues") or []:
        for t in iss.get("affects") or []:
            if t not in known_ids:
                errors.append(f"{iss.get('event_id', iss.get('id'))}: issue {iss.get('id')} affects unknown target {t}")
    for sid in st["input_sets"]:
        try:
            resolve(st, sid)
        except SotError as ex:
            errors.append(str(ex))
    for bid, b in st["bindings"].items():
        if b["input_set"] not in st["input_sets"]:
            errors.append(f"{bid}: bound to unknown input set {b['input_set']}")
            continue
        if not b.get("engine", {}).get("name") or not b.get("engine", {}).get("version"):
            errors.append(f"{bid}: engine name and version required")
        if b.get("retired"):
            sup = b.get("superseded_by")
            if sup and sup not in st["bindings"]:
                errors.append(f"{bid}: superseded_by unknown binding {sup}")
            continue
        try:
            s = binding_state(st, b)
            if s["freshness"] == "stale":
                if s.get("stale_upstream"): warnings.append(f"{bid}: STALE via upstream calc(s): {', '.join(s['stale_upstream'])}")
                elif s.get("stale_set_membership"): warnings.append(f"{bid}: STALE (stale_set_membership) — set members changed ({short(b['input_hash'])} != {short(s['current_input_hash'])})")
                else: warnings.append(f"{bid}: STALE — recorded input hash {short(b['input_hash'])} != current {short(s['current_input_hash'])}")
            if s["missing_expected_inputs"]:
                warnings.append(f"{bid}: missing expected inputs: {', '.join(s['missing_expected_inputs'])}")
        except SotError as ex:
            errors.append(f"{bid}: {ex}")
    default_is = default_input_set(st)
    for vid, v in st["views"].items():
        avail_r = available_renderers()
        if v["renderer"] not in avail_r:
            errors.append(f"{vid}: unknown renderer {v['renderer']}")
        if v["input_set"] == "default":
            if not default_is or default_is not in st["input_sets"]:
                errors.append(f"{vid}: input_set 'default' points to unknown manifest.default_input_set {default_is!r}")
        elif v["input_set"] not in st["input_sets"]:
            errors.append(f"{vid}: bound to unknown input set {v['input_set']}")
        for s in v.get("select", []):
            if s not in st["entities"]:
                errors.append(f"{vid}: selects unknown entity {s}")
    for rel_path, vfn in load_plugin_validators():
        try:
            findings = vfn(st) or []
        except Exception as ex:
            errors.append(f"plugin {rel_path}: validator {getattr(vfn, '__name__', 'fn')} failed: {ex}")
            continue
        for item in findings:
            if isinstance(item, tuple) and len(item) == 2:
                level, msg = item
                if level == "error":
                    errors.append(f"[{rel_path}] {msg}")
                else:
                    warnings.append(f"[{rel_path}] {msg}")
    try:
        inv_findings = evaluate_invariants(st)
    except Exception as ex:
        errors.append(f"invariants evaluation failed: {ex}")
        inv_findings = []
    for level, msg in inv_findings:
        if level == "error":
            errors.append(msg)
        else:
            warnings.append(msg)
    from .governance import AuthorityError, check_requirement_parent_cycles, load_authority_policy
    try: load_authority_policy(mdoc=mdoc)
    except AuthorityError as aex: errors.append(str(aex))
    errors.extend(check_requirement_parent_cycles(st))
    if base_req_violations is None:
        fp_errs, fp_warns = validate_store_field_provenance(st, mdoc)
        errors.extend(fp_errs)
        warnings.extend(fp_warns)
        from .governance import compute_suspect_items
        warnings.extend(f"suspect [{x['kind']}]: {x['reason']}" for x in compute_suspect_items(st) if x.get("kind") in ("cr_partial_implementation_rejected", "overlapping_change_request", "artifact_changed"))
    from .quantities import validate_entity_quantities; _qe, _qw = validate_entity_quantities(st, mdoc=mdoc, touched_subjects=touched_subjects); errors.extend(_qe); warnings.extend(_qw)
    from .stages import check_stage_divergence; warnings.extend(f"stage_divergence: {d['summary']}" for d in check_stage_divergence(st, mdoc=mdoc))
    from .artifacts import verify_store_artifacts; _ae, _aw, _ = verify_store_artifacts(st, verify_blobs=verify_artifacts); errors.extend(_ae); warnings.extend(_aw)
    from .set_bindings import validate_set_aggregates; _se, _sw = validate_set_aggregates(st); errors.extend(_se); warnings.extend(_sw)
    after_viols = evaluate_requirement_predicates(st["entities"], ignore_requirements=ignore_req_violations, st=st)
    if base_req_violations is not None:
        is_calc_run_only = bool(new_events) and all(e.get("type") == "calc.run_recorded" for e in new_events)
        vdiff = diff_requirement_violations(base_req_violations, after_viols, touched_subjects=touched_subjects)
        for v in vdiff["blocking"]:
            msg = f"requirement violation: {format_violation(v)}"
            # Recording a calc run reports an objective calculation (surfaces in validate & view suspect);
            # an upstream edit making a calc binding stale yields an unverified warning until recomputed.
            if is_calc_run_only or v.get("unverified") or v.get("indeterminate"):
                warnings.append(msg)
            elif v["is_floor"] and not (v.get("ref_target") and any(isinstance(e.get("payload"), dict) and e["payload"].get("change_request_ref") for e in (new_events or ()))):
                errors.append(msg)
            else:
                warnings.append(msg)
    else:
        for v in after_viols:
            msg = f"{'requirement indeterminate: ' if v.get('indeterminate') else 'requirement violation: '}{format_violation(v)}"
            (errors if v["is_floor"] and not v.get("indeterminate") else warnings).append(msg)
    return errors, warnings


# ---------------------------------------------------------------- commands


# Re-exported from contract.py for backward compatibility
from .contract import (  # noqa: E402,F401
    _mcp_surface,
    build_event_payload_schemas,
    build_mcp_tools,
    get_schema_contract,
)
