"""Missing-input register and document cross-reference scanner (FR-28).

Tracks cross-references from citing source documents/pages to external document
identifiers (drawings, sheets, specifications, project reports, KKD numbers).
When a referenced identifier is not present in the store's document register,
a first-class `missing_input` entity is opened.

Enforcement:
- Open `missing_input` items block transitioning any entity in `affected_scope`
  to `Verified` (or closed/approved statuses) and block `baseline.created`
  covering affected scope.
- Clearing a `missing_input` requires either:
    1. Adding the referenced document to the register (auto-resolves to `received`), or
    2. A token-bound human principal ruling it `ruled_out_of_scope` with a written basis.
"""
import copy
import json
import os
import re
import subprocess

__all__ = [
    "MISSING_INPUT_STATUSES",
    "DEFAULT_DOC_ID_PATTERNS",
    "normalize_doc_id",
    "slugify_doc_id",
    "document_register_ids",
    "is_document_registered",
    "is_missing_input_open",
    "validate_missing_input_data",
    "blocking_missing_inputs",
    "blocking_missing_inputs_for_baseline",
    "auto_resolve_missing_inputs_for_document",
    "list_missing_inputs",
    "referenced_not_provided_summary",
    "scan_text_for_references",
    "scan_pdf_for_references",
    "scan_corpus_for_missing_inputs",
    "evaluate_missing_input_authority",
    "apply_reference_recorded_event",
]

MISSING_INPUT_STATUSES = ("open", "received", "ruled_out_of_scope")

# Configurable regex patterns for physical engineering document identifiers.
# Each entry is (pattern_name, regex_string, group_index).
DEFAULT_DOC_ID_PATTERNS = (
    # Peterhead / oil-and-gas / EPC project document numbers (e.g. PCCS-00-PT-ZR-0001-00001)
    ("epc_project_doc", r"\b([A-Z]{2,6}-\d{2}-[A-Z0-9]{1,4}-[A-Z0-9]{1,4}-\d{3,6}(?:-[A-Z0-9]{1,6}){0,2})\b", 1),
    # KKD / Key Knowledge Deliverable numbers (e.g. KKD 11.43, KKD-04, PCCS-05-PT-ZR-3401)
    ("kkd_id", r"\b(KKD[- ]?\d{1,3}(?:\.\d{1,3})?[A-Z]?)\b", 1),
    # CSI MasterFormat / spec section numbers (e.g. Spec 23 05 00, Section 03 30 00)
    ("spec_section", r"\b(?:Spec(?:ification)?|Section)\s+(\d{2}\s+\d{2}\s+\d{2}(?:\.\d{1,2})?)\b", 1),
    # Drawing / sheet numbers with explicit label (e.g. Sheet S-401, Dwg A-102, Drawing P&ID-001)
    ("drawing_sheet", r"\b(?:Sheet|Dwg\.?|Drawing)\s+([A-Z]{1,4}[&-]?[A-Z]{0,3}-?\d{2,5}[A-Z]?(?:-\d{1,4})?)\b", 1),
    # Explicit cross-reference phrasing (e.g. "see document DOC-123", "refer to Report ABC-01")
    ("explicit_doc_ref", r"\b(?:see|refer\s+to|per|ref\.?)\s+(?:document|doc\.?|report|drawing|dwg\.?|sheet|spec(?:ification)?|deliverable|study)\s+(?:no\.?\s*)?([A-Z]{1,6}[-/]?\d{2,6}(?:[-./][A-Z0-9]{1,8}){0,5})\b", 1),
)

_NOISE_EXACT = frozenset({
    "ISO", "BS", "EN", "ASME", "API", "ASTM", "ANSI", "IEC", "IEEE", "NFPA", "OSHA",
    "HSE", "UK", "EU", "US", "CO2", "NO2", "SO2", "H2S", "O2", "N2", "CH4",
    "FEED", "EPC", "CCS", "PCCS", "KKD", "PID", "PFD", "HMB", "HAZOP", "SIL",
})

_DATE_LIKE_RE = re.compile(r"^(?:19|20)\d{2}[-/]\d{1,2}(?:[-/]\d{1,2})?$")
_PURE_NUM_RE = re.compile(r"^\d+(?:\.\d+)?$")


def normalize_doc_id(identifier):
    """Canonical uppercase comparison key for document identifiers."""
    if not isinstance(identifier, str):
        return ""
    s = re.sub(r"\s+", " ", identifier.strip()).upper()
    s = re.sub(r"[.,;:)]+$", "", s)
    return s


def slugify_doc_id(identifier):
    """Deterministic entity subject slug for a missing_input target_id."""
    norm = normalize_doc_id(identifier).lower()
    slug = re.sub(r"[^a-z0-9]+", "_", norm).strip("_")
    return f"missing_input.{slug or 'unknown'}"


def _extract_doc_identifiers_from_entity(sid, ent):
    """Return set of normalized identifiers belonging to a document entity."""
    ids = set()
    if not isinstance(ent, dict):
        return ids
    ids.add(normalize_doc_id(sid))
    if "." in sid:
        ids.add(normalize_doc_id(sid.split(".", 1)[1]))
    d = ent.get("data") or {}
    for key in ("doc_id", "document_id", "document_number", "doc_number", "doc_no", "source_id", "filename", "file", "kkd", "kkd_number", "kkd_id", "report_number"):
        v = d.get(key)
        if isinstance(v, str) and v.strip():
            ids.add(normalize_doc_id(v))
            if v.lower().endswith(".pdf"):
                ids.add(normalize_doc_id(v[:-4]))
            if key in ("kkd", "kkd_number", "kkd_id"):
                kv = re.sub(r"\s+", ".", v.strip())
                if not kv.upper().startswith("KKD"):
                    ids.add(normalize_doc_id(f"KKD {kv}"))
    for key in ("aliases", "document_numbers", "doc_ids"):
        vals = d.get(key)
        if isinstance(vals, list):
            for v in vals:
                if isinstance(v, str) and v.strip():
                    ids.add(normalize_doc_id(v))
    # Also scan title for embedded canonical EPC/KKD IDs
    title = str(ent.get("title") or "")
    for _pname, pat, grp in DEFAULT_DOC_ID_PATTERNS[:2]:
        for m in re.finditer(pat, title, flags=re.IGNORECASE):
            ids.add(normalize_doc_id(m.group(grp)))
    ids.discard("")
    return ids


def document_register_ids(st):
    """Return dict mapping normalized_doc_id -> document entity subject for all registered documents."""
    reg = {}
    ents = (st or {}).get("entities") or {}
    for sid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "document":
            continue
        for nid in _extract_doc_identifiers_from_entity(sid, ent):
            reg.setdefault(nid, sid)
    return reg


def is_document_registered(st, identifier):
    """Return registering document entity subject if identifier is in the register, else None."""
    nid = normalize_doc_id(identifier)
    if not nid:
        return None
    reg = document_register_ids(st)
    if nid in reg:
        return reg[nid]
    # Try compact form ignoring spaces/hyphens (e.g. "KKD 11.43" vs "KKD-11.43")
    compact = re.sub(r"[\s_-]+", "", nid)
    for k, doc_sid in reg.items():
        if re.sub(r"[\s_-]+", "", k) == compact:
            return doc_sid
    return None


def is_missing_input_open(ent):
    """Return True iff ent is an open missing_input entity."""
    if not isinstance(ent, dict) or ent.get("kind") != "missing_input":
        return False
    d = ent.get("data") or {}
    ms = str(d.get("missing_status", "open")).strip().lower()
    return ms == "open"


def validate_missing_input_data(sid, data):
    """Validate schema fields for a missing_input entity's data dict."""
    errs = []
    if not isinstance(data, dict):
        return [f"[FR-28.schema] missing_input '{sid}' requires a data object"]
    tid = data.get("target_id")
    if not isinstance(tid, str) or not tid.strip():
        errs.append(f"[FR-28.schema] missing_input '{sid}' requires non-empty string 'target_id'")
    cdoc = data.get("citing_doc")
    if not isinstance(cdoc, str) or not cdoc.strip():
        errs.append(f"[FR-28.schema] missing_input '{sid}' requires non-empty string 'citing_doc'")
    ms = str(data.get("missing_status", "open")).strip().lower()
    if ms not in MISSING_INPUT_STATUSES:
        errs.append(
            f"[FR-28.schema] missing_input '{sid}' invalid missing_status {ms!r}; expected one of {list(MISSING_INPUT_STATUSES)}"
        )
    if ms == "ruled_out_of_scope":
        basis = str(data.get("out_of_scope_basis") or "").strip()
        if not basis:
            errs.append(
                f"[FR-28.written_basis_required] missing_input '{sid}' ruled_out_of_scope requires non-empty written 'out_of_scope_basis'"
            )
    scope = data.get("affected_scope")
    if scope is not None:
        if not isinstance(scope, list) or not all(isinstance(x, str) and x.strip() for x in scope):
            errs.append(f"[FR-28.schema] missing_input '{sid}' affected_scope must be a list of non-empty strings")
    return errs


def _matches_scope(pattern, subject, field=None):
    """Match an affected_scope pattern against an entity subject (supports exact, prefix*, and *)."""
    from .gov_rules import _matches_target
    return _matches_target(pattern, subject, field)


def blocking_missing_inputs(st, subject, field=None):
    """Return list of (missing_input_id, entity) for open missing_input items blocking subject."""
    ents = (st or {}).get("entities") or {}
    found = []
    for mid, ent in sorted(ents.items()):
        if not is_missing_input_open(ent):
            continue
        scope = (ent.get("data") or {}).get("affected_scope") or []
        if any(_matches_scope(pat, subject, field) for pat in scope):
            found.append((mid, ent))
    return found


def blocking_missing_inputs_for_baseline(st, payload=None):
    """Return list of (missing_input_id, entity) blocking a baseline.created event."""
    ents = (st or {}).get("entities") or {}
    p = payload if isinstance(payload, dict) else {}
    ev_vers = p.get("entity_versions")
    if isinstance(ev_vers, dict) and ev_vers:
        target_subjects = [s for s in ev_vers.keys() if (ents.get(s) or {}).get("kind") != "missing_input"]
    else:
        target_subjects = [s for s, e in ents.items() if isinstance(e, dict) and e.get("kind") != "missing_input"]

    found = []
    for mid, ent in sorted(ents.items()):
        if not is_missing_input_open(ent):
            continue
        scope = (ent.get("data") or {}).get("affected_scope") or []
        if not scope:
            continue
        if "*" in scope or any(_matches_scope(pat, subj) for pat in scope for subj in target_subjects):
            found.append((mid, ent))
    return found


def auto_resolve_missing_inputs_for_document(st, doc_sid, doc_ent, ev):
    """Auto-resolve any open missing_input entities whose target_id matches newly registered doc_ent."""
    if not isinstance(doc_ent, dict) or doc_ent.get("kind") != "document":
        return []
    doc_ids = _extract_doc_identifiers_from_entity(doc_sid, doc_ent)
    if not doc_ids:
        return []
    compact_doc_ids = {re.sub(r"[\s_-]+", "", x) for x in doc_ids}
    resolved = []
    ents = (st or {}).get("entities") or {}
    for mid, ent in sorted(ents.items()):
        if not is_missing_input_open(ent):
            continue
        d = ent.get("data") or {}
        tid_norm = normalize_doc_id(d.get("target_id") or "")
        if not tid_norm:
            continue
        tid_compact = re.sub(r"[\s_-]+", "", tid_norm)
        if tid_norm in doc_ids or tid_compact in compact_doc_ids:
            d["missing_status"] = "received"
            d["resolved_by_doc"] = doc_sid
            d["resolved_event"] = ev.get("event_id")
            d["resolved_at"] = ev.get("timestamp")
            ent["status"] = "Verified"
            resolved.append(mid)
    return resolved


def list_missing_inputs(st, include_closed=False):
    """Return structured list of missing_input records from state."""
    ents = (st or {}).get("entities") or {}
    out = []
    for mid, ent in sorted(ents.items()):
        if not isinstance(ent, dict) or ent.get("kind") != "missing_input":
            continue
        d = ent.get("data") or {}
        ms = str(d.get("missing_status", "open")).strip().lower()
        if not include_closed and ms != "open":
            continue
        out.append({
            "subject": mid,
            "target_id": d.get("target_id"),
            "missing_status": ms,
            "status": ent.get("status"),
            "citing_doc": d.get("citing_doc"),
            "citing_page": d.get("citing_page"),
            "context": d.get("context") or "",
            "citations": list(d.get("citations") or []),
            "affected_scope": list(d.get("affected_scope") or []),
            "out_of_scope_basis": d.get("out_of_scope_basis"),
            "resolved_by_doc": d.get("resolved_by_doc"),
        })
    return out


def referenced_not_provided_summary(st):
    """Return coverage summary of documents referenced in cross-references but not provided."""
    open_items = list_missing_inputs(st, include_closed=False)
    refs = list((st or {}).get("references") or [])
    return {
        "total_cross_references": len(refs),
        "referenced_not_provided_count": len(open_items),
        "referenced_not_provided": [
            {
                "subject": item["subject"],
                "target_id": item["target_id"],
                "citing_doc": item["citing_doc"],
                "citing_page": item["citing_page"],
                "context": item["context"],
                "affected_scope": item["affected_scope"],
            }
            for item in open_items
        ],
    }


def _compile_patterns(patterns=None):
    raw = patterns if patterns is not None else DEFAULT_DOC_ID_PATTERNS
    compiled = []
    for entry in raw:
        if isinstance(entry, dict):
            name = str(entry.get("name") or "custom")
            rx = re.compile(entry["regex"], flags=re.IGNORECASE)
            grp = int(entry.get("group", 1))
        else:
            name, rx_s, grp = entry
            rx = re.compile(rx_s, flags=re.IGNORECASE)
        compiled.append((name, rx, grp))
    return compiled


def _is_likely_noise(raw_id):
    norm = normalize_doc_id(raw_id)
    if not norm or len(norm) < 4:
        return True
    if norm in _NOISE_EXACT:
        return True
    if _DATE_LIKE_RE.match(norm) or _PURE_NUM_RE.match(norm):
        return True
    return False


def _extract_quote(page_text, start, end, radius=90):
    lo = max(0, start - radius)
    hi = min(len(page_text), end + radius)
    snippet = page_text[lo:hi]
    return re.sub(r"\s+", " ", snippet).strip()


def scan_text_for_references(pages_text, patterns=None, self_ids=None, citing_doc=None):
    """Scan iterable of (page_num, text) tuples for likely document IDs.

    Returns deduplicated list of dicts: {citing_doc, page, to_id, normalized_id, pattern, context}.
    """
    compiled = _compile_patterns(patterns)
    self_norm = {normalize_doc_id(x) for x in (self_ids or []) if x}
    self_compact = {re.sub(r"[\s_-]+", "", x) for x in self_norm}
    hits = []
    seen_per_page = set()

    for page_num, text in pages_text:
        if not text:
            continue
        for pname, rx, grp in compiled:
            for m in rx.finditer(text):
                raw_id = m.group(grp).strip()
                norm = normalize_doc_id(raw_id)
                if _is_likely_noise(raw_id):
                    continue
                compact = re.sub(r"[\s_-]+", "", norm)
                if norm in self_norm or compact in self_compact:
                    continue
                key = (page_num, compact)
                if key in seen_per_page:
                    continue
                seen_per_page.add(key)
                hits.append({
                    "citing_doc": citing_doc,
                    "page": int(page_num),
                    "to_id": norm,
                    "normalized_id": norm,
                    "pattern": pname,
                    "context": _extract_quote(text, m.start(), m.end()),
                })
    return hits


def scan_pdf_for_references(pdf_path, patterns=None, self_ids=None, citing_doc=None):
    """Run pdftotext on pdf_path and scan page-by-page for document cross-references."""
    proc = subprocess.run(
        ["pdftotext", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"pdftotext failed on {pdf_path}: {proc.stderr.strip()}")
    pages = proc.stdout.split("\f")
    # pdftotext appends a trailing form-feed
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    doc_label = citing_doc or os.path.basename(str(pdf_path))
    pages_text = [(idx + 1, txt) for idx, txt in enumerate(pages)]
    return scan_text_for_references(pages_text, patterns=patterns, self_ids=self_ids, citing_doc=doc_label)


def scan_corpus_for_missing_inputs(pdf_paths, registered_ids=None, patterns=None):
    """Scan a list of PDF paths and identify all cross-references and those missing from registered_ids."""
    reg_norm = {normalize_doc_id(x) for x in (registered_ids or []) if x}
    reg_compact = {re.sub(r"[\s_-]+", "", x) for x in reg_norm}
    all_hits = []
    for p in pdf_paths:
        base = os.path.basename(str(p))
        stem = os.path.splitext(base)[0]
        hits = scan_pdf_for_references(p, patterns=patterns, self_ids=[base, stem], citing_doc=base)
        all_hits.extend(hits)

    by_target = {}
    for h in all_hits:
        compact = re.sub(r"[\s_-]+", "", h["normalized_id"])
        is_reg = h["normalized_id"] in reg_norm or compact in reg_compact
        entry = by_target.setdefault(compact, {
            "target_id": h["to_id"],
            "registered": is_reg,
            "patterns": set(),
            "citations": [],
        })
        entry["patterns"].add(h["pattern"])
        entry["citations"].append({
            "citing_doc": h["citing_doc"],
            "page": h["page"],
            "context": h["context"],
            "pattern": h["pattern"],
        })

    unique_targets = []
    missing_targets = []
    for entry in sorted(by_target.values(), key=lambda x: (-len(x["citations"]), x["target_id"])):
        rec = {
            "target_id": entry["target_id"],
            "registered": entry["registered"],
            "patterns": sorted(entry["patterns"]),
            "citation_count": len(entry["citations"]),
            "first_citation": entry["citations"][0],
            "citations": entry["citations"],
        }
        unique_targets.append(rec)
        if not entry["registered"]:
            missing_targets.append(rec)

    return {
        "pdfs_scanned": len(pdf_paths),
        "total_hits": len(all_hits),
        "unique_targets_count": len(unique_targets),
        "missing_targets_count": len(missing_targets),
        "unique_targets": unique_targets,
        "missing_targets": missing_targets,
    }


def evaluate_missing_input_authority(st, ev, scope, t, sid, p, before, after, new_status, old_status, closed_statuses, free_keys, emit):
    """Enforce FR-28 missing-input rules inside evaluate_authority_table."""
    from .gov_principals import check_human_principal

    if scope == "missing_input":
        if t in ("entity.created", "project.defined", "requirement.defined", "decision.recorded"):
            pd = p.get("data") if isinstance(p.get("data"), dict) else {}
            ms = str(pd.get("missing_status", "open")).strip().lower()
            if ms != "open" or new_status in closed_statuses:
                for code, msg in check_human_principal(ev, sid, f"create closed/resolved missing_input ({ms})", trigger="kind='missing_input'"):
                    emit(code, msg)
        elif t in ("entity.revised", "status.changed") and before is not None:
            b_data = before.get("data") or {}
            p_data = p.get("data") if isinstance(p.get("data"), dict) else {}
            agent_append_ok = (
                t == "entity.revised"
                and new_status == old_status
                and not p.get("field_provenance")
                and all(p.get(mk, before.get(mk)) == before.get(mk) for mk in ("title", "refs", "tags"))
            )
            if agent_append_ok:
                for k, v in p_data.items():
                    if k in free_keys:
                        continue
                    if k == "citations" and isinstance(v, list):
                        prev_cits = list(b_data.get("citations") or [])
                        if all(pc in v for pc in prev_cits):
                            continue
                    if k == "affected_scope" and isinstance(v, list):
                        prev_sc = list(b_data.get("affected_scope") or [])
                        if all(ps in v for ps in prev_sc):
                            continue
                    agent_append_ok = False
                    break
            if not agent_append_ok:
                for code, msg in check_human_principal(ev, sid, "clear or modify protected missing_input", trigger="kind='missing_input'"):
                    emit(code, msg)
        if after is not None:
            for msg in validate_missing_input_data(sid, after.get("data") or {}):
                code = "FR-28.written_basis_required" if "written_basis_required" in msg else "FR-28.schema"
                emit(code, msg)

    if scope != "missing_input" and t in ("entity.created", "entity.revised", "status.changed", "project.defined", "requirement.defined", "decision.recorded"):
        if new_status in closed_statuses and (before is None or new_status != old_status):
            for mid, ment in blocking_missing_inputs(st, sid):
                md = ment.get("data") or {}
                emit(
                    "FR-28.missing_input_blocks_verified",
                    f"[FR-28.missing_input_blocks_verified] open missing_input '{mid}' (target={md.get('target_id')}, cited by {md.get('citing_doc')} p.{md.get('citing_page')}) blocks transitioning '{sid}' to '{ev.get('status')}'",
                )

    if t == "baseline.created":
        for mid, ment in blocking_missing_inputs_for_baseline(st, p):
            md = ment.get("data") or {}
            emit(
                "FR-28.missing_input_blocks_baseline",
                f"[FR-28.missing_input_blocks_baseline] open missing_input '{mid}' (target={md.get('target_id')}, cited by {md.get('citing_doc')} p.{md.get('citing_page')}) blocks baseline '{sid}'",
            )


def apply_reference_recorded_event(st, ev):
    """Apply a reference.recorded event to state in-place."""
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    st.setdefault("references", []).append({
        "event_id": ev["event_id"],
        "from_doc": p.get("from_doc") or ev.get("subject"),
        "page": p.get("page"),
        "to_id": p.get("to_id"),
        "context": p.get("context", ""),
        "affects": list(p.get("affects") or []),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "timestamp": ev.get("timestamp"),
    })
