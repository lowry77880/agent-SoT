"""v3 Provisional propagation (INV-14), field-scoped roots, blast-radius escalation, and evidence attestation checks (INV-08)."""
from collections import deque

from .core import SotError
from .fact_once import is_fact_ref
from .v3_registry import is_v3_store

PROVISIONAL_BASES = frozenset({"assumed", "placeholder", "estimated", "tbd"})


def _iter_fact_refs(obj):
    """Yield (entity_id, field_or_None) tuples from any nested $fact_ref pointers inside obj."""
    if is_fact_ref(obj):
        fr = obj["$fact_ref"]
        yield fr["entity"], fr.get("field")
        return
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_fact_refs(v)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_fact_refs(item)


def _split_entity_field(ref, ents):
    """Parse 'entity.field' or 'entity:field' into (entity_id, field_or_None) when entity_id is in ents."""
    if not isinstance(ref, str) or not ref:
        return None, None
    if ":" in ref:
        e, f = ref.split(":", 1)
        if e in ents:
            return e, f or None
    if ref in ents:
        return ref, None
    # Try longest entity prefix before '.'
    parts = ref.split(".")
    for i in range(len(parts) - 1, 0, -1):
        cand = ".".join(parts[:i])
        if cand in ents:
            return cand, ".".join(parts[i:])
    return ref, None


def _find_provisional_roots(st):
    """Find all root provisional sources (field-scoped when field is known; entity-level fallback otherwise)."""
    ents = st.get("entities") or {}
    roots = []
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
        # 2. Entity fields with assumed/placeholder provenance (field-scoped)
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
                    "affected_targets": [f"{eid}.{fk}"],
                })
        # 3. Open temporary brownfield import_debt entities (field-scoped when field / target_schema_item given)
        if kind == "import_debt":
            if str(edata.get("status") or "open").lower() == "open":
                sp = edata.get("source_passage") if isinstance(edata.get("source_passage"), dict) else {}
                rf = str(sp.get("field") or edata.get("target_schema_item") or "").strip() or None
                raw_aff = list(edata.get("affected_entities") or [])
                targets = []
                for ae in raw_aff:
                    ae_e, ae_f = _split_entity_field(ae, ents)
                    if ae_f:
                        targets.append(f"{ae_e}.{ae_f}")
                    elif rf and ae_e:
                        targets.append(f"{ae_e}.{rf}")
                    elif ae:
                        targets.append(ae)
                roots.append({
                    "root_id": eid,
                    "root_entity": eid,
                    "root_field": rf,
                    "basis": "import_debt",
                    "rationale": str(edata.get("reason") or "open brownfield import debt"),
                    "affected_targets": targets,
                })
        # 4. Suspect or provisional bound external_model results (field-scoped to output_map fields)
        if kind == "external_model":
            if edata.get("suspect") or edata.get("provisional"):
                omap = edata.get("output_map") if isinstance(edata.get("output_map"), dict) else {}
                out_targets = sorted({
                    f"{spec['entity']}.{spec['field']}" if spec.get("field") else str(spec["entity"])
                    for spec in omap.values()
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
    # 5. Active calc bindings produced from read_mode == 'head' are provisional (INV-23)
    for bid, b in sorted((st.get("bindings") or {}).items()):
        if not isinstance(b, dict) or b.get("retired"):
            continue
        if b.get("read_mode") == "head" or b.get("provisional") is True:
            roots.append({
                "root_id": bid,
                "root_entity": bid,
                "root_field": None,
                "basis": "head_read",
                "rationale": f"binding '{bid}' produced from read_mode='head' (exploratory/provisional)",
                "affected_targets": [bid],
            })
    return roots


def _build_dependency_graph(st):
    """Build directed upstream -> downstream adjacency list supporting both field-level ('entity.field') and entity-level edges."""
    adj = {}  # node_id -> set of downstream node_ids
    wild_consumers = {}  # entity_id -> set of consumers that read ALL fields of entity_id (no field scoping)
    ents = st.get("entities") or {}

    def _add(src, dst):
        if src and dst and src != dst:
            adj.setdefault(src, set()).add(dst)

    def _add_wild(ent_id, dst):
        if ent_id and dst and ent_id != dst:
            wild_consumers.setdefault(ent_id, set()).add(dst)
            _add(ent_id, dst)

    for eid, ent in ents.items():
        if not isinstance(ent, dict):
            continue
        ed = ent.get("data") or {}
        # $fact_ref edges (field-scoped when field present)
        for target_eid, target_field in _iter_fact_refs(ed):
            if target_field:
                _add(f"{target_eid}.{target_field}", eid)
            else:
                _add_wild(target_eid, eid)
        # Field-scoped deliverable references (source_fields / fields)
        explicit_field_ents = set()
        for fk_key in ("source_fields", "fields", "input_fields"):
            fv = ed.get(fk_key)
            vals = fv if isinstance(fv, list) else ([fv] if isinstance(fv, str) else [])
            for item in vals:
                te, tf = _split_entity_field(item, ents)
                if te and tf:
                    _add(f"{te}.{tf}", eid)
                    explicit_field_ents.add(te)
                elif te:
                    _add_wild(te, eid)
        # Document/deliverable data source pointers (entity or entity.field or binding ID)
        for rk in ("sources", "inputs", "source_entities", "depends_on"):
            rv = ed.get(rk)
            vals = rv if isinstance(rv, list) else ([rv] if isinstance(rv, str) else [])
            for rv_id in vals:
                if not isinstance(rv_id, str):
                    continue
                te, tf = _split_entity_field(rv_id, ents)
                if te and tf:
                    _add(f"{te}.{tf}", eid)
                    explicit_field_ents.add(te)
                elif rv_id in ents and rv_id not in explicit_field_ents:
                    _add_wild(rv_id, eid)
                elif rv_id in (st.get("bindings") or {}):
                    _add(rv_id, eid)
        # refs[] edges (supports 'entity.field', 'entity:field', or whole 'entity')
        for ref_id in (ent.get("refs") or []):
            if not isinstance(ref_id, str):
                continue
            te, tf = _split_entity_field(ref_id, ents)
            if te and tf:
                _add(f"{te}.{tf}", eid)
                explicit_field_ents.add(te)
            elif ref_id in ents and ref_id != eid and ref_id not in explicit_field_ents:
                if ents[ref_id].get("kind") not in ("document", "requirement"):
                    _add_wild(ref_id, eid)

    # External model edges: mapped input fields -> model_id -> mapped output fields
    for eid, ent in ents.items():
        if isinstance(ent, dict) and ent.get("kind") == "external_model":
            ed = ent.get("data") or {}
            for spec in (ed.get("input_map") or {}).values():
                if isinstance(spec, dict) and spec.get("entity"):
                    src = f"{spec['entity']}.{spec['field']}" if spec.get("field") else str(spec["entity"])
                    _add(src, eid)
            for spec in (ed.get("output_map") or {}).values():
                if isinstance(spec, dict) and spec.get("entity"):
                    dst = f"{spec['entity']}.{spec['field']}" if spec.get("field") else str(spec["entity"])
                    _add(eid, dst)

    # Calc binding edges: field-scoped when fields/expects/input_contracts specify fields, else entity-level fallback
    for bid, b in (st.get("bindings") or {}).items():
        if not isinstance(b, dict) or b.get("retired"):
            continue
        field_scoped_ents = set()
        # 1. Explicit expects: ["entity:field"]
        for ex in (b.get("expects") or []):
            te, tf = _split_entity_field(ex, ents)
            if te and tf:
                _add(f"{te}.{tf}", bid)
                field_scoped_ents.add(te)
        # 2. Explicit input_contracts: {name: {path: "entity.field"}}
        ic = b.get("input_contracts")
        if isinstance(ic, dict):
            for cspec in ic.values():
                if isinstance(cspec, dict) and cspec.get("path"):
                    te, tf = _split_entity_field(str(cspec["path"]), ents)
                    if te and tf:
                        _add(f"{te}.{tf}", bid)
                        field_scoped_ents.add(te)
        # 3. Binding inputs (with optional fields list)
        for inp in (b.get("inputs") or []):
            if not isinstance(inp, dict):
                continue
            flist = [str(x) for x in (inp.get("fields") or []) if x]
            ie = inp.get("entity") or inp.get("subject")
            sel = str(inp.get("selector") or "").strip()
            targets = []
            if isinstance(ie, str) and ie:
                targets.append(ie)
            if sel.startswith("id:"):
                targets.append(sel[3:])
            elif sel.startswith("calc:"):
                _add(sel[5:], bid)
            elif sel.startswith("kind:"):
                k = sel[5:]
                targets.extend(keid for keid, kent in ents.items() if isinstance(kent, dict) and kent.get("kind") == k)
            elif sel in ents:
                targets.append(sel)
            for te in targets:
                if flist:
                    for f in flist:
                        _add(f"{te}.{f}", bid)
                    field_scoped_ents.add(te)
                elif te not in field_scoped_ents:
                    _add_wild(te, bid)
        for out_t in (b.get("outputs_to") or []):
            if isinstance(out_t, str) and out_t:
                _add(bid, out_t)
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
                _add(bid, eid)

    # View edges: selected entities / entity.field / calc IDs -> view_id
    for vid, v in (st.get("views") or {}).items():
        if not isinstance(v, dict):
            continue
        for sel in (v.get("select") or []):
            s = sel.get("selector") if isinstance(sel, dict) else (sel if isinstance(sel, str) else "")
            if not s:
                continue
            if s.startswith("calc:"):
                _add(s[5:], vid)
            elif s in (st.get("bindings") or {}):
                _add(s, vid)
            else:
                s_clean = s[3:] if s.startswith("id:") else s
                te, tf = _split_entity_field(s_clean, ents)
                if te and tf:
                    _add(f"{te}.{tf}", vid)
                elif te:
                    _add_wild(te, vid)
    return adj, wild_consumers


def compute_provisional_status(st):
    """Propagate provisional status downstream from all roots (field-scoped when field known) with root pointers and blast radius (INV-14)."""
    ents = st.get("entities") or {}
    roots = _find_provisional_roots(st)
    adj, wild_consumers = _build_dependency_graph(st)
    provisional_items = {}
    root_summary = []

    def _record(item_id, root, path):
        rec = provisional_items.setdefault(item_id, {"id": item_id, "provisional": True, "provisional_roots": []})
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

    for root in roots:
        targets = list(root.get("affected_targets") or [])
        start_nodes = targets if targets else [root["root_entity"]]
        visited = set()
        q = deque()
        _record(root["root_entity"], root, [root["root_entity"]])
        for sn in start_nodes:
            if not sn or sn in visited:
                continue
            visited.add(sn)
            q.append((sn, [root["root_entity"], sn] if sn != root["root_entity"] else [sn]))
            # If sn is field-scoped 'entity.field', also mark owning entity provisional and seed wildcard consumers of that entity
            te, tf = _split_entity_field(sn, ents)
            if te and tf:
                _record(te, root, [root["root_entity"], sn])
                for wc in sorted(wild_consumers.get(te, ())):
                    if wc not in visited:
                        visited.add(wc)
                        q.append((wc, [root["root_entity"], sn, wc]))
        downstream = set()
        while q:
            cur, path = q.popleft()
            te, tf = _split_entity_field(cur, ents)
            if not (te and tf):
                _record(cur, root, path)
                if cur != root["root_entity"]:
                    downstream.add(cur)
            else:
                _record(te, root, path)
                if te != root["root_entity"]:
                    downstream.add(te)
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
    rec = report["provisional_items"].get(item_id)
    if rec:
        return True, rec["provisional_roots"]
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
