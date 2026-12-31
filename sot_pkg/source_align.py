"""v3 Whole-document clause alignment and similarity helpers (stdlib only)."""
import hashlib
import os
import re

from .core import SotError
from .req_quality import sha256_text
from .source_diff_units import extract_num_units, templatize_quantities
from .source_parser import _TOC_DOTS_RE, norm_ws as _norm_ws, parse_source_document

_OBLIGATION_RE = re.compile(
    r"\b(shall|must|will|required|require|limit|maximum|minimum|max|min|target|not|no|without|"
    r"spared|unattended|prohibited|design(?:ed)?\s+to)\b",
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


def tokens(text):
    words = re.findall(r"[a-z0-9]+(?:\.[a-z0-9]+)?|<qty:[a-z_:]+>|<num>", str(text or "").lower())
    return [w for w in words if w not in _STOPWORDS and len(w) > 1]


def similarity(text_a, text_b):
    ta, tb = set(tokens(text_a)), set(tokens(text_b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))


def unit_aware_similarity(text_a, text_b, unit_table=None):
    """Similarity that treats same-dimension quantity/unit substitutions as matching templates."""
    raw = similarity(text_a, text_b)
    tmpl = similarity(
        templatize_quantities(text_a, unit_table=unit_table),
        templatize_quantities(text_b, unit_table=unit_table),
    )
    return max(raw, tmpl * 0.95)


def is_table_clause(clause):
    if not isinstance(clause, dict):
        return False
    k = clause.get("kind")
    if k in ("table_row", "table_cell"):
        return True
    if k == "prose":
        return False
    return str(clause.get("section") or "").strip().lower().startswith("table ")


def is_normative_clause(clause, unit_table=None):
    sec = str(clause.get("section") or "").strip().lower()
    if sec in _BOILERPLATE_SECTIONS:
        return False
    q = str(clause.get("quote") or "")
    if _TOC_DOTS_RE.search(q) or len(q) < 10:
        return False
    has_obl = bool(_OBLIGATION_RE.search(q))
    has_qty = any(u for _, u in extract_num_units(q, unit_table=unit_table))
    return has_obl or has_qty or is_table_clause(clause)


def expand_narrow_spans(clause):
    """Return [clause] plus narrow sub-spans (sentences / semicolon clauses) for neighbor-isolated matching."""
    q = _norm_ws(clause["quote"])
    spans = [clause]
    parts = [p.strip() for p in re.split(r"(?<=[.!?;])\s+", q) if len(p.strip()) >= 8]
    if len(parts) > 1:
        for part in parts:
            spans.append({
                "clause_id": clause.get("clause_id"),
                "kind": clause.get("kind", "prose"),
                "section": clause["section"],
                "page": clause["page"],
                "line_start": clause["line_start"],
                "line_end": clause["line_end"],
                "quote": part,
                "quote_sha256": sha256_text(part),
                "_parent_sha256": clause["quote_sha256"],
            })
    return spans


def match_quote_in_rev_b(qa, sec_key, b_by_sec, clauses_b, unit_table=None):
    """Find best Rev B clause/span for Rev A quote qa. Returns (matched_cb, score, moved_section_bool)."""
    na = _norm_ws(qa)
    same_sec = b_by_sec.get(sec_key) or []

    for cb in same_sec:
        nb = _norm_ws(cb["quote"])
        if nb == na:
            return cb, 1.0, False
        if len(na) >= 12 and na in nb:
            return {**cb, "quote": na, "quote_sha256": sha256_text(na), "_parent_sha256": cb["quote_sha256"]}, 1.0, False

    for cb in clauses_b:
        if _norm_ws(cb["section"]).lower() == sec_key:
            continue
        nb = _norm_ws(cb["quote"])
        if nb == na:
            return cb, 1.0, True
        if len(na) >= 12 and na in nb:
            return {**cb, "quote": na, "quote_sha256": sha256_text(na), "_parent_sha256": cb["quote_sha256"]}, 1.0, True

    best_cb = None
    best_score = -1.0
    for cb in same_sec:
        for sp in expand_narrow_spans(cb):
            sc = unit_aware_similarity(na, sp["quote"], unit_table=unit_table)
            if sc > best_score:
                best_score, best_cb = sc, sp

    moved = False
    if best_score < 0.50:
        for cb in clauses_b:
            if _norm_ws(cb["section"]).lower() == sec_key:
                continue
            for sp in expand_narrow_spans(cb):
                sc = unit_aware_similarity(na, sp["quote"], unit_table=unit_table)
                if sc > best_score:
                    best_score, best_cb = sc, sp
                    moved = True
    return best_cb, best_score, moved


def make_clause_pointer(doc_id, rev, cb):
    cp = {
        "doc_id": doc_id,
        "revision": str(rev),
        "section": cb["section"],
        "page": cb["page"],
        "line_start": cb["line_start"],
        "line_end": cb["line_end"],
        "quote": cb["quote"],
        "quote_sha256": cb["quote_sha256"],
    }
    if cb.get("clause_id"):
        cp["clause_id"] = cb["clause_id"]
    return cp


def load_rev_clauses(rev_rec):
    """Return stored clause registry for a registered revision, falling back to live parse for legacy stores."""
    stored = rev_rec.get("clauses")
    if isinstance(stored, list) and stored:
        return stored
    src_path = rev_rec.get("source_path")
    if not src_path or not os.path.isfile(src_path):
        raise SotError(f"controlled source file unavailable and no clause registry stored: {src_path}")
    return parse_source_document(src_path)["clauses"]


def make_change_id(doc_id, rev_a, rev_b, alignment, ca, cb):
    raw = "|".join([
        str(doc_id), str(rev_a), str(rev_b), str(alignment),
        str((ca or {}).get("clause_id") or ""), str((ca or {}).get("quote_sha256") or ""),
        str((cb or {}).get("clause_id") or ""), str((cb or {}).get("quote_sha256") or ""),
    ])
    return "chg." + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _alignment_pair_score(ca, cb, unit_table=None):
    same_sec = _norm_ws(ca.get("section") or "").lower() == _norm_ws(cb.get("section") or "").lower()
    base = unit_aware_similarity(ca["quote"], cb["quote"], unit_table=unit_table)
    if is_table_clause(ca) and is_table_clause(cb):
        cells_a = ca.get("cells") or []
        cells_b = cb.get("cells") or []
        if cells_a and cells_b:
            label_sim = similarity(cells_a[0], cells_b[0])
            if cells_a[0].lower() == cells_b[0].lower():
                base = max(base, 0.70)
            else:
                base = max(base, label_sim * 0.65)
    bonus = 0.12 if same_sec else 0.0
    return base, base + bonus


def align_source_clauses(clauses_a, clauses_b, unit_table=None):
    """Align ALL clauses between Rev A and Rev B into exact, moved, modified, deleted, added."""
    matched_a = set()
    matched_b = set()
    exact = []
    moved = []
    modified = []

    b_by_sec_sha = {}
    for j, cb in enumerate(clauses_b):
        key = (_norm_ws(cb.get("section") or "").lower(), cb["quote_sha256"])
        b_by_sec_sha.setdefault(key, []).append(j)
    for i, ca in enumerate(clauses_a):
        key = (_norm_ws(ca.get("section") or "").lower(), ca["quote_sha256"])
        cands = b_by_sec_sha.get(key)
        if cands:
            j = cands.pop(0)
            matched_a.add(i)
            matched_b.add(j)
            exact.append((i, j, ca, clauses_b[j]))

    b_by_sha = {}
    for j, cb in enumerate(clauses_b):
        if j in matched_b:
            continue
        b_by_sha.setdefault(cb["quote_sha256"], []).append(j)
    for i, ca in enumerate(clauses_a):
        if i in matched_a:
            continue
        cands = b_by_sha.get(ca["quote_sha256"])
        if cands:
            j = cands.pop(0)
            matched_a.add(i)
            matched_b.add(j)
            moved.append((i, j, ca, clauses_b[j]))

    rem_a = [i for i in range(len(clauses_a)) if i not in matched_a]
    rem_b = [j for j in range(len(clauses_b)) if j not in matched_b]
    scored = []
    for i in rem_a:
        ca = clauses_a[i]
        for j in rem_b:
            cb = clauses_b[j]
            raw_sc, total_sc = _alignment_pair_score(ca, cb, unit_table=unit_table)
            same_sec = _norm_ws(ca.get("section") or "").lower() == _norm_ws(cb.get("section") or "").lower()
            thresh = 0.30 if same_sec else 0.45
            if raw_sc >= thresh:
                scored.append((total_sc, raw_sc, i, j))
    scored.sort(key=lambda x: (-x[0], -x[1], x[2], x[3]))
    for _tot, raw_sc, i, j in scored:
        if i in matched_a or j in matched_b:
            continue
        matched_a.add(i)
        matched_b.add(j)
        modified.append((i, j, clauses_a[i], clauses_b[j], raw_sc))

    deleted = [(i, clauses_a[i]) for i in range(len(clauses_a)) if i not in matched_a]
    added = [(j, clauses_b[j]) for j in range(len(clauses_b)) if j not in matched_b]
    return {"exact": exact, "moved": moved, "modified": modified, "deleted": deleted, "added": added}


def find_citing_rev_a_clause(cp, clauses_a, unit_table=None):
    """Map a requirement's clause_pointer to the index of its Rev A clause in clauses_a (or None)."""
    cid = cp.get("clause_id")
    if cid:
        for i, ca in enumerate(clauses_a):
            if ca.get("clause_id") == cid:
                return i
    sha = cp.get("quote_sha256")
    sec_key = _norm_ws(cp.get("section") or "").lower()
    if sha:
        for i, ca in enumerate(clauses_a):
            if ca.get("quote_sha256") == sha and _norm_ws(ca.get("section") or "").lower() == sec_key:
                return i
        for i, ca in enumerate(clauses_a):
            if ca.get("quote_sha256") == sha:
                return i
    qa = _norm_ws(cp.get("quote") or "")
    if not qa:
        return None
    for i, ca in enumerate(clauses_a):
        if _norm_ws(ca.get("section") or "").lower() == sec_key and qa in _norm_ws(ca["quote"]):
            return i
    for i, ca in enumerate(clauses_a):
        if qa in _norm_ws(ca["quote"]):
            return i
    best_i, best_sc = None, 0.0
    for i, ca in enumerate(clauses_a):
        sc = unit_aware_similarity(qa, ca["quote"], unit_table=unit_table)
        if _norm_ws(ca.get("section") or "").lower() == sec_key:
            sc += 0.05
        if sc > best_sc:
            best_sc, best_i = sc, i
    return best_i if best_sc >= 0.45 else None
