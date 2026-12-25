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

    bundle = {"renderers": renderers, "entity_kinds": entity_kinds, "validators": validators}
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


def available_entity_kinds(root=None):
    """Return builtin entity kinds + manifest-declared plugin ENTITY_KINDS."""
    base, rels = _declared_plugin_paths(root)
    extras = []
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
        if bundle["validators"]:
            entry["validators"] = [getattr(fn, "__name__", "validator") for fn in bundle["validators"]]
        out.append(entry)
    return out
