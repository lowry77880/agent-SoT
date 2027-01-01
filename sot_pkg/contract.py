"""Self-describing MCP tool and event payload schema contract.

Split out of sot_pkg/schema_check.py in Cycle 36; re-exported by sot_pkg.schema_check and sot.py.
"""
import os; from .mcp_parity import building_tools as _building_tools

from . import core
from .core import EVENT_TYPES, STATUSES, SotError, manifest, read_json, store_code_layers, store_layers, store_roles
from .plugins import available_entity_kinds, available_renderers, get_calcs_dir, plugin_info; from .provenance import CANONICAL_FIELD_PROVENANCE_SCHEMA
from .schema_check import _resolve_ref, _schema_dir

__all__ = [
    "build_event_payload_schemas",
    "build_mcp_tools",
    "get_schema_contract",
    "_mcp_surface",
]


def build_event_payload_schemas():
    """Extract discriminated per-event payload schemas directly from schemas/event.schema.json."""
    from .schema_check import load_store_schema
    doc = load_store_schema("event.schema.json")
    out = {}
    if doc is not None:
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


@_building_tools
def build_mcp_tools():
    """Return MCP-compatible tool descriptors for all agent contract operations."""
    role_prop = {"type": "string", "minLength": 1, "description": "Acting role (validated against the store role registry and policy in the gate)."}
    status_prop = {"type": "string", "enum": STATUSES}
    sim_schema = {"type": "object", "description": "Simulate change-set patch (see schemas/simulate.schema.json)."}
    sim_path = os.path.join(_schema_dir(), "simulate.schema.json")
    if os.path.isfile(sim_path):
        try:
            from .schema_check import load_store_schema
            sim_schema = load_store_schema("simulate.schema.json")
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
                    "full_provenance": {"type": "boolean", "default": False, "description": "Include full field_provenance maps on changed entities (default: provenance_kinds only)."},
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
                    "input_set": {"type": "string", "default": "@head", "description": "Named input set, 'default', or '@head' (default: '@head' for latest entity versions)."},
                    "normalized": {"type": "boolean", "default": False, "description": "Include derived normalized_si map alongside source-fidelity quantities."},
                    "read_mode": {"type": "string", "description": "Governed reads mode: 'governing', 'head', or 'baseline:<id>'."}, "compact": {"type": "boolean", "default": False}, "role": role_prop, "purpose": {"type": "string", "minLength": 1},
                },
            },
        },
        {
            "name": "query",
            "description": "Structured JSON query over store object classes (entity, binding, issue, input_set) with filtering and field projection.",
            "cli_usage": "python3 sot.py query --kind entity|binding|issue|input_set [-s <set|default|@head>] [--status <S>] [--id-prefix <P>] [--where k=v] [--active-only] [--fields f1,f2] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["kind"],
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": ["entity", "binding", "issue", "input_set"],
                        "description": "Store object class to query ('entity', 'binding', 'issue', or 'input_set'). To filter by a custom manifest entity_kind (e.g., 'service', 'runbook'), pass kind='entity' with where=['kind=service'] or id_prefix='service.'.",
                    },
                    "input_set": {"type": "string", "description": "Named input set, 'default', or '@head' (defaults to '@head' for entities)."},
                    "status": status_prop,
                    "id_prefix": {"type": "string", "description": "Filter records whose id starts with this prefix (e.g., 'service.')."},
                    "where": {"type": "array", "items": {"type": "string"}, "description": "Repeatable predicate filters (e.g., 'kind=service', 'data.rpo_seconds<=60')."},
                    "active_only": {"type": "boolean", "default": False, "description": "Exclude retired bindings, resolved issues, or historical input sets."},
                    "fields": {"type": "array", "items": {"type": "string"}, "description": "Comma-separated field names or dotted paths to project."},
                    "read_mode": {"type": "string", "description": "Governed reads mode: 'governing', 'head', or 'baseline:<id>'."}, "compact": {"type": "boolean", "default": False}, "role": role_prop, "purpose": {"type": "string"}, "json": {"type": "boolean", "default": True},
                },
            },
        },
        {
            "name": "propose",
            "description": "Append a schema-validated event (entity create/revise, decision, issue, status change, input_set, view, etc.) to events/events.jsonl.",
            "cli_usage": "python3 sot.py propose --type <t> --subject <id> --role <r> --rationale <why> [--data <json>] [--evidence <k:ref>] [--dry-run]",
            "inputSchema": {
                "type": "object",
                "required": ["role"], "anyOf": [{"required": ["type", "subject", "rationale"]}, {"required": ["batch"]}],
                "properties": {
                    "batch": {"type": "array", "minItems": 1, "items": {"type": "object"}, "description": "Atomic ordered batch of proposal objects. Each item passes through the full propose gate; all events are written or none are. tx_id is the shared idempotency prefix."},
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
                    "field_provenance": CANONICAL_FIELD_PROVENANCE_SCHEMA,
                    "unset": {"type": "string", "description": "Comma-separated data keys to delete on entity.revised (null-tombstone; also removes orphaned field_provenance)."},
                    "evidence": {"type": "array", "items": {"type": "string"}, "description": "List of 'kind:ref' evidence strings (required non-empty when strict=true)."},
                    "parents": {"type": "array", "items": {"type": "string"}},
                    "inherit_bindings": {"type": "boolean", "default": False},
                    "expected_head": {"type": "string", "minLength": 8, "description": "Optimistic concurrency guard: expected log_head hash (or >=8-char prefix)."},
                    "expected_subject_version": {"type": "integer", "minimum": 0, "description": "Single-subject CAS guard: expected current version of subject (0 = must not exist). CLI: --expected-subject-version / --expected-version / --if-match <int>."},
                    "expected_version": {"type": "integer", "minimum": 0, "description": "Alias for expected_subject_version."},
                    "if_match": {"type": "integer", "minimum": 0, "description": "Alias for expected_subject_version."},
                    "strict": {"type": "boolean", "default": False, "description": "Reject empty evidence list when true."},
                    "respect_leases": {"type": "boolean", "default": False, "description": "Fail closed if another actor holds an active lease on the target subject."},
                    "tx_id": {"type": "string", "description": "Client idempotency key for retried writes."},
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
                    "tool_version": {"type": "string", "minLength": 1}, "calculator_id": {"type": "string"}, "calculator_version": {"type": "string"}, "code_sha256": {"type": "string"}, "calc_inputs": {"type": "object"},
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
                    "verify_artifacts": {"type": "boolean", "default": False},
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
            "cli_usage": "python3 sot.py release --subject <id> [--role <r>] [--actor <a>] [--force] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["subject"],
                "properties": {
                    "subject": {"type": "string"},
                    "role": role_prop,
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
            "description": "Verify (digest, per-event hash, seq, prev_hash continuity, strict validation) and fast-forward the log with a delta; idempotent on overlap, exit 3 delta_conflict on divergence (or conservatively rebase disjoint entity edits with rebase=true).",
            "cli_usage": "python3 sot.py import-delta --delta <file|JSON|-> [--dry-run] [--rebase]",
            "inputSchema": {
                "type": "object",
                "required": ["delta"],
                "properties": {
                    "delta": {"type": "string", "description": "Delta file path or inline JSON string."},
                    "dry_run": {"type": "boolean", "default": False},
                    "rebase": {"type": "boolean", "default": False, "description": "Conservatively rebase provably disjoint local entity edits onto remote delta; fails closed (exit 3 rebase_conflict) on overlap or global edits."},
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
            "name": "baseline",
            "description": "Freeze a named baseline (seq + state_hash + optional change control), list baselines, or inspect drift since a baseline.",
            "cli_usage": "python3 sot.py baseline create|list|drift ...",
            "inputSchema": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {"enum": ["create", "list", "drift"]},
                    "id": {"type": "string", "description": "Baseline ID (required for create/drift)."},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "input_set": {"type": "string"},
                    "change_control": {"enum": ["off", "warn", "enforce"]},
                    "kinds": {"type": "string", "description": "Comma-separated controlled entity kinds."},
                    "fields": {"type": "string", "description": "Comma-separated controlled field patterns."},
                    "expected_head": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "cr",
            "description": "Manage Change Requests (CRs): create, assess (auto-computes impact analysis), transition lifecycle status, or list.",
            "cli_usage": "python3 sot.py cr create|assess|transition|list ...",
            "inputSchema": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {"enum": ["create", "assess", "transition", "list"]},
                    "id": {"type": "string", "description": "Change request ID (required for create/assess/transition)."},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "title": {"type": "string"},
                    "targets": {"type": "string", "description": "Comma-separated affected subject IDs (for create)."},
                    "to": {"enum": ["proposed", "assessed", "approved", "rejected", "implemented", "verified", "closed"]},
                    "status": {"type": "string", "description": "Filter by status (for list)."},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "approve",
            "description": "Record an authority-checked approval, rejection, waiver, or conditional sign-off on an entity, CR, requirement, or baseline.",
            "cli_usage": "python3 sot.py approve <subject> --role <role> --decision approved|rejected|waived|conditional --rationale <text>",
            "inputSchema": {
                "type": "object",
                "required": ["subject", "role", "rationale"],
                "properties": {
                    "subject": {"type": "string"},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "decision": {"enum": ["approved", "rejected", "waived", "conditional"], "default": "approved"},
                    "rationale": {"type": "string"},
                    "scope": {"type": "string"},
                    "conditions": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "impact",
            "description": "Compute downstream impact analysis for a subject: dependent requirements, calc bindings, derived fields, referencing entities, open conflicts/issues, and frozen baselines.",
            "cli_usage": "python3 sot.py impact <subject> [--field <f1,f2>] [--json]",
            "inputSchema": {
                "type": "object",
                "required": ["subject"],
                "properties": {
                    "subject": {"type": "string"},
                    "field": {"type": "string"},
                    "role": {"type": "string"},
                },
            },
        },
        {
            "name": "confirm-suspect",
            "description": "Re-confirm a suspect value, requirement allocation, or verification against a new upstream document revision or requirement version.",
            "cli_usage": "python3 sot.py confirm-suspect <subject> --source <id> --revision <rev> [--field <f>] --role <role> --rationale <text>",
            "inputSchema": {
                "type": "object",
                "required": ["subject", "source", "revision", "role", "rationale"],
                "properties": {
                    "subject": {"type": "string"},
                    "source": {"type": "string"},
                    "revision": {"type": "string"},
                    "field": {"type": "string"},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "waiver",
            "description": "Manage scoped requirement waivers (grant, close, list) with pinned calculation basis, linked conditions, expiry, and residual risk.",
            "cli_usage": "python3 sot.py waiver grant|close|list ...",
            "inputSchema": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {"type": "string", "enum": ["grant", "close", "list"]},
                    "id": {"type": "string"},
                    "requirement": {"type": "string"},
                    "targets": {"type": ["array", "string"]},
                    "subject": {"type": "string"},
                    "field": {"type": "string"},
                    "cases": {"type": ["array", "string"]},
                    "basis": {"type": "object"},
                    "conditions": {"type": ["array", "string"]},
                    "text_conditions": {"type": ["array", "string"]},
                    "residual_risk": {"type": "string"},
                    "expires_at": {"type": "string"},
                    "review_by": {"type": "string"},
                    "requested_by": {"type": "string"},
                    "approval_ref": {"type": "string"},
                    "fixing_cr": {"type": "string"},
                    "eval_time": {"type": "string"},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
        {
            "name": "schema",
            "description": "Self-describing machine/MCP tool contract and discriminated per-event payload schemas (compact summary by default; pass full=true for full dump).",
            "cli_usage": "python3 sot.py schema [--op <op> | --event <type> | --full] [--json]",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "op": {"type": "string", "description": "Return MCP tool descriptor for one operation."},
                    "event": {"type": "string", "enum": EVENT_TYPES, "description": "Return discriminated payload schema for one event type."},
                    "full": {"type": "boolean", "default": False, "description": "Return full schema dump instead of compact summary index."},
                    "json": {"type": "boolean", "default": True},
                },
            },
        },
        {"name": "define-unit", "description": "Extend the store's governed unit table via a unit.defined event.",
         "cli_usage": "python3 sot.py define-unit <unit> --dimension <dim> --scale <factor> --role <r> --rationale <why>",
         "inputSchema": {"type": "object", "required": ["unit", "dimension", "scale", "role", "rationale"], "properties": {
             "unit": {"type": "string", "minLength": 1}, "dimension": {"type": "string", "minLength": 1},
             "scale": {"type": "number", "exclusiveMinimum": 0}, "si_unit": {"type": "string"},
             "offset": {"type": "number", "default": 0.0}, "kind": {"type": "string", "enum": ["linear", "absolute", "delta"], "default": "linear"},
             "ref": {"type": "string", "enum": ["gauge", "absolute"]}, "aliases": {"type": "string"},
             "role": role_prop, "actor": {"type": "string"}, "rationale": {"type": "string", "minLength": 1},
             "dry_run": {"type": "boolean", "default": False}}}},
        {"name": "migrate-units", "description": "Upgrade legacy bare numbers on dimensioned fields using schema default_unit (origin='inferred').",
         "cli_usage": "python3 sot.py migrate-units [--entity <id>] --role <r> [--rationale <why>] [--dry-run]",
         "inputSchema": {"type": "object", "required": ["role"], "properties": {
             "entity": {"type": "string"}, "role": role_prop, "actor": {"type": "string"},
             "rationale": {"type": "string"}, "dry_run": {"type": "boolean", "default": False}}}},
        *__import__("sot_pkg.cli_lifecycle", fromlist=["build_lifecycle_mcp_tools"]).build_lifecycle_mcp_tools(role_prop),
        *__import__("sot_pkg.cli_artifacts", fromlist=["artifact_mcp_tools"]).artifact_mcp_tools(),
        *__import__("sot_pkg.cli_review", fromlist=["build_review_mcp_tools"]).build_review_mcp_tools(role_prop),
        *(__import__("sot_pkg.pid_mcp", fromlist=["build_v3_slice2_mcp_tools"]).build_v3_slice2_mcp_tools(role_prop) + __import__("sot_pkg.phase3_mcp", fromlist=["build_v3_phase3_mcp_tools"]).build_v3_phase3_mcp_tools(role_prop) if __import__("sot_pkg.v3_registry", fromlist=["is_v3_store"]).is_v3_store(None, manifest() if os.path.isfile(os.path.join(core.ROOT, "manifest.json")) else None) else []),
    ]


def get_schema_contract(op=None, event_type=None, full=True):
    """Build compact summary, filtered, or full self-describing MCP tool + event payload schema contract."""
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
    gov_cap = None
    try:
        from .core import cached_state
        from .governance import governance_summary
        gov_cap = governance_summary(cached_state(), m)
    except Exception:
        gov_cap = None
    caps = {
        "calcs_dir": calcs_dir_rel,
        "entity_kinds": available_entity_kinds(),
        "roles": store_roles(include_system=False),
        "requirement_layers": store_layers(),
        "floor_layers": sorted(store_code_layers()),
        "renderers": available_renderers(),
        "plugins": plugin_info(),
    }
    if gov_cap is not None:
        caps["governance"] = gov_cap
    if full:
        caps["quantity_format"] = "{v, unit, tol?, unc?, case?, atm_ref?}"; caps["stage_format"] = "{governing, stages: {stage: val_or_qty}}"; caps["temporal"] = ["effective_at", "effective_until", "--as-of", "--effective-at"]
    if not full:
        from .v3_registry import V3_ENTITY_KINDS, V3_EVENT_TYPES, is_v3_store; _v3 = is_v3_store(None, m)
        ev_index = list(ev_schemas.keys()) if _v3 else [e for e in ev_schemas.keys() if e not in V3_EVENT_TYPES]
        if not _v3: caps["entity_kinds"] = [k for k in caps["entity_kinds"] if k not in V3_ENTITY_KINDS]
        return {
            "schema_version": "mcp-tool-contract/1.0",
            "mode": "summary",
            "store_version": m.get("version"),
            "store_name": m.get("name"),
            "hint": "--full",
            "ops": [t["name"] for t in tools],
            "events": ev_index,
            "store_capabilities": {
                **caps,
                **({"governance": {k: v for k, v in caps["governance"].items() if v not in ("off", [], None)}} if "governance" in caps else {}),
                "plugins": [{"path": pl["path"]} for pl in caps["plugins"]],
            },
        }
    return {
        "schema_version": "mcp-tool-contract/1.0",
        "mode": "full",
        "store_version": m.get("version"),
        "store_name": m.get("name"),
        "store_capabilities": caps,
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
