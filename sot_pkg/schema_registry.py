"""Code-side event schema registry keyed by manifest schema_version (no per-store event.schema.json copy)."""
import copy
import json
import os

from . import core

GOVERNED_READS_SCHEMA_VERSION = "3.2"
CALC_QUAL_SCHEMA_VERSION = "3.3"
CURRENT_V3_SCHEMA_VERSION = CALC_QUAL_SCHEMA_VERSION
DEFAULT_LEGACY_SCHEMA_VERSION = "2.0"
DEFAULT_V3_SCHEMA_VERSION = "3.0"

KNOWN_SCHEMA_VERSIONS = frozenset({"1.0", "2.0", "3.0", "3.1", "3.2", "3.3"})

_ENGINE_EVENT_SCHEMA_CACHE = None


def engine_root_dir():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def engine_schemas_dir():
    return os.path.join(engine_root_dir(), "schemas")


def get_store_schema_version(mdoc=None, root=None):
    """Read schema_version from manifest.json (defaults by v3_enabled flag if absent)."""
    if not isinstance(mdoc, dict):
        mp = os.path.join(root or core.ROOT, "manifest.json")
        if os.path.isfile(mp):
            try:
                mdoc = core.read_json(mp)
            except Exception:
                mdoc = {}
        else:
            mdoc = {}
    sv = mdoc.get("schema_version")
    if isinstance(sv, str) and sv.strip():
        return sv.strip()
    if mdoc.get("v3_enabled"):
        return DEFAULT_V3_SCHEMA_VERSION
    return DEFAULT_LEGACY_SCHEMA_VERSION


def _load_canonical_event_schema_template():
    global _ENGINE_EVENT_SCHEMA_CACHE
    if _ENGINE_EVENT_SCHEMA_CACHE is None:
        spath = os.path.join(engine_schemas_dir(), "event.schema.json")
        if not os.path.isfile(spath):
            return None
        _ENGINE_EVENT_SCHEMA_CACHE = core.read_json(spath)
    return copy.deepcopy(_ENGINE_EVENT_SCHEMA_CACHE)


def load_event_schema(mdoc=None, root=None, roles=None, layers=None, entity_kinds=None):
    """Load the event schema from the code's schema registry, keyed by manifest schema_version.

    Never reads a stale per-store schemas/event.schema.json copy, so legacy v3.1.0 stores
    validate against the engine's canonical event schema and reach INV-23.not_migrated /
    INV-23.migration_requires_authority cleanly instead of GATE.schema_validation_failed.
    """
    from .schema_check import apply_store_vocabulary

    tpl = _load_canonical_event_schema_template()
    if tpl is None:
        return None
    sv = get_store_schema_version(mdoc=mdoc, root=root)
    tpl["x-registry-schema-version"] = sv
    return apply_store_vocabulary(tpl, roles=roles, layers=layers, entity_kinds=entity_kinds)


def record_schema_upgrade(root=None, new_version=GOVERNED_READS_SCHEMA_VERSION):
    """Record a schema_version upgrade in manifest.json and remove any legacy per-store event.schema.json copy."""
    target = os.path.abspath(root or core.ROOT)
    mp = os.path.join(target, "manifest.json")
    prev_ver = get_store_schema_version(root=target)
    if os.path.isfile(mp):
        try:
            mdoc = core.read_json(mp)
        except Exception:
            mdoc = {}
        if isinstance(mdoc, dict):
            mdoc["schema_version"] = str(new_version)
            schemas = mdoc.get("schemas")
            if isinstance(schemas, list):
                mdoc["schemas"] = [s for s in schemas if s != "schemas/event.schema.json"]
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(mdoc, f, indent=2, ensure_ascii=False)
                f.write("\n")
    # Remove stale per-store copy of event.schema.json (never delete the engine repo's own schema)
    if os.path.abspath(target) != os.path.abspath(engine_root_dir()):
        legacy_copy = os.path.join(target, "schemas", "event.schema.json")
        if os.path.isfile(legacy_copy):
            try:
                os.remove(legacy_copy)
            except OSError:
                pass
    return {"previous_schema_version": prev_ver, "schema_version": str(new_version)}
