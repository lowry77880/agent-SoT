#!/usr/bin/env python3
"""house-sot: agent-optimized, event-sourced source of truth (v0.10).

Python 3 standard library only. The event log (events/events.jsonl) is the only
primary record; everything under entities/, input-sets/, bindings/, views/ and
projections/ is materialized or rendered from it.

Agent contract (5 operations): discover, read, propose, bind-calc, view.
Supporting: simulate, delta, compare, recompute, validate, resolve, check-stale, materialize, append (seed/maintenance).
"""
import argparse
import copy
import datetime as dt
from zoneinfo import ZoneInfo
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.environ.get("SOT_ROOT") or os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "events", "events.jsonl")


def set_root(path):
    global ROOT, LOG
    ROOT = os.path.abspath(path)
    LOG = os.path.join(ROOT, "events", "events.jsonl")
STATUSES = ["Preliminary", "Calculated", "Verified"]
LAYERS = ["national_code", "state_local", "owner", "builder"]
CODE_LAYERS = {"national_code", "state_local"}
ROLES = ["architect", "structural_engineer", "energy_modeler", "homeowner",
         "general_contractor", "inspector", "code_official", "system"]
ENTITY_KINDS = ["project", "site", "assembly", "wall", "opening", "space", "material",
                "system", "requirement", "decision", "issue"]
EVENT_TYPES = ["project.defined", "entity.created", "entity.revised", "requirement.defined",
               "input_set.defined", "input_set.promoted", "calc.bound", "calc.run_recorded", "calc.retired",
               "view.defined", "view.updated", "status.changed", "decision.recorded",
               "issue.raised", "issue.resolved"]
RENDERERS = ["agent_brief", "wall_assembly_spec", "requirements", "status_board",
             "assumptions", "schedule", "structural_schedule", "mep_schedule", "staleness"]
OPS5 = ["discover", "read", "propose", "bind-calc", "view"]

# Role permissions for the 5-op contract. "verify" governs Verified; "promote" governs default_input_set promotion.
PERMISSIONS = {
    "architect":            {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "structural_engineer":  {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
    "energy_modeler":       {"discover", "read", "propose", "bind-calc", "view"},
    "homeowner":            {"discover", "read", "propose", "view", "promote"},
    "general_contractor":   {"discover", "read", "propose", "bind-calc", "view"},
    "inspector":            {"discover", "read", "propose", "view", "verify"},
    "code_official":        {"discover", "read", "propose", "view", "verify", "promote"},
    "system":               {"discover", "read", "propose", "bind-calc", "view", "verify", "promote"},
}


ISSUE_SEVERITIES = ["info", "warning", "error", "blocker"]
_LEGACY_SEVERITY_MAP = {"low": "info", "medium": "warning", "high": "error", "critical": "blocker"}


class SotError(Exception):
    pass


class SchemaValidationError(SotError):
    def __init__(self, schema_name, violations):
        self.schema_name = schema_name
        self.violations = violations
        super().__init__(f"{schema_name}: {len(violations)} schema violation(s)")


# ---------------------------------------------------------------- utilities
def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()


def now_iso():
    return dt.datetime.now(ZoneInfo("America/Chicago")).replace(microsecond=0).isoformat()


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")


def load_events():
    if not os.path.exists(LOG):
        return []
    events = []
    with open(LOG, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise SotError(f"events.jsonl line {n}: invalid JSON: {e}")
    return events


def manifest():
    return read_json(os.path.join(ROOT, "manifest.json"))


def default_input_set(st=None):
    if st is not None and st.get("default_input_set"):
        return st["default_input_set"]
    return manifest().get("default_input_set")


def short(h):
    return h[:12] if isinstance(h, str) else str(h)


# ---------------------------------------------------------------- log writing
def seal(event, prev):
    event = dict(event)
    if not event.get("timestamp"):
        event["timestamp"] = now_iso()
    event.setdefault("parents", [])
    event.setdefault("evidence", [])
    event.setdefault("payload", {})
    event["seq"] = (prev["seq"] + 1) if prev else 1
    event["event_id"] = f"evt-{event['seq']:04d}"
    event["prev_hash"] = prev["hash"] if prev else None
    event.pop("hash", None)
    event["hash"] = sha(event)
    return event


def _schema_dir():
    local = os.path.join(ROOT, "schemas")
    if os.path.isdir(local):
        return local
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "schemas")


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


def validate_json_schema(instance, schema, path="$"):
    """Stdlib Draft 2020-12 subset JSON Schema validator returning structured violations."""
    violations = []
    if not isinstance(schema, dict):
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
        matches = sum(1 for sub in schema["oneOf"] if not validate_json_schema(instance, sub, path))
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
                violations.extend(validate_json_schema(item, schema["items"], f"{path}[{idx}]"))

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
                violations.extend(validate_json_schema(v, props[k], f"{path}.{k}"))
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
                    violations.extend(validate_json_schema(v, ap, f"{path}.{k}"))

    if "if" in schema and "then" in schema:
        if not validate_json_schema(instance, schema["if"], path):
            violations.extend(validate_json_schema(instance, schema["then"], path))

    if "allOf" in schema:
        for sub in schema["allOf"]:
            violations.extend(validate_json_schema(instance, sub, path))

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


def append_event(event, dry_run=False):
    events = load_events()
    sealed = seal(event, events[-1] if events else None)
    validate_event_schema(sealed)
    st = _validate_candidate(events + [sealed])
    if not dry_run:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(sealed, ensure_ascii=False) + "\n")
        materialize(st)
    return sealed


def append_events_batch(event_list, dry_run=False):
    events = load_events()
    cand = list(events)
    sealed_list = []
    for ev in event_list:
        s = seal(ev, cand[-1] if cand else None)
        validate_event_schema(s)
        cand.append(s)
        sealed_list.append(s)
    st = _validate_candidate(cand)
    if not dry_run:
        with open(LOG, "a", encoding="utf-8") as f:
            for s in sealed_list:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
        materialize(st)
    return sealed_list


# ---------------------------------------------------------------- replay
def _prov_of(ev):
    return {k: ev[k] for k in ("role", "actor", "timestamp", "rationale", "evidence")}


def _eseq(event_id):
    return int(event_id.split("-")[1])


def replay(events):
    """Fold the event log into current state. Pure and deterministic."""
    st = {"project": None, "entities": {}, "input_sets": {}, "bindings": {}, "views": {},
          "issues": [], "events": events, "errors": [],
          "default_input_set": None, "default_input_set_event": None}
    for ev in events:
        t, sid, p = ev.get("type"), ev.get("subject"), ev.get("payload", {})
        if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined",
                 "decision.recorded"):
            ents = st["entities"]
            if t == "entity.revised":
                if sid not in ents:
                    st["errors"].append(f"{ev['event_id']}: revision of unknown entity {sid}")
                    continue
                e = ents[sid]
                ver = e["version"] + 1
                data = copy.deepcopy(e["data"])
                data.update(copy.deepcopy(p.get("data", {})))
            else:
                if sid in ents:
                    st["errors"].append(f"{ev['event_id']}: create of existing entity {sid}")
                    continue
                ver = 1
                data = copy.deepcopy(p.get("data", {}))
                default_kind = {"project.defined": "project", "requirement.defined": "requirement"}.get(t, "decision")
                e = {"id": sid, "kind": p.get("kind", default_kind), "history": [], "versions": {}}
                ents[sid] = e
            snap = {"version": ver, "status": ev["status"], "data": data,
                    "title": p.get("title", e.get("title")), "refs": p.get("refs", e.get("refs", [])),
                    "tags": p.get("tags", e.get("tags", [])), "provenance": _prov_of(ev),
                    "event_id": ev["event_id"]}
            if t == "requirement.defined":
                for ly in data.get("layers", []):
                    ly.setdefault("event_id", ev["event_id"])
            e["versions"][str(ver)] = snap
            e.update({"version": ver, "status": ev["status"], "data": data, "title": snap["title"],
                      "refs": snap["refs"], "tags": snap["tags"], "provenance": snap["provenance"]})
            e["history"].append(ev["event_id"])
            if t == "project.defined":
                st["project"] = sid
        elif t == "input_set.defined":
            if sid in st["input_sets"]:
                st["errors"].append(f"{ev['event_id']}: duplicate input_set.defined for immutable input set '{sid}'")
                continue
            st["input_sets"][sid] = {
                "id": sid, "kind": p.get("kind", "baseline"), "title": p.get("title", sid),
                "description": p.get("description", ""), "extends": p.get("extends"),
                "members": p.get("members", "*"), "overrides": p.get("overrides", {}),
                "status": ev["status"], "provenance": _prov_of(ev), "event_id": ev["event_id"],
                "_pin_seq": ev["seq"]}
        elif t == "input_set.promoted":
            if sid not in st["input_sets"]:
                st["errors"].append(f"{ev['event_id']}: cannot promote unknown input set '{sid}'")
                continue
            if "promote" not in PERMISSIONS.get(ev.get("role"), set()):
                st["errors"].append(f"{ev['event_id']}: role '{ev.get('role')}' is not permitted to promote default_input_set")
                continue
            st["default_input_set"] = sid
            st["default_input_set_event"] = ev["event_id"]
        elif t == "calc.bound":
            prev_b = st["bindings"].get(sid)
            prev_runs = list(prev_b["runs"]) if prev_b else []
            prev_hist = list(prev_b["history"]) if prev_b else []
            new_b = {
                "id": sid, "purpose": p.get("purpose", prev_b["purpose"] if prev_b else ""),
                "input_set": ev.get("input_set") or p.get("input_set"),
                "engine": p.get("engine", {}), "inputs": p.get("inputs", []), "expects": p.get("expects", []),
                "input_set_hash": p.get("input_set_hash"), "input_hash": p.get("input_hash"),
                "run_state": p.get("run_state", "pending_run"), "status": ev["status"],
                "result": p.get("result"), "runs": prev_runs, "provenance": _prov_of(ev),
                "retired": False, "retired_at_event": None, "superseded_by": None,
                "history": prev_hist + [ev["event_id"]]}
            if new_b["run_state"] == "complete" and new_b["result"] is not None:
                new_b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                                      "engine": new_b["engine"], "input_hash": new_b["input_hash"],
                                      "result": new_b["result"], "run_state": new_b["run_state"],
                                      "status": new_b["status"], "provenance": _prov_of(ev)})
            st["bindings"][sid] = new_b
        elif t == "calc.run_recorded":
            b = st["bindings"].get(sid)
            if not b:
                st["errors"].append(f"{ev['event_id']}: run recorded for unknown binding {sid}")
                continue
            b["runs"].append({"event_id": ev["event_id"], "timestamp": ev["timestamp"],
                              "engine": p.get("engine", b["engine"]), "input_hash": p.get("input_hash"),
                              "result": p.get("result"), "run_state": p.get("run_state", "complete"),
                              "status": ev["status"], "provenance": _prov_of(ev)})
            b["run_state"] = p.get("run_state", "complete")
            b["result"] = p.get("result")
            b["input_hash"] = p.get("input_hash", b["input_hash"])
            b["input_set_hash"] = p.get("input_set_hash", b["input_set_hash"])
            b["status"] = ev["status"]
            b["history"].append(ev["event_id"])
        elif t == "calc.retired":
            b = st["bindings"].get(sid)
            if not b:
                st["errors"].append(f"{ev['event_id']}: cannot retire unknown binding {sid}")
                continue
            b["retired"] = True
            b["retired_at_event"] = ev["event_id"]
            b["superseded_by"] = p.get("superseded_by")
            b["provenance"] = _prov_of(ev)
            b["history"].append(ev["event_id"])
        elif t == "view.defined":
            st["views"][sid] = {
                "id": sid, "renderer": p.get("renderer"), "input_set": ev.get("input_set") or p.get("input_set"),
                "select": p.get("select", []), "format": p.get("format", "markdown"),
                "description": p.get("description", ""), "status": ev["status"],
                "provenance": _prov_of(ev), "event_id": ev["event_id"], "history": [ev["event_id"]]}
        elif t == "view.updated":
            v = st["views"].get(sid)
            if not v:
                st["errors"].append(f"{ev['event_id']}: cannot update unknown view {sid}")
                continue
            if p.get("renderer"):
                v["renderer"] = p["renderer"]
            new_is = ev.get("input_set") or p.get("input_set")
            if new_is:
                v["input_set"] = new_is
            if "select" in p:
                v["select"] = p["select"]
            if "format" in p:
                v["format"] = p["format"]
            if "description" in p:
                v["description"] = p["description"]
            v["status"] = ev["status"]
            v["provenance"] = _prov_of(ev)
            v["event_id"] = ev["event_id"]
            v.setdefault("history", []).append(ev["event_id"])
        elif t == "status.changed":
            tgt = _find_any(st, sid)
            if tgt is None:
                st["errors"].append(f"{ev['event_id']}: status change on unknown subject {sid}")
                continue
            tgt["status"] = ev["status"]
            if "versions" in tgt:
                tgt["versions"][str(tgt["version"])]["status"] = ev["status"]
            tgt.setdefault("history", []).append(ev["event_id"])
        elif t == "issue.raised":
            affects = []
            for key in ("affects", "affected_entities", "affected_bindings", "about"):
                vals = p.get(key)
                if isinstance(vals, list):
                    for item in vals:
                        if isinstance(item, str) and item and item not in affects:
                            affects.append(item)
            raw_sev = p.get("severity")
            sev = _LEGACY_SEVERITY_MAP.get(raw_sev, raw_sev) if isinstance(raw_sev, str) else "warning"
            if sev not in ISSUE_SEVERITIES:
                sev = "warning"
            st["issues"].append({"id": sid, "input_set": ev.get("input_set"), "status": ev["status"],
                                 "state": "open", "severity": sev, "affects": affects,
                                 "summary": p.get("summary", ""),
                                 "provenance": _prov_of(ev), "event_id": ev["event_id"], "resolution": None})
        elif t == "issue.resolved":
            matches = [i for i in st["issues"] if i["id"] == sid]
            if not matches:
                st["errors"].append(f"{ev['event_id']}: cannot resolve unknown issue {sid}")
                continue
            iss = matches[-1]
            iss["state"] = "resolved"
            iss["status"] = ev["status"]
            iss["resolution"] = {
                "event_id": ev["event_id"],
                "resolved_by": p.get("resolved_by"),
                "summary": p.get("summary") or ev.get("rationale", ""),
                "provenance": _prov_of(ev),
            }
        else:
            st["errors"].append(f"{ev.get('event_id')}: unknown event type {t}")
    return st


def _find_any(st, sid):
    for coll in ("entities", "input_sets", "bindings", "views"):
        if sid in st[coll]:
            return st[coll][sid]
    return None


# ---------------------------------------------------------------- resolution
def _set_path(obj, dotted, value):
    parts = dotted.split(".")
    cur = obj
    for part in parts[:-1]:
        cur = cur.setdefault(part, {})
    cur[parts[-1]] = value


def _get_path(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _entity_at(e, ver):
    v = e["versions"][str(ver)]
    return {"id": e["id"], "kind": e["kind"], "version": v["version"], "title": v["title"],
            "status": v["status"], "data": copy.deepcopy(v["data"]), "refs": v["refs"], "tags": v["tags"],
            "provenance": v["provenance"], "version_event": v["event_id"], "history": list(e["history"])}


def resolve(st, set_id, _stack=()):
    if set_id not in st["input_sets"]:
        raise SotError(f"unknown input set '{set_id}'. Known: {', '.join(sorted(st['input_sets'])) or '(none)'}")
    if set_id in _stack:
        raise SotError(f"input set cycle: {' -> '.join(_stack + (set_id,))}")
    s = st["input_sets"][set_id]
    ents = {}
    if s.get("extends"):
        base = resolve(st, s["extends"], _stack + (set_id,))
        ents = {k: copy.deepcopy(v) for k, v in base["entities"].items()}
    members = s["members"]
    if members == "*":
        if not s.get("extends"):
            for eid, e in st["entities"].items():
                pinned = None
                for v in sorted(e["versions"], key=int):
                    if _eseq(e["versions"][v]["event_id"]) <= s["_pin_seq"]:
                        pinned = v
                if pinned:
                    ents[eid] = _entity_at(e, pinned)
    elif members:
        for eid, ver in members.items():
            e = st["entities"].get(eid)
            if not e or str(ver) not in e["versions"]:
                raise SotError(f"input set {set_id}: member {eid}@{ver} does not exist")
            ents[eid] = _entity_at(e, ver)
    for eid, patch in (s.get("overrides") or {}).items():
        if eid not in ents:
            raise SotError(f"input set {set_id}: override targets {eid}, not a member")
        for path, val in patch.items():
            _set_path(ents[eid]["data"], path, val)
        ents[eid].setdefault("scenario_overrides", {}).update(patch)
        ents[eid]["scenario_override_set"] = set_id
    reqs = {eid: resolve_requirement(v) for eid, v in sorted(ents.items()) if v["kind"] == "requirement"}
    snap = {"input_set": set_id, "entities": {k: ents[k] for k in sorted(ents)}, "requirements": reqs}
    snap["input_set_hash"] = sha({"input_set": set_id, "entities": {
        k: {"version": v["version"], "data": v["data"]} for k, v in sorted(ents.items())}})
    snap["status_hash"] = sha({k: v["status"] for k, v in sorted(ents.items())})
    return snap


# ---------------------------------------------------------------- layered requirements
def _cmp(direction, a, b):
    """Relation of a relative to b: stricter / weaker / equal / incomparable."""
    if a == b:
        return "equal"
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    if direction in ("min", "max") and num(a) and num(b):
        better = a > b if direction == "min" else a < b
        return "stricter" if better else "weaker"
    if direction in ("min", "max") and isinstance(a, list) and isinstance(b, list):
        sa, sb = set(map(canonical, a)), set(map(canonical, b))
        if sa < sb:
            return "stricter" if direction == "max" else "weaker"
        if sb < sa:
            return "weaker" if direction == "max" else "stricter"
    return "incomparable"


def resolve_requirement(req):
    d = req["data"]
    params = d.get("parameters", {})
    layers = sorted(d.get("layers", []), key=lambda L: LAYERS.index(L["layer"]) if L["layer"] in LAYERS else 99)
    out = {"requirement": req["id"], "title": req.get("title"), "applies_to": d.get("applies_to", []),
           "layer_order": LAYERS, "layers_present": [L["layer"] for L in layers], "parameters": {}, "conflicts": [], "resolved_overrides": []}
    for pname, pdef in params.items():
        direction = pdef.get("direction", "nominal")
        gov, floor, trace = None, None, []
        for L in layers:
            c = L.get("claims", {}).get(pname)
            if c is None:
                continue
            lname = L["layer"]
            ov = L.get("override") or {}
            entry = {"layer": lname, "value": c.get("value"), "display": c.get("display"),
                     "intent": c.get("intent"), "status": L.get("status"),
                     "source": L.get("source"), "event_id": L.get("event_id")}
            if gov is None:
                gov = dict(entry)
                entry["outcome"] = "sets baseline"
            else:
                rel = _cmp(direction, c.get("value"), gov["value"])
                declared = bool(ov.get("declared")) or c.get("intent") == "override"
                below_floor = floor is not None and _cmp(direction, c.get("value"), floor["value"]) == "weaker"
                if rel == "equal":
                    entry["outcome"] = f"confirms {gov['layer']} (no change)"
                elif rel == "stricter":
                    entry["outcome"] = f"tightens: supersedes {gov['layer']}"
                    gov = dict(entry)
                elif lname in CODE_LAYERS:
                    entry["outcome"] = f"adopted-code layer sets value; supersedes {gov['layer']}"
                    gov = dict(entry)
                elif declared and below_floor:
                    entry["outcome"] = f"REJECTED: {lname} override weaker than mandatory {floor['layer']} floor"
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is False:
                    entry["outcome"] = f"REJECTED BY OWNER: builder override declined; {gov['layer']} governs"
                    out["resolved_overrides"].append({"parameter": pname, "layer": lname, "disposition": "rejected_by_owner",
                                                      "governing_layer": gov["layer"]})
                elif declared and lname == "builder" and ov.get("accepted_by_owner") is not True:
                    entry["outcome"] = (f"NOT APPLIED: builder override {'relaxes' if rel == 'weaker' else 'changes'} "
                                        f"{gov['layer']} without recorded owner acceptance; {gov['layer']} governs")
                    out["conflicts"].append({"parameter": pname, "layer": lname, "reason": entry["outcome"],
                                             "needs": "owner acceptance or revised builder practice"})
                elif declared:
                    entry["outcome"] = f"{lname} override supersedes {gov['layer']}"
                    gov = dict(entry)
                elif rel == "weaker":
                    entry["outcome"] = f"weaker than {gov['layer']} and no override declared; {gov['layer']} governs"
                else:
                    entry["outcome"] = (f"incomparable with {gov['layer']}; {gov['layer']} governs unless an explicit, "
                                        "accepted override is declared")
            if lname in CODE_LAYERS and (floor is None or _cmp(direction, c.get("value"), floor["value"]) == "stricter"):
                floor = dict(entry)
            trace.append(entry)
        out["parameters"][pname] = {
            "direction": direction, "unit": pdef.get("unit"), "description": pdef.get("description"),
            "effective": None if gov is None else {"value": gov["value"], "display": gov.get("display"),
                                                    "winning_layer": gov["layer"], "status": gov.get("status"),
                                                    "source": gov.get("source")},
            "code_floor": None if floor is None else {"value": floor["value"], "display": floor.get("display"),
                                                      "layer": floor["layer"]},
            "trace": trace}
    return out


# ---------------------------------------------------------------- calculation bindings
def _match_calc_bindings(st, set_id, target, exclude_id=None):
    norm = target.replace("-", "_")
    matches = []
    for bid, ob in st["bindings"].items():
        if bid == exclude_id or ob.get("retired") or ob.get("input_set") != set_id:
            continue
        ename = (ob.get("engine") or {}).get("name") or ""
        if bid == target or ename == target or ename.replace("-", "_") == norm:
            matches.append(ob)
    matches.sort(key=lambda x: x["id"])
    return matches


def calc_dependencies(st, b):
    dep_ids, unresolved = [], []
    for sel in b.get("inputs") or []:
        s = sel.get("selector", "")
        if not s.startswith("calc:"):
            continue
        target = s[5:]
        matches = _match_calc_bindings(st, b["input_set"], target, exclude_id=b["id"])
        if not matches:
            unresolved.append(target)
        else:
            for m in matches:
                if m["id"] not in dep_ids:
                    dep_ids.append(m["id"])
    return dep_ids, unresolved


def select_inputs(snap, selectors, st=None, exclude_binding_id=None):
    ents = snap["entities"]
    picked = {}
    for sel in selectors or [{"selector": "*"}]:
        s = sel.get("selector", "*")
        fields = sel.get("fields")
        if s.startswith("calc:"):
            if st is not None:
                target = s[5:]
                for mb in _match_calc_bindings(st, snap["input_set"], target, exclude_id=exclude_binding_id):
                    res = mb.get("result")
                    res_val = {f: _get_path(res or {}, f) for f in fields} if fields else res
                    picked[f"calc:{mb['id']}"] = {
                        "binding_id": mb["id"],
                        "engine": mb.get("engine"),
                        "input_hash": mb.get("input_hash"),
                        "run_state": mb.get("run_state"),
                        "result": res_val,
                    }
            continue
        for eid, e in ents.items():
            ok = (s == "*" or (s.startswith("kind:") and e["kind"] == s[5:]) or
                  (s.startswith("id:") and eid == s[3:]) or
                  (s.startswith("tag:") and s[4:] in (e.get("tags") or [])) or
                  (s == "requirements" and e["kind"] == "requirement"))
            if not ok:
                continue
            picked[eid] = {f: _get_path(e, f) for f in fields} if fields else {"version": e["version"], "data": e["data"]}
            if e["kind"] == "requirement" and eid in snap["requirements"]:
                picked[eid]["resolved_requirements"] = {
                    k: v["effective"] for k, v in snap["requirements"][eid]["parameters"].items()}
    return {k: picked[k] for k in sorted(picked)}


def _expected_present(snap, dotted):
    eid, _, path = dotted.partition(":")
    e = snap["entities"].get(eid)
    return e is not None and (not path or _get_path(e["data"], path) is not None)


def binding_state(st, b, _seen=None):
    seen = set() if _seen is None else set(_seen)
    if b["id"] in seen:
        raise SotError(f"calc dependency cycle involving {b['id']}")
    seen.add(b["id"])
    snap = resolve(st, b["input_set"])
    cur_in = sha(select_inputs(snap, b["inputs"], st=st, exclude_binding_id=b["id"]))
    missing = [x for x in b.get("expects", []) if not _expected_present(snap, x)]
    dep_ids, unresolved = calc_dependencies(st, b)
    stale_upstream = []
    if not b.get("retired"):
        for did in dep_ids:
            dbs = binding_state(st, st["bindings"][did], _seen=seen)
            if dbs["freshness"] != "fresh":
                stale_upstream.append(did)
        for ut in unresolved:
            missing.append(f"calc:{ut}")
    if b.get("retired"):
        freshness = "retired"
    elif b.get("input_hash") and b["input_hash"] != cur_in:
        freshness = "stale"
    elif stale_upstream:
        freshness = "stale"
    elif b.get("run_state") != "complete":
        freshness = "unrun"
    else:
        freshness = "fresh"
    return {"binding": b["id"], "input_set": b["input_set"], "engine": b["engine"],
            "run_state": b.get("run_state"), "status": b["status"], "freshness": freshness,
            "retired": bool(b.get("retired")), "superseded_by": b.get("superseded_by"),
            "depends_on": dep_ids, "stale_upstream": stale_upstream,
            "recorded_input_hash": b.get("input_hash"), "current_input_hash": cur_in,
            "recorded_input_set_hash": b.get("input_set_hash"), "current_input_set_hash": snap["input_set_hash"],
            "missing_expected_inputs": missing}


# ---------------------------------------------------------------- materialize
def _topo_sort_bindings(st, bindings_list):
    tmap = {b["id"]: b for b in bindings_list}
    ordered, temp, perm = [], set(), set()
    def _visit(bid):
        if bid in perm:
            return
        if bid in temp:
            raise SotError(f"calc dependency cycle involving {bid}")
        temp.add(bid)
        deps, _ = calc_dependencies(st, tmap[bid])
        for d in sorted(deps):
            if d in tmap:
                _visit(d)
        temp.remove(bid)
        perm.add(bid)
        ordered.append(tmap[bid])
    for bid in sorted(tmap):
        _visit(bid)
    return ordered


def _inherited_binding_id(parent_bid, parent_set_id, new_set_id, engine_name, existing_ids):
    p_sfx = parent_set_id.replace("-", "_")
    n_sfx = new_set_id.replace("-", "_")
    if parent_bid.endswith("." + p_sfx):
        cand = parent_bid[:-len(p_sfx)] + n_sfx
    elif engine_name:
        cand = f"calc.{engine_name.replace('-', '_')}.{n_sfx}"
    else:
        cand = f"{parent_bid}.{n_sfx}"
    if cand not in existing_ids:
        return cand
    i = 2
    while f"{cand}_{i}" in existing_ids:
        i += 1
    return f"{cand}_{i}"


def build_inherited_binding_events(st, parent_set_id, new_set_id, new_set_event_id,
                                   role, actor, rationale, timestamp, status="Preliminary"):
    """Build calc.bound events inheriting all active bindings from parent_set_id onto new_set_id."""
    parent_active = [b for b in st["bindings"].values()
                     if b["input_set"] == parent_set_id and not b.get("retired")]
    if not parent_active:
        return [], {}
    ordered = _topo_sort_bindings(st, parent_active)
    existing_ids = set(st["bindings"].keys())
    id_map = {}
    for pb in ordered:
        ename = (pb.get("engine") or {}).get("name") or ""
        cid = _inherited_binding_id(pb["id"], parent_set_id, new_set_id, ename, existing_ids)
        id_map[pb["id"]] = cid
        existing_ids.add(cid)
    snap = resolve(st, new_set_id)
    events_out = []
    for pb in ordered:
        cid = id_map[pb["id"]]
        new_inputs = []
        for sel in copy.deepcopy(pb.get("inputs") or []):
            s = sel.get("selector", "")
            if s.startswith("calc:"):
                tgt = s[5:]
                if tgt in id_map:
                    sel["selector"] = "calc:" + id_map[tgt]
            new_inputs.append(sel)
        eng = copy.deepcopy(pb.get("engine") or {})
        eng_ref = f"{eng.get('path') or eng.get('name')}@{eng.get('version')}"
        parents = []
        for pid in (new_set_event_id, pb["history"][-1] if pb.get("history") else None):
            if pid and pid not in parents:
                parents.append(pid)
        payload = {
            "purpose": pb.get("purpose", ""),
            "engine": eng,
            "inputs": new_inputs,
            "expects": copy.deepcopy(pb.get("expects") or []),
            "input_set_hash": snap["input_set_hash"],
            "input_hash": sha(select_inputs(snap, new_inputs, st=st, exclude_binding_id=cid)),
            "run_state": "pending_run",
            "result": None,
        }
        ev = {
            "type": "calc.bound",
            "subject": cid,
            "actor": actor,
            "role": role,
            "timestamp": timestamp,
            "rationale": f"{rationale} (inherited from {pb['id']} on {parent_set_id})",
            "evidence": [{"kind": "calc_spec", "ref": eng_ref, "note": f"inherited from {pb['id']}"}],
            "parents": parents,
            "input_set": new_set_id,
            "status": status,
            "payload": payload,
        }
        events_out.append(ev)
    return events_out, id_map


def materialize(st):
    """Write derived state. Safe to delete; regenerated from the log."""
    for sub in ("entities", "input-sets", "bindings", "views"):
        d = os.path.join(ROOT, sub)
        os.makedirs(d, exist_ok=True)
        for fn in os.listdir(d):
            if fn.endswith(".json"):
                os.remove(os.path.join(d, fn))
    for eid, e in st["entities"].items():
        write_json(os.path.join(ROOT, "entities", eid + ".json"), dict(e, materialized=True))
    states = []
    for sid, s in st["input_sets"].items():
        rec = {k: v for k, v in s.items() if not k.startswith("_")}
        try:
            snap = resolve(st, sid)
            rec["resolved_input_set_hash"] = snap["input_set_hash"]
            rec["resolved_members"] = {k: v["version"] for k, v in sorted(snap["entities"].items())}
        except SotError as ex:
            rec["resolve_error"] = str(ex)
        write_json(os.path.join(ROOT, "input-sets", sid + ".json"), dict(rec, materialized=True))
    for bid, b in st["bindings"].items():
        rec = dict(b)
        try:
            bs = binding_state(st, b)
            rec["freshness"] = bs["freshness"]
            rec["depends_on"] = bs["depends_on"]
            rec["stale_upstream"] = bs["stale_upstream"]
            rec["missing_expected_inputs"] = bs["missing_expected_inputs"]
            states.append(bs)
        except SotError as ex:
            rec["freshness"] = "error"
            rec["depends_on"] = []
            rec["stale_upstream"] = []
            rec["error"] = str(ex)
        write_json(os.path.join(ROOT, "bindings", bid + ".json"), dict(rec, materialized=True))
    for vid, v in st["views"].items():
        write_json(os.path.join(ROOT, "views", vid + ".json"), dict(v, materialized=True))
    if st.get("default_input_set"):
        mpath = os.path.join(ROOT, "manifest.json")
        if os.path.isfile(mpath):
            m = read_json(mpath)
            if m.get("default_input_set") != st["default_input_set"]:
                m["default_input_set"] = st["default_input_set"]
                write_json(mpath, m)
    index = build_index(st, states)
    write_json(os.path.join(ROOT, "views", "index.json"), index)
    c = index["counts"]
    lines = [
        "# Agent index (materialized from events/events.jsonl; do not edit)", "",
        f"- events: {c['events']} (head {short(index['log_head'])})",
        f"- default_input_set: {index['default_input_set']}",
        f"- active: {c['entities']} entities, {len(index['input_sets'])} input_sets ({index['historical_input_sets_count']} historical), "
        f"{c['bindings']} bindings ({index['retired_bindings_count']} retired), {c['issues_open']} open issues ({index['resolved_issues_count']} resolved)",
        "",
    ]
    for k in ("entities", "input_sets", "bindings", "views", "issues"):
        lines.append(f"## {k}")
        if k == "issues":
            items = [f"{i['id']} [{i['severity']}] affects={','.join(i['affects'])}: {i['summary']} ({i['status']})"
                     for i in index["issues"]]
        else:
            items = index[k]
        lines += ["- " + item for item in items] or ["- (none)"]
        lines.append("")
    with open(os.path.join(ROOT, "views", "index.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return index


def _status_counts(st):
    counts = {s: 0 for s in STATUSES}
    for coll in ("entities", "input_sets", "bindings", "views"):
        for x in st[coll].values():
            counts[x["status"]] = counts.get(x["status"], 0) + 1
    return counts


def open_issues(st):
    return [i for i in st["issues"] if i.get("state", "open") != "resolved"]


def resolved_issues(st):
    return [i for i in st["issues"] if i.get("state") == "resolved"]


def build_index(st, binding_states):
    ev = st["events"]
    oi = open_issues(st)
    ri = resolved_issues(st)
    active_bs = [b for b in binding_states if not b.get("retired")]
    retired_bs = [b for b in binding_states if b.get("retired")]
    def_set = default_input_set(st)
    active_sets = {b["input_set"] for b in active_bs}
    if def_set:
        active_sets.add(def_set)
    active_is = [f"{k} ({v['kind']}, {v['status']})" for k, v in sorted(st["input_sets"].items()) if k in active_sets]
    hist_is_n = len(st["input_sets"]) - len(active_is)
    def _fmt_b(b):
        sup = f" -> {b['superseded_by']}" if b.get("superseded_by") else ""
        deps = f" deps={','.join(b['depends_on'])}" if b.get("depends_on") else ""
        return (f"{b['binding']} -> {b['input_set']} [{b['engine'].get('name')}@{b['engine'].get('version')}] "
                f"{b['run_state']}/{b['freshness']}{sup}, {b['status']}{deps}")
    return {
        "generated_from": "events/events.jsonl",
        "log_head": ev[-1]["hash"] if ev else None,
        "head_event": ev[-1]["event_id"] if ev else None,
        "default_input_set": def_set,
        "counts": {"events": len(ev), "entities": len(st["entities"]), "input_sets": len(st["input_sets"]),
                   "input_sets_active": len(active_is), "bindings": len(active_bs), "bindings_retired": len(retired_bs),
                   "views": len(st["views"]), "issues": len(oi), "issues_open": len(oi), "issues_resolved": len(ri)},
        "status_counts": _status_counts(st),
        "entities": [f"{k} ({v['kind']} v{v['version']}, {v['status']})" for k, v in sorted(st["entities"].items())],
        "input_sets": active_is,
        "historical_input_sets_count": hist_is_n,
        "bindings": [_fmt_b(b) for b in active_bs],
        "retired_bindings_count": len(retired_bs),
        "views": [f"{k} renderer={v['renderer']} input_set={v['input_set']}" for k, v in sorted(st["views"].items())],
        "issues": [{"id": i["id"], "severity": i["severity"], "affects": i["affects"],
                    "summary": i["summary"], "status": i["status"]} for i in oi],
        "resolved_issues_count": len(ri),
    }


def check_role(role, op):
    if role not in PERMISSIONS:
        raise SotError(f"unknown role '{role}'. Known roles: {', '.join(ROLES[:-1])}")
    if op not in PERMISSIONS[role]:
        raise SotError(f"role '{role}' is not permitted to '{op}'")


# ---------------------------------------------------------------- projections
def _p(prov):
    return f"{prov['role']}/{prov['actor']} @ {prov['timestamp']}"


def render(st, view_id, set_id=None, fmt=None):
    vs = st["views"].get(view_id)
    if vs:
        renderer = vs["renderer"]
        set_id = set_id or vs["input_set"]
        fmt = fmt or vs.get("format", "markdown")
    elif view_id in RENDERERS:
        renderer, fmt = view_id, fmt or "markdown"
    else:
        raise SotError(f"unknown view '{view_id}'. Defined: {', '.join(sorted(st['views'])) or '(none)'}; "
                       f"builtin renderers: {', '.join(RENDERERS)}")
    if set_id == "default":
        set_id = default_input_set(st)
    if not set_id:
        raise SotError("a named input set is required (--input-set)")
    snap = resolve(st, set_id)
    if fmt == "json":
        return json.dumps({"view": view_id, "renderer": renderer, "input_set": set_id,
                           "input_set_hash": snap["input_set_hash"], "snapshot": snap,
                           "bindings": [binding_state(st, b) for b in st["bindings"].values()
                                        if b["input_set"] == set_id]}, indent=2, ensure_ascii=False)
    head = [f"<!-- live projection: {view_id} | renderer={renderer} | input_set={set_id} | "
            f"input_set_hash={short(snap['input_set_hash'])} | derived, not a primary record -->", ""]
    return "\n".join(head + globals()["render_" + renderer](st, snap, vs)) + "\n"


def _fmt_val(v):
    return v if isinstance(v, str) else canonical(v)


def _assembly_lines(e):
    d = e["data"]
    L = [f"### {e['id']} — {e.get('title') or ''}",
         f"version {e['version']} · status **{e['status']}** · {_p(e['provenance'])}", ""]
    if d.get("layers_outside_to_inside"):
        L += ["| # | Function (outside → inside) | Material | Thickness | Property |", "|---|---|---|---|---|"]
        for i, ly in enumerate(d["layers_outside_to_inside"], 1):
            L.append(f"| {i} | {ly.get('function', '')} | {ly.get('material', '')} | {ly.get('thickness', '')} | {ly.get('property', '')} |")
        L.append("")
    for k in ("nominal_r_value", "framing", "climate_zone", "control_layers", "assumptions", "open_questions"):
        if k in d:
            v = d[k]
            if isinstance(v, list):
                L.append(f"- **{k}**:")
                L += [f"  - {_fmt_val(x)}" for x in v]
            elif isinstance(v, dict):
                L.append(f"- **{k}**:")
                L += [f"  - {kk}: {_fmt_val(vv)}" for kk, vv in v.items()]
            else:
                L.append(f"- **{k}**: {v}")
    if e.get("scenario_overrides"):
        L.append(f"- scenario overrides from `{e.get('scenario_override_set')}`: {canonical(e['scenario_overrides'])}")
    L.append(f"- rationale: {e['provenance']['rationale']}")
    return L


def _req_lines(r):
    L = [f"### {r['requirement']} — {r.get('title') or ''}", f"applies to: {', '.join(r['applies_to']) or '—'}",
         f"layer order (low → high precedence): {' → '.join(LAYERS)}", ""]
    for pname, p in r["parameters"].items():
        eff = p["effective"]
        L.append(f"**{pname}** — {p.get('description') or ''} (direction={p['direction']})")
        if eff:
            L.append(f"- effective: **{eff.get('display') or _fmt_val(eff['value'])}** ← won by `{eff['winning_layer']}` ({eff.get('status')})")
        if p["code_floor"]:
            cf = p["code_floor"]
            L.append(f"- mandatory code floor: {cf.get('display') or _fmt_val(cf['value'])} (`{cf['layer']}`)")
        for t in p["trace"]:
            L.append(f"  - `{t['layer']}` [{t['intent']}, {t['status']}] {t.get('display') or _fmt_val(t['value'])} — {t['outcome']}"
                     + (f" — source: {t['source']}" if t.get("source") else ""))
        L.append("")
    if r["conflicts"]:
        L.append("Conflicts / open override questions:")
        L += [f"- {c['parameter']}: {c['reason']}" for c in r["conflicts"]]
        L.append("")
    return L


def render_wall_assembly_spec(st, snap, vs):
    L = [f"# Wall assembly spec — {snap['input_set']}", ""]
    sel = (vs or {}).get("select") or [k for k, v in snap["entities"].items() if v["kind"] == "assembly"]
    for sid in sel:
        e = snap["entities"].get(sid)
        if not e:
            L.append(f"- {sid}: not in input set")
        elif e["kind"] == "assembly":
            L += _assembly_lines(e) + [""]
    reqs = [s for s in sel if s in snap["requirements"]] or list(snap["requirements"])
    if reqs:
        L += ["## Governing requirements (layered, resolved)", ""]
        for s in reqs:
            L += _req_lines(snap["requirements"][s])
    return L


def render_requirements(st, snap, vs):
    L = [f"# Layered requirements — {snap['input_set']}", ""]
    for r in snap["requirements"].values():
        L += _req_lines(r)
    if not snap["requirements"]:
        L.append("_No requirements in this input set._")
    return L


def _project_summary_parts(pd):
    """Domain-agnostic summary lines for a project entity's data dict."""
    if not isinstance(pd, dict):
        return []
    parts = []
    if any(k in pd for k in ("building_type", "conditioned_area_sqft", "stories")):
        seg = []
        if pd.get("building_type"):
            seg.append(str(pd["building_type"]))
        if pd.get("conditioned_area_sqft") is not None:
            seg.append(f"~{pd['conditioned_area_sqft']} sq ft")
        if pd.get("stories") is not None:
            seg.append(f"{pd['stories']}-story")
        if seg:
            parts.append(", ".join(seg))
    elif any(k in pd for k in ("domain", "system_type", "summary")):
        for k in ("domain", "system_type", "summary"):
            if pd.get(k):
                parts.append(str(pd[k]))
    if pd.get("location"):
        parts.append(str(pd["location"]))
    if pd.get("climate_zone"):
        parts.append(f"CZ {pd['climate_zone']}")
    if not parts:
        for k, v in sorted(pd.items()):
            if isinstance(v, (str, int, float, bool)) and len(parts) < 4:
                parts.append(f"{k}={v}")
    return parts


def render_agent_brief(st, snap, vs):
    proj = snap["entities"].get(st["project"] or "", {})
    pd = proj.get("data", {})
    L = [f"# Agent brief — {snap['input_set']}", ""]
    if proj:
        L.append(f"**Project**: {proj.get('title')} ({proj['status']})")
        for part in _project_summary_parts(pd):
            L.append(f"- {part}")
        L.append("")
    L.append(f"## Entities in {snap['input_set']} ({len(snap['entities'])})")
    for k, e in sorted(snap["entities"].items()):
        L.append(f"- `{k}` — {e['kind']} v{e['version']} — {e['status']} — {e.get('title') or ''}")
    L.append("")
    asms = [e for e in snap["entities"].values() if e["kind"] == "assembly"]
    if asms:
        L += ["## Assemblies", ""]
        for e in asms:
            L += _assembly_lines(e) + [""]
    if snap["requirements"]:
        L += ["## Effective requirements (layered)", ""]
        for r in snap["requirements"].values():
            L += _req_lines(r)
    bs = [b for b in st["bindings"].values() if b["input_set"] == snap["input_set"] and not b.get("retired")]
    L.append("## Calculation bindings")
    for b in bs:
        s = binding_state(st, b)
        deps_s = f", deps={','.join(s['depends_on'])}" if s.get("depends_on") else ""
        stale_u = f", stale_upstream={','.join(s['stale_upstream'])}" if s.get("stale_upstream") else ""
        L.append(f"- `{b['id']}` {b['engine'].get('name')}@{b['engine'].get('version')} — run_state={b['run_state']}, "
                 f"freshness={s['freshness']}, status={b['status']}, input_hash={short(b['input_hash'])}{deps_s}{stale_u}")
        if s["missing_expected_inputs"]:
            L.append(f"  - missing expected inputs: {', '.join(s['missing_expected_inputs'])}")
    if not bs:
        L.append("- none")
    oi = open_issues(st)
    ri = resolved_issues(st)
    L += ["", "## Open issues"]
    L += [f"- `{i['id']}`: {i['summary']} ({i['status']}, raised by {i['provenance']['role']})" for i in oi]
    for r in snap["requirements"].values():
        L += [f"- requirement conflict `{r['requirement']}` / {c['parameter']}: {c['reason']}" for c in r["conflicts"]]
    if not oi and not any(r["conflicts"] for r in snap["requirements"].values()):
        L.append("- none")
    if ri:
        L += ["", "## Resolved issues"]
        for i in ri:
            res = i.get("resolution") or {}
            rb = f" via {res['resolved_by']}" if res.get("resolved_by") else ""
            L.append(f"- `{i['id']}`: {i['summary']} — resolved ({res.get('event_id')}{rb}): {res.get('summary', '')}")
    return L


def render_status_board(st, snap, vs):
    L = [f"# Status board — {snap['input_set']}", "", "| id | kind | version | status | role/actor |", "|---|---|---|---|---|"]
    for k, e in sorted(snap["entities"].items()):
        L.append(f"| {k} | {e['kind']} | {e['version']} | {e['status']} | {e['provenance']['role']}/{e['provenance']['actor']} |")
    for b in st["bindings"].values():
        if b["input_set"] == snap["input_set"] and not b.get("retired"):
            L.append(f"| {b['id']} | calc_binding | – | {b['status']} ({b['run_state']}) | {b['provenance']['role']}/{b['provenance']['actor']} |")
    for v in st["views"].values():
        if v["input_set"] in (snap["input_set"], "default"):
            L.append(f"| {v['id']} | view_spec | – | {v['status']} | {v['provenance']['role']}/{v['provenance']['actor']} |")
    for i in st["issues"]:
        st_lbl = f"{i['status']} ({i.get('state', 'open')})"
        L.append(f"| {i['id']} | issue | – | {st_lbl} | {i['provenance']['role']}/{i['provenance']['actor']} |")
    return L


def render_assumptions(st, snap, vs):
    L = [f"# Preliminary items & assumptions — {snap['input_set']}", ""]
    for k, e in sorted(snap["entities"].items()):
        if e["status"] != "Preliminary":
            continue
        L.append(f"- `{k}` ({e['kind']}): {e.get('title') or ''} — {_p(e['provenance'])}")
        for x in e["data"].get("assumptions", []) or []:
            L.append(f"  - assumption: {_fmt_val(x)}")
        for x in e["data"].get("open_questions", []) or []:
            L.append(f"  - open question: {_fmt_val(x)}")
        if e["kind"] == "requirement":
            for ly in e["data"].get("layers", []):
                if ly.get("status") == "Preliminary":
                    L.append(f"  - layer `{ly['layer']}` Preliminary: {ly.get('source', '')}")
    return L


def render_schedule(st, snap, vs):
    L = [f"# Schedules — {snap['input_set']}", "", "## Assembly schedule", "",
         "| id | title | version | status | nominal R |", "|---|---|---|---|---|"]
    rows = [e for e in snap["entities"].values() if e["kind"] == "assembly"]
    for e in rows:
        L.append(f"| {e['id']} | {e.get('title') or ''} | {e['version']} | {e['status']} | {e['data'].get('nominal_r_value', '')} |")
    if not rows:
        L.append("| – | none | | | |")
    L += ["", "## Opening schedule (windows/doors)", ""]
    ops = [e for e in snap["entities"].values() if e["kind"] == "opening"]
    L += [f"- {e['id']}: {e.get('title')}" for e in ops] or ["_No openings recorded yet._"]
    return L


def render_structural_schedule(st, snap, vs):
    set_id = snap["input_set"]
    sh_matches = _match_calc_bindings(st, set_id, "structural-header")
    sp_matches = _match_calc_bindings(st, set_id, "slab-pier")
    sh = sh_matches[0] if sh_matches else None
    sp = sp_matches[0] if sp_matches else None
    L = [f"# Structural framing & foundation schedule — {set_id}", ""]
    if sh:
        sh_s = binding_state(st, sh)
        L.append(f"- **Framing header calc**: `{sh['id']}` ({sh['engine'].get('name')}@{sh['engine'].get('version')}) — "
                 f"status={sh['status']}, freshness={sh_s['freshness']}, input_hash={short(sh['input_hash'])}")
    else:
        L.append("- **Framing header calc**: _none bound on this input set_")
    if sp:
        sp_s = binding_state(st, sp)
        deps = f", deps={','.join(sp_s['depends_on'])}" if sp_s.get("depends_on") else ""
        L.append(f"- **Foundation pier/grade-beam calc**: `{sp['id']}` ({sp['engine'].get('name')}@{sp['engine'].get('version')}) — "
                 f"status={sp['status']}, freshness={sp_s['freshness']}, input_hash={short(sp['input_hash'])}{deps}")
    else:
        L.append("- **Foundation pier/grade-beam calc**: _none bound on this input set_")
    L.append("")

    L += ["## 1. Framing header & carry-beam schedule", ""]
    if sh and (sh.get("result") or {}).get("members"):
        res = sh["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; roof D={basis.get('roof_dead_psf')} psf, Lr={basis.get('roof_live_psf')} psf, Cd={basis.get('cd')}._")
        L += ["", "| member | location | span (ft) | total load (plf) | recommended section | max DCR | end reaction (lb) | min bearing (in) / jacks | status |",
              "|---|---|---:|---:|---|---:|---:|---|---|"]
        for m in res["members"]:
            ok = "PASS" if m.get("passes") else "FAIL"
            L.append(f"| `{m['id']}` | {m.get('location', '')} | {m.get('clear_span_ft')} | {m.get('w_total_plf')} | "
                     f"{m.get('recommended_section', '')} | {m.get('max_dcr')} | {m.get('end_reaction_lb')} | "
                     f"{m.get('min_bearing_in')} in / {m.get('min_jack_studs_per_end')} jack(s) | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('member_count', len(res['members']))} members, "
              f"max end reaction = **{sm.get('max_end_reaction_lb')} lb**, all pass = {sm.get('all_members_pass', all(m.get('passes') for m in res['members']))}."]
    else:
        L.append("_No framing header results available._")
    L.append("")

    L += ["## 2. Foundation pier pad & PT grade-beam schedule", ""]
    if sp and (sp.get("result") or {}).get("supports"):
        res = sp["result"]
        basis = res.get("basis", {})
        L.append(f"_Basis: {basis.get('code', '')}; f'c={basis.get('fc_psi')} psi, q_allow={basis.get('q_allow_psf')} psf._")
        L += ["", "| member | support type | R_svc / P_u (lb) | pad / beam (in) | soil bearing | concrete bearing DCR | punching shear DCR (φVc) | gov DCR | status |",
              "|---|---|---:|---|---|---:|---|---:|---|"]
        for sup in res["supports"]:
            ok = "PASS" if sup.get("passes") else "FAIL"
            cb = sup.get("concrete_bearing_aci_22_8") or {}
            sb = sup.get("soil_bearing") or {}
            gb = sup.get("grade_beam_bearing") or {}
            ps = sup.get("punching_shear_aci_22_6") or {}
            if sup.get("pad_geometry_in"):
                geom_s = "×".join(str(x) for x in sup["pad_geometry_in"]) + " pad"
            elif gb.get("beam_section_in"):
                geom_s = "×".join(str(x) for x in gb["beam_section_in"]) + " PT beam"
            else:
                geom_s = "–"
            if sb:
                soil_s = f"{sb.get('q_actual_psf')} psf (DCR {sb.get('dcr')})"
            elif gb:
                soil_s = f"req dist {gb.get('required_distribution_length_ft')} ft @ {gb.get('net_soil_capacity_plf')} plf"
            else:
                soil_s = "–"
            punch_s = f"{ps.get('dcr_gross')} ({int(ps.get('phi_vc_lb', 0)):,} lb)" if ps else "n/a (grade beam)"
            L.append(f"| `{sup['member_id']}` | {sup.get('support_type', '')} | {sup.get('r_service_lb')} / {sup.get('pu_factored_lb')} | "
                     f"{geom_s} | {soil_s} | {cb.get('dcr', '–')} | {punch_s} | {sup.get('governing_dcr')} | {ok} |")
        sm = res.get("summary", {})
        L += ["", f"**Summary**: {sm.get('supports_checked', len(res['supports']))} supports checked, "
              f"max governing DCR = **{sm.get('max_governing_dcr')}**, all pass = {sm.get('all_supports_pass')}."]
        if sm.get("unthickened_4in_slab_punching_dcr") is not None:
            L.append(f"- _Control check_: unthickened 4.0 in slab punching shear DCR = **{sm['unthickened_4in_slab_punching_dcr']}** — confirms {sm.get('interior_pier_pad_in')} in thickened interior pier pad is required.")
    else:
        L.append("_No foundation pier/grade-beam results available._")

    slab = snap["entities"].get("assembly.slab.cz2a")
    if slab:
        L += ["", "## 3. Foundation assembly notes & provenance",
              f"- `assembly.slab.cz2a` v{slab['version']} ({slab['status']}) — {_p(slab['provenance'])}"]
        for x in (slab.get("data", {}).get("assumptions") or [])[:4]:
            L.append(f"  - {_fmt_val(x)}")
    return L


def render_mep_schedule(st, snap, vs):
    set_id = snap["input_set"]
    mj_m = _match_calc_bindings(st, set_id, "manual-j-lite")
    dv_m = _match_calc_bindings(st, set_id, "duct-vent")
    nc_m = _match_calc_bindings(st, set_id, "nec-220-load")
    pl_m = _match_calc_bindings(st, set_id, "plumbing-dhw")
    mj = mj_m[0] if mj_m else None
    dv = dv_m[0] if dv_m else None
    nc = nc_m[0] if nc_m else None
    pl = pl_m[0] if pl_m else None
    L = [f"# MEP & ventilation schedule — {set_id}", ""]
    for label, b in (("HVAC load (Manual J-lite)", mj), ("Duct & ERV (Manual D / 62.2)", dv),
                     ("Electrical service (NEC 220)", nc), ("Plumbing & DHW (IPC WSFU / HPWH)", pl)):
        if b:
            bs = binding_state(st, b)
            deps = f", deps={','.join(bs['depends_on'])}" if bs.get("depends_on") else ""
            L.append(f"- **{label}**: `{b['id']}` ({b['engine'].get('name')}@{b['engine'].get('version')}) — "
                     f"status={b['status']}, freshness={bs['freshness']}, input_hash={short(b['input_hash'])}{deps}")
        else:
            L.append(f"- **{label}**: _none bound on this input set_")
    L.append("")

    hvac = snap["entities"].get("system.hvac", {}).get("data", {})
    elec = snap["entities"].get("system.electrical", {}).get("data", {})

    L += ["## 1. HVAC load & equipment sizing (Manual J-lite)", ""]
    if mj and (mj.get("result") or {}).get("summary"):
        sm = mj["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Cooling sensible / latent / total | {sm.get('cooling_sensible_btuh')} / {sm.get('cooling_latent_btuh')} / **{sm.get('cooling_total_btuh')} BTU/h** (SHR {sm.get('sensible_heat_ratio')}) |",
              f"| Heating design load | **{sm.get('heating_total_btuh')} BTU/h** |",
              f"| Exact / nominal tonnage | {sm.get('cooling_exact_tons')} / **{sm.get('recommended_nominal_tons')} tons** ({sm.get('cooling_sqft_per_ton')} sq ft/ton) |",
              f"| Design supply airflow | **{sm.get('design_supply_cfm')} CFM** |"]
        if hvac:
            dehum = hvac.get("dehumidifier", {})
            L += ["", f"- Equipment: {hvac.get('primary_system', '—')}; backup heat={hvac.get('backup_heat_kw', '—')} kW; filtration={hvac.get('filtration', '—')}",
                  f"- Dehumidifier: {dehum.get('type', '—')} ({dehum.get('nominal_capacity_pints_day', '—')} pints/day)"]
    else:
        L.append("_No Manual J-lite results available._")
    L.append("")

    L += ["## 2. Duct sizing, static pressure & ASHRAE 62.2 ERV balance", ""]
    if dv and (dv.get("result") or {}).get("summary"):
        sm = dv["result"]["summary"]
        erv_ok = "PASS" if sm.get("erv_meets_62_2") else "FAIL"
        duct_ok = "PASS" if sm.get("duct_sizing_passes") else "FAIL"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total external static pressure (TESP) | {sm.get('actual_tesp_in_wg')} in. w.g. (DCR {sm.get('tesp_dcr')}) | {sm.get('rated_tesp_in_wg')} in. w.g. | {duct_ok} |",
              f"| Supply trunks (west / east) | {sm.get('west_supply_trunk')} / {sm.get('east_supply_trunk')} in | < 700 fpm | {duct_ok} |",
              f"| Central return trunk | {sm.get('central_return_trunk')} in | < 600 fpm | {duct_ok} |",
              f"| ASHRAE 62.2 ERV continuous airflow | **{sm.get('specified_erv_cfm')} CFM** (margin {sm.get('erv_margin_cfm'):+.1f} CFM) | {sm.get('ashrae_62_2_q_fan_required_cfm')} CFM (Qtot={sm.get('ashrae_62_2_q_tot_cfm')}, Qinf={sm.get('ashrae_62_2_q_inf_credit_cfm')}) | **{erv_ok}** |"]
    else:
        L.append("_No duct/ventilation results available._")
    L.append("")

    L += ["## 3. Electrical service sizing (NEC 220.82 optional)", ""]
    if nc and (nc.get("result") or {}).get("summary"):
        sm = nc["result"]["summary"]
        L += ["| metric | value |", "|---|---:|",
              f"| Total calculated load | **{sm.get('total_calculated_va')} VA** |",
              f"| Required service amps @ 240V | **{sm.get('required_amps_at_240v')} A** (governing HVAC: {sm.get('hvac_governing_mode')}) |",
              f"| Fits 200A without load mgmt | {sm.get('fits_200a_without_load_mgmt')} |",
              f"| Recommended service panel | **{sm.get('recommended_service_panel')}** |"]
        if elec:
            cands = "/".join(f"{a}A" for a in (elec.get("candidate_service_amps") or [])) or "—"
            L += ["", f"- Basis: {elec.get('voltage_v', '—')}V {elec.get('phase', '—')}-phase, candidate panels={cands}; EVSE={elec.get('ev_charger_va', '—')} VA ({elec.get('ev_charger_note', '—')})"]
    else:
        L.append("_No NEC 220 electrical results available._")
    L.append("")

    plumb = snap["entities"].get("system.plumbing", {}).get("data", {})
    L += ["## 4. Plumbing, IPC WSFU & HPWH hot-water sizing (2021 IPC / IECC R403.5)", ""]
    if pl and (pl.get("result") or {}).get("summary"):
        sm = pl["result"]["summary"]
        hyd_ok = "PASS" if sm.get("hydraulics_pass") else "FAIL"
        fhr_ok = "PASS" if sm.get("hpwh_fhr_passes") else "FAIL"
        elec_ok = "PASS" if sm.get("electrical_va_consistent") else "MISMATCH"
        L += ["| check | design | limit / req | status |", "|---|---:|---:|---|",
              f"| Total WSFU / peak demand | **{sm.get('total_wsfu')} WSFU** -> **{sm.get('peak_demand_gpm')} GPM** | 2021 IPC Table E103.3 | — |",
              f"| Main supply velocity ({sm.get('main_pipe_spec')}) | {sm.get('main_velocity_fps')} fps | <= {sm.get('max_cold_velocity_fps')} fps | {hyd_ok} |",
              f"| Residual pressure @ critical fixture | **{sm.get('residual_pressure_psi')} psi** (static {sm.get('static_pressure_psi')} psi) | >= {sm.get('min_residual_pressure_psi')} psi | {hyd_ok} |",
              f"| HPWH First-Hour Rating (FHR) | **{sm.get('hpwh_fhr_gph')} GPH** (margin {sm.get('fhr_margin_gph'):+.1f} GPH) | {sm.get('peak_hour_dhw_gph')} GPH peak | **{fhr_ok}** |",
              f"| Demand recirc wait / standby loss | {sm.get('recirc_wait_sec')} s ({sm.get('recirc_loop_loss_kwh_yr')} kWh/yr) | IECC R403.5 (R-{sm.get('pipe_insulation_r')}) | PASS |",
              f"| Annual DHW energy / CZ 2A cooling credit | **{sm.get('annual_dhw_kwh')} kWh/yr** (-{sm.get('annual_cooling_credit_kwh')} kWh/yr HVAC) | UEF {sm.get('hpwh_uef')} | — |",
              f"| Electrical VA sync (system.electrical) | {sm.get('hpwh_nameplate_va')} VA | {sm.get('electrical_panel_hpwh_va')} VA | {elec_ok} |"]
        if plumb:
            hp = plumb.get("water_heater", {})
            L += ["", f"- Water heater: {hp.get('type', '—')} ({hp.get('tank_gal', '—')} gal, UEF {hp.get('uef', '—')}, {hp.get('location', '—')}); piping={plumb.get('piping_material', '—')}"]
    else:
        L.append("_No plumbing/DHW results available._")
    return L


def render_staleness(st, snap, vs):
    L = ["# Calculation staleness", "",
         "| binding | input set | engine | run_state | freshness | status | missing inputs |",
         "|---|---|---|---|---|---|---|"]
    for b in st["bindings"].values():
        s = binding_state(st, b)
        L.append(f"| {b['id']} | {b['input_set']} | {b['engine'].get('name')}@{b['engine'].get('version')} | {b['run_state']} | "
                 f"{s['freshness']} | {b['status']} | {len(s['missing_expected_inputs'])} |")
    if not st["bindings"]:
        L.append("| – | | | | | | |")
    return L


def write_projection(name, set_id, text, fmt):
    ext = "json" if fmt == "json" else "md"
    fn = f"{name.replace('view.', '')}.{set_id}.{ext}"
    path = os.path.join(ROOT, "projections", fn)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return fn


# ---------------------------------------------------------------- validation
def validate(st):
    errors, warnings = list(st["errors"]), []
    schemas_dir = os.path.join(ROOT, "schemas")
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
                    elif set(schema_renderers) != set(RENDERERS):
                        missing = sorted(set(RENDERERS) - set(schema_renderers))
                        extra = sorted(set(schema_renderers) - set(RENDERERS))
                        errors.append(
                            f"schemas/view-spec.schema.json: renderer enum drift vs sot.RENDERERS "
                            f"(missing={missing}, extra={extra})"
                        )
            except (OSError, json.JSONDecodeError) as ex:
                errors.append(f"schemas/{fname}: invalid JSON: {ex}")
    prev, seen = None, set()
    for i, ev in enumerate(st["events"], 1):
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
    for eid, e in st["entities"].items():
        if e["kind"] not in ENTITY_KINDS:
            errors.append(f"{eid}: unknown kind {e['kind']}")
        for r in e.get("refs") or []:
            if r not in st["entities"]:
                errors.append(f"{eid}: ref {r} does not exist")
        if e["kind"] == "requirement":
            present = []
            for ly in e["data"].get("layers", []):
                if ly.get("layer") not in LAYERS:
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
        if v["renderer"] not in RENDERERS:
            errors.append(f"{vid}: unknown renderer {v['renderer']}")
        if v["input_set"] == "default":
            if not default_is or default_is not in st["input_sets"]:
                errors.append(f"{vid}: input_set 'default' points to unknown manifest.default_input_set {default_is!r}")
        elif v["input_set"] not in st["input_sets"]:
            errors.append(f"{vid}: bound to unknown input set {v['input_set']}")
        for s in v.get("select", []):
            if s not in st["entities"]:
                errors.append(f"{vid}: selects unknown entity {s}")
    return errors, warnings


# ---------------------------------------------------------------- commands
def compute_delta(st, since_id):
    events = st["events"]
    if not any(e["event_id"] == since_id for e in events):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    since_seq = _eseq(since_id)
    new_events = [e for e in events if _eseq(e["event_id"]) > since_seq]

    changed_entities = []
    seen_ent = set()
    new_input_sets = []
    updated_bindings = []
    seen_bind = set()
    retired_bindings = []
    updated_views = []
    opened_issues = []
    resolved_issues_list = []

    for ev in new_events:
        t, sid = ev.get("type"), ev.get("subject")
        if t in ("project.defined", "entity.created", "entity.revised", "requirement.defined", "decision.recorded"):
            if sid not in seen_ent and sid in st["entities"]:
                seen_ent.add(sid)
                e = st["entities"][sid]
                changed_entities.append({"id": sid, "version": e["version"], "status": e["status"]})
        elif t == "status.changed":
            if sid in st["entities"] and sid not in seen_ent:
                seen_ent.add(sid)
                e = st["entities"][sid]
                changed_entities.append({"id": sid, "version": e["version"], "status": e["status"]})
            elif sid in st["bindings"] and sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "input_set.defined":
            if sid not in new_input_sets:
                new_input_sets.append(sid)
        elif t in ("calc.bound", "calc.run_recorded"):
            if sid not in seen_bind:
                seen_bind.add(sid)
                updated_bindings.append(sid)
        elif t == "calc.retired":
            if sid not in retired_bindings:
                retired_bindings.append(sid)
        elif t in ("view.defined", "view.updated"):
            if sid not in updated_views:
                updated_views.append(sid)
        elif t == "issue.raised":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid and i["event_id"] == ev["event_id"]), None)
            if iss:
                opened_issues.append({"id": iss["id"], "severity": iss["severity"],
                                      "affects": iss["affects"], "summary": iss["summary"]})
        elif t == "issue.resolved":
            iss = next((i for i in reversed(st["issues"]) if i["id"] == sid), None)
            res = iss["resolution"] if iss and iss.get("resolution") else {}
            resolved_issues_list.append({"id": sid, "resolved_by": res.get("resolved_by"),
                                         "summary": res.get("summary", ev.get("rationale", ""))})

    active_updated = [b for b in updated_bindings if b not in retired_bindings]
    stale_bindings = []
    for bid, b in sorted(st["bindings"].items()):
        if b.get("retired"):
            continue
        try:
            bs = binding_state(st, b)
            if bs["freshness"] == "stale":
                stale_bindings.append(bid)
        except SotError:
            stale_bindings.append(bid)

    return {
        "from_event": since_id,
        "head_event": events[-1]["event_id"] if events else None,
        "new_events_count": len(new_events),
        "changed_entities": changed_entities,
        "new_input_sets": new_input_sets,
        "updated_bindings": active_updated,
        "retired_bindings": retired_bindings,
        "updated_views": updated_views,
        "opened_issues": opened_issues,
        "resolved_issues": resolved_issues_list,
        "stale_bindings": stale_bindings,
    }


def _print_delta_text(delta, role=None):
    print(f"== delta {delta['from_event']} -> {delta['head_event']} ({delta['new_events_count']} new events) ==")
    if role:
        print(f"role: {role}")
    if delta["changed_entities"]:
        print("changed_entities: " + ", ".join(f"{e['id']}@v{e['version']}({e['status']})" for e in delta["changed_entities"]))
    if delta["new_input_sets"]:
        print("new_input_sets: " + ", ".join(delta["new_input_sets"]))
    if delta["updated_bindings"]:
        print("updated_bindings: " + ", ".join(delta["updated_bindings"]))
    if delta["retired_bindings"]:
        print(f"retired_bindings ({len(delta['retired_bindings'])}): " + ", ".join(delta["retired_bindings"]))
    if delta["updated_views"]:
        print("updated_views: " + ", ".join(delta["updated_views"]))
    if delta["opened_issues"]:
        for i in delta["opened_issues"]:
            print(f"opened_issue: {i['id']} [{i['severity']}] affects={','.join(i['affects'])} — {i['summary']}")
    if delta["resolved_issues"]:
        for i in delta["resolved_issues"]:
            print(f"resolved_issue: {i['id']} — {i['summary']}")
    print("stale_bindings: " + (", ".join(delta["stale_bindings"]) or "(none)"))


def cmd_delta(a):
    st = replay(load_events())
    delta = compute_delta(st, a.since)
    if getattr(a, "role", None):
        check_role(a.role, "discover")
    print(json.dumps(delta, indent=2, ensure_ascii=False))
    return 0


def cmd_discover(a):
    st = replay(load_events())
    m = manifest()
    if getattr(a, "since", None):
        if a.role and a.role not in PERMISSIONS:
            raise SotError(f"unknown role '{a.role}'")
        delta = compute_delta(st, a.since)
        if a.json:
            print(json.dumps(delta, indent=2, ensure_ascii=False))
        else:
            _print_delta_text(delta, role=a.role)
        return 0
    index = materialize(st)
    if a.json:
        print(json.dumps({"manifest": m, "index": index}, indent=2, ensure_ascii=False))
        return 0
    p = st["entities"].get(st["project"] or "", {})
    pd = p.get("data", {})
    print(f"== {m['name']} v{m['version']} — agent orientation ==")
    if p:
        parts = _project_summary_parts(pd)
        suffix = (" | " + " | ".join(parts)) if parts else ""
        print(f"project: {p.get('title')}{suffix}")
    print(f"primary record: events/events.jsonl ({index['counts']['events']} events, head {index['head_event']}/{short(index['log_head'])}); "
          "entities/, input-sets/, bindings/, views/, projections/ are materialized or rendered from it")
    c = index["counts"]
    print(f"counts: entities={c['entities']} input_sets={c['input_sets']} bindings={c['bindings']} "
          f"views={c['views']} issues={c['issues']}")
    print("status vocabulary: " + " | ".join(STATUSES) + "   counts: "
          + ", ".join(f"{k}={v}" for k, v in index["status_counts"].items()))
    schemas_dir = os.path.join(ROOT, "schemas")
    if os.path.isdir(schemas_dir):
        print("schemas: " + ", ".join(sorted(os.listdir(schemas_dir))))
    def_set = default_input_set(st)
    show_all = bool(getattr(a, "all", False))
    print(f"default_input_set: {def_set}")
    for label in ("entities", "input_sets", "bindings", "views", "issues"):
        if label == "input_sets":
            if show_all:
                rows = [f"{k} ({v['kind']}, {v['status']})" for k, v in sorted(st["input_sets"].items())]
                print("input_sets:")
            else:
                rows = index["input_sets"]
                hidden = index.get("historical_input_sets_count", 0)
                print(f"input_sets (active; {hidden} historical omitted, pass --all):")
            for x in rows:
                tag = " [default]" if x.split(" ", 1)[0] == def_set else ""
                print("  - " + x + tag)
            continue
        if label == "bindings" and not show_all and def_set:
            shown = [x for x in index["bindings"] if f" -> {def_set} " in x]
            other = {}
            for x in index["bindings"]:
                if f" -> {def_set} " not in x:
                    sname = x.split(" -> ", 1)[1].split(" ", 1)[0]
                    other[sname] = other.get(sname, 0) + 1
            ret_n = index.get("retired_bindings_count", 0)
            print(f"bindings ({def_set}):")
            for x in shown:
                print("  - " + x)
            if not shown:
                print("  - (none)")
            if other or ret_n:
                parts = [f"{k} ({v})" for k, v in sorted(other.items())]
                if ret_n:
                    parts.append(f"retired ({ret_n})")
                print(f"  [other sets: {', '.join(parts)}; pass --all to list]")
            continue
        if label == "issues":
            print("issues:")
            rows = [f"{i['id']} [{i['severity']}] affects={','.join(i['affects'])}: {i['summary']} ({i['status']})"
                    for i in index["issues"]]
            if show_all:
                for i in resolved_issues(st):
                    rows.append(f"{i['id']} [{i['severity']}] -> resolved ({i['resolution']['event_id']}): {i['summary']}")
            for x in rows:
                print("  - " + x)
            if not rows:
                print(f"  - (none; {index.get('resolved_issues_count', 0)} resolved)")
            continue
        print(f"{label}:")
        rows = list(index[label])
        if label == "bindings" and show_all:
            retired_ids = sorted(bid for bid, b in st["bindings"].items() if b.get("retired"))
            rows += [f"{rid} [retired]" for rid in retired_ids]
        for x in rows:
            print("  - " + x)
        if not rows:
            print("  - (none)")
    prelim = sorted(k for k, e in st["entities"].items() if e["status"] == "Preliminary")
    print(f"open Preliminary entities ({len(prelim)}): {', '.join(prelim) or '(none)'}")
    print("agent contract (5 ops):")
    for op in m["agent_contract"]:
        print(f"  - {op['op']}: {op['usage']}")
    print("permissions by role:")
    manifest_roles = [r for r in (m.get("roles") or ROLES[:-1]) if r in PERMISSIONS]
    for role in manifest_roles:
        ops = [o for o in OPS5 + ["verify"] if o in PERMISSIONS[role]]
        print(f"  - {role}: {', '.join(ops)}")
    if a.role:
        if a.role not in PERMISSIONS:
            raise SotError(f"unknown role '{a.role}'")
        print(f"you are acting as '{a.role}'; permitted: " + ", ".join(o for o in OPS5 + ["verify"] if o in PERMISSIONS[a.role]))
    reads = [f for f in ("ARCHITECTURE.md", "views/index.json") if os.path.exists(os.path.join(ROOT, f))]
    reads_str = ", ".join(reads) if reads else "(none)"
    print(f"next reads: {reads_str}; then: python3 sot.py read --input-set <set> --role <role> --purpose <why>")
    return 0


def cmd_read(a):
    check_role(a.role, "read")
    if not (a.purpose or "").strip():
        raise SotError("read requires --purpose")
    st = replay(load_events())
    target = a.target
    set_id = a.input_set or default_input_set(st)
    snap = resolve(st, set_id)
    receipt = {"op": "read", "role": a.role, "purpose": a.purpose, "input_set": set_id,
               "input_set_hash": snap["input_set_hash"],
               "log_head": st["events"][-1]["hash"] if st["events"] else None,
               "permitted_ops": [o for o in OPS5 + ["verify"] if o in PERMISSIONS[a.role]]}
    if target is None or target in ("state", set_id):
        body = {"entities": snap["entities"], "requirements_resolved": snap["requirements"],
                "bindings": [dict(b, state=binding_state(st, b)) for b in st["bindings"].values()
                             if b["input_set"] == set_id],
                "views": [v for v in st["views"].values() if v["input_set"] == set_id],
                "issues": st["issues"]}
    elif target in snap["entities"]:
        body = snap["entities"][target]
        if target in snap["requirements"]:
            body = dict(body, resolved=snap["requirements"][target])
    elif target in st["entities"]:
        raise SotError(f"{target} exists but is not a member of input set {set_id}")
    elif target in st["bindings"]:
        body = dict(st["bindings"][target], state=binding_state(st, st["bindings"][target]))
    elif target in st["views"]:
        body = st["views"][target]
    elif target in st["input_sets"]:
        body = {k: v for k, v in st["input_sets"][target].items() if not k.startswith("_")}
    else:
        ev = [e for e in st["events"] if e["event_id"] == target]
        if not ev:
            raise SotError(f"unknown target '{target}'")
        body = ev[0]
    print(json.dumps({"read_receipt": receipt, "result": body}, indent=2, ensure_ascii=False))
    return 0


def _evidence(items):
    out = []
    for it in items or []:
        kind, _, ref = it.partition(":")
        if not ref:
            kind, ref = "statement", it
        out.append({"kind": kind, "ref": ref})
    return out


def _parents_ok(parents):
    ids = {e["event_id"] for e in load_events()}
    for p in parents:
        if p not in ids:
            raise SotError(f"parent {p} not found in log")


def cmd_propose(a):
    check_role(a.role, "propose")
    if a.status not in STATUSES:
        raise SotError(f"status must be one of {STATUSES}")
    if a.status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    st = replay(load_events())
    payload = json.loads(a.payload) if a.payload else {}
    if not isinstance(payload, dict):
        raise SotError("--payload must be a JSON object")
    if a.type == "status.changed":
        if _find_any(st, a.subject) is None:
            raise SotError(f"unknown subject {a.subject}")
        payload = {"status": a.status}
    elif a.type == "entity.revised":
        if a.subject not in st["entities"]:
            raise SotError(f"cannot revise unknown entity {a.subject}")
        payload = {"data": payload.get("data", payload)}
    elif a.type in ("entity.created", "requirement.defined", "decision.recorded", "project.defined"):
        if a.subject in st["entities"]:
            raise SotError(f"{a.subject} already exists; use --type entity.revised")
        payload.setdefault("kind", a.kind or {"requirement.defined": "requirement", "project.defined": "project"}.get(a.type, "decision"))
    elif a.type == "issue.raised":
        payload.setdefault("summary", a.rationale)
    elif a.type == "issue.resolved":
        if not any(i["id"] == a.subject for i in st["issues"]):
            raise SotError(f"cannot resolve unknown issue {a.subject}")
        payload.setdefault("summary", a.rationale)
    elif a.type == "calc.retired":
        if a.subject not in st["bindings"]:
            raise SotError(f"cannot retire unknown binding {a.subject}")
    elif a.type == "view.updated":
        if a.subject not in st["views"]:
            raise SotError(f"cannot update unknown view {a.subject}")
    elif a.type == "input_set.defined":
        if a.subject in st["input_sets"]:
            raise SotError(f"input set {a.subject} already exists (input sets are immutable)")
        payload.setdefault("kind", "baseline")
        payload.setdefault("title", a.subject)
        payload.setdefault("members", "*")
        payload.setdefault("overrides", {})
        if payload.get("extends") == "default":
            payload["extends"] = default_input_set(st)
    elif a.type == "input_set.promoted":
        check_role(a.role, "promote")
        if a.subject not in st["input_sets"]:
            raise SotError(f"cannot promote unknown input set {a.subject}")
        payload.setdefault("previous_default", default_input_set(st))
    if a.input_set and not (a.input_set == "default" and a.type in ("view.defined", "view.updated")) and a.input_set not in st["input_sets"]:
        raise SotError(f"unknown input set {a.input_set}")
    parents = a.parents or []
    _parents_ok(parents)
    ts = now_iso()
    actor = a.actor or f"{a.role}.agent"
    evidence = _evidence(a.evidence)
    if not evidence and a.type == "input_set.promoted":
        evidence = [{"kind": "decision", "ref": f"promote:{a.subject}"}]
    ev = {"type": a.type, "subject": a.subject, "actor": actor, "role": a.role,
          "timestamp": ts, "rationale": a.rationale, "evidence": evidence,
          "parents": parents, "input_set": a.input_set, "status": a.status, "payload": payload}
    if a.type == "input_set.defined" and getattr(a, "inherit_bindings", False):
        parent_set = payload.get("extends")
        if not parent_set:
            raise SotError("--inherit-bindings requires payload.extends to reference a parent input set")
        if parent_set not in st["input_sets"]:
            raise SotError(f"--inherit-bindings: unknown parent input set '{parent_set}'")
        check_role(a.role, "bind-calc")
        events_now = load_events()
        sealed_is = seal(ev, events_now[-1] if events_now else None)
        validate_event_schema(sealed_is)
        st_after_is = replay(events_now + [sealed_is])
        inh_evs, id_map = build_inherited_binding_events(
            st_after_is, parent_set, a.subject, sealed_is["event_id"],
            role=a.role, actor=actor, rationale=a.rationale, timestamp=ts, status="Preliminary"
        )
        sealed_batch = append_events_batch([ev] + inh_evs, dry_run=a.dry_run)
        print(json.dumps({
            "dry_run": a.dry_run,
            "appended": not a.dry_run,
            "event": sealed_batch[0],
            "inherited_bindings": [s["subject"] for s in sealed_batch[1:]],
            "inherited_map": id_map,
        }, indent=2, ensure_ascii=False))
        return 0
    sealed = append_event(ev, dry_run=a.dry_run)
    print(json.dumps({"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_bind_calc(a):
    check_role(a.role, "bind-calc")
    st = replay(load_events())
    snap = resolve(st, a.input_set)
    if a.inputs:
        selectors = json.loads(a.inputs)
    elif a.record_run and a.id in st["bindings"]:
        selectors = st["bindings"][a.id]["inputs"]
    else:
        selectors = [{"selector": "*"}]
    result = json.loads(a.result) if a.result else None
    if a.record_run:
        if a.id not in st["bindings"]:
            raise SotError(f"unknown binding {a.id}")
        if st["bindings"][a.id]["input_set"] != a.input_set:
            raise SotError(f"binding {a.id} is bound to {st['bindings'][a.id]['input_set']}, not {a.input_set}")
        etype = "calc.run_recorded"
    else:
        if a.id in st["bindings"] and not getattr(a, "rebind", False):
            raise SotError(f"binding {a.id} exists; use --record-run to add a run or --rebind to rebind to an input set")
        etype = "calc.bound"
    status = a.status or ("Calculated" if result is not None else "Preliminary")
    if status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    if a.parents:
        parents = a.parents
    elif etype == "calc.bound":
        parents = [st["input_sets"][a.input_set]["event_id"]]
        if a.id in st["bindings"]:
            prev_ev = st["bindings"][a.id]["history"][-1]
            if prev_ev not in parents:
                parents.insert(0, prev_ev)
    else:
        parents = [st["bindings"][a.id]["history"][-1]]
    _parents_ok(parents)
    ev_kind = "calc_run" if etype == "calc.run_recorded" else "calc_spec"
    ev_ref = f"{a.tool_path or a.tool}@{a.tool_version}"
    evidence = _evidence(a.evidence) if a.evidence else [{"kind": ev_kind, "ref": ev_ref}]
    payload = {"purpose": a.purpose or "", "engine": {"name": a.tool, "version": a.tool_version, "path": a.tool_path},
               "inputs": selectors, "expects": a.expects if a.expects is not None else (st["bindings"][a.id].get("expects", []) if a.record_run and a.id in st["bindings"] else []), "input_set_hash": snap["input_set_hash"],
               "input_hash": sha(select_inputs(snap, selectors, st=st, exclude_binding_id=a.id)),
               "run_state": "complete" if result is not None else "pending_run", "result": result}
    ev = {"type": etype, "subject": a.id, "actor": a.actor or f"{a.role}.agent", "role": a.role,
          "timestamp": now_iso(), "rationale": a.rationale, "evidence": evidence,
          "parents": parents, "input_set": a.input_set, "status": status, "payload": payload}
    sealed = append_event(ev, dry_run=a.dry_run)
    print(json.dumps({"dry_run": a.dry_run, "appended": not a.dry_run, "event": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_view(a):
    if a.role:
        check_role(a.role, "view")
    st = replay(load_events())
    text = render(st, a.name, a.input_set, a.format)
    set_id = a.input_set or (st["views"].get(a.name) or {}).get("input_set")
    if set_id == "default":
        set_id = default_input_set(st)
    fmt = a.format or (st["views"].get(a.name) or {}).get("format", "markdown")
    if not a.no_write:
        fn = write_projection(a.name, set_id, text, fmt)
        sys.stderr.write(f"[projection written: projections/{fn}]\n")
    print(text, end="")
    return 0


_EVT_WARN_RE = re.compile(r"^(evt-[0-9]{4,}):")


def filter_warnings_since(st, warnings, since_id):
    if not since_id:
        return list(warnings), []
    if not any(e["event_id"] == since_id for e in st["events"]):
        raise SotError(f"unknown event_id '{since_id}' for --since")
    cutoff = _eseq(since_id)
    active, legacy = [], []
    for w in warnings:
        m = _EVT_WARN_RE.match(w)
        if m and _eseq(m.group(1)) <= cutoff:
            legacy.append(w)
        else:
            active.append(w)
    return active, legacy


def cmd_validate(a):
    st = replay(load_events())
    errors, all_warnings = validate(st)
    since_id = getattr(a, "since", None)
    warnings, legacy_warnings = filter_warnings_since(st, all_warnings, since_id)
    strict = bool(getattr(a, "strict", False))
    as_json = bool(getattr(a, "json", False))
    materialized = False
    if not errors:
        materialize(st)
        materialized = True
    ok = (not errors) and (not strict or not warnings)
    if as_json:
        active_b = sum(1 for b in st["bindings"].values() if not b.get("retired"))
        retired_b = sum(1 for b in st["bindings"].values() if b.get("retired"))
        out = {
            "ok": ok,
            "strict": strict,
            "since": since_id,
            "events": len(st["events"]),
            "entities": len(st["entities"]),
            "input_sets": len(st["input_sets"]),
            "bindings_active": active_b,
            "bindings_retired": retired_b,
            "views": len(st["views"]),
            "issues_open": len(open_issues(st)),
            "issues_resolved": len(resolved_issues(st)),
            "errors": errors,
            "warnings": warnings,
            "legacy_warnings_count": len(legacy_warnings),
            "hash_chain_intact": not any("hash" in e or "prev_hash" in e for e in errors),
            "materialized": materialized,
        }
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0 if ok else 1
    for w in warnings:
        print("WARN  " + w)
    for e in errors:
        print("ERROR " + e)
    leg_note = f" ({len(legacy_warnings)} legacy <= {since_id} omitted)" if since_id else ""
    print(f"validate: {len(st['events'])} events, {len(st['entities'])} entities, {len(st['input_sets'])} input sets, "
          f"{len(st['bindings'])} bindings, {len(st['views'])} views, "
          f"{len(open_issues(st))} open / {len(resolved_issues(st))} resolved issues — "
          f"{len(errors)} errors, {len(warnings)} warnings{leg_note}")
    if materialized:
        print("hash chain: intact; materialized state regenerated")
    return 0 if ok else 1


def cmd_resolve(a):
    st = replay(load_events())
    print(json.dumps(resolve(st, a.input_set), indent=2, ensure_ascii=False))
    return 0


def cmd_check_stale(a):
    st = replay(load_events())
    filter_set = getattr(a, "input_set", None)
    if filter_set == "default":
        filter_set = default_input_set(st)
    if filter_set and filter_set not in st["input_sets"]:
        raise SotError(f"unknown input set {filter_set}")
    active_only = getattr(a, "active_only", False)
    flagged, active, retired, shown = 0, 0, 0, 0
    for b in st["bindings"].values():
        if filter_set and b["input_set"] != filter_set:
            continue
        s = binding_state(st, b)
        if s["retired"]:
            retired += 1
            if active_only:
                continue
            shown += 1
            sup = f" -> {s['superseded_by']}" if s.get("superseded_by") else ""
            print(f"RET  {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} "
                  f"retired{sup}")
            continue
        active += 1
        shown += 1
        flag = s["freshness"] != "fresh"
        flagged += flag
        deps = f" deps={','.join(s['depends_on'])}" if s.get("depends_on") else ""
        up = f" stale_upstream={','.join(s['stale_upstream'])}" if s.get("stale_upstream") else ""
        print(f"{'FLAG' if flag else 'OK  '} {b['id']} [{b['input_set']}] engine={b['engine'].get('name')}@{b['engine'].get('version')} "
              f"run_state={s['run_state']} freshness={s['freshness']} status={b['status']} "
              f"input_hash={short(s['current_input_hash'])}{deps}{up}")
        for m in s["missing_expected_inputs"]:
            print(f"       missing expected input: {m}")
    if shown == 0:
        print("no matching calculation bindings")
    ret_str = f" ({retired} retired)" if retired else ""
    scope = f" [{filter_set}]" if filter_set else ""
    print(f"check-stale{scope}: {active} active bindings{ret_str}, {flagged} flagged (stale or unrun)")
    return 0


def cmd_materialize(a):
    idx = materialize(replay(load_events()))
    print(json.dumps(idx["counts"]))
    return 0


def _diff_data(a, b, prefix=""):
    diffs = []
    if type(a) != type(b):
        return [(prefix or "(root)", a, b)]
    if isinstance(a, dict):
        for k in sorted(set(a.keys()) | set(b.keys())):
            p = f"{prefix}.{k}" if prefix else k
            if k not in a:
                diffs.append((p, None, b[k]))
            elif k not in b:
                diffs.append((p, a[k], None))
            elif a[k] != b[k]:
                diffs.extend(_diff_data(a[k], b[k], p))
    elif isinstance(a, list):
        if a != b:
            diffs.append((prefix, a, b))
    elif a != b:
        diffs.append((prefix, a, b))
    return diffs


def _calc_key(b):
    return b.get("engine", {}).get("name") or b["id"]


def compare_sets(st, set_a, set_b, only_shared=False):
    sa = resolve(st, set_a)
    sb = resolve(st, set_b)
    all_eids = sorted(set(sa["entities"]) | set(sb["entities"]))
    entity_deltas = []
    excluded_a, excluded_b = [], []
    for eid in all_eids:
        ea = sa["entities"].get(eid)
        eb = sb["entities"].get(eid)
        if ea is None:
            if only_shared:
                excluded_b.append(eid)
            else:
                entity_deltas.append({"entity": eid, "change": "added_in_b", "version_a": None, "version_b": eb["version"], "diffs": []})
        elif eb is None:
            if only_shared:
                excluded_a.append(eid)
            else:
                entity_deltas.append({"entity": eid, "change": "removed_in_b", "version_a": ea["version"], "version_b": None, "diffs": []})
        else:
            d = _diff_data(ea["data"], eb["data"])
            if ea["version"] != eb["version"] or d:
                entity_deltas.append({
                    "entity": eid, "change": "modified",
                    "version_a": ea["version"], "version_b": eb["version"],
                    "overrides_a": ea.get("scenario_overrides", {}),
                    "overrides_b": eb.get("scenario_overrides", {}),
                    "diffs": [{"path": p, "a": va, "b": vb} for p, va, vb in d],
                })
    all_rids = sorted(set(sa["requirements"]) | set(sb["requirements"]))
    req_deltas = []
    for rid in all_rids:
        ra = sa["requirements"].get(rid, {})
        rb = sb["requirements"].get(rid, {})
        pa = ra.get("parameters", {})
        pb = rb.get("parameters", {})
        rows = []
        for param in sorted(set(pa) | set(pb)):
            xa, xb = pa.get(param, {}), pb.get(param, {})
            ea_eff = xa.get("effective") if isinstance(xa.get("effective"), dict) else {}
            eb_eff = xb.get("effective") if isinstance(xb.get("effective"), dict) else {}
            rows.append({
                "parameter": param,
                "a": {"effective": ea_eff.get("value", xa.get("effective")), "display": ea_eff.get("display"), "winner": ea_eff.get("winning_layer")},
                "b": {"effective": eb_eff.get("value", xb.get("effective")), "display": eb_eff.get("display"), "winner": eb_eff.get("winning_layer")},
                "changed": ea_eff.get("value") != eb_eff.get("value") or ea_eff.get("winning_layer") != eb_eff.get("winning_layer"),
            })
        req_deltas.append({
            "requirement": rid,
            "conflicts_a": len(ra.get("conflicts", [])),
            "conflicts_b": len(rb.get("conflicts", [])),
            "parameters": rows,
        })
    ba = {_calc_key(b): dict(b, state=binding_state(st, b)) for b in st["bindings"].values() if b["input_set"] == set_a and not b.get("retired")}
    bb = {_calc_key(b): dict(b, state=binding_state(st, b)) for b in st["bindings"].values() if b["input_set"] == set_b and not b.get("retired")}
    calc_deltas = []
    for ck in sorted(set(ba) | set(bb)):
        xa, xb = ba.get(ck), bb.get(ck)
        ra = (xa or {}).get("result") or {}
        rb = (xb or {}).get("result") or {}
        summary_a = ra.get("summary", ra) if isinstance(ra, dict) else ra
        summary_b = rb.get("summary", rb) if isinstance(rb, dict) else rb
        metric_rows = []
        if isinstance(summary_a, dict) or isinstance(summary_b, dict):
            da = summary_a if isinstance(summary_a, dict) else {}
            db = summary_b if isinstance(summary_b, dict) else {}
            for mk in sorted(set(da) | set(db)):
                va, vb = da.get(mk), db.get(mk)
                delta = None
                if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
                    delta = round(vb - va, 4)
                metric_rows.append({"metric": mk, "a": va, "b": vb, "delta": delta})
        calc_deltas.append({
            "engine": ck,
            "binding_a": xa["id"] if xa else None,
            "binding_b": xb["id"] if xb else None,
            "status_a": f"{xa['status']}/{xa['state']['freshness']}" if xa else "not_bound",
            "status_b": f"{xb['status']}/{xb['state']['freshness']}" if xb else "not_bound",
            "metrics": metric_rows,
        })
    return {
        "set_a": {"id": set_a, "hash": sa["input_set_hash"], "members": len(sa["entities"])},
        "set_b": {"id": set_b, "hash": sb["input_set_hash"], "members": len(sb["entities"])},
        "only_shared": only_shared,
        "excluded_unshared_entities": {"only_in_a": excluded_a, "only_in_b": excluded_b},
        "entity_deltas": entity_deltas,
        "requirement_deltas": req_deltas,
        "calculation_deltas": calc_deltas,
    }


def cmd_compare(a):
    st = replay(load_events())
    cmp = compare_sets(st, a.set_a, a.set_b, only_shared=getattr(a, "only_shared", False))
    if a.format == "json":
        print(json.dumps(cmp, indent=2, ensure_ascii=False))
        return 0
    sa, sb = cmp["set_a"], cmp["set_b"]
    L = [
        f"# Comparison: {sa['id']} vs {sb['id']}",
        f"- `{sa['id']}`: {sa['members']} entities, hash `{short(sa['hash'])}`",
        f"- `{sb['id']}`: {sb['members']} entities, hash `{short(sb['hash'])}`",
        "",
        "## Entity deltas",
    ]
    ex = cmp.get("excluded_unshared_entities") or {}
    if cmp.get("only_shared") and (ex.get("only_in_a") or ex.get("only_in_b")):
        parts = []
        if ex.get("only_in_a"):
            parts.append(f"only in {sa['id']}: {', '.join(ex['only_in_a'])}")
        if ex.get("only_in_b"):
            parts.append(f"only in {sb['id']}: {', '.join(ex['only_in_b'])}")
        L.append(f"- _(filtered --only-shared; excluded {'; '.join(parts)})_")
    if not cmp["entity_deltas"]:
        L.append("- (no entity differences)")
    for ed in cmp["entity_deltas"]:
        L.append(f"- `{ed['entity']}` ({ed['change']}, v{ed['version_a']} -> v{ed['version_b']})")
        for df in ed["diffs"]:
            L.append(f"  - `{df['path']}`: {_fmt_val(df['a'])} -> {_fmt_val(df['b'])}")
    L += ["", "## Effective requirements"]
    for rd in cmp["requirement_deltas"]:
        L.append(f"- `{rd['requirement']}` (conflicts: {rd['conflicts_a']} vs {rd['conflicts_b']})")
        L += [f"| parameter | {sa['id']} | {sb['id']} | changed |", "|---|---|---|---|"]
        for pr in rd["parameters"]:
            va = f"{_fmt_val(pr['a']['effective'])} ({pr['a']['winner']})"
            vb = f"{_fmt_val(pr['b']['effective'])} ({pr['b']['winner']})"
            L.append(f"| {pr['parameter']} | {va} | {vb} | {'YES' if pr['changed'] else 'no'} |")
    L += ["", "## Calculation results"]
    if not cmp["calculation_deltas"]:
        L.append("- (no calculation bindings on either set)")
    for cd in cmp["calculation_deltas"]:
        L.append(f"### {cd['engine']} (`{cd['binding_a'] or '–'}` [{cd['status_a']}] vs `{cd['binding_b'] or '–'}` [{cd['status_b']}])")
        if cd["metrics"]:
            L += [f"| metric | {sa['id']} | {sb['id']} | delta (B-A) |", "|---|---|---|---|"]
            for m in cd["metrics"]:
                d_str = f"{m['delta']:+g}" if m["delta"] is not None else "–"
                L.append(f"| {m['metric']} | {_fmt_val(m['a'])} | {_fmt_val(m['b'])} | {d_str} |")
        else:
            L.append("- (no recorded result metrics)")
        L.append("")
    print("\n".join(L))
    return 0

def cmd_recompute(a):
    check_role(a.role, "bind-calc")
    status = a.status or "Calculated"
    if status not in STATUSES:
        raise SotError(f"status must be one of {STATUSES}")
    if status == "Verified" and "verify" not in PERMISSIONS[a.role]:
        raise SotError(f"role '{a.role}' may not set status Verified")
    st = replay(load_events())
    if a.input_set not in st["input_sets"]:
        raise SotError(f"unknown input set {a.input_set}")
    snap = resolve(st, a.input_set)
    targets = [b for b in st["bindings"].values() if b["input_set"] == a.input_set and not b.get("retired")]
    if a.binding:
        targets = [b for b in targets if b["id"] == a.binding]
        if not targets:
            raise SotError(f"no active binding '{a.binding}' on input set '{a.input_set}'")
    # Topological sort by calc: dependencies so upstream calcs run before downstream calcs
    tmap = {b["id"]: b for b in targets}
    ordered, temp, perm = [], set(), set()
    def _visit(bid):
        if bid in perm:
            return
        if bid in temp:
            raise SotError(f"calc dependency cycle involving {bid}")
        temp.add(bid)
        deps, _ = calc_dependencies(st, tmap[bid])
        for d in sorted(deps):
            if d in tmap:
                _visit(d)
        temp.remove(bid)
        perm.add(bid)
        ordered.append(tmap[bid])
    for bid in sorted(tmap):
        _visit(bid)
    calcs_dir = os.path.realpath(os.path.join(ROOT, "calcs"))
    actions = []
    for b_init in ordered:
        b = st["bindings"][b_init["id"]]
        eng = b.get("engine") or {}
        epath = eng.get("path")
        if not epath:
            actions.append({"binding": b["id"], "action": "skipped", "reason": "no_engine_path"})
            continue
        script_abs = os.path.realpath(os.path.join(ROOT, epath))
        if not script_abs.startswith(calcs_dir + os.sep) or not os.path.isfile(script_abs):
            actions.append({"binding": b["id"], "action": "skipped", "reason": f"script_not_in_calcs:{epath}"})
            continue
        bs = binding_state(st, b)
        if not a.force and bs["freshness"] == "fresh":
            actions.append({"binding": b["id"], "action": "skipped", "reason": "already_fresh"})
            continue
        calcs_ctx = {}
        for ob in st["bindings"].values():
            if ob["id"] == b["id"] or ob.get("retired") or ob["input_set"] != a.input_set or ob.get("run_state") != "complete":
                continue
            entry = {"binding_id": ob["id"], "engine": ob.get("engine"), "input_hash": ob.get("input_hash"),
                     "status": ob.get("status"), "result": ob.get("result")}
            calcs_ctx[ob["id"]] = entry
            oname = (ob.get("engine") or {}).get("name")
            if oname:
                calcs_ctx[oname] = entry
                calcs_ctx[oname.replace("-", "_")] = entry
        snap_for_calc = dict(snap, calcs=calcs_ctx)
        proc = subprocess.run([sys.executable, script_abs], input=json.dumps(snap_for_calc, ensure_ascii=False),
                              capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise SotError(f"external calc {epath} failed (exit {proc.returncode}): {proc.stderr.strip()}")
        result = json.loads(proc.stdout)
        res_eng = result.get("engine") if isinstance(result, dict) else {}
        eng_name = (res_eng or {}).get("name") or eng.get("name") or b["id"]
        eng_ver = (res_eng or {}).get("version") or eng.get("version") or "0.0.0"
        payload = {
            "purpose": b.get("purpose", ""),
            "engine": {"name": eng_name, "version": eng_ver, "path": epath},
            "inputs": b["inputs"],
            "expects": b.get("expects", []),
            "input_set_hash": snap["input_set_hash"],
            "input_hash": sha(select_inputs(snap, b["inputs"], st=st, exclude_binding_id=b["id"])),
            "run_state": "complete",
            "result": result,
        }
        ev = {
            "type": "calc.run_recorded",
            "subject": b["id"],
            "actor": a.actor or f"{a.role}.agent",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale,
            "evidence": _evidence(a.evidence) if a.evidence else [{"kind": "calc_run", "ref": f"{epath}@{eng_ver}"}],
            "parents": [b["history"][-1]],
            "input_set": a.input_set,
            "status": status,
            "payload": payload,
        }
        sealed = append_event(ev, dry_run=a.dry_run)
        actions.append({"binding": b["id"], "action": "dry_run" if a.dry_run else "recorded",
                        "event_id": sealed["event_id"], "engine": f"{eng_name}@{eng_ver}"})
        if not a.dry_run:
            st = replay(load_events())
    print(json.dumps({"input_set": a.input_set, "dry_run": a.dry_run, "actions": actions}, indent=2, ensure_ascii=False))
    return 0


_PASS_KEY_RE = re.compile(
    r"^(pass|passes|passed|ok|compliant|overall_pass|overall_passes|is_compliant)$"
    r"|^(pass_|passes_|meets_|all_.*_pass|erv_meets_)"
    r"|(_passes$|_pass$|_passed$|_ok$|_compliant$|_consistent$)"
)
_FAIL_STATUS_VALS = {"fail", "failed", "error", "non_compliant", "non-compliant"}


def _extract_calc_failures(binding_id, engine_name, result):
    failures = []
    if not isinstance(result, dict):
        return failures
    summary = result.get("summary") if isinstance(result.get("summary"), dict) else {}
    def _detail_for(k):
        notes = []
        if "main_velocity_fps" in summary and "max_cold_velocity_fps" in summary:
            v, lim = summary["main_velocity_fps"], summary["max_cold_velocity_fps"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v > lim:
                notes.append(f"main_velocity_fps={v} > max_cold_velocity_fps={lim}")
        if "critical_branch_velocity_fps" in summary and "max_hot_velocity_fps" in summary:
            v, lim = summary["critical_branch_velocity_fps"], summary["max_hot_velocity_fps"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v > lim:
                notes.append(f"critical_branch_velocity_fps={v} > max_hot_velocity_fps={lim}")
        if "residual_pressure_psi" in summary and "min_residual_pressure_psi" in summary:
            v, lim = summary["residual_pressure_psi"], summary["min_residual_pressure_psi"]
            if isinstance(v, (int, float)) and isinstance(lim, (int, float)) and v < lim:
                notes.append(f"residual_pressure_psi={v} < min_residual_pressure_psi={lim}")
        for dk, dv in summary.items():
            if dk.endswith("_dcr") and isinstance(dv, (int, float)) and dv > 1.0:
                notes.append(f"{dk}={dv} > 1.0")
        return "; ".join(notes) if notes else f"{k}=False"
    for container_name, container in (("summary", summary), ("root", result)):
        for k, v in container.items():
            if container_name == "root" and k in ("summary", "details", "engine", "assumptions"):
                continue
            if isinstance(v, bool) and v is False and _PASS_KEY_RE.search(k):
                failures.append({
                    "binding": binding_id,
                    "engine": engine_name,
                    "field": k,
                    "value": v,
                    "detail": _detail_for(k),
                })
            elif isinstance(v, str) and k.lower() in ("status", "result_status", "verdict", "compliance"):
                if v.lower() in _FAIL_STATUS_VALS:
                    failures.append({
                        "binding": binding_id,
                        "engine": engine_name,
                        "field": k,
                        "value": v,
                        "detail": f"{k}={v}",
                    })
    return failures


def _normalize_sim_evidence(items, default_ref):
    out = []
    for it in items or []:
        if isinstance(it, str):
            out.extend(_evidence([it]))
        elif isinstance(it, dict) and it.get("kind") and it.get("ref"):
            out.append(it)
    return out or [{"kind": "statement", "ref": default_ref}]


def _entity_only_inputs_hash(snap, selectors):
    ent_sels = [s for s in (selectors or [{"selector": "*"}]) if not s.get("selector", "").startswith("calc:")]
    return sha(select_inputs(snap, ent_sels))


def _execute_calc_script(st, snap, b, fallback_calcs=None):
    calcs_dir = os.path.realpath(os.path.join(ROOT, "calcs"))
    eng = b.get("engine") or {}
    epath = eng.get("path")
    if not epath:
        return None, None, "no_engine_path"
    script_abs = os.path.realpath(os.path.join(ROOT, epath))
    if not script_abs.startswith(calcs_dir + os.sep) or not os.path.isfile(script_abs):
        return None, None, f"script_not_in_calcs:{epath}"
    calcs_ctx = dict(fallback_calcs or {})
    for ob in st["bindings"].values():
        if ob["id"] == b["id"] or ob.get("retired") or ob["input_set"] != b["input_set"] or ob.get("run_state") != "complete":
            continue
        entry = {"binding_id": ob["id"], "engine": ob.get("engine"), "input_hash": ob.get("input_hash"),
                 "status": ob.get("status"), "result": ob.get("result")}
        calcs_ctx[ob["id"]] = entry
        oname = (ob.get("engine") or {}).get("name")
        if oname:
            calcs_ctx[oname] = entry
            calcs_ctx[oname.replace("-", "_")] = entry
    snap_for_calc = dict(snap, calcs=calcs_ctx)
    proc = subprocess.run([sys.executable, script_abs], input=json.dumps(snap_for_calc, ensure_ascii=False),
                          capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return None, None, f"external calc {epath} failed (exit {proc.returncode}): {proc.stderr.strip()}"
    result = json.loads(proc.stdout)
    res_eng = result.get("engine") if isinstance(result, dict) else {}
    eng_name = (res_eng or {}).get("name") or eng.get("name") or b["id"]
    eng_ver = (res_eng or {}).get("version") or eng.get("version") or "0.0.0"
    return result, {"name": eng_name, "version": eng_ver, "path": epath}, None


def run_simulate(patch, cli_role=None, commit=False, allow_warnings=False):
    """Evaluate a structured JSON change-set in memory; commit atomically only if clean."""
    schema_errors = []
    sim_schema_path = os.path.join(_schema_dir(), "simulate.schema.json")
    if os.path.isfile(sim_schema_path):
        vs = validate_json_schema(patch, read_json(sim_schema_path), "$")
        if vs:
            schema_errors.extend(vs)

    base_events = load_events()
    base_head_id = base_events[-1]["event_id"] if base_events else None
    base_st = replay(base_events)

    role = cli_role or patch.get("role")
    if not role:
        raise SotError("simulate requires 'role' in patch JSON or --role on CLI")
    check_role(role, "propose")
    actor = patch.get("actor") or f"{role}.agent"
    rationale = str(patch.get("rationale") or "").strip()
    if not rationale:
        schema_errors.append({"path": "$.rationale", "keyword": "required", "message": "rationale is required"})
        rationale = "(missing rationale)"

    base_set_req = patch.get("base_input_set") or "default"
    base_set_id = default_input_set(base_st) if base_set_req == "default" else base_set_req
    if base_set_id not in base_st["input_sets"]:
        raise SotError(f"unknown base_input_set '{base_set_id}'")
    base_snap = resolve(base_st, base_set_id)

    new_is_spec = patch.get("new_input_set")
    promote_default = bool(patch.get("promote_default", False))
    if isinstance(new_is_spec, dict) and new_is_spec.get("promote_default"):
        promote_default = True
    recompute_affected = bool(patch.get("recompute_affected", True))
    recompute_all = bool(patch.get("recompute_all", False))

    if promote_default:
        check_role(role, "promote")

    ts = now_iso()
    base_ev_evidence = _normalize_sim_evidence(patch.get("evidence"), f"simulate:{base_set_id}")
    cand_events = list(base_events)
    new_sealed = []

    def _stage(ev_body):
        s = seal(ev_body, cand_events[-1] if cand_events else None)
        try:
            validate_event_schema(s)
        except SchemaValidationError as ex:
            for v in ex.violations:
                schema_errors.append(dict(v, event_id=s["event_id"], event_type=s.get("type")))
        cand_events.append(s)
        new_sealed.append(s)
        return s

    touched_entities = {}
    for ent in patch.get("entities") or []:
        sid = ent.get("subject")
        st_val = ent.get("status", "Preliminary")
        if st_val == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        etype = ent.get("type") or {"requirement": "requirement.defined", "project": "project.defined",
                                    "decision": "decision.recorded"}.get(ent.get("kind"), "entity.created")
        pl = {"kind": ent.get("kind"), "data": ent.get("data", {})}
        for opt in ("title", "refs", "tags"):
            if opt in ent and ent[opt] is not None:
                pl[opt] = ent[opt]
        s = _stage({
            "type": etype, "subject": sid, "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence, "parents": [],
            "input_set": None, "status": st_val, "payload": pl,
        })
        touched_entities[sid] = (1, s["event_id"])

    sim_st = replay(cand_events)
    for rev in patch.get("revisions") or []:
        sid = rev.get("subject")
        st_val = rev.get("status", "Preliminary")
        if st_val == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        prev_e = sim_st["entities"].get(sid)
        parents = [prev_e["history"][-1]] if prev_e and prev_e.get("history") else []
        pl = {"data": rev.get("data", {})}
        for opt in ("title", "refs", "tags"):
            if opt in rev and rev[opt] is not None:
                pl[opt] = rev[opt]
        s = _stage({
            "type": "entity.revised", "subject": sid, "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence, "parents": parents,
            "input_set": None, "status": st_val, "payload": pl,
        })
        next_ver = (prev_e["version"] + 1) if prev_e else 1
        touched_entities[sid] = (next_ver, s["event_id"])
        sim_st = replay(cand_events)

    ephemeral_set = False
    parent_to_child = {}
    retire_parent_bindings = False
    if isinstance(new_is_spec, dict):
        target_set_id = new_is_spec["id"]
        ext = new_is_spec.get("extends", base_set_id)
        if ext == "default":
            ext = base_set_id
        inherit_bindings = new_is_spec.get("inherit_bindings", bool(ext))
        retire_parent_bindings = bool(new_is_spec.get("retire_parent_bindings", False))
        members = new_is_spec.get("members")
        if ext:
            if members is None or members == "*":
                members = {eid: ver for eid, (ver, _) in touched_entities.items()} if touched_entities else "*"
            elif isinstance(members, dict):
                merged = dict(members)
                for eid, (ver, _) in touched_entities.items():
                    merged.setdefault(eid, ver)
                members = merged
        elif members is None:
            members = "*"
        is_parents = []
        if ext and ext in sim_st["input_sets"]:
            is_parents.append(sim_st["input_sets"][ext]["event_id"])
        for _, eid_ev in touched_entities.values():
            if eid_ev not in is_parents:
                is_parents.append(eid_ev)
        is_status = new_is_spec.get("status", "Preliminary")
        if is_status == "Verified" and "verify" not in PERMISSIONS[role]:
            raise SotError(f"role '{role}' may not set status Verified")
        is_ev = _stage({
            "type": "input_set.defined",
            "subject": target_set_id,
            "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale, "evidence": base_ev_evidence,
            "parents": is_parents, "input_set": None, "status": is_status,
            "payload": {
                "kind": new_is_spec.get("kind", "scenario"),
                "title": new_is_spec.get("title", target_set_id),
                "description": new_is_spec.get("description", ""),
                "extends": ext,
                "members": members,
                "overrides": new_is_spec.get("overrides", {}),
            },
        })
        sim_st = replay(cand_events)
        if inherit_bindings and ext and ext in sim_st["input_sets"]:
            check_role(role, "bind-calc")
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_st, ext, target_set_id, is_ev["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                _stage(iev)
            sim_st = replay(cand_events)
    else:
        target_set_id = base_set_id
        if touched_entities:
            ephemeral_set = True
            eval_set_id = f"__sim_{base_set_id}"
            sim_eval_events = list(cand_events)
            eph_is = seal({
                "type": "input_set.defined", "subject": eval_set_id,
                "actor": actor, "role": role, "timestamp": ts,
                "rationale": rationale, "evidence": base_ev_evidence,
                "parents": [base_st["input_sets"][base_set_id]["event_id"]],
                "input_set": None, "status": "Preliminary",
                "payload": {
                    "kind": "scenario", "title": eval_set_id, "description": "ephemeral simulation set",
                    "extends": base_set_id,
                    "members": {eid: ver for eid, (ver, _) in touched_entities.items()},
                    "overrides": {},
                },
            }, sim_eval_events[-1] if sim_eval_events else None)
            sim_eval_events.append(eph_is)
            sim_eval_st = replay(sim_eval_events)
            inh_evs, parent_to_child = build_inherited_binding_events(
                sim_eval_st, base_set_id, eval_set_id, eph_is["event_id"],
                role=role, actor=actor, rationale=rationale, timestamp=ts, status="Preliminary"
            )
            for iev in inh_evs:
                sim_eval_events.append(seal(iev, sim_eval_events[-1]))
            sim_eval_st = replay(sim_eval_events)
        else:
            eval_set_id = base_set_id
            sim_eval_st = sim_st

    if not ephemeral_set:
        eval_set_id = target_set_id
        sim_eval_st = sim_st

    target_snap = resolve(sim_eval_st, eval_set_id) if eval_set_id in sim_eval_st["input_sets"] else base_snap
    requirement_checks = []
    req_ok = True
    for rid, r_after in sorted(target_snap["requirements"].items()):
        r_before = base_snap["requirements"].get(rid)
        before_c = {canonical(c) for c in (r_before["conflicts"] if r_before else [])}
        after_c = r_after["conflicts"]
        new_c = [c for c in after_c if canonical(c) not in before_c]
        ok_r = len(after_c) == 0
        if not ok_r:
            req_ok = False
        requirement_checks.append({
            "id": rid,
            "ok": ok_r,
            "conflicts": after_c,
            "new_conflicts": new_c,
        })

    child_to_parent = {v: k for k, v in parent_to_child.items()}
    base_by_engine = {}
    base_calcs_ctx = {}
    for ob in base_st["bindings"].values():
        if ob.get("retired") or ob["input_set"] != base_set_id:
            continue
        ename = (ob.get("engine") or {}).get("name")
        if ename:
            base_by_engine[ename] = ob
        if ob.get("run_state") == "complete":
            entry = {"binding_id": ob["id"], "engine": ob.get("engine"), "input_hash": ob.get("input_hash"),
                     "status": ob.get("status"), "result": ob.get("result")}
            base_calcs_ctx[ob["id"]] = entry
            if ename:
                base_calcs_ctx[ename] = entry
                base_calcs_ctx[ename.replace("-", "_")] = entry

    active_eval_bindings = [b for b in sim_eval_st["bindings"].values()
                            if b["input_set"] == eval_set_id and not b.get("retired")]
    ordered_eval = _topo_sort_bindings(sim_eval_st, active_eval_bindings) if active_eval_bindings else []

    affected_ids = set()
    if recompute_affected or recompute_all:
        for b in ordered_eval:
            pb = base_st["bindings"].get(child_to_parent.get(b["id"], ""))
            if pb is None:
                pb = base_by_engine.get((b.get("engine") or {}).get("name"))
            deps, _ = calc_dependencies(sim_eval_st, b)
            is_aff = recompute_all or pb is None or any(d in affected_ids for d in deps)
            if not is_aff:
                if _entity_only_inputs_hash(target_snap, b["inputs"]) != _entity_only_inputs_hash(base_snap, pb["inputs"]):
                    is_aff = True
            if is_aff:
                affected_ids.add(b["id"])

    calc_diffs = {}
    calc_failures = []
    executed_ids = set()

    def _run_binding_in_sim(b):
        nonlocal sim_st, sim_eval_st
        check_role(role, "bind-calc")
        res, eng_info, err = _execute_calc_script(sim_eval_st, target_snap, b, fallback_calcs=base_calcs_ctx)
        if err:
            calc_failures.append({"binding": b["id"], "engine": (b.get("engine") or {}).get("name"),
                                  "field": "execution", "value": False, "detail": err})
            return False
        fails = _extract_calc_failures(b["id"], eng_info["name"], res)
        calc_failures.extend(fails)
        pb = base_st["bindings"].get(child_to_parent.get(b["id"], ""))
        if pb is None:
            pb = base_by_engine.get(eng_info["name"])
        old_sum = ((pb.get("result") or {}).get("summary") or {}) if pb else {}
        new_sum = (res.get("summary") or {}) if isinstance(res, dict) else {}
        changed = {}
        for k in sorted(set(old_sum.keys()) | set(new_sum.keys())):
            if old_sum.get(k) != new_sum.get(k):
                changed[k] = {"before": old_sum.get(k), "after": new_sum.get(k)}
        calc_diffs[b["id"]] = {
            "engine": f"{eng_info['name']}@{eng_info['version']}",
            "passed": len(fails) == 0,
            "changed": changed,
        }
        executed_ids.add(b["id"])
        run_payload = {
            "purpose": b.get("purpose", ""),
            "engine": eng_info,
            "inputs": b["inputs"],
            "expects": b.get("expects", []),
            "input_set_hash": target_snap["input_set_hash"],
            "input_hash": sha(select_inputs(target_snap, b["inputs"], st=sim_eval_st, exclude_binding_id=b["id"])),
            "run_state": "complete",
            "result": res,
        }
        run_ev = {
            "type": "calc.run_recorded",
            "subject": b["id"],
            "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale,
            "evidence": [{"kind": "calc_run", "ref": f"{eng_info['path']}@{eng_info['version']}"}],
            "parents": [b["history"][-1]],
            "input_set": eval_set_id,
            "status": "Calculated",
            "payload": run_payload,
        }
        if not ephemeral_set:
            _stage(run_ev)
            sim_st = replay(cand_events)
            sim_eval_st = sim_st
        else:
            sim_eval_events.append(seal(run_ev, sim_eval_events[-1]))
            sim_eval_st = replay(sim_eval_events)
        return len(fails) == 0

    for b in ordered_eval:
        if b["id"] in affected_ids:
            _run_binding_in_sim(sim_eval_st["bindings"][b["id"]])

    if commit and not ephemeral_set and not calc_failures and not schema_errors:
        for b in ordered_eval:
            cur_b = sim_eval_st["bindings"][b["id"]]
            if cur_b["id"] not in executed_ids and cur_b.get("run_state") != "complete":
                _run_binding_in_sim(cur_b)

    if not ephemeral_set and promote_default and target_set_id in sim_st["input_sets"]:
        _stage({
            "type": "input_set.promoted",
            "subject": target_set_id,
            "actor": actor, "role": role, "timestamp": ts,
            "rationale": rationale,
            "evidence": [{"kind": "decision", "ref": f"promote:{target_set_id}"}],
            "parents": [sim_st["input_sets"][target_set_id]["event_id"]],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"previous_default": default_input_set(base_st)},
        })
        sim_st = replay(cand_events)
    if not ephemeral_set and retire_parent_bindings and parent_to_child:
        for pbid, cbid in sorted(parent_to_child.items()):
            pb = sim_st["bindings"].get(pbid)
            if pb and not pb.get("retired"):
                _stage({
                    "type": "calc.retired",
                    "subject": pbid,
                    "actor": actor, "role": role, "timestamp": ts,
                    "rationale": f"Superseded by {cbid} on {target_set_id}",
                    "evidence": [{"kind": "binding", "ref": cbid}],
                    "parents": [pb["history"][-1], sim_st["bindings"][cbid]["history"][-1]],
                    "input_set": pb["input_set"],
                    "status": pb["status"],
                    "payload": {"superseded_by": cbid},
                })
        sim_st = replay(cand_events)

    val_errors, val_all_warnings = validate(sim_st)
    new_warnings, _ = filter_warnings_since(sim_st, val_all_warnings, base_head_id) if base_head_id else (val_all_warnings, [])
    blocking_warnings = [] if allow_warnings else (new_warnings if commit else [])

    ok = (
        len(schema_errors) == 0
        and len(val_errors) == 0
        and len(calc_failures) == 0
        and req_ok
        and len(blocking_warnings) == 0
    )

    committed = False
    committed_event_ids = []
    if commit and ok:
        with open(LOG, "a", encoding="utf-8") as f:
            for s in new_sealed:
                f.write(json.dumps(s, ensure_ascii=False) + "\n")
        materialize(sim_st)
        committed = True
        committed_event_ids = [s["event_id"] for s in new_sealed]

    return {
        "ok": ok,
        "committed": committed,
        "base_input_set": base_set_id,
        "target_input_set": target_set_id,
        "schema_errors": schema_errors,
        "validation_errors": val_errors,
        "validation_warnings": new_warnings,
        "requirement_checks": requirement_checks,
        "calc_diffs": calc_diffs,
        "calc_failures": calc_failures,
        "inherited_bindings": sorted(parent_to_child.values()),
        "candidate_events_count": len(new_sealed),
        "committed_event_ids": committed_event_ids,
    }


def cmd_simulate(a):
    if a.patch is None or a.patch == "-":
        if sys.stdin.isatty():
            raise SotError("provide --patch <file|JSON|-> or pipe JSON on stdin")
        raw = sys.stdin.read()
    elif a.patch.lstrip().startswith("{"):
        raw = a.patch
    else:
        with open(a.patch, encoding="utf-8") as f:
            raw = f.read()
    patch = json.loads(raw)
    if not isinstance(patch, dict):
        raise SotError("simulate patch must be a JSON object")
    res = run_simulate(
        patch,
        cli_role=a.role,
        commit=bool(a.commit),
        allow_warnings=bool(a.allow_warnings),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["ok"] else 2


def cmd_append(a):
    """Append fully formed event bodies (seed/maintenance). Validates atomically and seals seq/event_id/hashes."""
    body = json.loads(sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read())
    batch = body if isinstance(body, list) else [body]
    for sealed in append_events_batch(batch):
        print(f"appended {sealed['event_id']} {sealed['type']} {sealed['subject']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sot.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", help="SoT repository root directory (overrides SOT_ROOT env var)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    d = sp.add_parser("discover", help="orient cold (or delta with --since)")
    d.add_argument("--role")
    d.add_argument("--json", action="store_true")
    d.add_argument("--all", action="store_true", help="include historical input sets and all scenario/retired bindings")
    d.add_argument("--since", help="return compact delta of changes after this event_id (e.g. evt-0171)")

    dl = sp.add_parser("delta", help="return machine-readable delta of changes after --since <evt-id>")
    dl.add_argument("--since", required=True, help="baseline event_id (e.g. evt-0171)")
    dl.add_argument("--role")
    dl.add_argument("--json", action="store_true", help="emit JSON (default)")

    r = sp.add_parser("read", help="read resolved state or one object under a role and purpose")
    r.add_argument("target", nargs="?")
    r.add_argument("--input-set", "-s")
    r.add_argument("--role", required=True)
    r.add_argument("--purpose", required=True)

    p = sp.add_parser("propose", help="append a proposed event with provenance")
    p.add_argument("--type", default="entity.created",
                   choices=[t for t in EVENT_TYPES if t not in ("calc.bound", "calc.run_recorded", "view.defined")])
    p.add_argument("--subject", required=True)
    p.add_argument("--kind", choices=ENTITY_KINDS)
    p.add_argument("--payload")
    p.add_argument("--role", required=True)
    p.add_argument("--actor")
    p.add_argument("--rationale", required=True)
    p.add_argument("--evidence", action="append", help="kind:ref (repeatable)")
    p.add_argument("--parents", nargs="*")
    p.add_argument("--input-set", "-s")
    p.add_argument("--status", default="Preliminary")
    p.add_argument("--inherit-bindings", action="store_true", help="with input_set.defined + extends, auto-inherit parent calc bindings")
    p.add_argument("--dry-run", action="store_true")

    b = sp.add_parser("bind-calc", help="bind an external calculation to a named input set")
    b.add_argument("--id", required=True)
    b.add_argument("--input-set", "-s", required=True)
    b.add_argument("--tool", required=True)
    b.add_argument("--tool-version", required=True)
    b.add_argument("--tool-path")
    b.add_argument("--inputs", help='JSON selectors, e.g. [{"selector":"kind:assembly"}]')
    b.add_argument("--expects", nargs="*", default=None)
    b.add_argument("--result", help="JSON result; omit for a pending placeholder")
    b.add_argument("--record-run", action="store_true")
    b.add_argument("--rebind", action="store_true", help="rebind an existing calc ID to a new input set or updated selectors")
    b.add_argument("--purpose")
    b.add_argument("--role", required=True)
    b.add_argument("--actor")
    b.add_argument("--rationale", required=True)
    b.add_argument("--evidence", action="append")
    b.add_argument("--parents", nargs="*")
    b.add_argument("--status", choices=STATUSES)
    b.add_argument("--dry-run", action="store_true")

    for nm in ("view", "project"):
        v = sp.add_parser(nm, help="render a live projection of a named input set")
        v.add_argument("name")
        v.add_argument("--input-set", "-s")
        v.add_argument("--role")
        v.add_argument("--format", choices=["markdown", "json"])
        v.add_argument("--no-write", action="store_true")

    cp = sp.add_parser("compare", help="side-by-side comparison of two named input sets")
    cp.add_argument("set_a")
    cp.add_argument("set_b")
    cp.add_argument("--format", choices=["markdown", "json"], default="markdown")
    cp.add_argument("--only-shared", action="store_true", help="omit entities present in only one input set")

    rc = sp.add_parser("recompute", help="re-run external calcs under calcs/ for an input set and record calc.run_recorded")
    rc.add_argument("--input-set", "-s", required=True)
    rc.add_argument("--binding", help="optional single binding id to recompute")
    rc.add_argument("--role", required=True)
    rc.add_argument("--actor")
    rc.add_argument("--rationale", required=True)
    rc.add_argument("--evidence", action="append")
    rc.add_argument("--status", choices=STATUSES)
    rc.add_argument("--force", action="store_true", help="re-run even if binding is currently fresh")
    rc.add_argument("--dry-run", action="store_true")

    sm = sp.add_parser("simulate", help="transactional in-memory change-set simulation (atomic --commit only if clean)")
    sm.add_argument("--patch", help="JSON file path, inline JSON string, or '-' for stdin")
    sm.add_argument("--role", help="role override for the change-set")
    sm.add_argument("--commit", action="store_true", help="atomically append to event log ONLY if all checks pass")
    sm.add_argument("--allow-warnings", action="store_true", help="allow non-error validation warnings on --commit")
    sm.add_argument("--json", action="store_true", help="emit JSON (default)")

    vl = sp.add_parser("validate")
    vl.add_argument("--strict", action="store_true", help="exit non-zero if any warnings are present")
    vl.add_argument("--since", help="filter event warnings to events strictly after <evt-id> (full chain still verified)")
    vl.add_argument("--json", action="store_true", help="emit structured JSON validation report")
    rs = sp.add_parser("resolve")
    rs.add_argument("input_set")
    cs = sp.add_parser("check-stale")
    cs.add_argument("--input-set", "-s", help="filter to one input set (or 'default')")
    cs.add_argument("--active-only", action="store_true", help="omit retired bindings")
    sp.add_parser("materialize")
    apn = sp.add_parser("append")
    apn.add_argument("file")

    a = ap.parse_args(argv)
    if a.root:
        set_root(a.root)
    if getattr(a, "name", None):
        a.name = a.name.replace("-", "_") if a.name.replace("-", "_") in RENDERERS else a.name
    fn = {"discover": cmd_discover, "delta": cmd_delta, "read": cmd_read, "propose": cmd_propose, "bind-calc": cmd_bind_calc,
          "view": cmd_view, "project": cmd_view, "simulate": cmd_simulate, "validate": cmd_validate, "resolve": cmd_resolve,
          "compare": cmd_compare, "recompute": cmd_recompute, "check-stale": cmd_check_stale, "materialize": cmd_materialize, "append": cmd_append}[a.cmd]
    try:
        return fn(a)
    except SchemaValidationError as e:
        print(json.dumps({
            "error": "schema_validation_failed",
            "schema": e.schema_name,
            "violations": e.violations,
        }, indent=2, ensure_ascii=False), file=sys.stderr)
        return 2
    except SotError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as e:
        print(f"error: invalid JSON: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
