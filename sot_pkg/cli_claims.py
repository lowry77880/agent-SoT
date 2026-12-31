"""CLI handlers for v2.0-alpha.3 foundation consolidation: policy, migrate-policy, candidates & claims."""
import copy
import json
import os

from . import core
from .acl import assert_subject_readable, scoped_state
from .claims import (
    ClaimError,
    entity_claims,
    promote_candidate_in_field,
    reject_candidate_in_field,
)
from .core import (
    SotError,
    cached_state,
    check_role,
    load_events,
    now_iso,
    state_head_prev,
)
from .evidence_rules import parse_policy_evidence
from .governance import AuthorityError, load_authority_policy
from .policy import (
    DEFAULT_POLICY_SUBJECT,
    active_policy_from_state,
    build_policy_updated_event,
    check_policy_update_authority,
    policy_history_from_state,
    read_manifest_raw_policy,
)
from .schema_check import append_event
from .temporal import replay_bitemporal

__all__ = [
    "cmd_policy",
    "cmd_migrate_policy",
    "cmd_confirm_candidate",
    "cmd_reject_candidate",
    "cmd_claims",
    "register_claims_subcommands",
    "attach_claims_args",
]


def _load_json_arg(raw):
    if isinstance(raw, dict):
        return raw
    s = str(raw).strip()
    if s.startswith("@"):
        p = s[1:]
        if not os.path.isfile(p):
            raise SotError(f"JSON file '{p}' does not exist")
        return core.read_json(p)
    try:
        return json.loads(s)
    except json.JSONDecodeError as exc:
        raise SotError(f"invalid JSON argument: {exc}")


def cmd_policy(a):
    action = getattr(a, "policy_action", "show")
    if action == "show":
        as_of = getattr(a, "as_of", None)
        if as_of:
            evs = load_events()
            s = str(as_of).strip()
            if s.startswith("evt-") and s[4:].isdigit():
                seq_lim = int(s[4:])
                st = core.replay([e for e in evs if int(e.get("seq", 0)) <= seq_lim])
            elif s.isdigit():
                seq_lim = int(s)
                st = core.replay([e for e in evs if int(e.get("seq", 0)) <= seq_lim])
            else:
                st = replay_bitemporal(evs, as_of=as_of)
        else:
            st = cached_state()
        pol = active_policy_from_state(st) or load_authority_policy(st=st)
        out = {
            "source": pol.get("source", "manifest"),
            "as_of": as_of,
            "policy": pol,
        }
        if getattr(a, "history", False):
            out["history"] = policy_history_from_state(st)
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0

    if action == "update":
        check_role(a.role, "propose")
        st = cached_state()
        raw_pol = _load_json_arg(a.policy)
        ev = build_policy_updated_event(
            raw_pol,
            role=a.role,
            actor=getattr(a, "actor", None) or a.role,
            rationale=a.rationale,
            subject=getattr(a, "subject", None) or DEFAULT_POLICY_SUBJECT,
            approval_ref=getattr(a, "approval_ref", None),
            change_request_ref=getattr(a, "change_request", None),
            evidence=parse_policy_evidence(getattr(a, "evidence", None)),
        )
        check_policy_update_authority(st, ev)
        sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)))
        print(json.dumps({
            "dry_run": bool(getattr(a, "dry_run", False)),
            "appended": not bool(getattr(a, "dry_run", False)),
            "event": sealed,
        }, indent=2, ensure_ascii=False))
        return 0

    raise SotError(f"unknown policy action '{action}'")


def cmd_migrate_policy(a):
    check_role(a.role, "propose")
    st = cached_state()
    if active_policy_from_state(st) is not None and not getattr(a, "force", False):
        raise SotError("in-log governance policy already exists; use 'sot.py policy update' to modify it")
    raw_pol = read_manifest_raw_policy()
    if raw_pol is None:
        if getattr(a, "allow_empty", False):
            raw_pol = {"mode": "off"}
        else:
            raise SotError("no authority_policy or authority_policy_file configured in manifest.json (pass --allow-empty to bootstrap mode='off')")
    ev = build_policy_updated_event(
        raw_pol,
        role=a.role,
        actor=getattr(a, "actor", None) or a.role,
        rationale=getattr(a, "rationale", None) or "Migrate manifest authority_policy into hash-chained event log",
        migration_source="manifest",
    )
    check_policy_update_authority(st, ev)
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps({
        "dry_run": bool(getattr(a, "dry_run", False)),
        "appended": not bool(getattr(a, "dry_run", False)),
        "migrated_from": "manifest",
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def _candidate_author_actor(cand, ent):
    if isinstance(cand, dict) and isinstance(cand.get("author"), dict):
        if cand["author"].get("actor"):
            return cand["author"]["actor"]
        if cand["author"].get("role"):
            return cand["author"]["role"]
    if isinstance(ent, dict) and isinstance(ent.get("provenance"), dict):
        return ent["provenance"].get("actor") or ent["provenance"].get("role")
    return None


def cmd_confirm_candidate(a):
    check_role(a.role, "propose")
    st = cached_state()
    ent = (st.get("entities") or {}).get(a.subject)
    if ent is None:
        raise SotError(f"unknown subject '{a.subject}'")
    data = ent.get("data") or {}
    if a.field not in data:
        raise ClaimError(f"field '{a.field}' not found on '{a.subject}'")
    new_val, picked = promote_candidate_in_field(
        data[a.field],
        candidate_id=getattr(a, "candidate_id", None),
        stage=getattr(a, "stage", None),
    )
    reviewer_actor = getattr(a, "actor", None) or a.role
    author_actor = _candidate_author_actor(picked, ent)
    if author_actor and reviewer_actor == author_actor:
        raise AuthorityError(a.subject, [{
            "guard": "separation_of_duties",
            "field": a.field,
            "message": (
                f"separation of duties violation: actor '{reviewer_actor}' cannot confirm their own "
                f"candidate claim on {a.subject}.{a.field}"
            ),
        }])
    payload = {
        "data": {a.field: new_val},
        "candidate_action": {
            "action": "confirmed",
            "field": a.field,
            "candidate_id": picked.get("candidate_id"),
            "original_author": picked.get("author"),
            "confirmed_by": {"actor": reviewer_actor, "role": a.role},
        },
    }
    if isinstance(picked.get("provenance"), dict):
        payload["field_provenance"] = {a.field: copy.deepcopy(picked["provenance"])}
    if getattr(a, "change_request", None):
        payload["change_request_ref"] = a.change_request
    ev = {
        "type": "entity.revised",
        "subject": a.subject,
        "actor": reviewer_actor,
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": list(getattr(a, "evidence", None) or []),
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Verified"),
        "payload": payload,
    }
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps({
        "dry_run": bool(getattr(a, "dry_run", False)),
        "appended": not bool(getattr(a, "dry_run", False)),
        "confirmed_candidate": picked,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_reject_candidate(a):
    check_role(a.role, "propose")
    st = cached_state()
    ent = (st.get("entities") or {}).get(a.subject)
    if ent is None:
        raise SotError(f"unknown subject '{a.subject}'")
    data = ent.get("data") or {}
    if a.field not in data:
        raise ClaimError(f"field '{a.field}' not found on '{a.subject}'")
    new_val, picked = reject_candidate_in_field(
        data[a.field],
        candidate_id=getattr(a, "candidate_id", None),
        stage=getattr(a, "stage", None),
    )
    reviewer_actor = getattr(a, "actor", None) or a.role
    payload = {
        "data": {a.field: new_val},
        "candidate_action": {
            "action": "rejected",
            "field": a.field,
            "candidate_id": picked.get("candidate_id"),
            "original_author": picked.get("author"),
            "rejected_by": {"actor": reviewer_actor, "role": a.role},
        },
    }
    ev = {
        "type": "entity.revised",
        "subject": a.subject,
        "actor": reviewer_actor,
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": a.rationale,
        "evidence": list(getattr(a, "evidence", None) or []),
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status", "Preliminary"),
        "payload": payload,
    }
    sealed = append_event(ev, dry_run=bool(getattr(a, "dry_run", False)))
    print(json.dumps({
        "dry_run": bool(getattr(a, "dry_run", False)),
        "appended": not bool(getattr(a, "dry_run", False)),
        "rejected_candidate": picked,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_claims(a):
    as_of = getattr(a, "as_of", None)
    eff_at = getattr(a, "effective_at", None)
    st = replay_bitemporal(load_events(), as_of=as_of, effective_at=eff_at) if (as_of or eff_at) else cached_state()
    role = getattr(a, "role", None)
    if role:
        assert_subject_readable(st, a.subject, role=role)
        st, _ = scoped_state(st, role=role)
    ent = (st.get("entities") or {}).get(a.subject)
    if ent is None:
        raise SotError(f"unknown subject '{a.subject}'")
    inc_cands = not bool(getattr(a, "no_candidates", False))
    stage_filter = getattr(a, "stage", None)
    claims = [
        c.to_dict() for c in entity_claims(ent, include_candidates=inc_cands)
        if stage_filter is None or c.coord.get("stage") == stage_filter
    ]
    print(json.dumps({"subject": a.subject, "claims": claims}, indent=2, ensure_ascii=False))
    return 0


def register_claims_subcommands(sub):
    """Register policy, migrate-policy, confirm-candidate, reject-candidate & claims subcommands."""
    p_pol = sub.add_parser("policy", help="Inspect or update in-log governance authority policy")
    psub = p_pol.add_subparsers(dest="policy_action", required=True)
    ps = psub.add_parser("show", help="Show active governance policy (in-log or manifest fallback)")
    ps.add_argument("--as-of", default=None)
    ps.add_argument("--history", action="store_true")
    ps.add_argument("--json", action="store_true", default=True)
    ps.set_defaults(fn=cmd_policy)
    pu = psub.add_parser("update", help="Append a governed policy.updated event to the log", description="Update in-log project authority policy (INV-17). When policy_sod is enabled, a second principal whose role is in policy_admins (default ['admin']) must first record 'approve policy.authority' and pass its event ID via --approval-ref.")
    pu.add_argument("--policy", required=True, help="Policy JSON string or @file path")
    pu.add_argument("--role", required=True)
    pu.add_argument("--actor", default=None)
    pu.add_argument("--rationale", required=True)
    pu.add_argument("--subject", default=DEFAULT_POLICY_SUBJECT)
    pu.add_argument("--approval-ref", default=None, help="approval.recorded event ID from a second principal in policy_admins (required when policy_sod is enabled)")
    pu.add_argument("--change-request", default=None)
    pu.add_argument("--evidence", action="append", default=[], help="repeatable evidence as kind:ref (e.g. document:PROC-1), or JSON object/array")
    pu.add_argument("--dry-run", action="store_true")
    pu.set_defaults(fn=cmd_policy)

    pm = sub.add_parser("migrate-policy", help="Import manifest.json authority_policy into the hash-chained event log")
    pm.add_argument("--role", required=True)
    pm.add_argument("--actor", default=None)
    pm.add_argument("--rationale", default=None)
    pm.add_argument("--allow-empty", action="store_true")
    pm.add_argument("--force", action="store_true")
    pm.add_argument("--dry-run", action="store_true")
    pm.set_defaults(fn=cmd_migrate_policy)

    pc = sub.add_parser("confirm-candidate", help="Confirm a pending candidate claim (requires different actor)")
    pc.add_argument("subject")
    pc.add_argument("field")
    pc.add_argument("--role", required=True)
    pc.add_argument("--actor", default=None)
    pc.add_argument("--stage", default=None)
    pc.add_argument("--candidate-id", default=None)
    pc.add_argument("--change-request", dest="change_request", default=None)
    pc.add_argument("--rationale", required=True)
    pc.add_argument("--evidence", action="append", default=[])
    pc.add_argument("--dry-run", action="store_true")
    pc.set_defaults(fn=cmd_confirm_candidate)

    pr = sub.add_parser("reject-candidate", help="Reject and remove a pending candidate claim")
    pr.add_argument("subject")
    pr.add_argument("field")
    pr.add_argument("--role", required=True)
    pr.add_argument("--actor", default=None)
    pr.add_argument("--stage", default=None)
    pr.add_argument("--candidate-id", default=None)
    pr.add_argument("--rationale", required=True)
    pr.add_argument("--evidence", action="append", default=[])
    pr.add_argument("--dry-run", action="store_true")
    pr.set_defaults(fn=cmd_reject_candidate)

    pcl = sub.add_parser("claims", help="Inspect normalized FieldClaims for a subject")
    pcl.add_argument("subject")
    pcl.add_argument("--role", default=None)
    pcl.add_argument("--stage", default=None)
    pcl.add_argument("--as-of", default=None)
    pcl.add_argument("--effective-at", default=None)
    pcl.add_argument("--no-candidates", action="store_true")
    pcl.add_argument("--json", action="store_true", default=True)
    pcl.set_defaults(fn=cmd_claims)


def attach_claims_args(read_p=None, query_p=None, delta_p=None, cmp_p=None, mcp_p=None):
    """Attach v2.0-alpha.3 flags (--mcp-profile, --limit, --cursor, --include-candidates, --role) without bloating cli.py."""
    if read_p is not None:
        read_p.add_argument("--include-candidates", action="store_true", help="include pending candidate claims on entity reads")
    if query_p is not None:
        query_p.add_argument("--limit", type=int, default=None, help="max items to return (emits standard truncation envelope)")
        query_p.add_argument("--cursor", default=None, help="pagination cursor (e.g. offset:10)")
    if delta_p is not None:
        delta_p.add_argument("--limit", type=int, default=None, help="max changed entities to return (emits standard truncation envelope)")
        delta_p.add_argument("--cursor", default=None, help="pagination cursor (e.g. offset:10)")
    if cmp_p is not None:
        cmp_p.add_argument("--role", default=None, help="optional acting role for read ACL scoping")
    if mcp_p is not None:
        mcp_p.add_argument("--mcp-profile", dest="mcp_profile", choices=["full", "lean"], default=None,
                           help="MCP tool profile: full (default in alpha.3) or lean (~10 core verbs); env SOT_MCP_PROFILE")
