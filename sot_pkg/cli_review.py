"""CLI handlers & MCP tool definitions for deliverable review chain (sot.py review ...)."""
import json

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, check_role, compute_state_hash, default_input_set, now_iso, state_head
from .review import (
    build_review_queue,
    deliverable_content_hash,
    deliverable_version_tag,
    evaluate_completeness_gate,
    get_deliverable,
    get_deliverable_review_status,
    list_deliverable_assumptions,
    render_review_queue_md,
)
from .schema_check import append_event

__all__ = [
    "cmd_review",
    "register_review_subparsers",
    "build_review_mcp_tools",
    "build_review_mcp_argv",
]


def _base_event(st, ev_type, subject, a, payload, *, status="Preliminary"):
    head_id, _, _, _ = state_head(st)
    actor = getattr(a, "actor", None) or f"{a.role}.agent"
    return {
        "type": ev_type,
        "subject": subject,
        "actor": actor,
        "role": a.role,
        "timestamp": now_iso(),
        "rationale": getattr(a, "rationale", None) or payload.get("basis") or f"{ev_type} on {subject}",
        "evidence": [{"kind": "approval" if ev_type in ("review.approved", "review.issued") else "note", "ref": subject}],
        "parents": [head_id] if head_id else [],
        "input_set": default_input_set(st),
        "status": status,
        "payload": payload,
    }


def cmd_review(a):
    action = getattr(a, "review_cmd", None) or "queue"
    st = cached_state()

    if action == "queue":
        q = build_review_queue(st, subject=getattr(a, "subject", None))
        if getattr(a, "json", False):
            print(json.dumps(q, indent=2, ensure_ascii=False))
        else:
            print(render_review_queue_md(q))
        return 0

    if action == "status":
        rinfo = get_deliverable_review_status(st, a.subject)
        if rinfo is None:
            raise SotError(f"'{a.subject}' does not exist or is not a reviewable deliverable")
        rinfo["completeness_gate"] = evaluate_completeness_gate(st, a.subject)
        rinfo["assumptions"] = list_deliverable_assumptions(st, a.subject)
        if getattr(a, "json", False):
            print(json.dumps(rinfo, indent=2, ensure_ascii=False))
        else:
            print(f"{rinfo['subject']} ({rinfo['kind']} v{rinfo['version']}): {rinfo['status']} | originators={rinfo['originators']}")
        return 0

    if action == "check":
        check_role(a.role, "propose")
        obj, _, is_binding = get_deliverable(st, a.subject)
        payload = {
            "result": a.result,
            "basis": a.basis,
            "comments": list(getattr(a, "comment", None) or []),
            "target_version": deliverable_version_tag(obj, is_binding) if obj is not None else None,
            "content_hash": deliverable_content_hash(obj, is_binding) if obj is not None else None,
        }
        ev = _base_event(st, "review.checked", a.subject, a, payload)
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.subject, "result": a.result, "event": sealed}, indent=2, ensure_ascii=False))
        return 0

    if action == "issue":
        purpose = getattr(a, "purpose", None)
        for_review = getattr(a, "for_review", False) or not purpose
        if for_review and not purpose:
            check_role(a.role, "propose")
            obj, _, is_binding = get_deliverable(st, a.subject)
            payload = {
                "target_version": deliverable_version_tag(obj, is_binding) if obj is not None else None,
                "content_hash": deliverable_content_hash(obj, is_binding) if obj is not None else None,
            }
            ev = _base_event(st, "review.issued_for_review", a.subject, a, payload)
            sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
            print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.subject, "status": "Issued for Review", "event": sealed}, indent=2, ensure_ascii=False))
            return 0

        # Final issue: IFD or IFC + baseline creation/extension (atomic batch through commit gate)
        check_role(a.role, "propose")
        obj, _, is_binding = get_deliverable(st, a.subject)
        ver = deliverable_version_tag(obj, is_binding) if obj is not None else 1
        extends_bl = getattr(a, "extends", None)
        bid = getattr(a, "baseline", None) or f"baseline.issue.{a.subject}.{purpose.lower()}.v{ver}"
        if bid in (st.get("baselines") or {}):
            # Generate unique suffix if re-issued at same version
            idx = 2
            while f"{bid}_{idx}" in (st.get("baselines") or {}):
                idx += 1
            bid = f"{bid}_{idx}"

        subjects = [a.subject]
        if extends_bl:
            prev_bl = (st.get("baselines") or {}).get(extends_bl)
            if not prev_bl:
                raise SotError(f"cannot extend unknown baseline '{extends_bl}'")
            prev_subs = ((prev_bl.get("change_control") or {}).get("subjects") or [])
            for s in prev_subs:
                if s not in subjects:
                    subjects.append(s)

        head_id, _, head_seq, _ = state_head(st)
        iss_payload = {
            "purpose": purpose,
            "baseline_id": bid,
            "extends_baseline": extends_bl,
            "target_version": ver,
            "content_hash": deliverable_content_hash(obj, is_binding) if obj is not None else None,
        }
        ev_iss = _base_event(st, "review.issued", a.subject, a, iss_payload, status="Verified")

        bl_payload = {
            "title": f"Issued ({purpose}) baseline for {a.subject} v{ver}",
            "description": getattr(a, "rationale", None) or f"Auto-created on {purpose} issue of {a.subject}",
            "input_set": default_input_set(st),
            "seq": head_seq + 2,
            "state_hash": compute_state_hash(st),
            "entity_versions": {k: v.get("version", 1) for k, v in sorted((st.get("entities") or {}).items())},
            "change_control": {
                "mode": "enforce",
                "kinds": ["*"],
                "fields": ["*"],
                "subjects": subjects,
            },
        }
        if extends_bl:
            bl_payload["extends"] = extends_bl
        ev_bl = _base_event(st, "baseline.created", bid, a, bl_payload, status="Verified")
        ev_bl["evidence"] = [{"kind": "baseline", "ref": bid}, {"kind": "approval", "ref": a.subject}]

        sealed_list = commit_events_locked([ev_iss, ev_bl], dry_run=getattr(a, "dry_run", False))
        print(json.dumps({
            "appended": not getattr(a, "dry_run", False),
            "subject": a.subject,
            "status": "Issued",
            "purpose": purpose,
            "baseline_id": bid,
            "events": sealed_list,
        }, indent=2, ensure_ascii=False))
        return 0

    if action == "approve":
        check_role(a.role, "propose")
        stage = getattr(a, "stage", None)
        if not stage:
            rinfo = get_deliverable_review_status(st, a.subject)
            stage = "approver" if (rinfo and rinfo.get("checker_approval")) else "checker"
        obj, _, is_binding = get_deliverable(st, a.subject)
        payload = {
            "stage": stage,
            "target_version": deliverable_version_tag(obj, is_binding) if obj is not None else None,
            "content_hash": deliverable_content_hash(obj, is_binding) if obj is not None else None,
        }
        ev = _base_event(st, "review.approved", a.subject, a, payload, status="Verified")
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.subject, "stage": stage, "event": sealed}, indent=2, ensure_ascii=False))
        return 0

    if action == "assume":
        sub = getattr(a, "assume_cmd", None)
        if sub not in ("accept", "return"):
            raise SotError("review assume requires 'accept' or 'return'")
        check_role(a.role, "propose")
        decision = "accepted" if sub == "accept" else "returned"
        assumps = list_deliverable_assumptions(st, a.subject)
        matched = [x for x in assumps if x["key"] == a.assumption_key]
        vhash = matched[0]["value_hash"] if matched else None
        payload = {
            "assumption_key": a.assumption_key,
            "decision": decision,
            "basis": a.basis,
            "value_hash": vhash,
        }
        ev = _base_event(st, "review.assumption_dispositioned", a.subject, a, payload)
        sealed = append_event(ev, dry_run=getattr(a, "dry_run", False))
        print(json.dumps({"appended": not getattr(a, "dry_run", False), "subject": a.subject, "assumption_key": a.assumption_key, "decision": decision, "event": sealed}, indent=2, ensure_ascii=False))
        return 0

    raise SotError(f"unknown review action '{action}'")


def register_review_subparsers(sp):
    """Register 'sot.py review ...' subcommands."""
    p = sp.add_parser("review", help="Deliverable review chain and assumption review queue")
    rsp = p.add_subparsers(dest="review_cmd")

    pq = rsp.add_parser("queue", help="List pending assumptions and deliverables awaiting check or approval")
    pq.add_argument("--subject", help="Filter queue to a single deliverable")
    pq.add_argument("--json", action="store_true")
    pq.set_defaults(fn=cmd_review)

    ps = rsp.add_parser("status", help="Show review status and completeness gate for a deliverable")
    ps.add_argument("subject")
    ps.add_argument("--json", action="store_true")
    ps.set_defaults(fn=cmd_review)

    pc = rsp.add_parser("check", help="Record an independent check (pass or return_with_comments) on a deliverable")
    pc.add_argument("subject")
    pc.add_argument("--result", required=True, choices=["pass", "return_with_comments"])
    pc.add_argument("--basis", required=True, help="Short basis describing what was independently re-derived")
    pc.add_argument("--comment", action="append", default=[], help="Optional review comment (repeatable)")
    pc.add_argument("--role", required=True)
    pc.add_argument("--actor")
    pc.add_argument("--rationale")
    pc.add_argument("--dry-run", action="store_true")
    pc.set_defaults(fn=cmd_review)

    pi = rsp.add_parser("issue", help="Move Checked -> Issued for Review (completeness gate) or Approved -> Issued (IFD/IFC + baseline)")
    pi.add_argument("subject")
    pi.add_argument("--for-review", action="store_true", help="Run completeness gate and move Checked -> Issued for Review")
    pi.add_argument("--purpose", choices=["IFD", "IFC"], help="Issue an Approved deliverable for Design (IFD) or Construction (IFC) and create/extend baseline")
    pi.add_argument("--baseline", help="Optional baseline ID to create when issuing IFD/IFC")
    pi.add_argument("--extends", help="Optional existing baseline ID whose scope to extend")
    pi.add_argument("--role", required=True)
    pi.add_argument("--actor")
    pi.add_argument("--rationale")
    pi.add_argument("--dry-run", action="store_true")
    pi.set_defaults(fn=cmd_review)

    pa = rsp.add_parser("approve", help="Record token-bound human checker approval or human approver sign-off")
    pa.add_argument("subject")
    pa.add_argument("--stage", choices=["checker", "approver"], help="Approval stage (auto-selects checker then approver if omitted)")
    pa.add_argument("--role", required=True)
    pa.add_argument("--actor")
    pa.add_argument("--rationale")
    pa.add_argument("--dry-run", action="store_true")
    pa.set_defaults(fn=cmd_review)

    pas = rsp.add_parser("assume", help="Disposition an assumption (accept or return for source)")
    assp = pas.add_subparsers(dest="assume_cmd")
    for verb in ("accept", "return"):
        pv = assp.add_parser(verb, help=f"{verb.capitalize()} an assumption with a written basis (token-bound non-originator human)")
        pv.add_argument("subject")
        pv.add_argument("assumption_key", help="Field name (e.g. nominal_r_value) or list key (e.g. assumptions[0])")
        pv.add_argument("--basis", required=True, help="Written basis for accepting or returning the assumption")
        pv.add_argument("--role", required=True)
        pv.add_argument("--actor")
        pv.add_argument("--rationale")
        pv.add_argument("--dry-run", action="store_true")
        pv.set_defaults(fn=cmd_review)

    p.set_defaults(fn=cmd_review)


def build_review_mcp_tools(role_prop):
    """Return the unified 'review' MCP tool definition covering queue, status, check, issue, approve, and assumption disposition."""
    return [
        {
            "name": "review",
            "description": "Deliverable review chain & assumption review queue: queue, status, check, issue (for-review or IFD/IFC), approve (human checker/approver), and assumption accept/return.",
            "cli_usage": "python3 sot.py review <queue|status|check|issue|approve|assume> ...",
            "inputSchema": {
                "type": "object",
                "required": ["action"],
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": ["queue", "status", "check", "issue", "approve", "assume_accept", "assume_return"],
                    },
                    "subject": {"type": "string"},
                    "result": {"type": "string", "enum": ["pass", "return_with_comments"]},
                    "basis": {"type": "string"},
                    "comments": {"type": "array", "items": {"type": "string"}},
                    "for_review": {"type": "boolean", "default": False},
                    "purpose": {"type": "string", "enum": ["IFD", "IFC"]},
                    "baseline": {"type": "string"},
                    "extends": {"type": "string"},
                    "stage": {"type": "string", "enum": ["checker", "approver"]},
                    "assumption_key": {"type": "string"},
                    "role": role_prop,
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
    ]


def build_review_mcp_argv(name, a, add_opt):
    """Map the 'review' MCP tool call to CLI argv."""
    if name != "review":
        return None
    action = str(a.get("action") or "queue")
    if action == "queue":
        argv = ["review", "queue", "--json"]
        add_opt(argv, "--subject", a.get("subject"))
        return argv
    if action == "status":
        return ["review", "status", str(a.get("subject", "")), "--json"]
    if action == "check":
        argv = ["review", "check", str(a.get("subject", ""))]
        add_opt(argv, "--result", a.get("result"))
        add_opt(argv, "--basis", a.get("basis"))
        for c in (a.get("comments") or []):
            add_opt(argv, "--comment", c)
        add_opt(argv, "--role", a.get("role"))
        add_opt(argv, "--actor", a.get("actor"))
        add_opt(argv, "--rationale", a.get("rationale"))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if action == "issue":
        argv = ["review", "issue", str(a.get("subject", ""))]
        if a.get("purpose"):
            add_opt(argv, "--purpose", a.get("purpose"))
        else:
            add_opt(argv, "--for-review", True)
        add_opt(argv, "--baseline", a.get("baseline"))
        add_opt(argv, "--extends", a.get("extends"))
        add_opt(argv, "--role", a.get("role"))
        add_opt(argv, "--actor", a.get("actor"))
        add_opt(argv, "--rationale", a.get("rationale"))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if action == "approve":
        argv = ["review", "approve", str(a.get("subject", ""))]
        add_opt(argv, "--stage", a.get("stage"))
        add_opt(argv, "--role", a.get("role"))
        add_opt(argv, "--actor", a.get("actor"))
        add_opt(argv, "--rationale", a.get("rationale"))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    if action in ("assume_accept", "assume_return"):
        verb = "accept" if action == "assume_accept" else "return"
        argv = ["review", "assume", verb, str(a.get("subject", "")), str(a.get("assumption_key", ""))]
        add_opt(argv, "--basis", a.get("basis"))
        add_opt(argv, "--role", a.get("role"))
        add_opt(argv, "--actor", a.get("actor"))
        add_opt(argv, "--rationale", a.get("rationale"))
        add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv
    return None
