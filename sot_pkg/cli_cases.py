"""CLI subcommands for Multi-Case Operating Envelopes (§3.14, INV-25). Stdlib-only."""
import argparse
import json

from .cases import (
    compute_binding_envelope,
    effective_binding_membership_hash,
    ensure_cases_state,
    is_cases_active,
    resolve_case_id,
    resolve_case_set_members,
)
from .cases_dag import execute_multicase_binding, is_multicase_binding, multicase_binding_state
from .cases_migrate import build_migration_events, plan_cases_migration
from .commit_gate import commit_events_locked
from .core import SotError, cached_state
from .subject_registry import parse_evidence_items

CASES_VERB_SUBS = (
    ("case", "define"),
    ("case", "override"),
    ("case", "activate"),
    ("case", "retire"),
    ("case", "reactivate"),
    ("case", "list"),
    ("case", "show"),
    ("case", "mark-na"),
    ("case-set", "define"),
    ("case-set", "update"),
    ("case-set", "list"),
    ("case-set", "show"),
    ("cases", "migrate"),
    ("cases", "envelope"),
    ("cases", "run"),
    ("store", "declare-test-mode"),
    ("store", "enable-experimental"),
    ("view", "export"),
)


def _jparse(raw, flag):
    if raw is None:
        return None
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception as exc:
        raise SotError(f"invalid JSON for {flag}: {exc}") from exc


def _case_commit(ev_type, subject, payload, a):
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
        "evidence": parse_evidence_items(getattr(a, "evidence", None)),
        "parents": list(getattr(a, "parents", None) or []),
        "status": "Verified" if ev_type in ("cases.migrated", "case.activated", "case.retired", "case.reactivated") else "Preliminary",
    }
    if pctx.get("principal_type"):
        ev["principal_type"] = pctx["principal_type"]
    if has_tok and pctx.get("token_id"):
        ev["token_id"] = pctx["token_id"]
    if getattr(a, "change_order", None):
        payload["change_order_id"] = a.change_order
    dry_run = bool(getattr(a, "dry_run", False))
    sealed = commit_events_locked([ev], dry_run=dry_run)
    print(json.dumps({"ok": True, "dry_run": dry_run, "event": sealed[0]}, indent=2, ensure_ascii=False))
    return 0


def cmd_case_define(a):
    ov = _jparse(a.overrides, "--overrides") if getattr(a, "overrides", None) else {}
    aliases = [s.strip() for s in (a.aliases or "").split(",") if s.strip()] if getattr(a, "aliases", None) else []
    tags = [s.strip() for s in (a.tags or "").split(",") if s.strip()] if getattr(a, "tags", None) else []
    payload = {
        "label": a.label or a.case_id,
        "category": a.category or "normal",
        "extends": a.extends,
        "scope": _jparse(a.scope, "--scope") if (a.scope and a.scope.startswith("[")) else (a.scope or "*"),
        "aliases": aliases,
        "tags": tags,
        "overrides": ov,
        "description": a.description or "",
        "lifecycle_state": "active" if getattr(a, "activate", False) else "draft",
    }
    return _case_commit("case.defined", a.case_id, payload, a)


def cmd_case_override(a):
    ov = _jparse(a.overrides, "--overrides")
    if not isinstance(ov, dict):
        raise SotError("--overrides must be a JSON object mapping entity_id -> {field: value}")
    return _case_commit("case.override_updated", a.case_id, {"overrides": ov}, a)


def cmd_case_activate(a):
    return _case_commit("case.activated", a.case_id, {"reason": a.reason or a.rationale or "activate case"}, a)


def cmd_case_retire(a):
    return _case_commit("case.retired", a.case_id, {"reason": a.reason or a.rationale or ""}, a)


def cmd_case_reactivate(a):
    return _case_commit("case.reactivated", a.case_id, {"reason": a.reason or a.rationale or "reactivate case"}, a)


def cmd_case_list(a):
    st = cached_state()
    cs = ensure_cases_state(st)
    items = []
    for cid, rec in sorted(cs["cases"].items()):
        if getattr(a, "category", None) and rec.get("category") != a.category:
            continue
        if getattr(a, "state", None) and rec.get("lifecycle_state") != a.state:
            continue
        items.append(rec)
    print(json.dumps({"ok": True, "experimental": True, "migrated": is_cases_active(st), "cases": items}, indent=2, ensure_ascii=False))
    return 0


def cmd_case_show(a):
    st = cached_state()
    cs = ensure_cases_state(st)
    cid = resolve_case_id(st, a.case_id)
    if cid is None:
        raise SotError(f"[INV-25.unknown_case] unknown operating_case '{a.case_id}'")
    print(json.dumps({"ok": True, "experimental": True, "case": cs["cases"][cid]}, indent=2, ensure_ascii=False))
    return 0


def cmd_case_mark_na(a):
    payload = {"case_id": a.case_id, "reason": a.reason or a.rationale or ""}
    return _case_commit("case.not_applicable_declared", a.binding_id, payload, a)


def cmd_case_set_define(a):
    mode = a.mode or ("explicit" if getattr(a, "cases", None) else "dynamic")
    query = _jparse(a.query, "--query") if getattr(a, "query", None) else {}
    if getattr(a, "categories", None):
        query["categories"] = [s.strip() for s in a.categories.split(",") if s.strip()]
    cids = [s.strip() for s in a.cases.split(",") if s.strip()] if getattr(a, "cases", None) else []
    payload = {"mode": mode, "query": query, "case_ids": cids, "rationale": a.rationale or ""}
    return _case_commit("case_set.defined", a.case_set_id, payload, a)


def cmd_case_set_update(a):
    payload = {}
    if getattr(a, "mode", None):
        payload["mode"] = a.mode
    if getattr(a, "query", None):
        payload["query"] = _jparse(a.query, "--query")
    if getattr(a, "categories", None):
        payload.setdefault("query", {})["categories"] = [s.strip() for s in a.categories.split(",") if s.strip()]
    if getattr(a, "cases", None) is not None:
        payload["case_ids"] = [s.strip() for s in a.cases.split(",") if s.strip()]
    if getattr(a, "rationale", None):
        payload["rationale"] = a.rationale
    return _case_commit("case_set.updated", a.case_set_id, payload, a)


def cmd_case_set_list(a):
    st = cached_state()
    cs = ensure_cases_state(st)
    out = []
    for csid, rec in sorted(cs["case_sets"].items()):
        mem = resolve_case_set_members(st, csid)
        out.append({**rec, "resolved_members": mem["members"], "membership_hash": mem["membership_hash"]})
    print(json.dumps({"ok": True, "experimental": True, "case_sets": out}, indent=2, ensure_ascii=False))
    return 0


def cmd_case_set_show(a):
    st = cached_state()
    cs = ensure_cases_state(st)
    rec = cs["case_sets"].get(a.case_set_id)
    if not isinstance(rec, dict):
        raise SotError(f"[INV-25.unknown_case] unknown case_set '{a.case_set_id}'")
    mem = resolve_case_set_members(st, a.case_set_id)
    print(json.dumps({"ok": True, "experimental": True, "case_set": {**rec, "resolved_members": mem["members"], "membership_hash": mem["membership_hash"]}}, indent=2, ensure_ascii=False))
    return 0


def cmd_cases_migrate(a):
    from .experimental import require_experimental_enabled
    st = cached_state()
    require_experimental_enabled(st, "multicase")
    case_map = _jparse(getattr(a, "case_map", None), "--case-map") if getattr(a, "case_map", None) else None
    env_rules = _jparse(getattr(a, "envelope_rules", None), "--envelope-rules") if getattr(a, "envelope_rules", None) else None
    plan = plan_cases_migration(
        st,
        case_map=case_map,
        case_set_id=getattr(a, "case_set", None),
        binding_id=getattr(a, "binding_id", None),
        base_input_set=getattr(a, "base_input_set", None),
    )
    if not getattr(a, "apply", False):
        print(json.dumps({"ok": True, "preview": True, "plan": plan, "inferred_approvals": 0}, indent=2, ensure_ascii=False))
        return 0
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "approver"
    actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{role}.agent"
    rat = getattr(a, "rationale", None) or "Opt-in INV-25 multi-case migration"
    ev_items = parse_evidence_items(getattr(a, "evidence", None))
    evs = build_migration_events(st, plan, actor=actor, role=role, rationale=rat, evidence=ev_items, pctx=pctx, envelope_rules=env_rules)
    if not evs:
        print(json.dumps({
            "ok": True,
            "already_migrated": True,
            "event": None,
            "events": [],
            "plan": plan,
            "inferred_approvals": 0,
            "materialized": 0,
        }, indent=2, ensure_ascii=False))
        return 0
    co = getattr(a, "change_order", None)
    if co:
        for ev in evs:
            ev.setdefault("payload", {})["change_order"] = co
    sealed = commit_events_locked(evs, dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps({
        "ok": True,
        "event": sealed[0] if sealed else None,
        "events": sealed,
        "plan": plan,
        "inferred_approvals": 0,
        "materialized": len(sealed),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_cases_envelope(a):
    st = cached_state()
    b = (st.get("bindings") or {}).get(a.binding_id)
    if not isinstance(b, dict) or not is_multicase_binding(b):
        raise SotError(f"[INV-25.unknown_case] '{a.binding_id}' is not a multi-case calc binding")
    mst = multicase_binding_state(st, b)
    print(json.dumps({"ok": True, "experimental": True, "binding": a.binding_id, "freshness": mst["freshness"], "cases": mst["cases"], "envelope": mst["envelope"]}, indent=2, ensure_ascii=False))
    return 0


def cmd_cases_run(a):
    from .experimental import require_experimental_enabled
    st = cached_state()
    require_experimental_enabled(st, "multicase")
    b = (st.get("bindings") or {}).get(a.binding_id)
    if not isinstance(b, dict):
        raise SotError(f"[INV-25.unknown_case] '{a.binding_id}' is not a known calc binding")
    if not is_multicase_binding(b):
        iset = b.get("input_set") or "<input_set>"
        raise SotError(
            f"[INV-25.unknown_case] '{a.binding_id}' is a single-case calc binding (no case_set); "
            f"run it with: sot.py recompute -s {iset} --binding {a.binding_id} --role contributor --rationale '...'"
        )
    only = [a.case_id] if getattr(a, "case_id", None) else None
    runs, skipped = execute_multicase_binding(st, b, only_cases=only)
    mst = multicase_binding_state(st, b)
    refresh_envelope = bool((mst.get("envelope") or {}).get("membership_stale") or mst.get("membership_stale"))
    if not runs and not refresh_envelope:
        print(json.dumps({"ok": True, "binding": a.binding_id, "executed": [], "skipped_fresh": skipped, "envelope": mst["envelope"]}, indent=2, ensure_ascii=False))
        return 0
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "contributor"
    actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{role}.agent"
    ev = {
        "type": "calc.case_run_recorded",
        "subject": a.binding_id,
        "actor": actor,
        "role": role,
        "rationale": getattr(a, "rationale", None) or f"Execute multi-case calc '{a.binding_id}' ({len(runs)} case(s))",
        "payload": {"runs": runs, "membership_hash": effective_binding_membership_hash(st, b)},
        "evidence": parse_evidence_items(getattr(a, "evidence", None)),
        "parents": [],
        "status": "Preliminary",
    }
    if pctx.get("principal_type"):
        ev["principal_type"] = pctx["principal_type"]
    if has_tok and pctx.get("token_id"):
        ev["token_id"] = pctx["token_id"]
    sealed = commit_events_locked([ev], dry_run=bool(getattr(a, "dry_run", False)))
    new_st = cached_state()
    new_b = (new_st.get("bindings") or {}).get(a.binding_id) or b
    print(json.dumps({
        "ok": True,
        "binding": a.binding_id,
        "executed": [r["case_id"] for r in runs],
        "skipped_fresh": skipped,
        "event": sealed[0],
        "envelope": multicase_binding_state(new_st, new_b)["envelope"],
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_store_declare_test_mode(a):
    st = cached_state()
    return _case_commit("store.test_mode_declared", st.get("project") or "store", {"mode": "declared", "enabled": True}, a)


def cmd_store_enable_experimental(a):
    st = cached_state()
    if not getattr(a, "evidence", None):
        a.evidence = ["note:sot.py store enable-experimental"]
    return _case_commit("store.experimental_enabled", st.get("project") or "store", {"feature": str(a.feature).strip().lower(), "enabled": True}, a)


def cmd_view_export(a):
    if not getattr(a, "external", False):
        raise SotError("view export currently requires --external")
    from .views import render
    from .test_mode import build_external_export, write_external_export_atomic
    st = cached_state()
    body = render(st, a.view_id, getattr(a, "input_set", None), getattr(a, "format", "markdown"))
    out_path = getattr(a, "output", None)
    clean_body, manifest = build_external_export(st, a.view_id, body, output_path=out_path, write_files=False)
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "contributor"
    actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{role}.agent"
    ev = {
        "type": "view.exported_external",
        "subject": a.view_id,
        "actor": actor,
        "role": role,
        "rationale": getattr(a, "rationale", None) or f"External release export of view '{a.view_id}'",
        "payload": manifest,
        "evidence": parse_evidence_items(getattr(a, "evidence", None)),
        "parents": [],
        "status": "Verified",
    }
    if pctx.get("principal_type"):
        ev["principal_type"] = pctx["principal_type"]
    if has_tok and pctx.get("token_id"):
        ev["token_id"] = pctx["token_id"]
    dry = bool(getattr(a, "dry_run", False))
    sealed = commit_events_locked([ev], dry_run=dry)
    if not dry and out_path:
        write_external_export_atomic(clean_body, manifest, out_path)
    print(json.dumps({"ok": True, "event": sealed[0], "manifest": manifest, "body": clean_body}, indent=2, ensure_ascii=False))
    return 0


def _add_common_write(ap):
    ap.add_argument("--role")
    ap.add_argument("--actor")
    ap.add_argument("--rationale")
    ap.add_argument("--evidence", action="append", default=[])
    ap.add_argument("--change-order")
    ap.add_argument("--dry-run", action="store_true")


def _attach_case_args(group, sub, ap):
    if group == "case":
        if sub == "define":
            ap.add_argument("case_id")
            ap.add_argument("--label")
            ap.add_argument("--category", default="normal")
            ap.add_argument("--extends", "--parent", dest="extends")
            ap.add_argument("--scope", default="*")
            ap.add_argument("--aliases")
            ap.add_argument("--tags")
            ap.add_argument("--overrides")
            ap.add_argument("--description", default="")
            ap.add_argument("--activate", action="store_true")
            _add_common_write(ap)
            return cmd_case_define
        if sub == "override":
            ap.add_argument("case_id")
            ap.add_argument("--overrides", required=True)
            _add_common_write(ap)
            return cmd_case_override
        if sub in ("activate", "retire", "reactivate"):
            ap.add_argument("case_id")
            ap.add_argument("--reason")
            _add_common_write(ap)
            return {"activate": cmd_case_activate, "retire": cmd_case_retire, "reactivate": cmd_case_reactivate}[sub]
        if sub == "list":
            ap.add_argument("--category")
            ap.add_argument("--state")
            return cmd_case_list
        if sub == "show":
            ap.add_argument("case_id")
            return cmd_case_show
        if sub == "mark-na":
            ap.add_argument("binding_id")
            ap.add_argument("case_id")
            ap.add_argument("--reason")
            _add_common_write(ap)
            return cmd_case_mark_na
    if group == "case-set":
        if sub in ("define", "update"):
            ap.add_argument("case_set_id")
            ap.add_argument("--mode", choices=["dynamic", "explicit"])
            ap.add_argument("--query")
            ap.add_argument("--categories")
            ap.add_argument("--cases")
            _add_common_write(ap)
            return cmd_case_set_define if sub == "define" else cmd_case_set_update
        if sub == "list":
            return cmd_case_set_list
        if sub == "show":
            ap.add_argument("case_set_id")
            return cmd_case_set_show
    if group == "cases":
        if sub == "migrate":
            ap.add_argument("--apply", action="store_true")
            ap.add_argument("--case-map", dest="case_map")
            ap.add_argument("--case-set", dest="case_set")
            ap.add_argument("--binding-id", dest="binding_id")
            ap.add_argument("--base-input-set", dest="base_input_set")
            ap.add_argument("--envelope-rules", "--rules", dest="envelope_rules")
            _add_common_write(ap)
            return cmd_cases_migrate
        if sub == "envelope":
            ap.add_argument("binding_id")
            return cmd_cases_envelope
        if sub == "run":
            ap.add_argument("binding_id")
            ap.add_argument("--case", dest="case_id")
            _add_common_write(ap)
            return cmd_cases_run
    if group == "store" and sub == "declare-test-mode":
        _add_common_write(ap)
        return cmd_store_declare_test_mode
    if group == "store" and sub == "enable-experimental":
        ap.add_argument("--feature", required=True)
        _add_common_write(ap)
        return cmd_store_enable_experimental
    if group == "view" and sub == "export":
        ap.add_argument("view_id")
        ap.add_argument("--external", action="store_true")
        ap.add_argument("--output", dest="output")
        ap.add_argument("--input-set", "-s", dest="input_set")
        ap.add_argument("--format", default="markdown")
        _add_common_write(ap)
        return cmd_view_export
    raise SotError(f"unknown cases subcommand: {group} {sub}")


def build_cases_subparser(key):
    group, sub = key
    ap = argparse.ArgumentParser(prog=f"sot.py {group} {sub}")
    fn = _attach_case_args(group, sub, ap)
    return ap, fn


def register_cases_subparsers(sp):
    by_group = {}
    for group, sub in CASES_VERB_SUBS:
        by_group.setdefault(group, []).append(sub)
    helps = {
        "case": "v3 operating cases: define, override, lifecycle, mark-na (§3.14, INV-25)",
        "case-set": "v3 operating case sets: dynamic or explicit membership (§3.14, INV-25)",
        "cases": "v3 multi-case migration, envelope inspection, and selective execution (§3.14, INV-25)",
        "store": "v3 store-level governance declarations (test mode, INV-26)",
    }
    for group, subs in by_group.items():
        if group == "view":
            continue
        p = sp.add_parser(group, help=helps[group])
        subp = p.add_subparsers(dest=f"{group.replace('-', '_')}_sub", required=True)
        for sname in subs:
            sp_sub = subp.add_parser(sname)
            fn = _attach_case_args(group, sname, sp_sub)
            sp_sub.set_defaults(fn=fn)
