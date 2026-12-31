"""v3 Controlled-source parser, coverage report, and Rev A -> Rev B clause diff engine (stdlib only)."""
import hashlib
import os
import re
import subprocess

from .core import SotError
from .req_quality import sha256_text
from .source_diff_units import (
    _NUM_UNIT_RE,
    check_open_clarification_queries,
    classify_clause_change,
    extract_num_units,
    templatize_quantities,
)

_OBLIGATION_RE = re.compile(
    r"\b(shall|must|will|required|require|limit|maximum|minimum|max|min|target|not|no|without|spared|unattended|prohibited|design(?:ed)?\s+to)\b",
    re.IGNORECASE,
)
_STOPWORDS = frozenset({
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "at", "by", "from", "with",
    "as", "is", "are", "be", "been", "being", "that", "this", "these", "those", "it", "its",
    "into", "than", "also", "such", "their", "which", "may", "can", "could", "should", "would",
    "there", "here", "based", "upon", "about", "approximately", "typically", "generally", "note",
})
_BOILERPLATE_SECTIONS = frozenset({
    "cover", "disclaimer", "table of contents", "list of tables", "list of figures",
})
_TOC_DOTS_RE = re.compile(r"\.{4,}\s*[ivxlcdm\d]+\s*$", re.IGNORECASE)
_PAGE_NUM_RE = re.compile(r"^\s*(?:[ivxlcdm]+|\d+)\s*$", re.IGNORECASE)
_NUMBERED_HDR_RE = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2})*)\.?\s+([A-Z][^\n]{2,80})$")
_TABLE_HDR_RE = re.compile(r"^\s*(Table\s+\d+[.\-:]?\s+[^\n]{3,100})$", re.IGNORECASE)
_SENT_SPLIT_RE = re.compile(r"(?<=[.!?])(?<!\bin\.)(?<!\bvs\.)(?<!\bNo\.)(?<!\bFig\.)(?<!\bEq\.)(?<!\bapprox\.)(?<!\be\.g\.)(?<!\bi\.e\.)\s+(?=[A-Z0-9])")


def load_source_text(file_path):
    """Extract canonical text from a PDF (via pdftotext -layout) or plain-text file."""
    if not os.path.isfile(file_path):
        raise SotError(f"source file not found: {file_path}")
    if file_path.lower().endswith(".pdf"):
        proc = subprocess.run(
            ["pdftotext", "-layout", file_path, "-"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise SotError(f"pdftotext failed on {file_path}: {proc.stderr.strip()}")
        return proc.stdout
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def sha256_file(file_path):
    """Return ('sha256:<hex>', byte_size) for a file on disk."""
    h = hashlib.sha256()
    size = 0
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
            size += len(chunk)
    return "sha256:" + h.hexdigest(), size


def _norm_ws(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _extract_toc_titles(text):
    """Collect heading titles listed in a Table of Contents (dot-leader lines)."""
    titles = set()
    for line in text.splitlines():
        if _TOC_DOTS_RE.search(line):
            title = _TOC_DOTS_RE.sub("", line).strip()
            if title and not title.lower().startswith("table "):
                titles.add(_norm_ws(title).lower())
    return titles


def _is_heading_line(line, prev_blank, toc_titles):
    s = line.strip()
    if not s or len(s) > 90 or _TOC_DOTS_RE.search(s) or _PAGE_NUM_RE.match(s):
        return None
    m_tbl = _TABLE_HDR_RE.match(s)
    if m_tbl:
        return _norm_ws(m_tbl.group(1)).rstrip(".")
    m_num = _NUMBERED_HDR_RE.match(s)
    if m_num and not s.endswith(",") and len(s.split()) <= 12:
        return f"{m_num.group(1)} {_norm_ws(m_num.group(2))}"
    low = _norm_ws(s).lower()
    if low in toc_titles:
        return _norm_ws(s)
    if prev_blank and len(s) >= 4 and s.isupper() and any(c.isalpha() for c in s) and len(s.split()) <= 8:
        return _norm_ws(s)
    if s.startswith("#"):
        return _norm_ws(s.lstrip("#").strip())
    return None


def _emit_narrow_clauses(clauses, section, page, start_ln, end_ln, text, split_sentences=True):
    """Append one or more narrow clause dicts (splitting multi-sentence blocks when appropriate)."""
    txt = _norm_ws(text)
    if len(txt) < 6:
        return
    if split_sentences:
        sents = _SENT_SPLIT_RE.split(txt)
        if len(sents) > 1:
            for sent in sents:
                sent = sent.strip()
                if len(sent) >= 6:
                    clauses.append({
                        "section": section, "page": page,
                        "line_start": start_ln, "line_end": end_ln,
                        "quote": sent, "quote_sha256": sha256_text(sent),
                    })
            return
    clauses.append({
        "section": section, "page": page,
        "line_start": start_ln, "line_end": end_ln,
        "quote": txt, "quote_sha256": sha256_text(txt),
    })


def _split_clauses_from_lines(section, page, line_entries):
    """Split a block of (line_no, text) lines into narrow clause dicts with exact line spans and sha256."""
    clauses = []
    is_table = section.lower().startswith("table ")
    if is_table:
        buf_lines = []
        start_ln = None
        end_ln = None

        def _flush():
            nonlocal buf_lines, start_ln, end_ln
            if buf_lines:
                _emit_narrow_clauses(clauses, section, page, start_ln, end_ln, " ".join(buf_lines), split_sentences=True)
            buf_lines, start_ln, end_ln = [], None, None

        for ln, raw in line_entries:
            s = raw.strip()
            if not s or _PAGE_NUM_RE.match(s):
                _flush()
                continue
            prev_has_qty = bool(buf_lines and _NUM_UNIT_RE.search(buf_lines[-1]))
            cur_has_qty = bool(_NUM_UNIT_RE.search(s))
            is_footnote = bool(re.match(r"^\d+\s+", s))
            # Flush on new numbered footnote, consecutive numeric rows, or new label row after a value row
            is_new_label_after_val = (
                prev_has_qty
                and not cur_has_qty
                and len(s) <= 45
                and s[0].isupper()
                and not s.endswith(",")
            )
            if buf_lines and (is_footnote or (prev_has_qty and cur_has_qty) or is_new_label_after_val):
                _flush()
            if start_ln is None:
                start_ln = ln
            buf_lines.append(s)
            end_ln = ln
        _flush()
        return clauses

    # Prose section: split paragraphs into sentences preserving page/line range
    paras = []
    cur = []
    for ln, raw in line_entries:
        s = raw.strip()
        if not s or _PAGE_NUM_RE.match(s) or _TOC_DOTS_RE.search(s):
            if cur:
                paras.append(cur)
                cur = []
            continue
        cur.append((ln, s))
    if cur:
        paras.append(cur)

    for para in paras:
        start_ln = para[0][0]
        end_ln = para[-1][0]
        joined = _norm_ws(" ".join(s for _, s in para))
        sents = _SENT_SPLIT_RE.split(joined)
        for sent in sents:
            sent = sent.strip()
            if len(sent) < 10:
                continue
            clauses.append({
                "section": section, "page": page,
                "line_start": start_ln, "line_end": end_ln,
                "quote": sent, "quote_sha256": sha256_text(sent),
            })
    return clauses


def parse_source_document(file_path):
    """Parse a PDF or text design basis into pages, sections, and clause pointers."""
    text = load_source_text(file_path)
    toc_titles = _extract_toc_titles(text)
    raw_pages = text.split("\f")
    if raw_pages and not raw_pages[-1].strip():
        raw_pages = raw_pages[:-1]

    sections_order = []
    sections_map = {}
    cur_sec = "Cover"
    cur_block = []

    def _flush_block():
        nonlocal cur_block
        if not cur_block:
            return
        if cur_sec not in sections_map:
            sections_order.append(cur_sec)
            sections_map[cur_sec] = {"name": cur_sec, "page_start": cur_block[0][0], "page_end": cur_block[-1][0], "clauses": []}
        else:
            sections_map[cur_sec]["page_end"] = max(sections_map[cur_sec]["page_end"], cur_block[-1][0])
        by_pg = {}
        for pg, ln, raw in cur_block:
            by_pg.setdefault(pg, []).append((ln, raw))
        for pg, lines in sorted(by_pg.items()):
            sections_map[cur_sec]["clauses"].extend(_split_clauses_from_lines(cur_sec, pg, lines))
        cur_block = []

    for p_idx, page_text in enumerate(raw_pages, 1):
        lines = page_text.splitlines()
        prev_blank = True
        for l_idx, raw in enumerate(lines, 1):
            hdr = _is_heading_line(raw, prev_blank, toc_titles)
            if hdr:
                _flush_block()
                cur_sec = hdr
                if cur_sec not in sections_map:
                    sections_order.append(cur_sec)
                    sections_map[cur_sec] = {"name": cur_sec, "page_start": p_idx, "page_end": p_idx, "clauses": []}
                prev_blank = False
                continue
            cur_block.append((p_idx, l_idx, raw))
            prev_blank = not bool(raw.strip())
    _flush_block()

    sections = [sections_map[name] for name in sections_order]
    all_clauses = [c for sec in sections for c in sec["clauses"]]
    return {
        "file_path": file_path,
        "page_count": len(raw_pages),
        "sections": sections,
        "clauses": all_clauses,
    }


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


def _tokens(text):
    words = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)?|<qty:[a-z_]+>|<num>", str(text or "").lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 1]


def _similarity(text_a, text_b):
    ta, tb = set(_tokens(text_a)), set(_tokens(text_b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))


def _unit_aware_similarity(text_a, text_b):
    """Similarity that treats same-dimension quantity/unit substitutions as matching templates."""
    raw = _similarity(text_a, text_b)
    tmpl = _similarity(templatize_quantities(text_a), templatize_quantities(text_b))
    return max(raw, tmpl * 0.95)


def _expand_narrow_spans(clause):
    """Return [clause] plus narrow sub-spans (sentences / semicolon clauses) for neighbor-isolated matching."""
    q = _norm_ws(clause["quote"])
    spans = [clause]
    parts = [p.strip() for p in re.split(r"(?<=[.!?;])\s+", q) if len(p.strip()) >= 8]
    if len(parts) > 1:
        for part in parts:
            spans.append({
                "section": clause["section"],
                "page": clause["page"],
                "line_start": clause["line_start"],
                "line_end": clause["line_end"],
                "quote": part,
                "quote_sha256": sha256_text(part),
                "_parent_sha256": clause["quote_sha256"],
            })
    return spans


def _match_quote_in_rev_b(qa, sec_key, b_by_sec, clauses_b):
    """Find best Rev B clause/span for Rev A quote qa. Returns (matched_cb, score, moved_section_bool)."""
    na = _norm_ws(qa)
    same_sec = b_by_sec.get(sec_key) or []

    # 1. Exact or verbatim substring match in same section (isolates narrow quotes from neighbor edits)
    for cb in same_sec:
        nb = _norm_ws(cb["quote"])
        if nb == na:
            return cb, 1.0, False
        if len(na) >= 12 and na in nb:
            return {**cb, "quote": na, "quote_sha256": sha256_text(na), "_parent_sha256": cb["quote_sha256"]}, 1.0, False

    # 2. Exact or verbatim substring match in ANY other section -> moved clause!
    for cb in clauses_b:
        if _norm_ws(cb["section"]).lower() == sec_key:
            continue
        nb = _norm_ws(cb["quote"])
        if nb == na:
            return cb, 1.0, True
        if len(na) >= 12 and na in nb:
            return {**cb, "quote": na, "quote_sha256": sha256_text(na), "_parent_sha256": cb["quote_sha256"]}, 1.0, True

    # 3. Unit-aware similarity search in same section (including narrow sub-spans)
    best_cb = None
    best_score = -1.0
    for cb in same_sec:
        for sp in _expand_narrow_spans(cb):
            sc = _unit_aware_similarity(na, sp["quote"])
            if sc > best_score:
                best_score, best_cb = sc, sp

    # 4. Global fallback across all sections (handles moved + slightly edited or renamed section)
    moved = False
    if best_score < 0.50:
        for cb in clauses_b:
            if _norm_ws(cb["section"]).lower() == sec_key:
                continue
            for sp in _expand_narrow_spans(cb):
                sc = _unit_aware_similarity(na, sp["quote"])
                if sc > best_score:
                    best_score, best_cb = sc, sp
                    moved = True
    return best_cb, best_score, moved


def _make_clause_pointer(doc_id, rev, cb):
    return {
        "doc_id": doc_id,
        "revision": str(rev),
        "section": cb["section"],
        "page": cb["page"],
        "line_start": cb["line_start"],
        "line_end": cb["line_end"],
        "quote": cb["quote"],
        "quote_sha256": cb["quote_sha256"],
    }


def _is_normative_clause(clause):
    sec = str(clause.get("section") or "").strip().lower()
    if sec in _BOILERPLATE_SECTIONS:
        return False
    q = str(clause.get("quote") or "")
    if _TOC_DOTS_RE.search(q) or len(q) < 15:
        return False
    has_obl = bool(_OBLIGATION_RE.search(q))
    has_qty = any(u for _, u in extract_num_units(q))
    return has_obl or has_qty or sec.startswith("table ")


def _doc_is_contract_frozen(st, doc_id, rev_a):
    for bl in (st.get("baselines") or {}).values():
        if bl.get("freeze_kind") in ("contract_freeze", "requirements_baseline"):
            for src in (bl.get("bound_sources") or []):
                if isinstance(src, dict) and src.get("doc_id") == doc_id and str(src.get("revision")) == str(rev_a):
                    return True
    return False



def diff_source_revisions(st, doc_id, rev_a, rev_b):
    """Compare Rev A to Rev B at clause level, flagging changed/new/deleted/moved clauses, queries, and selective suspect proofs."""
    ents = st.get("entities") or {}
    doc = ents.get(doc_id)
    if not doc or doc.get("kind") != "document":
        raise SotError(f"unknown controlled source document '{doc_id}'")
    revs = (doc.get("data") or {}).get("revisions") or {}
    ra = revs.get(str(rev_a))
    rb = revs.get(str(rev_b))
    if not isinstance(ra, dict) or not ra.get("source_path"):
        raise SotError(f"document '{doc_id}' missing registered revision '{rev_a}'")
    if not isinstance(rb, dict) or not rb.get("source_path"):
        raise SotError(f"document '{doc_id}' missing registered revision '{rev_b}'")

    parsed_a = parse_source_document(ra["source_path"])
    parsed_b = parse_source_document(rb["source_path"])
    clauses_a = parsed_a["clauses"]
    clauses_b = parsed_b["clauses"]
    contract_frozen = _doc_is_contract_frozen(st, doc_id, rev_a)

    b_by_sec = {}
    for cb in clauses_b:
        b_by_sec.setdefault(_norm_ws(cb["section"]).lower(), []).append(cb)

    changed_reqs = []
    cosmetic_edits = []
    moved_clauses = []
    deleted_clauses = []
    unchanged_reqs = []
    matched_b_hashes = set()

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
        sec_key = _norm_ws(cp.get("section") or "").lower()

        best_cb, best_score, moved = _match_quote_in_rev_b(qa, sec_key, b_by_sec, clauses_b)

        if best_cb is None or best_score < 0.30:
            deleted_clauses.append({
                "req_id": rid,
                "section": cp.get("section"),
                "rev_a_quote": qa,
                "action": "propose_requirement_deleted",
                "potential_change_order": contract_frozen,
            })
            continue

        matched_b_hashes.add(best_cb["quote_sha256"])
        if best_cb.get("_parent_sha256"):
            matched_b_hashes.add(best_cb["_parent_sha256"])

        cls, detail = classify_clause_change(qa, best_cb["quote"], _similarity)
        if moved and cls in ("unchanged", "cosmetic_edit"):
            moved_clauses.append({
                "req_id": rid,
                "classification": "moved",
                "substantive": False,
                "from_section": cp.get("section"),
                "to_section": best_cb["section"],
                "from_page": cp.get("page"),
                "to_page": best_cb["page"],
                "line_start": best_cb["line_start"],
                "line_end": best_cb["line_end"],
                "quote": best_cb["quote"],
                "quote_sha256": best_cb["quote_sha256"],
                "updated_clause_pointer": _make_clause_pointer(doc_id, rev_b, best_cb),
            })
        elif cls == "unchanged":
            unchanged_reqs.append(rid)
        elif cls == "cosmetic_edit":
            cosmetic_edits.append({
                "req_id": rid,
                "section": best_cb["section"],
                "rev_a_quote": qa,
                "rev_b_quote": best_cb["quote"],
                **detail,
            })
        else:
            changed_reqs.append({
                "req_id": rid,
                "flag": "source_changed",
                "section": best_cb["section"],
                "page": best_cb["page"],
                "line_start": best_cb["line_start"],
                "line_end": best_cb["line_end"],
                "rev_a_quote": qa,
                "rev_b_quote": best_cb["quote"],
                "rev_b_quote_sha256": best_cb["quote_sha256"],
                "potential_change_order": bool(contract_frozen and detail.get("scope_or_threshold_changed")),
                **detail,
            })

    # Detect newly added normative clauses in Rev B (uncovered_clause)
    uncovered_clauses = []
    for cb in clauses_b:
        if cb["quote_sha256"] in matched_b_hashes:
            continue
        if not _is_normative_clause(cb):
            continue
        best_a = max((_unit_aware_similarity(cb["quote"], ca["quote"]) for ca in clauses_a), default=0.0)
        if best_a < 0.45:
            uncovered_clauses.append({
                "flag": "uncovered_clause",
                "section": cb["section"],
                "page": cb["page"],
                "line_start": cb["line_start"],
                "line_end": cb["line_end"],
                "quote": cb["quote"],
                "quote_sha256": cb["quote_sha256"],
                "potential_change_order": contract_frozen,
            })

    # Check open clarification queries against Rev B (Defect 1)
    cq_updates = check_open_clarification_queries(
        ents, doc_id, rev_a, rev_b, b_by_sec, clauses_b, changed_reqs,
        _match_quote_in_rev_b, _similarity, _unit_aware_similarity, _make_clause_pointer, _norm_ws,
    )
    proposed_closures = [u for u in cq_updates if u.get("action") == "propose_close_clarification_query"]

    # Selective proof suspect propagation: only substantive changes & deletions (never rewords/moves)
    affected_req_ids = {c["req_id"] for c in changed_reqs} | {d["req_id"] for d in deleted_clauses}
    suspect_proofs = []
    untouched_proofs = []
    for rid, ent in sorted(ents.items()):
        if ent.get("kind") != "requirement":
            continue
        for pid, vv in sorted((ent.get("vv_results") or {}).items()):
            entry = {
                "proof_event_id": vv.get("event_id"),
                "subject": rid,
                "requirement": rid,
                "plan_id": pid,
                "result": vv.get("result"),
            }
            if rid in affected_req_ids:
                suspect_proofs.append(entry)
            else:
                untouched_proofs.append(entry)

    pcos = [
        {"kind": "changed_clause", "req_id": c["req_id"], "section": c["section"], "reason": c.get("reason")}
        for c in changed_reqs if c.get("potential_change_order")
    ] + [
        {"kind": "deleted_clause", "req_id": d["req_id"], "section": d["section"]}
        for d in deleted_clauses if d.get("potential_change_order")
    ] + [
        {"kind": "new_clause", "section": u["section"], "quote": u["quote"]}
        for u in uncovered_clauses if u.get("potential_change_order")
    ]

    return {
        "doc_id": doc_id,
        "from_rev": str(rev_a),
        "to_rev": str(rev_b),
        "contract_frozen": contract_frozen,
        "changed_requirements": changed_reqs,
        "deleted_clauses": deleted_clauses,
        "uncovered_clauses": uncovered_clauses,
        "moved_clauses": moved_clauses,
        "cosmetic_edits": cosmetic_edits,
        "unchanged_requirements": unchanged_reqs,
        "clarification_query_updates": cq_updates,
        "proposed_query_closures": proposed_closures,
        "potential_change_orders": pcos,
        "suspect_proofs": suspect_proofs,
        "untouched_proofs": untouched_proofs,
        "summary": {
            "changed": len(changed_reqs),
            "deleted": len(deleted_clauses),
            "uncovered": len(uncovered_clauses),
            "moved": len(moved_clauses),
            "cosmetic": len(cosmetic_edits),
            "unchanged": len(unchanged_reqs),
            "clarification_query_updates": len(cq_updates),
            "proposed_query_closures": len(proposed_closures),
            "potential_change_orders": len(pcos),
            "suspect_proofs": len(suspect_proofs),
            "untouched_proofs": len(untouched_proofs),
        },
    }
