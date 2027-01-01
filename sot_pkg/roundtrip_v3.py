"""v3 Phase 4: Temporary brownfield import_debt lifecycle and structured roundtrip diff scorer (§3.5)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy
import hashlib
import json
import os
import re
import shutil
import subprocess

from .core import SotError
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .v3_registry import is_v3_store

DEBT_STATUSES = ("open", "modeled", "excluded_non_engineering")
DEBT_RESOLVED_STATUSES = ("modeled", "excluded_non_engineering")


def open_import_debt(st):
    """Return list of open import_debt summaries in the store."""
    out = []
    for eid, ent in sorted(((st or {}).get("entities") or {}).items()):
        if ent.get("kind") != "import_debt":
            continue
        d = ent.get("data") or {}
        if d.get("status", "open") == "open":
            out.append({
                "id": eid,
                "reason": d.get("reason"),
                "target_schema_item": d.get("target_schema_item"),
                "affected_entities": list(d.get("affected_entities") or []),
                "source_passage": d.get("source_passage"),
            })
    return out


def excluded_import_debt(st):
    """Return list of import_debt items reconciled as excluded_non_engineering."""
    out = []
    for eid, ent in sorted(((st or {}).get("entities") or {}).items()):
        if ent.get("kind") != "import_debt":
            continue
        d = ent.get("data") or {}
        if d.get("status") == "excluded_non_engineering":
            out.append({
                "id": eid,
                "reason": d.get("resolution_note") or d.get("reason"),
                "target_schema_item": d.get("target_schema_item"),
                "source_passage": d.get("source_passage"),
            })
    return out


def check_import_debt_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for import_debt.opened and import_debt.reconciled."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = _lazy_copy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        p = ev.get("payload") or {}
        sid = ev.get("subject")

        if t == "import_debt.opened":
            if sid in sim_ents:
                raise SotError(f"[INV-09.duplicate_import_debt] import_debt '{sid}' already exists")
            sp = p.get("source_passage")
            if not isinstance(sp, dict) or not sp.get("doc_id") or not sp.get("span_text"):
                raise SotError(
                    f"[INV-09.invalid_import_debt] import_debt.opened '{sid}' requires source_passage with doc_id and span_text"
                )
            if not str(p.get("reason") or "").strip():
                raise SotError(f"[INV-09.invalid_import_debt] import_debt.opened '{sid}' requires non-empty reason")
            for ae in (p.get("affected_entities") or []):
                if ae not in sim_ents:
                    raise SotError(
                        f"[INV-09.unknown_affected_entity] import_debt '{sid}' references unknown entity '{ae}'"
                    )
            sim_ents[sid] = make_initial_entity(
                sid, "import_debt", p.get("title") or sid, ev.get("status", "Preliminary"),
                {
                    "status": "open",
                    "source_passage": copy.deepcopy(sp),
                    "reason": p["reason"],
                    "target_schema_item": p.get("target_schema_item"),
                    "affected_entities": list(p.get("affected_entities") or []),
                },
                ev,
            )

        elif t == "import_debt.reconciled":
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "import_debt":
                raise SotError(f"[INV-09.unknown_import_debt] unknown import_debt '{sid}'")
            if (ent.get("data") or {}).get("status") != "open":
                raise SotError(
                    f"[INV-09.import_debt_already_reconciled] import_debt '{sid}' is already '{(ent.get('data') or {}).get('status')}'"
                )
            new_status = str(p.get("status") or "").strip()
            if new_status not in DEBT_RESOLVED_STATUSES:
                raise SotError(
                    f"[INV-09.invalid_debt_status] import_debt.reconciled status must be one of {DEBT_RESOLVED_STATUSES}, got '{new_status}'"
                )
            if not str(p.get("resolution_note") or "").strip():
                raise SotError(f"[INV-09.invalid_debt_status] import_debt.reconciled '{sid}' requires resolution_note")
            ent["data"]["status"] = new_status


def apply_import_debt_event(st, ev):
    """Fold import_debt.opened / reconciled into state and update provisional pointers on affected entities."""
    t = ev.get("type")
    p = ev.get("payload") or {}
    sid = ev.get("subject")
    ents = st.setdefault("entities", {})

    if t == "import_debt.opened":
        sp = copy.deepcopy(p["source_passage"])
        if not sp.get("quote_sha256") and sp.get("span_text"):
            sp["quote_sha256"] = hashlib.sha256(str(sp["span_text"]).encode("utf-8")).hexdigest()
        affected = list(p.get("affected_entities") or [])
        data = {
            "status": "open",
            "source_passage": sp,
            "reason": p["reason"],
            "target_schema_item": p.get("target_schema_item"),
            "affected_entities": affected,
            "opened_event": ev.get("event_id"),
            "opened_by": ev.get("actor"),
        }
        ents[sid] = make_initial_entity(sid, "import_debt", p.get("title") or sid, ev.get("status", "Preliminary"), data, ev)
        for ae in affected:
            if ae in ents:
                ad = ents[ae].setdefault("data", {})
                ad["provisional"] = True
                roots = ad.setdefault("import_debt_roots", [])
                if sid not in roots:
                    roots.append(sid)
                bump_entity_version(ents[ae], ev)
        return True

    if t == "import_debt.reconciled":
        ent = ents[sid]
        d = ent.setdefault("data", {})
        d["status"] = p["status"]
        d["resolution_note"] = p["resolution_note"]
        if p.get("modeled_in") is not None:
            d["modeled_in"] = list(p["modeled_in"])
        d["reconciled_event"] = ev.get("event_id")
        d["reconciled_by"] = ev.get("actor")
        bump_entity_version(ent, ev)
        for ae in (d.get("affected_entities") or []):
            if ae in ents:
                ad = ents[ae].setdefault("data", {})
                roots = [r for r in (ad.get("import_debt_roots") or []) if r != sid]
                if roots:
                    ad["import_debt_roots"] = roots
                else:
                    ad.pop("import_debt_roots", None)
                    if not (ad.get("provisional_roots") or []):
                        ad["provisional"] = False
                bump_entity_version(ents[ae], ev)
        return True

    return False


def _read_document_text(path):
    """Read plain text from a file, extracting PDF text via pdftotext when input is a PDF."""
    if not os.path.exists(path):
        raise SotError(f"roundtrip diff: file not found: {path}")
    with open(path, "rb") as f:
        head = f.read(8)
    is_pdf = path.lower().endswith(".pdf") or head.startswith(b"%PDF-")
    if is_pdf:
        exe = shutil.which("pdftotext")
        if not exe:
            raise SotError(
                "roundtrip diff: PDF input requires 'pdftotext' (poppler-utils), which is not installed on PATH"
            )
        proc = subprocess.run([exe, "-layout", path, "-"], capture_output=True, text=True)
        if proc.returncode != 0:
            raise SotError(f"roundtrip diff: pdftotext failed on '{path}': {proc.stderr.strip()}")
        return proc.stdout
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _flatten_json(obj, prefix=""):
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict) and not ("value" in v and "unit" in v):
                out.update(_flatten_json(v, key))
            else:
                out[key] = v
    else:
        out[prefix or "value"] = obj
    return out


def _norm_prose(s):
    return re.sub(r"\s+", " ", str(s or "").strip()).lower()


def _is_kv_line(s):
    if s.startswith("|") and s.endswith("|"):
        return True
    m = re.match(r"^(?:[-*]\s+)?(?:\*\*)?([A-Za-z0-9_.\-/ ]{1,48})(?:\*\*)?\s*:\s*(.+)$", s)
    if m:
        k = m.group(1).strip()
        if k and len(k.split()) <= 4 and not k.lower().startswith(("note ", "clause ", "section ")):
            return True
    return False


def _join_wrapped_prose(lines):
    """Join wrapped PDF prose lines into whole sentences/clauses without merging distinct bullets or KV rows."""
    joined = []
    buf = ""
    for item in lines:
        if item is None:
            if buf:
                joined.append(buf)
                buf = ""
            continue
        starts_new = bool(re.match(r"^(?:[-*•]|\d+[.)]|note\b|clause\b|section\b)", item, re.IGNORECASE))
        if not buf:
            buf = item
        elif starts_new or re.search(r"[.!?;:]\s*$", buf):
            joined.append(buf)
            buf = item
        else:
            buf = buf.rstrip() + " " + item.lstrip()
    if buf:
        joined.append(buf)
    return joined


def _extract_document_items(path):
    """Extract structured key-value fields, whole joined prose clauses, and deduped per-page title-block lines.
    Unparsed prose is never silently dropped."""
    text = _read_document_text(path)
    stripped = text.strip()
    if path.lower().endswith(".json") or (stripped.startswith("{") and stripped.endswith("}")):
        try:
            doc = json.loads(stripped)
            if isinstance(doc, dict):
                return _flatten_json(doc), [], []
        except json.JSONDecodeError:
            pass

    # Detect repeated per-page title-block / header / footer lines across multi-page PDFs (split on \f)
    pages = [p for p in text.split("\f") if p.strip()]
    title_block_norms = set()
    title_block_lines = []
    if len(pages) >= 2:
        page_line_sets = []
        for pg in pages:
            pnorms = set()
            for rl in pg.splitlines():
                s = rl.strip()
                if s and not re.match(r"^page\s+\d+(\s+of\s+\d+)?$", s, re.IGNORECASE):
                    pnorms.add(_norm_prose(s))
            page_line_sets.append(pnorms)
        counts = {}
        for pset in page_line_sets:
            for nl in pset:
                counts[nl] = counts.get(nl, 0) + 1
        title_block_norms = {nl for nl, c in counts.items() if c >= 2}

    fields = {}
    raw_prose = []
    seen_tb = set()
    for pg in (pages if pages else [text]):
        for raw_line in pg.splitlines():
            s = raw_line.strip()
            if not s:
                raw_prose.append(None)  # paragraph break
                continue
            if s.startswith("#") or set(s) <= {"-", "|", ":", " ", "="}:
                raw_prose.append(None)
                continue
            if re.match(r"^page\s+\d+(\s+of\s+\d+)?$", s, re.IGNORECASE):
                continue
            ns = _norm_prose(s)
            if ns in title_block_norms:
                if ns not in seen_tb:
                    seen_tb.add(ns)
                    title_block_lines.append(s)
                raw_prose.append(None)
                continue
            # Markdown table row: | Key | Value |
            if s.startswith("|") and s.endswith("|"):
                raw_prose.append(None)
                cells = [c.strip() for c in s.strip("|").split("|")]
                if len(cells) >= 2 and cells[0] and cells[0].lower() not in ("field", "parameter", "key", "attribute"):
                    fields[cells[0]] = cells[1]
                continue
            m = re.match(r"^(?:[-*]\s+)?(?:\*\*)?([A-Za-z0-9_.\-/ ]{1,48})(?:\*\*)?\s*:\s*(.+)$", s)
            if m:
                k = m.group(1).strip()
                v = m.group(2).strip()
                if k and len(k.split()) <= 4 and not k.lower().startswith(("note ", "clause ", "section ")):
                    raw_prose.append(None)
                    fields[k] = v
                    continue
            raw_prose.append(s)
        raw_prose.append(None)
    return fields, _join_wrapped_prose(raw_prose), title_block_lines


def _norm_compare(val):
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return f"{float(val):.6g}"
    if isinstance(val, dict):
        return json.dumps(val, sort_keys=True, ensure_ascii=False)
    s = re.sub(r"\s+", " ", str(val).strip())
    try:
        return f"{float(s):.6g}"
    except ValueError:
        return s


def _match_debt_record(field_key, src_val, records):
    """Return matching import_debt record dict if field_key/src_val is covered by that debt item."""
    fk_l = _norm_prose(field_key)
    sv_l = _norm_prose(src_val)
    for d in (records or []):
        tsi = _norm_prose(d.get("target_schema_item"))
        sp = d.get("source_passage") or {}
        sp_field = _norm_prose(sp.get("field"))
        span = _norm_prose(sp.get("span_text"))
        if tsi and fk_l and not fk_l.startswith("clause.") and (tsi == fk_l or tsi.endswith("." + fk_l) or fk_l.endswith("." + tsi)):
            return d
        if sp_field and fk_l and sp_field == fk_l:
            return d
        if span and sv_l and (sv_l in span or span in sv_l):
            return d
        if span and fk_l and not fk_l.startswith("clause.") and fk_l in span:
            return d
    return None


def roundtrip_diff(source_path, regenerated_path, st=None):
    """Compare source brownfield document (including PDF & prose) vs store-regenerated document.
    Reports modeled, debt-held, excluded, and lost as separate counts."""
    src_kv, src_prose, src_tb = _extract_document_items(source_path)
    reg_kv, reg_prose, _reg_tb = _extract_document_items(regenerated_path)
    open_debts = open_import_debt(st) if st is not None else []
    excl_debts = excluded_import_debt(st) if st is not None else []
    reg_prose_norm = [_norm_prose(p) for p in reg_prose]
    reg_full_norm = _norm_prose(" ".join(reg_prose + [f"{k}: {v}" for k, v in reg_kv.items()]))

    per_field = []
    modeled_n = 0
    debt_held_n = 0
    excluded_n = 0
    lost_n = 0
    missing_n = 0
    extra_n = 0

    for k in sorted(set(src_kv.keys()) | set(reg_kv.keys())):
        in_src = k in src_kv
        in_reg = k in reg_kv
        if in_src and in_reg and _norm_compare(src_kv[k]) == _norm_compare(reg_kv[k]):
            modeled_n += 1
            per_field.append({"field": k, "status": "lossless", "category": "modeled", "source": src_kv[k], "regenerated": reg_kv[k]})
        elif in_src:
            ex = _match_debt_record(k, src_kv[k], excl_debts)
            if ex:
                excluded_n += 1
                per_field.append({"field": k, "status": "excluded", "category": "excluded", "debt_id": ex["id"], "excluded_reason": ex["reason"], "source": src_kv[k], "regenerated": reg_kv.get(k)})
            else:
                od = _match_debt_record(k, src_kv[k], open_debts)
                if od:
                    debt_held_n += 1
                    per_field.append({"field": k, "status": "debt_held", "category": "debt_held", "debt_id": od["id"], "source": src_kv[k], "regenerated": reg_kv.get(k)})
                else:
                    lost_n += 1
                    if not in_reg:
                        missing_n += 1
                    per_field.append({"field": k, "status": "lossy", "category": "lost", "reason": "missing_in_regenerated" if not in_reg else "value_mismatch", "source": src_kv[k], "regenerated": reg_kv.get(k)})
        else:
            extra_n += 1
            per_field.append({"field": k, "status": "extra", "category": "extra", "source": None, "regenerated": reg_kv[k]})

    # Score every source prose clause so unparsed prose is never silently dropped
    for idx, clause in enumerate(src_prose, start=1):
        ckey = f"clause.{idx}"
        cnorm = _norm_prose(clause)
        if any(cnorm == rp or cnorm in rp for rp in reg_prose_norm) or (len(cnorm) >= 8 and cnorm in reg_full_norm):
            modeled_n += 1
            per_field.append({"field": ckey, "status": "lossless", "category": "modeled", "source": clause, "regenerated": clause})
            continue
        ex = _match_debt_record(ckey, clause, excl_debts)
        if ex:
            excluded_n += 1
            per_field.append({"field": ckey, "status": "excluded", "category": "excluded", "debt_id": ex["id"], "excluded_reason": ex["reason"], "source": clause, "regenerated": None})
            continue
        od = _match_debt_record(ckey, clause, open_debts)
        if od:
            debt_held_n += 1
            per_field.append({"field": ckey, "status": "debt_held", "category": "debt_held", "debt_id": od["id"], "source": clause, "regenerated": None})
            continue
        lost_n += 1
        missing_n += 1
        per_field.append({"field": ckey, "status": "lossy", "category": "lost", "reason": "unaccounted_prose_clause", "source": clause, "regenerated": None})

    total_src = len(src_kv) + len(src_prose)
    eng_total = total_src - excluded_n
    recovery_rate = round((modeled_n / eng_total), 4) if eng_total > 0 else 1.0
    return {
        "source": source_path,
        "regenerated": regenerated_path,
        "source_field_count": total_src,
        "modeled_count": modeled_n,
        "debt_held_count": debt_held_n,
        "excluded_count": excluded_n,
        "lost_count": lost_n,
        "lossless_count": modeled_n,
        "lossy_count": lost_n,
        "missing_count": missing_n,
        "extra_count": extra_n,
        "recovery_rate": recovery_rate,
        "held_or_modeled_rate": round(((modeled_n + debt_held_n) / eng_total), 4) if eng_total > 0 else 1.0,
        "all_lossless": (lost_n == 0 and debt_held_n == 0),
        "title_block_count": len(src_tb),
        "title_block": src_tb,
        "fields": per_field,
    }
