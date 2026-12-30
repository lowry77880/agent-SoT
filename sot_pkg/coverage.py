"""Per-page artifact extraction coverage records (FR-18, QA-05).

Tracks per-page extraction state for ingested documents/drawings inside entity
data["page_coverage"] (list of page records):
  {
    "page": 1,
    "state": "text_parsed" | "table_parsed" | "visual_parsed" | "unparsed_image_only",
    "confidence": 0.95,                # optional float in [0.0, 1.0]
    "linked_entities": ["equip.P-101"],# optional entity IDs extracted from this page
    "artifact_field": "source_pdf",    # optional field name of the $artifact ref
    "notes": "Scanned P&ID sheet"      # optional string
  }

Point reads and queries automatically inspect page_coverage (on the entity itself
and on source documents referencing the entity) to emit honest coverage_warnings[].
"""
import copy

from .core import SotError

__all__ = [
    "PAGE_COVERAGE_STATES",
    "CoverageError",
    "validate_page_coverage_record",
    "validate_page_coverage_list",
    "merge_page_coverage",
    "entity_document_total_pages",
    "summarize_page_coverage",
    "find_related_coverage_warnings",
    "store_coverage_warnings",
]

PAGE_COVERAGE_STATES = (
    "text_parsed",
    "table_parsed",
    "visual_parsed",
    "unparsed_image_only",
)


class CoverageError(SotError):
    """Raised on invalid artifact page coverage records."""


def validate_page_coverage_record(rec, path="page_coverage"):
    """Validate one page coverage dict; returns list of error strings."""
    errs = []
    if not isinstance(rec, dict):
        return [f"{path}: expected object {{page, state, ...}}"]
    pg = rec.get("page")
    if isinstance(pg, bool) or not isinstance(pg, int) or pg < 1:
        errs.append(f"{path}.page: must be a positive integer")
    state = rec.get("state")
    if state not in PAGE_COVERAGE_STATES:
        errs.append(f"{path}.state: must be one of {list(PAGE_COVERAGE_STATES)}, got {state!r}")
    if "confidence" in rec and rec["confidence"] is not None:
        c = rec["confidence"]
        if isinstance(c, bool) or not isinstance(c, (int, float)) or not (0.0 <= float(c) <= 1.0):
            errs.append(f"{path}.confidence: must be a number in [0.0, 1.0]")
    if "linked_entities" in rec and rec["linked_entities"] is not None:
        le = rec["linked_entities"]
        if not isinstance(le, list) or not all(isinstance(x, str) and x.strip() for x in le):
            errs.append(f"{path}.linked_entities: must be a list of non-empty entity ID strings")
    if "notes" in rec and rec["notes"] is not None and not isinstance(rec["notes"], str):
        errs.append(f"{path}.notes: must be a string")
    if "artifact_field" in rec and rec["artifact_field"] is not None and not isinstance(rec["artifact_field"], str):
        errs.append(f"{path}.artifact_field: must be a string")
    return errs


def validate_page_coverage_list(records, path="page_coverage"):
    """Validate a list of page coverage records."""
    if not isinstance(records, list):
        return [f"{path}: must be a list of page coverage records"]
    errs = []
    seen = set()
    for idx, rec in enumerate(records):
        errs.extend(validate_page_coverage_record(rec, path=f"{path}[{idx}]"))
        if isinstance(rec, dict) and isinstance(rec.get("page"), int):
            key = (rec.get("artifact_field") or "", rec["page"])
            if key in seen:
                errs.append(f"{path}[{idx}]: duplicate page {rec['page']} for artifact_field {key[0]!r}")
            seen.add(key)
    return errs


def merge_page_coverage(existing, updates):
    """Merge new/updated page coverage records into existing list, sorted by (artifact_field, page)."""
    by_key = {}
    for rec in (existing or []):
        if isinstance(rec, dict) and isinstance(rec.get("page"), int):
            key = (rec.get("artifact_field") or "", rec["page"])
            by_key[key] = copy.deepcopy(rec)
    for rec in (updates or []):
        errs = validate_page_coverage_record(rec)
        if errs:
            raise CoverageError("; ".join(errs))
        key = (rec.get("artifact_field") or "", rec["page"])
        by_key[key] = copy.deepcopy(rec)
    return [by_key[k] for k in sorted(by_key.keys())]


def entity_document_total_pages(entity_or_data):
    """Extract optional per-document total page count from an entity or its data dict."""
    d = entity_or_data.get("data") if isinstance(entity_or_data, dict) and isinstance(entity_or_data.get("data"), dict) else entity_or_data
    if not isinstance(d, dict):
        return None
    for k in ("total_pages", "document_total_pages", "page_count"):
        v = d.get(k)
        if isinstance(v, int) and not isinstance(v, bool) and v >= 1:
            return v
    return None


def summarize_page_coverage(records, document_total_pages=None):
    """Return aggregate coverage summary dict for a page_coverage list.

    When document_total_pages is provided, coverage_ratio = parsed_pages / total_pages
    where total_pages = max(document_total_pages, tracked_pages).
    """
    counts = {s: 0 for s in PAGE_COVERAGE_STATES}
    unparsed_pages = []
    parsed_count = 0
    for rec in (records or []):
        if not isinstance(rec, dict):
            continue
        st = rec.get("state")
        if st in counts:
            counts[st] += 1
        if st == "unparsed_image_only":
            unparsed_pages.append(rec.get("page"))
        elif st in PAGE_COVERAGE_STATES:
            parsed_count += 1
    tracked = sum(counts.values())
    doc_tot = document_total_pages if (isinstance(document_total_pages, int) and not isinstance(document_total_pages, bool) and document_total_pages >= 1) else None
    total = max(doc_tot, tracked) if doc_tot is not None else tracked
    untracked = max(0, total - tracked)
    return {
        "total_pages": total,
        "document_total_pages": doc_tot,
        "tracked_pages": tracked,
        "untracked_pages_count": untracked,
        "parsed_pages": parsed_count,
        "unparsed_pages": sorted(p for p in unparsed_pages if isinstance(p, int)),
        "counts_by_state": counts,
        "coverage_ratio": round(parsed_count / total, 4) if total else None,
        "has_unparsed": bool(unparsed_pages),
        "is_partial": bool(unparsed_pages) or untracked > 0,
    }


def _referenced_doc_ids(entity_body):
    """Collect document IDs referenced in entity field_provenance sources."""
    refs = set()
    fp = entity_body.get("field_provenance") if isinstance(entity_body, dict) else None
    if isinstance(fp, dict):
        for fv in fp.values():
            if isinstance(fv, dict):
                for src in (fv.get("sources") or []):
                    if isinstance(src, dict) and isinstance(src.get("document"), str):
                        refs.add(src["document"].strip())
                    elif isinstance(src, str) and src.strip():
                        refs.add(src.strip())
    return refs


def find_related_coverage_warnings(st, entity_id, entity_body):
    """Return coverage_warnings[] for unparsed pages on this entity or linked/source documents."""
    warnings = []
    data = entity_body.get("data") if isinstance(entity_body, dict) else {}
    own_cov = data.get("page_coverage") if isinstance(data, dict) else None
    if isinstance(own_cov, list) and own_cov:
        summ = summarize_page_coverage(own_cov, document_total_pages=entity_document_total_pages(data))
        if summ["has_unparsed"]:
            warnings.append({
                "code": "unparsed_artifact_pages",
                "entity_id": entity_id,
                "unparsed_pages": summ["unparsed_pages"],
                "total_pages": summ["total_pages"],
                "coverage_ratio": summ["coverage_ratio"],
                "message": (
                    f"{entity_id} has {len(summ['unparsed_pages'])}/{summ['total_pages']} "
                    f"unparsed_image_only page(s): {summ['unparsed_pages']}"
                ),
            })

    # Check source documents referenced by this entity's provenance or documents linking this entity
    ref_docs = _referenced_doc_ids(entity_body)
    for other_id, other_ent in sorted((st.get("entities") or {}).items()):
        if other_id == entity_id:
            continue
        odata = other_ent.get("data") if isinstance(other_ent, dict) else None
        if not isinstance(odata, dict):
            continue
        ocov = odata.get("page_coverage")
        if not isinstance(ocov, list) or not ocov:
            continue
        summ = summarize_page_coverage(ocov, document_total_pages=entity_document_total_pages(odata))
        if not summ["has_unparsed"]:
            continue
        other_slug = other_id.split(".", 1)[1] if "." in other_id else other_id
        other_title = str(other_ent.get("title") or "")
        is_linked = any(
            entity_id in (rec.get("linked_entities") or [])
            for rec in ocov if isinstance(rec, dict)
        )
        is_cited = (
            other_id in ref_docs
            or other_slug in ref_docs
            or any(r and (r == other_id or r == other_slug or r.lower() in other_title.lower()) for r in ref_docs)
        )
        if is_linked or is_cited:
            warnings.append({
                "code": "source_document_partial_coverage",
                "entity_id": entity_id,
                "source_entity_id": other_id,
                "unparsed_pages": summ["unparsed_pages"],
                "total_pages": summ["total_pages"],
                "coverage_ratio": summ["coverage_ratio"],
                "message": (
                    f"Referenced source {other_id} has {len(summ['unparsed_pages'])}/{summ['total_pages']} "
                    f"unparsed_image_only page(s): {summ['unparsed_pages']}"
                ),
            })
    return warnings


def store_coverage_warnings(st):
    """Return store-wide coverage_warnings[] for entities with unparsed_image_only pages."""
    warnings = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        data = ent.get("data") if isinstance(ent, dict) else None
        if not isinstance(data, dict):
            continue
        pcov = data.get("page_coverage")
        if not isinstance(pcov, list) or not pcov:
            continue
        summ = summarize_page_coverage(pcov, document_total_pages=entity_document_total_pages(data))
        if summ["has_unparsed"]:
            warnings.append({
                "code": "unparsed_artifact_pages",
                "entity_id": eid,
                "unparsed_pages": summ["unparsed_pages"],
                "total_pages": summ["total_pages"],
                "coverage_ratio": summ["coverage_ratio"],
                "message": (
                    f"{eid} has {len(summ['unparsed_pages'])}/{summ['total_pages']} "
                    f"unparsed_image_only page(s): {summ['unparsed_pages']}"
                ),
            })
    from .missing_inputs import list_missing_inputs
    for m in list_missing_inputs(st, include_closed=False):
        pg = f" p.{m['citing_page']}" if m.get("citing_page") is not None else ""
        warnings.append({
            "code": "referenced_document_not_provided",
            "entity_id": m["subject"],
            "target_id": m["target_id"],
            "citing_doc": m["citing_doc"],
            "citing_page": m["citing_page"],
            "affected_scope": m["affected_scope"],
            "message": f"Referenced document '{m['target_id']}' (cited by {m['citing_doc']}{pg}) is not in the document register",
        })
    return warnings
