"""CLI subcommands for agent-SoT v3 Slice 1 (source, req, fact, baseline sign, view, provisional; stdlib only)."""
import argparse
import json
import os
import sys

from . import core
from .commit_gate import commit_events_locked
from .core import SotError, cached_state, set_root
from .fact_once import audit_facts, build_fact_merge_event
from .gov_principals import clear_principal_context, resolve_token_principal, set_principal_context
from .provisional import compute_provisional_status
from .req_quality import compute_requirement_margin
from .source_diff import compute_coverage_report, diff_source_revisions, parse_source_document, sha256_file
from .cli_pid import SLICE2_VERB_SUBS, build_slice2_subparser, register_pid_subparsers
from .cli_phase3 import PHASE3_VERB_SUBS, build_phase3_subparser, register_phase3_subparsers
from .cli_phase4 import PHASE4_VERB_SUBS, build_phase4_subparser, register_phase4_subparsers
from .cli_phase5 import PHASE5_VERB_SUBS, build_phase5_subparser, register_phase5_subparsers
from .cli_governed_reads import GOVERNED_READS_VERB_SUBS, build_governed_reads_subparser, register_governed_reads_subparsers
from .cli_calc_qual import CALC_QUAL_VERB_SUBS, build_calc_qual_subparser, register_calc_qual_subparsers
from .cli_cases import CASES_VERB_SUBS, build_cases_subparser, register_cases_subparsers
from .pid_render import render_instrument_index, render_line_list
from .views_v3 import (
    resolve_view_state,
    check_file_not_generated_view,
    render_equipment_datasheet,
    render_geometry_layout,
    render_requirements_spec,
    render_traceability_matrix,
    verify_stamp,
)


def _out(obj, as_json=True):
    if as_json:
        print(json.dumps(obj, indent=2, ensure_ascii=False))
    else:
        print(obj)


def cmd_source_register(a):
    """Register a controlled external source document (Rev A / Rev B) with SHA-256 and section index."""
    st = cached_state()
    fpath = os.path.abspath(a.file)
    check_file_not_generated_view(fpath, subject=a.doc_id)
    digest, nbytes = sha256_file(fpath)
    parsed = parse_source_document(fpath)
    sections = [s["name"] for s in parsed["sections"]]
    doc_id = a.doc_id
    rev = str(a.rev)
    ev_id = a.evidence_id or f"evidence.{doc_id.split('.', 1)[-1]}.{rev.lower().replace(' ', '-')}"
    role = a.role
    actor = a.actor or role
    rationale = a.rationale or f"Register controlled source {doc_id} {rev}"

    rev_entry = {
        "revision": rev,
        "source_path": fpath,
        "sha256": digest,
        "bytes": nbytes,
        "page_count": parsed["page_count"],
        "sections": sections,
        "clause_count": len(parsed["clauses"]),
        "clauses": parsed["clauses"],
        "evidence_id": ev_id,
    }
    events = []
    # 1. Create first-class evidence entity
    events.append({
        "type": "entity.created",
        "subject": ev_id,
        "role": role,
        "actor": actor,
        "rationale": rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "document", "ref": fpath, "sha256": digest}],
        "payload": {
            "kind": "evidence",
            "title": f"{doc_id} {rev} source artifact",
            "data": {
                "evidence_type": "client_source",
                "claim": f"Controlled source document {doc_id} revision {rev}",
                "artifact": {
                    "sha256": digest,
                    "uri": fpath,
                    "mime": "application/pdf" if fpath.lower().endswith(".pdf") else "text/plain",
                    "bytes": nbytes,
                },
                "bindings": [{"kind": "document_revision", "doc_id": doc_id, "revision": rev}],
                "state": "active",
            },
        },
    })
    # 2. Create or revise controlled source document entity
    ents = st.get("entities") or {}
    if doc_id in ents:
        revs = dict((ents[doc_id].get("data") or {}).get("revisions") or {})
        revs[rev] = rev_entry
        events.append({
            "type": "entity.revised",
            "subject": doc_id,
            "role": role,
            "actor": actor,
            "rationale": rationale,
            "status": ents[doc_id].get("status", "Preliminary"),
            "evidence": [{"kind": "document", "ref": ev_id}],
            "payload": {"data": {"revisions": revs, "latest_revision": rev}},
        })
    else:
        events.append({
            "type": "entity.created",
            "subject": doc_id,
            "role": role,
            "actor": actor,
            "rationale": rationale,
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": ev_id}],
            "payload": {
                "kind": "document",
                "title": a.title or doc_id,
                "data": {
                    "controlled_source": True,
                    "latest_revision": rev,
                    "revisions": {rev: rev_entry},
                },
            },
        })
    sealed = commit_events_locked(events, dry_run=a.dry_run)
    _out({
        "ok": True,
        "doc_id": doc_id,
        "revision": rev,
        "evidence_id": ev_id,
        "sha256": digest,
        "bytes": nbytes,
        "page_count": parsed["page_count"],
        "sections": sections,
        "clause_count": len(parsed["clauses"]),
        "events": [e["event_id"] for e in sealed],
    })
    return 0


def cmd_source_diff(a):
    """Run clause-level Rev A -> Rev B comparison and optionally record flags & suspect proofs through the gate."""
    st = cached_state()
    rep = diff_source_revisions(st, a.doc_id, a.from_rev, a.to_rev)
    if a.record or a.role:
        role = a.role or "contributor"
        actor = a.actor or role
        ev = {
            "type": "source.diff_recorded",
            "subject": a.doc_id,
            "role": role,
            "actor": actor,
            "rationale": a.rationale or f"Record clause diff {a.doc_id} {a.from_rev} -> {a.to_rev}",
            "status": "Preliminary",
            "evidence": [{"kind": "document", "ref": f"{a.doc_id}:{a.from_rev}->{a.to_rev}"}],
            "payload": {
                "doc_id": a.doc_id,
                "from_rev": str(a.from_rev),
                "to_rev": str(a.to_rev),
                "clause_changes": rep["clause_changes"],
                "uncovered_changes": rep["uncovered_changes"],
                "changed_requirements": rep["changed_requirements"],
                "deleted_clauses": rep["deleted_clauses"],
                "uncovered_clauses": rep["uncovered_clauses"],
                "moved_clauses": rep["moved_clauses"],
                "clarification_query_updates": rep["clarification_query_updates"],
                "potential_change_orders": rep["potential_change_orders"],
                "suspect_proofs": rep["suspect_proofs"],
                "cosmetic_edits": rep["cosmetic_edits"],
            },
        }
        sealed = commit_events_locked([ev], dry_run=a.dry_run)
        rep["recorded_event_id"] = sealed[0]["event_id"]
    _out(rep)
    return 0


def cmd_source_disposition_change(a):
    """Record agent/human disposition for an uncovered_change item from source diff."""
    ev = {
        "type": "source.uncovered_change_dispositioned",
        "subject": a.doc_id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": f"{a.doc_id}:{a.change_id}"}],
        "payload": {
            "doc_id": a.doc_id,
            "change_id": a.change_id,
            "disposition": a.disposition,
            **({"req_id": a.req_id} if a.req_id else {}),
            **({"from_rev": str(a.from_rev)} if a.from_rev else {}),
            **({"to_rev": str(a.to_rev)} if a.to_rev else {}),
        },
    }
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    _out({
        "ok": True,
        "event_id": sealed[0]["event_id"],
        "doc_id": a.doc_id,
        "change_id": a.change_id,
        "disposition": a.disposition,
        **({"req_id": a.req_id} if a.req_id else {}),
    })
    return 0


def cmd_source_disposition(a):
    """Record human disposition for a zero-requirement section (e.g., non_normative_section)."""
    ev = {
        "type": "source.section_dispositioned",
        "subject": a.doc_id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": f"{a.doc_id}:{a.rev}:{a.section}"}],
        "payload": {
            "doc_id": a.doc_id,
            "revision": str(a.rev),
            "section": a.section,
            "disposition": a.disposition,
        },
    }
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "event_id": sealed[0]["event_id"], "doc_id": a.doc_id, "revision": a.rev, "section": a.section, "disposition": a.disposition})
    return 0


def cmd_req_coverage(a):
    st = cached_state()
    rep = compute_coverage_report(st, a.doc_id, a.rev)
    _out(rep)
    return 0


def cmd_req_agree(a):
    ev = {
        "type": "requirement.agreed",
        "subject": a.req_id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": a.client_ref or f"agree:{a.req_id}"}],
        "payload": {**({"client_ref": a.client_ref} if a.client_ref else {}), **({"change_order": a.change_order} if getattr(a, "change_order", None) else {})},
    }
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "event_id": sealed[0]["event_id"], "req_id": a.req_id, "lifecycle_state": "agreed"})
    return 0


def cmd_req_delete(a):
    ev = {
        "type": "requirement.deleted",
        "subject": a.req_id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.reason,
        "status": "Preliminary",
        "evidence": [{"kind": "statement", "ref": a.change_request or f"delete:{a.req_id}"}],
        "payload": {
            "reason": a.reason,
            **({"superseded_by": a.superseded_by} if a.superseded_by else {}),
            **({"change_request": a.change_request} if a.change_request else {}),
        },
    }
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "event_id": sealed[0]["event_id"], "req_id": a.req_id, "lifecycle_state": "deleted"})
    return 0


def cmd_req_margin(a):
    st = cached_state()
    _out(compute_requirement_margin(st, a.req_id))
    return 0


def cmd_fact_audit(a):
    st = cached_state()
    _out(audit_facts(st))
    return 0


def cmd_fact_merge(a):
    st = cached_state()
    dups = [x.strip() for x in a.duplicates.split(",") if x.strip()]
    ev = build_fact_merge_event(
        st, a.canonical, a.field, dups,
        role=a.role, actor=a.actor or a.role, rationale=a.rationale, stage=a.stage,
    )
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    _out({"ok": True, "event_id": sealed[0]["event_id"], "canonical": f"{a.canonical}.{a.field}", "merged_from": dups})
    return 0


def cmd_baseline_sign(a):
    st = cached_state()
    bl = (st.get("baselines") or {}).get(a.baseline_id)
    if not bl:
        raise SotError(f"unknown baseline '{a.baseline_id}'")
    ev = {
        "type": "baseline.signed",
        "subject": a.baseline_id,
        "role": a.role,
        "actor": a.actor or a.role,
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [{"kind": "baseline", "ref": a.baseline_id}],
        "payload": {
            "party": a.party,
            "state_hash": a.state_hash or bl.get("state_hash"),
        },
    }
    sealed = commit_events_locked([ev], dry_run=a.dry_run)
    st2 = cached_state()
    bl2 = (st2.get("baselines") or {}).get(a.baseline_id) or {}
    _out({
        "ok": True,
        "event_id": sealed[0]["event_id"],
        "baseline_id": a.baseline_id,
        "party": a.party,
        "freeze_state": bl2.get("freeze_state"),
        "signatures": sorted((bl2.get("signatures") or {}).keys()),
    })
    return 0


def cmd_view_render_v3(a):
    st = cached_state()
    ms = getattr(a, "milestone", None)
    render_st, res_bl, res_ms = resolve_view_state(st, baseline_id=a.baseline, milestone_label=ms)
    doc_cls = a.doc_class
    if doc_cls == "requirements_spec":
        text, payload = render_requirements_spec(render_st, view_id=a.view_id or "view.req_spec", baseline_id=res_bl, fmt=a.format)
    elif doc_cls == "traceability_matrix":
        text, payload = render_traceability_matrix(render_st, view_id=a.view_id or "view.rtm", baseline_id=res_bl, fmt=a.format)
    elif doc_cls == "equipment_datasheet":
        if not a.entity:
            raise SotError("--entity is required for equipment_datasheet")
        text, payload = render_equipment_datasheet(render_st, a.entity, view_id=a.view_id, baseline_id=res_bl, fmt=a.format)
    elif doc_cls == "line_list":
        text, payload = render_line_list(render_st, view_id=a.view_id or "view.line_list", baseline_id=res_bl, milestone_label=res_ms, fmt=a.format)
    elif doc_cls == "instrument_index":
        text, payload = render_instrument_index(render_st, view_id=a.view_id or "view.instrument_index", baseline_id=res_bl, milestone_label=res_ms, fmt=a.format)
    elif doc_cls == "geometry_layout":
        text, payload = render_geometry_layout(render_st, kind=getattr(a, "kind", None), view_id=a.view_id or "view.geometry_layout", baseline_id=res_bl, milestone_label=res_ms, fmt=a.format)
    else:
        raise SotError(f"unsupported v3 view class '{doc_cls}'. Supported: requirements_spec | traceability_matrix | equipment_datasheet | line_list | instrument_index | geometry_layout")
    if a.output:
        os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(text)
        _out({"ok": True, "output": a.output, "stamp": payload["stamp"]})
    else:
        sys.stdout.write(text)
    return 0


def cmd_view_verify_stamp(a):
    st = cached_state()
    rep = verify_stamp(st, a.path)
    _out(rep)
    return 0 if rep["status"] == "FRESH" else 1


def cmd_provisional_status(a):
    st = cached_state()
    _out(compute_provisional_status(st))
    return 0


def register_v3_subparsers(sp):
    """Register new top-level v3 subcommands (`req`, `fact`, `provisional`) on the main CLI parser."""
    rp = sp.add_parser("req", help="v3 requirements lifecycle: coverage, agree, delete, margin")
    rsp = rp.add_subparsers(dest="req_cmd", required=True)
    rc = rsp.add_parser("coverage", help="section-by-section extraction coverage report")
    rc.add_argument("doc_id")
    rc.add_argument("rev")
    rc.add_argument("--json", action="store_true", default=True)
    rc.set_defaults(fn=cmd_req_coverage)

    ra = rsp.add_parser("agree", help="human-only requirement.agreed transition")
    ra.add_argument("req_id")
    ra.add_argument("--role", required=True)
    ra.add_argument("--actor")
    ra.add_argument("--rationale", required=True)
    ra.add_argument("--client-ref")
    ra.add_argument("--change-order")
    ra.add_argument("--dry-run", action="store_true")
    ra.set_defaults(fn=cmd_req_agree)

    rd = rsp.add_parser("delete", help="tombstone a requirement via requirement.deleted (never erased)")
    rd.add_argument("req_id")
    rd.add_argument("--reason", required=True)
    rd.add_argument("--role", required=True)
    rd.add_argument("--actor")
    rd.add_argument("--superseded-by")
    rd.add_argument("--change-request", "--change-order", dest="change_request")
    rd.add_argument("--dry-run", action="store_true")
    rd.set_defaults(fn=cmd_req_delete)

    rm = rsp.add_parser("margin", help="compute requirement margin against allocated entity or calc")
    rm.add_argument("req_id")
    rm.add_argument("--json", action="store_true", default=True)
    rm.set_defaults(fn=cmd_req_margin)

    fp = sp.add_parser("fact", help="v3 fact-once audit and gated merge")
    fsp = fp.add_subparsers(dest="fact_cmd", required=True)
    fa = fsp.add_parser("audit", help="store-wide duplicate-fact and fan-out audit")
    fa.add_argument("--json", action="store_true", default=True)
    fa.set_defaults(fn=cmd_fact_audit)

    fm = fsp.add_parser("merge", help="gated fact.merged collapsing duplicates into $fact_ref pointers")
    fm.add_argument("--canonical", required=True, help="canonical owning entity ID")
    fm.add_argument("--field", required=True, help="field name")
    fm.add_argument("--duplicates", required=True, help="comma-separated duplicate entity IDs")
    fm.add_argument("--stage")
    fm.add_argument("--role", required=True)
    fm.add_argument("--actor")
    fm.add_argument("--rationale", required=True)
    fm.add_argument("--dry-run", action="store_true")
    fm.set_defaults(fn=cmd_fact_merge)

    pp = sp.add_parser("provisional", help="v3 provisional propagation status & blast-radius escalation")
    psp = pp.add_subparsers(dest="prov_cmd", required=True)
    ps = psp.add_parser("status", help="list all provisional roots and downstream affected items")
    ps.add_argument("--json", action="store_true", default=True)
    ps.set_defaults(fn=cmd_provisional_status)
    register_pid_subparsers(sp)
    register_phase3_subparsers(sp)
    register_phase4_subparsers(sp)
    register_phase5_subparsers(sp)
    register_governed_reads_subparsers(sp)
    register_calc_qual_subparsers(sp)
    register_cases_subparsers(sp)


def _strip_global_opts(argv):
    """Extract global --root/--store/--principals-file/--principal-token flags before verb inspection."""
    rest = []
    root_dir = None
    pfile = None
    ptoken = None
    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok in ("--root", "--store") and i + 1 < len(argv):
            root_dir = argv[i + 1]; i += 2
        elif tok == "--principals-file" and i + 1 < len(argv):
            pfile = argv[i + 1]; i += 2
        elif tok == "--principal-token" and i + 1 < len(argv):
            ptoken = argv[i + 1]; i += 2
        elif tok == "--as-of" and i + 1 < len(argv) and (not rest or rest[0] != "status"):
            os.environ["SOT_AS_OF"] = argv[i + 1]; i += 2
        else:
            rest.append(tok); i += 1
    return root_dir, pfile, ptoken, rest


def maybe_dispatch_v3(argv):
    """Dispatch v3 extensions of existing verbs (`source register|diff|disposition`, `view render-v3|verify-stamp`, `baseline sign`)."""
    raw = list(sys.argv[1:] if argv is None else argv)
    root_dir, pfile, ptoken, rest = _strip_global_opts(raw)
    if len(rest) < 2:
        return None
    verb, sub = rest[0], rest[1]
    key = (verb, sub)
    if key not in (
        ("source", "register"), ("source", "diff"), ("source", "disposition"),
        ("source", "disposition-change"),
        ("view", "render-v3"), ("view", "verify-stamp"), ("baseline", "sign"),
    ) + SLICE2_VERB_SUBS + PHASE3_VERB_SUBS + PHASE4_VERB_SUBS + PHASE5_VERB_SUBS + GOVERNED_READS_VERB_SUBS + CASES_VERB_SUBS:
        return None

    ap = argparse.ArgumentParser(prog=f"sot.py {verb} {sub}")
    if key in SLICE2_VERB_SUBS:
        ap, fn = build_slice2_subparser(key)
    elif key in PHASE3_VERB_SUBS:
        ap, fn = build_phase3_subparser(key)
    elif key in PHASE4_VERB_SUBS:
        ap, fn = build_phase4_subparser(key)
    elif key in PHASE5_VERB_SUBS:
        ap, fn = build_phase5_subparser(key)
    elif key in GOVERNED_READS_VERB_SUBS:
        ap, fn = build_governed_reads_subparser(key)
    elif key in CASES_VERB_SUBS:
        ap, fn = build_cases_subparser(key)
    elif key == ("source", "register"):
        ap.add_argument("doc_id")
        ap.add_argument("--file", required=True)
        ap.add_argument("--rev", required=True)
        ap.add_argument("--title")
        ap.add_argument("--evidence-id")
        ap.add_argument("--role", default="contributor")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        fn = cmd_source_register
    elif key == ("source", "diff"):
        ap.add_argument("doc_id")
        ap.add_argument("--from", dest="from_rev", required=True)
        ap.add_argument("--to", dest="to_rev", required=True)
        ap.add_argument("--record", action="store_true", help="record source.diff_recorded event through the commit gate")
        ap.add_argument("--role")
        ap.add_argument("--actor")
        ap.add_argument("--rationale")
        ap.add_argument("--dry-run", action="store_true")
        ap.add_argument("--json", action="store_true", default=True)
        fn = cmd_source_diff
    elif key == ("source", "disposition-change"):
        ap.add_argument("doc_id")
        ap.add_argument("--change-id", required=True)
        ap.add_argument(
            "--disposition", required=True,
            choices=["new_requirement", "propose_tombstone", "no_obligation", "linked_existing_requirement"],
        )
        ap.add_argument("--req-id")
        ap.add_argument("--from-rev")
        ap.add_argument("--to-rev")
        ap.add_argument("--role", required=True)
        ap.add_argument("--actor")
        ap.add_argument("--rationale", required=True)
        ap.add_argument("--dry-run", action="store_true")
        fn = cmd_source_disposition_change
    elif key == ("source", "disposition"):
        ap.add_argument("doc_id")
        ap.add_argument("--rev", required=True)
        ap.add_argument("--section", required=True)
        ap.add_argument("--disposition", default="non_normative_section")
        ap.add_argument("--role", required=True)
        ap.add_argument("--actor")
        ap.add_argument("--rationale", required=True)
        ap.add_argument("--dry-run", action="store_true")
        fn = cmd_source_disposition
    elif key == ("view", "render-v3"):
        ap.add_argument("--class", dest="doc_class", required=True, choices=["requirements_spec", "traceability_matrix", "equipment_datasheet", "line_list", "instrument_index"])
        ap.add_argument("--view-id")
        ap.add_argument("--baseline")
        ap.add_argument("--milestone")
        ap.add_argument("--entity")
        ap.add_argument("--kind", help="optional entity kind filter (e.g. for geometry_layout)")
        ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
        ap.add_argument("--output", "-o")
        fn = cmd_view_render_v3
    elif key == ("view", "verify-stamp"):
        ap.add_argument("path")
        ap.add_argument("--json", action="store_true", default=True)
        fn = cmd_view_verify_stamp
    else:  # ("baseline", "sign")
        ap.add_argument("baseline_id")
        ap.add_argument("--party", required=True)
        ap.add_argument("--role", required=True)
        ap.add_argument("--actor")
        ap.add_argument("--rationale", required=True)
        ap.add_argument("--state-hash")
        ap.add_argument("--dry-run", action="store_true")
        fn = cmd_baseline_sign

    try:
        from .mcp_parity import parse_cli; args = parse_cli(ap, rest[2:])
        if root_dir:
            set_root(root_dir)
        if ptoken:
            clear_principal_context()
            info = resolve_token_principal(
                pfile or os.path.join(core.ROOT, "principals.json"),
                ptoken,
                claimed_actor=getattr(args, "actor", None),
                claimed_role=getattr(args, "role", None),
            )
            set_principal_context(
                principal_type=info.get("principal_type", "agent"),
                assurance="token_bound",
                party=info.get("party"),
                actor=info["actor"],
                role=info["role"],
                roles=info.get("roles"),
                token_id=info.get("token_id"),
                known_parties=info.get("known_parties"),
                known_actors=info.get("known_actors"),
                external_system=info.get("external_system"),
            )
            if getattr(args, "actor", None) is None:
                setattr(args, "actor", info["actor"])
            if getattr(args, "role", None) is None:
                setattr(args, "role", info["role"])
        return fn(args)
    except SotError as exc:
        from .error_types import emit_error; return emit_error(exc, conflict_exit=getattr(exc, "conflict_exit", None))
    finally:
        clear_principal_context()
