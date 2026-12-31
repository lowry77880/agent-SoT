"""v3 Provisional propagation (INV-14), blast-radius escalation, and evidence attestation checks (INV-08) (stdlib only)."""
from collections import deque

from .core import SotError
from .fact_once import is_fact_ref
from .v3_registry import is_v3_store

PROVISIONAL_BASES = frozenset({"assumed", "placeholder", "estimated", "tbd"})


def _iter_fact_refs(obj):
    """Yield referenced entity IDs from any nested $fact_ref pointers inside obj."""
    if is_fact_ref(obj):
        yield obj["$fact_ref"]["entity"]
        return
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_fact_refs(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_fact_refs(item)


def _find_provisional_roots(st):
    """Find all root provisional sources: assumed/placeholder field_provenance and open missing_inputs."""
    ents = st.get("entities") or {}
    roots = []  # list of dicts {root_id, root_entity, root_field, basis, rationale}
    for eid, ent in sorted(ents.items()):
        if not isinstance(ent, dict):
            continue
        kind = ent.get("kind")
        edata = ent.get("data") or {}
        # 1. Open missing_input entities
        if kind == "missing_input":
            if str(edata.get("status") or "open").lower() not in ("cleared", "closed", "resolved"):
                roots.append({
                    "root_id": f"{eid}",
                    "root_entity": eid,
                    "root_field": None,
                    "basis": "missing_input",
                    "rationale": str(edata.get("missing_doc") or edata.get("description") or "open missing input"),
                    "affected_targets": list(edata.get("affects") or edata.get("targets") or []),
                })
            continue
        # 2. Entity fields with assumed/placeholder provenance
        fp = ent.get("field_provenance") if isinstance(ent.get("field_provenance"), dict) else {}
        for fk, fmeta in sorted(fp.items()):
            if not isinstance(fmeta, dict):
                continue
            basis = str(fmeta.get("basis") or "").strip().lower()
            if basis in PROVISIONAL_BASES:
                roots.append({
                    "root_id": f"{eid}.{fk}",
                    "root_entity": eid,
                    "root_field": fk,
                    "basis": basis,
                    "rationale": str(fmeta.get("rationale") or f"{basis} value on {eid}.{fk}"),
                    "affected_targets": [],
                })
        # 3. Open temporary brownfield import_debt entities
        if kind == "import_debt":
            if str(edata.get("status") or "open").lower() == "open":
                roots.append({
                    "root_id": eid,
                    "root_entity": eid,
                    "root_field": edata.get("target_schema_item"),
                    "basis": "import_debt",
                    "rationale": str(edata.get("reason") or "open brownfield import debt"),
                    "affected_targets": list(edata.get("affected_entities") or []),
                })
        # 4. Suspect or provisional bound external_model results (mapped-input change, drift, or model-hash change)
        if kind == "external_model":
            if edata.get("suspect") or edata.get("provisional"):
                omap = edata.get("output_map") if isinstance(edata.get("output_map"), dict) else {}
                out_targets = sorted({
                    str(spec["entity"]) for spec in omap.values()
                    if isinstance(spec, dict) and spec.get("entity")
                })
                basis = "external_model_suspect" if edata.get("suspect") else "external_model_provisional"
                roots.append({
                    "root_id": eid,
                    "root_entity": eid,
                    "root_field": None,
                    "basis": basis,
                    "rationale": str(edata.get("suspect_reason") or "external model result is provisional/suspect"),
                    "affected_targets": out_targets,
                })
    return roots


def _build_dependency_graph(st):
    """Build directed upstream -> downstream adjacency list across entities, calc bindings, and views."""
    adj = {}  # node_id -> set of downstream node_ids
    ents = st.get("entities") or {}
    for eid, ent in ents.items():
        if not isinstance(ent, dict):
            continue
        # $fact_ref edges: referenced owner -> consumer entity
        for target_eid in _iter_fact_refs(ent.get("data") or {}):
            if target_eid != eid:
                adj.setdefault(target_eid, set()).add(eid)
        # Document/deliverable data source pointers (sources/inputs/source_entities) -> deliverable entity
        for rk in ("sources", "inputs", "source_entities", "depends_on"):
            rv = (ent.get("data") or {}).get(rk)
            vals = rv if isinstance(rv, list) else ([rv] if isinstance(rv, str) else [])
            for rv_id in vals:
                if isinstance(rv_id, str) and rv_id in ents and rv_id != eid:
                    adj.setdefault(rv_id, set()).add(eid)
        # refs[] edges: referenced entity -> referencing entity (skip documents/requirements pointing upward)
        for ref_id in (ent.get("refs") or []):
            if isinstance(ref_id, str) and ref_id in ents and ref_id != eid:
                if ents[ref_id].get("kind") not in ("document", "requirement"):
                    adj.setdefault(ref_id, set()).add(eid)

    # External model edges: mapped input entities -> model_id -> mapped output entities
    for eid, ent in ents.items():
        if isinstance(ent, dict) and ent.get("kind") == "external_model":
            ed = ent.get("data") or {}
            for spec in (ed.get("input_map") or {}).values():
                if isinstance(spec, dict) and spec.get("entity"):
                    adj.setdefault(str(spec["entity"]), set()).add(eid)
            for spec in (ed.get("output_map") or {}).values():
                if isinstance(spec, dict) and spec.get("entity"):
                    adj.setdefault(eid, set()).add(str(spec["entity"]))

    # Calc binding edges: input entities/selectors -> binding_id -> output target entities
    for bid, b in (st.get("bindings") or {}).items():
        if not isinstance(b, dict) or b.get("retired"):
            continue
        for inp in (b.get("inputs") or []):
            if not isinstance(inp, dict):
                continue
            ie = inp.get("entity") or inp.get("subject")
            if isinstance(ie, str) and ie:
                adj.setdefault(ie, set()).add(bid)
            sel = str(inp.get("selector") or "").strip()
            if sel.startswith("id:"):
                adj.setdefault(sel[3:], set()).add(bid)
            elif sel.startswith("calc:"):
                adj.setdefault(sel[5:], set()).add(bid)
            elif sel.startswith("kind:"):
                k = sel[5:]
                for keid, kent in ents.items():
                    if isinstance(kent, dict) and kent.get("kind") == k:
                        adj.setdefault(keid, set()).add(bid)
            elif sel in ents:
                adj.setdefault(sel, set()).add(bid)
        for sel in (b.get("selectors") or []):
            if isinstance(sel, str) and sel in ents:
                adj.setdefault(sel, set()).add(bid)
        # Also check input_set members if binding has explicit members
        iset_id = b.get("input_set")
        iset = (st.get("input_sets") or {}).get(iset_id) if iset_id else None
        if isinstance(iset, dict):
            for mem_id in (iset.get("members") or {}):
                if mem_id in ents:
                    adj.setdefault(mem_id, set()).add(bid)
        for out_t in (b.get("outputs_to") or []):
            if isinstance(out_t, str) and out_t:
                adj.setdefault(bid, set()).add(out_t)
        # Check entities/deliverables whose refs or data fields reference bid
        for eid, ent in ents.items():
            ed = ent.get("data") or {}
            ref_pool = list(ent.get("refs") or [])
            for rk in ("bindings", "sources", "inputs", "source_bindings", "source_entities"):
                rv = ed.get(rk)
                if isinstance(rv, list):
                    ref_pool.extend(x for x in rv if isinstance(x, str))
                elif isinstance(rv, str):
                    ref_pool.append(rv)
            if bid in ref_pool:
                adj.setdefault(bid, set()).add(eid)

    # View edges: selected entities -> view_id
    for vid, v in (st.get("views") or {}).items():
        if not isinstance(v, dict):
            continue
        for sel in (v.get("select") or []):
            if isinstance(sel, str) and sel:
                adj.setdefault(sel, set()).add(vid)
    return adj


def compute_provisional_status(st):
    """Propagate provisional status downstream from all roots with root pointers and blast radius (INV-14)."""
    roots = _find_provisional_roots(st)
    adj = _build_dependency_graph(st)
    provisional_items = {}  # item_id -> {"id", "provisional": True, "provisional_roots": [...]}
    root_summary = []

    for root in roots:
        start_nodes = [root["root_entity"]] + list(root.get("affected_targets") or [])
        visited = set()
        q = deque()
        for sn in start_nodes:
            if sn and sn not in visited:
                visited.add(sn)
                q.append((sn, [sn]))
        downstream = []
        while q:
            cur, path = q.popleft()
            rec = provisional_items.setdefault(cur, {"id": cur, "provisional": True, "provisional_roots": []})
            ptr = {
                "root_id": root["root_id"],
                "root_entity": root["root_entity"],
                "root_field": root["root_field"],
                "basis": root["basis"],
                "rationale": root["rationale"],
                "path": path,
            }
            if not any(x["root_id"] == ptr["root_id"] for x in rec["provisional_roots"]):
                rec["provisional_roots"].append(ptr)
            if cur != root["root_entity"]:
                downstream.append(cur)
            for nxt in sorted(adj.get(cur, ())):
                if nxt not in visited:
                    visited.add(nxt)
                    q.append((nxt, path + [nxt]))
        root_summary.append({
            "root_id": root["root_id"],
            "root_entity": root["root_entity"],
            "root_field": root["root_field"],
            "basis": root["basis"],
            "rationale": root["rationale"],
            "blast_radius": len(downstream),
            "downstream_items": sorted(downstream),
        })

    # Sort escalation summary descending by blast radius
    root_summary.sort(key=lambda r: (-r["blast_radius"], r["root_id"]))
    return {
        "has_provisional": bool(provisional_items),
        "root_count": len(root_summary),
        "provisional_count": len(provisional_items),
        "roots": root_summary,
        "provisional_items": provisional_items,
    }


def is_item_provisional(st, item_id):
    """Return (is_provisional: bool, roots: list) for one entity, binding, or view."""
    report = compute_provisional_status(st)
    hit = report["provisional_items"].get(item_id)
    if hit:
        return True, hit["provisional_roots"]
    return False, []


def check_evidence_references(base_st, events, mdoc=None):
    """Commit-gate INV-08 check: validate evidence entities and attested FieldClaim evidence refs."""
    if not is_v3_store(base_st, mdoc):
        return
    ents = dict(base_st.get("entities") or {})
    for ev in events:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        pdata = p.get("data") if isinstance(p.get("data"), dict) else {}

        if t == "entity.created" and p.get("kind") == "evidence":
            if not pdata.get("evidence_type"):
                raise SotError(f"[INV-08.missing_evidence_type] evidence entity '{sid}' requires data.evidence_type")
            if not pdata.get("claim"):
                raise SotError(f"[INV-08.missing_claim] evidence entity '{sid}' requires data.claim")
            ents[sid] = {"id": sid, "kind": "evidence", "data": pdata}

        if t in ("entity.created", "entity.revised"):
            fp = p.get("field_provenance") if isinstance(p.get("field_provenance"), dict) else {}
            for fk, fmeta in fp.items():
                if not isinstance(fmeta, dict):
                    continue
                for src in (fmeta.get("sources") or []):
                    if isinstance(src, str) and src.startswith("evidence."):
                        if src not in ents:
                            raise SotError(
                                f"[INV-08.unknown_evidence_ref] '{sid}.{fk}' cites unknown evidence entity '{src}'"
                            )
