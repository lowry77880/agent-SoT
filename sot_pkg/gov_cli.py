"""CLI commands for clean-room governance features (FR-16, FR-25, FR-22, FR-08, FR-26, FR-27)."""
import json
import os

from .core import SotError, cached_state, check_role, now_iso
from .schema_check import append_event
from .gov_principals import (
    MATURITY_LEVELS,
    clear_principal_context,
    list_subsystem_maturity,
    read_bypass_audit,
    read_revoked_principals,
    resolve_token_principal,
    revoke_principal,
    set_principal_context,
)
from .gov_rules import (
    HOLD_KINDS,
    audit_verified_interface_signoffs,
    blocking_hold_items,
    interface_party_signoffs,
    is_hold_item_open,
    matching_interface_boundaries,
    query_rejected_alternatives,
)


def _parse_evidence_args(raw_list):
    out = []
    for item in (raw_list or []):
        s = str(item or "").strip()
        if not s:
            continue
        if ":" in s and s.split(":", 1)[0] in (
            "document", "drawing", "code_citation", "standard", "calculation",
            "statement", "assumption", "event", "entity", "decision", "note", "approval", "web_source",
        ):
            k, ref = s.split(":", 1)
            out.append({"kind": k, "ref": ref})
        else:
            out.append({"kind": "document", "ref": s})
    return out
from .handover import build_handover_brief, render_handover_markdown


def bind_cli_principal_from_args(a):
    """If --principal-token / SOT_PRINCIPAL_TOKEN is given, bind server-side principal context."""
    tok = getattr(a, "principal_token", None) or os.environ.get("SOT_PRINCIPAL_TOKEN")
    pfile = getattr(a, "principals_file", None) or os.environ.get("SOT_PRINCIPALS_FILE")
    if not tok:
        return None
    if not pfile:
        raise SotError("[FR-22.principals_file_required] --principal-token requires --principals-file or SOT_PRINCIPALS_FILE")
    try:
        info = resolve_token_principal(
            pfile,
            tok,
            claimed_actor=getattr(a, "actor", None),
            claimed_role=getattr(a, "role", None),
        )
    except SotError as exc:
        if str(exc).startswith("[FR-22.identity_binding]"):
            from .identity_errors import raise_cli_agent_error
            raise_cli_agent_error(a, pfile, tok)
        raise
    set_principal_context(
        principal_type=info.get("principal_type", "agent"),
        assurance="token_bound",
        party=info.get("party"),
        actor=info["actor"],
        role=info["role"],
        roles=info.get("roles"),
        known_parties=info.get("known_parties"),
        known_actors=info.get("known_actors"),
        external_system=info.get("external_system"),
    )
    if getattr(a, "actor", None) is None:
        setattr(a, "actor", info["actor"])
    if getattr(a, "role", None) is None:
        setattr(a, "role", info["role"])
    if getattr(a, "party", None) is None and info.get("party"):
        setattr(a, "party", info["party"])
    return info


def run_with_principal(a, fn):
    bind_cli_principal_from_args(a)
    try:
        return fn(a)
    finally:
        clear_principal_context()


def cmd_rejected_alt(a):
    st = cached_state()
    action = getattr(a, "ra_cmd", None) or "list"
    if action in ("list", "query"):
        items = query_rejected_alternatives(
            st,
            subject=getattr(a, "subject", None),
            subsystem=getattr(a, "subsystem", None),
            decision=getattr(a, "decision", None),
            topic=getattr(a, "topic", None),
            phase=getattr(a, "phase", None),
            query=getattr(a, "query", None),
        )
        print(json.dumps({"count": len(items), "rejected_alternatives": items}, indent=2, ensure_ascii=False))
        return 0
    if action == "add":
        check_role(a.role, "propose")
        sid = a.id
        if sid in (st.get("entities") or {}):
            raise SotError(f"rejected_alternative '{sid}' already exists")
        data = {
            "option": a.option,
            "reason": a.reason,
            "evidence_refs": list(a.evidence_ref or []),
            "decider": a.decider,
            "phase": a.phase,
            "reopen_conditions": list(a.reopen_condition or []),
            "decision_ref": a.decision_ref,
        }
        if a.subsystem:
            data["subsystem"] = a.subsystem
        if a.topic:
            data["topic"] = a.topic
        refs = [a.decision_ref] + ([a.subsystem] if a.subsystem and a.subsystem != a.decision_ref else [])
        ev = {
            "type": "entity.created",
            "subject": sid,
            "actor": a.actor or f"{a.role}-cli",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Record rejected alternative: {a.option}",
            "evidence": [{"kind": "document", "ref": r} for r in data["evidence_refs"]],
            "parents": [],
            "input_set": None,
            "status": "Verified",
            "payload": {
                "kind": "rejected_alternative",
                "title": a.title or f"Rejected: {a.option}",
                "data": data,
                "refs": refs,
                "tags": list(a.tag or []),
            },
        }
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": sid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown rejected-alt action '{action}'")


def cmd_hold(a):
    st = cached_state()
    action = getattr(a, "hold_cmd", None) or "list"
    if action == "list":
        items = []
        for sid, ent in sorted((st.get("entities") or {}).items()):
            if ent.get("kind") != "hold_item":
                continue
            if getattr(a, "open_only", False) and not is_hold_item_open(ent):
                continue
            d = ent.get("data") or {}
            items.append({
                "subject": sid, "title": ent.get("title"), "status": ent.get("status"),
                "hold_kind": d.get("hold_kind", "HOLD"), "hold_status": d.get("hold_status", "open"),
                "owner": d.get("owner"), "closure_phase": d.get("closure_phase"),
                "blocks": d.get("blocks") or [], "reason": d.get("reason"),
            })
        print(json.dumps({"count": len(items), "holds": items}, indent=2, ensure_ascii=False))
        return 0
    if action == "add":
        check_role(a.role, "propose")
        sid = a.id
        if sid in (st.get("entities") or {}):
            raise SotError(f"hold_item '{sid}' already exists")
        data = {
            "hold_kind": a.hold_kind,
            "hold_status": "open",
            "blocks": list(a.blocks or []),
            "owner": a.owner,
            "closure_phase": a.closure_phase,
            "reason": a.reason or a.rationale or "",
        }
        ev = {
            "type": "entity.created",
            "subject": sid,
            "actor": a.actor or f"{a.role}-cli",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Register {a.hold_kind} blocking {', '.join(data['blocks'])}",
            "evidence": _parse_evidence_args(getattr(a, "evidence", None)),
            "parents": [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"kind": "hold_item", "title": a.title or f"{a.hold_kind}: {sid}", "data": data, "refs": list(data["blocks"])},
        }
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": sid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    if action == "close":
        ent = (st.get("entities") or {}).get(a.id)
        if not ent or ent.get("kind") != "hold_item":
            raise SotError(f"unknown hold_item '{a.id}'")
        ev = {
            "type": "entity.revised",
            "subject": a.id,
            "actor": a.actor or f"{a.role}-cli",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Close hold_item {a.id}",
            "evidence": _parse_evidence_args(getattr(a, "evidence", None)),
            "parents": [ent["history"][-1]] if ent.get("history") else [],
            "input_set": None,
            "status": ent.get("status", "Preliminary"),
            "payload": {"data": {"hold_status": "closed", "closure_note": a.rationale or ""}},
        }
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.id, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown hold action '{action}'")


def cmd_interface(a):
    st = cached_state()
    action = getattr(a, "if_cmd", None) or "list"
    if action == "list":
        items = []
        for sid, ent in sorted((st.get("entities") or {}).items()):
            if ent.get("kind") != "interface_boundary":
                continue
            d = ent.get("data") or {}
            items.append({
                "subject": sid, "title": ent.get("title"), "status": ent.get("status"),
                "interface_point": d.get("interface_point"), "parties": d.get("parties") or [],
                "controlled_targets": d.get("controlled_targets") or [],
                "protective_devices": d.get("protective_devices") or [],
                "party_signoffs": interface_party_signoffs(st, sid, ent),
            })
        print(json.dumps({"count": len(items), "interface_boundaries": items}, indent=2, ensure_ascii=False))
        return 0
    if action == "check":
        bounds = matching_interface_boundaries(st, a.target)
        out = [{"subject": bid, "parties": (b.get("data") or {}).get("parties", [])} for bid, b in bounds]
        print(json.dumps({"target": a.target, "boundaries": out}, indent=2, ensure_ascii=False))
        return 0
    if action == "add":
        check_role(a.role, "propose")
        sid = a.id
        if sid in (st.get("entities") or {}):
            raise SotError(f"interface_boundary '{sid}' already exists")
        data = {
            "interface_point": a.point or sid,
            "parties": list(a.party_name or []),
            "controlled_targets": list(a.target or []),
            "protective_devices": list(a.protective_device or []),
        }
        ev = {
            "type": "entity.created",
            "subject": sid,
            "actor": a.actor or f"{a.role}-cli",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Define interface boundary {sid}",
            "evidence": _parse_evidence_args(getattr(a, "evidence", None)),
            "parents": [],
            "input_set": None,
            "status": getattr(a, "status", None) or "Preliminary",
            "payload": {"kind": "interface_boundary", "title": a.title or f"Interface: {data['interface_point']}", "data": data, "refs": list(data["controlled_targets"])},
        }
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": sid, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown interface action '{action}'")


def cmd_maturity(a):
    st = cached_state()
    action = getattr(a, "mat_cmd", None) or "list"
    if action == "list":
        items = list_subsystem_maturity(st)
        print(json.dumps({"count": len(items), "subsystems": items}, indent=2, ensure_ascii=False))
        return 0
    if action == "get":
        ent = (st.get("entities") or {}).get(a.subject)
        if not ent:
            raise SotError(f"unknown subject '{a.subject}'")
        d = ent.get("data") or {}
        print(json.dumps({
            "subject": a.subject, "kind": ent.get("kind"), "title": ent.get("title"),
            "maturity_level": d.get("maturity_level"), "completed_gates": d.get("completed_gates") or [],
        }, indent=2, ensure_ascii=False))
        return 0
    if action == "set":
        check_role(a.role, "propose")
        ent = (st.get("entities") or {}).get(a.subject)
        if not ent:
            raise SotError(f"unknown subject '{a.subject}'")
        patch = {}
        if a.level:
            patch["maturity_level"] = a.level
        if a.gate:
            existing = list((ent.get("data") or {}).get("completed_gates") or [])
            for g in a.gate:
                existing.append({"gate": g, "completed_at": now_iso(), "by": a.actor or a.role})
            patch["completed_gates"] = existing
        ev = {
            "type": "entity.revised",
            "subject": a.subject,
            "actor": a.actor or f"{a.role}-cli",
            "role": a.role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Update maturity for {a.subject}",
            "evidence": _parse_evidence_args(getattr(a, "evidence", None)),
            "parents": [ent["history"][-1]] if ent.get("history") else [],
            "input_set": None,
            "status": ent.get("status", "Preliminary"),
            "payload": {"data": patch},
        }
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.subject, "event": sealed}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown maturity action '{action}'")


def cmd_handover(a):
    st = cached_state()
    brief = build_handover_brief(st, scope=getattr(a, "scope", None), phase=getattr(a, "phase", None))
    if getattr(a, "json", False):
        print(json.dumps(brief, indent=2, ensure_ascii=False))
    else:
        print(render_handover_markdown(brief))
    return 0


def cmd_governance_audit(a):
    records = read_bypass_audit()
    st = cached_state()
    iface_violations = audit_verified_interface_signoffs(st)
    revoked = read_revoked_principals()
    if getattr(a, "json", False):
        print(json.dumps({
            "count": len(records),
            "bypass_attempts": records,
            "interface_signoff_violations_count": len(iface_violations),
            "interface_signoff_violations": iface_violations,
            "revoked_principals_count": len(revoked),
            "revoked_principals": revoked,
            "ok": len(iface_violations) == 0,
        }, indent=2, ensure_ascii=False))
    else:
        print(f"governance bypass attempts: {len(records)}")
        for r in records:
            print(f"- {r.get('timestamp')} [{r.get('rule')}] {r.get('event_type')} on {r.get('subject')} by {r.get('actor')} ({r.get('principal_type')}/{r.get('actor_assurance')}): {r.get('reason')}")
        if iface_violations:
            print(f"verified interface sign-off violations: {len(iface_violations)}")
            for v in iface_violations:
                print(f"- {v['message']}")
        if revoked:
            print(f"revoked principals: {len(revoked)}")
            for rv in revoked:
                print(f"- {rv.get('timestamp')} actor={rv.get('revoked_actor')} by={rv.get('revoked_by')} reason={rv.get('reason')}")
    return 0 if not iface_violations else 1


def cmd_principal(a):
    action = getattr(a, "pr_cmd", None) or "list-revoked"
    if action == "list-revoked":
        recs = read_revoked_principals()
        if getattr(a, "json", False):
            print(json.dumps({"count": len(recs), "revoked_principals": recs}, indent=2, ensure_ascii=False))
        else:
            print(f"revoked principals: {len(recs)}")
            for rv in recs:
                print(f"- {rv.get('timestamp')} actor={rv.get('revoked_actor')} by={rv.get('revoked_by')} ({rv.get('revoked_by_role')}) reason={rv.get('reason')}")
        return 0
    if action == "revoke":
        pfile = getattr(a, "principals_file", None) or os.environ.get("SOT_PRINCIPALS_FILE")
        rec = revoke_principal(
            actor=getattr(a, "target_actor", None),
            token=getattr(a, "target_token", None),
            principals_file=pfile,
            reason=getattr(a, "reason", "") or "",
            revoker_actor=getattr(a, "actor", None),
            revoker_role=getattr(a, "role", None),
        )
        print(json.dumps({"revoked": True, "record": rec}, indent=2, ensure_ascii=False))
        return 0
    raise SotError(f"unknown principal action '{action}'")


def register_gov_cli(sp, parent_parser=None):
    """Register FR-16, FR-25, FR-22, FR-08, FR-26, FR-27 CLI subcommands."""
    if parent_parser is not None:
        parent_parser.add_argument("--principal-token", default=None, help="Bearer token for token-bound principal identity")
        parent_parser.add_argument("--principals-file", default=None, help="Server-side principals JSON file for token binding")
    if hasattr(sp, "choices") and "approve" in sp.choices:
        sp.choices["approve"].add_argument("--party", default=None, help="Organization/party identifier for dual-party interface approvals (FR-08)")
        sp.choices["approve"].add_argument("--change-request", dest="change_request", default=None, help="Bind this approval to a specific change_request ID (FR-08)")
        sp.choices["approve"].add_argument("--payload-hash", dest="payload_hash", default=None, help="Bind this approval to a canonical SHA-256 change payload hash (FR-08)")

    # rejected-alt
    p_ra = sp.add_parser("rejected-alt", help="Record or query first-class rejected alternatives (FR-16)")
    p_ra.add_argument("--json", action="store_true")
    p_ra.set_defaults(fn=cmd_rejected_alt)
    ra_sp = p_ra.add_subparsers(dest="ra_cmd")
    ra_add = ra_sp.add_parser("add", help="Record a rejected alternative")
    ra_add.add_argument("id")
    ra_add.add_argument("--option", required=True)
    ra_add.add_argument("--reason", required=True)
    ra_add.add_argument("--evidence-ref", action="append", required=True)
    ra_add.add_argument("--decider", required=True)
    ra_add.add_argument("--phase", required=True)
    ra_add.add_argument("--decision-ref", required=True)
    ra_add.add_argument("--reopen-condition", action="append", default=[])
    ra_add.add_argument("--subsystem", default=None)
    ra_add.add_argument("--topic", default=None)
    ra_add.add_argument("--title", default=None)
    ra_add.add_argument("--tag", action="append", default=[])
    ra_add.add_argument("--role", default="contributor")
    ra_add.add_argument("--actor", default=None)
    ra_add.add_argument("--rationale", default="")
    ra_add.add_argument("--dry-run", action="store_true")
    for name in ("list", "query"):
        ra_q = ra_sp.add_parser(name, help="Query rejected alternatives")
        ra_q.add_argument("--subject", default=None)
        ra_q.add_argument("--subsystem", default=None)
        ra_q.add_argument("--decision", default=None)
        ra_q.add_argument("--topic", default=None)
        ra_q.add_argument("--phase", default=None)
        ra_q.add_argument("--query", default=None)
        ra_q.add_argument("--json", action="store_true")

    # hold
    p_h = sp.add_parser("hold", help="Manage first-class hold_item entities with blocks[] (FR-25)")
    p_h.add_argument("--json", action="store_true")
    p_h.set_defaults(fn=cmd_hold)
    h_sp = p_h.add_subparsers(dest="hold_cmd")
    h_add = h_sp.add_parser("add", help="Create a hold_item")
    h_add.add_argument("id")
    h_add.add_argument("--blocks", action="append", required=True)
    h_add.add_argument("--owner", required=True)
    h_add.add_argument("--hold-kind", default="HOLD", choices=HOLD_KINDS)
    h_add.add_argument("--closure-phase", default="Detailed Design")
    h_add.add_argument("--reason", default="")
    h_add.add_argument("--title", default=None)
    h_add.add_argument("--role", default="reviewer")
    h_add.add_argument("--actor", default=None)
    h_add.add_argument("--rationale", default="")
    h_add.add_argument("--evidence", action="append", default=[])
    h_add.add_argument("--dry-run", action="store_true")
    h_ls = h_sp.add_parser("list", help="List hold_item entities")
    h_ls.add_argument("--open-only", action="store_true")
    h_ls.add_argument("--json", action="store_true")
    h_cl = h_sp.add_parser("close", help="Close/release a hold_item")
    h_cl.add_argument("id")
    h_cl.add_argument("--role", default="reviewer")
    h_cl.add_argument("--actor", default=None)
    h_cl.add_argument("--rationale", default="")
    h_cl.add_argument("--evidence", action="append", default=[])
    h_cl.add_argument("--dry-run", action="store_true")

    # interface
    p_if = sp.add_parser("interface", help="Manage multi-org interface_boundary entities (FR-08)")
    p_if.add_argument("--json", action="store_true")
    p_if.set_defaults(fn=cmd_interface)
    if_sp = p_if.add_subparsers(dest="if_cmd")
    if_add = if_sp.add_parser("add", help="Create an interface_boundary")
    if_add.add_argument("id")
    if_add.add_argument("--party-name", action="append", required=True)
    if_add.add_argument("--target", action="append", required=True)
    if_add.add_argument("--point", default=None)
    if_add.add_argument("--protective-device", action="append", default=[])
    if_add.add_argument("--title", default=None)
    if_add.add_argument("--status", default="Preliminary", help="Initial status (default: Preliminary; Verified requires both party sign-offs)")
    if_add.add_argument("--role", default="contributor")
    if_add.add_argument("--actor", default=None)
    if_add.add_argument("--rationale", default="")
    if_add.add_argument("--evidence", action="append", default=[])
    if_add.add_argument("--dry-run", action="store_true")
    if_ls = if_sp.add_parser("list", help="List interface_boundary entities")
    if_ls.add_argument("--json", action="store_true")
    if_ck = if_sp.add_parser("check", help="Check boundaries controlling a target")
    if_ck.add_argument("target")
    if_ck.add_argument("--json", action="store_true")

    # maturity
    p_m = sp.add_parser("maturity", help="Track per-subsystem maturity_level and completed gates (FR-26)")
    p_m.add_argument("--json", action="store_true")
    p_m.set_defaults(fn=cmd_maturity)
    m_sp = p_m.add_subparsers(dest="mat_cmd")
    m_ls = m_sp.add_parser("list", help="List subsystem maturity levels")
    m_ls.add_argument("--json", action="store_true")
    m_get = m_sp.add_parser("get", help="Get maturity for one subject")
    m_get.add_argument("subject")
    m_get.add_argument("--json", action="store_true")
    m_set = m_sp.add_parser("set", help="Set maturity_level and/or record completed gates")
    m_set.add_argument("subject")
    m_set.add_argument("--level", choices=MATURITY_LEVELS, default=None)
    m_set.add_argument("--gate", action="append", default=[])
    m_set.add_argument("--role", default="reviewer")
    m_set.add_argument("--actor", default=None)
    m_set.add_argument("--rationale", default="")
    m_set.add_argument("--evidence", action="append", default=[])
    m_set.add_argument("--dry-run", action="store_true")

    # handover
    p_ho = sp.add_parser("handover", help="Generate structured phase handover brief (FR-16/FR-25/FR-26/FR-27)")
    p_ho.set_defaults(fn=cmd_handover)
    p_ho.add_argument("--scope", default=None)
    p_ho.add_argument("--phase", default=None)
    p_ho.add_argument("--json", action="store_true")

    # governance-audit
    p_au = sp.add_parser("governance-audit", help="Inspect logged governance bypass attempts (FR-22)")
    p_au.set_defaults(fn=cmd_governance_audit)
    p_au.add_argument("--json", action="store_true")

    # principal (credential revocation)
    p_pr = sp.add_parser("principal", help="Manage principal credentials and mid-run revocation (FR-22)")
    p_pr.add_argument("--json", action="store_true")
    p_pr.set_defaults(fn=cmd_principal)
    pr_sp = p_pr.add_subparsers(dest="pr_cmd")
    pr_rev = pr_sp.add_parser("revoke", help="Revoke an agent/principal credential mid-run (admin or human admin/reviewer)")
    pr_rev.add_argument("--target-actor", "--revoke-actor", dest="target_actor", default=None, help="Actor name to revoke")
    pr_rev.add_argument("--target-token", "--revoke-token", dest="target_token", default=None, help="Specific bearer token to revoke")
    pr_rev.add_argument("--reason", default="", help="Reason for revoking this credential")
    pr_rev.add_argument("--role", default=None, help="Revoker role (if not token-bound)")
    pr_rev.add_argument("--actor", default=None, help="Revoker actor (if not token-bound)")
    pr_ls = pr_sp.add_parser("list-revoked", help="List revoked principal records")
    pr_ls.add_argument("--json", action="store_true")
