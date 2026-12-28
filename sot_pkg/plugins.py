"""Declarative domain plugin, entity-kind, validator, calc-dir & view-renderer registry.

Keeps sot_pkg/ 100% domain-agnostic. Domain stores declare plugins and calc directories in
manifest.json:
    "calcs_dir": "calcs",
    "plugins": ["domain_plugins/house_renderers.py", ...]

Each plugin module may export:
    RENDERERS = {
        "<renderer_name>": {
            "markdown": fn(st, snap, vs) -> list[str],
            "json": fn(st, snap, vs, base) -> dict,   # optional
        },
        ...
    }
    ENTITY_KINDS = ["custom_kind", ...]               # optional extra entity kinds
    VALIDATORS = [fn(st) -> list[tuple[str, str]], ...] # optional ("error"|"warning", msg) hooks
"""
import importlib.util
import os
import re

from . import core
from .core import ENTITY_KINDS as BUILTIN_ENTITY_KINDS, SotError, read_json

BUILTIN_RENDERERS = [
    "agent_brief",
    "requirements",
    "status_board",
    "assumptions",
    "schedule",
    "staleness",
]

_SNAKE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_MODULE_CACHE = {}  # (abs_path, mtime_ns) -> {"renderers": dict, "entity_kinds": list, "validators": list}


def invalidate_plugin_cache():
    _MODULE_CACHE.clear()


def _normalize_renderer_entry(name, entry):
    if callable(entry):
        return {"markdown": entry, "json": None}
    if isinstance(entry, dict) and callable(entry.get("markdown")):
        jfn = entry.get("json")
        if jfn is not None and not callable(jfn):
            raise SotError(f"plugin renderer '{name}': 'json' handler must be callable")
        return {"markdown": entry["markdown"], "json": jfn}
    raise SotError(f"plugin renderer '{name}': expected callable or {{'markdown': fn, 'json': fn?}}")


def _load_plugin_file(abs_path):
    if not os.path.isfile(abs_path):
        raise SotError(f"declared plugin not found: {abs_path}")
    mtime_ns = os.stat(abs_path).st_mtime_ns
    key = (abs_path, mtime_ns)
    if key in _MODULE_CACHE:
        return _MODULE_CACHE[key]
    mod_name = "sot_domain_plugin_" + str(abs(hash(abs_path)))
    spec = importlib.util.spec_from_file_location(mod_name, abs_path)
    if spec is None or spec.loader is None:
        raise SotError(f"failed to load plugin module spec: {abs_path}")
    mod = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(mod)
    except Exception as e:
        raise SotError(f"failed to load plugin '{abs_path}': {e}") from e

    raw_r = getattr(mod, "RENDERERS", None)
    if raw_r is None:
        raw_r = {}
    if not isinstance(raw_r, dict):
        raise SotError(f"plugin '{abs_path}': RENDERERS must be a dict")
    renderers = {k: _normalize_renderer_entry(k, v) for k, v in raw_r.items()}

    raw_kinds = getattr(mod, "ENTITY_KINDS", None)
    if raw_kinds is None:
        entity_kinds = []
    elif isinstance(raw_kinds, (list, tuple, set)):
        entity_kinds = []
        for k in raw_kinds:
            if not isinstance(k, str) or not _SNAKE_RE.match(k):
                raise SotError(f"plugin '{abs_path}': invalid ENTITY_KINDS entry {k!r}")
            if k not in entity_kinds:
                entity_kinds.append(k)
    else:
        raise SotError(f"plugin '{abs_path}': ENTITY_KINDS must be a list/tuple/set of snake_case strings")

    raw_ev = getattr(mod, "EVIDENCE_KINDS", None) or []
    if not isinstance(raw_ev, (list, tuple, set)) or not all(isinstance(k, str) and _SNAKE_RE.match(k) for k in raw_ev):
        raise SotError(f"plugin '{abs_path}': EVIDENCE_KINDS must be a list of snake_case strings")
    evidence_kinds = list(dict.fromkeys(raw_ev))

    raw_pr = getattr(mod, "PROMPTS", None) or []
    if not isinstance(raw_pr, (list, tuple)) or not all(
            isinstance(p, dict) and isinstance(p.get("name"), str) and callable(p.get("render")) for p in raw_pr):
        raise SotError(f"plugin '{abs_path}': PROMPTS must be a list of {{name, description, arguments, render}} dicts")
    prompts = list(raw_pr)

    raw_vals = getattr(mod, "VALIDATORS", None)
    if raw_vals is None:
        validators = []
    elif isinstance(raw_vals, (list, tuple)):
        validators = []
        for fn in raw_vals:
            if not callable(fn):
                raise SotError(f"plugin '{abs_path}': VALIDATORS entries must be callable")
            validators.append(fn)
    else:
        raise SotError(f"plugin '{abs_path}': VALIDATORS must be a list/tuple of callables")

    raw_invs = getattr(mod, "INVARIANTS", None)
    if raw_invs is None:
        invariants = []
    elif isinstance(raw_invs, (list, tuple)):
        invariants = []
        for rule in raw_invs:
            if not isinstance(rule, dict):
                raise SotError(f"plugin '{abs_path}': INVARIANTS entries must be dicts")
            invariants.append(rule)
    else:
        raise SotError(f"plugin '{abs_path}': INVARIANTS must be a list/tuple of rule dicts")

    raw_rp = getattr(mod, "ROLE_PERMISSIONS", None) or {}
    if not isinstance(raw_rp, dict):
        raise SotError(f"plugin '{abs_path}': ROLE_PERMISSIONS must be a dict")
    role_permissions = {}
    for rname, ops in raw_rp.items():
        if not isinstance(rname, str) or not _SNAKE_RE.match(rname) or not isinstance(ops, (list, tuple, set, frozenset)):
            raise SotError(f"plugin '{abs_path}': invalid ROLE_PERMISSIONS entry {rname!r}")
        role_permissions[rname] = set(ops)

    bundle = {"renderers": renderers, "entity_kinds": entity_kinds, "validators": validators, "invariants": invariants,
              "evidence_kinds": evidence_kinds, "prompts": prompts, "role_permissions": role_permissions}
    for old_k in [k for k in _MODULE_CACHE if k[0] == abs_path]:
        del _MODULE_CACHE[old_k]
    _MODULE_CACHE[key] = bundle
    return bundle


def _read_manifest_for(root=None):
    base = os.path.abspath(root) if root else core.ROOT
    mpath = os.path.join(base, "manifest.json")
    if not os.path.isfile(mpath):
        return base, {}
    try:
        return base, read_json(mpath)
    except Exception:
        return base, {}


def _declared_plugin_paths(root=None):
    base, m = _read_manifest_for(root)
    plugins = m.get("plugins") or []
    if not isinstance(plugins, list):
        raise SotError("manifest.json: 'plugins' must be a list of relative paths")
    return base, [str(p) for p in plugins]


def get_calcs_dir(root=None):
    """Return resolved absolute path and relative label for manifest.json 'calcs_dir' (default 'calcs')."""
    base, m = _read_manifest_for(root)
    rel = m.get("calcs_dir") or "calcs"
    if not isinstance(rel, str) or not rel.strip():
        raise SotError("manifest.json: 'calcs_dir' must be a non-empty relative path string")
    base_real = os.path.realpath(base)
    abs_dir = os.path.realpath(os.path.join(base_real, rel))
    if abs_dir != base_real and not abs_dir.startswith(base_real + os.sep):
        raise SotError(f"manifest.json: 'calcs_dir' ({rel!r}) escapes store root")
    return abs_dir, rel


def load_plugin_renderers(root=None):
    """Return merged {renderer_name: {'markdown': fn, 'json': fn|None}} for root."""
    base, rels = _declared_plugin_paths(root)
    merged = {}
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        merged.update(_load_plugin_file(abs_path)["renderers"])
    return merged


def available_renderers(root=None):
    """Return builtin renderers + manifest-declared plugin renderers."""
    plugin_r = load_plugin_renderers(root)
    extras = sorted(r for r in plugin_r if r not in BUILTIN_RENDERERS)
    return list(BUILTIN_RENDERERS) + extras


def get_plugin_renderer(name, root=None):
    """Look up a plugin renderer entry by name, or None."""
    return load_plugin_renderers(root).get(name)


def available_evidence_kinds(root=None):
    """Return core EVIDENCE_KINDS + manifest-declared plugin EVIDENCE_KINDS (e.g. house: code_citation)."""
    from .core import EVIDENCE_KINDS
    base, rels = _declared_plugin_paths(root)
    out = list(EVIDENCE_KINDS)
    for rel in rels:
        for k in _load_plugin_file(os.path.normpath(os.path.join(base, rel)))["evidence_kinds"]:
            if k not in out:
                out.append(k)
    return out


def plugin_role_permissions(root=None):
    """Merge ROLE_PERMISSIONS exported by declared domain plugins."""
    merged = {}
    for p in _declared_plugin_paths(root):
        for rname, ops in _load_plugin_file(p).get("role_permissions", {}).items():
            merged[rname] = set(ops)
    return merged


def plugin_prompts(root=None):
    """Return MCP prompt specs contributed by manifest-declared plugins."""
    base, rels = _declared_plugin_paths(root)
    out = []
    for rel in rels:
        out.extend(_load_plugin_file(os.path.normpath(os.path.join(base, rel)))["prompts"])
    return out


def available_entity_kinds(root=None):
    """Return builtin entity kinds + manifest entity_kinds + plugin ENTITY_KINDS."""
    base, rels = _declared_plugin_paths(root)
    extras = []
    mp = os.path.join(base, "manifest.json")
    if os.path.isfile(mp):
        try:
            m = read_json(mp)
            for k in (m.get("entity_kinds") or []):
                if isinstance(k, str) and _SNAKE_RE.match(k) and k not in BUILTIN_ENTITY_KINDS and k not in extras:
                    extras.append(k)
        except Exception:
            pass
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        for k in _load_plugin_file(abs_path)["entity_kinds"]:
            if k not in BUILTIN_ENTITY_KINDS and k not in extras:
                extras.append(k)
    return list(BUILTIN_ENTITY_KINDS) + sorted(extras)


def load_plugin_validators(root=None):
    """Return list of (plugin_rel_path, validator_fn) declared by active plugins."""
    base, rels = _declared_plugin_paths(root)
    out = []
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        for fn in _load_plugin_file(abs_path)["validators"]:
            out.append((rel, fn))
    return out


def plugin_info(root=None):
    """Return summary of loaded plugins for discover/schema introspection."""
    base, rels = _declared_plugin_paths(root)
    out = []
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        bundle = _load_plugin_file(abs_path)
        entry = {"path": rel, "renderers": sorted(bundle["renderers"].keys())}
        if bundle["entity_kinds"]:
            entry["entity_kinds"] = sorted(bundle["entity_kinds"])
        if bundle.get("evidence_kinds"):
            entry["evidence_kinds"] = list(bundle["evidence_kinds"])
        if bundle.get("prompts"):
            entry["prompts"] = [p["name"] for p in bundle["prompts"]]
        if bundle["validators"]:
            entry["validators"] = [getattr(fn, "__name__", "validator") for fn in bundle["validators"]]
        if bundle.get("invariants"):
            entry["invariants"] = [str(r.get("id") or f"inv_{i}") for i, r in enumerate(bundle["invariants"])]
        out.append(entry)
    return out


# ---------------------------------------------------------------- declarative cross-field invariants

_MIXED_FRAC_RE = re.compile(r"(?<!\d)(\d+)\s*-\s*(\d+)\s*/\s*(\d+)")
_SIMPLE_FRAC_RE = re.compile(r"(?<!\d)(\d+)\s*/\s*(\d+)")
_FLOAT_RE = re.compile(r"-?\d+(?:\.\d+)?")


def _extract_number(val, pattern=None, zero_words=None):
    """Extract a float from a numeric value or string (supporting regex capture, mixed fractions like '1-1/2 in', or zero words like 'none')."""
    if isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    if not isinstance(val, str):
        return None
    s = val.strip()
    if zero_words:
        low = s.lower()
        for zw in zero_words:
            if str(zw).lower() in low:
                return 0.0
    if pattern:
        m = re.search(pattern, s)
        if not m:
            return None
        s = m.group(1) if m.lastindex else m.group(0)
    m_mix = _MIXED_FRAC_RE.search(s)
    if m_mix:
        w, n, d = int(m_mix.group(1)), int(m_mix.group(2)), int(m_mix.group(3))
        return w + (n / d) if d else None
    m_fr = _SIMPLE_FRAC_RE.search(s)
    if m_fr:
        n, d = int(m_fr.group(1)), int(m_fr.group(2))
        return (n / d) if d else None
    m_num = _FLOAT_RE.search(s)
    if m_num:
        return float(m_num.group(0))
    return None


def _eval_predicate(data, pred):
    """Evaluate a declarative predicate dict against an entity data dict. Returns (passed: bool, detail: str)."""
    if not isinstance(pred, dict):
        return False, "invalid predicate (expected dict)"
    if "all" in pred:
        fails = []
        for sub in pred["all"]:
            ok, detail = _eval_predicate(data, sub)
            if not ok:
                fails.append(detail)
        return (len(fails) == 0), "; ".join(fails)
    if "any" in pred:
        fails = []
        for sub in pred["any"]:
            ok, detail = _eval_predicate(data, sub)
            if ok:
                return True, ""
            fails.append(detail)
        return False, "none matched (" + "; ".join(fails) + ")"
    if "not" in pred:
        ok, _ = _eval_predicate(data, pred["not"])
        return (not ok), "negated predicate matched"

    path = pred.get("path")
    op = pred.get("op", "eq")
    actual = core._get_path(data, path) if path else None
    has_ref = "ref_path" in pred
    expected = core._get_path(data, pred["ref_path"]) if has_ref else pred.get("value")
    rhs_label = f"{pred['ref_path']}={expected!r}" if has_ref else repr(expected)

    if op == "exists":
        ok = actual is not None
        return ok, "" if ok else f"{path} is missing/null"
    if op == "not_exists":
        ok = actual is None
        return ok, "" if ok else f"{path}={actual!r} expected absent"
    if op == "matches_number":
        tol = float(pred.get("tolerance", 1e-6))
        zwords = pred.get("zero_words") or ["none", "omitted", "n/a"]
        lhs_n = _extract_number(actual, pattern=pred.get("pattern"), zero_words=zwords)
        rhs_n = _extract_number(expected, pattern=pred.get("ref_pattern"), zero_words=zwords)
        if lhs_n is None or rhs_n is None:
            return False, f"{path}={actual!r} (parsed={lhs_n}) does not match numeric {rhs_label} (parsed={rhs_n})"
        ok = abs(lhs_n - rhs_n) <= tol
        return ok, "" if ok else f"{path}={actual!r} ({lhs_n}) != {rhs_label} ({rhs_n}, tol={tol})"
    if op == "eq":
        tol = pred.get("tolerance")
        if tol is not None and isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
            ok = abs(float(actual) - float(expected)) <= float(tol)
        else:
            ok = actual == expected
        return ok, "" if ok else f"{path}={actual!r} != {rhs_label}"
    if op == "ne":
        ok = actual != expected
        return ok, "" if ok else f"{path}={actual!r} == {rhs_label} (expected !=)"
    if op in ("lt", "lte", "gt", "gte"):
        if not isinstance(actual, (int, float)) or not isinstance(expected, (int, float)):
            return False, f"{path}={actual!r} vs {rhs_label}: non-numeric comparison for '{op}'"
        a_f, e_f = float(actual), float(expected)
        ok = (a_f < e_f) if op == "lt" else (a_f <= e_f) if op == "lte" else (a_f > e_f) if op == "gt" else (a_f >= e_f)
        return ok, "" if ok else f"{path}={actual!r} failed {op} {rhs_label}"
    if op == "contains":
        ok = isinstance(actual, str) and str(expected) in actual
        return ok, "" if ok else f"{path}={actual!r} does not contain {rhs_label}"
    if op == "not_contains":
        ok = not (isinstance(actual, str) and str(expected) in actual)
        return ok, "" if ok else f"{path}={actual!r} contains forbidden {rhs_label}"
    if op == "regex":
        ok = isinstance(actual, str) and bool(re.search(str(expected), actual))
        return ok, "" if ok else f"{path}={actual!r} does not match regex {expected!r}"
    if op == "in":
        ok = isinstance(expected, (list, tuple, set)) and actual in expected
        return ok, "" if ok else f"{path}={actual!r} not in {expected!r}"
    if op == "not_in":
        ok = not (isinstance(expected, (list, tuple, set)) and actual in expected)
        return ok, "" if ok else f"{path}={actual!r} in forbidden {expected!r}"
    return False, f"unknown invariant operator '{op}'"


def load_invariants(root=None):
    """Return list of (source_label, rule_dict) from manifest.json 'invariants' and plugin INVARIANTS."""
    base, m = _read_manifest_for(root)
    out = []
    raw_man = m.get("invariants") or []
    if not isinstance(raw_man, list):
        raise SotError("manifest.json: 'invariants' must be a list of rule dicts")
    for rule in raw_man:
        if not isinstance(rule, dict):
            raise SotError("manifest.json: each invariant entry must be a dict")
        out.append(("manifest.json", rule))
    _, rels = _declared_plugin_paths(root)
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        for rule in _load_plugin_file(abs_path).get("invariants", []):
            out.append((rel, rule))
    return out


def _active_input_set_ids(st):
    active = {b["input_set"] for b in st["bindings"].values() if not b.get("retired") and b.get("input_set") in st["input_sets"]}
    def_set = core.default_input_set(st)
    if def_set and def_set in st["input_sets"]:
        active.add(def_set)
    return sorted(active)


def evaluate_invariants(st, only_input_sets=None, root=None):
    """Evaluate all declarative cross-field invariants against st. Returns list of (severity, message)."""
    rules = load_invariants(root)
    if not rules:
        return []
    active_sets = _active_input_set_ids(st)
    all_sets = sorted(st["input_sets"].keys())
    snap_cache = {}

    def _get_snap(sid):
        if sid not in snap_cache:
            snap_cache[sid] = core.resolve_head(st) if sid == "@head" else core.resolve(st, sid)
        return snap_cache[sid]

    findings = []
    for src, rule in rules:
        rid = str(rule.get("id") or "unnamed_invariant")
        sev = "warning" if rule.get("severity") == "warning" else "error"
        target_eid = rule.get("entity_id")
        target_kind = rule.get("entity_kind")
        when_pred = rule.get("when")
        assert_pred = rule.get("assert")
        if not assert_pred:
            continue
        scope = rule.get("input_sets", "active")
        if only_input_sets is not None:
            target_sets = [s for s in only_input_sets if s == "@head" or s in st["input_sets"]]
        elif scope == "active":
            target_sets = active_sets
        elif scope == "all":
            target_sets = all_sets
        elif scope == "head":
            target_sets = [None]
        elif isinstance(scope, list):
            target_sets = [s for s in scope if s in st["input_sets"]]
        else:
            target_sets = active_sets

        for sid in target_sets:
            if sid is None:
                ents = st["entities"]
                ctx_label = "@head"
            else:
                try:
                    ents = _get_snap(sid)["entities"]
                except SotError:
                    continue
                ctx_label = sid
            for eid, e in sorted(ents.items()):
                if target_eid and eid != target_eid:
                    continue
                if target_kind and e.get("kind") != target_kind:
                    continue
                data = e.get("data") or {}
                if when_pred:
                    w_ok, _ = _eval_predicate(data, when_pred)
                    if not w_ok:
                        continue
                ok, detail = _eval_predicate(data, assert_pred)
                if not ok:
                    desc = f" ({rule['description']})" if rule.get("description") else ""
                    findings.append((sev, f"invariant {rid} [{src}] on {eid}@{ctx_label}: {detail}{desc}"))
    return findings
