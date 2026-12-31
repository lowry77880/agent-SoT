"""v3 Whole-document clause diff engine and coverage report (completeness by construction; stdlib only)."""
import os

from .core import SotError
from .quantities import build_unit_table
from .req_quality import sha256_text
from .source_align import (
    align_source_clauses,
    expand_narrow_spans,
    find_citing_rev_a_clause,
    is_normative_clause,
    is_table_clause,
    load_rev_clauses,
    make_change_id,
    make_clause_pointer,
    match_quote_in_rev_b,
    similarity,
    unit_aware_similarity,
)
from .source_diff_units import check_open_clarification_queries, classify_clause_change
from .source_parser import (  # noqa: F401 (re-exported for callers)
    load_source_text,
    norm_ws as _norm_ws,
    parse_source_document,
    sha256_file,
)


def compute_coverage_report(st, doc_id, revision):
    """Compute section-by-section requirement extraction coverage report for a controlled source revision."""
    ents = st.get("entities") or {}
    doc = ents.get(doc_id)
    if not doc or doc.get("kind") != "document":
        raise SotError(f"unknown controlled source document '{doc_id}'")
    revs = (doc.get("data") or {}).get("revisions") or {}
    rev_rec = revs.get(str(revision))
    if not isinstance(rev_rec, dict):
        raise SotError(f"document '{doc_id}' has no registered revision '{revision}'")

    sections = list(rev_rec.get("sections") or [])
    if not sections and rev_rec.get("source_path") and os.path.isfile(rev_rec["source_path"]):
        parsed = parse_source_document(rev_rec["source_path"])
        sections = [s["name"] for s in parsed["sections"]]

    disps = ((st.get("section_dispositions") or {}).get(doc_id) or {}).get(str(revision)) or {}
    req_by_sec = {}
    cq_by_sec = {}
    for eid, e in sorted(ents.items()):
        d = e.get("data") or {}
        cp = d.get("clause_pointer") if isinstance(d.get("clause_pointer"), dict) else {}
        if cp.get("doc_id") != doc_id or str(cp.get("revision")) != str(revision):
            continue
        sec_key = _norm_ws(cp.get("section") or "").lower()
        if e.get("kind") == "requirement" and d.get("deleted") is not True:
            req_by_sec.setdefault(sec_key, []).append(eid)
        elif e.get("kind") == "clarification_query":
            cq_by_sec.setdefault(sec_key, []).append(eid)

    rows = []
    zero_undisp = []
    for sec in sections:
        sec_name = sec["name"] if isinstance(sec, dict) else str(sec)
        sk = _norm_ws(sec_name).lower()
        rids = req_by_sec.get(sk, [])
        cqs = cq_by_sec.get(sk, [])
        disp = disps.get(sec_name) or disps.get(sk)
        if not rids and not disp:
            zero_undisp.append(sec_name)
        rows.append({
            "section": sec_name,
            "requirement_count": len(rids),
            "requirements": rids,
            "clarification_query_count": len(cqs),
            "clarification_queries": cqs,
            "disposition": disp.get("disposition") if isinstance(disp, dict) else None,
            "status": "covered" if rids else ("dispositioned" if disp else "zero_requirements"),
        })

    return {
        "doc_id": doc_id,
        "revision": str(revision),
        "total_sections": len(rows),
        "total_requirements": sum(r["requirement_count"] for r in rows),
        "total_clarification_queries": sum(r["clarification_query_count"] for r in rows),
        "undispositioned_zero_req_sections": zero_undisp,
        "sections": rows,
    }


def _doc_is_contract_frozen(st, doc_id, rev_a):
    for bl in (st.get("baselines") or {}).values():
        if bl.get("freeze_kind") in ("contract_freeze", "handover_freeze", "requirements_baseline"):
            for src in (bl.get("bound_sources") or []):
                if isinstance(src, dict) and src.get("doc_id") == doc_id and str(src.get("revision")) == str(rev_a):
                    return True
    return False


def diff_source_revisions(st, doc_id, rev_a, rev_b):
    """Whole-document Rev A -> Rev B clause diff: aligns ALL clauses, maps to citing reqs, emits uncovered_changes."""
    ents = st.get("entities") or {}
    doc = ents.get(doc_id)
    if not doc or doc.get("kind") != "document":
        raise SotError(f"unknown controlled source document '{doc_id}'")
    revs = (doc.get("data") or {}).get("revisions") or {}
    ra = revs.get(str(rev_a))
    rb = revs.get(str(rev_b))
    if not isinstance(ra, dict):
        raise SotError(f"document '{doc_id}' missing registered revision '{rev_a}'")
    if not isinstance(rb, dict):
        raise SotError(f"document '{doc_id}' missing registered revision '{rev_b}'")

    unit_table = build_unit_table(st)
    clauses_a = load_rev_clauses(ra)
    clauses_b = load_rev_clauses(rb)
    contract_frozen = _doc_is_contract_frozen(st, doc_id, rev_a)
    aligned = align_source_clauses(clauses_a, clauses_b, unit_table=unit_table)

    a_outcome = {i: ("exact", cb, None) for i, _j, _ca, cb in aligned["exact"]}
    clause_changes = []

    for i, _j, ca, cb in aligned["moved"]:
        rec = {
            "change_id": make_change_id(doc_id, rev_a, rev_b, "moved", ca, cb),
            "alignment": "moved", "classification": "moved", "reason": "moved", "substantive": False,
            "kind": cb.get("kind", "prose"),
            "from_clause_id": ca.get("clause_id"), "to_clause_id": cb.get("clause_id"),
            "from_section": ca["section"], "to_section": cb["section"],
            "from_page": ca["page"], "to_page": cb["page"],
            "line_start": cb["line_start"], "line_end": cb["line_end"],
            "rev_a_quote": ca["quote"], "rev_b_quote": cb["quote"], "quote_sha256": cb["quote_sha256"],
            "citing_requirements": [],
        }
        clause_changes.append(rec)
        a_outcome[i] = ("moved", cb, rec)

    for i, _j, ca, cb, _sc in aligned["modified"]:
        is_tbl = is_table_clause(ca) or is_table_clause(cb)
        cls, detail = classify_clause_change(ca["quote"], cb["quote"], similarity, is_table=is_tbl, unit_table=unit_table)
        rec = {
            "change_id": make_change_id(doc_id, rev_a, rev_b, "modified", ca, cb),
            "alignment": "modified", "classification": detail.get("classification") or cls,
            "reason": detail.get("reason"), "substantive": bool(detail.get("substantive", True)),
            "moved_section": _norm_ws(ca["section"]).lower() != _norm_ws(cb["section"]).lower(),
            "kind": cb.get("kind", ca.get("kind", "prose")),
            "from_clause_id": ca.get("clause_id"), "to_clause_id": cb.get("clause_id"),
            "from_section": ca["section"], "section": cb["section"],
            "page": cb["page"], "line_start": cb["line_start"], "line_end": cb["line_end"],
            "rev_a_quote": ca["quote"], "rev_b_quote": cb["quote"],
            "rev_a_quote_sha256": ca["quote_sha256"], "rev_b_quote_sha256": cb["quote_sha256"],
            "citing_requirements": [],
            **detail,
        }
        clause_changes.append(rec)
        a_outcome[i] = ("modified", cb, rec)

    for i, ca in aligned["deleted"]:
        rec = {
            "change_id": make_change_id(doc_id, rev_a, rev_b, "deleted", ca, None),
            "alignment": "deleted", "classification": "deleted", "reason": "clause_deleted", "substantive": True,
            "kind": ca.get("kind", "prose"), "from_clause_id": ca.get("clause_id"),
            "section": ca["section"], "page": ca["page"],
            "line_start": ca["line_start"], "line_end": ca["line_end"],
            "rev_a_quote": ca["quote"], "rev_a_quote_sha256": ca["quote_sha256"],
            "potential_change_order": contract_frozen, "citing_requirements": [],
        }
        clause_changes.append(rec)
        a_outcome[i] = ("deleted", None, rec)

    added_recs = []
    for _j, cb in aligned["added"]:
        rec = {
            "change_id": make_change_id(doc_id, rev_a, rev_b, "added", None, cb),
            "alignment": "added", "classification": "added", "reason": "clause_added", "substantive": True,
            "kind": cb.get("kind", "prose"), "to_clause_id": cb.get("clause_id"),
            "section": cb["section"], "page": cb["page"],
            "line_start": cb["line_start"], "line_end": cb["line_end"],
            "rev_b_quote": cb["quote"], "quote": cb["quote"], "quote_sha256": cb["quote_sha256"],
            "potential_change_order": contract_frozen, "citing_requirements": [],
        }
        clause_changes.append(rec)
        added_recs.append((cb, rec))

    b_by_sec = {}
    for cb in clauses_b:
        b_by_sec.setdefault(_norm_ws(cb["section"]).lower(), []).append(cb)

    changed_reqs, cosmetic_edits, moved_clauses, deleted_clauses, unchanged_reqs = [], [], [], [], []

    for rid, ent in sorted(ents.items()):
        if ent.get("kind") != "requirement":
            continue
        d = ent.get("data") or {}
        if d.get("deleted") is True:
            continue
        cp = d.get("clause_pointer") if isinstance(d.get("clause_pointer"), dict) else None
        if not cp or cp.get("doc_id") != doc_id or str(cp.get("revision")) != str(rev_a):
            continue
        qa = str(cp.get("quote") or "")
        na = _norm_ws(qa)
        sec_key = _norm_ws(cp.get("section") or "").lower()

        a_idx = find_citing_rev_a_clause(cp, clauses_a, unit_table=unit_table)
        if a_idx is not None and a_idx in a_outcome:
            kind, cb, crec = a_outcome[a_idx]
            if kind == "exact":
                unchanged_reqs.append(rid)
                continue
            if kind == "moved":
                crec["citing_requirements"].append(rid)
                moved_cb = {**cb, "quote": qa, "quote_sha256": sha256_text(qa)} if (len(na) >= 12 and na in _norm_ws(cb["quote"]) and na != _norm_ws(cb["quote"])) else cb
                moved_clauses.append({
                    "req_id": rid, "change_id": crec["change_id"], "classification": "moved", "substantive": False,
                    "from_section": cp.get("section"), "to_section": moved_cb["section"],
                    "from_page": cp.get("page"), "to_page": moved_cb["page"],
                    "line_start": moved_cb["line_start"], "line_end": moved_cb["line_end"],
                    "quote": moved_cb["quote"], "quote_sha256": moved_cb["quote_sha256"],
                    "updated_clause_pointer": make_clause_pointer(doc_id, rev_b, moved_cb),
                })
                continue
            if kind == "modified":
                nb = _norm_ws(cb["quote"])
                if len(na) >= 12 and na != nb and na in nb:
                    unchanged_reqs.append(rid)
                    continue
                target_cb = cb
                if len(na) < len(nb) * 0.75:
                    best_sp, best_sc = cb, unit_aware_similarity(na, nb, unit_table=unit_table)
                    for sp in expand_narrow_spans(cb):
                        sc = unit_aware_similarity(na, sp["quote"], unit_table=unit_table)
                        if sc > best_sc:
                            best_sc, best_sp = sc, sp
                    target_cb = best_sp
                crec["citing_requirements"].append(rid)
                is_tbl = is_table_clause(clauses_a[a_idx]) or is_table_clause(target_cb)
                cls, detail = classify_clause_change(qa, target_cb["quote"], similarity, is_table=is_tbl, unit_table=unit_table)
                if cls == "unchanged":
                    unchanged_reqs.append(rid)
                elif cls == "cosmetic_edit":
                    cosmetic_edits.append({
                        "req_id": rid, "change_id": crec["change_id"], "section": target_cb["section"],
                        "rev_a_quote": qa, "rev_b_quote": target_cb["quote"], **detail,
                    })
                else:
                    changed_reqs.append({
                        "req_id": rid, "change_id": crec["change_id"], "flag": "source_changed",
                        "section": target_cb["section"], "page": target_cb["page"],
                        "line_start": target_cb["line_start"], "line_end": target_cb["line_end"],
                        "rev_a_quote": qa, "rev_b_quote": target_cb["quote"],
                        "rev_b_quote_sha256": target_cb["quote_sha256"],
                        "potential_change_order": bool(contract_frozen and detail.get("scope_or_threshold_changed")),
                        **detail,
                    })
                continue
            if kind == "deleted":
                alt_cb, alt_sc, alt_moved = match_quote_in_rev_b(qa, sec_key, b_by_sec, clauses_b, unit_table=unit_table)
                if alt_cb is not None and alt_sc == 1.0:
                    if alt_moved:
                        moved_clauses.append({
                            "req_id": rid, "classification": "moved", "substantive": False,
                            "from_section": cp.get("section"), "to_section": alt_cb["section"],
                            "from_page": cp.get("page"), "to_page": alt_cb["page"],
                            "line_start": alt_cb["line_start"], "line_end": alt_cb["line_end"],
                            "quote": alt_cb["quote"], "quote_sha256": alt_cb["quote_sha256"],
                            "updated_clause_pointer": make_clause_pointer(doc_id, rev_b, alt_cb),
                        })
                    else:
                        unchanged_reqs.append(rid)
                    continue
                crec["citing_requirements"].append(rid)
                deleted_clauses.append({
                    "req_id": rid, "change_id": crec["change_id"], "section": cp.get("section"),
                    "rev_a_quote": qa, "action": "propose_requirement_deleted",
                    "potential_change_order": contract_frozen,
                })
                continue

        best_cb, best_score, moved_flag = match_quote_in_rev_b(qa, sec_key, b_by_sec, clauses_b, unit_table=unit_table)
        if best_cb is None or best_score < 0.30:
            deleted_clauses.append({
                "req_id": rid, "section": cp.get("section"), "rev_a_quote": qa,
                "action": "propose_requirement_deleted", "potential_change_order": contract_frozen,
            })
        else:
            cls, detail = classify_clause_change(qa, best_cb["quote"], similarity, is_table=is_table_clause(best_cb), unit_table=unit_table)
            if moved_flag and cls in ("unchanged", "cosmetic_edit"):
                moved_clauses.append({
                    "req_id": rid, "classification": "moved", "substantive": False,
                    "from_section": cp.get("section"), "to_section": best_cb["section"],
                    "from_page": cp.get("page"), "to_page": best_cb["page"],
                    "line_start": best_cb["line_start"], "line_end": best_cb["line_end"],
                    "quote": best_cb["quote"], "quote_sha256": best_cb["quote_sha256"],
                    "updated_clause_pointer": make_clause_pointer(doc_id, rev_b, best_cb),
                })
            elif cls == "unchanged":
                unchanged_reqs.append(rid)
            elif cls == "cosmetic_edit":
                cosmetic_edits.append({
                    "req_id": rid, "section": best_cb["section"],
                    "rev_a_quote": qa, "rev_b_quote": best_cb["quote"], **detail,
                })
            else:
                changed_reqs.append({
                    "req_id": rid, "flag": "source_changed",
                    "section": best_cb["section"], "page": best_cb["page"],
                    "line_start": best_cb["line_start"], "line_end": best_cb["line_end"],
                    "rev_a_quote": qa, "rev_b_quote": best_cb["quote"],
                    "rev_b_quote_sha256": best_cb["quote_sha256"],
                    "potential_change_order": bool(contract_frozen and detail.get("scope_or_threshold_changed")),
                    **detail,
                })

    uncovered_changes = [
        {
            "flag": "uncovered_change", "status": "open", "doc_id": doc_id,
            "from_rev": str(rev_a), "to_rev": str(rev_b),
            "change_id": c["change_id"], "alignment": c["alignment"],
            "classification": c.get("classification"), "reason": c.get("reason"),
            "substantive": c.get("substantive", True), "kind": c.get("kind", "prose"),
            "section": c.get("section") or c.get("to_section") or c.get("from_section"),
            "page": c.get("page") or c.get("to_page") or c.get("from_page"),
            "line_start": c.get("line_start"), "line_end": c.get("line_end"),
            "rev_a_quote": c.get("rev_a_quote"), "rev_b_quote": c.get("rev_b_quote"),
            "potential_change_order": bool(contract_frozen and c.get("substantive", True)),
        }
        for c in clause_changes if not c["citing_requirements"]
    ]

    uncovered_clauses = [
        {
            "flag": "uncovered_clause", "change_id": rec["change_id"],
            "section": cb["section"], "page": cb["page"],
            "line_start": cb["line_start"], "line_end": cb["line_end"],
            "quote": cb["quote"], "quote_sha256": cb["quote_sha256"],
            "potential_change_order": contract_frozen,
        }
        for cb, rec in added_recs
        if not rec["citing_requirements"] and is_normative_clause(cb, unit_table=unit_table)
    ]

    cq_updates = check_open_clarification_queries(
        ents, doc_id, rev_a, rev_b, b_by_sec, clauses_b, changed_reqs,
        lambda qa_, sk_, bs_, cb_: match_quote_in_rev_b(qa_, sk_, bs_, cb_, unit_table=unit_table),
        similarity,
        lambda a_, b_: unit_aware_similarity(a_, b_, unit_table=unit_table),
        make_clause_pointer, _norm_ws, unit_table=unit_table,
    )
    proposed_closures = [u for u in cq_updates if u.get("action") == "propose_close_clarification_query"]

    affected_req_ids = {c["req_id"] for c in changed_reqs} | {d["req_id"] for d in deleted_clauses}
    suspect_proofs, untouched_proofs = [], []
    for rid, ent in sorted(ents.items()):
        if ent.get("kind") != "requirement":
            continue
        for pid, vv in sorted((ent.get("vv_results") or {}).items()):
            entry = {
                "proof_event_id": vv.get("event_id"), "subject": rid,
                "requirement": rid, "plan_id": pid, "result": vv.get("result"),
            }
            (suspect_proofs if rid in affected_req_ids else untouched_proofs).append(entry)

    pcos = (
        [{"kind": "changed_clause", "req_id": c["req_id"], "section": c["section"], "reason": c.get("reason")} for c in changed_reqs if c.get("potential_change_order")]
        + [{"kind": "deleted_clause", "req_id": d["req_id"], "section": d["section"]} for d in deleted_clauses if d.get("potential_change_order")]
        + [{"kind": "new_clause", "section": u["section"], "quote": u["quote"]} for u in uncovered_clauses if u.get("potential_change_order")]
    )

    return {
        "doc_id": doc_id, "from_rev": str(rev_a), "to_rev": str(rev_b),
        "contract_frozen": contract_frozen,
        "rev_a_clause_count": len(clauses_a), "rev_b_clause_count": len(clauses_b),
        "clause_changes": clause_changes, "uncovered_changes": uncovered_changes,
        "changed_requirements": changed_reqs, "deleted_clauses": deleted_clauses,
        "uncovered_clauses": uncovered_clauses, "moved_clauses": moved_clauses,
        "cosmetic_edits": cosmetic_edits, "unchanged_requirements": unchanged_reqs,
        "clarification_query_updates": cq_updates, "proposed_query_closures": proposed_closures,
        "potential_change_orders": pcos, "suspect_proofs": suspect_proofs, "untouched_proofs": untouched_proofs,
        "summary": {
            "rev_a_clauses": len(clauses_a), "rev_b_clauses": len(clauses_b),
            "exact": len(aligned["exact"]), "clause_changes": len(clause_changes),
            "uncovered_changes": len(uncovered_changes), "changed": len(changed_reqs),
            "deleted": len(deleted_clauses), "uncovered": len(uncovered_clauses),
            "moved": len(moved_clauses), "cosmetic": len(cosmetic_edits),
            "unchanged": len(unchanged_reqs), "clarification_query_updates": len(cq_updates),
            "proposed_query_closures": len(proposed_closures),
            "potential_change_orders": len(pcos),
            "suspect_proofs": len(suspect_proofs), "untouched_proofs": len(untouched_proofs),
        },
    }
