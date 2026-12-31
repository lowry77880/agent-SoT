"""Deliverable completeness gate, downstream suspect propagation, and review queue (stdlib only)."""
from .review import (
    deliverable_content_hash,
    deliverable_version_tag,
    get_deliverable,
    get_deliverable_review_status,
    is_deliverable,
    list_deliverable_assumptions,
)

__all__ = [
    "evaluate_completeness_gate",
    "compute_issued_downstream_suspect_items",
    "build_review_queue",
    "render_review_queue_md",
]

def _has_traced_requirement(st, subject, obj, is_binding):
    """Return (traced: bool, project_has_requirements: bool, req_ids: list)."""
    ents = st.get("entities") or {}
    reqs = {eid: e for eid, e in ents.items() if isinstance(e, dict) and e.get("kind") == "requirement"}
    if not reqs:
        return True, False, []

    linked = set()
    # Direct refs on deliverable
    for r in (obj.get("refs") or []):
        if r in reqs:
            linked.add(r)
    # Calc binding inputs -> referenced entities' requirements
    input_eids = set()
    if is_binding:
        for inp in (obj.get("inputs") or []):
            if isinstance(inp, dict):
                ie = inp.get("entity") or inp.get("subject")
                if isinstance(ie, str) and ie:
                    input_eids.add(ie)
        for ie in input_eids:
            ient = ents.get(ie) or {}
            for r in (ient.get("refs") or []):
                if r in reqs:
                    linked.add(r)
    # Reverse links from requirements targeting subject (or binding input entities)
    match_targets = {subject} | input_eids
    for rid, rent in reqs.items():
        rrefs = set(r for r in (rent.get("refs") or []) if isinstance(r, str))
        rd = rent.get("data") or {}
        for k in ("target", "targets", "applies_to", "subject", "subjects"):
            v = rd.get(k)
            if isinstance(v, str) and v:
                rrefs.add(v)
            elif isinstance(v, list):
                rrefs.update(x for x in v if isinstance(x, str))
        if rrefs & match_targets:
            linked.add(rid)
    return bool(linked), True, sorted(linked)


def _open_conflicts_for_deliverable(st, subject, obj, is_binding):
    """Return list of unresolved field conflicts on subject."""
    if is_binding:
        return []
    from .gov_conflicts import has_verified_conflict_resolution
    edata = obj.get("data") if isinstance(obj.get("data"), dict) else {}
    fp = obj.get("field_provenance")
    if not isinstance(fp, dict) or not fp:
        fp = edata.get("_provenance") if isinstance(edata.get("_provenance"), dict) else {}
    conflicts = []
    for fk, entry in sorted(fp.items()):
        if not isinstance(entry, dict):
            continue
        kind_s = str(entry.get("kind") or entry.get("status") or "").strip().lower()
        is_conf = kind_s == "conflicted" or (
            bool(entry.get("competing")) and entry.get("basis") != "decided" and not entry.get("decision_ref")
        )
        if is_conf and not has_verified_conflict_resolution(st, subject, fk):
            conflicts.append({"field": fk, "competing": entry.get("competing") or [], "rationale": entry.get("rationale") or ""})
    return conflicts


def evaluate_completeness_gate(st, subject):
    """Run the store's automatic completeness gate for moving Checked -> Issued for Review."""
    obj, kind, is_binding = get_deliverable(st, subject)
    if obj is None:
        return {"ok": False, "blockers": [{"gate": "deliverable", "message": f"'{subject}' is not a deliverable"}], "checks": {}}

    blockers = []
    # 1. Missing inputs in scope
    from .missing_inputs import blocking_missing_inputs
    mi_hits = blocking_missing_inputs(st, subject)
    for mid, ment in mi_hits:
        md = ment.get("data") or {}
        blockers.append({
            "gate": "missing_input",
            "id": mid,
            "message": f"open missing_input '{mid}' (missing_doc={md.get('missing_doc')!r}) blocks '{subject}'",
        })

    # 2. Assumptions dispositioned (every assumption must be accepted & non-stale)
    assumptions = list_deliverable_assumptions(st, subject)
    undisp = []
    for a in assumptions:
        d = a.get("disposition")
        if not d or d.get("effective_state") != "accepted":
            state_lbl = d.get("effective_state") if d else "pending"
            undisp.append(a["key"])
            blockers.append({
                "gate": "assumption",
                "key": a["key"],
                "state": state_lbl,
                "message": f"assumption '{subject}.{a['key']}' is {state_lbl} (must be accepted by a token-bound human reviewer)",
            })

    # 3. Requirements traced where the project defines them
    traced, proj_has_reqs, traced_reqs = _has_traced_requirement(st, subject, obj, is_binding)
    if proj_has_reqs and not traced:
        blockers.append({
            "gate": "requirements_traced",
            "message": f"deliverable '{subject}' has no traced requirement (project defines requirements; link via refs or requirement target)",
        })

    # 4. No open conflict on deliverable
    open_confs = _open_conflicts_for_deliverable(st, subject, obj, is_binding)
    for c in open_confs:
        blockers.append({
            "gate": "conflict",
            "field": c["field"],
            "message": f"open conflict on '{subject}.{c['field']}' blocks Issued for Review",
        })

    return {
        "ok": len(blockers) == 0,
        "blockers": blockers,
        "checks": {
            "missing_inputs_open": len(mi_hits),
            "assumptions_total": len(assumptions),
            "assumptions_pending_or_returned": len(undisp),
            "project_has_requirements": proj_has_reqs,
            "requirements_traced": traced,
            "traced_requirements": traced_reqs,
            "open_conflicts": len(open_confs),
        },
    }



def compute_issued_downstream_suspect_items(st):
    """Flag downstream dependents when a previously Issued deliverable is revised after its issued baseline."""
    rs = st.get("review_state")
    if not isinstance(rs, dict):
        return []
    delivs = rs.get("deliverables") or {}
    if not delivs:
        return []
    from .governance import _is_confirmed, compute_impact_analysis

    items = []
    for sid, rec in sorted(delivs.items()):
        issued = rec.get("issued")
        if not isinstance(issued, dict):
            continue
        obj, _, is_binding = get_deliverable(st, sid)
        if obj is None:
            continue
        cur_ver = deliverable_version_tag(obj, is_binding)
        cur_hash = deliverable_content_hash(obj, is_binding)
        iss_ver = issued.get("target_version")
        iss_hash = issued.get("content_hash")
        if cur_ver == iss_ver and cur_hash == iss_hash:
            continue
        # Deliverable was revised after issuance -> flag all downstream dependents!
        imp = compute_impact_analysis(st, [sid])
        downstream = set(imp.get("transitive_targets") or [])
        for r in (imp.get("referencing_entities") or []) + (imp.get("bindings") or []):
            rid = r.get("id") if isinstance(r, dict) else r
            if rid:
                downstream.add(rid)
        downstream.discard(sid)
        rev_token = f"v{cur_ver}"
        for dep in sorted(downstream):
            if not _is_confirmed(st, dep, "upstream_issued_deliverable", sid, rev_token):
                items.append({
                    "kind": "issued_deliverable_downstream_suspect",
                    "subject": dep,
                    "field": "upstream_issued_deliverable",
                    "source_id": sid,
                    "cited_revision": f"issued-v{iss_ver} ({issued.get('purpose')})",
                    "current_revision": rev_token,
                    "baseline_id": issued.get("baseline_id"),
                    "reason": (
                        f"downstream dependent '{dep}' is suspect because issued deliverable '{sid}' "
                        f"({issued.get('purpose')}, baseline={issued.get('baseline_id')}) was revised from v{iss_ver} to v{cur_ver}"
                    ),
                    "confirm_cmd": f"sot.py confirm-suspect {dep} --field upstream_issued_deliverable --source {sid} --revision {rev_token}",
                })
    return items


def build_review_queue(st, subject=None):
    """Build the deliverable review & assumption review queue."""
    ents = st.get("entities") or {}
    bindings = st.get("bindings") or {}
    targets = []
    if subject:
        if is_deliverable(st, subject):
            targets = [subject]
    else:
        for eid in sorted(ents):
            if is_deliverable(st, eid):
                targets.append(eid)
        for bid in sorted(bindings):
            if is_deliverable(st, bid):
                targets.append(bid)

    pending_assumptions = []
    awaiting_check = []
    ready_for_review = []
    awaiting_checker = []
    awaiting_approver = []
    ready_to_issue = []

    for sid in targets:
        rinfo = get_deliverable_review_status(st, sid)
        assumps = list_deliverable_assumptions(st, sid)
        for a in assumps:
            d = a.get("disposition")
            eff = d.get("effective_state") if d else "pending"
            if eff != "accepted":
                pending_assumptions.append({
                    "subject": sid,
                    "key": a["key"],
                    "source_type": a["source_type"],
                    "value": a["value"],
                    "rationale": a["rationale"],
                    "state": eff,
                    "last_disposition": d,
                })
        st_name = rinfo["status"]
        row = {
            "subject": sid,
            "kind": rinfo["kind"],
            "status": st_name,
            "version": rinfo["version"],
            "originators": rinfo["originators"],
        }
        if st_name == "Draft":
            awaiting_check.append(row)
        elif st_name == "Checked":
            gate = evaluate_completeness_gate(st, sid)
            row["completeness_ok"] = gate["ok"]
            row["blocker_count"] = len(gate["blockers"])
            row["blockers"] = [b["message"] for b in gate["blockers"]]
            ready_for_review.append(row)
        elif st_name == "Issued for Review":
            if not rinfo.get("checker_approval"):
                awaiting_checker.append(row)
            else:
                row["checker_approved_by"] = rinfo["checker_approval"].get("actor")
                awaiting_approver.append(row)
        elif st_name == "Approved":
            row["checker_approved_by"] = (rinfo.get("checker_approval") or {}).get("actor")
            row["approver_approved_by"] = (rinfo.get("approver_approval") or {}).get("actor")
            ready_to_issue.append(row)

    return {
        "pending_assumptions": pending_assumptions,
        "deliverables_awaiting_check": awaiting_check,
        "deliverables_checked": ready_for_review,
        "deliverables_awaiting_checker_approval": awaiting_checker,
        "deliverables_awaiting_approver_approval": awaiting_approver,
        "deliverables_ready_to_issue": ready_to_issue,
        "summary": {
            "pending_assumptions": len(pending_assumptions),
            "awaiting_check": len(awaiting_check),
            "checked_awaiting_issue_for_review": len(ready_for_review),
            "awaiting_checker_approval": len(awaiting_checker),
            "awaiting_approver_approval": len(awaiting_approver),
            "ready_to_issue": len(ready_to_issue),
        },
    }


def render_review_queue_md(queue):
    s = queue["summary"]
    L = [
        "# Deliverable Review & Assumption Queue",
        f"- Pending assumptions: {s['pending_assumptions']} | Awaiting check: {s['awaiting_check']} "
        f"| Checked (awaiting IFR): {s['checked_awaiting_issue_for_review']} "
        f"| Awaiting human checker: {s['awaiting_checker_approval']} "
        f"| Awaiting human approver: {s['awaiting_approver_approval']} "
        f"| Ready to issue (IFD/IFC): {s['ready_to_issue']}",
        "",
        f"## Pending Assumptions ({len(queue['pending_assumptions'])})",
    ]
    for a in queue["pending_assumptions"]:
        L.append(f"- `{a['subject']}.{a['key']}` = {a['value']!r} [{a['state']}] ({a.get('rationale') or 'no rationale'})")
    L += ["", f"## Awaiting Check ({len(queue['deliverables_awaiting_check'])})"]
    for d in queue["deliverables_awaiting_check"]:
        L.append(f"- `{d['subject']}` ({d['kind']} v{d['version']}) — originators: {', '.join(d['originators']) or 'unknown'}")
    L += ["", f"## Checked — Awaiting Issued for Review ({len(queue['deliverables_checked'])})"]
    for d in queue["deliverables_checked"]:
        g = "gate PASS" if d["completeness_ok"] else f"gate BLOCKED ({d['blocker_count']})"
        L.append(f"- `{d['subject']}` ({d['kind']} v{d['version']}) — {g}")
    L += ["", f"## Awaiting Human Checker Approval ({len(queue['deliverables_awaiting_checker_approval'])})"]
    for d in queue["deliverables_awaiting_checker_approval"]:
        L.append(f"- `{d['subject']}` ({d['kind']} v{d['version']})")
    L += ["", f"## Awaiting Human Approver Sign-off ({len(queue['deliverables_awaiting_approver_approval'])})"]
    for d in queue["deliverables_awaiting_approver_approval"]:
        L.append(f"- `{d['subject']}` ({d['kind']} v{d['version']}) — checker: {d.get('checker_approved_by')}")
    L += ["", f"## Ready to Issue (IFD/IFC) ({len(queue['deliverables_ready_to_issue'])})"]
    for d in queue["deliverables_ready_to_issue"]:
        L.append(f"- `{d['subject']}` ({d['kind']} v{d['version']}) — checker: {d.get('checker_approved_by')}, approver: {d.get('approver_approved_by')}")
    return "\n".join(L)
