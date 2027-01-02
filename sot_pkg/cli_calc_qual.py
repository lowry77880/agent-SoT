"""CLI subcommands for Calculator Qualification & Shared Versions (§3.13, INV-24)."""
import argparse
import json

from .calc_qual import (
    ensure_cq_state,
    plan_calc_qual_migration,
    resolve_calculator_version,
    resolve_library_store,
    verify_library_version_pin,
)
from .commit_gate import commit_events_locked
from .core import SotError, cached_state

CALC_QUAL_VERB_SUBS = (
    ("calc-qual", "register"),
    ("calc-qual", "publish"),
    ("calc-qual", "submit-review"),
    ("calc-qual", "qualify"),
    ("calc-qual", "deprecate"),
    ("calc-qual", "withdraw"),
    ("calc-qual", "adopt"),
    ("calc-qual", "decline"),
    ("calc-qual", "sync-library"),
    ("calc-qual", "alerts"),
    ("calc-qual", "show"),
    ("calc-qual", "migrate"),
)


def _jparse(raw, flag):
    if raw is None:
        return None
    if isinstance(raw, (dict, list)):
        return raw
    try:
        return json.loads(raw)
    except Exception as exc:
        raise SotError(f"invalid JSON for {flag}: {exc}")


def _cq_commit(ev_type, subject, payload, a):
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
        "status": "Verified" if ev_type in ("calculator.qualified", "calculator_qualification.migrated") else "Preliminary",
    }
    if pctx.get("principal_type"):
        ev["principal_type"] = pctx["principal_type"]
    sealed = commit_events_locked([ev], dry_run=bool(getattr(a, "dry_run", False)))
    out = {"ok": True, "dry_run": bool(getattr(a, "dry_run", False)), "committed": len(sealed), "events": sealed}
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_cq_register(a):
    payload = {
        "title": getattr(a, "title", None) or a.calculator_id,
        "description": getattr(a, "description", None) or "",
        "discipline": getattr(a, "discipline", None) or "process",
    }
    return _cq_commit("calculator.registered", a.calculator_id, payload, a)


def cmd_cq_publish(a):
    payload = {
        "version": a.version,
        "code_sha256": a.code_sha256,
        "method_basis": a.method_basis,
        "validity_envelope": _jparse(a.validity_envelope, "--validity-envelope"),
        "reference_cases": _jparse(a.reference_cases, "--reference-cases"),
        "known_limits": _jparse(getattr(a, "known_limits", None), "--known-limits") or [],
    }
    return _cq_commit("calculator.version_published", a.calculator_id, payload, a)


def cmd_cq_submit_review(a):
    return _cq_commit("calculator.submitted_for_review", a.calculator_id, {"version": a.version}, a)


def cmd_cq_qualify(a):
    return _cq_commit("calculator.qualified", a.calculator_id, {"version": a.version}, a)


def cmd_cq_deprecate(a):
    return _cq_commit("calculator.deprecated", a.calculator_id, {"version": a.version, "reason": getattr(a, "reason", None) or getattr(a, "rationale", None) or "deprecated"}, a)


def cmd_cq_withdraw(a):
    return _cq_commit("calculator.withdrawn", a.calculator_id, {"version": a.version, "reason": getattr(a, "reason", None) or ""}, a)


def cmd_cq_adopt(a):
    lib = resolve_library_store(getattr(a, "library_path", None), getattr(a, "library_store_id", None))
    lib_v = resolve_calculator_version(lib["state"], a.calculator_id, a.version)
    if not isinstance(lib_v, dict):
        raise SotError(f"[INV-24.unknown_version] library '{lib['store_id']}' has no version '{a.version}' for '{a.calculator_id}'")
    payload = {
        "version": a.version,
        "code_sha256": getattr(a, "code_sha256", None) or lib_v.get("code_sha256"),
        "library_store_id": lib["store_id"],
        "library_path": lib["path"],
        "qualification_event_id": lib_v.get("qualification_event_id"),
        "qualifier": lib_v.get("qualifier"),
        "qualified_at": lib_v.get("qualified_at"),
        "method_basis": lib_v.get("method_basis"),
        "validity_envelope": lib_v.get("validity_envelope") or {},
    }
    if getattr(a, "change_order", None):
        payload["change_order_ref"] = a.change_order
    if getattr(a, "rerun_proposals", None):
        payload["rerun_proposals"] = _jparse(a.rerun_proposals, "--rerun-proposals")
    from .calc_qual_events import _has_frozen_handover
    st_now = cached_state()
    if _has_frozen_handover(st_now):
        from .gov_principals import get_principal_context
        pctx = get_principal_context()
        ev1 = {
            "type": "calculator.adopted", "subject": a.calculator_id,
            "actor": getattr(a, "actor", None) or pctx.get("actor") or a.role, "role": a.role,
            "rationale": getattr(a, "rationale", None) or f"calculator.adopted {a.calculator_id}",
            "payload": payload, "evidence": __import__("sot_pkg.subject_registry", fromlist=["parse_evidence_items"]).parse_evidence_items(getattr(a, "evidence", None)),
            "parents": list(getattr(a, "parents", None) or []), "status": "Preliminary",
        }
        for k in ("principal_type", "party", "actor_assurance"):
            if pctx.get(k): ev1[k] = pctx[k]
        ev2 = {
            "type": "calculator.qualification_evidence_captured", "subject": a.calculator_id,
            "actor": ev1["actor"], "role": ev1["role"],
            "rationale": f"Capture post-handover qualification evidence for adopted {a.calculator_id}@{a.version}",
            "payload": {"baseline_id": "post_handover_adoption", "records": [{
                "source": "post_handover_adoption", "calculator_id": a.calculator_id, "version": a.version,
                "code_sha256": payload["code_sha256"], "library_store_id": payload["library_store_id"],
                "qualification_event_id": payload.get("qualification_event_id"), "qualifier": payload.get("qualifier"),
                "qualified_at": payload.get("qualified_at"), "method_basis": payload.get("method_basis"),
                "validity_envelope": payload.get("validity_envelope") or {},
            }]},
            "evidence": [{"kind": "note", "ref": f"post_handover_adopt:{a.calculator_id}@{a.version}"}],
            "parents": [], "status": "Preliminary",
        }
        for k in ("principal_type", "party", "actor_assurance"):
            if pctx.get(k): ev2[k] = pctx[k]
        sealed = commit_events_locked([ev1, ev2], dry_run=bool(getattr(a, "dry_run", False)))
        print(json.dumps({"ok": True, "dry_run": bool(getattr(a, "dry_run", False)), "committed": len(sealed), "events": sealed}, indent=2, ensure_ascii=False))
        return 0
    return _cq_commit("calculator.adopted", a.calculator_id, payload, a)


def cmd_cq_decline(a):
    payload = {
        "version": a.version,
        "library_store_id": getattr(a, "library_store_id", None) or "",
        "reason": getattr(a, "reason", None) or "",
    }
    return _cq_commit("calculator.adoption_declined", a.calculator_id, payload, a)


def cmd_cq_sync_library(a):
    st = cached_state()
    cq = ensure_cq_state(st)
    lib = resolve_library_store(getattr(a, "library_path", None), getattr(a, "library_store_id", None))
    lib_cq = ensure_cq_state(lib["state"])
    evs = []
    from .gov_principals import get_principal_context
    pctx = get_principal_context()
    has_tok = pctx.get("actor_assurance") == "token_bound"
    role = getattr(a, "role", None) or (pctx.get("role") if has_tok else None) or "contributor"
    actor = getattr(a, "actor", None) or (pctx.get("actor") if has_tok else None) or f"{role}.agent"
    for cid, ad in sorted((cq.get("adoptions") or {}).items()):
        if not isinstance(ad, dict):
            continue
        if ad.get("library_store_id") and ad["library_store_id"] != lib["store_id"]:
            continue
        lib_c = (lib_cq.get("calculators") or {}).get(cid) or {}
        lib_vers = lib_c.get("versions") or {}
        cur_v = str(ad.get("version") or "")
        # 1. Propagate withdrawal of adopted version
        cur_lv = lib_vers.get(cur_v)
        verify_library_version_pin(cur_lv, ad.get("code_sha256"), ad.get("qualification_event_id"), cid, cur_v)
        if isinstance(cur_lv, dict) and cur_lv.get("status") == "withdrawn" and ad.get("status") != "withdrawn":
            evs.append({
                "type": "calculator.withdrawal_propagated",
                "subject": cid,
                "actor": actor,
                "role": role,
                "rationale": f"library {lib['store_id']} withdrew {cid}@{cur_v}",
                "payload": {"version": cur_v, "library_store_id": lib["store_id"], "reason": cur_lv.get("withdrawal_reason") or "withdrawn in library"},
                "evidence": [{"kind": "note", "ref": f"library:{lib['store_id']}"}],
                "parents": [],
                "status": "Preliminary",
            })
        # 1a. Propagate withdrawal for any older version still referenced by active bindings
        for _bv in sorted({str(b.get("calculator_version") or "") for b in (st.get("bindings") or {}).values() if isinstance(b, dict) and not b.get("retired") and b.get("calculator_id") == cid and not b.get("calculator_withdrawn")}):
            if _bv and _bv != cur_v and isinstance(lib_vers.get(_bv), dict) and lib_vers[_bv].get("status") == "withdrawn":
                evs.append({
                    "type": "calculator.withdrawal_propagated",
                    "subject": cid, "actor": actor, "role": role,
                    "rationale": f"library {lib['store_id']} withdrew {cid}@{_bv} (still referenced by active binding)",
                    "payload": {"version": _bv, "library_store_id": lib["store_id"], "reason": lib_vers[_bv].get("withdrawal_reason") or "withdrawn in library"},
                    "evidence": [{"kind": "note", "ref": f"library:{lib['store_id']}"}],
                    "parents": [], "status": "Preliminary",
                })
        # 1b. Reflect deprecation info (never suspect) if adopted version was deprecated in library
        if isinstance(cur_lv, dict) and cur_lv.get("status") == "deprecated" and ad.get("status") == "qualified":
            evs.append({
                "type": "calculator.adoption_review_opened",
                "subject": cid,
                "actor": actor,
                "role": role,
                "rationale": f"library {lib['store_id']} deprecated adopted version {cid}@{cur_v}",
                "payload": {
                    "version": cur_v,
                    "code_sha256": cur_lv.get("code_sha256"),
                    "library_store_id": lib["store_id"],
                    "library_path": lib["path"],
                    "current_version_deprecated": True,
                },
                "evidence": [{"kind": "note", "ref": f"library:{lib['store_id']}"}],
                "parents": [],
                "status": "Preliminary",
            })
        # 2. Open adoption review for any newer qualified version not yet adopted or declined
        for ver, lv in sorted(lib_vers.items()):
            if ver == cur_v or lv.get("status") != "qualified":
                continue
            rkey = f"{cid}@{ver}"
            existing_rev = (cq.get("adoption_reviews") or {}).get(rkey)
            if isinstance(existing_rev, dict) and existing_rev.get("status") in ("open", "adopted", "declined", "adopted_then_rolled_back"):
                continue
            evs.append({
                "type": "calculator.adoption_review_opened",
                "subject": cid,
                "actor": actor,
                "role": role,
                "rationale": f"new qualified version {cid}@{ver} available in {lib['store_id']}",
                "payload": {
                    "version": ver,
                    "code_sha256": lv.get("code_sha256"),
                    "library_store_id": lib["store_id"],
                    "library_path": lib["path"],
                },
                "evidence": [{"kind": "note", "ref": f"library:{lib['store_id']}"}],
                "parents": [],
                "status": "Preliminary",
            })
    sealed = commit_events_locked(evs, dry_run=bool(getattr(a, "dry_run", False))) if evs else []
    print(json.dumps({"ok": True, "library_store_id": lib["store_id"], "synced_events": len(sealed), "events": sealed}, indent=2, ensure_ascii=False))
    return 0


def cmd_cq_alerts(a):
    st = cached_state()
    cq = ensure_cq_state(st)
    open_revs = [v for v in (cq.get("adoption_reviews") or {}).values() if isinstance(v, dict) and v.get("status") == "open"]
    withdrawn_ads = [v for v in (cq.get("adoptions") or {}).values() if isinstance(v, dict) and v.get("status") == "withdrawn"]
    print(json.dumps({"open_adoption_reviews": open_revs, "withdrawn_adoptions": withdrawn_ads}, indent=2, ensure_ascii=False))
    return 0


def cmd_cq_show(a):
    st = cached_state()
    cq = ensure_cq_state(st)
    cid = getattr(a, "calculator_id", None)
    if cid:
        ad = (cq.get("adoptions") or {}).get(cid)
        revs = {k: v for k, v in (cq.get("adoption_reviews") or {}).items() if v.get("calculator_id") == cid}
        hist = []
        if isinstance(ad, dict):
            for h in (ad.get("history") or []):
                hv = str(h.get("version") or "")
                rv = revs.get(f"{cid}@{hv}") or {}
                hist.append(dict(h, decision_status=rv.get("status") or h.get("status")))
            cur_copy = {k: v for k, v in ad.items() if k != "history"}
            cur_copy["decision_status"] = "adopted"
            hist.append(cur_copy)
        out = {
            "calculator_id": cid,
            "local": (cq.get("calculators") or {}).get(cid),
            "adoption": ad,
            "adoption_history": hist,
            "change_order_ref": ad.get("change_order_ref") if isinstance(ad, dict) else None,
            "reviews": revs,
        }
    else:
        out = cq
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def cmd_cq_migrate(a):
    from .schema_registry import CALC_QUAL_SCHEMA_VERSION, get_store_schema_version, record_schema_upgrade
    st = cached_state()
    plan = plan_calc_qual_migration(st)
    plan["previous_schema_version"] = get_store_schema_version()
    plan["schema_version"] = CALC_QUAL_SCHEMA_VERSION
    if not getattr(a, "apply", False):
        print(json.dumps({"dry_run": True, **plan}, indent=2, ensure_ascii=False))
        return 0
    rc = _cq_commit("calculator_qualification.migrated", "store", plan, a)
    if rc == 0 and not getattr(a, "dry_run", False):
        record_schema_upgrade(new_version=CALC_QUAL_SCHEMA_VERSION)
    return rc


def _attach_cq_args(sub, ap):
    if sub == "register":
        ap.add_argument("calculator_id", help="calculator entity ID (required prefix 'calculator:', e.g. calculator:reactor_hmb)")
        ap.add_argument("--title")
        ap.add_argument("--description")
        ap.add_argument("--discipline")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_register
    if sub == "publish":
        ap.add_argument("calculator_id")
        ap.add_argument("--version", required=True)
        ap.add_argument("--code-sha256", dest="code_sha256", required=True)
        ap.add_argument("--method-basis", dest="method_basis", required=True)
        ap.add_argument("--validity-envelope", dest="validity_envelope", required=True, help="validity envelope bounds as inline JSON or @file.json")
        ap.add_argument("--reference-cases", dest="reference_cases", required=True, help="reference test cases as inline JSON array or @file.json")
        ap.add_argument("--known-limits", dest="known_limits", help="known limits as inline JSON array or @file.json")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_publish
    if sub in ("submit-review", "qualify"):
        ap.add_argument("calculator_id")
        ap.add_argument("--version", required=True)
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_submit_review if sub == "submit-review" else cmd_cq_qualify
    if sub in ("deprecate", "withdraw"):
        ap.add_argument("calculator_id")
        ap.add_argument("--version", required=True)
        ap.add_argument("--reason")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_deprecate if sub == "deprecate" else cmd_cq_withdraw
    if sub == "adopt":
        ap.add_argument("calculator_id")
        ap.add_argument("--version", required=True)
        ap.add_argument("--library-path", dest="library_path")
        ap.add_argument("--library-store-id", dest="library_store_id")
        ap.add_argument("--code-sha256", dest="code_sha256")
        ap.add_argument("--change-order", dest="change_order")
        ap.add_argument("--rerun-proposals", dest="rerun_proposals")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_adopt
    if sub == "decline":
        ap.add_argument("calculator_id")
        ap.add_argument("--version", required=True)
        ap.add_argument("--library-store-id", dest="library_store_id")
        ap.add_argument("--reason")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_decline
    if sub == "sync-library":
        ap.add_argument("--library-path", dest="library_path")
        ap.add_argument("--library-store-id", dest="library_store_id")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_sync_library
    if sub == "alerts":
        return cmd_cq_alerts
    if sub == "show":
        ap.add_argument("calculator_id", nargs="?")
        return cmd_cq_show
    if sub == "migrate":
        ap.add_argument("--apply", action="store_true")
        ap.add_argument("--role"); ap.add_argument("--actor"); ap.add_argument("--rationale"); ap.add_argument("--dry-run", action="store_true")
        return cmd_cq_migrate
    raise SotError(f"unknown calc-qual subcommand: {sub}")


def build_calc_qual_subparser(key):
    sub = key[1]
    ap = argparse.ArgumentParser(prog=f"sot.py calc-qual {sub}")
    fn = _attach_cq_args(sub, ap)
    return ap, fn


def register_calc_qual_subparsers(sp):
    p = sp.add_parser("calc-qual", help="v3 calculator qualification and shared library adoption (§3.13, INV-24)")
    sub = p.add_subparsers(dest="cq_sub", required=True)
    for _, sname in CALC_QUAL_VERB_SUBS:
        sp_sub = sub.add_parser(sname)
        fn = _attach_cq_args(sname, sp_sub)
        sp_sub.set_defaults(fn=fn)
