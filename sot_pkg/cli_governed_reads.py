"""CLI subcommands for v3 Governed Reads (§3.12, INV-23)."""
import argparse
import json

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, check_role, now_iso, state_head
from .governed_reads import (
    get_issued_revision,
    parse_read_mode,
    require_governed_reads_migrated,
    resolve_display_item,
    resolve_entity_read,
    resolve_field,
)
from .governed_reads_events import plan_governed_reads_migration


def _parse_json_arg(raw, flag):
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except Exception as exc:
        raise SotError(f"invalid JSON for {flag}: {exc}")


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
        "evidence": __import__("sot_pkg.subject_registry", fromlist=["parse_evidence_items"]).parse_evidence_items(getattr(a, "evidence", None)),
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
    from .schema_registry import GOVERNED_READS_SCHEMA_VERSION, get_store_schema_version, record_schema_upgrade
    st = cached_state()
    plan = plan_governed_reads_migration(st)
    plan["previous_schema_version"] = get_store_schema_version()
    plan["schema_version"] = GOVERNED_READS_SCHEMA_VERSION
    if not getattr(a, "apply", False):
        print(json.dumps({"dry_run": True, **plan}, indent=2, ensure_ascii=False))
        return 0
    rc = _gr_commit("governed_reads.migrated", "store", plan, a)
    if rc == 0 and not getattr(a, "dry_run", False):
        record_schema_upgrade()
    return rc


def cmd_gr_accept(a):
    payload = {
        "field": a.field,
        "stage": getattr(a, "stage", None) or "design",
        "operating_case": getattr(a, "operating_case", None) or "normal",
        "as_working_basis": bool(getattr(a, "as_working_basis", False)),
    }
    if getattr(a, "event_id", None):
        payload["target_event_id"] = a.event_id
    if getattr(a, "change_order", None):
        payload["change_order_ref"] = a.change_order
    if getattr(a, "supersedes", None):
        payload["supersedes_event_id"] = a.supersedes
    if getattr(a, "supersedes_ids", None):
        payload["supersedes_event_ids"] = [x.strip() for x in a.supersedes_ids.split(",") if x.strip()]
    if getattr(a, "base_version", None) is not None:
        payload["base_version"] = int(a.base_version)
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
    payload = {"consumer_class": a.consumer_class}
    if getattr(a, "kind", None):
        payload["consumer_kind"] = a.kind
    if getattr(a, "item_key", None):
        payload["item_key"] = a.item_key
    defn = _parse_json_arg(getattr(a, "definition", None), "--definition") if getattr(a, "definition", None) else {}
    if not isinstance(defn, dict):
        raise SotError("[INV-23.display_only_forbids_calculation] --definition must be a JSON object")
    if getattr(a, "fact_ref", None):
        defn["fact_ref"] = _parse_json_arg(a.fact_ref, "--fact-ref")
    if getattr(a, "unit", None):
        defn["unit"] = a.unit
    if getattr(a, "fmt", None):
        defn["format"] = a.fmt
    if getattr(a, "label", None):
        defn["label"] = a.label
    if getattr(a, "precision", None) is not None:
        defn["precision"] = int(a.precision)
    if getattr(a, "expression", None):
        defn["expression"] = a.expression
    if defn:
        payload["definition"] = defn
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
    st = cached_state()
    require_governed_reads_migrated(st, "governed-reads show-issued")
    rev = get_issued_revision(st, a.view_id, revision=getattr(a, "revision", None))
    if rev is None:
        raise SotError(f"[INV-23.unknown_issued_revision] no issued revision found for view '{a.view_id}'")
    print(json.dumps({"view_id": a.view_id, "issued_revision": rev}, indent=2, ensure_ascii=False))
    return 0


def cmd_gr_display_item(a):
    st = cached_state()
    require_governed_reads_migrated(st, "governed-reads display-item")
    res = resolve_display_item(
        st, a.view_id, a.item_key, a.entity, a.field,
        read_mode=getattr(a, "read_mode", None),
        unit=getattr(a, "unit", None),
        fmt=getattr(a, "fmt", None),
        compact=bool(getattr(a, "compact", False)),
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def cmd_gr_resolve(a):
    st = cached_state()
    require_governed_reads_migrated(st, "governed-reads resolve")
    if getattr(a, "field", None):
        res = resolve_field(
            st, a.entity_id, a.field,
            read_mode=getattr(a, "read_mode", None),
            stage=getattr(a, "stage", None),
            operating_case=getattr(a, "operating_case", None),
            compact=bool(getattr(a, "compact", False)),
        )
    else:
        res = resolve_entity_read(
            st, a.entity_id,
            read_mode=getattr(a, "read_mode", None),
            stage=getattr(a, "stage", None),
            operating_case=getattr(a, "operating_case", None),
            compact=bool(getattr(a, "compact", False)),
        )
        if res is None and a.entity_id in (st.get("bindings") or {}):
            from .calcs_dag import binding_state
            from .core import hydrate_binding
            from .governed_reads_envelope import attach_calc_binding_envelope
            b = hydrate_binding(st, a.entity_id)
            res = attach_calc_binding_envelope(st, dict(b, state=binding_state(st, b)))
        if res is None and isinstance(a.entity_id, str) and a.entity_id.startswith("calc:") and "@" in a.entity_id:
            from .cases_dag import resolve_multicase_selector_read
            res = resolve_multicase_selector_read(st, a.entity_id)
        if res is None:
            raise SotError(f"[INV-23.unknown_entity] unknown entity '{a.entity_id}'")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


def _attach_gr_args(sub, ap):
    if sub == "migrate":
        ap.add_argument("--apply", action="store_true")
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        return cmd_gr_migrate
    if sub == "accept":
        ap.add_argument("entity_id")
        ap.add_argument("--field", required=True)
        ap.add_argument("--event-id")
        ap.add_argument("--value")
        ap.add_argument("--unit")
        ap.add_argument("--stage", default="design")
        ap.add_argument("--operating-case", dest="operating_case", default="normal")
        ap.add_argument("--as-working-basis", "--working-basis", dest="as_working_basis", action="store_true")
        ap.add_argument("--change-order", dest="change_order")
        ap.add_argument("--supersedes", help="prior governing acceptance event_id being superseded")
        ap.add_argument("--supersedes-ids", dest="supersedes_ids", help="comma-separated acceptance event_ids when resolving a conflict")
        ap.add_argument("--base-version", dest="base_version", type=int, help="base entity_version of the governing acceptance being superseded")
        ap.add_argument("--evidence", action="append", default=[])
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        return cmd_gr_accept
    if sub == "dispose":
        ap.add_argument("entity_id")
        ap.add_argument("--field", required=True)
        ap.add_argument("--event-id", required=True)
        ap.add_argument("--disposition", required=True, choices=["refused", "rejected", "withdrawn", "superseded"])
        ap.add_argument("--reason")
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        return cmd_gr_dispose
    if sub == "classify":
        ap.add_argument("consumer_id")
        ap.add_argument("--class", dest="consumer_class", required=True, choices=["display_only", "judgement"])
        ap.add_argument("--kind")
        ap.add_argument("--item-key", dest="item_key")
        ap.add_argument("--definition", help="JSON object definition (display_only allows only fact_ref, unit, format, label, precision)")
        ap.add_argument("--fact-ref", dest="fact_ref")
        ap.add_argument("--unit")
        ap.add_argument("--format", dest="fmt")
        ap.add_argument("--label")
        ap.add_argument("--precision", type=int)
        ap.add_argument("--expression")
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        return cmd_gr_classify
    if sub == "issue-view":
        ap.add_argument("view_id")
        ap.add_argument("--revision", required=True)
        ap.add_argument("--baseline")
        ap.add_argument("--entities")
        ap.add_argument("--items")
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        return cmd_gr_issue_view
    if sub == "show-issued":
        ap.add_argument("view_id")
        ap.add_argument("--revision")
        return cmd_gr_show_issued
    if sub == "display-item":
        ap.add_argument("view_id")
        ap.add_argument("item_key")
        ap.add_argument("--entity", required=True)
        ap.add_argument("--field", required=True)
        ap.add_argument("--read-mode", dest="read_mode")
        ap.add_argument("--unit")
        ap.add_argument("--format", dest="fmt")
        ap.add_argument("--compact", action="store_true")
        return cmd_gr_display_item
    if sub == "resolve":
        ap.add_argument("entity_id")
        ap.add_argument("--field")
        ap.add_argument("--read-mode", dest="read_mode")
        ap.add_argument("--stage")
        ap.add_argument("--operating-case", dest="operating_case")
        ap.add_argument("--compact", action="store_true")
        return cmd_gr_resolve
    raise SotError(f"unknown governed-reads subcommand: {sub}")


def build_governed_reads_subparser(key):
    sub = key[1]
    ap = argparse.ArgumentParser(prog=f"sot.py governed-reads {sub}")
    fn = _attach_gr_args(sub, ap)
    return ap, fn


def register_governed_reads_subparsers(sp):
    p = sp.add_parser("governed-reads", help="v3 governed reads commands (migrate, accept, dispose, classify, issue-view, show-issued, display-item, resolve)")
    sub = p.add_subparsers(dest="gr_sub", required=True)
    for _, sname in GOVERNED_READS_VERB_SUBS:
        sp_sub = sub.add_parser(sname)
        fn = _attach_gr_args(sname, sp_sub)
        sp_sub.set_defaults(fn=fn)
