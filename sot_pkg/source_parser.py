"""v3 Whole-source document parser and clause registry builder (stdlib only).

Segments the ENTIRE controlled source document (prose sentences/paragraphs AND table rows/cells,
with section, page, and line pointers) into deterministic clause records with content hashes,
stored once per (doc_id, revision) on registration (fact-once).
"""
import hashlib
import os
import re
import subprocess

from .core import SotError
from .req_quality import sha256_text
from .source_diff_units import _NUM_UNIT_RE

_TOC_DOTS_RE = re.compile(r"\.{4,}\s*[ivxlcdm\d]+\s*$", re.IGNORECASE)
_PAGE_NUM_RE = re.compile(r"^\s*(?:[ivxlcdm]+|\d+)\s*$", re.IGNORECASE)
_NUMBERED_HDR_RE = re.compile(r"^\s*(\d{1,2}(?:\.\d{1,2})*)[.)]?\s+([(\[]?[A-Z0-9][^\n]{2,160})$")
_TABLE_HDR_RE = re.compile(r"^\s*(Table\s+\d+[.\-:]?\s+[^\n]{3,100})$", re.IGNORECASE)
_SENT_SPLIT_RE = re.compile(
    r"(?<=[.!?])(?<!\bin\.)(?<!\bvs\.)(?<!\bNo\.)(?<!\bFig\.)"
    r"(?<!\bEq\.)(?<!\bapprox\.)(?<!\be\.g\.)(?<!\bi\.e\.)\s+(?=[A-Z0-9])"
)
_PIPE_SEP_RE = re.compile(r"^[\s|+\-:=]+$")
_MULTI_SPACE_SPLIT_RE = re.compile(r"\s{2,}")
_TABLE_FOOTNOTE_RE = re.compile(r"^(?:\d{1,2}[.)]?\s+[A-Za-z]{2,}|[*†‡]+\s*[A-Za-z]|Notes?:\s+)", re.IGNORECASE)
_VALUE_START_RE = re.compile(r"^(?:[<>≤≥~±]\s*)?\d")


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


def norm_ws(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


def _extract_toc_titles(text):
    """Collect heading titles listed in a Table of Contents (dot-leader lines)."""
    titles = set()
    for line in text.splitlines():
        if _TOC_DOTS_RE.search(line):
            title = _TOC_DOTS_RE.sub("", line).strip()
            if title and not title.lower().startswith("table "):
                titles.add(norm_ws(title).lower())
    return titles


def _is_heading_line(line, prev_blank, toc_titles):
    s = line.strip()
    if not s or len(s) > 170 or _TOC_DOTS_RE.search(s) or _PAGE_NUM_RE.match(s):
        return None
    if "|" in s and s.count("|") >= 2:
        return None
    m_tbl = _TABLE_HDR_RE.match(s)
    if m_tbl and len(s) <= 90:
        return norm_ws(m_tbl.group(1)).rstrip(".")
    m_num = _NUMBERED_HDR_RE.match(s)
    if m_num and len(s) <= 90 and not s.endswith((",", ".")) and len(s.split()) <= 12:
        return f"{m_num.group(1)} {norm_ws(m_num.group(2))}"

    # Numbered headings with parenthetical limits, symbols, or longer questions.
    extended = re.match(r"^(\d{1,2}(?:\.\d{1,2})*)([.)]?)\s+(.+)$", s)
    if extended:
        number, delimiter, title = extended.groups()
        explicit = bool(delimiter) or "." in number
        starts_title = title[0].isupper() or title[0] in "([<>≤≥" or (
            title[0].isdigit() and len(title) > 1 and title[1].isupper()
        )
        symbolic = bool(re.search(r"[()\[\]{}<>≤≥=+*/%&?:±~°]", title))
        ends_heading = not s.endswith((",", ";", ".", "-")) or bool(re.search(r"[)\]]\.$", s))
        normative = bool(re.search(r"\b(?:shall|must|will)\b", title, re.IGNORECASE)) and s.endswith(".")
        if (
            explicit and starts_title and any(c.isalpha() for c in title) and len(title) >= 3
            and (symbolic or title.isupper()) and ends_heading and not normative
            and len(s.split()) <= 30 and not re.search(r"\t|\s{2,}", s)
        ):
            return f"{number} {norm_ws(title).rstrip('.')}"

    low = norm_ws(s).lower()
    if low in toc_titles and len(s) <= 90:
        return norm_ws(s)
    if prev_blank and len(s) <= 90 and len(s) >= 4 and s.isupper() and any(c.isalpha() for c in s) and len(s.split()) <= 8:
        return norm_ws(s)
    # PDF extraction often omits blank lines around uppercase headings.
    if (
        len(s) >= 3 and s.isupper() and sum(c.isalpha() for c in s) >= 3
        and (s[0].isalpha() or s[0] in "([")
        and len(s.split()) <= 16
        and not s.endswith((".", ",", ";"))
        and not re.search(r"\t|\s{2,}", s)
        and not re.match(r"^(?:PAGE\s+\d+(?:\s+OF\s+\d+)?|\d+)$", s)
    ):
        return norm_ws(s)
    if len(s) <= 90 and s.startswith("#"):
        return norm_ws(s.lstrip("#").strip())
    return None


def _extract_table_cells(raw_line):
    """Extract cell list from a pipe-delimited, tab-delimited, or multi-space tabular line."""
    s = raw_line.strip()
    if "|" in s and s.count("|") >= 2:
        if _PIPE_SEP_RE.match(s):
            return []
        parts = [norm_ws(c) for c in s.strip("|").split("|")]
        cells = [c for c in parts if c]
        return cells if len(cells) >= 2 else []
    if "\t" in raw_line:
        cells = [norm_ws(c) for c in raw_line.split("\t") if norm_ws(c)]
        return cells if len(cells) >= 2 else []
    parts = [norm_ws(c) for c in _MULTI_SPACE_SPLIT_RE.split(s) if norm_ws(c)]
    if len(parts) >= 2:
        return parts
    return []


def _is_pipe_table_line(raw_line):
    s = raw_line.strip()
    return ("|" in s and s.count("|") >= 2)


def _emit_clause(clauses, section, page, start_ln, end_ln, text, kind="prose", cells=None):
    txt = norm_ws(text)
    if len(txt) < 4:
        return
    rec = {
        "section": section,
        "page": page,
        "line_start": start_ln,
        "line_end": end_ln,
        "kind": kind,
        "quote": txt,
        "quote_sha256": sha256_text(txt),
    }
    if cells:
        rec["cells"] = list(cells)
    clauses.append(rec)


def _emit_narrow_clauses(clauses, section, page, start_ln, end_ln, text, kind="prose", cells=None, split_sentences=True):
    """Append one or more narrow clause dicts (splitting multi-sentence prose blocks)."""
    txt = norm_ws(text)
    if len(txt) < 4:
        return
    if split_sentences and kind == "prose":
        sents = _SENT_SPLIT_RE.split(txt)
        if len(sents) > 1:
            for sent in sents:
                _emit_clause(clauses, section, page, start_ln, end_ln, sent, kind="prose")
            return
    _emit_clause(clauses, section, page, start_ln, end_ln, txt, kind=kind, cells=cells)


def _split_clauses_from_lines(section, page, line_entries):
    """Split a block of (line_no, text) lines into clause dicts covering prose and table rows/cells."""
    clauses = []
    is_table_sec = section.lower().startswith("table ")
    if is_table_sec:
        buf_lines = []
        buf_raw = []
        start_ln = None
        end_ln = None
        fn_lines = []
        fn_start = None
        fn_end = None

        def _is_fn_start(raw_line, stripped):
            if len(_extract_table_cells(raw_line)) >= 2:
                return False
            if re.match(r"^(?:[*†‡]+\s*[A-Za-z]|Notes?:\s+)", stripped, re.IGNORECASE):
                return True
            return bool(re.match(r"^\d{1,2}[.)]?\s+[A-Za-z]{3,}\b", stripped)) and len(stripped.split()) >= 4

        def _is_value_line(raw_line, stripped):
            if not stripped or _is_fn_start(raw_line, stripped):
                return False
            return bool(_NUM_UNIT_RE.search(stripped) or _VALUE_START_RE.match(stripped))

        def _flush():
            nonlocal buf_lines, buf_raw, start_ln, end_ln
            if buf_lines:
                joined = " ".join(buf_lines)
                cells = []
                if len(buf_raw) == 1:
                    cells = _extract_table_cells(buf_raw[0])
                else:
                    for r in buf_raw:
                        c = _extract_table_cells(r)
                        cells.extend(c if c else [norm_ws(r)])
                if _is_pipe_table_line(buf_raw[0]):
                    joined = " | ".join(cells) if cells else joined
                _emit_narrow_clauses(
                    clauses, section, page, start_ln, end_ln, joined,
                    kind="table_row", cells=cells or None, split_sentences=False,
                )
            buf_lines, buf_raw, start_ln, end_ln = [], [], None, None

        def _flush_footnote():
            nonlocal fn_lines, fn_start, fn_end
            if fn_lines:
                _emit_narrow_clauses(
                    clauses, section, page, fn_start, fn_end, " ".join(fn_lines),
                    kind="prose", split_sentences=True,
                )
            fn_lines, fn_start, fn_end = [], None, None

        def _next_nonblank(from_idx):
            for j in range(from_idx + 1, len(line_entries)):
                ns = line_entries[j][1].strip()
                if ns and not _PAGE_NUM_RE.match(ns) and not _PIPE_SEP_RE.match(ns):
                    return j, line_entries[j][1], ns
            return None, "", ""

        for idx, (ln, raw) in enumerate(line_entries):
            s = raw.strip()
            if not s or _PAGE_NUM_RE.match(s) or _PIPE_SEP_RE.match(s):
                _flush_footnote()
                # Preserve a pure label line across a single blank line if the immediately
                # following line is its value line (common in pdftotext -layout multi-line rows).
                if not s and buf_lines and idx + 1 < len(line_entries):
                    next_raw = line_entries[idx + 1][1]
                    next_s = next_raw.strip()
                    buf_has_qty = any(_NUM_UNIT_RE.search(bl) for bl in buf_lines)
                    buf_multi = any(len(_extract_table_cells(r)) >= 2 for r in buf_raw)
                    if (
                        not buf_has_qty
                        and not buf_multi
                        and len(buf_lines) <= 2
                        and len(" ".join(buf_lines)) <= 65
                        and _is_value_line(next_raw, next_s)
                    ):
                        continue
                _flush()
                continue
            if _is_pipe_table_line(raw):
                _flush_footnote()
                _flush()
                cells = _extract_table_cells(raw)
                if cells:
                    _emit_clause(
                        clauses, section, page, ln, ln, " | ".join(cells),
                        kind="table_row", cells=cells,
                    )
                continue
            cur_cells = _extract_table_cells(raw)
            if _is_fn_start(raw, s):
                _flush()
                _flush_footnote()
                fn_start = ln
                fn_end = ln
                fn_lines = [s]
                continue
            if fn_lines:
                if len(cur_cells) >= 2:
                    _flush_footnote()
                else:
                    fn_lines.append(s)
                    fn_end = ln
                    continue
            buf_has_qty = any(_NUM_UNIT_RE.search(bl) for bl in buf_lines)
            prev_has_qty = bool(buf_lines and _NUM_UNIT_RE.search(buf_lines[-1]))
            cur_has_qty = bool(_NUM_UNIT_RE.search(s))
            prev_cells = _extract_table_cells(buf_raw[-1]) if buf_raw else []
            # If the previous line had a value and the current line looks like a short label,
            # check look-ahead: if followed by a value line it's a new row's label; if not,
            # it may be a wrapped label continuation of the previous row.
            is_new_label_after_val = False
            if (
                prev_has_qty
                and not cur_has_qty
                and len(cur_cells) < 2
                and len(s) <= 50
                and s[0].isupper()
                and not s.endswith(",")
            ):
                nj, nraw, ns = _next_nonblank(idx)
                if nj is None or _is_value_line(nraw, ns) or len(_extract_table_cells(nraw)) >= 2:
                    is_new_label_after_val = True
            # Only treat trailing punctuation as end-of-row when the buffer already has a value
            # or is long prose; short label abbreviations like "Max. Temp." pair with the next line.
            prev_ended_sent = bool(
                buf_lines
                and buf_lines[-1].rstrip().endswith((".", ";", "!", "?"))
                and (buf_has_qty or len(buf_lines[-1]) > 45)
            )
            if buf_lines and (
                prev_ended_sent
                or (prev_has_qty and cur_has_qty)
                or (len(cur_cells) >= 2 and len(prev_cells) >= 2)
                or is_new_label_after_val
            ):
                _flush()
            if start_ln is None:
                start_ln = ln
            buf_lines.append(s)
            buf_raw.append(raw)
            end_ln = ln
        _flush_footnote()
        _flush()
        return clauses

    # Prose section (which may also contain inline pipe or tab tables)
    paras = []
    cur = []

    def _flush_para():
        nonlocal cur
        if cur:
            paras.append(cur)
            cur = []

    for ln, raw in line_entries:
        s = raw.strip()
        if not s or _PAGE_NUM_RE.match(s) or _TOC_DOTS_RE.search(s):
            _flush_para()
            continue
        if _is_pipe_table_line(raw):
            _flush_para()
            if not _PIPE_SEP_RE.match(s):
                cells = _extract_table_cells(raw)
                if cells:
                    _emit_clause(
                        clauses, section, page, ln, ln, " | ".join(cells),
                        kind="table_row", cells=cells,
                    )
            continue
        if "\t" in raw:
            cells = _extract_table_cells(raw)
            if len(cells) >= 2:
                _flush_para()
                _emit_clause(
                    clauses, section, page, ln, ln, " | ".join(cells),
                    kind="table_row", cells=cells,
                )
                continue
        cur.append((ln, s))
    _flush_para()

    for para in paras:
        start_ln = para[0][0]
        end_ln = para[-1][0]
        joined = norm_ws(" ".join(s for _, s in para))
        sents = _SENT_SPLIT_RE.split(joined)
        for sent in sents:
            sent = sent.strip()
            if len(sent) < 4:
                continue
            _emit_clause(clauses, section, page, start_ln, end_ln, sent, kind="prose")
    return clauses


def parse_source_document(file_path):
    """Parse a PDF or text design basis into pages, sections, and a complete clause registry."""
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
            sections_map[cur_sec] = {
                "name": cur_sec,
                "page_start": cur_block[0][0],
                "page_end": cur_block[-1][0],
                "clauses": [],
            }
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
                    sections_map[cur_sec] = {
                        "name": cur_sec,
                        "page_start": p_idx,
                        "page_end": p_idx,
                        "clauses": [],
                    }
                prev_blank = False
                continue
            cur_block.append((p_idx, l_idx, raw))
            prev_blank = not bool(raw.strip())
    _flush_block()

    sections = [sections_map[name] for name in sections_order]
    all_clauses = []
    idx = 0
    for sec in sections:
        for c in sec["clauses"]:
            idx += 1
            c["clause_id"] = f"cl.{idx:04d}"
            all_clauses.append(c)

    return {
        "file_path": file_path,
        "page_count": len(raw_pages),
        "sections": sections,
        "clauses": all_clauses,
    }
