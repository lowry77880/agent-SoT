"""Governed source index: drill into cited source pages (PDFs via pdftotext or text) with read logging."""
import json
import os
import re
import shutil
import subprocess

from . import core
from .aliases import resolve_entity_alias
from .core import SotError, cached_state, now_iso
from .gov_principals import get_principal_context

__all__ = [
    "source_read_log_path",
    "read_source_logs",
    "resolve_corpus_dir",
    "extract_entity_source_refs",
    "resolve_document_file",
    "pdf_page_count",
    "extract_page_text",
    "cmd_source",
    "register_source_subcommand",
]

_DOC_PAGE_RE = re.compile(r"^(.+?)(?:#p(?:age)?=?(\d+)|\s+p\.?\s*(\d+))$", re.IGNORECASE)


def source_read_log_path(root=None):
    r = root or core.ROOT
    return os.path.join(r, "events", "source_reads.jsonl")


def log_source_read(rec, root=None):
    path = source_read_log_path(root)
    parent = os.path.dirname(path)
    if not os.path.isdir(parent):
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    except OSError:
        pass


def read_source_logs(root=None):
    path = source_read_log_path(root)
    if not os.path.isfile(path):
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip()
            if s:
                out.append(json.loads(s))
    return out


def resolve_corpus_dir(explicit_dir=None, root=None):
    """Resolve source corpus directory from --corpus-dir, SOT_CORPUS_DIR, or manifest.json."""
    if explicit_dir:
        return os.path.abspath(explicit_dir)
    env_dir = os.environ.get("SOT_CORPUS_DIR")
    if env_dir:
        return os.path.abspath(env_dir)
    r = root or core.ROOT
    try:
        with open(os.path.join(r, "manifest.json"), encoding="utf-8") as mf:
            m = json.load(mf)
    except Exception:
        m = {}
    cfg = m.get("source_corpus_dir") or m.get("corpus_dir")
    if isinstance(cfg, str) and cfg.strip():
        if os.path.isabs(cfg):
            return cfg
        return os.path.abspath(os.path.join(r, cfg))
    return None


def _parse_doc_page_str(text):
    if not isinstance(text, str):
        return None, None
    s = text.strip()
    if not s:
        return None, None
    m = _DOC_PAGE_RE.match(s)
    if m:
        doc = m.group(1).strip()
        pg = int(m.group(2) or m.group(3))
        return doc, pg
    return s, None


def _parse_page_int(val):
    if isinstance(val, int) and not isinstance(val, bool) and val >= 1:
        return val
    if isinstance(val, str):
        m = re.search(r"(\d+)", val)
        if m:
            n = int(m.group(1))
            if n >= 1:
                return n
    return None


def extract_entity_source_refs(st, entity_id):
    """Return ordered unique list of {document, page, field?, table?} cited by entity_id."""
    ent = (st.get("entities") or {}).get(entity_id)
    if not isinstance(ent, dict):
        return []
    seen = set()
    out = []

    def add_ref(doc, page, field=None, table=None):
        if not doc or not isinstance(doc, str):
            return
        d = doc.strip()
        if not d:
            return
        key = (d.lower(), page)
        if key in seen:
            return
        seen.add(key)
        item = {"document": d, "page": page}
        if field:
            item["field"] = field
        if table:
            item["table"] = table
        out.append(item)

    fp = ent.get("field_provenance") or {}
    if isinstance(fp, dict):
        for fk, fmeta in sorted(fp.items()):
            if not isinstance(fmeta, dict):
                continue
            for src in (fmeta.get("sources") or []):
                if isinstance(src, dict):
                    doc = src.get("document") or src.get("doc")
                    pg = _parse_page_int(src.get("page"))
                    if doc and pg is None:
                        doc, pg = _parse_doc_page_str(str(doc))
                    add_ref(doc, pg, field=fk, table=src.get("table"))
                elif isinstance(src, str):
                    doc, pg = _parse_doc_page_str(src)
                    add_ref(doc, pg, field=fk)
            for comp in (fmeta.get("competing") or []):
                if isinstance(comp, dict):
                    csrc = comp.get("source")
                    if isinstance(csrc, dict):
                        doc = csrc.get("document") or csrc.get("doc")
                        pg = _parse_page_int(csrc.get("page"))
                        if doc and pg is None:
                            doc, pg = _parse_doc_page_str(str(doc))
                        add_ref(doc, pg, field=fk, table=csrc.get("table"))
                    elif isinstance(csrc, str):
                        doc, pg = _parse_doc_page_str(csrc)
                        add_ref(doc, pg, field=fk)

    prov = ent.get("provenance") or {}
    if isinstance(prov, dict):
        for evi in (prov.get("evidence") or []):
            if isinstance(evi, dict) and evi.get("kind") in ("document", "drawing", "standard", "code_citation"):
                doc, pg = _parse_doc_page_str(str(evi.get("ref") or ""))
                add_ref(doc, pg)
            elif isinstance(evi, str):
                doc, pg = _parse_doc_page_str(evi)
                add_ref(doc, pg)

    for ref_id in (ent.get("refs") or []):
        ref_ent = (st.get("entities") or {}).get(ref_id)
        if isinstance(ref_ent, dict) and ref_ent.get("kind") in ("document", "artifact"):
            add_ref(ref_id, None)

    return out


def _doc_candidate_names(doc_token, st=None):
    names = []
    raw = str(doc_token or "").strip()
    if not raw:
        return names
    ents = (st.get("entities") or {}) if isinstance(st, dict) else {}
    ent = ents.get(raw)
    if not ent and not raw.startswith("doc."):
        ent = ents.get(f"doc.{raw.lower()}")
    if isinstance(ent, dict):
        d = ent.get("data") or {}
        for k in ("filename", "source_file", "file", "pdf", "document_file", "doc_id"):
            v = d.get(k)
            if isinstance(v, str) and v.strip():
                names.append(v.strip())
        slug = ent.get("id", raw).split(".", 1)[-1]
        if slug:
            names.append(slug)
    names.append(raw)
    if "." in raw and raw.startswith("doc."):
        names.append(raw.split(".", 1)[1])
    out, seen = [], set()
    for n in names:
        k = n.lower()
        if k not in seen:
            seen.add(k)
            out.append(n)
    return out


def resolve_document_file(corpus_dir, doc_token, st=None):
    """Resolve a document token (e.g. 'P16', 'P16.pdf', 'doc.p16') to a file inside corpus_dir."""
    if not corpus_dir or not os.path.isdir(corpus_dir):
        raise SotError(
            "source corpus directory is not configured or does not exist; "
            "pass --corpus-dir <path>, set SOT_CORPUS_DIR, or set 'source_corpus_dir' in manifest.json"
        )
    real_corpus = os.path.realpath(corpus_dir)
    entries = sorted(os.listdir(real_corpus))
    lower_map = {e.lower(): e for e in entries if os.path.isfile(os.path.join(real_corpus, e))}

    cands = _doc_candidate_names(doc_token, st=st)
    for cand in cands:
        base = os.path.basename(cand)
        for trial in (base, f"{base}.pdf", f"{base}.txt", f"{base}.md"):
            hit = lower_map.get(trial.lower())
            if hit:
                full = os.path.realpath(os.path.join(real_corpus, hit))
                if full.startswith(real_corpus + os.sep) or full == real_corpus:
                    return full
        # Prefix match on stem (e.g. P16 -> P16_something.pdf)
        cl = base.lower()
        for low_name, orig_name in lower_map.items():
            stem = os.path.splitext(low_name)[0]
            if stem == cl or stem.startswith(cl + "_") or stem.startswith(cl + "-"):
                full = os.path.realpath(os.path.join(real_corpus, orig_name))
                if full.startswith(real_corpus + os.sep):
                    return full
    raise SotError(f"source document '{doc_token}' not found in corpus directory '{corpus_dir}'")


def pdf_page_count(file_path):
    """Return total page count of a PDF via pdfinfo, or None if unavailable/non-PDF."""
    if not str(file_path).lower().endswith(".pdf"):
        return None
    if not shutil.which("pdfinfo"):
        return None
    try:
        proc = subprocess.run(["pdfinfo", file_path], capture_output=True, text=True, timeout=15)
        if proc.returncode != 0:
            return None
        for line in proc.stdout.splitlines():
            if line.lower().startswith("pages:"):
                return int(line.split(":", 1)[1].strip())
    except Exception:
        return None
    return None


def extract_page_text(file_path, page=None):
    """Extract text for a given 1-based page from a PDF (via pdftotext) or text file."""
    lower = str(file_path).lower()
    if lower.endswith(".pdf"):
        if not shutil.which("pdftotext"):
            raise SotError("pdftotext is not installed on this system")
        total = pdf_page_count(file_path)
        pg = page if page is not None else 1
        if pg < 1:
            raise SotError(f"page number must be >= 1, got {pg}")
        if total is not None and pg > total:
            raise SotError(f"page {pg} exceeds document total of {total} pages for '{os.path.basename(file_path)}'")
        proc = subprocess.run(
            ["pdftotext", "-f", str(pg), "-l", str(pg), file_path, "-"],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode != 0:
            raise SotError(f"pdftotext failed on '{os.path.basename(file_path)}' page {pg}: {proc.stderr.strip()}")
        return proc.stdout, pg, total
    # Plain text / markdown fallback
    with open(file_path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    return text, page or 1, 1


def cmd_source(a):
    """CLI handler: sot.py source <entity-or-doc> [--page N] [--doc DOC] [--corpus-dir DIR] [--json]."""
    st = cached_state()
    ctx = get_principal_context()
    actor = getattr(a, "actor", None) or ctx.get("actor") or f"{getattr(a, 'role', None) or 'observer'}-cli"
    role = getattr(a, "role", None) or ctx.get("role") or "observer"
    ptype = ctx.get("principal_type") or "agent"

    raw_target = a.target
    corpus_dir = resolve_corpus_dir(explicit_dir=getattr(a, "corpus_dir", None))
    req_page = getattr(a, "page", None)
    req_doc = getattr(a, "doc", None)
    max_pages = max(1, int(getattr(a, "max_pages", 5) or 5))

    # Determine if target is an entity ID (or alias) or a direct document name
    ents = st.get("entities") or {}
    target_ent_id = None
    if raw_target in ents:
        target_ent_id = raw_target
    else:
        canon, _ = resolve_entity_alias(st, raw_target)
        if canon in ents:
            target_ent_id = canon

    reads_to_perform = []  # list of (doc_token, page_or_none)
    cited_refs = []

    if target_ent_id is not None:
        ent = ents[target_ent_id]
        if ent.get("kind") in ("document", "artifact"):
            reads_to_perform.append((target_ent_id, req_page))
        else:
            cited_refs = extract_entity_source_refs(st, target_ent_id)
            if req_doc:
                reads_to_perform.append((req_doc, req_page))
            elif req_page is not None:
                # Prefer a cited document that cites this exact page, else first cited document
                matching_doc = next((r["document"] for r in cited_refs if r.get("page") == req_page), None)
                if not matching_doc and cited_refs:
                    matching_doc = cited_refs[0]["document"]
                if not matching_doc:
                    raise SotError(f"entity '{target_ent_id}' has no cited source documents; pass --doc <document>")
                reads_to_perform.append((matching_doc, req_page))
            else:
                with_pages = [r for r in cited_refs if r.get("page") is not None]
                chosen = (with_pages or cited_refs)[:max_pages]
                if not chosen:
                    raise SotError(f"entity '{target_ent_id}' has no cited source documents in provenance or refs")
                for r in chosen:
                    reads_to_perform.append((r["document"], r.get("page")))
    else:
        doc_tok, inline_pg = _parse_doc_page_str(raw_target)
        reads_to_perform.append((req_doc or doc_tok or raw_target, req_page if req_page is not None else inline_pg))

    pages_out = []
    for doc_tok, pg in reads_to_perform:
        try:
            fpath = resolve_document_file(corpus_dir, doc_tok, st=st)
            text, actual_pg, total_pgs = extract_page_text(fpath, page=pg)
            rec = {
                "timestamp": now_iso(),
                "event": "SOURCE_PAGE_READ",
                "actor": actor,
                "role": role,
                "principal_type": ptype,
                "target": raw_target,
                "entity_id": target_ent_id,
                "document": doc_tok,
                "file": os.path.basename(fpath),
                "page": actual_pg,
                "total_pages": total_pgs,
                "bytes_returned": len(text.encode("utf-8")),
                "ok": True,
            }
            log_source_read(rec)
            pages_out.append({
                "document": doc_tok,
                "file": os.path.basename(fpath),
                "path": fpath,
                "page": actual_pg,
                "total_pages": total_pgs,
                "text": text,
            })
        except SotError as exc:
            log_source_read({
                "timestamp": now_iso(),
                "event": "SOURCE_PAGE_READ",
                "actor": actor,
                "role": role,
                "principal_type": ptype,
                "target": raw_target,
                "entity_id": target_ent_id,
                "document": doc_tok,
                "page": pg,
                "bytes_returned": 0,
                "ok": False,
                "error": str(exc),
            })
            raise

    result = {
        "op": "source_read",
        "target": raw_target,
        "entity_id": target_ent_id,
        "corpus_dir": corpus_dir,
        "cited_sources": cited_refs,
        "pages": pages_out,
    }
    if getattr(a, "json", False):
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for item in pages_out:
            tot = f"/{item['total_pages']}" if item.get("total_pages") else ""
            print(f"=== {item['file']} (page {item['page']}{tot}) ===")
            print(item["text"].rstrip())
            print()
        if cited_refs and len(cited_refs) > len(pages_out):
            print(f"(showing {len(pages_out)} of {len(cited_refs)} cited source refs; pass --doc/--page to read others)")
    return 0


def register_source_subcommand(sp):
    p = sp.add_parser(
        "source",
        help="Read cited source document page via provenance (governed index over sources)",
        description="Read a cited source document page via provenance, or register, compare, and classify controlled source documents.",
        formatter_class=__import__("argparse").RawDescriptionHelpFormatter,
        epilog="""legacy form:
  sot.py source <entity-or-document> [--page N] [--doc DOC] [--corpus-dir DIR] [--json]
      Read the pages cited by an entity, or read a document directly.

controlled source subcommands:
  sot.py source register <doc_id> --file FILE --rev REV [--title TITLE] [--evidence-id ID] [--dry-run]
      Register a controlled source document revision and index its sections and clauses.
  sot.py source diff <doc_id> --from REV --to REV [--record] [--dry-run]
      Compare two registered revisions of a source document; --record saves the diff.
  sot.py source disposition <doc_id> --rev REV --section SECTION --role ROLE --rationale TEXT
      [--disposition DISPOSITION] [--dry-run]
      Record a disposition for a section of a registered source revision.

Run 'sot.py source <register|diff|disposition> --help' for subcommand-specific options.""")
    p.add_argument("target", help="Entity ID/alias (reads cited pages) or document name (e.g. P16, P16.pdf, P16.pdf#p29)")
    p.add_argument("--page", type=int, default=None, help="1-based page number to extract")
    p.add_argument("--doc", default=None, help="Specific document name when entity cites multiple documents")
    p.add_argument("--corpus-dir", dest="corpus_dir", default=None, help="Source corpus directory (or set SOT_CORPUS_DIR / manifest source_corpus_dir)")
    p.add_argument("--max-pages", dest="max_pages", type=int, default=5, help="Max cited pages to return when --page is omitted")
    p.add_argument("--role", default="observer")
    p.add_argument("--actor", default=None)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_source)
