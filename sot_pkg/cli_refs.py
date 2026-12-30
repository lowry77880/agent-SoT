"""CLI commands for document cross-references and the missing-input register (FR-28).

Registers:
  - sot.py ref add --from <doc> --page N --to <identifier> --context "<quote>" [--affects ...]
  - sot.py ref list [--all] [--json]
  - sot.py ref rule-out <missing_input_id> --basis "<written basis>"
  - sot.py ref scan <pdf-or-dir> [--patterns <json>] [--record] [--affects ...]
  - sot.py coverage [--json]
"""
import glob
import json
import os

from .core import SotError, cached_state, check_role, now_iso
from .coverage import entity_document_total_pages, summarize_page_coverage
from .missing_inputs import (
    document_register_ids,
    is_document_registered,
    list_missing_inputs,
    normalize_doc_id,
    referenced_not_provided_summary,
    scan_corpus_for_missing_inputs,
    slugify_doc_id,
)
from .commit_gate import commit_events_locked


def _parse_affects(raw):
    if not raw:
        return []
    out = []
    for item in raw:
        for part in str(item).split(","):
            s = part.strip()
            if s and s not in out:
                out.append(s)
    return out


def cmd_ref(a):
    sub = getattr(a, "ref_cmd", None) or "list"
    st = cached_state()

    if sub == "list":
        if getattr(a, "role", None):
            check_role(a.role, "read")
        items = list_missing_inputs(st, include_closed=bool(getattr(a, "all", False)))
        refs = list(st.get("references") or [])
        payload = {
            "op": "ref_list",
            "total_cross_references": len(refs),
            "missing_inputs_count": len(items),
            "missing_inputs": items,
            "references": refs,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    if sub == "add":
        role = a.role or "contributor"
        check_role(role, "propose")
        actor = a.actor or f"{role}.agent"
        from_doc = str(a.from_doc).strip()
        to_id = str(a.to_id).strip()
        page = int(a.page)
        context = str(a.context or "").strip()
        affects = _parse_affects(getattr(a, "affects", None))
        rationale = a.rationale or f"Recorded cross-reference from {from_doc} p.{page} to {to_id}"

        events = [{
            "type": "reference.recorded",
            "subject": from_doc,
            "actor": actor,
            "role": role,
            "timestamp": now_iso(),
            "rationale": rationale,
            "evidence": [{"kind": "document", "ref": f"{from_doc} p.{page}"}],
            "parents": [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {
                "from_doc": from_doc,
                "page": page,
                "to_id": to_id,
                "context": context,
                "affects": affects,
            },
        }]

        reg_doc = is_document_registered(st, to_id)
        mi_subject = None
        mi_action = "registered"
        if not reg_doc:
            mi_subject = slugify_doc_id(to_id)
            existing = (st.get("entities") or {}).get(mi_subject)
            cit = {"doc": from_doc, "page": page, "context": context}
            if existing is None:
                mi_action = "opened"
                events.append({
                    "type": "entity.created",
                    "subject": mi_subject,
                    "actor": actor,
                    "role": role,
                    "timestamp": now_iso(),
                    "rationale": f"Referenced document '{to_id}' not in register (cited by {from_doc} p.{page})",
                    "evidence": [{"kind": "document", "ref": f"{from_doc} p.{page}"}],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {
                        "kind": "missing_input",
                        "title": f"Missing input: {to_id}",
                        "data": {
                            "target_id": to_id,
                            "citing_doc": from_doc,
                            "citing_page": page,
                            "context": context,
                            "citations": [cit],
                            "affected_scope": affects,
                            "missing_status": "open",
                        },
                        "refs": [from_doc] if from_doc in (st.get("entities") or {}) else [],
                        "tags": ["missing_input"],
                    },
                })
            else:
                mi_action = "updated"
                ed = existing.get("data") or {}
                cits = list(ed.get("citations") or [])
                if cit not in cits:
                    cits.append(cit)
                merged_scope = list(ed.get("affected_scope") or [])
                for s in affects:
                    if s not in merged_scope:
                        merged_scope.append(s)
                events.append({
                    "type": "entity.revised",
                    "subject": mi_subject,
                    "actor": actor,
                    "role": role,
                    "timestamp": now_iso(),
                    "rationale": f"Added citation from {from_doc} p.{page} to missing_input '{mi_subject}'",
                    "evidence": [{"kind": "document", "ref": f"{from_doc} p.{page}"}],
                    "parents": [],
                    "input_set": None,
                    "status": existing.get("status", "Preliminary"),
                    "payload": {
                        "data": {
                            "citations": cits,
                            "affected_scope": merged_scope,
                        },
                    },
                })

        committed = commit_events_locked(events)
        print(json.dumps({
            "op": "ref_add",
            "from_doc": from_doc,
            "page": page,
            "to_id": to_id,
            "registered_as": reg_doc,
            "missing_input": mi_subject,
            "missing_input_action": mi_action,
            "events": [e["event_id"] for e in committed],
        }, indent=2, ensure_ascii=False))
        return 0

    if sub == "rule-out":
        role = a.role or "reviewer"
        check_role(role, "propose")
        actor = a.actor or f"{role}.agent"
        mid = a.subject
        ent = (st.get("entities") or {}).get(mid)
        if not isinstance(ent, dict) or ent.get("kind") != "missing_input":
            raise SotError(f"unknown missing_input '{mid}'")
        basis = str(a.basis or "").strip()
        if not basis:
            raise SotError("[FR-28.written_basis_required] --basis requires a non-empty written justification")
        ev = {
            "type": "entity.revised",
            "subject": mid,
            "actor": actor,
            "role": role,
            "timestamp": now_iso(),
            "rationale": a.rationale or f"Ruled missing_input '{mid}' out of scope: {basis}",
            "evidence": [],
            "parents": [],
            "input_set": None,
            "status": "Verified",
            "payload": {
                "data": {
                    "missing_status": "ruled_out_of_scope",
                    "out_of_scope_basis": basis,
                },
            },
        }
        committed = commit_events_locked([ev])
        print(json.dumps({
            "op": "ref_rule_out",
            "subject": mid,
            "missing_status": "ruled_out_of_scope",
            "basis": basis,
            "events": [e["event_id"] for e in committed],
        }, indent=2, ensure_ascii=False))
        return 0

    if sub == "scan":
        target_path = a.path
        if os.path.isdir(target_path):
            pdf_paths = sorted(glob.glob(os.path.join(target_path, "*.pdf")))
        elif os.path.isfile(target_path):
            pdf_paths = [target_path]
        else:
            raise SotError(f"path not found: {target_path}")
        patterns = None
        if getattr(a, "patterns", None):
            with open(a.patterns, encoding="utf-8") as f:
                patterns = json.load(f)
        reg_ids = set(document_register_ids(st).keys())
        report = scan_corpus_for_missing_inputs(pdf_paths, registered_ids=reg_ids, patterns=patterns)
        if getattr(a, "record", False):
            role = a.role or "contributor"
            check_role(role, "propose")
            actor = a.actor or f"{role}.agent"
            affects = _parse_affects(getattr(a, "affects", None))
            events = []
            existing_ents = set((st.get("entities") or {}).keys())
            for item in report["missing_targets"]:
                fc = item["first_citation"]
                tid = item["target_id"]
                mid = slugify_doc_id(tid)
                events.append({
                    "type": "reference.recorded",
                    "subject": fc["citing_doc"],
                    "actor": actor,
                    "role": role,
                    "timestamp": now_iso(),
                    "rationale": f"Scanned cross-reference from {fc['citing_doc']} p.{fc['page']} to {tid}",
                    "evidence": [{"kind": "document", "ref": f"{fc['citing_doc']} p.{fc['page']}"}],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {
                        "from_doc": fc["citing_doc"],
                        "page": fc["page"],
                        "to_id": tid,
                        "context": fc["context"],
                        "affects": affects,
                    },
                })
                if mid not in existing_ents:
                    existing_ents.add(mid)
                    events.append({
                        "type": "entity.created",
                        "subject": mid,
                        "actor": actor,
                        "role": role,
                        "timestamp": now_iso(),
                        "rationale": f"Scanner detected unprovided reference '{tid}' in {fc['citing_doc']} p.{fc['page']}",
                        "evidence": [{"kind": "document", "ref": f"{fc['citing_doc']} p.{fc['page']}"}],
                        "parents": [],
                        "input_set": None,
                        "status": "Preliminary",
                        "payload": {
                            "kind": "missing_input",
                            "title": f"Missing input: {tid}",
                            "data": {
                                "target_id": tid,
                                "citing_doc": fc["citing_doc"],
                                "citing_page": fc["page"],
                                "context": fc["context"],
                                "citations": [
                                    {"doc": c["citing_doc"], "page": c["page"], "context": c["context"]}
                                    for c in item["citations"][:20]
                                ],
                                "affected_scope": affects,
                                "missing_status": "open",
                            },
                            "refs": [],
                            "tags": ["missing_input", "scanned"],
                        },
                    })
            if events:
                committed = commit_events_locked(events)
                report["recorded_events"] = len(committed)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    raise SotError(f"unknown ref subcommand: {sub}")


def cmd_coverage(a):
    st = cached_state()
    if getattr(a, "role", None):
        check_role(a.role, "read")
    items = []
    total_pages, parsed_pages, unparsed_total = 0, 0, 0
    for sid, ent in sorted((st.get("entities") or {}).items()):
        if not isinstance(ent, dict):
            continue
        cov_list = list((ent.get("data") or {}).get("page_coverage") or [])
        if not cov_list and ent.get("kind") not in ("document", "artifact"):
            continue
        summ = summarize_page_coverage(cov_list, document_total_pages=entity_document_total_pages(ent))
        total_pages += summ["total_pages"]
        parsed_pages += summ["parsed_pages"]
        unparsed_total += len(summ["unparsed_pages"])
        items.append({
            "entity_id": sid,
            "kind": ent.get("kind"),
            "title": ent.get("title"),
            "summary": summ,
        })
    ref_summ = referenced_not_provided_summary(st)
    out = {
        "op": "coverage",
        "store_summary": {
            "tracked_entities": len(items),
            "total_pages": total_pages,
            "parsed_pages": parsed_pages,
            "unparsed_pages_count": unparsed_total,
            "coverage_ratio": round(parsed_pages / total_pages, 4) if total_pages else None,
            "total_cross_references": ref_summ["total_cross_references"],
            "referenced_not_provided_count": ref_summ["referenced_not_provided_count"],
        },
        "referenced_not_provided": ref_summ["referenced_not_provided"],
        "entities": items,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


def register_ref_subcommands(sp):
    rf = sp.add_parser("ref", help="document cross-references and missing-input register (FR-28)")
    rf.set_defaults(fn=cmd_ref, ref_cmd="list")
    rsub = rf.add_subparsers(dest="ref_cmd")

    ra = rsub.add_parser("add", help="record a cross-reference and open missing_input if target is not registered")
    ra.add_argument("--from", dest="from_doc", required=True, help="citing document ID or filename")
    ra.add_argument("--page", type=int, required=True, help="1-based page number in citing document")
    ra.add_argument("--to", dest="to_id", required=True, help="referenced target document identifier")
    ra.add_argument("--context", required=True, help="quoted context from citing page")
    ra.add_argument("--affects", action="append", default=[], help="affected entity/system scope (comma-separated or repeatable)")
    ra.add_argument("--role", default="contributor")
    ra.add_argument("--actor")
    ra.add_argument("--rationale")
    ra.set_defaults(fn=cmd_ref)

    rl = rsub.add_parser("list", help="list recorded cross-references and missing_input items")
    rl.add_argument("--all", action="store_true", help="include received and ruled_out_of_scope items")
    rl.add_argument("--role")
    rl.add_argument("--json", action="store_true", default=True)
    rl.set_defaults(fn=cmd_ref)

    ro = rsub.add_parser("rule-out", help="rule an open missing_input out of scope (token-bound human required)")
    ro.add_argument("subject", help="missing_input entity subject ID")
    ro.add_argument("--basis", required=True, help="written justification for ruling out of scope")
    ro.add_argument("--role", default="reviewer")
    ro.add_argument("--actor")
    ro.add_argument("--rationale")
    ro.set_defaults(fn=cmd_ref)

    rs = rsub.add_parser("scan", help="scan PDF(s) via pdftotext for cross-referenced document IDs")
    rs.add_argument("path", help="PDF file or directory of PDFs")
    rs.add_argument("--patterns", help="optional JSON file of custom regex pattern specs")
    rs.add_argument("--record", action="store_true", help="record missing references into the store")
    rs.add_argument("--affects", action="append", default=[], help="affected scope for recorded missing_input items")
    rs.add_argument("--role", default="contributor")
    rs.add_argument("--actor")
    rs.add_argument("--json", action="store_true", default=True)
    rs.set_defaults(fn=cmd_ref)

    cv = sp.add_parser("coverage", help="report page extraction coverage and documents referenced but not provided")
    cv.add_argument("--role")
    cv.add_argument("--json", action="store_true", default=True)
    cv.set_defaults(fn=cmd_coverage)
