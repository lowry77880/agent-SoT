"""Draft 2020-12 JSON Schema validation, append gates, store validation, and MCP tool contract."""
import datetime as dt
import json
import os
import re

from . import core
from .core import (
    CODE_LAYERS,
    ENTITY_KINDS,
    EVENT_TYPES,
    EVIDENCE_KINDS,
    LAYERS,
    RENDERERS,
    ROLES,
    STATUSES,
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

    if "enum" in schema:
        if instance not in schema["enum"]:
            violations.append({
                "path": path,
                "expected": f"one of {schema['enum']}",
                "got": repr(instance),
                "hint": f"Use one of: {', '.join(str(x) for x in schema['enum'])}",
            })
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
            violations.append({
                "path": path,
                "expected": "match exactly one schema in oneOf",
                "got": _type_name(instance),
                "hint": f"Value at {path} did not match any valid union variant",
            })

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

def validate_event_schema(ev):
    sdir = _schema_dir()
    spath = os.path.join(sdir, "event.schema.json")
    if not os.path.isfile(spath):
        return
    schema = read_json(spath)
    violations = validate_json_schema(ev, schema, "$")
    if violations:
        raise SchemaValidationError("schemas/event.schema.json", violations)


def _validate_candidate(events_after):
    st = replay(events_after)
    errors, _ = validate(st)
    if errors:
        raise SotError("event validation failed (log unchanged):\n  " + "\n  ".join(errors))
    return st


def _append_sealed_locked(event_list, expected_head=None, expected_subject_versions=None):
    from .views import materialize
    with log_write_lock():
        events = load_events()
        check_expected_head(events, expected_head)
        if expected_subject_versions:
            check_expected_subject_versions(replay(events), expected_subject_versions)
        cand = list(events)
        sealed_list = []
        for ev in event_list:
            s = seal(ev, cand[-1] if cand else None)
            validate_event_schema(s)
            cand.append(s)
            sealed_list.append(s)
        st = _validate_candidate(cand)
        with open(core.LOG, "a", encoding="utf-8") as f:
            for s in sealed_list:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if os.path.isfile(snapshot_path(core.LOG)):
            write_snapshot(st, core.LOG)
        materialize(st)
        return sealed_list


def append_event(event, dry_run=False, expected_head=None, expected_subject_versions=None):
    if not dry_run:
        return _append_sealed_locked(
            [event],
            expected_head=expected_head,
            expected_subject_versions=expected_subject_versions,
        )[0]
    events = load_events()
    check_expected_head(events, expected_head)
    if expected_subject_versions:
        check_expected_subject_versions(replay(events), expected_subject_versions)
    sealed = seal(event, events[-1] if events else None)
    validate_event_schema(sealed)
    _validate_candidate(events + [sealed])
    return sealed


def append_events_batch(event_list, dry_run=False, expected_head=None, expected_subject_versions=None):
    if not dry_run:
        return _append_sealed_locked(
            event_list,
            expected_head=expected_head,
            expected_subject_versions=expected_subject_versions,
        )
    events = load_events()
    check_expected_head(events, expected_head)
    if expected_subject_versions:
        check_expected_subject_versions(replay(events), expected_subject_versions)
    cand = list(events)
    sealed_list = []
    for ev in event_list:
        s = seal(ev, cand[-1] if cand else None)
        validate_event_schema(s)
        cand.append(s)
        sealed_list.append(s)
    _validate_candidate(cand)
    return sealed_list


# ---------------------------------------------------------------- replay

def validate(st):
    errors, warnings = list(st["errors"]), []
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
                                f"(missing={missing}, extra={extra})"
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
                                                f"(missing={miss}, extra={ext})"
                                            )
                            for k, v in node.items():
                                _check_evidence_enums(v, f"{spath}.{k}")
                        elif isinstance(node, list):
                            for idx, v in enumerate(node):
                                _check_evidence_enums(v, f"{spath}[{idx}]")
                    _check_evidence_enums(doc)
            except (OSError, json.JSONDecodeError) as ex:
                errors.append(f"schemas/{fname}: invalid JSON: {ex}")
    prev, seen = None, set()
    for i, ev in enumerate(ensure_events(st), 1):
        eid = ev.get("event_id", f"line{i}")
        for f in ("seq", "event_id", "type", "subject", "actor", "role", "timestamp", "rationale",
                  "evidence", "parents", "status", "payload", "prev_hash", "hash"):
            if f not in ev:
                errors.append(f"{eid}: missing field '{f}'")
        if ev.get("seq") != i:
            errors.append(f"{eid}: seq {ev.get('seq')} out of order (expected {i})")
        if ev.get("type") not in EVENT_TYPES:
            errors.append(f"{eid}: unknown type {ev.get('type')}")
        if ev.get("role") not in ROLES:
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
            if p not in seen:
                errors.append(f"{eid}: parent {p} is not an earlier event")
        if ev.get("prev_hash") != (prev["hash"] if prev else None):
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
        prev = ev
    avail_kinds = available_entity_kinds()
    for eid, e in st["entities"].items():
        if e["kind"] not in avail_kinds:
            errors.append(f"{eid}: unknown kind {e['kind']}")
        for r in e.get("refs") or []:
            if r not in st["entities"]:
                errors.append(f"{eid}: ref {r} does not exist")
        if e["kind"] == "requirement":
            present = []
            allowed_layers = set(manifest().get("requirement_layers") or LAYERS)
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
                if s.get("stale_upstream"):
                    warnings.append(f"{bid}: STALE via upstream calc(s): {', '.join(s['stale_upstream'])}")
                else:
                    warnings.append(f"{bid}: STALE — recorded input hash {short(b['input_hash'])} != current {short(s['current_input_hash'])}")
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
    return errors, warnings


# ---------------------------------------------------------------- commands


def build_event_payload_schemas():
    """Extract discriminated per-event payload schemas directly from schemas/event.schema.json."""
    spath = os.path.join(_schema_dir(), "event.schema.json")
    out = {}
    if os.path.isfile(spath):
        doc = read_json(spath)
        defs = doc.get("$defs", {})
        for rule in doc.get("allOf", []):
            ev_type = (
                rule.get("if", {})
                .get("properties", {})
                .get("type", {})
                .get("const")
            )
            if not ev_type:
                continue
            ps = rule.get("then", {}).get("properties", {}).get("payload", {})
            if "$ref" in ps:
                resolved = _resolve_ref(ps["$ref"], doc)
                if resolved is not None:
                    ps = resolved
            out[ev_type] = ps
        for et in EVENT_TYPES:
            if et not in out:
                def_key = "payload_" + et.replace(".", "_")
                out[et] = defs.get(def_key, {"type": "object"})
    else:
        for et in EVENT_TYPES:
            out[et] = {"type": "object"}
    return out


def build_mcp_tools():
    """Return MCP-compatible tool descriptors for all agent contract operations."""
    role_prop = {"type": "string", "enum": ROLES, "description": "Acting role (enforced by RBAC)."}
    status_prop = {"type": "string", "enum": STATUSES}
    sim_schema = {"type": "object", "description": "Simulate change-set patch (see schemas/simulate.schema.json)."}
    sim_path = os.path.join(_schema_dir(), "simulate.schema.json")
    if os.path.isfile(sim_path):
        try:
            sim_schema = read_json(sim_path)
        except Exception:
            pass

    return [
        {
            "name": "discover",
            "description": "Orient an agent to store head, active input sets, entities, bindings, views, issues, and roles (or delta since an event).",
            "cli_usage": "python3 sot.py discover [--role <r>] [--since <evt>] [--all] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "role": role_prop,
                    "since": {"type": "string", "pattern": "^evt-[0-9]{4,}$", "description": "Return compact delta since event_id."},
                    "all": {"type": "boolean", "default": False, "description": "Include historical input sets, retired bindings, and resolved issues."},
                    "json": {"type": "boolean", "default": False, "description": "Emit typed JSON object (no prose strings)."},
                },
            },
        },
        {
            "name": "delta",
            "description": "Return compact typed diff of all events, entity revisions, bindings, and issues strictly after <evt-id>.",
            "cli_usage": "python3 sot.py delta --since <evt> [--role <r>] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["since"],
                "properties": {
                    "since": {"type": "string", "pattern": "^evt-[0-9]{4,}$"},
                    "role": role_prop,
                    "json": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "read",
            "description": "Read a resolved entity, requirement, binding, view, issue, input set, event, or full state snapshot with provenance receipt.",
            "cli_usage": "python3 sot.py read [<id>] [-s <set|default|@head>] --role <r> --purpose <why>",
            "inputSchema": {
                "type": "object",
                "required": ["role", "purpose"],
                "properties": {
                    "target": {"type": "string", "description": "Entity/binding/view/issue/input_set/event ID, 'state', or omitted for full state."},
                    "input_set": {"type": "string", "default": "default", "description": "Named input set, 'default', or '@head' for latest entity versions."},
                    "role": role_prop,
                    "purpose": {"type": "string", "minLength": 1},
                },
            },
        },
        {
            "name": "query",
            "description": "Structured JSON query over entities, bindings, issues, or input sets with filtering and field projection.",
            "cli_usage": "python3 sot.py query --kind entity|binding|issue|input_set [-s <set|default|@head>] [--status <S>] [--id-prefix <P>] [--active-only] [--fields f1,f2] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["kind"],
                "properties": {
                    "kind": {"type": "string", "enum": ["entity", "binding", "issue", "input_set"]},
                    "input_set": {"type": "string", "description": "Named input set, 'default', or '@head'."},
                    "status": status_prop,
                    "id_prefix": {"type": "string", "description": "Filter records whose id starts with this prefix."},
                    "active_only": {"type": "boolean", "default": False, "description": "Exclude retired bindings, resolved issues, or historical input sets."},
                    "fields": {"type": "array", "items": {"type": "string"}, "description": "Comma-separated field names or dotted paths to project."},
                    "role": role_prop,
                    "purpose": {"type": "string"},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "propose",
            "description": "Append a schema-validated event (entity create/revise, decision, issue, status change, input_set, view, etc.) to events/events.jsonl.",
            "cli_usage": "python3 sot.py propose --type <t> --subject <id> --role <r> --rationale <why> [--data <json>] [--evidence <k:ref>] [--dry-run]",
            "inputSchema": {
                "type": "object",
                "required": ["type", "subject", "role", "rationale"],
                "properties": {
                    "type": {"type": "string", "enum": EVENT_TYPES},
                    "subject": {"type": "string", "minLength": 1},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string", "minLength": 1},
                    "status": {**status_prop, "default": "Preliminary", "description": "Event status (defaults to 'Preliminary')."},
                    "input_set": {"type": "string"},
                    "kind": {"type": "string"},
                    "title": {"type": "string"},
                    "data": {"type": "object", "description": "Entity data JSON object (or @file); wrapped into payload.data for entity creation/revision."},
                    "payload": {"type": "object", "description": "Full raw event payload JSON object (alternative to data)."},
                    "evidence": {"type": "array", "items": {"type": "string"}, "description": "List of 'kind:ref' evidence strings (required non-empty when strict=true)."},
                    "parents": {"type": "array", "items": {"type": "string"}},
                    "inherit_bindings": {"type": "boolean", "default": False},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "expected_subject_version": {"type": "integer", "minimum": 0, "description": "Single-subject CAS guard: expected current version of subject (0 = must not exist). CLI: --expected-subject-version <int>; see simulate.expected_subject_versions for multi-subject map."},
                    "strict": {"type": "boolean", "default": False, "description": "Reject empty evidence list when true."},
                    "respect_leases": {"type": "boolean", "default": False, "description": "Fail closed if another actor holds an active lease on the target subject."},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "bind-calc",
            "description": "Bind an external deterministic calculator script to an input set and optionally record an initial run.",
            "cli_usage": "python3 sot.py bind-calc --id <id> -s <set> --tool <n> --tool-version <v> --role <r> [--input <sel>] [--result <json>]",
            "inputSchema": {
                "type": "object",
                "required": ["id", "input_set", "tool", "tool_version", "role"],
                "properties": {
                    "id": {"type": "string", "minLength": 1},
                    "input_set": {"type": "string", "minLength": 1},
                    "tool": {"type": "string", "minLength": 1},
                    "tool_version": {"type": "string", "minLength": 1},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "purpose": {"type": "string"},
                    "rationale": {"type": "string"},
                    "input": {"type": "array", "items": {"type": "string"}, "description": "Entity or calc:<engine> input selectors."},
                    "expect": {"type": "array", "items": {"type": "string"}},
                    "result": {"type": "object"},
                    "status": status_prop,
                    "evidence": {"type": "array", "items": {"type": "string"}},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "expected_subject_version": {"type": "integer", "minimum": 0, "description": "Subject-level optimistic concurrency guard: expected current history version of binding id (0 = new binding)."},
                    "respect_leases": {"type": "boolean", "default": False, "description": "Fail closed if another actor holds an active lease on the target subject."},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "recompute",
            "description": "Topologically execute stale (or --force all) external calcs on an input set and record calc.run_recorded events.",
            "cli_usage": "python3 sot.py recompute -s <set|default> --role <r> --rationale <why> [--force] [--dry-run]",
            "inputSchema": {
                "type": "object",
                "required": ["input_set", "role", "rationale"],
                "properties": {
                    "input_set": {"type": "string", "minLength": 1},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string", "minLength": 1},
                    "status": status_prop,
                    "force": {"type": "boolean", "default": False},
                    "jobs": {"type": "integer", "minimum": 0, "default": 0, "description": "Max parallel calc workers per DAG level (0 = auto, 1 = sequential)."},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "respect_leases": {"type": "boolean", "default": False, "description": "Fail closed before any calc runs if another actor holds an active lease on a binding to be recomputed."},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "simulate",
            "description": "Evaluate an atomic JSON change-set (entity revisions, new input_set, inherited calc DAG, requirement checks) in memory; optionally --commit only if all checks pass.",
            "cli_usage": "python3 sot.py simulate --patch <file|JSON|-> [--role <r>] [--commit] [--allow-warnings] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["patch"],
                "properties": {
                    "patch": sim_schema,
                    "role": role_prop,
                    "commit": {"type": "boolean", "default": False},
                    "allow_warnings": {"type": "boolean", "default": False},
                    "jobs": {"type": "integer", "minimum": 0, "default": 0, "description": "Max parallel calc workers per DAG level (0 = auto, 1 = sequential)."},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "expected_subject_versions": {"type": "object", "additionalProperties": {"type": "integer", "minimum": 0}, "description": "Multi-subject CAS guards: map of subject_id -> expected version (CLI: repeatable --expected-subject-version <subject>=<int>; single-subject ops propose/bind-calc use expected_subject_version)."},
                    "respect_leases": {"type": "boolean", "default": False, "description": "Fail closed if another actor holds an active lease on the target subject."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "compare",
            "description": "Compare two input sets across entities, layered requirements, and calculation metrics with optional --only-shared, --calcs, --fields, and --format json.",
            "cli_usage": "python3 sot.py compare <setA> <setB> [--only-shared] [--calcs c1,c2] [--fields f1,f2] [--format markdown|json]",
            "inputSchema": {
                "type": "object",
                "required": ["set_a", "set_b"],
                "properties": {
                    "set_a": {"type": "string", "minLength": 1},
                    "set_b": {"type": "string", "minLength": 1},
                    "only_shared": {"type": "boolean", "default": False},
                    "calcs": {"type": "array", "items": {"type": "string"}, "description": "Filter calculation_deltas to specific engine names or binding IDs."},
                    "fields": {"type": "array", "items": {"type": "string"}, "description": "Project top-level sections and/or calculation metric names."},
                    "format": {"type": "string", "enum": ["markdown", "json"], "default": "markdown"},
                },
            },
        },
        {
            "name": "view",
            "description": "Render a registered view or named renderer (markdown or json) for an input set.",
            "cli_usage": "python3 sot.py view <view|renderer> [-s <set|default>] [--format markdown|json] [--write]",
            "inputSchema": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string", "description": "View ID (view.*) or renderer name."},
                    "input_set": {"type": "string"},
                    "format": {"type": "string", "enum": ["markdown", "json"]},
                    "full": {"type": "boolean", "default": False, "description": "With --format json, emit legacy full resolved snapshot."},
                    "write": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "validate",
            "description": "Verify hash chain, replay integrity, schema JSON validity, renderer drift, and binding freshness.",
            "cli_usage": "python3 sot.py validate [--strict] [--since <evt>] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "strict": {"type": "boolean", "default": False},
                    "since": {"type": "string", "pattern": "^evt-[0-9]{4,}$"},
                    "json": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "check-stale",
            "description": "Inspect calculation binding freshness, dependency edges, and upstream staleness.",
            "cli_usage": "python3 sot.py check-stale [-s <set|default>] [--active-only]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "input_set": {"type": "string"},
                    "active_only": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "snapshot",
            "description": "Write or clear the derived v3 zlib-compressed state snapshot checkpoint (.state.snapshot.json) for fast cold-start.",
            "cli_usage": "python3 sot.py snapshot [--clear] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "clear": {"type": "boolean", "default": False, "description": "Remove existing .state.snapshot.json instead of writing."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "checkpoint",
            "description": "Seal a verifiable checkpoint.sealed anchor (optionally rotating older events into events/archive/) or verify all sealed checkpoints and archive segments.",
            "cli_usage": "python3 sot.py checkpoint [--verify | --rotate] [--role <r>] [--actor <a>] [--rationale <why>] [--expected-head <hash>] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "verify": {"type": "boolean", "default": False, "description": "Verify all sealed checkpoints, archive segments, and full seq=1..N hash chain."},
                    "rotate": {"type": "boolean", "default": False, "description": "Archive prior active-log events into events/archive/ and start fresh active log at checkpoint anchor."},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "lease",
            "description": "Acquire, renew, or list non-blocking advisory subject leases with TTL (.leases.json) for multi-agent coordination.",
            "cli_usage": "python3 sot.py lease [--subject <id> --role <r> --actor <a> --ttl <sec> --purpose <why> --force] [--list] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "subject": {"type": "string", "description": "Subject id to claim or renew (omit or pass list=true to list active leases)."},
                    "role": role_prop,
                    "actor": {"type": "string", "description": "Holder/agent identifier."},
                    "ttl": {"type": "integer", "minimum": 1, "maximum": 86400, "default": 300, "description": "Lease TTL in seconds."},
                    "purpose": {"type": "string", "description": "Short work-in-progress note for other agents."},
                    "force": {"type": "boolean", "default": False, "description": "Override an active lease held by another actor."},
                    "list": {"type": "boolean", "default": False, "description": "List active advisory leases."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "release",
            "description": "Release an advisory subject lease held in .leases.json.",
            "cli_usage": "python3 sot.py release --subject <id> [--actor <a>] [--force] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["subject"],
                "properties": {
                    "subject": {"type": "string"},
                    "actor": {"type": "string", "description": "Verify holder matches actor before releasing."},
                    "force": {"type": "boolean", "default": False, "description": "Release even if held by another actor."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "export-delta",
            "description": "Export a self-verifying sot-delta/1 slice of hash-chained events after a base event (for incremental clone sync).",
            "cli_usage": "python3 sot.py export-delta [--since <evt|hash>] [--out <path>]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "since": {"type": "string", "description": "Base event_id or >=8-char hash prefix (omit for genesis)."},
                    "out": {"type": "string", "description": "Output file path (default: inline JSON)."},
                },
            },
        },
        {
            "name": "lineage",
            "description": "One-op provenance lineage graph: upstream/downstream entities, requirements, input sets, calc bindings, views and event-parent links for a subject (JSON or Markdown).",
            "cli_usage": "python3 sot.py lineage <subject> [--depth N] [--direction up|down|both] [--include-retired] [--no-events] [--since <evt>] [--format json|md]",
            "inputSchema": {
                "type": "object",
                "required": ["subject"],
                "properties": {
                    "subject": {"type": "string"},
                    "depth": {"type": "integer", "minimum": 1, "default": 2},
                    "direction": {"type": "string", "enum": ["up", "down", "both"], "default": "both"},
                    "include_retired": {"type": "boolean", "default": False},
                    "no_events": {"type": "boolean", "default": False},
                    "since": {"type": "string", "description": "impact preview: nodes changed after this event_id/hash prefix/last-checkpoint"},
                    "format": {"type": "string", "enum": ["json", "md"], "default": "json"},
                    "role": {"type": "string"},
                },
            },
        },
        {
            "name": "import-delta",
            "description": "Verify (digest, per-event hash, seq, prev_hash continuity, strict validation) and fast-forward the log with a delta; idempotent on overlap, exit 3 delta_conflict on divergence.",
            "cli_usage": "python3 sot.py import-delta --delta <file|JSON|-> [--dry-run]",
            "inputSchema": {
                "type": "object",
                "required": ["delta"],
                "properties": {
                    "delta": {"type": "string", "description": "Delta file path or inline JSON string."},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "export-bundle",
            "description": "Export a hash-verified portable .tar.gz store bundle (manifest, events, archives, schemas, plugins, optional v3 snapshot and calcs).",
            "cli_usage": "python3 sot.py export-bundle --out <path> [--no-snapshot] [--no-calcs] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["out"],
                "properties": {
                    "out": {"type": "string", "description": "Output .tar.gz bundle path."},
                    "no_snapshot": {"type": "boolean", "default": False},
                    "no_calcs": {"type": "boolean", "default": False},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "import-bundle",
            "description": "Verify and optionally extract a portable .tar.gz store bundle, checking bundle_hash, per-file SHA-256, checkpoint chain, and strict validation.",
            "cli_usage": "python3 sot.py import-bundle --bundle <path> [--dest <dir>] [--verify-only] [--overwrite] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["bundle"],
                "properties": {
                    "bundle": {"type": "string", "description": "Input .tar.gz bundle path."},
                    "dest": {"type": "string", "description": "Destination directory (required unless verify_only=true)."},
                    "verify_only": {"type": "boolean", "default": False},
                    "overwrite": {"type": "boolean", "default": False},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "schema",
            "description": "Self-describing machine/MCP tool contract and discriminated per-event payload schemas.",
            "cli_usage": "python3 sot.py schema [--op <op> | --event <type>] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "description": "Return MCP tool descriptor for one operation."},
                    "event": {"type": "string", "enum": EVENT_TYPES, "description": "Return discriminated payload schema for one event type."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
    ]


def get_schema_contract(op=None, event_type=None):
    """Build full or filtered self-describing MCP tool + event payload schema contract."""
    tools = build_mcp_tools()
    ev_schemas = build_event_payload_schemas()
    m = {}
    try:
        m = manifest()
    except Exception:
        pass
    if op:
        matches = [t for t in tools if t["name"] == op]
        if not matches:
            known = ", ".join(t["name"] for t in tools)
            raise SotError(f"unknown op '{op}'. Known ops: {known}")
        return {
            "schema_version": "mcp-tool-contract/1.0",
            "store_version": m.get("version"),
            "tool": matches[0],
        }
    if event_type:
        if event_type not in ev_schemas:
            raise SotError(f"unknown event type '{event_type}'. Known event types: {', '.join(EVENT_TYPES)}")
        return {
            "schema_version": "mcp-tool-contract/1.0",
            "store_version": m.get("version"),
            "event_type": event_type,
            "envelope_schema": "schemas/event.schema.json",
            "payload_schema": ev_schemas[event_type],
        }
    calcs_dir_rel = m.get("calcs_dir", "calcs")
    try:
        calcs_dir_rel = os.path.relpath(get_calcs_dir(), core.ROOT)
    except Exception:
        pass
    return {
        "schema_version": "mcp-tool-contract/1.0",
        "store_version": m.get("version"),
        "store_name": m.get("name"),
        "store_capabilities": {
            "calcs_dir": calcs_dir_rel,
            "entity_kinds": available_entity_kinds(),
            "renderers": available_renderers(),
            "plugins": plugin_info(),
        },
        "mcp_tools": tools,
        "mcp_surface": _mcp_surface(),
        "event_payload_schemas": ev_schemas,
    }


def _mcp_surface():
    """Compact listing of MCP resources, resource templates and prompts (names/URIs only)."""
    try:
        from . import mcp_server as ms
        return {
            "mcp_resources": [r["uri"] for r in ms._list_mcp_resources()],
            "resourceTemplates": [t["uriTemplate"] for t in ms._list_mcp_resource_templates()],
            "prompts": [p["name"] for p in ms._list_mcp_prompts()],
            "remote_sync": "sot.py sync --pull|--push http://host:port/mcp [--token T] [--dry-run] [--watch] (reads sot://delta, writes via import-delta; fails closed on divergence with a fork report)",
        }
    except Exception as e:  # never break the schema contract
        return {"error": str(e)}

