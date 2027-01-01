"""CLI command handlers and argparse entrypoint for agent-SoT."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

from . import core
from .core import (
    BUILTIN_RENDERERS,
    EVENT_TYPES,
    OPS5,
    PERMISSIONS,
    RENDERERS,
    GENERIC_ROLES,
    ROLES,
    STATUSES,
    HeadConflictError,
    LeaseConflictError,
    SchemaValidationError,
    SubjectConflictError,
    SotError,
    acquire_lease,
    enforce_leases,
    lease_diagnostics,
    respect_leases_enabled,
    export_bundle,
    import_bundle,
    list_leases,
    release_lease,
    _find_any,
    check_expected_head,
    check_expected_subject_versions,
    check_role,
    compute_delta,
    default_input_set,
    ensure_events,
    ensure_full_bindings,
    filter_warnings_since,
    hydrate_binding,
    cached_state,
    clear_snapshot,
    seal_checkpoint,
    snapshot_path,
    verify_checkpoints,
    write_snapshot,
    load_events,
    manifest,
    now_iso,
    open_issues,
    read_json,
    replay,
    resolve,
    resolve_head,
    resolved_issues,
    seal,
    set_root,
    sha,
    short,
    state_head,
)
from .schema_check import (
    append_event,
    append_events_batch,
    get_schema_contract,
    validate,
    validate_event_schema,
)
from .calcs_dag import (
    _run_level_parallel,
    _topo_levels_bindings,
    _topo_sort_bindings,
    binding_state,
    calc_dependencies,
    build_inherited_binding_events,
    run_simulate,
    select_inputs,
)
from .plugins import available_renderers, get_calcs_dir
from .sync import DeltaConflictError, export_delta, import_delta
from .rebase import RebaseConflictError
from .predicates import RequirementViolationError
from .provenance import FieldProvenanceError
from .governance import AuthorityError, ChangeControlError
from .lineage import lineage, render_lineage_md
from .context import context_pack
from .views import (
    _fmt_val,
    _project_summary_parts,
    build_typed_discover_payload,
    compare_sets,
    materialize,
    query_records,
    render,
    write_projection,
)
from .cli_read import _print_delta_text, attach_read_ergonomics_args, cmd_delta, cmd_discover, cmd_read, cmd_query, cmd_schema, cmd_compare, cmd_issues  # noqa: F401
from .cli_write import _evidence, _parents_ok, cmd_propose, cmd_bind_calc, cmd_view, cmd_validate, cmd_resolve, cmd_check_stale, cmd_materialize, cmd_recompute, cmd_simulate, cmd_append, cmd_snapshot, cmd_checkpoint  # noqa: F401
from .cli_quantities import cmd_define_unit, cmd_migrate_units  # noqa: F401
from .cli_lifecycle import attach_temporal_and_stage_args, cmd_may_write, cmd_record_drift, cmd_set_governing, cmd_stage_write, register_lifecycle_subparsers  # noqa: F401
from .stages import StageError; from .temporal import CalibrationError
from .store_init import init_store, cmd_init, upgrade_schemas, cmd_upgrade_schemas  # noqa: F401
from .cli_governance import cmd_baseline, cmd_cr, cmd_approve, cmd_impact, cmd_confirm_suspect, cmd_waiver  # noqa: F401
from .cli_transport import cmd_lease, cmd_release, cmd_export_bundle, cmd_export_delta, cmd_context_pack, cmd_lineage, cmd_import_delta, cmd_sync, cmd_import_bundle, cmd_mcp  # noqa: F401
from .signing import cmd_anchor, cmd_verify  # noqa: F401

from .error_types import classified_cli, emit_error as _emit_error

@classified_cli
def main(argv=None):
    from .cli_v3 import maybe_dispatch_v3; _v3rc = maybe_dispatch_v3(argv)
    if _v3rc is not None: return _v3rc
    ap = argparse.ArgumentParser(prog="sot.py", description="Agent-First Source of Truth — agent contract CLI")
    ap.add_argument("--root", "--store", dest="root", help="Store root directory (overrides SOT_ROOT / default fixture)"); ap.add_argument("--as-of", dest="global_as_of", help="override event timestamp clock (ISO-8601; sets SOT_AS_OF)")
    sp = ap.add_subparsers(dest="cmd", required=True)

    d = sp.add_parser("discover")
    d.add_argument("--role")
    d.add_argument("--since", help="emit compact delta since <evt-id> instead of full orientation")
    d.add_argument("--all", action="store_true", help="include all input sets, bindings, and resolved issues")
    d.add_argument("--json", action="store_true")

    dl = sp.add_parser("delta")
    dl.add_argument("--since", required=True, help="base event_id (e.g. evt-0171); returns changes strictly after it")
    dl.add_argument("--role")
    dl.add_argument("--full-provenance", dest="full_provenance", action="store_true", help="include full field_provenance maps on changed entities")
    dl.add_argument("--json", action="store_true")

    r = sp.add_parser("read")
    r.add_argument("target", nargs="?")
    r.add_argument("--input-set", "-s")
    r.add_argument("--role", default=None)
    r.add_argument("--purpose", default="read")
    r.add_argument("--normalized", action="store_true", help="include derived normalized_si map alongside source-fidelity quantities"); r.add_argument("--read-mode", default=None, help="governed read mode: governing | head | baseline:<id>")
    r.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    q = sp.add_parser("query")
    q.add_argument("--kind", required=True, help="record type (entity|binding|issue|input_set) or an entity kind (e.g. equipment, project, requirement)")
    q.add_argument("--input-set", "-s", help="input set ID, 'default', or '@head'")
    q.add_argument("--status", choices=STATUSES); q.add_argument("--read-mode", default=None, help="governed read mode: governing | head | baseline:<id>")
    q.add_argument("--id-prefix", help="filter records whose id starts with this prefix")
    q.add_argument("--active-only", action="store_true", help="exclude retired bindings, resolved issues, or historical sets")
    q.add_argument("--where", action="append", default=[], help="repeatable predicate path<op>val (ops: =, !=, <, <=, >, >=, ~)")
    q.add_argument("--fields", help="comma-separated field names or dotted paths to project")
    q.add_argument("--role")
    q.add_argument("--purpose")
    q.add_argument("--json", action="store_true", default=True); attach_read_ergonomics_args(r, q)

    sc = sp.add_parser("schema")
    sc.add_argument("--op", help="return MCP tool descriptor for one operation")
    sc.add_argument("--event", help="return discriminated payload schema for one event type")
    sc.add_argument("--full", action="store_true", help="return full schema dump instead of compact summary index")
    sc.add_argument("--role", help="optional acting role")
    sc.add_argument("--json", action="store_true", default=True)

    p = sp.add_parser("propose")
    p.add_argument("--type", required=True)
    p.add_argument("--subject", required=True)
    p.add_argument("--role", required=True)
    p.add_argument("--actor")
    p.add_argument("--rationale", required=True); from .batch_propose import configure_parser as _configure_batch; _configure_batch(p)
    p.add_argument("--status", default=None, help="event status (default: Preliminary)")
    p.add_argument("--input-set", "-s")
    p.add_argument("--kind")
    p.add_argument("--title")
    p.add_argument("--data", dest="data", help="entity/event data JSON string or @file (wrapped into payload.data for entity creation/revision)")
    p.add_argument("--payload", dest="payload", help="full raw event payload JSON string or @file (alternative to --data)")
    p.add_argument("--change-request", "--cr", "--change-order", dest="change_request", help="approved change_request or change_order ID (required under post-baseline change control / handover freeze)")
    p.add_argument("--field-provenance", dest="field_provenance", help="per-field provenance JSON object or @file ({field: {basis: cited|derived|measured|decided|assumed|inherited|projected, sources:[{document,page?,table?,ref?}], competing:[{value,source}], rationale?, decision_ref?}})")
    p.add_argument("--conflict-resolution", dest="conflict_resolution", help="explicit conflict resolution JSON object or @file ({resolved_by, basis, source}) required to resolve an open competing-value conflict")
    p.add_argument("--supersedes-calc", dest="supersedes_calc", action="append", default=None, help="record calc basis on a specified field: '<binding>:<output>' or '<field>=<binding>:<output>'")
    p.add_argument("--posture", choices=["governing", "candidate"], default="governing", help="claim posture (candidate never overwrites governing values)")
    p.add_argument("--unset", help="comma-separated data keys to delete on entity.revised (null-tombstone; also removes orphaned field_provenance)")
    p.add_argument("--evidence", action="append", default=[], help="repeatable evidence as kind:ref (e.g. document:K24-p12), or JSON object/array")
    p.add_argument("--parent", dest="parents", action="append", default=[])
    p.add_argument("--inherit-bindings", action="store_true", help="for input_set.defined with extends: auto-inherit active calc bindings from parent set")
    p.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    p.add_argument("--expected-subject-version", "--expected-version", "--if-match", dest="expected_subject_version", type=int, default=None, help="single-subject CAS guard: expected current version of --subject (0 = must not exist); see simulate --expected-subject-version <subject>=<ver> for multi-subject guards")
    p.add_argument("--strict", action="store_true", help="reject empty evidence list on propose")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")
    p.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    b = sp.add_parser("bind-calc")
    b.add_argument("--id", required=True)
    b.add_argument("--input-set", "-s", required=True)
    b.add_argument("--tool", required=True); b.add_argument("--read-mode", default=None, help="governed read mode pinned on binding: governing | head | baseline:<id>")
    b.add_argument("--tool-version", required=True); b.add_argument("--calculator-id", dest="calculator_id"); b.add_argument("--calculator-version", dest="calculator_version"); b.add_argument("--code-sha256", dest="code_sha256"); b.add_argument("--calc-inputs", dest="calc_inputs"); b.add_argument("--case-set", dest="case_set"); b.add_argument("--envelope-rules", dest="envelope_rules")
    b.add_argument("--purpose")
    b.add_argument("--input", dest="inputs", action="append", default=[], help="input selector: '*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'requirements', 'calc:<binding_id>', or JSON")
    b.add_argument("--expect", dest="expects", action="append", default=[], help="expected input key 'entity_id:field' checked in bound input set (input keys, not output names)")
    b.add_argument("--result", help="JSON string or @file; if omitted, binding is pending")
    b.add_argument("--input-contracts", dest="input_contracts", help="JSON object or @file declaring typed calc input contracts (dimension, kind, unit)")
    b.add_argument("--output-contract", dest="output_contract", help="JSON object or @file declaring typed calc output unit/kind contract")
    b.add_argument("--rebind", action="store_true", help="rebind an existing calc binding to a new input set")
    b.add_argument("--record-run", dest="record_run", action="store_true", help="record a calc.run_recorded event on an existing binding")
    b.add_argument("--role", required=True)
    b.add_argument("--actor")
    b.add_argument("--rationale")
    b.add_argument("--status")
    b.add_argument("--evidence", action="append", default=[])
    b.add_argument("--parent", dest="parents", action="append", default=[])
    b.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    b.add_argument("--expected-subject-version", type=int, default=None, help="subject-level optimistic concurrency guard: expected current history version of --id (0 = new binding)")
    b.add_argument("--dry-run", action="store_true")
    b.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")
    b.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    _view_ps = []
    for vname in ("view", "project"):
        v = sp.add_parser(vname, help="render a live projection of a named input set"); _view_ps.append(v)
        v.add_argument("name")
        v.add_argument("--input-set", "-s")
        v.add_argument("--role")
        v.add_argument("--format", choices=["markdown", "json"])
        v.add_argument("--full", action="store_true", help="with --format json, emit legacy full resolved snapshot")
        v.add_argument("--no-write", action="store_true")

    cm = sp.add_parser("compare")
    cm.add_argument("set_a")
    cm.add_argument("set_b")
    cm.add_argument("--only-shared", action="store_true", help="compare only entities present in both input sets")
    cm.add_argument("--calcs", help="comma-separated engine names or binding IDs to include in calculation_deltas")
    cm.add_argument("--fields", help="comma-separated section names and/or calc metric names to project")
    cm.add_argument("--format", choices=["markdown", "json"], default="markdown")
    cm.add_argument("--json", action="store_true", help="emit JSON output (alias for --format json)")

    rc = sp.add_parser("recompute", help="re-run external calcs under calcs/ for an input set and record calc.run_recorded")
    rc.add_argument("--input-set", "-s", required=True)
    rc.add_argument("--binding", help="optional single binding id to recompute"); rc.add_argument("--read-mode", default=None, help="governed read mode for inputs: governing | head | baseline:<id>")
    rc.add_argument("--role", required=True)
    rc.add_argument("--actor")
    rc.add_argument("--rationale", required=True)
    rc.add_argument("--evidence", action="append")
    rc.add_argument("--status", choices=STATUSES)
    rc.add_argument("--force", action="store_true", help="re-run even if binding is currently fresh")
    rc.add_argument("--jobs", "-j", type=int, default=0, help="parallel calc workers per DAG level (0=auto, 1=sequential)")
    rc.add_argument("--respect-leases", action="store_true", help="fail closed before any calc runs if another actor holds an active lease on a binding to be recomputed (or set SOT_RESPECT_LEASES=1)")
    rc.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    rc.add_argument("--dry-run", action="store_true")
    rc.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    sm = sp.add_parser("simulate", help="transactional in-memory change-set simulation (atomic --commit only if clean)")
    sm.add_argument("--patch", help="JSON file path, inline JSON string, or '-' for stdin")
    sm.add_argument("--role", help="acting role (overrides or supplies patch.role)")
    sm.add_argument("--commit", action="store_true", help="atomically append events only if all checks pass")
    sm.add_argument("--allow-warnings", action="store_true", help="allow commit even if warnings are present")
    sm.add_argument("--jobs", "-j", type=int, default=0, help="parallel calc workers per DAG level (0=auto, 1=sequential)")
    sm.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    sm.add_argument("--expected-subject-version", "--expected-version", "--if-match", dest="expected_subject_versions", action="append", default=[], help="subject-level optimistic concurrency guard '<subject>=<version>' (repeatable)")
    sm.add_argument("--json", action="store_true", help="emit JSON (default)")
    sm.add_argument("--respect-leases", action="store_true", help="fail closed if another actor holds an active lease on a target subject (or set SOT_RESPECT_LEASES=1)")

    vl = sp.add_parser("validate")
    vl.add_argument("--strict", action="store_true", help="exit non-zero if any warnings are present")
    vl.add_argument("--since", help="filter event warnings to events strictly after <evt-id> (full chain still verified)")
    vl.add_argument("--role", help="optional acting role")
    vl.add_argument("--json", action="store_true", help="emit structured JSON validation report")

    rs = sp.add_parser("resolve")
    rs.add_argument("input_set")
    rs.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    cs = sp.add_parser("check-stale")
    cs.add_argument("--input-set", "-s", help="filter to one input set (or 'default')")
    cs.add_argument("--active-only", action="store_true", help="omit retired bindings")
    cs.add_argument("--json", action="store_true", default=False, help="emit JSON output with pinned_freshness and live_freshness")

    sp.add_parser("materialize")
    apn = sp.add_parser("append")
    apn.add_argument("file")
    apn.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash (or >=8-char prefix)")
    apn.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")
    sn = sp.add_parser("snapshot", help="write or clear derived state snapshot checkpoint for O(delta) cold-start")
    sn.add_argument("--clear", action="store_true", help="remove existing derived snapshot checkpoint")
    sn.add_argument("--json", action="store_true", help="emit JSON metadata")
    cp = sp.add_parser("checkpoint", help="seal a verifiable checkpoint.sealed event, rotate log archive, or verify checkpoints")
    cp.add_argument("--rotate", action="store_true", help="rotate prior active log events into events/archive/segment-*.jsonl")
    cp.add_argument("--verify", action="store_true", help="verify full hash chain across archive + active log and all checkpoint state hashes")
    cp.add_argument("--role", default="system", help="acting role for checkpoint event (default: system)")
    cp.add_argument("--actor", help="actor id for checkpoint event")
    cp.add_argument("--rationale", help="rationale for sealing checkpoint")
    cp.add_argument("--expected-head", help="optimistic concurrency guard: expected log_head hash")
    cp.add_argument("--signing-key-file", help="path to HMAC-SHA256 signing key file held outside the store (fallback: $SOT_SIGNING_KEY_FILE or $SOT_SIGNING_KEY)")
    cp.add_argument("--anchor", help="with --verify: external anchor JSON file to verify chain continuity against")
    cp.add_argument("--json", action="store_true", help="emit JSON output")

    anc = sp.add_parser("anchor", help="export a signed external head anchor record outside the store")
    anc_sp = anc.add_subparsers(dest="anchor_cmd", required=True)
    anc_exp = anc_sp.add_parser("export", help="emit a compact head anchor JSON (signed when a signing key is configured)")
    anc_exp.add_argument("--out", help="write anchor JSON to this file path outside the store (default: stdout)")
    anc_exp.add_argument("--signing-key-file", help="path to HMAC-SHA256 signing key file (fallback: $SOT_SIGNING_KEY_FILE or $SOT_SIGNING_KEY)")
    anc_exp.add_argument("--json", action="store_true", help="emit anchor JSON to stdout even when --out is given")

    ver = sp.add_parser("verify", help="verify full hash chain, checkpoint signatures, and optional external anchor")
    ver.add_argument("--anchor", help="path to external anchor JSON file exported via 'anchor export'")
    ver.add_argument("--signing-key-file", help="path to HMAC-SHA256 signing key file (fallback: $SOT_SIGNING_KEY_FILE or $SOT_SIGNING_KEY)")
    ver.add_argument("--json", action="store_true", help="emit JSON output")
    ls = sp.add_parser("lease", help="acquire, renew, or list advisory subject leases (.leases.json)")
    ls.add_argument("--subject", help="subject id to claim or renew")
    ls.add_argument("--role", default=None)
    ls.add_argument("--actor", help="holder/agent identifier")
    ls.add_argument("--ttl", type=int, default=300, help="lease TTL in seconds (default 300)")
    ls.add_argument("--purpose", default="", help="short work-in-progress note")
    ls.add_argument("--force", action="store_true", help="override an existing lease held by another actor")
    ls.add_argument("--list", action="store_true", help="list active leases")
    ls.add_argument("--json", action="store_true")

    rl = sp.add_parser("release", help="release an advisory subject lease")
    rl.add_argument("--subject", required=True)
    rl.add_argument("--role", default=None, help="acting role (enforced by RBAC)")
    rl.add_argument("--actor", help="verify holder matches actor before releasing")
    rl.add_argument("--force", action="store_true")
    rl.add_argument("--json", action="store_true")

    ed = sp.add_parser("export-delta", help="export a self-verifying hash-chained event slice after --since")
    ed.add_argument("--since", help="base event_id, >=8-char hash prefix, or 'last-checkpoint' (spans rotated archives; omit for genesis)")
    ed.add_argument("--out", help="output file path (default stdout)")
    ed.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")
    cpk = sp.add_parser("context-pack", help="token-budgeted, deterministic provenance-linked context pack for one subject")
    cpk.add_argument("subject", nargs="?", help="target subject id (positional or --subject)")
    cpk.add_argument("--subject", dest="subject_opt", help="target subject id (alias for positional subject)")
    cpk.add_argument("--budget", type=int, default=2000, help="token budget (estimate = ceil(json bytes/4))"); cpk.add_argument("--read-mode", default=None, help="governed read mode: governing | head | baseline:<id>")
    cpk.add_argument("--depth", type=int, default=2)
    cpk.add_argument("--max-events", type=int, default=8)
    cpk.add_argument("--since", help="incremental pack: only items changed after <evt|hash|last-checkpoint>")
    cpk.add_argument("--format", choices=["json"], default="json")
    cpk.add_argument("--role")
    cpk.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")
    ln = sp.add_parser("lineage", help="one-op upstream/downstream provenance lineage graph for a subject")
    ln.add_argument("subject")
    ln.add_argument("--depth", type=int, default=2)
    ln.add_argument("--direction", choices=["up", "down", "both"], default="both")
    ln.add_argument("--include-retired", action="store_true")
    ln.add_argument("--no-events", action="store_true")
    ln.add_argument("--since", help="impact preview: lineage nodes changed after <evt|hash|last-checkpoint>")
    ln.add_argument("--format", choices=["json", "md"], default="json")
    ln.add_argument("--role")
    ln.add_argument("--json", action="store_true", help="emit JSON (default)")
    idl = sp.add_parser("import-delta", help="verify and fast-forward (or --rebase disjoint entity edits) with an exported delta")
    idl.add_argument("--delta", help="delta file path, inline JSON, or '-' for stdin")
    idl.add_argument("--dry-run", action="store_true")
    idl.add_argument("--rebase", action="store_true", help="conservatively rebase provably disjoint local entity edits onto remote delta (fails closed on overlap/global edits)")
    idl.add_argument("--json", action="store_true", help="emit JSON (default)")

    sy = sp.add_parser("sync", help="pull/push verified deltas from/to a remote 'mcp --http' peer (fails closed on divergence unless --rebase)")
    sy.add_argument("--pull", metavar="URL", help="fast-forward local log from http://host:port/mcp")
    sy.add_argument("--push", metavar="URL", help="send local events the peer lacks via its import-delta tool")
    sy.add_argument("--token", help="bearer token (default: SOT_MCP_TOKEN)")
    sy.add_argument("--dry-run", action="store_true")
    sy.add_argument("--rebase", action="store_true", help="conservatively rebase provably disjoint local entity edits on divergence (for --pull, or pull-rebase then push for --push)")
    sy.add_argument("--watch", action="store_true", help="with --pull: stay subscribed to sot://delta over SSE and fast-forward on every push (JSON line per pull)")
    sy.add_argument("--max-pulls", type=int, help="--watch: exit after N applied pulls")
    sy.add_argument("--idle-timeout", type=float, help="--watch: exit after this many seconds without a change")
    sy.add_argument("--json", action="store_true", help="emit JSON (default)")

    eb = sp.add_parser("export-bundle", help="export a hash-verified portable .tar.gz store bundle")
    eb.add_argument("--out", required=True, help="output .tar.gz bundle path")
    eb.add_argument("--no-snapshot", action="store_true", help="exclude .state.snapshot.json")
    eb.add_argument("--no-calcs", action="store_true", help="exclude calcs/ directory")
    eb.add_argument("--json", action="store_true")

    ib = sp.add_parser("import-bundle", help="verify and extract a portable .tar.gz store bundle")
    ib.add_argument("--bundle", required=True, help="input .tar.gz bundle path")
    ib.add_argument("--dest", help="destination directory (required unless --verify-only)")
    ib.add_argument("--verify-only", action="store_true", help="verify bundle hashes without extracting")
    ib.add_argument("--overwrite", action="store_true", help="allow extracting into non-empty destination")
    ib.add_argument("--json", action="store_true")

    mcpp = sp.add_parser("mcp", help="run native JSON-RPC 2.0 MCP server (stdio, or --http HOST:PORT with SSE push)")
    mcpp.add_argument("--http", metavar="HOST:PORT", help="serve POST /mcp + GET /mcp/events (SSE) instead of stdio")
    mcpp.add_argument("--token", help="require Authorization: Bearer <token> (default: $SOT_MCP_TOKEN)")
    mcpp.add_argument("--read-only", action="store_true", help="reject mutating tools over HTTP")
    mcpp.add_argument("--allow-origin", action="append", metavar="ORIGIN",
                      help="allowlist a non-loopback browser Origin (repeatable); others get HTTP 403")
    mcpp.add_argument("--session-ttl", type=float, default=1800.0, help="expire HTTP sessions idle this many seconds with no SSE stream")
    mcpp.add_argument("--max-body", type=int, default=1 << 20, help="reject HTTP request bodies above this many bytes (413)")
    mcpp.add_argument("--principals-file", default=argparse.SUPPRESS, help="server-side JSON file mapping bearer tokens to {actor, role} principals (default: $SOT_MCP_PRINCIPALS_FILE)")
    mcpp.add_argument("--audit-log", help="optional JSONL file path for HTTP read/write access audit logging (default: $SOT_MCP_AUDIT_LOG)")
    ini = sp.add_parser("init", help="scaffold a clean zero-domain event-sourced store in <dir>")
    ini.add_argument("dir", help="target directory for the new store")
    ini.add_argument("--name", help="store name (default: directory basename)")
    ini.add_argument("--title", help="human-readable store title")
    ini.add_argument("--domain", default="general", help="domain label recorded in genesis project entity")
    ini.add_argument("--calcs-dir", default="calcs", help="relative directory for external calculators (default: calcs)")
    ini.add_argument("--input-set", default="baseline-v1", help="initial default input set id (default: baseline-v1)")
    ini.add_argument("--role", default="admin", help="acting role for genesis events (default: admin)")
    ini.add_argument("--actor", help="actor id for genesis events")
    ini.add_argument("--force", action="store_true", help="overwrite existing store files if present"); ini.add_argument("--v3", action="store_true", help="enable v3 schema_version 3.0 and v3 governance"); ini.add_argument("--test-mode", dest="test_mode", action="store_true", help="irreversibly declare store-level test mode at genesis (INV-26)")
    ini.add_argument("--json", action="store_true", help="emit JSON metadata")

    iss = sp.add_parser("issues", help="list and filter store issues")
    iss.add_argument("--state", choices=["open", "resolved", "all"], default="open", help="filter by state (default: open)")
    iss.add_argument("--affects", help="filter to issues affecting this entity/binding id")
    iss.add_argument("--severity", help="filter by severity (info, warning, error, blocker)")
    iss.add_argument("--role", help="optional acting role")
    iss.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    lss = sp.add_parser("leases", help="list active advisory leases (alias for lease --list)")
    lss.add_argument("--role", help="optional acting role")
    lss.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")
    blp = sp.add_parser("baseline", help="freeze named baselines and inspect post-baseline drift")
    blsp = blp.add_subparsers(dest="baseline_cmd", required=True)
    blc = blsp.add_parser("create", help="freeze a named baseline referencing seq and state_hash")
    blc.add_argument("id", help="baseline ID (e.g. baseline.feed_v1)")
    blc.add_argument("--role", required=True)
    blc.add_argument("--actor")
    blc.add_argument("--rationale", required=True)
    blc.add_argument("--title")
    blc.add_argument("--description")
    blc.add_argument("--input-set")
    blc.add_argument("--change-control", choices=["off", "warn", "enforce"], help="enable post-baseline change control")
    blc.add_argument("--kinds", help="comma-separated controlled entity kinds (default: *)")
    blc.add_argument("--fields", help="comma-separated controlled field patterns (default: *)")
    blc.add_argument("--subjects", help="comma-separated controlled subject glob patterns (default: *)")
    blc.add_argument("--discipline", help="optional discipline label for composable baselines")
    for _f, _h in (("--freeze-kind", "v3 freeze kind"), ("--required-parties", "CSV signing parties"), ("--bound-sources", "bound doc_id@rev list/JSON")): blc.add_argument(_f, help=_h)
    blc.add_argument("--expected-head")
    blc.add_argument("--dry-run", action="store_true")
    bll = blsp.add_parser("list", help="list frozen baselines")
    bll.add_argument("--json", action="store_true", default=True)
    bld = blsp.add_parser("drift", help="show entity drift since a baseline")
    bld.add_argument("id")
    bld.add_argument("--json", action="store_true", default=True)

    crp = sp.add_parser("cr", help="manage Change Requests (CRs): create, assess, transition, list")
    crsp = crp.add_subparsers(dest="cr_cmd", required=True)
    crc = crsp.add_parser("create", help="propose a new Change Request")
    crc.add_argument("id", help="CR entity ID (e.g. cr.001)")
    crc.add_argument("--role", required=True)
    crc.add_argument("--actor")
    crc.add_argument("--rationale", required=True)
    crc.add_argument("--title")
    crc.add_argument("--targets", required=True, help="comma-separated affected subject IDs")
    crc.add_argument("--fields", help="comma-separated authorized field names/patterns on targets")
    crc.add_argument("--expires-at", help="optional ISO expiry date/timestamp for temporary CRs")
    crc.add_argument("--dry-run", action="store_true")
    cra = crsp.add_parser("assess", help="compute and attach impact analysis to a CR")
    cra.add_argument("id")
    cra.add_argument("--role", required=True)
    cra.add_argument("--actor")
    cra.add_argument("--rationale", required=True)
    cra.add_argument("--dry-run", action="store_true")
    crt = crsp.add_parser("transition", help="advance CR status (proposed->assessed->approved|rejected->implemented->verified->closed)")
    crt.add_argument("id")
    crt.add_argument("--to", required=True)
    crt.add_argument("--role", required=True)
    crt.add_argument("--actor")
    crt.add_argument("--rationale", required=True)
    crt.add_argument("--dry-run", action="store_true")
    crl = crsp.add_parser("list", help="list Change Requests")
    crl.add_argument("--status")
    crl.add_argument("--json", action="store_true", default=True)

    app_p = sp.add_parser("approve", help="record an authority-checked approval/sign-off event")
    app_p.add_argument("subject")
    app_p.add_argument("--role", required=True)
    app_p.add_argument("--actor")
    app_p.add_argument("--decision", default="approved", choices=["approved", "rejected", "waived", "conditional"])
    app_p.add_argument("--rationale", required=True)
    app_p.add_argument("--scope")
    app_p.add_argument("--conditions")
    app_p.add_argument("--dry-run", action="store_true")

    imp_p = sp.add_parser("impact", help="compute downstream impact analysis for a subject")
    imp_p.add_argument("subject", help="subject ID (or comma-separated list)")
    imp_p.add_argument("--field", help="optional comma-separated field filter")
    imp_p.add_argument("--role")
    imp_p.add_argument("--json", action="store_true", default=True)

    cs_p = sp.add_parser("confirm-suspect", help="re-confirm a suspect value/allocation/verification against a new revision")
    cs_p.add_argument("subject")
    cs_p.add_argument("--source", required=True, help="upstream document or requirement ID")
    cs_p.add_argument("--revision", required=True, help="new document revision or requirement version token")
    cs_p.add_argument("--field", help="field name (omit for whole subject)")
    cs_p.add_argument("--role", required=True)
    cs_p.add_argument("--actor")
    cs_p.add_argument("--rationale", required=True)
    cs_p.add_argument("--dry-run", action="store_true")

    wv_p = sp.add_parser("waiver", help="manage scoped requirement waivers: grant, close, list")
    wv_sp = wv_p.add_subparsers(dest="waiver_cmd", required=True)
    wvg = wv_sp.add_parser("grant", help="grant a scoped requirement waiver with pinned basis and expiry")
    wvg.add_argument("id", help="waiver ID (e.g. waiver.pipe_max_flow)")
    wvg.add_argument("--requirement", required=True, help="target requirement entity ID")
    wvg.add_argument("--targets", help="JSON array of {subject, field?, cases?} or comma-separated subject IDs")
    wvg.add_argument("--subject", help="shorthand target subject ID")
    wvg.add_argument("--field", help="shorthand target field name")
    wvg.add_argument("--cases", help="shorthand comma-separated operating cases (e.g. max)")
    wvg.add_argument("--basis", help="JSON object pinning requirement_version, calc_binding, output, required, actual, sources")
    wvg.add_argument("--conditions", help="comma-separated linked condition requirement IDs")
    wvg.add_argument("--text-conditions", help="comma-separated procedural text conditions")
    wvg.add_argument("--residual-risk", required=True, help="explicit residual-risk statement")
    wvg.add_argument("--expires-at", help="ISO expiry date/timestamp (required unless --review-by)")
    wvg.add_argument("--review-by", help="ISO revisit/review date/timestamp")
    wvg.add_argument("--requested-by", help="actor who requested the waiver (checked for separation of duties)")
    wvg.add_argument("--approval-ref", help="optional approval event/reference ID")
    wvg.add_argument("--role", required=True)
    wvg.add_argument("--actor")
    wvg.add_argument("--rationale", required=True)
    wvg.add_argument("--dry-run", action="store_true")
    wvc = wv_sp.add_parser("close", help="close a scoped waiver once root cause is resolved")
    wvc.add_argument("id", help="waiver ID")
    wvc.add_argument("--fixing-cr", help="optional CR ID that fixed the root cause")
    wvc.add_argument("--role", required=True)
    wvc.add_argument("--actor")
    wvc.add_argument("--rationale", required=True)
    wvc.add_argument("--dry-run", action="store_true")
    wvl = wv_sp.add_parser("list", help="list scoped waivers and derived coverage states")
    wvl.add_argument("--eval-time", help="explicit ISO evaluation time")
    wvl.add_argument("--json", action="store_true", default=True)

    du = sp.add_parser("define-unit", help="extend the store's governed unit table via a unit.defined event")
    du.add_argument("unit", help="canonical unit symbol (e.g. kip/ft)")
    du.add_argument("--dimension", required=True, help="physical dimension (e.g. pressure, length, distributed_load)")
    du.add_argument("--scale", required=True, type=float, help="multiplicative factor to SI unit")
    du.add_argument("--si-unit", dest="si_unit", help="canonical SI unit name (default: same as unit)")
    du.add_argument("--offset", type=float, default=0.0, help="affine offset to SI (default: 0.0)")
    du.add_argument("--kind", choices=["linear", "absolute", "delta"], default="linear")
    du.add_argument("--ref", choices=["gauge", "absolute"], help="optional pressure reference")
    du.add_argument("--aliases", help="comma-separated unit aliases")
    du.add_argument("--role", required=True)
    du.add_argument("--actor")
    du.add_argument("--rationale", required=True)
    du.add_argument("--evidence", action="append", default=[])
    du.add_argument("--expected-head")
    du.add_argument("--dry-run", action="store_true")

    mu = sp.add_parser("migrate-units", help="upgrade legacy bare numbers on dimensioned fields using schema default_unit (origin: inferred)")
    mu.add_argument("--entity", help="limit migration to a single entity ID")
    mu.add_argument("--role", required=True)
    mu.add_argument("--actor")
    mu.add_argument("--rationale", default="Upgrade legacy bare numbers to typed quantities using schema default_unit")
    mu.add_argument("--expected-head")
    mu.add_argument("--dry-run", action="store_true")

    ugs = sp.add_parser("upgrade-schemas", help="refresh store schemas/*.schema.json from bundled engine schemas")
    ugs.add_argument("--dry-run", action="store_true", help="preview which schema files would be updated")
    ugs.add_argument("--role", help="optional acting role")
    ugs.add_argument("--json", action="store_true", default=True, help="emit JSON output (default)")

    from .cli_claims import attach_claims_args, register_claims_subcommands; from .cli_artifacts import attach_alpha4_args, register_artifact_subcommands; from .gov_cli import register_gov_cli, run_with_principal; from .cli_cr_reads import attach_cr_read_args, register_cr_read_subcommands; from .source_index import register_source_subcommand; from .cli_refs import register_ref_subcommands
    attach_temporal_and_stage_args(read_p=r, view_ps=_view_ps, val_p=vl, prop_p=p); register_lifecycle_subparsers(sp); attach_claims_args(read_p=r, query_p=q, delta_p=dl, cmp_p=cm, mcp_p=mcpp); register_claims_subcommands(sp); attach_alpha4_args(prop_p=p, val_p=vl); register_artifact_subcommands(sp); register_gov_cli(sp, ap); register_source_subcommand(sp); register_ref_subcommands(sp); from .cli_review import register_review_subparsers; register_review_subparsers(sp); register_cr_read_subcommands(sp); attach_cr_read_args(sp, read_p=r, query_p=q)
    from .mcp_parity import parse_cli; a = parse_cli(ap, argv)
    from .batch_propose import validate_cli_args as _validate_batch_args; _validate_batch_args(a, ap)
    if getattr(a, "global_as_of", None): os.environ["SOT_AS_OF"] = a.global_as_of
    if a.root:
        set_root(a.root)
    if a.cmd in ("view", "project") and getattr(a, "name", None):
        a.name = a.name.replace("-", "_") if a.name.replace("-", "_") in available_renderers() else a.name
    fn = {
        "discover": cmd_discover,
        "delta": cmd_delta,
        "read": cmd_read,
        "query": cmd_query,
        "schema": cmd_schema,
        "propose": cmd_propose,
        "bind-calc": cmd_bind_calc,
        "view": cmd_view,
        "project": cmd_view,
        "simulate": cmd_simulate,
        "validate": cmd_validate,
        "resolve": cmd_resolve,
        "compare": cmd_compare,
        "recompute": cmd_recompute,
        "check-stale": cmd_check_stale,
        "materialize": cmd_materialize,
        "append": cmd_append,
        "snapshot": cmd_snapshot,
        "checkpoint": cmd_checkpoint,
        "anchor": cmd_anchor,
        "verify": cmd_verify,
        "init": cmd_init,
        "issues": cmd_issues,
        "leases": lambda args: cmd_lease(argparse.Namespace(list=True, subject=None, role=getattr(args, "role", None), actor=None, purpose="", ttl=300, force=False, json=True)),
        "upgrade-schemas": cmd_upgrade_schemas,
        "lease": cmd_lease,
        "release": cmd_release,
        "export-delta": cmd_export_delta,
        "import-delta": cmd_import_delta,
        "sync": cmd_sync,
        "lineage": cmd_lineage,
        "context-pack": cmd_context_pack,
        "export-bundle": cmd_export_bundle,
        "import-bundle": cmd_import_bundle,
        "mcp": cmd_mcp,
        "baseline": cmd_baseline,
        "cr": cmd_cr,
        "approve": cmd_approve,
        "impact": cmd_impact,
        "confirm-suspect": cmd_confirm_suspect,
        "waiver": cmd_waiver,
        "define-unit": cmd_define_unit, "migrate-units": cmd_migrate_units,
        "stage-write": cmd_stage_write, "set-governing": cmd_set_governing, "record-drift": cmd_record_drift, "may-write": cmd_may_write,
    }.get(a.cmd) or getattr(a, "fn", None)
    try:
        from .idempotency import run_cli_with_tx_id; return run_with_principal(a, lambda args: run_cli_with_tx_id(fn, args))
    except RebaseConflictError as e:
        return _emit_error(e, {
            "error": "rebase_conflict",
            "reason": e.reason,
            "detail": e.detail,
            "conflicts": e.conflicts,
            "local_head_event": e.local_head_event,
            "local_head": e.local_head,
            "base_event": e.base_event,
            "base_hash": e.base_hash,
            **({"fork": e.fork} if getattr(e, "fork", None) else {}),
            "hint": "Auto-rebase only merges provably disjoint single-entity edits; reconcile shared entities or global changes manually via simulate.",
        }, conflict_exit=3)
    except DeltaConflictError as e:
        return _emit_error(e, {
            "error": "delta_conflict",
            "reason": e.reason,
            "local_head_event": e.local_head_event,
            "local_head": e.local_head,
            "base_event": e.base_event,
            "base_hash": e.base_hash,
            **({"fork": e.fork} if getattr(e, "fork", None) else {}),
            "hint": "Export a delta from a shared ancestor (export-delta --since <common evt>), retry with --rebase for disjoint entity edits, or reconcile via simulate.",
        }, conflict_exit=3)
    except HeadConflictError as e:
        return _emit_error(e, {
            "error": "head_conflict",
            "expected_head": e.expected_head,
            "actual_head": e.actual_head,
            "head_event": e.head_event,
            "hint": "Re-read store head via discover --json or delta --since <evt> and retry.",
        }, conflict_exit=3)
    except LeaseConflictError as e:
        return _emit_error(e, {
            "error": "lease_conflict",
            "subject": e.subject,
            "holder": e.existing.get("holder"),
            "role": e.existing.get("role"),
            "expires_at": e.existing.get("expires_at"),
            "purpose": e.existing.get("purpose", ""),
            "hint": "Wait for lease expiry, coordinate with holder, or pass force=true (--force on CLI) to override.",
        }, conflict_exit=3)
    except SubjectConflictError as e:
        return _emit_error(e, {
            "error": "subject_conflict",
            "subject": e.subject,
            "expected_version": e.expected_version,
            "actual_version": e.actual_version,
            "head_event": e.head_event,
            "hint": "Re-read subject version via read <subject> or query and retry.",
        }, conflict_exit=3)
    except SchemaValidationError as e:
        _fields = [v.get("path") for v in (e.violations or []) if isinstance(v, dict) and v.get("path")]
        return _emit_error(e, {
            "error": f"schema_validation_failed: {'; '.join(_fields)}" if _fields else "schema_validation_failed",
            "schema": e.schema_name,
            "offending_fields": _fields,
            "violations": e.violations,
        }, conflict_exit=2)
    except RequirementViolationError as e:
        return _emit_error(e, {
            "error": "requirement_violation",
            "subject": e.subject,
            "violations": e.violations,
            "hint": "Revise the entity data to satisfy active floor-layer requirements before proposing.",
        }, conflict_exit=2)
    except AuthorityError as e:
        return _emit_error(e, {
            "error": "authority_violation",
            "subject": e.subject,
            "violations": e.violations,
            "hint": "Use a role authorized by authority_policy for this action/kind/field.",
        }, conflict_exit=2)
    except ChangeControlError as e:
        return _emit_error(e, {
            "error": "change_control_violation",
            "subject": e.subject,
            "violations": e.violations,
            "hint": "Create and approve a change request (cr create / cr transition --to approved) and pass --change-request <cr_id>.",
        }, conflict_exit=2)
    except (StageError, CalibrationError) as e:
        return _emit_error(e, {"error": type(e).__name__.lower(), "subject": e.subject, "violations": e.violations}, conflict_exit=2)
    except FieldProvenanceError as e:
        return _emit_error(e, {
            "error": "field_provenance_violation",
            "subject": e.subject,
            "violations": e.violations,
            "hint": "Provide field_provenance entries for new/changed fields and decision_ref when overwriting sourced fields.",
        }, conflict_exit=2)
    except SotError as e:
        return _emit_error(e, conflict_exit=getattr(e, "conflict_exit", None))
    except json.JSONDecodeError as e:
        return _emit_error(e)

