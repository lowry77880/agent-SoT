"""Declarative domain plugin & view-renderer registry for the SoT engine.

Keeps sot_pkg/ 100% domain-agnostic. Domain stores declare renderer plugins in
manifest.json under "plugins": ["domain_plugins/house_renderers.py", ...].
Each plugin module exports:
    RENDERERS = {
        "<renderer_name>": {
            "markdown": fn(st, snap, vs) -> list[str],
            "json": fn(st, snap, vs, base) -> dict,   # optional
        },
        ...
    }
"""
import importlib.util
import os

from . import core
from .core import SotError, read_json

BUILTIN_RENDERERS = [
    "agent_brief",
    "requirements",
    "status_board",
    "assumptions",
    "schedule",
    "staleness",
]

_MODULE_CACHE = {}  # (abs_path, mtime_ns) -> dict[str, dict]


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
    raw = getattr(mod, "RENDERERS", None)
    if raw is None:
        raw = {}
    if not isinstance(raw, dict):
        raise SotError(f"plugin '{abs_path}': RENDERERS must be a dict")
    normalized = {k: _normalize_renderer_entry(k, v) for k, v in raw.items()}
    # Evict older mtimes for same path
    for old_k in [k for k in _MODULE_CACHE if k[0] == abs_path]:
        del _MODULE_CACHE[old_k]
    _MODULE_CACHE[key] = normalized
    return normalized


def _declared_plugin_paths(root=None):
    base = os.path.abspath(root) if root else core.ROOT
    mpath = os.path.join(base, "manifest.json")
    if not os.path.isfile(mpath):
        return base, []
    try:
        m = read_json(mpath)
    except Exception:
        return base, []
    plugins = m.get("plugins") or []
    if not isinstance(plugins, list):
        raise SotError("manifest.json: 'plugins' must be a list of relative paths")
    return base, [str(p) for p in plugins]


def load_plugin_renderers(root=None):
    """Return merged {renderer_name: {'markdown': fn, 'json': fn|None}} for root."""
    base, rels = _declared_plugin_paths(root)
    merged = {}
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        merged.update(_load_plugin_file(abs_path))
    return merged


def available_renderers(root=None):
    """Return builtin renderers + manifest-declared plugin renderers."""
    plugin_r = load_plugin_renderers(root)
    extras = sorted(r for r in plugin_r if r not in BUILTIN_RENDERERS)
    return list(BUILTIN_RENDERERS) + extras


def get_plugin_renderer(name, root=None):
    """Look up a plugin renderer entry by name, or None."""
    return load_plugin_renderers(root).get(name)


def plugin_info(root=None):
    """Return summary of loaded plugins for discover/schema introspection."""
    base, rels = _declared_plugin_paths(root)
    out = []
    for rel in rels:
        abs_path = os.path.normpath(os.path.join(base, rel))
        r = _load_plugin_file(abs_path)
        out.append({"path": rel, "renderers": sorted(r.keys())})
    return out
