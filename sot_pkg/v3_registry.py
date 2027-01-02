"""v3 Slice 1 event/entity registry, AUTHORITY_TABLE extensions, and replay fold (stdlib only)."""
import copy

V3_EVENT_TYPES = (
    "requirement.agreed",
    "requirement.deleted",
    "requirement.clause_moved",
    "baseline.signed",
    "fact.merged",
    "source.diff_recorded",
    "source.section_dispositioned",
    "source.uncovered_change_dispositioned",
    "connectivity.linked",
    "connectivity.unlinked",
    "layout.updated",
    "milestone.labeled",
    "pid.removed",
    "stage.transitioned",
    "option_set.down_selected",
    "asset.renamed",
    "asset.replaced",
    "asset.rerated",
    "asset.decommissioned",
    "finding.opened",
    "finding.fix_submitted",
    "finding.accepted",
    "approval.dispositioned",
    "change_order.opened",
    "change_order.approved",
    "external_system.registered",
    "external_model.registered",
    "external_model.pushed",
    "external_model.pulled",
    "cad.geometry_updated",
    "import_debt.opened",
    "import_debt.reconciled",
    "spatial.frame_defined",
    "spatial.gravity_set",
    "spatial.equipment_placed",
    "spatial.nozzle_placed",
    "spatial.route_defined",
    "spatial.route_confirmed",
    "spatial.zone_defined",
    "spatial.check_recorded",
    "spatial.migrated", "fact.accepted", "fact.proposal_disposed", "consumer.classified", "view.issued", "governed_reads.migrated", "calculator.registered", "calculator.version_published", "calculator.submitted_for_review", "calculator.qualified", "calculator.deprecated", "calculator.withdrawn", "calculator.adopted", "calculator.adoption_declined", "calculator.adoption_review_opened", "calculator.withdrawal_propagated", "calculator.qualification_evidence_captured", "calculator_qualification.migrated", "cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external",
)

V3_ENTITY_KINDS = (
    "equipment",
    "evidence",
    "clarification_query",
    "stakeholder_need",
    "process_line",
    "line_spec",
    "valve",
    "control_loop",
    "option_set",
    "finding",
    "approval",
    "change_order",
    "external_model", "calculator",
    "import_debt",
    "plot_object",
    "coord_frame",
    "pipe_route",
    "reserved_zone",
    "operating_case",
    "case_set",
    "deliverable",
)

V3_STORE_SCOPED_EVENTS = frozenset({
    "baseline.signed",
    "fact.merged",
    "source.diff_recorded",
    "source.section_dispositioned",
    "source.uncovered_change_dispositioned",
    "connectivity.linked",
    "connectivity.unlinked",
    "layout.updated",
    "milestone.labeled",
    "pid.removed",
    "stage.transitioned",
    "option_set.down_selected",
    "asset.renamed",
    "asset.replaced",
    "asset.rerated",
    "asset.decommissioned",
    "finding.opened",
    "finding.fix_submitted",
    "finding.accepted",
    "approval.dispositioned",
    "change_order.opened",
    "change_order.approved",
    "external_system.registered",
    "external_model.registered",
    "external_model.pushed",
    "external_model.pulled",
    "cad.geometry_updated",
    "import_debt.opened",
    "import_debt.reconciled",
    "spatial.frame_defined",
    "spatial.gravity_set",
    "spatial.equipment_placed",
    "spatial.nozzle_placed",
    "spatial.route_defined",
    "spatial.route_confirmed",
    "spatial.zone_defined",
    "spatial.check_recorded",
    "spatial.migrated", "fact.accepted", "fact.proposal_disposed", "consumer.classified", "view.issued", "governed_reads.migrated", "calculator.registered", "calculator.version_published", "calculator.submitted_for_review", "calculator.qualified", "calculator.deprecated", "calculator.withdrawn", "calculator.adopted", "calculator.adoption_declined", "calculator.adoption_review_opened", "calculator.withdrawal_propagated", "calculator.qualification_evidence_captured", "calculator_qualification.migrated", "cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external",
})

V3_DEFAULT_LAYERS = [
    "regulation",
    "codes_and_standards",
    "company_standards",
    "project_basis_of_design",
    "discipline_criteria",
]

V3_DEFAULT_FLOOR_LAYERS = frozenset({"regulation", "codes_and_standards"})


def is_v3_store(st=None, mdoc=None):
    """Return True when the store has opted into v3 rules (schema_version >= 3.0 or v3_enabled)."""
    if isinstance(mdoc, dict):
        sv = str(mdoc.get("schema_version") or "").strip()
        if sv.startswith("3."):
            return True
        if mdoc.get("v3_enabled") is True:
            return True
    if isinstance(st, dict):
        pol = st.get("policy") if isinstance(st.get("policy"), dict) else {}
        if pol.get("v3_enabled") is True:
            return True
        meta = st.get("v3_meta") if isinstance(st.get("v3_meta"), dict) else {}
        if meta.get("enabled") is True:
            return True
    return False


def extend_v3_authority_table(tbl, make_rule, all_scopes):
    """Populate AUTHORITY_TABLE entries for all v3 Slice 1 event types (fail-closed)."""
    tbl[("baseline.signed", "store")] = make_rule(principal="token_bound_human")
    tbl[("fact.merged", "store")] = make_rule(principal="any")
    tbl[("source.diff_recorded", "store")] = make_rule(principal="any")
    tbl[("source.section_dispositioned", "store")] = make_rule(principal="token_bound_human")
    tbl[("source.uncovered_change_dispositioned", "store")] = make_rule(principal="any")
    tbl[("connectivity.linked", "store")] = make_rule(principal="any")
    tbl[("connectivity.unlinked", "store")] = make_rule(principal="any")
    tbl[("layout.updated", "store")] = make_rule(principal="any")
    tbl[("milestone.labeled", "store")] = make_rule(principal="token_bound_human")
    tbl[("pid.removed", "store")] = make_rule(principal="any")
    tbl[("stage.transitioned", "store")] = make_rule(principal="token_bound_human")
    tbl[("option_set.down_selected", "store")] = make_rule(principal="token_bound_human")
    tbl[("asset.renamed", "store")] = make_rule(principal="any")
    tbl[("asset.replaced", "store")] = make_rule(principal="any")
    tbl[("asset.rerated", "store")] = make_rule(principal="any")
    tbl[("asset.decommissioned", "store")] = make_rule(principal="any")
    tbl[("finding.opened", "store")] = make_rule(principal="any")
    tbl[("finding.fix_submitted", "store")] = make_rule(principal="any")
    tbl[("finding.accepted", "store")] = make_rule(principal="token_bound_human")
    tbl[("approval.dispositioned", "store")] = make_rule(principal="token_bound_human")
    tbl[("change_order.opened", "store")] = make_rule(principal="any")
    tbl[("change_order.approved", "store")] = make_rule(principal="token_bound_human")
    tbl[("external_system.registered", "store")] = make_rule(principal="token_bound_human")
    tbl[("external_model.registered", "store")] = make_rule(principal="any")
    tbl[("external_model.pushed", "store")] = make_rule(principal="any")
    tbl[("external_model.pulled", "store")] = make_rule(principal="any")
    tbl[("cad.geometry_updated", "store")] = make_rule(principal="any")
    tbl[("import_debt.opened", "store")] = make_rule(principal="any")
    tbl[("import_debt.reconciled", "store")] = make_rule(principal="any")
    tbl[("spatial.frame_defined", "store")] = make_rule(principal="any")
    tbl[("spatial.gravity_set", "store")] = make_rule(principal="any")
    tbl[("spatial.equipment_placed", "store")] = make_rule(principal="any")
    tbl[("spatial.nozzle_placed", "store")] = make_rule(principal="any")
    tbl[("spatial.route_defined", "store")] = make_rule(principal="any")
    tbl[("spatial.route_confirmed", "store")] = make_rule(principal="any")
    tbl[("spatial.zone_defined", "store")] = make_rule(principal="any")
    tbl[("spatial.check_recorded", "store")] = make_rule(principal="any")
    tbl[("spatial.migrated", "store")] = make_rule(principal="any")
    tbl[("fact.accepted", "store")] = make_rule(principal="token_bound_human")
    tbl[("fact.proposal_disposed", "store")] = make_rule(principal="any")
    tbl[("consumer.classified", "store")] = make_rule(principal="any")
    tbl[("view.issued", "store")] = make_rule(principal="token_bound_human")
    tbl[("governed_reads.migrated", "store")] = make_rule(principal="any"); [tbl.__setitem__((t, "store"), make_rule(principal="any")) for t in ("cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external")]
    for _ct in ("calculator.registered", "calculator.version_published", "calculator.submitted_for_review", "calculator.adoption_review_opened", "calculator.withdrawal_propagated", "calculator.qualification_evidence_captured", "calculator_qualification.migrated", "cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external"):
        tbl[(_ct, "store")] = make_rule(principal="any")
    for _ct in ("calculator.qualified", "calculator.deprecated", "calculator.withdrawn", "calculator.adopted", "calculator.adoption_declined"):
        tbl[(_ct, "store")] = make_rule(principal="token_bound_human")
    for kind in all_scopes:
        tbl[("requirement.agreed", kind)] = make_rule(principal="token_bound_human")
        tbl[("requirement.deleted", kind)] = make_rule(principal="token_bound_human")
        tbl[("requirement.clause_moved", kind)] = make_rule(principal="any")


def _prov(ev):
    return {
        "role": ev.get("role"),
        "actor": ev.get("actor"),
        "timestamp": ev.get("timestamp"),
        "rationale": ev.get("rationale"),
        "evidence": copy.deepcopy(ev.get("evidence") or []),
    }


def apply_v3_event(st, ev):
    """Apply a v3 Slice 1 event to state dict in-place. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "requirement.agreed":
        ent = st.get("entities", {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            st["errors"].append(f"{ev.get('event_id')}: requirement.agreed targets unknown requirement '{sid}'")
            return True
        ent.setdefault("data", {})["lifecycle_state"] = "agreed"
        ent["data"]["agreed_by"] = ev.get("actor")
        ent["data"]["agreed_at"] = ev.get("timestamp")
        ent["data"]["agreed_event_id"] = ev.get("event_id")
        if p.get("client_ref"):
            ent["data"]["client_agreement_ref"] = p["client_ref"]
        ent["history"].append(ev["event_id"])
        st.setdefault("v3_req_agreements", {})[sid] = {
            "event_id": ev["event_id"],
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
        }
        return True

    if t == "requirement.deleted":
        ent = st.get("entities", {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            st["errors"].append(f"{ev.get('event_id')}: requirement.deleted targets unknown requirement '{sid}'")
            return True
        reason = str(p.get("reason") or ev.get("rationale") or "").strip()
        if not reason:
            st["errors"].append(f"{ev.get('event_id')}: requirement.deleted requires a non-empty reason")
            return True
        ent.setdefault("data", {})["lifecycle_state"] = "deleted"
        ent["data"]["deleted"] = True
        ent["data"]["tombstone"] = {
            "reason": reason,
            "deleted_by": ev.get("actor"),
            "deleted_at": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "superseded_by": p.get("superseded_by"),
            "change_request": p.get("change_request"),
        }
        ent["history"].append(ev["event_id"])
        return True

    if t == "baseline.signed":
        bl = st.get("baselines", {}).get(sid)
        if not bl:
            st["errors"].append(f"{ev.get('event_id')}: baseline.signed for unknown baseline '{sid}'")
            return True
        party = str(p.get("party") or ev.get("party") or "").strip()
        sig_hash = str(p.get("state_hash") or bl.get("state_hash") or "").strip()
        sigs = bl.setdefault("signatures", {})
        sigs[party] = {
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "party": party,
            "state_hash": sig_hash,
            "manifest_hash": p.get("manifest_hash"),
            "timestamp": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "rationale": ev.get("rationale"),
        }
        req_parties = list(bl.get("required_parties") or [])
        if req_parties and all(
            rp in sigs and sigs[rp].get("state_hash") == bl.get("state_hash")
            for rp in req_parties
        ):
            bl["freeze_state"] = "frozen"
        return True

    if t == "fact.merged":
        canon = p.get("canonical") if isinstance(p.get("canonical"), dict) else {}
        c_ent_id = canon.get("entity")
        c_field = canon.get("field")
        c_stage = canon.get("stage")
        dups = p.get("merged_from") if isinstance(p.get("merged_from"), list) else []
        ents = st.get("entities", {})
        if not c_ent_id or c_ent_id not in ents or not c_field:
            st["errors"].append(f"{ev.get('event_id')}: fact.merged invalid canonical target {canon!r}")
            return True
        ref_obj = {"$fact_ref": {"entity": c_ent_id, "field": c_field}}
        if c_stage:
            ref_obj["$fact_ref"]["stage"] = c_stage
        for item in dups:
            if not isinstance(item, dict):
                continue
            eid = item.get("entity")
            fld = item.get("field") or c_field
            if eid in ents and eid != c_ent_id:
                e = ents[eid]
                e["version"] = e.get("version", 1) + 1
                e.setdefault("data", {})[fld] = copy.deepcopy(ref_obj)
                e["history"].append(ev["event_id"])
                e.setdefault("versions", {})[str(e["version"])] = {
                    "version": e["version"],
                    "status": e.get("status", "Preliminary"),
                    "data": copy.deepcopy(e["data"]),
                    "title": e.get("title"),
                    "refs": list(e.get("refs") or []),
                    "tags": list(e.get("tags") or []),
                    "provenance": _prov(ev),
                    "event_id": ev["event_id"],
                }
        st.setdefault("fact_merges", []).append({
            "event_id": ev["event_id"],
            "canonical": copy.deepcopy(canon),
            "merged_from": copy.deepcopy(dups),
            "merged_by": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
        })
        return True

    if t == "requirement.clause_moved":
        ent = st.get("entities", {}).get(sid)
        if not ent or ent.get("kind") != "requirement":
            st["errors"].append(f"{ev.get('event_id')}: requirement.clause_moved targets unknown requirement '{sid}'")
            return True
        ucp = p.get("clause_pointer") or p.get("updated_clause_pointer")
        if not isinstance(ucp, dict):
            st["errors"].append(f"{ev.get('event_id')}: requirement.clause_moved missing clause_pointer")
            return True
        ent.setdefault("data", {})["clause_pointer"] = copy.deepcopy(ucp)
        ent["history"].append(ev["event_id"])
        return True

    if t == "source.uncovered_change_dispositioned":
        cid = str(p.get("change_id") or "").strip()
        disp = str(p.get("disposition") or "").strip()
        doc_id = p.get("doc_id") or sid
        entry = {
            "change_id": cid,
            "doc_id": doc_id,
            "from_rev": p.get("from_rev"),
            "to_rev": p.get("to_rev"),
            "disposition": disp,
            "req_id": p.get("req_id"),
            "status": "dispositioned",
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
            "event_id": ev.get("event_id"),
        }
        st.setdefault("uncovered_change_dispositions", {})[cid] = entry
        uc_map = st.setdefault("uncovered_changes", {})
        if cid in uc_map:
            uc_map[cid] = {**uc_map[cid], **entry}
        return True

    if t == "source.section_dispositioned":
        doc_id = p.get("doc_id") or sid
        rev = str(p.get("revision") or "").strip()
        sec = str(p.get("section") or "").strip()
        disp = str(p.get("disposition") or "non_normative_section").strip()
        st.setdefault("section_dispositions", {}).setdefault(doc_id, {}).setdefault(rev, {})[sec] = {
            "disposition": disp,
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
            "event_id": ev.get("event_id"),
        }
        return True

    if t == "source.diff_recorded":
        rec = {
            "event_id": ev["event_id"],
            "doc_id": p.get("doc_id") or sid,
            "from_rev": p.get("from_rev"),
            "to_rev": p.get("to_rev"),
            "clause_changes": copy.deepcopy(p.get("clause_changes") or []),
            "uncovered_changes": copy.deepcopy(p.get("uncovered_changes") or []),
            "changed_requirements": copy.deepcopy(p.get("changed_requirements") or []),
            "deleted_clauses": copy.deepcopy(p.get("deleted_clauses") or []),
            "uncovered_clauses": copy.deepcopy(p.get("uncovered_clauses") or []),
            "potential_change_orders": copy.deepcopy(p.get("potential_change_orders") or []),
            "moved_clauses": copy.deepcopy(p.get("moved_clauses") or []),
            "clarification_query_updates": copy.deepcopy(p.get("clarification_query_updates") or []),
            "suspect_proofs": copy.deepcopy(p.get("suspect_proofs") or []),
            "cosmetic_edits": copy.deepcopy(p.get("cosmetic_edits") or []),
            "timestamp": ev.get("timestamp"),
            "actor": ev.get("actor"),
        }
        st.setdefault("source_diffs", []).append(rec)
        uc_map = st.setdefault("uncovered_changes", {})
        disps = st.get("uncovered_change_dispositions") or {}
        for uc in rec["uncovered_changes"]:
            if not isinstance(uc, dict) or not uc.get("change_id"):
                continue
            cid = uc["change_id"]
            if cid in disps:
                uc_map[cid] = {**copy.deepcopy(uc), **copy.deepcopy(disps[cid]), "status": "dispositioned"}
            else:
                uc_map[cid] = {
                    **copy.deepcopy(uc),
                    "doc_id": uc.get("doc_id") or rec["doc_id"],
                    "from_rev": uc.get("from_rev") or rec["from_rev"],
                    "to_rev": uc.get("to_rev") or rec["to_rev"],
                    "status": "open",
                    "diff_event_id": ev["event_id"],
                }
        # Apply flags to affected requirements & selective suspect markers on bound proofs
        ents = st.get("entities", {})
        for ch in rec["changed_requirements"]:
            rid = ch.get("req_id")
            if rid in ents:
                flags = ents[rid].setdefault("data", {}).setdefault("v3_flags", [])
                if "source_changed" not in flags:
                    flags.append("source_changed")
                if ch.get("potential_change_order") and "potential_change_order" not in flags:
                    flags.append("potential_change_order")
        for dl in rec["deleted_clauses"]:
            rid = dl.get("req_id")
            if rid in ents:
                flags = ents[rid].setdefault("data", {}).setdefault("v3_flags", [])
                if "proposed_deletion" not in flags:
                    flags.append("proposed_deletion")
                if dl.get("potential_change_order") and "potential_change_order" not in flags:
                    flags.append("potential_change_order")
        for mv in rec["moved_clauses"]:
            rid = mv.get("req_id")
            ucp = mv.get("updated_clause_pointer")
            if rid in ents and isinstance(ucp, dict):
                ents[rid].setdefault("data", {})["clause_pointer"] = copy.deepcopy(ucp)
                ents[rid]["history"].append(ev["event_id"])
        for cqu in rec["clarification_query_updates"]:
            qid = cqu.get("query_id")
            if qid in ents and ents[qid].get("kind") == "clarification_query":
                qd = ents[qid].setdefault("data", {})
                flags = qd.setdefault("v3_flags", [])
                if cqu.get("action") == "propose_close_clarification_query":
                    if "proposed_closure" not in flags:
                        flags.append("proposed_closure")
                    qd["proposed_resolution"] = copy.deepcopy(cqu)
                elif "source_changed" not in flags:
                    flags.append("source_changed")
        sus_ids = {sp.get("proof_event_id") or sp.get("vv_id") for sp in rec["suspect_proofs"] if isinstance(sp, dict)}
        for ent in ents.values():
            for vv in (ent.get("vv_results") or {}).values():
                if vv.get("event_id") in sus_ids:
                    vv["v3_suspect"] = True
                    vv["v3_suspect_reason"] = f"source_diff:{rec['doc_id']}:{rec['from_rev']}->{rec['to_rev']}"
        return True

    if t == "connectivity.linked":
        cid = str(p.get("conn_id") or sid or "").strip()
        if not cid:
            st["errors"].append(f"{ev.get('event_id')}: connectivity.linked missing conn_id")
            return True
        rec = copy.deepcopy(p)
        rec["conn_id"] = cid
        rec["event_id"] = ev.get("event_id")
        rec["provenance"] = _prov(ev)
        st.setdefault("v3_connections", {})[cid] = rec
        return True

    if t == "connectivity.unlinked":
        cid = str(p.get("conn_id") or sid or "").strip()
        st.setdefault("v3_connections", {}).pop(cid, None)
        return True

    if t == "layout.updated":
        sheet_id = str(p.get("sheet_id") or "").strip()
        if not sheet_id:
            st["errors"].append(f"{ev.get('event_id')}: layout.updated missing sheet_id")
            return True
        lay = st.setdefault("v3_layout_hints", {}).setdefault(sheet_id, {
            "sheet_id": sheet_id,
            "sheet_width": 1200,
            "sheet_height": 800,
            "margin": 40,
            "objects": {},
            "routes": {},
        })
        for k in ("sheet_width", "sheet_height", "margin"):
            if p.get(k) is not None:
                lay[k] = int(p[k])
        if isinstance(p.get("objects"), dict):
            for oid, hint in p["objects"].items():
                lay.setdefault("objects", {})[oid] = copy.deepcopy(hint)
        if isinstance(p.get("routes"), dict):
            for lid, rhint in p["routes"].items():
                lay.setdefault("routes", {})[lid] = copy.deepcopy(rhint)
        for oid in (p.get("remove_objects") or []):
            lay.setdefault("objects", {}).pop(oid, None)
        for lid in (p.get("remove_routes") or []):
            lay.setdefault("routes", {}).pop(lid, None)
        lay["last_event_id"] = ev.get("event_id")
        return True

    if t == "milestone.labeled":
        label = str(p.get("label") or "").strip()
        if not label:
            st["errors"].append(f"{ev.get('event_id')}: milestone.labeled missing label")
            return True
        st.setdefault("v3_milestones", {})[label] = {
            "label": label,
            "baseline_id": p.get("baseline_id"),
            "event_seq": int(p.get("event_seq") or st.get("event_count", 0)),
            "labeled_seq": int(ev.get("seq") or st.get("event_count", 0)),
            "state_hash": p.get("state_hash"),
            "event_id": ev.get("event_id"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
        }
        return True

    if t == "pid.removed":
        ents = st.setdefault("entities", {})
        if sid not in ents:
            st["errors"].append(f"{ev.get('event_id')}: pid.removed targets unknown entity {sid}")
            return True
        e = ents[sid]
        ver = int(e.get("version") or 1) + 1
        data = copy.deepcopy(e.get("data") or {})
        data["deleted"] = True
        data["removed_at"] = ev.get("timestamp")
        data["removed_event_id"] = ev.get("event_id")
        data["removal_reason"] = p.get("reason") or ev.get("rationale") or ""
        if data.get("asset_id"):
            st.setdefault("v3_retired_asset_ids", []).append(str(data["asset_id"]))
        st.setdefault("v3_removed_pid_ids", []).append(sid)
        snap = {
            "version": ver,
            "status": ev.get("status", e.get("status", "Preliminary")),
            "data": copy.deepcopy(data),
            "title": e.get("title"),
            "refs": list(e.get("refs") or []),
            "tags": list(e.get("tags") or []),
            "provenance": {
                "event_id": ev.get("event_id"),
                "role": ev.get("role"),
                "actor": ev.get("actor"),
                "timestamp": ev.get("timestamp"),
                "rationale": ev.get("rationale"),
                "evidence": ev.get("evidence") or [],
            },
            "event_id": ev.get("event_id"),
        }
        e["version"] = ver
        e["status"] = snap["status"]
        e["data"] = data
        e["provenance"] = snap["provenance"]
        e.setdefault("history", []).append(ev.get("event_id"))
        e.setdefault("versions", {})[str(ver)] = snap
        for lay in (st.get("v3_layout_hints") or {}).values():
            if isinstance(lay, dict):
                (lay.get("objects") or {}).pop(sid, None)
                (lay.get("routes") or {}).pop(sid, None)
        return True

    if t in ("stage.transitioned", "option_set.down_selected"):
        from .lifecycle_v3 import apply_lifecycle_event
        return apply_lifecycle_event(st, ev)
    if t in ("asset.renamed", "asset.replaced", "asset.rerated", "asset.decommissioned"):
        from .asset_lineage import apply_asset_event
        from .handover_v3 import record_change_order_linkage
        ok = apply_asset_event(st, ev)
        if ok:
            record_change_order_linkage(st, ev)
            from .external_models_v3 import propagate_external_model_suspect
            propagate_external_model_suspect(st, ev)
            if t == "asset.replaced":
                from .spatial_v3 import flag_equipment_spatial_on_replace
                flag_equipment_spatial_on_replace(st, sid, ev.get("event_id"))
        return ok
    if t in ("finding.opened", "finding.fix_submitted", "finding.accepted"):
        from .findings_v3 import apply_finding_event
        return apply_finding_event(st, ev)
    if t == "approval.dispositioned":
        from .approvals_v3 import apply_approval_event
        return apply_approval_event(st, ev)
    if t in ("change_order.opened", "change_order.approved"):
        from .handover_v3 import apply_handover_co_event
        return apply_handover_co_event(st, ev)
    if t in ("external_system.registered", "cad.geometry_updated"):
        from .external_systems_v3 import apply_external_system_event
        from .external_models_v3 import propagate_external_model_suspect
        ok = apply_external_system_event(st, ev)
        if ok and t == "cad.geometry_updated":
            propagate_external_model_suspect(st, ev)
        return ok
    if t in ("external_model.registered", "external_model.pushed", "external_model.pulled"):
        from .external_models_v3 import apply_external_model_event
        return apply_external_model_event(st, ev)
    if t in ("import_debt.opened", "import_debt.reconciled"):
        from .roundtrip_v3 import apply_import_debt_event
        return apply_import_debt_event(st, ev)
    if t and t.startswith("spatial."):
        from .spatial_v3 import apply_spatial_event
        return apply_spatial_event(st, ev)
    if t in ("fact.accepted", "fact.proposal_disposed", "consumer.classified", "view.issued", "governed_reads.migrated", "calculator.registered", "calculator.version_published", "calculator.submitted_for_review", "calculator.qualified", "calculator.deprecated", "calculator.withdrawn", "calculator.adopted", "calculator.adoption_declined", "calculator.adoption_review_opened", "calculator.withdrawal_propagated", "calculator.qualification_evidence_captured", "calculator_qualification.migrated", "cases.migrated", "case.defined", "case.override_updated", "case.activated", "case.retired", "case.reactivated", "case_set.defined", "case_set.updated", "case.not_applicable_declared", "calc.case_run_recorded", "store.test_mode_declared", "store.experimental_enabled", "view.exported_external"):
        return True
    return False


def apply_v3_post_event(st, ev):
    """Enrich v2 events with v3 metadata during replay (baselines, evidence suspect propagation)."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t == "baseline.created":
        bl = st.get("baselines", {}).get(sid)
        if bl is not None:
            if p.get("freeze_kind"):
                bl["freeze_kind"] = p["freeze_kind"]
            if p.get("required_parties"):
                bl["required_parties"] = list(p["required_parties"])
                bl.setdefault("signatures", {})
                bl["freeze_state"] = "pending_signatures"
            else:
                bl.setdefault("freeze_state", "frozen")
            if p.get("bound_sources"):
                bl["bound_sources"] = copy.deepcopy(p["bound_sources"])
            if p.get("rendered_deliverables"):
                bl["rendered_deliverables"] = copy.deepcopy(p["rendered_deliverables"])
    elif t in ("entity.created", "requirement.defined"):
        from .approvals_v3 import apply_approval_post_event
        from .asset_lineage import apply_asset_evidence_post_event
        from .handover_v3 import record_change_order_linkage
        apply_asset_evidence_post_event(st, ev)
        apply_approval_post_event(st, ev)
        record_change_order_linkage(st, ev)
    elif t == "entity.revised":
        from .approvals_v3 import evaluate_approvals_for_entity_change
        from .handover_v3 import record_change_order_linkage
        evaluate_approvals_for_entity_change(st, sid, ev)
        record_change_order_linkage(st, ev)
        from .external_models_v3 import propagate_external_model_suspect
        propagate_external_model_suspect(st, ev)
        # Propagate suspect to any evidence entity whose version-bound fields were modified
        changed_fields = set((p.get("data") or {}).keys())
        if changed_fields:
            for eid, ent in st.get("entities", {}).items():
                if ent.get("kind") != "evidence":
                    continue
                edata = ent.get("data") or {}
                if edata.get("state") in ("superseded", "revoked"):
                    continue
                for b in (edata.get("bindings") or []):
                    if not isinstance(b, dict):
                        continue
                    if b.get("kind") == "entity_version" and b.get("entity_id") == sid:
                        bfields = set(b.get("fields") or [])
                        if not bfields or (bfields & changed_fields):
                            edata = copy.deepcopy(edata)
                            ent["data"] = edata
                            edata["state"] = "suspect"
                            edata["suspect_reason"] = f"bound entity {sid} revised ({ev.get('event_id')})"
                            for ent2 in st.get("entities", {}).values():
                                for vv in (ent2.get("vv_results") or {}).values():
                                    ev_refs = [x.get("ref") if isinstance(x, dict) else x for x in (vv.get("evidence") or [])]
                                    if eid in ev_refs:
                                        vv["v3_suspect"] = True
                                        vv["v3_suspect_reason"] = f"bound evidence {eid} became suspect"


def clause_pointer_relations(data, target_set):
    """Return list of 'clause_pointer:<doc_id>[@<rev>]' relation strings for any clause_pointer citing target_set."""
    if not isinstance(data, dict) or not target_set:
        return []
    rels = []
    for key in ("clause_pointer", "conflicting_clause_pointer"):
        cp = data.get(key)
        if isinstance(cp, dict) and cp.get("doc_id") in target_set:
            rev_s = f"@{cp['revision']}" if cp.get("revision") else ""
            rels.append(f"clause_pointer:{cp['doc_id']}{rev_s}")
    return rels
