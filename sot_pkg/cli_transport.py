"""Coordination & transport CLI handlers: lease, release, bundles, delta export/import, sync, context-pack, lineage, mcp.

Split out of cli.py in Cycle 34; re-exported by sot_pkg.cli."""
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
    store_roles,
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
from .cli_read import _print_delta_text, cmd_delta, cmd_discover, cmd_read, cmd_query, cmd_schema, cmd_compare
from .cli_write import _evidence, _parents_ok, cmd_propose, cmd_bind_calc, cmd_view, cmd_validate, cmd_resolve, cmd_check_stale, cmd_materialize, cmd_recompute, cmd_simulate, cmd_append, cmd_snapshot, cmd_checkpoint


def cmd_lease(a):
    from .leases import check_lease_role
    if getattr(a, "list", False) or not getattr(a, "subject", None):
        if getattr(a, "role", None):
            check_role(a.role, "read")
        leases, pruned = list_leases(subject=getattr(a, "subject", None))
        if getattr(a, "json", False):
            print(json.dumps({"count": len(leases), "expired_pruned": pruned, "leases": leases}, indent=2, ensure_ascii=False))
        else:
            if not leases:
                print("active leases: (none)")
            else:
                print(f"active leases ({len(leases)}):")
                for l in leases:
                    purp = f" — {l['purpose']}" if l.get("purpose") else ""
                    print(f"  - {l['subject']} held by {l['holder']} ({l['role']}) ttl={l['remaining_seconds']}s{purp}")
        return 0
    role = getattr(a, "role", None) or store_roles(include_system=False)[0]
    check_lease_role(role)
    actor = getattr(a, "actor", None) or f"{role}.agent"
    rec = acquire_lease(
        a.subject,
        holder=actor,
        role=role,
        ttl_seconds=getattr(a, "ttl", 300) or 300,
        purpose=getattr(a, "purpose", "") or "",
        force=bool(getattr(a, "force", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(rec, indent=2, ensure_ascii=False))
    else:
        verb = "renewed" if rec.get("renewed") else ("overridden" if rec.get("overridden") else "acquired")
        print(f"lease {verb}: {rec['subject']} by {rec['holder']} ({rec['role']}) until {rec['expires_at']}")
    return 0


def cmd_release(a):
    from .leases import check_lease_role
    if getattr(a, "role", None):
        check_lease_role(a.role)
    res = release_lease(
        a.subject,
        holder=getattr(a, "actor", None),
        force=bool(getattr(a, "force", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        if res.get("released"):
            print(f"lease released: {a.subject}")
        else:
            print(f"no active lease for: {a.subject}")
    return 0


def cmd_export_bundle(a):
    res = export_bundle(
        a.out,
        include_snapshot=not bool(getattr(a, "no_snapshot", False)),
        include_calcs=not bool(getattr(a, "no_calcs", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"exported bundle: {res['path']} ({res['bytes']} B, {res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
    return 0


def cmd_export_delta(a):
    delta = export_delta(since=getattr(a, "since", None))
    text = json.dumps(delta, ensure_ascii=False) + "\n"
    out = getattr(a, "out", None)
    if out and out != "-":
        with open(out, "w", encoding="utf-8") as f:
            f.write(text)
        print(json.dumps({k: delta[k] for k in ("format", "base_event", "head_event", "count", "digest", "spans")} | {"path": out}, indent=2))
    else:
        sys.stdout.write(text)
    return 0


def cmd_context_pack(a):
    subject = getattr(a, "subject_opt", None) or getattr(a, "subject", None)
    if not subject:
        from .core import SotError
        from .error_types import emit_error
        return emit_error(SotError("context-pack requires a subject (positional or --subject <id>)"))
    if getattr(a, "role", None):
        check_role(a.role, "read")
    pack = context_pack(subject, budget=a.budget, depth=a.depth, max_events=a.max_events, since=getattr(a, "since", None), role=getattr(a, "role", None), read_mode=getattr(a, "read_mode", None))
    # Compact JSON so raw stdout bytes match the budget accounting (ceil(bytes/4)) used by MCP.
    print(json.dumps(pack, separators=(",", ":"), ensure_ascii=False))
    return 0


def cmd_lineage(a):
    if getattr(a, "role", None):
        check_role(a.role, "read")
    g = lineage(a.subject, depth=a.depth, direction=a.direction,
                include_retired=bool(a.include_retired), include_events=not a.no_events,
                since=getattr(a, "since", None))
    if getattr(a, "format", None) == "md":
        sys.stdout.write(render_lineage_md(g))
    else:
        print(json.dumps(g, indent=2, ensure_ascii=False))
    return 0


def cmd_import_delta(a):
    src = getattr(a, "delta", None)
    if src in (None, "-"):
        raw = sys.stdin.read()
    elif src.lstrip().startswith("{"):
        raw = src
    else:
        with open(src, encoding="utf-8") as f:
            raw = f.read()
    res = import_delta(json.loads(raw), dry_run=bool(getattr(a, "dry_run", False)), rebase=bool(getattr(a, "rebase", False)))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_sync(a):
    from .remote import remote_pull, remote_push
    if bool(a.pull) == bool(a.push):
        raise SotError("sync: pass exactly one of --pull <url> or --push <url>")
    if getattr(a, "watch", False):
        if not a.pull:
            raise SotError("sync --watch requires --pull <url>")
        from .remote import remote_watch
        for res in remote_watch(a.pull, token=a.token, max_pulls=a.max_pulls, idle_timeout=a.idle_timeout):
            print(json.dumps(res, ensure_ascii=False), flush=True)
        return 0
    fn, url = (remote_pull, a.pull) if a.pull else (remote_push, a.push)
    print(json.dumps(fn(url, token=a.token, dry_run=bool(a.dry_run), rebase=bool(getattr(a, "rebase", False))), indent=2, ensure_ascii=False))
    return 0


def cmd_import_bundle(a):
    res = import_bundle(
        a.bundle,
        dest_dir=getattr(a, "dest", None),
        overwrite=bool(getattr(a, "overwrite", False)),
        verify_only=bool(getattr(a, "verify_only", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        if res.get("verified_only"):
            print(f"verified bundle: {res['bundle_path']} ({res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
        else:
            print(f"imported bundle into {res['dest']} ({res['file_count']} files, head={res['head_event']}/{short(res['log_head'])})")
    return 0


def cmd_mcp(a):
    """Run zero-dependency JSON-RPC 2.0 stdio MCP server exposing sot.py schema --json tools."""
    if getattr(a, "http", None):
        from .mcp_http import serve_http
        return serve_http(a.http, token=a.token or os.environ.get("SOT_MCP_TOKEN") or None, read_only=bool(a.read_only),
                          session_ttl=a.session_ttl, max_body=a.max_body,
                          allow_origins=getattr(a, "allow_origin", None),
                          principals_file=getattr(a, "principals_file", None) or os.environ.get("SOT_MCP_PRINCIPALS_FILE") or None,
                          audit_log=getattr(a, "audit_log", None) or os.environ.get("SOT_MCP_AUDIT_LOG") or None)
    if getattr(a, "read_only", False) or getattr(a, "token", None):
        raise SotError("mcp: --read-only/--token apply to --http transport only")
    from .mcp_server import serve_stdio
    return serve_stdio(profile=getattr(a, "mcp_profile", None))

__all__ = ['cmd_lease', 'cmd_release', 'cmd_export_bundle', 'cmd_export_delta', 'cmd_context_pack', 'cmd_lineage', 'cmd_import_delta', 'cmd_sync', 'cmd_import_bundle', 'cmd_mcp']
