"""Phase handover briefing and cold-start orientation summaries for FR-16/FR-25/FR-08/FR-26."""
from .gov_principals import list_subsystem_maturity
from .gov_rules import interface_party_signoffs, is_hold_item_open, query_rejected_alternatives
from .missing_inputs import list_missing_inputs
from .provenance import is_provenance_conflicted


def governance_v2_orientation_summary(st):
    """Return compact governance-v2 summary dict for discover --json, or None if store has none.

    Returning None when empty preserves 0-byte v1 golden compatibility on legacy stores.
    """
    ents = st.get("entities") or {}
    rej = query_rejected_alternatives(st)
    open_holds = []
    interfaces = []
    for sid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        k = ent.get("kind")
        d = ent.get("data") or {}
        if k == "hold_item" and is_hold_item_open(ent):
            open_holds.append({
                "subject": sid,
                "hold_kind": d.get("hold_kind", "HOLD"),
                "owner": d.get("owner"),
                "closure_phase": d.get("closure_phase") or d.get("required_by_phase"),
                "blocks": d.get("blocks") or [],
            })
        elif k == "interface_boundary" and str(ent.get("status", "")).lower() not in ("superseded", "retired"):
            interfaces.append({
                "subject": sid,
                "status": ent.get("status"),
                "interface_point": d.get("interface_point"),
                "parties": d.get("parties") or [],
                "controlled_targets": d.get("controlled_targets") or d.get("parameters") or [],
                "party_signoffs": interface_party_signoffs(st, sid, ent),
            })
    maturity = list_subsystem_maturity(st)
    missing_inputs = list_missing_inputs(st, include_closed=False)
    if not (missing_inputs or rej or open_holds or interfaces or maturity):
        return None
    out = {}
    if missing_inputs:
        out["missing_inputs"] = [
            {
                "subject": m["subject"],
                "target_id": m["target_id"],
                "citing_doc": m["citing_doc"],
                "citing_page": m["citing_page"],
                "context": m["context"],
                "affected_scope": m["affected_scope"],
            }
            for m in missing_inputs
        ]
    if rej:
        out["rejected_alternatives"] = [
            {
                "subject": r["subject"],
                "option": r["option"],
                "decision_ref": r["decision_ref"],
                "phase": r["phase"],
                "reason": r["reason"],
                "reopen_conditions": r["reopen_conditions"],
            }
            for r in rej
        ]
    if open_holds:
        out["open_holds"] = open_holds
    if interfaces:
        out["interface_boundaries"] = interfaces
    if maturity:
        out["subsystem_maturity"] = maturity
    return out


def attach_v2_orientation(payload, st):
    """Attach optional v2 orientation blocks (governance_v2 + coverage_warnings + source_drilldown) when present."""
    gv2 = governance_v2_orientation_summary(st)
    if gv2:
        payload["governance_v2"] = gv2
    from .coverage import store_coverage_warnings
    cov_w = store_coverage_warnings(st)
    if cov_w:
        payload["coverage_warnings"] = cov_w
    from .source_index import resolve_corpus_dir
    cdir = resolve_corpus_dir()
    if gv2 or cov_w or cdir:
        payload["source_drilldown"] = {
            "command": "sot.py source <entity-or-doc> [--page N]",
            "corpus_configured": bool(cdir),
            "guidance": "The store is a governed index over source documents. Use 'sot.py source <entity-or-doc> [--page N]' to read cited source pages when store summaries lack detail.",
        }
    return payload


def render_gov_v2_brief_lines(st):
    """Return markdown lines for agent_brief when v2 governance entities exist, else []."""
    summary = governance_v2_orientation_summary(st)
    if not summary:
        return []
    L = []
    if summary.get("missing_inputs"):
        L += ["", "## Missing inputs (referenced but not provided)"]
        for m in summary["missing_inputs"]:
            pg = f" p.{m['citing_page']}" if m.get("citing_page") is not None else ""
            sc = ", ".join(m.get("affected_scope") or []) or "unscoped"
            ctx = f" — \"{m['context'][:120]}\"" if m.get("context") else ""
            L.append(f"- `{m['subject']}` target=`{m['target_id']}` (cited by {m['citing_doc']}{pg}, affects: {sc}){ctx}")
    if summary.get("rejected_alternatives"):
        L += ["", "## Rejected alternatives (do not re-litigate without reopen trigger)"]
        for r in summary["rejected_alternatives"]:
            rc = "; ".join(r["reopen_conditions"]) if r["reopen_conditions"] else "none recorded"
            reason_s = r["reason"] if isinstance(r["reason"], str) else "; ".join(r["reason"] or [])
            L.append(f"- `{r['subject']}` ({r['phase']}, serves `{r['decision_ref']}`): **{r['option']}** — {reason_s} | reopen if: {rc}")
    if summary.get("open_holds"):
        L += ["", "## Open holds / deferred scope"]
        for h in summary["open_holds"]:
            L.append(f"- `{h['subject']}` [{h['hold_kind']}] owner={h['owner']} phase={h['closure_phase'] or 'unspecified'} blocks={', '.join(h['blocks'])}")
    if summary.get("interface_boundaries"):
        L += ["", "## Interface boundaries (dual-party approval required)"]
        for ib in summary["interface_boundaries"]:
            pt = f" @ {ib['interface_point']}" if ib.get("interface_point") else ""
            L.append(f"- `{ib['subject']}`{pt}: parties={' vs '.join(ib['parties'])} | controls={', '.join(ib['controlled_targets'])}")
    if summary.get("subsystem_maturity"):
        L += ["", "## Subsystem maturity & completed gates"]
        for m in summary["subsystem_maturity"]:
            gates = [g["gate"] if isinstance(g, dict) else str(g) for g in m["completed_gates"]]
            L.append(f"- `{m['subject']}`: maturity={m['maturity_level'] or 'unspecified'} | gates={', '.join(gates) or 'none'}")
    return L


def _in_scope(sid, ent, scope):
    if not scope:
        return True
    s_low = scope.lower()
    d = ent.get("data") or {}
    hay = " ".join([
        sid, str(ent.get("title", "")), str(d.get("subsystem", "")), str(d.get("discipline", "")),
        " ".join(str(t) for t in (ent.get("tags") or [])),
        " ".join(str(r) for r in (ent.get("refs") or [])),
    ]).lower()
    return s_low in hay


def build_handover_brief(st, scope=None, phase=None):
    """Assemble a structured 7-section phase handover package (FR-16, FR-25, FR-26, FR-27)."""
    ents = st.get("entities") or {}
    baseline_params = []
    open_conflicts = []
    open_holds = []
    active_assumptions = []
    key_decisions = []
    interfaces = []
    maturity = []

    def _entity_citations(ent):
        cites, seen = [], set()
        for fk, fmeta in sorted((ent.get("field_provenance") or {}).items()):
            if not isinstance(fmeta, dict):
                continue
            for src in (fmeta.get("sources") or []):
                if isinstance(src, dict):
                    doc = str(src.get("document") or "").strip()
                    pg = src.get("page")
                    ref = f"{doc} p.{pg}" if doc and pg is not None else (doc or str(src.get("ref") or ""))
                else:
                    ref = str(src).strip()
                if ref and ref not in seen:
                    seen.add(ref)
                    cites.append(ref)
        for ev_item in ((ent.get("provenance") or {}).get("evidence") or []):
            ref = str(ev_item.get("ref") or "").strip() if isinstance(ev_item, dict) else str(ev_item).strip()
            if ref and ref not in seen:
                seen.add(ref)
                cites.append(ref)
        return cites

    in_scope_ids = set()
    for sid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or not _in_scope(sid, ent, scope):
            continue
        in_scope_ids.add(sid)
        k = ent.get("kind")
        d = ent.get("data") or {}
        if k == "hold_item" and is_hold_item_open(ent):
            open_holds.append({
                "subject": sid, "title": ent.get("title"), "hold_kind": d.get("hold_kind", "HOLD"),
                "owner": d.get("owner"), "closure_phase": d.get("closure_phase") or d.get("required_by_phase"),
                "blocks": d.get("blocks") or [], "reason": d.get("reason") or d.get("description"),
            })
        elif k == "decision":
            key_decisions.append({
                "subject": sid, "title": ent.get("title"), "status": ent.get("status"),
                "data": d, "refs": ent.get("refs") or [],
            })
        elif k == "interface_boundary":
            interfaces.append({
                "subject": sid, "title": ent.get("title"), "status": ent.get("status"),
                "interface_point": d.get("interface_point"),
                "parties": d.get("parties") or [], "controlled_targets": d.get("controlled_targets") or [],
                "protective_devices": d.get("protective_devices") or [],
                "party_signoffs": interface_party_signoffs(st, sid, ent),
            })
        elif k not in ("rejected_alternative", "change_request"):
            baseline_params.append({
                "subject": sid, "kind": k, "title": ent.get("title"),
                "version": ent.get("version"), "status": ent.get("status"),
                "maturity_level": d.get("maturity_level"),
                "citations": _entity_citations(ent),
            })
        if "maturity_level" in d or "completed_gates" in d:
            maturity.append({
                "subject": sid, "kind": k, "title": ent.get("title"),
                "maturity_level": d.get("maturity_level"), "completed_gates": d.get("completed_gates") or [],
            })
        fp = ent.get("field_provenance") or {}
        for fk, fmeta in sorted(fp.items()):
            if not isinstance(fmeta, dict):
                continue
            fkind = fmeta.get("kind")
            if fkind == "assumed":
                active_assumptions.append({
                    "subject": sid, "field": fk, "value": d.get(fk),
                    "rationale": fmeta.get("rationale"), "sources": fmeta.get("sources") or [],
                })
            elif is_provenance_conflicted(fmeta):
                open_conflicts.append({
                    "subject": sid, "field": fk, "value": d.get(fk),
                    "competing": fmeta.get("competing") or [],
                })

    raw_issues = st.get("issues") or []
    issues_iter = raw_issues.values() if isinstance(raw_issues, dict) else raw_issues
    for iss in issues_iter:
        if not isinstance(iss, dict):
            continue
        ist = str(iss.get("state") or iss.get("status") or "open").strip().lower()
        if ist not in ("resolved", "closed"):
            affects = iss.get("affects") or []
            if not scope or any(a in in_scope_ids for a in affects) or scope.lower() in (
                str(iss.get("id", "")) + " " + str(iss.get("summary", "")) + " " + " ".join(str(a) for a in affects)
            ).lower():
                open_conflicts.append({
                    "issue_id": iss.get("id"), "summary": iss.get("summary"),
                    "status": iss.get("state") or iss.get("status") or "open",
                    "severity": iss.get("severity"), "affects": affects,
                })

    unpropagated = []
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if b.get("retired"):
            continue
        if b.get("run_state") != "up_to_date":
            if scope:
                s_low = scope.lower()
                b_subj = str(b.get("subject") or "")
                b_inps = b.get("inputs") or {}
                inp_vals = list(b_inps.values()) if isinstance(b_inps, dict) else list(b_inps)
                refs_in_scope = (
                    s_low in bid.lower() or s_low in b_subj.lower() or b_subj in in_scope_ids
                    or any(isinstance(v, str) and (v in in_scope_ids or v.split(".", 1)[0] in in_scope_ids or any(v == sid or v.startswith(sid + ".") for sid in in_scope_ids) or s_low in v.lower()) for v in inp_vals)
                )
                if not refs_in_scope:
                    continue
            unpropagated.append({"binding": bid, "run_state": b.get("run_state"), "status": b.get("status")})

    rejected = query_rejected_alternatives(st, subsystem=scope, phase=phase) if scope else query_rejected_alternatives(st, phase=phase)

    missing_inputs = [
        m for m in list_missing_inputs(st, include_closed=False)
        if not scope
        or _in_scope(m["subject"], ents.get(m["subject"], {}), scope)
        or any(scope.lower() in s.lower() for s in (m.get("affected_scope") or []))
    ]
    from .review import build_review_queue
    review_queue = build_review_queue(st)
    return {
        "scope": scope or "full_project",
        "phase": phase,
        "missing_inputs": missing_inputs,
        "authoritative_baseline_parameters": baseline_params,
        "open_conflicts": open_conflicts,
        "unpropagated_changes": unpropagated,
        "open_holds": open_holds,
        "active_assumptions": active_assumptions,
        "key_decisions": key_decisions,
        "rejected_alternatives": rejected,
        "interface_boundaries": interfaces,
        "subsystem_maturity": maturity,
        "review_queue": review_queue,
        "source_drilldown": {
            "command": "sot.py source <entity-or-doc> [--page N]",
            "guidance": "This store is a governed index over source documents. When a store summary lacks detail, run 'sot.py source <entity-or-doc> [--page N]' to read the cited source page directly (reads are logged).",
        },
    }


def render_handover_markdown(brief):
    L = [f"# Phase Handover Brief — {brief['scope']}", ""]
    mis = brief.get("missing_inputs") or []
    L.append(f"## 0. Open Missing Inputs ({len(mis)})")
    for m in mis:
        pg = f" p.{m['citing_page']}" if m.get("citing_page") is not None else ""
        sc = ", ".join(m.get("affected_scope") or []) or "unscoped"
        ctx = f" — \"{m['context'][:120]}\"" if m.get("context") else ""
        L.append(f"- `{m['subject']}` target=`{m['target_id']}` (cited by {m['citing_doc']}{pg}, affects: {sc}){ctx}")
    L += ["", f"## 1. Baseline Parameters ({len(brief['authoritative_baseline_parameters'])})"]
    for p in brief["authoritative_baseline_parameters"]:
        ml = f" | maturity={p['maturity_level']}" if p.get("maturity_level") else ""
        L.append(f"- `{p['subject']}` ({p['kind']} v{p['version']}, {p['status']}{ml}) — {p.get('title') or ''}")
    L += ["", f"## 2. Open Conflicts & Issues ({len(brief['open_conflicts'])})"]
    for c in brief["open_conflicts"]:
        L.append(f"- {c}")
    L += ["", f"## 3. Unpropagated Changes ({len(brief['unpropagated_changes'])})"]
    for u in brief["unpropagated_changes"]:
        L.append(f"- `{u['binding']}`: run_state={u['run_state']}")
    L += ["", f"## 4. Open Holds & Deferred Scope ({len(brief['open_holds'])})"]
    for h in brief["open_holds"]:
        L.append(f"- `{h['subject']}` [{h['hold_kind']}] owner={h['owner']} phase={h['closure_phase']} blocks={', '.join(h['blocks'])}")
    L += ["", f"## 5. Active Assumptions ({len(brief['active_assumptions'])})"]
    for a in brief["active_assumptions"]:
        L.append(f"- `{a['subject']}.{a['field']}` = {a['value']!r} ({a.get('rationale') or ''})")
    L += ["", f"## 6. Key Decisions ({len(brief['key_decisions'])})"]
    for d in brief["key_decisions"]:
        L.append(f"- `{d['subject']}` ({d['status']}): {d.get('title') or ''}")
    L += ["", f"## 7. Rejected Alternatives ({len(brief['rejected_alternatives'])})"]
    for r in brief["rejected_alternatives"]:
        rc = "; ".join(r["reopen_conditions"]) if r["reopen_conditions"] else "none"
        L.append(f"- `{r['subject']}` ({r['phase']}, serves `{r['decision_ref']}`): **{r['option']}** — {r['reason']} | evidence={', '.join(r['evidence_refs'])} | reopen_if={rc}")
    L += ["", f"## 8. Interface Boundaries ({len(brief['interface_boundaries'])})"]
    for ib in brief["interface_boundaries"]:
        ps = ib.get("party_signoffs") or {}
        ps_s = ", ".join(f"{p}={(ps[p].get('actor') if isinstance(ps.get(p), dict) else 'missing')}" for p in ib["parties"])
        L.append(f"- `{ib['subject']}` ({ib.get('status') or 'unspecified'}) @ {ib.get('interface_point') or 'unspecified'}: {' vs '.join(ib['parties'])} | signoffs: {ps_s} | controls={', '.join(ib['controlled_targets'])}")
    L += ["", f"## 9. Subsystem Maturity & Gates ({len(brief['subsystem_maturity'])})"]
    for m in brief["subsystem_maturity"]:
        gates = [g["gate"] if isinstance(g, dict) else str(g) for g in m["completed_gates"]]
        L.append(f"- `{m['subject']}`: {m['maturity_level'] or 'unspecified'} | gates={', '.join(gates) or 'none'}")
    sd = brief.get("source_drilldown")
    if isinstance(sd, dict):
        L += ["", "## 10. Source Document Drilldown", f"- {sd.get('guidance')} (command: `{sd.get('command')}`)"]
    rq = brief.get("review_queue")
    if isinstance(rq, dict):
        rqs = rq.get("summary") or {}
        L += [
            "",
            f"## 11. Deliverable Review & Assumption Queue (pending assumptions: {rqs.get('pending_assumptions', 0)}, awaiting check: {rqs.get('awaiting_check', 0)}, awaiting human approval: {rqs.get('awaiting_checker_approval', 0) + rqs.get('awaiting_approver_approval', 0)})",
        ]
        for a in (rq.get("pending_assumptions") or []):
            L.append(f"- [assumption:{a['state']}] `{a['subject']}.{a['key']}` = {a['value']!r} ({a.get('rationale') or ''})")
        for d in (rq.get("deliverables_awaiting_checker_approval") or []):
            L.append(f"- [awaiting_checker] `{d['subject']}` ({d['kind']} v{d['version']})")
        for d in (rq.get("deliverables_awaiting_approver_approval") or []):
            L.append(f"- [awaiting_approver] `{d['subject']}` ({d['kind']} v{d['version']}, checker={d.get('checker_approved_by')})")
    return "\n".join(L)
