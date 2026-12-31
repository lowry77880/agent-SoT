"""CLI handlers for clean-room read-path & ingestion features (FR-02, FR-03, FR-05, FR-13, FR-18, QA-02, QA-06).

Registers:
  - artifact-coverage (record | show)
  - alias (add | list | resolve)
  - context-write
  - workspace (save | resume | list | delete)
  - batch-get
And attaches --context to read, --full to query, and --tx-id to all mutating subparsers.
"""
import argparse
import copy
import json

from .core import SotError, cached_state, check_role, default_input_set, now_iso, resolve, resolve_head, state_head
from .schema_check import append_event
from .aliases import entity_aliases, resolve_entity_alias
from .checkpoints import (
    delete_workspace_checkpoint,
    list_workspace_checkpoints,
    resume_workspace_checkpoint,
    save_workspace_checkpoint,
)
from .context_values import merge_context_value, parse_context_filter, validate_context_envelope
from .coverage import entity_document_total_pages, merge_page_coverage, PAGE_COVERAGE_STATES, summarize_page_coverage
from .quantities import build_unit_table

__all__ = [
    "cmd_artifact_coverage",
    "cmd_alias",
    "cmd_context_write",
    "cmd_workspace",
    "cmd_batch_get",
    "attach_cr_read_args",
    "register_cr_read_subcommands",
]

_MUTATING_CMDS = frozenset({
    "propose", "bind-calc", "resolve", "recompute", "materialize", "append",
    "stage-write", "set-governing", "record-drift", "artifact",
    "confirm-candidate", "reject-candidate", "define-unit", "migrate-units",
    "cr", "approve", "baseline", "confirm-suspect", "waiver",
    "policy", "migrate-policy",
    "artifact-coverage", "alias", "context-write",
    "rejected-alt", "hold", "interface", "maturity", "ref",
})


def _attach_tx_id_recursive(parser):
    """Add --tx-id to parser (and its nested subparsers) if not already defined."""
    existing = {opt for act in parser._actions for opt in act.option_strings}
    if "--tx-id" not in existing:
        parser.add_argument(
            "--tx-id", dest="tx_id",
            help="client idempotency key (verified by canonical payload hash across retries)",
        )
    for act in parser._actions:
        if isinstance(act, argparse._SubParsersAction):
            for sub in act.choices.values():
                _attach_tx_id_recursive(sub)


def cmd_artifact_coverage(a):
    sub = a.cov_cmd
    st = cached_state()
    if sub == "list":
        if getattr(a, "role", None):
            check_role(a.role, "read")
        items = []
        total_pages, parsed_pages, unparsed_total = 0, 0, 0
        for sid, ent in sorted((st.get("entities") or {}).items()):
            if not isinstance(ent, dict):
                continue
            cov_list = list((ent.get("data") or {}).get("page_coverage") or [])
            if not cov_list and ent.get("kind") not in ("document", "artifact"):
                continue
            summ = summarize_page_coverage(cov_list, document_total_pages=entity_document_total_pages(ent))
            total_pages += summ["total_pages"]
            parsed_pages += summ["parsed_pages"]
            unparsed_total += len(summ["unparsed_pages"])
            items.append({
                "entity_id": sid,
                "kind": ent.get("kind"),
                "title": ent.get("title"),
                "summary": summ,
                "page_coverage": cov_list,
            })
        from .missing_inputs import referenced_not_provided_summary
        ref_summ = referenced_not_provided_summary(st)
        print(json.dumps({
            "op": "artifact_coverage_list",
            "count": len(items),
            "store_summary": {
                "tracked_entities": len(items),
                "total_pages": total_pages,
                "parsed_pages": parsed_pages,
                "unparsed_pages_count": unparsed_total,
                "coverage_ratio": round(parsed_pages / total_pages, 4) if total_pages else None,
                "total_cross_references": ref_summ["total_cross_references"],
                "referenced_not_provided_count": ref_summ["referenced_not_provided_count"],
            },
            "referenced_not_provided": ref_summ["referenced_not_provided"],
            "entities": items,
        }, indent=2, ensure_ascii=False))
        return 0
    eid = a.entity_id
    if eid not in st["entities"]:
        canon, _ = resolve_entity_alias(st, eid)
        if canon in st["entities"]:
            eid = canon
        else:
            raise SotError(f"unknown entity '{a.entity_id}'")
    ent = st["entities"][eid]
    if sub == "show":
        if getattr(a, "role", None):
            check_role(a.role, "read")
        cov = list((ent.get("data") or {}).get("page_coverage") or [])
        print(json.dumps({
            "op": "artifact_coverage_show",
            "entity_id": eid,
            "summary": summarize_page_coverage(cov, document_total_pages=entity_document_total_pages(ent)),
            "page_coverage": cov,
        }, indent=2, ensure_ascii=False))
        return 0

    # record
    check_role(a.role, "propose")
    updates = []
    if getattr(a, "pages_json", None):
        parsed = json.loads(a.pages_json)
        if not isinstance(parsed, list):
            raise SotError("--pages-json must be a JSON list of page coverage records")
        updates.extend(parsed)
    if getattr(a, "page", None) is not None:
        rec = {"page": int(a.page), "state": a.state}
        if getattr(a, "confidence", None) is not None:
            rec["confidence"] = float(a.confidence)
        if getattr(a, "linked_entities", None):
            rec["linked_entities"] = [x.strip() for x in a.linked_entities.split(",") if x.strip()]
        if getattr(a, "artifact_field", None):
            rec["artifact_field"] = a.artifact_field
        if getattr(a, "notes", None):
            rec["notes"] = a.notes
        updates.append(rec)
    req_total = getattr(a, "total_pages", None)
    if req_total is not None and int(req_total) < 1:
        raise SotError("--total-pages must be a positive integer")
    if not updates and req_total is None:
        raise SotError("artifact-coverage record requires --page/--state, --pages-json, or --total-pages")

    cur_data = copy.deepcopy(ent.get("data") or {})
    if req_total is not None:
        cur_data["total_pages"] = int(req_total)
    merged = merge_page_coverage(cur_data.get("page_coverage") or [], updates) if updates else list(cur_data.get("page_coverage") or [])
    cur_data["page_coverage"] = merged
    ev = {
        "type": "entity.revised",
        "subject": eid,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale or f"Record artifact page coverage on {eid}",
        "evidence": [{"kind": "document", "ref": x} for x in (a.evidence or ["artifact_coverage"])],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Preliminary"),
        "payload": {"data": cur_data},
    }
    if getattr(a, "tx_id", None):
        ev["tx_id"] = a.tx_id
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)), expected_head=getattr(a, "expected_head", None))
    print(json.dumps({
        "op": "artifact_coverage_record",
        "dry_run": bool(getattr(a, "dry_run", False)),
        "entity_id": eid,
        "event_id": sealed["event_id"],
        "summary": summarize_page_coverage(merged, document_total_pages=entity_document_total_pages(cur_data)),
        "page_coverage": merged,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_alias(a):
    sub = a.alias_cmd
    st = cached_state()
    if sub == "resolve":
        canon, meta = resolve_entity_alias(st, a.term)
        is_ambig = bool(isinstance(meta, dict) and meta.get("ambiguous"))
        found = (not is_ambig) and (canon in st["entities"])
        out_obj = {
            "op": "alias_resolve",
            "input": a.term,
            "found": found,
            "ambiguous": is_ambig,
            "canonical_id": canon if found else None,
            "resolved_from_alias": None if is_ambig else meta,
        }
        if is_ambig:
            out_obj["candidates"] = meta.get("candidates") or []
        print(json.dumps(out_obj, indent=2, ensure_ascii=False))
        return 0

    if sub == "list":
        if getattr(a, "entity_id", None):
            eid = a.entity_id
            if eid not in st["entities"]:
                raise SotError(f"unknown entity '{eid}'")
            print(json.dumps({
                "op": "alias_list",
                "entity_id": eid,
                "aliases": entity_aliases(st["entities"][eid]),
            }, indent=2, ensure_ascii=False))
            return 0
        out = {
            eid: entity_aliases(ent)
            for eid, ent in sorted(st["entities"].items())
            if entity_aliases(ent)
        }
        print(json.dumps({"op": "alias_list", "count": len(out), "aliases_by_entity": out}, indent=2, ensure_ascii=False))
        return 0

    # add
    check_role(a.role, "propose")
    eid = a.entity_id
    if eid not in st["entities"]:
        raise SotError(f"unknown entity '{eid}'")
    ent = st["entities"][eid]
    cur_data = copy.deepcopy(ent.get("data") or {})
    cur_aliases = list(cur_data.get("aliases") or [])
    seen = {x.strip().lower() for x in cur_aliases if isinstance(x, str)}
    for raw in a.aliases:
        s = raw.strip()
        if s and s.lower() not in seen:
            cur_aliases.append(s)
            seen.add(s.lower())
    cur_data["aliases"] = cur_aliases
    ev = {
        "type": "entity.revised",
        "subject": eid,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale or f"Register aliases on {eid}: {', '.join(a.aliases)}",
        "evidence": [{"kind": "statement", "ref": x} for x in (a.evidence or ["alias_registration"])],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Preliminary"),
        "payload": {"data": cur_data},
    }
    if getattr(a, "tx_id", None):
        ev["tx_id"] = a.tx_id
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)), expected_head=getattr(a, "expected_head", None))
    print(json.dumps({
        "op": "alias_add",
        "dry_run": bool(getattr(a, "dry_run", False)),
        "entity_id": eid,
        "event_id": sealed["event_id"],
        "aliases": cur_aliases,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_context_write(a):
    check_role(a.role, "propose")
    st = cached_state()
    eid = a.entity_id
    if eid not in st["entities"]:
        canon, _ = resolve_entity_alias(st, eid)
        if canon in st["entities"]:
            eid = canon
        else:
            raise SotError(f"unknown entity '{a.entity_id}'")
    ent = st["entities"][eid]
    ctx = parse_context_filter(a.context)
    val = json.loads(a.value)
    prov = json.loads(a.provenance) if getattr(a, "provenance", None) else None
    caveats = json.loads(a.caveats) if getattr(a, "caveats", None) else None
    if isinstance(caveats, str):
        caveats = [caveats]

    cur_data = copy.deepcopy(ent.get("data") or {})
    merged_env = merge_context_value(cur_data.get(a.field), ctx, val, provenance=prov, caveats=caveats)
    errs = validate_context_envelope(merged_env, field=a.field, unit_table=build_unit_table(st))
    if errs:
        raise SotError("; ".join(errs))
    cur_data[a.field] = merged_env

    ev_data = {"data": cur_data}
    if prov and isinstance(prov, dict):
        fp = copy.deepcopy(ent.get("field_provenance") or {})
        fp[a.field] = prov
        ev_data["field_provenance"] = fp
    ev = {
        "type": "entity.revised",
        "subject": eid,
        "actor": a.actor or f"{a.role}.agent",
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale or f"Set context-qualified value on {eid}.{a.field}",
        "evidence": [{"kind": "statement", "ref": x} for x in (a.evidence or ["context_write"])],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Preliminary"),
        "payload": ev_data,
    }
    if getattr(a, "tx_id", None):
        ev["tx_id"] = a.tx_id
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)), expected_head=getattr(a, "expected_head", None))
    print(json.dumps({
        "op": "context_write",
        "dry_run": bool(getattr(a, "dry_run", False)),
        "entity_id": eid,
        "field": a.field,
        "context": ctx,
        "event_id": sealed["event_id"],
        "slot_count": len(merged_env["$context_values"]),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_workspace(a):
    sub = a.ws_cmd
    if sub == "list":
        items = list_workspace_checkpoints()
        print(json.dumps({"op": "workspace_list", "count": len(items), "workspaces": items}, indent=2, ensure_ascii=False))
        return 0
    if sub == "delete":
        print(json.dumps(delete_workspace_checkpoint(a.workspace_id), indent=2, ensure_ascii=False))
        return 0
    if sub == "resume":
        if getattr(a, "role", None):
            check_role(a.role, "read")
        print(json.dumps(resume_workspace_checkpoint(a.workspace_id), indent=2, ensure_ascii=False))
        return 0
    # save
    verified = [x.strip() for x in a.verified.split(",") if x.strip()] if getattr(a, "verified", None) else None
    pending = json.loads(a.pending_json) if getattr(a, "pending_json", None) else None
    blockers = json.loads(a.blockers_json) if getattr(a, "blockers_json", None) else None
    notes = json.loads(a.notes_json) if getattr(a, "notes_json", None) else None
    cp = save_workspace_checkpoint(
        a.workspace_id,
        role=getattr(a, "role", None),
        agent_id=getattr(a, "agent", None),
        task_summary=getattr(a, "task", None),
        verified_fact_ids=verified,
        pending_queue=pending,
        open_blockers=blockers,
        notes=notes,
    )
    print(json.dumps({"op": "workspace_save", "checkpoint": cp}, indent=2, ensure_ascii=False))
    return 0


def cmd_batch_get(a):
    """Fetch multiple entities in a single call with full enrichment (status_flags, caveats, coverage_warnings)."""
    from .cli_read import _project_fields, _resolve_single_read
    from .acl import assert_subject_readable
    from .read_status import _safe_suspect_items

    role = getattr(a, "role", None) or "observer"
    check_role(role, "read")
    st = cached_state()
    raw_set = getattr(a, "input_set", None)
    if raw_set in (None, "@head"):
        set_id = "@head"
        snap = resolve_head(st)
    else:
        set_id = default_input_set(st) if raw_set == "default" else raw_set
        snap = resolve(st, set_id)

    targets = []
    for raw in (a.targets or []):
        for part in raw.split(","):
            if part.strip():
                targets.append(part.strip())
    if getattr(a, "kind", None):
        for eid, ent in sorted(snap["entities"].items()):
            if ent.get("kind") == a.kind and eid not in targets:
                targets.append(eid)
    if not targets:
        raise SotError("batch-get requires at least one target ID or --kind <kind>")

    fields = [f.strip() for f in (getattr(a, "fields", None) or "").split(",") if f.strip()] or None
    suspect_items = _safe_suspect_items(st)
    results = {}
    for t in targets:
        canon, _ = resolve_entity_alias(st, t, snap_entities=snap["entities"])
        assert_subject_readable(st, canon, role=role)
        rec = _resolve_single_read(a, st, snap, set_id, t, suspect_items=suspect_items)
        results[t] = _project_fields(rec, fields)

    receipt = {
        "op": "batch_get",
        "role": role,
        **({"read_mode": __import__("sot_pkg.governed_reads", fromlist=["parse_read_mode"]).parse_read_mode(getattr(a, "read_mode", None), st=st)} if __import__("sot_pkg.governed_reads", fromlist=["is_governed_reads_active"]).is_governed_reads_active(st, explicit_mode=getattr(a, "read_mode", None)) else {}),
        "input_set": set_id,
        "input_set_hash": snap["input_set_hash"],
        "log_head": state_head(st)[1],
    }
    compact = bool(getattr(a, "compact", False))
    dump_kw = {"separators": (",", ":"), "ensure_ascii": False} if compact else {"indent": 2, "ensure_ascii": False}
    print(json.dumps({"read_receipt": receipt, "count": len(results), "results": results}, **dump_kw))
    return 0


def attach_cr_read_args(sp, read_p=None, query_p=None):
    if read_p is not None:
        read_p.add_argument(
            "--context", dest="context_filter",
            help="filter $context_values fields (e.g. 'mode=normal,period=Year 1' or JSON object)",
        )
    if query_p is not None:
        query_p.add_argument(
            "--full", action="store_true",
            help="enrich returned entity records with status_flags, coverage_warnings, field_caveats, and context summaries",
        )
    # Attach --tx-id to all mutating subparsers (QA-06)
    for name, parser in sp.choices.items():
        if name in _MUTATING_CMDS:
            _attach_tx_id_recursive(parser)


def register_cr_read_subcommands(sp):
    # artifact-coverage
    ac = sp.add_parser("artifact-coverage", help="record or inspect per-page artifact extraction coverage (FR-18)")
    ac_sp = ac.add_subparsers(dest="cov_cmd", required=True)
    acr = ac_sp.add_parser("record", help="record per-page extraction states on a document/artifact entity")
    acr.add_argument("entity_id")
    acr.add_argument("--page", type=int)
    acr.add_argument("--state", choices=list(PAGE_COVERAGE_STATES))
    acr.add_argument("--confidence", type=float)
    acr.add_argument("--linked-entities", dest="linked_entities", help="comma-separated entity IDs extracted from this page")
    acr.add_argument("--artifact-field", dest="artifact_field")
    acr.add_argument("--notes")
    acr.add_argument("--pages-json", dest="pages_json", help="JSON array of {page, state, confidence?, linked_entities?, notes?}")
    acr.add_argument("--total-pages", dest="total_pages", type=int, default=None, help="Total page count of the source document (coverage = parsed/total)")
    acr.add_argument("--role", required=True)
    acr.add_argument("--actor")
    acr.add_argument("--rationale")
    acr.add_argument("--evidence", action="append", default=[])
    acr.add_argument("--expected-head")
    acr.add_argument("--dry-run", action="store_true")
    acr.set_defaults(fn=cmd_artifact_coverage)
    acs = ac_sp.add_parser("show", help="show per-page coverage summary for an entity")
    acs.add_argument("entity_id")
    acs.add_argument("--role")
    acs.add_argument("--json", action="store_true")
    acs.set_defaults(fn=cmd_artifact_coverage)
    acl = ac_sp.add_parser("list", help="list per-page coverage across all tracked documents/artifacts in the store")
    acl.add_argument("--role")
    acl.add_argument("--json", action="store_true")
    acl.set_defaults(fn=cmd_artifact_coverage)

    # alias
    al = sp.add_parser("alias", help="manage and resolve entity aliases and typos (FR-05)")
    al_sp = al.add_subparsers(dest="alias_cmd", required=True)
    ala = al_sp.add_parser("add", help="add one or more aliases to an entity")
    ala.add_argument("entity_id")
    ala.add_argument("aliases", nargs="+")
    ala.add_argument("--role", required=True)
    ala.add_argument("--actor")
    ala.add_argument("--rationale")
    ala.add_argument("--evidence", action="append", default=[])
    ala.add_argument("--expected-head")
    ala.add_argument("--dry-run", action="store_true")
    ala.set_defaults(fn=cmd_alias)
    all_p = al_sp.add_parser("list", help="list registered aliases")
    all_p.add_argument("entity_id", nargs="?")
    all_p.add_argument("--json", action="store_true")
    all_p.set_defaults(fn=cmd_alias)
    alr = al_sp.add_parser("resolve", help="resolve an alias or typo to its canonical entity ID")
    alr.add_argument("term")
    alr.add_argument("--json", action="store_true")
    alr.set_defaults(fn=cmd_alias)

    # context-write
    cw = sp.add_parser("context-write", help="set a context-qualified value on an entity field (FR-02)")
    cw.add_argument("entity_id")
    cw.add_argument("field")
    cw.add_argument("--context", required=True, help="qualifier key=value pairs (e.g. 'mode=normal,period=Year 1') or JSON")
    cw.add_argument("--value", required=True, help="JSON value (quantity or scalar)")
    cw.add_argument("--provenance", help="optional JSON provenance object")
    cw.add_argument("--caveats", help="optional JSON list of caveats/footnotes")
    cw.add_argument("--role", required=True)
    cw.add_argument("--actor")
    cw.add_argument("--rationale")
    cw.add_argument("--evidence", action="append", default=[])
    cw.add_argument("--expected-head")
    cw.add_argument("--dry-run", action="store_true")
    cw.set_defaults(fn=cmd_context_write)

    # workspace
    ws = sp.add_parser("workspace", help="save and resume durable agent workspace checkpoints (QA-02)")
    ws_sp = ws.add_subparsers(dest="ws_cmd", required=True)
    wss = ws_sp.add_parser("save", help="save a workspace checkpoint anchored to current store head")
    wss.add_argument("workspace_id")
    wss.add_argument("--role")
    wss.add_argument("--agent")
    wss.add_argument("--task")
    wss.add_argument("--verified", help="comma-separated verified entity/fact IDs")
    wss.add_argument("--pending-json", dest="pending_json", help="JSON array of pending work items")
    wss.add_argument("--blockers-json", dest="blockers_json", help="JSON array of open blockers")
    wss.add_argument("--notes-json", dest="notes_json", help="JSON object of working notes")
    wss.set_defaults(fn=cmd_workspace)
    wsr = ws_sp.add_parser("resume", help="resume a workspace checkpoint with live store delta")
    wsr.add_argument("workspace_id")
    wsr.add_argument("--role")
    wsr.set_defaults(fn=cmd_workspace)
    wsl = ws_sp.add_parser("list", help="list all saved workspace checkpoints")
    wsl.set_defaults(fn=cmd_workspace)
    wsd = ws_sp.add_parser("delete", help="delete a completed workspace checkpoint")
    wsd.add_argument("workspace_id")
    wsd.set_defaults(fn=cmd_workspace)

    # batch-get
    bg = sp.add_parser("batch-get", help="fetch multiple entities in one call with full enrichment")
    bg.add_argument("targets", nargs="*", help="entity IDs, aliases, or comma-separated IDs")
    bg.add_argument("--kind", help="fetch all entities of this kind")
    bg.add_argument("--set", dest="input_set"); bg.add_argument("--read-mode", default=None, help="governed read mode: governing | head | baseline:<id>")
    bg.add_argument("--role")
    bg.add_argument("--fields", help="comma-separated fields to project")
    bg.add_argument("--context", dest="context_filter", help="filter $context_values fields")
    bg.add_argument("--normalized", action="store_true")
    bg.add_argument("--include-candidates", action="store_true")
    bg.add_argument("--compact", action="store_true")
    bg.set_defaults(fn=cmd_batch_get)
