"""v3 Phase 4: Temporary brownfield import_debt lifecycle and structured roundtrip diff scorer (§3.5)."""
import copy
import hashlib
import json
import os
import re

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


def check_import_debt_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for import_debt.opened and import_debt.reconciled."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = copy.deepcopy(base_st.get("entities") or {})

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


def _extract_structured_fields(path):
    """Extract comparable field->value dict from JSON, Markdown key-value/table, or plain text."""
    if not os.path.exists(path):
        raise SotError(f"roundtrip diff: file not found: {path}")
    text = open(path, "r", encoding="utf-8", errors="replace").read()
    stripped = text.strip()
    if path.endswith(".json") or (stripped.startswith("{") and stripped.endswith("}")):
        try:
            doc = json.loads(stripped)
            if isinstance(doc, dict):
                return _flatten_json(doc)
        except json.JSONDecodeError:
            pass
    fields = {}
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or set(s) <= {"-", "|", ":", " "}:
            continue
        # Markdown table row: | Key | Value |
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if len(cells) >= 2 and cells[0] and cells[0].lower() not in ("field", "parameter", "key", "attribute"):
                fields[cells[0]] = cells[1]
            continue
        # Key: Value or - **Key**: Value
        m = re.match(r"^(?:[-*]\s+)?(?:\*\*)?([A-Za-z0-9_.\-/ ]+?)(?:\*\*)?\s*:\s*(.+)$", s)
        if m:
            k = m.group(1).strip()
            v = m.group(2).strip()
            if k:
                fields[k] = v
    if not fields:
        # Fallback: line-by-line clause map
        for idx, line in enumerate(ln.strip() for ln in text.splitlines() if ln.strip()):
            fields[f"line.{idx + 1}"] = line
    return fields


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


def _match_open_debt(field_key, src_val, debts):
    """Return matching open import_debt ID if field_key is explicitly held as temporary import debt."""
    fk_l = str(field_key).strip().lower()
    sv_l = str(src_val).strip().lower()
    for d in (debts or []):
        tsi = str(d.get("target_schema_item") or "").strip().lower()
        sp = d.get("source_passage") or {}
        sp_field = str(sp.get("field") or "").strip().lower()
        span = str(sp.get("span_text") or "").strip().lower()
        if tsi and (tsi == fk_l or tsi.endswith("." + fk_l) or fk_l.endswith("." + tsi)):
            return d["id"]
        if sp_field and sp_field == fk_l:
            return d["id"]
        if fk_l and fk_l in span and (not sv_l or sv_l in span):
            return d["id"]
    return None


def roundtrip_diff(source_path, regenerated_path, st=None):
    """Compare source brownfield document vs store-regenerated document; report modeled, debt-held, and lost separately."""
    src = _extract_structured_fields(source_path)
    reg = _extract_structured_fields(regenerated_path)
    debts = open_import_debt(st) if st is not None else []
    all_keys = sorted(set(src.keys()) | set(reg.keys()))
    per_field = []
    modeled_n = 0
    debt_held_n = 0
    lost_n = 0
    missing_n = 0
    extra_n = 0
    for k in all_keys:
        in_src = k in src
        in_reg = k in reg
        if in_src and in_reg:
            if _norm_compare(src[k]) == _norm_compare(reg[k]):
                modeled_n += 1
                per_field.append({"field": k, "status": "lossless", "category": "modeled", "source": src[k], "regenerated": reg[k]})
            else:
                did = _match_open_debt(k, src[k], debts)
                if did:
                    debt_held_n += 1
                    per_field.append({"field": k, "status": "debt_held", "category": "debt_held", "debt_id": did, "source": src[k], "regenerated": reg[k]})
                else:
                    lost_n += 1
                    per_field.append({"field": k, "status": "lossy", "category": "lost", "source": src[k], "regenerated": reg[k]})
        elif in_src:
            did = _match_open_debt(k, src[k], debts)
            if did:
                debt_held_n += 1
                per_field.append({"field": k, "status": "debt_held", "category": "debt_held", "debt_id": did, "reason": "held_as_import_debt", "source": src[k], "regenerated": None})
            else:
                lost_n += 1
                missing_n += 1
                per_field.append({"field": k, "status": "lossy", "category": "lost", "reason": "missing_in_regenerated", "source": src[k], "regenerated": None})
        else:
            extra_n += 1
            per_field.append({"field": k, "status": "extra", "category": "extra", "source": None, "regenerated": reg[k]})
    total_src = len(src)
    recovery_rate = round((modeled_n / total_src), 4) if total_src else 1.0
    return {
        "source": source_path,
        "regenerated": regenerated_path,
        "source_field_count": total_src,
        "modeled_count": modeled_n,
        "debt_held_count": debt_held_n,
        "lost_count": lost_n,
        "lossless_count": modeled_n,
        "lossy_count": lost_n,
        "missing_count": missing_n,
        "extra_count": extra_n,
        "recovery_rate": recovery_rate,
        "held_or_modeled_rate": round(((modeled_n + debt_held_n) / total_src), 4) if total_src else 1.0,
        "all_lossless": (lost_n == 0 and debt_held_n == 0),
        "fields": per_field,
    }
