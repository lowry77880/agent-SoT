"""CLI subcommands for v3 Governed Reads (§3.12, INV-23)."""
import argparse
import json

def _parse_json_arg(raw, flag):
    if raw is None: return None
    try: return json.loads(raw)
    except Exception as exc: raise SotError(f"invalid JSON for {flag}: {exc}")
from .commit_gate import commit_events_locked
from .core import SotError, cached_state, check_role, now_iso, state_head
from .governed_reads import (
    get_issued_revision,
    parse_read_mode,
    resolve_display_item,
    resolve_entity_read,
    resolve_field,
)
from .governed_reads_events import plan_governed_reads_migration

GOVERNED_READS_VERB_SUBS = (
    ("governed-reads", "migrate"),
    ("governed-reads", "accept"),
    ("governed-reads", "dispose"),
    ("governed-reads", "classify"),
    ("governed-reads", "issue-view"),
    ("governed-reads", "show-issued"),
    ("governed-reads", "display-item"),
    ("governed-reads", "resolve"),
)


def _gr_commit(ev_type, subject, payload, a):
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "contributor"
    actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{role}.agent"
    rationale = getattr(a, "rationale", None) or f"{ev_type} {subject}"
    ev = {
        "type": ev_type,
        "subject": subject,
        "actor": actor,
        "role": role,
        "rationale": rationale,
        "payload": payload,
        "evidence": [{"kind": "note", "ref": str(e)} for e in (getattr(a, "evidence", None) or [])],
        "parents": list(getattr(a, "parents", None) or []),
        "status": "Verified" if ev_type in ("fact.accepted", "view.issued", "governed_reads.migrated") else "Preliminary",
    }
    if pctx.get("principal_type"):
        ev["principal_type"] = pctx["principal_type"]
    sealed = commit_events_locked([ev], dry_run=bool(getattr(a, "dry_run", False)))
    out = {"ok": True, "dry_run": bool(getattr(a, "dry_run", False)), "committed": len(sealed), "events": sealed}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_gr_migrate(a):
    st = cached_state()
    plan = plan_governed_reads_migration(st)
    if not getattr(a, "apply", False):
        print(json.dumps({"dry_run": True, **plan}, indent=2, ensure_ascii=False))
        return 0
    return _gr_commit("governed_reads.migrated", "store", plan, a)


def cmd_gr_accept(a):
    payload = {
        "field": a.field,
        "stage": getattr(a, "stage", None) or "design",
        "operating_case": getattr(a, "operating_case", None) or "normal",
        "as_working_basis": bool(getattr(a, "as_working_basis", False)),
        "parallel_conflict": bool(getattr(a, "parallel_conflict", False)),
    }
    if getattr(a, "event_id", None):
        payload["target_event_id"] = a.event_id
    if getattr(a, "change_order", None):
        payload["change_order_ref"] = a.change_order
    if getattr(a, "supersedes", None):
        payload["supersedes_event_id"] = a.supersedes
    if getattr(a, "value", None) is not None:
        payload["value"] = _parse_json_arg(a.value, "--value")
    if getattr(a, "unit", None):
        payload["unit"] = a.unit
    return _gr_commit("fact.accepted", a.entity_id, payload, a)


def cmd_gr_dispose(a):
    payload = {
        "field": a.field,
        "target_event_id": a.event_id,
        "disposition": a.disposition,
        "reason": getattr(a, "reason", None) or getattr(a, "rationale", None) or a.disposition,
    }
    return _gr_commit("fact.proposal_disposed", a.entity_id, payload, a)


def cmd_gr_classify(a):
    payload = {
        "consumer_class": a.consumer_class,
        "transform": getattr(a, "transform", None) or "none",
    }
    if getattr(a, "kind", None):
        payload["consumer_kind"] = a.kind
    if getattr(a, "item_key", None):
        payload["item_key"] = a.item_key
    if getattr(a, "fact_ref", None):
        payload["fact_ref"] = _parse_json_arg(a.fact_ref, "--fact-ref")
    if getattr(a, "unit", None):
        payload["unit"] = a.unit
    if getattr(a, "format", None):
        payload["format"] = a.format
    if getattr(a, "expression", None):
        payload["expression"] = a.expression
    if getattr(a, "formula", None):
        payload["formula"] = a.formula
    return _gr_commit("consumer.classified", a.consumer_id, payload, a)


def cmd_gr_issue_view(a):
    payload = {"revision": a.revision}
    if getattr(a, "baseline", None):
        payload["baseline_id"] = a.baseline
    if getattr(a, "entities", None):
        payload["entities"] = [x.strip() for x in a.entities.split(",") if x.strip()]
    if getattr(a, "items", None):
        payload["items"] = _parse_json_arg(a.items, "--items")
    return _gr_commit("view.issued", a.view_id, payload, a)


def cmd_gr_show_issued(a):
    role = getattr(a, "role", None) or "observer"
    check_role(role, "read")
    st = cached_state()
    rec = get_issued_revision(st, a.view_id, revision=getattr(a, "revision", None))
    if rec is None:
        raise SotError(f"no issued revision found for '{a.view_id}'")
    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0


def cmd_gr_display_item(a):
    role = getattr(a, "role", None) or "observer"
    check_role(role, "read")
    st = cached_state()
    mode = parse_read_mode(getattr(a, "read_mode", None), st=st)
    out = resolve_display_item(
        st, a.view_id, a.item_key, a.entity, a.field,
        read_mode=mode, unit=getattr(a, "unit", None), fmt=getattr(a, "format", None),
        compact=bool(getattr(a, "compact", False)),
    )
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_gr_resolve(a):
    role = getattr(a, "role", None) or "observer"
    check_role(role, "read")
    st = cached_state()
    mode = parse_read_mode(getattr(a, "read_mode", None), st=st)
    compact = bool(getattr(a, "compact", False))
    if getattr(a, "field", None):
        out = resolve_field(
            st, a.entity_id, a.field, read_mode=mode,
            stage=getattr(a, "stage", None), operating_case=getattr(a, "operating_case", None),
            compact=compact,
        )
    else:
        out = resolve_entity_read(
            st, a.entity_id, read_mode=mode,
            stage=getattr(a, "stage", None), operating_case=getattr(a, "operating_case", None),
            compact=compact,
        )
        if out is None:
            raise SotError(f"unknown entity '{a.entity_id}'")
    dump_kw = {"separators": (",", ":"), "ensure_ascii": False} if compact else {"indent": 2, "ensure_ascii": False}
    print(json.dumps(out, **dump_kw))
    return 0


def _add_write_args(ap):
    ap.add_argument("--role", default="contributor")
    ap.add_argument("--actor", default=None)
    ap.add_argument("--rationale", default=None)
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--parent", dest="parents", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")


def _configure_gr_subparser(ap, key):
    if key == ("governed-reads", "migrate"):
        ap.add_argument("--apply", action="store_true", help="Commit governed_reads.migrated event (default: dry-run preview)")
        _add_write_args(ap)
        return cmd_gr_migrate
    if key == ("governed-reads", "accept"):
        ap.add_argument("entity_id")
        ap.add_argument("--field", required=True)
        ap.add_argument("--event-id", default=None)
        ap.add_argument("--stage", default="design")
        ap.add_argument("--operating-case", default="normal")
        ap.add_argument("--as-working-basis", action="store_true")
        ap.add_argument("--change-order", default=None)
        ap.add_argument("--supersedes", default=None)
        ap.add_argument("--parallel-conflict", action="store_true")
        ap.add_argument("--value", default=None)
        ap.add_argument("--unit", default=None)
        _add_write_args(ap)
        return cmd_gr_accept
    if key == ("governed-reads", "dispose"):
        ap.add_argument("entity_id")
        ap.add_argument("--field", required=True)
        ap.add_argument("--event-id", required=True)
        ap.add_argument("--disposition", required=True, choices=["refused", "rejected", "withdrawn", "superseded"])
        ap.add_argument("--reason", default=None)
        _add_write_args(ap)
        return cmd_gr_dispose
    if key == ("governed-reads", "classify"):
        ap.add_argument("consumer_id")
        ap.add_argument("--class", dest="consumer_class", required=True, choices=["display_only", "judgement"])
        ap.add_argument("--kind", default=None)
        ap.add_argument("--item-key", default=None)
        ap.add_argument("--fact-ref", default=None)
        ap.add_argument("--transform", default="none")
        ap.add_argument("--unit", default=None)
        ap.add_argument("--format", default=None)
        ap.add_argument("--expression", default=None)
        ap.add_argument("--formula", default=None)
        _add_write_args(ap)
        return cmd_gr_classify
    if key == ("governed-reads", "issue-view"):
        ap.add_argument("view_id")
        ap.add_argument("--revision", required=True)
        ap.add_argument("--baseline", default=None)
        ap.add_argument("--entities", default=None)
        ap.add_argument("--items", default=None)
        _add_write_args(ap)
        return cmd_gr_issue_view
    if key == ("governed-reads", "show-issued"):
        ap.add_argument("view_id")
        ap.add_argument("--revision", default=None)
        ap.add_argument("--role", default="observer")
        return cmd_gr_show_issued
    if key == ("governed-reads", "display-item"):
        ap.add_argument("view_id")
        ap.add_argument("item_key")
        ap.add_argument("--entity", required=True)
        ap.add_argument("--field", required=True)
        ap.add_argument("--read-mode", default=None)
        ap.add_argument("--unit", default=None)
        ap.add_argument("--format", default=None)
        ap.add_argument("--compact", action="store_true")
        ap.add_argument("--role", default="observer")
        return cmd_gr_display_item
    if key == ("governed-reads", "resolve"):
        ap.add_argument("entity_id")
        ap.add_argument("--field", default=None)
        ap.add_argument("--read-mode", default=None)
        ap.add_argument("--stage", default=None)
        ap.add_argument("--operating-case", default=None)
        ap.add_argument("--compact", action="store_true")
        ap.add_argument("--role", default="observer")
        return cmd_gr_resolve
    raise SotError(f"unknown governed-reads command {key}")


def build_governed_reads_subparser(key):
    ap = argparse.ArgumentParser(prog=f"sot.py {key[0]} {key[1]}")
    fn = _configure_gr_subparser(ap, key)
    return ap, fn


def register_governed_reads_subparsers(sp):
    gp = sp.add_parser("governed-reads", help="v3 governed reads: accept, dispose, classify, issue-view, migrate, resolve")
    gsp = gp.add_subparsers(dest="gr_cmd", required=True)
    subs = [
        ("migrate", "opt-in governed reads migration (infers acceptance only from real approvals/baselines)"),
        ("accept", "accept a field value as governing"),
        ("dispose", "refuse, reject, withdraw, or supersede a pending proposal"),
        ("classify", "classify a consumer as display_only or judgement"),
        ("issue-view", "issue a pinned revision of a view or drawing"),
        ("show-issued", "inspect a pinned issued revision"),
        ("display-item", "resolve a display_only item with changed-since-last-issue status"),
        ("resolve", "resolve an entity or field via the shared governed read resolver"),
    ]
    for sname, shelp in subs:
        subp = gsp.add_parser(sname, help=shelp)
        fn = _configure_gr_subparser(subp, ("governed-reads", sname))
        subp.set_defaults(fn=fn)
