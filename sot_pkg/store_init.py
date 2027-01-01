"""Store bootstrap: init_store() library API and the init command.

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
from .plugins import available_entity_kinds, available_evidence_kinds, available_renderers, get_calcs_dir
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


INIT_REQUIREMENT_LAYERS = ["regulatory", "policy", "owner", "delivery"]
INIT_FLOOR_LAYERS = ["regulatory", "policy"]


def _neutralize_schema(node, roles=None, evidence_kinds=None, entity_kinds=None):
    """Rewrite domain-skewed enums in copied engine schemas to domain-neutral core vocabularies."""
    from .core import ENTITY_KINDS, EVIDENCE_KINDS, LAYERS
    ev_kinds = list(evidence_kinds) if evidence_kinds is not None else list(EVIDENCE_KINDS)
    en_kinds = list(entity_kinds) if entity_kinds is not None else list(ENTITY_KINDS)
    if isinstance(node, dict):
        ev = node.get("enum")
        if isinstance(ev, list) and ev and all(isinstance(x, str) for x in ev):
            vals = set(ev)
            if vals == set(LAYERS) or {"national_code", "state_local"} <= vals:
                node["enum"] = list(INIT_REQUIREMENT_LAYERS)
            elif "code_citation" in vals and "note" in vals:
                node["enum"] = list(ev_kinds)
            elif {"wall", "opening", "space"} <= vals:
                node["enum"] = list(en_kinds)
            elif "permit_basis" in vals or "value_engineering" in vals:
                neutral = {"permit_basis": "approval_basis", "value_engineering": "alternative"}
                node["enum"] = [neutral.get(x, x) for x in ev]
            elif roles and {"architect", "homeowner"} <= vals:
                node["enum"] = list(roles)
        desc = node.get("description")
        if isinstance(desc, str) and "national_code" in desc:
            node["description"] = desc.replace(
                "national_code, state_local, owner, builder",
                ", ".join(INIT_REQUIREMENT_LAYERS),
            )
        for v in node.values():
            _neutralize_schema(v, roles, evidence_kinds=ev_kinds, entity_kinds=en_kinds)
    elif isinstance(node, list):
        for v in node:
            _neutralize_schema(v, roles, evidence_kinds=ev_kinds, entity_kinds=en_kinds)
    return node


def init_store(
    target_dir,
    name=None,
    title=None,
    domain="general",
    calcs_dir="calcs",
    input_set="baseline-v1",
    role="admin",
    actor=None,
    force=False,
    v3=False, test_mode=False,
):
    """Scaffold a clean, zero-domain event-sourced SoT store that passes validate --strict immediately."""
    if role not in PERMISSIONS:
        raise SotError(f"unknown role '{role}'. Known roles: {', '.join(sorted(PERMISSIONS))}")
    abs_dir = os.path.abspath(target_dir)
    man_path = os.path.join(abs_dir, "manifest.json")
    log_path = os.path.join(abs_dir, "events", "events.jsonl")
    if not force and (os.path.exists(man_path) or os.path.exists(log_path)):
        raise SotError(f"store already exists at {abs_dir} (pass --force to overwrite)")
    if os.path.isabs(calcs_dir) or ".." in os.path.normpath(calcs_dir).split(os.sep):
        raise SotError(f"calcs_dir must be a relative path inside the store root: {calcs_dir}")

    raw_name = name or os.path.basename(abs_dir.rstrip(os.sep)) or "sot-store"
    slug = re.sub(r"[^a-z0-9_]+", "_", raw_name.lower()).strip("_") or "store"
    store_title = title or f"{raw_name} — event-sourced source of truth"
    act = actor or f"{role}.init"

    os.makedirs(os.path.join(abs_dir, "events"), exist_ok=True)
    os.makedirs(os.path.join(abs_dir, calcs_dir), exist_ok=True)

    # Copy canonical Draft 2020-12 schemas from engine package root (domain-agnostic renderer enum)
    engine_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_schemas = os.path.join(engine_root, "schemas")
    dst_schemas = os.path.join(abs_dir, "schemas")
    os.makedirs(dst_schemas, exist_ok=True)
    schema_files = []
    neutral_roles = list(GENERIC_ROLES) + ([role] if role not in GENERIC_ROLES and role != "system" else []) + ["system"]
    if os.path.isdir(src_schemas):
        for fname in sorted(os.listdir(src_schemas)):
            if fname == "event.schema.json":
                continue  # event schema lives in the code's schema registry, never copied per store
            if fname.endswith(".schema.json"):
                src_p = os.path.join(src_schemas, fname)
                dst_p = os.path.join(dst_schemas, fname)
                sdoc = _neutralize_schema(read_json(src_p), neutral_roles)
                if isinstance(sdoc.get("$id"), str) and sdoc["$id"].startswith("house-sot/"):
                    sdoc["$id"] = raw_name + "/" + sdoc["$id"].split("/", 1)[1]
                if fname == "view-spec.schema.json":
                    sdoc.setdefault("properties", {}).setdefault("renderer", {})["enum"] = list(BUILTIN_RENDERERS)
                init_roles = list(GENERIC_ROLES)
                if role not in init_roles and role != "system":
                    init_roles.append(role)
                if fname == "event.schema.json":
                    rprop = sdoc.get("properties", {}).get("role")
                    if isinstance(rprop, dict) and "enum" in rprop:
                        rprop["enum"] = init_roles + ["system"]
                with open(dst_p, "w", encoding="utf-8") as sf:
                    json.dump(sdoc, sf, indent=2, ensure_ascii=False)
                    sf.write("\n")
                schema_files.append(f"schemas/{fname}")

    man_doc = {
        "store_id": raw_name,
        "name": raw_name,
        "version": "0.1.0",
        "title": store_title,
        "primary_record": "events/events.jsonl",
        "default_input_set": input_set,
        "live_index": "views/index.json",
        "status_vocabulary": list(STATUSES),
        "requirement_layers": list(INIT_REQUIREMENT_LAYERS),
        "floor_layers": list(INIT_FLOOR_LAYERS),
        "roles": (lambda _dr: _dr if role in _dr or role == "system" else _dr + [role])(__import__("sot_pkg.role_registry", fromlist=["default_init_roles"]).default_init_roles(v3=v3)),
        "agent_contract": [
            {"op": "discover", "usage": "sot.py discover [--role <r>] [--since <evt>] [--all] [--json]"},
            {"op": "read", "usage": "sot.py read [<id>] [-s <set|@head>] --role <r> --purpose <why>"},
            {"op": "propose", "usage": "sot.py propose --type <t> --subject <id> --role <r> --rationale <why>"},
            {"op": "bind-calc", "usage": "sot.py bind-calc --id <id> -s <set> --tool <n> --tool-version <v> --role <r>"},
            {"op": "view", "usage": "sot.py view <view|renderer> [-s <set>] [--format markdown|json] [--full]"},
        ],
        "schemas": schema_files,
        "calcs_dir": calcs_dir,
    }
    if v3:
        from .schema_registry import CURRENT_V3_SCHEMA_VERSION
        man_doc["schema_version"] = CURRENT_V3_SCHEMA_VERSION
        man_doc["v3_enabled"] = True
    else:
        man_doc["schema_version"] = "2.0"
    with open(man_path, "w", encoding="utf-8") as f:
        json.dump(man_doc, f, indent=2, ensure_ascii=False)
        f.write("\n")

    if force and os.path.exists(log_path):
        os.remove(log_path)

    proj_id = f"project.{slug}"
    genesis_events = [
        {
            "type": "project.defined",
            "subject": proj_id,
            "actor": act,
            "role": role,
            "rationale": f"Initialize event-sourced store '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "kind": "project",
                "title": store_title,
                "data": {"domain": domain},
            },
        },
        {
            "type": "input_set.defined",
            "subject": input_set,
            "actor": act,
            "role": role,
            "rationale": f"Pin initial baseline input set '{input_set}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "kind": "baseline",
                "title": f"{raw_name} ({input_set})",
                "members": {proj_id: 1},
                "overrides": {},
            },
        },
        {
            "type": "view.defined",
            "subject": "view.agent_brief",
            "actor": act,
            "role": role,
            "input_set": input_set,
            "rationale": "Register default agent orientation brief view.",
            "evidence": [{"kind": "note", "ref": "sot.py init"}],
            "status": "Preliminary",
            "payload": {
                "renderer": "agent_brief",
                "input_set": "default",
                "select": [],
                "format": "markdown",
                "description": f"Orientation brief for {raw_name}: project, entities, requirements, calc bindings, open issues.",
            },
        },
    ]

    if v3:
        genesis_events.append({
            "type": "governed_reads.migrated",
            "subject": proj_id,
            "actor": act,
            "role": role if role in ("admin", "approver", "system") else "system",
            "rationale": f"Enable governed reads by default on new v3 store '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init --v3"}],
            "status": "Preliminary",
            "payload": {
                "mode": "init",
                "schema_version": CURRENT_V3_SCHEMA_VERSION,
                "inferred_acceptances": [],
                "migration_debt": [],
            },
        })
        genesis_events.append({
            "type": "calculator_qualification.migrated",
            "subject": proj_id,
            "actor": act,
            "role": role if role in ("admin", "approver", "system") else "system",
            "rationale": f"Enable calculator qualification by default on new v3 store '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init --v3"}],
            "status": "Preliminary",
            "payload": {
                "mode": "init",
                "schema_version": CURRENT_V3_SCHEMA_VERSION,
                "legacy_unregistered_bindings": [],
                "inferred_count": 0,
            },
        })
        genesis_events.append({
            "type": "cases.migrated",
            "subject": proj_id,
            "actor": act,
            "role": role if role in ("admin", "approver", "system") else "system",
            "rationale": f"Enable multi-case operating envelopes by default on new v3 store '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init --v3"}],
            "status": "Preliminary",
            "payload": {"mode": "init", "schema_version": CURRENT_V3_SCHEMA_VERSION, "inferred_approvals": 0},
        })
    if test_mode:
        genesis_events.append({
            "type": "store.test_mode_declared",
            "subject": proj_id,
            "actor": act,
            "role": role if role in ("admin", "system") else "admin",
            "rationale": f"Irreversibly declare store-level test mode at init for '{raw_name}'.",
            "evidence": [{"kind": "note", "ref": "sot.py init --test-mode"}],
            "status": "Verified",
            "payload": {"mode": "init", "enabled": True},
        })

    orig_root = core.ROOT
    try:
        set_root(abs_dir)
        sealed = append_events_batch(genesis_events)
        st = cached_state()
        materialize(st)
    finally:
        set_root(orig_root)

    return {
        "root": abs_dir,
        "name": raw_name,
        "title": store_title,
        "domain": domain,
        "project_id": proj_id,
        "default_input_set": input_set,
        "calcs_dir": calcs_dir,
        "schemas_copied": len(schema_files),
        "events_written": len(sealed),
        "head_event": sealed[-1]["event_id"] if sealed else None,
        "head_hash": sealed[-1]["hash"] if sealed else None,
    }


def cmd_init(a):
    info = init_store(
        a.dir,
        name=a.name,
        title=a.title,
        domain=a.domain,
        calcs_dir=a.calcs_dir,
        input_set=a.input_set,
        role=a.role,
        actor=a.actor,
        force=bool(a.force),
        v3=bool(getattr(a, "v3", False)), test_mode=bool(getattr(a, "test_mode", False)),
    )
    if getattr(a, "json", False):
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        print(
            f"initialized store '{info['name']}' at {info['root']} "
            f"(project={info['project_id']}, default_input_set={info['default_input_set']}, "
            f"events={info['events_written']}, calcs_dir={info['calcs_dir']})"
        )
    return 0

def upgrade_schemas(root=None, dry_run=False):
    """Refresh a store's schemas/*.schema.json from the bundled engine schemas (v1.5)."""
    target_root = os.path.abspath(root or core.ROOT)
    engine_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_schemas = os.path.join(engine_root, "schemas")
    dst_schemas = os.path.join(target_root, "schemas")
    if os.path.abspath(src_schemas) == os.path.abspath(dst_schemas):
        return {"root": target_root, "dry_run": dry_run, "updated": [], "unchanged": sorted(f for f in os.listdir(src_schemas) if f.endswith(".schema.json")), "note": "target is engine root"}
    mp = os.path.join(target_root, "manifest.json")
    mdoc = read_json(mp) if os.path.isfile(mp) else {}
    m_roles = mdoc.get("roles") if isinstance(mdoc.get("roles"), list) and mdoc["roles"] else list(GENERIC_ROLES)
    roles_with_sys = list(m_roles) + ([] if "system" in m_roles else ["system"])
    updated, unchanged = [], []
    if not dry_run:
        os.makedirs(dst_schemas, exist_ok=True)
    renderers = list(available_renderers(target_root))
    ev_kinds = list(available_evidence_kinds(target_root))
    en_kinds = list(available_entity_kinds(target_root))
    for fname in sorted(os.listdir(src_schemas)):
        if fname == "event.schema.json" or not fname.endswith(".schema.json"):
            continue
        sdoc = _neutralize_schema(
            read_json(os.path.join(src_schemas, fname)), roles_with_sys,
            evidence_kinds=ev_kinds, entity_kinds=en_kinds,
        )
        if fname == "view-spec.schema.json":
            r_prop = sdoc.get("properties", {}).get("renderer")
            if isinstance(r_prop, dict) and "enum" in r_prop:
                r_prop["enum"] = list(renderers)
        if fname == "event.schema.json":
            vd = sdoc.get("$defs", {}).get("payload_view_defined", {}).get("properties", {}).get("renderer")
            if isinstance(vd, dict) and "enum" in vd:
                vd["enum"] = list(renderers)
        rendered = json.dumps(sdoc, indent=2, ensure_ascii=False) + "\n"
        dst_p = os.path.join(dst_schemas, fname)
        prev = open(dst_p, encoding="utf-8").read() if os.path.isfile(dst_p) else None
        if prev == rendered:
            unchanged.append(fname)
        else:
            if not dry_run:
                with open(dst_p, "w", encoding="utf-8") as f:
                    f.write(rendered)
            updated.append(fname)
    return {"root": target_root, "dry_run": dry_run, "updated": updated, "unchanged": unchanged}


def cmd_upgrade_schemas(a):
    res = upgrade_schemas(root=core.ROOT, dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


__all__ = ['init_store', 'cmd_init', 'upgrade_schemas', 'cmd_upgrade_schemas']
