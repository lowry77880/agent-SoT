"""v3 Stamped generated views (Requirements Spec, Traceability Matrix, Equipment Datasheet), verify-stamp, and FR-30 anti-hoarding (stdlib only)."""
import hashlib
import json
import os
import re

from .core import SotError, canonical, compute_state_hash, now_iso, replay, load_events
from .fact_once import get_entity_field_resolved, is_fact_ref
from .provisional import compute_provisional_status
from .req_quality import compute_requirement_margin

GENERATED_DOCUMENT_CLASSES = frozenset({
    "requirements_spec",
    "traceability_matrix",
    "equipment_datasheet",
    "line_list",
    "instrument_index",
    "cause_and_effect",
    "pid_sheet",
    "pfd_view",
    "calc_sheet",
    "handover_manifest",
    "geometry_layout",
})

_STAMP_RE = re.compile(r"<!--\s*SOT_STAMP_JSON:\s*(\{.*?\})\s*-->", re.DOTALL)


def _store_id(st, mdoc=None):
    if isinstance(mdoc, dict) and mdoc.get("store_id"):
        return str(mdoc["store_id"])
    for eid, e in sorted((st.get("entities") or {}).items()):
        if e.get("kind") == "project":
            return eid
    return "sot-store"


def _latest_milestone(st):
    """Return the latest milestone.labeled record (highest event_seq, then labeled_seq), or None."""
    milestones = st.get("v3_milestones") or {}
    if not milestones:
        return None
    best = None
    best_key = (-1, -1, "")
    for label, rec in milestones.items():
        if not isinstance(rec, dict):
            continue
        key = (int(rec.get("event_seq") or 0), int(rec.get("labeled_seq") or 0), str(label))
        if key > best_key:
            best_key = key
            best = {**rec, "label": label}
    return best


def _matching_milestone(st, baseline_id=None, event_seq=None, state_hash=None):
    """Return milestone label matching baseline_id or (event_seq, state_hash), or None."""
    milestones = st.get("v3_milestones") or {}
    matches = []
    for label, rec in sorted(milestones.items()):
        if not isinstance(rec, dict):
            continue
        if baseline_id and rec.get("baseline_id") == baseline_id:
            matches.append((int(rec.get("labeled_seq") or 0), label, rec))
        elif event_seq is not None and int(rec.get("event_seq") or -1) == int(event_seq):
            if not state_hash or rec.get("state_hash") == state_hash:
                matches.append((int(rec.get("labeled_seq") or 0), label, rec))
    if not matches:
        return None
    matches.sort()
    return matches[-1][1]


def _changes_after_seq(events, seq):
    """Count non-milestone-labeling events strictly after seq."""
    cnt = 0
    for ev in events[seq:]:
        if ev.get("type") == "milestone.labeled":
            continue
        cnt += 1
    return cnt


def resolve_view_state(st, baseline_id=None, milestone_label=None):
    """Return (render_state, resolved_baseline_id, resolved_milestone_label) for historical or head rendering."""
    milestones = st.get("v3_milestones") or {}
    baselines = st.get("baselines") or {}
    target_seq = None
    res_bl = baseline_id
    res_ms = milestone_label

    if milestone_label:
        if milestone_label not in milestones:
            raise SotError(f"unknown milestone '{milestone_label}'")
        ms = milestones[milestone_label]
        target_seq = int(ms.get("event_seq") or 0)
        res_bl = ms.get("baseline_id") or res_bl
    elif baseline_id:
        if baseline_id in baselines:
            target_seq = int(baselines[baseline_id].get("seq") or 0)
        elif baseline_id in milestones:
            ms = milestones[baseline_id]
            target_seq = int(ms.get("event_seq") or 0)
            res_ms = baseline_id
            res_bl = ms.get("baseline_id")
        else:
            raise SotError(f"unknown baseline '{baseline_id}'")

    if target_seq is None:
        return st, res_bl, res_ms

    events = load_events()
    if target_seq <= len(events):
        hist_st = replay(events[:target_seq])
        hist_st["v3_milestones"] = dict(milestones)
        hist_st["baselines"] = dict(baselines)
        return hist_st, res_bl, res_ms
    return st, res_bl, res_ms


def build_stamp(st, view_id, document_class, baseline_id=None, milestone_label=None, mdoc=None):
    """Build mandatory v3 Provenance Stamp (baseline_id, milestone_label, event_seq, state_hash)."""
    baselines = st.get("baselines") or {}
    milestones = st.get("v3_milestones") or {}
    ms_label = None
    ms_status = "NONE"
    changes_since = None

    if milestone_label:
        if milestone_label not in milestones:
            raise SotError(f"unknown milestone '{milestone_label}' for stamped view '{view_id}'")
        ms = milestones[milestone_label]
        ev_seq = int(ms.get("event_seq") or st.get("head_seq", 0))
        st_hash = ms.get("state_hash") or compute_state_hash(st)
        baseline_id = ms.get("baseline_id") or baseline_id
        ms_label = milestone_label
        ms_status = "AT_MILESTONE"
        changes_since = 0
        status = "BASELINED" if baseline_id else "MILESTONE"
    elif baseline_id:
        if baseline_id in baselines:
            bl = baselines[baseline_id]
            ev_seq = int(bl.get("seq", st.get("head_seq", 0)))
            st_hash = bl.get("state_hash") or compute_state_hash(st)
            status = "BASELINED"
            m_lbl = _matching_milestone(st, baseline_id=baseline_id, event_seq=ev_seq, state_hash=st_hash)
            if m_lbl:
                ms_label = m_lbl
                ms_status = "AT_MILESTONE"
                changes_since = 0
        elif baseline_id in milestones:
            ms = milestones[baseline_id]
            ev_seq = int(ms.get("event_seq") or st.get("head_seq", 0))
            st_hash = ms.get("state_hash") or compute_state_hash(st)
            ms_label = baseline_id
            baseline_id = ms.get("baseline_id")
            ms_status = "AT_MILESTONE"
            changes_since = 0
            status = "BASELINED" if baseline_id else "MILESTONE"
        else:
            raise SotError(f"unknown baseline '{baseline_id}' for stamped view '{view_id}'")
    else:
        ev_seq = int(st.get("head_seq", st.get("event_count", 0)))
        st_hash = compute_state_hash(st)
        latest = _latest_milestone(st)
        if latest:
            events = load_events()
            changes_since = _changes_after_seq(events, int(latest.get("event_seq") or 0))
            ms_label = latest["label"]
            baseline_id = latest.get("baseline_id")
            if changes_since == 0:
                ms_status = "AT_MILESTONE"
                status = "BASELINED" if baseline_id else "MILESTONE"
            else:
                ms_status = "CHANGES_SINCE"
                status = f"UNBASELINED DRAFT ({changes_since} change(s) since {ms_label})"
        else:
            status = "UNBASELINED DRAFT"

    stamp = {
        "store_id": _store_id(st, mdoc),
        "view_id": view_id,
        "document_class": document_class,
        "baseline_id": baseline_id,
        "milestone_label": ms_label,
        "milestone_status": ms_status,
        "changes_since_milestone": changes_since,
        "event_seq": ev_seq,
        "state_hash": st_hash,
        "rendered_at": now_iso(),
        "status": status,
    }
    return stamp


def _stamp_md_header(stamp):
    ms_lbl = stamp.get("milestone_label")
    ms_st = stamp.get("milestone_status")
    ch_since = stamp.get("changes_since_milestone")
    if ms_lbl and ms_st == "CHANGES_SINCE":
        ms_display = f"{ms_lbl} (+{ch_since} change(s) since)"
    elif ms_lbl:
        ms_display = f"{ms_lbl} ({ms_st or 'AT_MILESTONE'})"
    else:
        ms_display = "NONE"
    lines = [
        f"<!-- SOT_STAMP_JSON: {json.dumps(stamp, sort_keys=True, ensure_ascii=False)} -->",
        "## Provenance Stamp",
        f"- **View ID:** `{stamp['view_id']}` (`{stamp['document_class']}`)",
        f"- **Status:** `{stamp['status']}`",
        f"- **Milestone:** `{ms_display}`",
        f"- **Baseline:** `{stamp['baseline_id'] or 'NONE (@head)'}`",
        f"- **Event Seq:** `{stamp['event_seq']}`",
        f"- **State Hash:** `{stamp['state_hash']}`",
        f"- **Rendered At:** `{stamp['rendered_at']}`",
        "",
    ]
    return "\n".join(lines)

def _fmt_qty(val):
    if isinstance(val, dict) and "v" in val:
        u = val.get("unit") or ""
        return f"{val['v']} {u}".strip()
    if isinstance(val, dict) and "stages" in val:
        gov = val.get("governing")
        if gov and gov in val["stages"]:
            entry = val["stages"][gov]
            inner = entry.get("value") if isinstance(entry, dict) and "value" in entry else entry
            return f"{_fmt_qty(inner)} [{gov}]"
    return str(val)


def render_requirements_spec(st, view_id="view.req_spec", baseline_id=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped Requirements Specification from store state."""
    stamp = build_stamp(st, view_id, "requirements_spec", baseline_id=baseline_id, mdoc=mdoc)
    ents = st.get("entities") or {}
    rows = []
    for rid, ent in sorted(ents.items()):
        if ent.get("kind") != "requirement":
            continue
        d = ent.get("data") or {}
        cp = d.get("clause_pointer") if isinstance(d.get("clause_pointer"), dict) else None
        rows.append({
            "id": rid,
            "title": ent.get("title") or rid,
            "statement": d.get("statement") or d.get("text") or "",
            "authority_level": d.get("authority_level") or "",
            "lifecycle_state": d.get("lifecycle_state") or "proposed",
            "deleted": bool(d.get("deleted")),
            "tombstone": d.get("tombstone"),
            "verification_method": d.get("verification_method") or "",
            "rationale": d.get("rationale") or (ent.get("provenance") or {}).get("rationale") or "",
            "constraints": d.get("constraints") or [],
            "clause_pointer": cp,
            "v3_flags": d.get("v3_flags") or [],
        })
    payload = {"stamp": stamp, "requirements": rows, "count": len(rows)}
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload

    lines = [f"# Requirements Specification — {stamp['store_id']}", "", _stamp_md_header(stamp)]
    lines.append("| ID | Authority | State | Verification | Source Clause | Statement |")
    lines.append("|---|---|---|---|---|---|")
    for r in rows:
        cp = r["clause_pointer"] or {}
        src = f"{cp.get('doc_id','')} {cp.get('revision','')} §{cp.get('section','')} p.{cp.get('page','')}" if cp else "-"
        flags = f" [{', '.join(r['v3_flags'])}]" if r["v3_flags"] else ""
        lines.append(
            f"| `{r['id']}` | {r['authority_level']} | {r['lifecycle_state']}{flags} | "
            f"{r['verification_method']} | {src} | {r['statement']} |"
        )
    lines.append("")
    return "\n".join(lines), payload


def render_traceability_matrix(st, view_id="view.rtm", baseline_id=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped Requirements Traceability Matrix (RTM) from store state."""
    stamp = build_stamp(st, view_id, "traceability_matrix", baseline_id=baseline_id, mdoc=mdoc)
    ents = st.get("entities") or {}
    vv_by_req = {
        rid: list((ent.get("vv_results") or {}).values())
        for rid, ent in ents.items()
        if ent.get("kind") == "requirement" and ent.get("vv_results")
    }

    rows = []
    for rid, ent in sorted(ents.items()):
        if ent.get("kind") != "requirement":
            continue
        d = ent.get("data") or {}
        cp = d.get("clause_pointer") if isinstance(d.get("clause_pointer"), dict) else None
        allocated = sorted({
            *(r for r in (ent.get("refs") or []) if r in ents),
            *(c.get("target") for c in (d.get("constraints") or []) if isinstance(c, dict) and c.get("target")),
        })
        margin_info = compute_requirement_margin(st, rid)["margins"]
        proofs = vv_by_req.get(rid, [])
        if d.get("deleted"):
            proof_status = "deleted"
        elif any(p.get("v3_suspect") for p in proofs):
            proof_status = "suspect"
        elif any(p.get("result") == "pass" for p in proofs):
            proof_status = "verified"
        else:
            proof_status = "unverified"
        rows.append({
            "req_id": rid,
            "authority_level": d.get("authority_level") or "",
            "lifecycle_state": d.get("lifecycle_state") or "proposed",
            "clause_pointer": cp,
            "allocated_entities": allocated,
            "margins": margin_info,
            "proof_status": proof_status,
            "proofs": [{"event_id": p.get("event_id"), "result": p.get("result"), "suspect": bool(p.get("v3_suspect"))} for p in proofs],
            "v3_flags": d.get("v3_flags") or [],
        })
    payload = {"stamp": stamp, "rows": rows, "count": len(rows)}
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload

    lines = [f"# Requirements Traceability Matrix — {stamp['store_id']}", "", _stamp_md_header(stamp)]
    lines.append("| Req ID | Authority | State | Source Clause | Allocated | Margin | Proof Status |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in rows:
        cp = r["clause_pointer"] or {}
        src = f"{cp.get('doc_id','')} {cp.get('revision','')} §{cp.get('section','')}" if cp else "-"
        alloc = ", ".join(r["allocated_entities"]) or "-"
        m_str = "; ".join(
            f"{m['field']}: {m.get('margin')} {m.get('unit','')}" if "margin" in m else f"{m['field']}: unmeasured"
            for m in r["margins"]
        ) or "-"
        lines.append(
            f"| `{r['req_id']}` | {r['authority_level']} | {r['lifecycle_state']} | "
            f"{src} | {alloc} | {m_str} | {r['proof_status']} |"
        )
    lines.append("")
    return "\n".join(lines), payload


def render_equipment_datasheet(st, entity_id, view_id=None, baseline_id=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped Equipment Datasheet resolving $fact_ref values and reporting provisional status."""
    ents = st.get("entities") or {}
    ent = ents.get(entity_id)
    if not ent:
        raise SotError(f"equipment datasheet: unknown entity '{entity_id}'")
    vid = view_id or f"view.datasheet.{entity_id}"
    stamp = build_stamp(st, vid, "equipment_datasheet", baseline_id=baseline_id, mdoc=mdoc)
    prov_rep = compute_provisional_status(st)
    prov_info = prov_rep["provisional_items"].get(entity_id)
    is_prov = bool(prov_info)

    edata = ent.get("data") or {}
    fp = ent.get("field_provenance") if isinstance(ent.get("field_provenance"), dict) else {}
    fields = []
    for fk, fv in sorted(edata.items()):
        resolved = get_entity_field_resolved(st, entity_id, fk)
        fmeta = fp.get(fk) if isinstance(fp.get(fk), dict) else {}
        fields.append({
            "field": fk,
            "value": resolved,
            "raw_is_fact_ref": is_fact_ref(fv),
            "fact_ref": fv["$fact_ref"] if is_fact_ref(fv) else None,
            "basis": fmeta.get("basis") or "",
            "sources": fmeta.get("sources") or [],
        })

    payload = {
        "stamp": stamp,
        "entity_id": entity_id,
        "title": ent.get("title") or entity_id,
        "kind": ent.get("kind"),
        "version": ent.get("version"),
        "status": ent.get("status"),
        "provisional": is_prov,
        "provisional_roots": prov_info["provisional_roots"] if prov_info else [],
        "fields": fields,
    }
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload

    lines = [f"# Equipment Datasheet — {payload['title']} (`{entity_id}`)", "", _stamp_md_header(stamp)]
    lines.append(f"- **Entity Version:** `v{ent.get('version')}` · **Lifecycle Status:** `{ent.get('status')}`")
    lines.append(f"- **Provisional:** `{'YES' if is_prov else 'NO'}`")
    if is_prov:
        for r in prov_info["provisional_roots"]:
            lines.append(f"  - Root `{r['root_id']}` ({r['basis']}): {r['rationale']}")
    lines.append("")
    lines.append("| Parameter | Value | Source / Ref | Basis |")
    lines.append("|---|---|---|---|")
    for f in fields:
        src = f"$fact_ref -> {f['fact_ref']['entity']}.{f['fact_ref']['field']}" if f["raw_is_fact_ref"] else (", ".join(str(x) for x in f["sources"]) or "-")
        lines.append(f"| `{f['field']}` | {_fmt_qty(f['value'])} | {src} | {f['basis'] or '-'} |")
    lines.append("")
    return "\n".join(lines), payload


def extract_stamp(file_or_dict):
    """Extract stamp JSON dict from a rendered markdown/json file path or dict."""
    if isinstance(file_or_dict, dict):
        return file_or_dict.get("stamp") if "stamp" in file_or_dict else file_or_dict
    path = str(file_or_dict)
    if not os.path.isfile(path):
        raise SotError(f"stamp file not found: {path}")
    with open(path, "r", encoding="utf-8") as _f:
        text = _f.read()
    if path.lower().endswith(".json"):
        doc = json.loads(text)
        return doc.get("stamp") if isinstance(doc, dict) and "stamp" in doc else doc
    m = _STAMP_RE.search(text)
    if not m:
        raise SotError(f"no SOT_STAMP_JSON found in '{path}'")
    return json.loads(m.group(1))


def verify_stamp(st, file_or_dict):
    """Compare a rendered view stamp against the current store -> FRESH, STALE, or TAMPERED, reporting milestone status."""
    stamp = extract_stamp(file_or_dict)
    seq = int(stamp.get("event_seq") or 0)
    claimed_hash = str(stamp.get("state_hash") or "")
    bl_id = stamp.get("baseline_id")
    ms_label = stamp.get("milestone_label")
    ms_status = stamp.get("milestone_status")
    ch_since = stamp.get("changes_since_milestone")
    latest_ms = _latest_milestone(st)
    cur_ms_label = latest_ms["label"] if latest_ms else None

    cur_seq = int(st.get("head_seq") or st.get("event_count") or 0)
    events = load_events()

    # Verify historical hash integrity at stamp's exact seq (or pinned baseline seq)
    expected_hash = None
    baselines = st.get("baselines") or {}
    if bl_id and bl_id in baselines and int(baselines[bl_id].get("seq") or -1) == seq:
        expected_hash = baselines[bl_id].get("state_hash")
    elif seq <= len(events):
        st_at_seq = replay(events[:seq])
        expected_hash = compute_state_hash(st_at_seq)

    ms_meta = {
        "baseline_id": bl_id,
        "milestone_label": ms_label,
        "milestone_status": ms_status,
        "changes_since_milestone": ch_since,
        "current_milestone": cur_ms_label,
    }

    if expected_hash is None or claimed_hash != expected_hash:
        return {
            "status": "TAMPERED",
            "reason": f"state_hash mismatch: stamp={claimed_hash}, store_at_seq_{seq}={expected_hash}",
            "stamp": stamp,
            "current_seq": cur_seq,
            **ms_meta,
        }

    # Count real changes after stamp seq (ignore milestone.labeled pinning the exact same seq)
    effective_newer = 0
    for ev in events[seq:cur_seq]:
        if ev.get("type") == "milestone.labeled" and int((ev.get("payload") or {}).get("event_seq") or -1) == seq:
            continue
        effective_newer += 1

    newer_baselines = []
    if bl_id and bl_id in baselines:
        bl_seq = int(baselines[bl_id].get("seq") or seq)
        bl_kind = baselines[bl_id].get("freeze_kind")
        for other_id, other_bl in baselines.items():
            if other_id != bl_id and int(other_bl.get("seq") or 0) > bl_seq:
                if not bl_kind or other_bl.get("freeze_kind") == bl_kind:
                    newer_baselines.append(other_id)

    if newer_baselines or effective_newer > 0:
        reason = (
            f"superseded by baseline(s) {', '.join(newer_baselines)} ({effective_newer} newer event(s))"
            if newer_baselines
            else f"{effective_newer} newer event(s) committed since seq {seq}"
        )
        return {
            "status": "STALE",
            "reason": reason,
            "newer_events": effective_newer,
            "newer_baselines": newer_baselines,
            "stamp": stamp,
            "current_seq": cur_seq,
            **ms_meta,
        }

    return {
        "status": "FRESH",
        "reason": f"stamp matches store state at seq {seq}",
        "newer_events": 0,
        "stamp": stamp,
        "current_seq": cur_seq,
        **ms_meta,
    }

def check_file_not_generated_view(fp, subject=None):
    """Reject any file carrying a SoT Provenance Stamp or generated-view payload (FR-30)."""
    if not isinstance(fp, str) or not os.path.isfile(fp):
        return
    text = ""
    try:
        if fp.lower().endswith(".pdf"):
            from .source_diff import load_source_text
            text = load_source_text(fp)[:65536]
        else:
            with open(fp, "r", encoding="utf-8", errors="ignore") as _f:
                text = _f.read(65536)
    except Exception:
        return
    ctx = f" for '{subject}'" if subject else ""
    if "SOT_STAMP_JSON" in text or _STAMP_RE.search(text):
        raise SotError(
            f"[FR-30.generated_view_not_authority] file '{fp}' carries a SoT provenance stamp "
            f"and cannot be registered as an authoritative source{ctx}"
        )
    if "## Provenance Stamp" in text and "**State Hash:**" in text and "**View ID:**" in text:
        raise SotError(
            f"[FR-30.generated_view_not_authority] file '{fp}' is a stamped generated view "
            f"and cannot be registered as an authoritative source{ctx}"
        )
    stripped = text.lstrip()
    if stripped.startswith("{"):
        try:
            doc = json.loads(text)
        except Exception:
            doc = None
        if isinstance(doc, dict):
            st_obj = doc.get("stamp") if isinstance(doc.get("stamp"), dict) else doc
            if isinstance(st_obj, dict) and st_obj.get("state_hash"):
                dcls = str(st_obj.get("document_class") or "").strip().lower()
                if dcls in GENERATED_DOCUMENT_CLASSES or (st_obj.get("view_id") and st_obj.get("event_seq") is not None):
                    raise SotError(
                        f"[FR-30.generated_view_not_authority] JSON file '{fp}' is a stamped generated view "
                        f"('{dcls or st_obj.get('view_id')}') and cannot be registered as an authoritative source{ctx}"
                    )
    elif '"document_class"' in text and '"state_hash"' in text:
        raise SotError(
            f"[FR-30.generated_view_not_authority] file '{fp}' is a stamped generated view "
            f"and cannot be registered as an authoritative source{ctx}"
        )


def check_anti_hoarding(ev):
    """Commit-gate FR-30 check: reject registering a generated view output as an authoritative document/source."""
    t = ev.get("type")
    if t not in ("entity.created", "entity.revised"):
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    kind = p.get("kind")
    sid = ev.get("subject") or ""
    pdata = p.get("data") if isinstance(p.get("data"), dict) else {}
    is_doc = (kind == "document") or sid.startswith("document.")
    is_client_src_ev = (kind == "evidence" or sid.startswith("evidence.")) and pdata.get("evidence_type") == "client_source"
    if not is_doc and not is_client_src_ev:
        return
    if is_doc:
        if pdata.get("generated_view") is True or pdata.get("stamp") is not None:
            raise SotError(
                f"[FR-30.generated_view_not_authority] cannot register generated view output as authoritative document '{sid}'"
            )
        doc_cls = str(pdata.get("document_class") or "").strip().lower()
        if doc_cls in GENERATED_DOCUMENT_CLASSES:
            raise SotError(
                f"[FR-30.generated_view_not_authority] document_class '{doc_cls}' is a generated view, not an authoritative document"
            )
    for path_key in ("source_path", "file_path", "path"):
        check_file_not_generated_view(pdata.get(path_key), subject=sid)
    revs = pdata.get("revisions")
    if isinstance(revs, dict):
        for rev_entry in revs.values():
            if isinstance(rev_entry, dict):
                for path_key in ("source_path", "file_path", "path"):
                    check_file_not_generated_view(rev_entry.get(path_key), subject=sid)
    art = pdata.get("artifact")
    if isinstance(art, dict):
        check_file_not_generated_view(art.get("uri"), subject=sid)


def render_geometry_layout(st, kind=None, view_id=None, baseline_id=None, milestone_label=None, fmt="markdown", mdoc=None, read_mode=None):
    from .governed_reads import resolve_store_state_for_mode; st = resolve_store_state_for_mode(st, read_mode=read_mode)
    """Render a stamped store-owned Geometry & Plot-Plan Layout table for any entity kind with geometry_3d."""
    vid = view_id or "view.geometry_layout"
    stamp = build_stamp(st, vid, "geometry_layout", baseline_id=baseline_id, milestone_label=milestone_label, mdoc=mdoc)
    ents = st.get("entities") or {}
    prov_rep = compute_provisional_status(st)
    rows = []
    for eid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        if kind and ent.get("kind") != kind:
            continue
        edata = ent.get("data") or {}
        geom = edata.get("geometry_3d")
        if not isinstance(geom, dict):
            continue
        attrs = {k: v for k, v in sorted(edata.items()) if k not in ("geometry_3d", "v3_flags")}
        rows.append({
            "entity_id": eid,
            "kind": ent.get("kind"),
            "title": ent.get("title") or eid,
            "status": ent.get("status"),
            "version": ent.get("version"),
            "origin": geom.get("origin"),
            "bounds": geom.get("bounds"),
            "unit": geom.get("unit") or "",
            "sheet": geom.get("sheet") or "",
            "authored_by_system": geom.get("authored_by_system") or "",
            "attributes": attrs,
            "provisional": eid in prov_rep["provisional_items"],
        })
    payload = {"stamp": stamp, "kind_filter": kind, "rows": rows, "count": len(rows)}
    if fmt == "json":
        return json.dumps(payload, indent=2, ensure_ascii=False) + "\n", payload
    lines = [f"# Store Geometry & Plot-Plan Layout — {stamp['store_id']}", "", _stamp_md_header(stamp)]
    lines.append("| Entity ID | Kind | Title | Origin | Bounds | Unit | Sheet | System | Provisional |")
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        lines.append(
            f"| `{r['entity_id']}` | {r['kind']} | {r['title']} | {r['origin']} | "
            f"{r['bounds']} | {r['unit'] or '-'} | {r['sheet'] or '-'} | "
            f"{r['authored_by_system'] or '-'} | {'YES' if r['provisional'] else 'NO'} |"
        )
    lines.append("")
    return "\n".join(lines), payload
