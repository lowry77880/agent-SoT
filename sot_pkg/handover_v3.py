"""v3 Phase 3 contractual handover freeze, post-freeze change-order gate, and PCO tracking (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .approvals_v3 import unsettled_approvals
from .asset_lineage import incomplete_decommissioned_assets, missing_replacement_certs
from .core import SotError
from .findings_v3 import open_findings
from .roundtrip_v3 import open_import_debt
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .stages import is_stage_envelope
from .v3_registry import is_v3_store

FREEZE_LOCK_KINDS = frozenset({"handover_freeze", "contract_freeze"})

# Engineering mutation events blocked after a handover_freeze / contract_freeze without an approved change_order.
POST_FREEZE_GATED_EVENTS = frozenset({
    "entity.created",
    "entity.revised",
    "requirement.defined",
    "requirement.agreed",
    "requirement.deleted",
    "asset.renamed",
    "asset.replaced",
    "asset.rerated",
    "asset.decommissioned",
    "cad.geometry_updated",
    "connectivity.linked",
    "connectivity.unlinked",
    "pid.removed",
    "spatial.frame_defined",
    "spatial.gravity_set",
    "spatial.equipment_placed",
    "spatial.nozzle_placed",
    "spatial.route_defined",
    "spatial.route_confirmed",
    "spatial.zone_defined",
    "fact.merged",
    "option_set.down_selected",
    "external_model.pulled",
    "requirement.clause_moved",
    "layout.updated",
})

# Entity kinds that represent governance, evidence, operational findings, or controlled source revisions
# and may be created or updated post-freeze without a change order (e.g. registering a client Rev B for source diff).
POST_FREEZE_EXEMPT_KINDS = frozenset({
    "change_order",
    "change_request",
    "finding",
    "evidence",
    "document",
    "clarification_query",
    "approval",
    "issue",
})

OPERATIONAL_READING_KEYS = frozenset({
    "as_operated_readings",
    "operating_readings",
    "operational_readings",
    "operational_log",
    "operating_history",
})


def extract_change_order_id(ev):
    """Extract a referenced change_order ID from payload or top-level event fields."""
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    for candidate in (
        p.get("change_order"),
        p.get("change_request_ref"),
        p.get("change_request"),
        ev.get("change_order"),
        ev.get("change_request_ref"),
        ev.get("change_request"),
    ):
        s = str(candidate or "").strip()
        if s:
            return s
    return ""


def _is_as_operated_only_revision(ev, sim_ents):
    """Return True if an entity.revised event only records additive as_operated operational data."""
    if ev.get("type") != "entity.revised":
        return False
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if str(p.get("stage") or "").strip().lower() == "as_operated":
        return True
    data = p.get("data")
    if not isinstance(data, dict) or not data:
        return False
    existing = (sim_ents.get(ev.get("subject")) or {}).get("data") or {}
    for k, v in data.items():
        if k in OPERATIONAL_READING_KEYS:
            continue
        if is_stage_envelope(v):
            new_stages = v.get("stages") or {}
            old_v = existing.get(k)
            old_stages = (old_v.get("stages") or {}) if is_stage_envelope(old_v) else {}
            changed_stages = [
                sk for sk, sv in new_stages.items()
                if old_stages.get(sk) != sv
            ]
            removed_stages = [sk for sk in old_stages if sk not in new_stages]
            if removed_stages:
                return False
            if not changed_stages or all(sk == "as_operated" for sk in changed_stages):
                # Do not allow silently changing governing away from design/as_built without CO
                old_gov = old_v.get("governing") if is_stage_envelope(old_v) else None
                new_gov = v.get("governing")
                if old_gov and new_gov and new_gov != old_gov and new_gov != "as_operated":
                    return False
                continue
            return False
        return False
    return True


def active_frozen_baselines(st):
    """Return list of active frozen handover / contract_freeze baseline dicts."""
    from .post_handover import is_handover_baseline_signed
    out = []
    for bid, bl in sorted((st.get("baselines") or {}).items()):
        if not isinstance(bl, dict):
            continue
        fk = str(bl.get("freeze_kind") or "").lower()
        _cc = bl.get("change_control")
        _cc_mode = str(_cc.get("mode") if isinstance(_cc, dict) else (_cc or "")).lower()
        if _cc_mode == "off":
            continue
        if bl.get("freeze_state") == "frozen" and (
            fk == "handover_freeze" or (fk == "contract_freeze" and bool(bl.get("signatures")))
        ):
            out.append({"baseline_id": bid, **bl})
        elif fk == "handover" and (_cc_mode == "enforce" or is_handover_baseline_signed(bl)):
            out.append({"baseline_id": bid, **bl})
    return out


def check_handover_and_co_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for handover/decommissioning freeze readiness, post-freeze CO guard, and change_order events."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = _lazy_copy(base_st.get("entities") or {})
    frozen_bls = active_frozen_baselines(base_st)

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        from .signoff_registry import is_effective_human_principal
        is_human = is_effective_human_principal(base_st, ev)

        if t == "change_order.opened":
            if sid in sim_ents:
                raise SotError(f"[INV-06.duplicate_change_order] change_order '{sid}' already exists")
            title = str(p.get("title") or "").strip()
            if not title:
                raise SotError(f"[INV-06.missing_co_title] change_order.opened on '{sid}' requires a non-empty title")
            bl_id = str(p.get("baseline_id") or "").strip()
            if bl_id and bl_id not in (base_st.get("baselines") or {}):
                raise SotError(f"[INV-06.unknown_baseline] change_order '{sid}' references unknown baseline '{bl_id}'")
            req_parties = [str(x).strip() for x in (p.get("required_parties") or []) if str(x).strip()]
            sim_ents[sid] = {
                "id": sid,
                "kind": "change_order",
                "data": {
                    "status": str(p.get("status") or "potential"), "baseline_id": bl_id, "title": title,
                    "required_parties": req_parties, "approvals_by_party": {},
                },
            }
            continue

        if t == "change_order.approved":
            if not is_human:
                raise SotError(
                    f"[INV-06.human_co_approval_required] change_order.approved on '{sid}' "
                    "requires a token-bound human principal"
                )
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "change_order":
                raise SotError(f"[INV-06.unknown_change_order] change_order.approved targets unknown change_order '{sid}'")
            cdata = ent.setdefault("data", {})
            party_key = str(p.get("party") or ev.get("party") or ev.get("actor") or "").strip()
            abp = dict(cdata.get("approvals_by_party") or {})
            req_p = list(cdata.get("required_parties") or [])
            if party_key and party_key in abp:
                raise SotError(f"[INV-06.already_approved] change_order '{sid}' was already approved by '{party_key}'")
            if not req_p and cdata.get("status") == "approved" and not party_key:
                raise SotError(f"[INV-06.already_approved] change_order '{sid}' is already approved")
            if party_key:
                abp[party_key] = {"actor": ev.get("actor"), "event_id": ev.get("event_id")}
            cdata["approvals_by_party"] = abp
            if not req_p or all(rp in abp for rp in req_p):
                cdata["status"] = "approved"
            else:
                cdata["status"] = "pending_approvals"
            continue

        if t == "baseline.created":
            fk = str(p.get("freeze_kind") or "").strip().lower()
            if fk in ("handover", "handover_freeze"):
                _bcc = p.get("change_control")
                _bcc_mode = str(_bcc.get("mode") if isinstance(_bcc, dict) else (_bcc or "")).strip().lower()
                if _bcc_mode == "off":
                    _off_rat = str((_bcc.get("off_rationale") if isinstance(_bcc, dict) else "") or ev.get("rationale") or "").strip()
                    if not _off_rat:
                        raise SotError(
                            f"[INV-06.handover_change_control_off_requires_rationale] "
                            f"handover baseline '{sid}' with change_control='off' requires a non-empty rationale"
                        )
            if fk in FREEZE_LOCK_KINDS:
                from .spatial_migrate import _parse_clash_finding_meta
                of = [
                    x for x in open_findings({"entities": sim_ents})
                    if not _parse_clash_finding_meta(x["finding_id"], (sim_ents.get(x["finding_id"]) or {}).get("data") or {})[0]
                ]
                if of:
                    ids = ", ".join(x["finding_id"] for x in of[:5])
                    raise SotError(
                        f"[INV-09.open_findings_block_freeze] {fk} '{sid}' blocked: "
                        f"{len(of)} unaccepted finding(s) remain ({ids})"
                    )
                ua = unsettled_approvals({"entities": sim_ents})
                if ua:
                    ids = ", ".join(x["approval_id"] for x in ua[:5])
                    raise SotError(
                        f"[INV-09.unsettled_approvals_block_freeze] {fk} '{sid}' blocked: "
                        f"{len(ua)} unsettled approval(s) remain ({ids})"
                    )
                mc = missing_replacement_certs({"entities": sim_ents})
                if mc:
                    ids = ", ".join(f"{x['entity_id']}({x['serial_number']})" for x in mc[:5])
                    raise SotError(
                        f"[INV-08.missing_replacement_certs_block_freeze] {fk} '{sid}' blocked: "
                        f"replacement serial(s) missing certificates ({ids})"
                    )
                from .spatial_checks import open_clash_blockers
                clashes = open_clash_blockers({
                    "entities": sim_ents,
                    "policy": base_st.get("policy") or {},
                    "waivers": base_st.get("waivers") or {},
                    "v3_spatial": base_st.get("v3_spatial") or {},
                    "v3_connections": base_st.get("v3_connections") or {},
                })
                if clashes:
                    ids = ", ".join(x["id"] for x in clashes[:5])
                    raise SotError(
                        f"[INV-21.clash_blocks_handover] {fk} '{sid}' blocked: "
                        f"{len(clashes)} unaccepted/unwaived spatial clash(es) remain ({ids})"
                    )
                debts = open_import_debt({"entities": sim_ents})
                if debts:
                    ids = ", ".join(x["id"] for x in debts[:5])
                    raise SotError(
                        f"[INV-09.open_import_debt_blocks_freeze] {fk} '{sid}' blocked: "
                        f"{len(debts)} open import_debt item(s) remain ({ids})"
                    )
            elif fk == "decommissioning_freeze":
                inc = incomplete_decommissioned_assets({"entities": sim_ents})
                if inc:
                    ids = ", ".join(f"{x['entity_id']}[{','.join(x['missing'])}]" for x in inc[:5])
                    raise SotError(
                        f"[INV-08.incomplete_decommissioning_blocks_freeze] decommissioning_freeze '{sid}' blocked: "
                        f"left-in-place asset(s) missing required records ({ids})"
                    )
            continue

        # Post-freeze guard on engineering baseline mutations.
        # Documented rule:
        #   - Additive governance/evidence/finding/source-document records (POST_FREEZE_EXEMPT_KINDS)
        #     and as_operated-only operational readings are allowed without a CO.
        #   - Engineering baseline mutations (design/as_built/P&ID/requirements/assets) require an approved CO.
        if frozen_bls and t in POST_FREEZE_GATED_EVENTS:
            existing_kind = (sim_ents.get(sid) or {}).get("kind")
            eff_kind = p.get("kind") or existing_kind
            if t in ("entity.created", "entity.revised") and eff_kind in POST_FREEZE_EXEMPT_KINDS:
                if t == "entity.created":
                    sim_ents[sid] = {"id": sid, "kind": eff_kind, "data": copy.deepcopy(p.get("data") or {})}
                elif sid in sim_ents:
                    sim_ents[sid].setdefault("data", {}).update(copy.deepcopy(p.get("data") or {}))
                continue
            if _is_as_operated_only_revision(ev, sim_ents):
                if sid in sim_ents:
                    sim_ents[sid].setdefault("data", {}).update(copy.deepcopy(p.get("data") or {}))
                continue
            co_id = extract_change_order_id(ev)
            co_ent = sim_ents.get(co_id) if co_id else None
            if not co_ent or co_ent.get("kind") != "change_order" or (co_ent.get("data") or {}).get("status") != "approved":
                bl_names = ", ".join(b["baseline_id"] for b in frozen_bls)
                raise SotError(
                    f"[INV-06.frozen_store_requires_change_order] store is frozen by {bl_names}; "
                    f"event '{t}' on '{sid}' requires an approved change_order"
                )
            if t == "entity.created":
                sim_ents[sid] = {"id": sid, "kind": eff_kind, "data": copy.deepcopy(p.get("data") or {})}
            elif t == "entity.revised" and sid in sim_ents:
                sim_ents[sid].setdefault("data", {}).update(copy.deepcopy(p.get("data") or {}))
        else:
            if t == "entity.created":
                sim_ents[sid] = {"id": sid, "kind": p.get("kind"), "data": copy.deepcopy(p.get("data") or {})}
            elif t == "entity.revised" and sid in sim_ents:
                sim_ents[sid].setdefault("data", {}).update(copy.deepcopy(p.get("data") or {}))
        if t and t.startswith("spatial."):
            if t == "spatial.route_confirmed" and sid not in sim_ents:
                continue  # The spatial commit gate reports INV-20.unknown_entity.
            try:
                from .spatial_v3 import apply_spatial_event
                apply_spatial_event({"entities": sim_ents, "v3_spatial": _lazy_copy(base_st.get("v3_spatial") or {})}, ev)
            except SotError:
                pass


def record_change_order_linkage(st, ev):
    """Record CO linkage on state, on the change_order entity, and on the target entity's latest version snapshot."""
    co_id = extract_change_order_id(ev)
    if not co_id:
        return
    ents = st.get("entities") or {}
    co_ent = ents.get(co_id)
    if not co_ent or co_ent.get("kind") != "change_order":
        return
    ev_id = ev.get("event_id")
    if ev_id:
        links = st.setdefault("co_links", {}).setdefault(co_id, [])
        if ev_id not in links:
            links.append(ev_id)
        co_data = copy.deepcopy(co_ent.get("data") or {})
        co_ent["data"] = co_data
        applied = co_data.setdefault("applied_events", [])
        if ev_id not in applied:
            applied.append(ev_id)
        sid = ev.get("subject")
        if sid and sid != co_id:
            affected = co_data.setdefault("affected_entities", [])
            if sid not in affected:
                affected.append(sid)
            tgt = ents.get(sid)
            if isinstance(tgt, dict) and "versions" in tgt:
                vkey = str(tgt.get("version", ""))
                if vkey in tgt["versions"] and isinstance(tgt["versions"][vkey], dict):
                    tgt["versions"][vkey]["change_order"] = co_id


def apply_handover_co_event(st, ev):
    """Apply change_order.opened and change_order.approved to state. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ents = st.setdefault("entities", {})

    if t == "change_order.opened":
        co_data = {
            "title": str(p.get("title") or sid),
            "baseline_id": str(p.get("baseline_id") or "").strip() or None,
            "scope_summary": str(p.get("scope_summary") or ev.get("rationale") or "").strip(),
            "source_diff_ref": p.get("source_diff_ref"),
            "affected_entities": list(p.get("affected_entities") or []),
            "applied_events": [],
            "status": str(p.get("status") or "potential"),
            "required_parties": [str(x).strip() for x in (p.get("required_parties") or []) if str(x).strip()],
            "approvals_by_party": {},
            "opened_by": ev.get("actor"),
            "opened_at": ev.get("timestamp"),
            "approved_by": None,
            "approved_at": None,
        }
        ents[sid] = make_initial_entity(
            sid,
            "change_order",
            str(p.get("title") or sid),
            "Draft",
            co_data,
            ev,
            refs=[],
        )
        return True

    if t == "change_order.approved":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: change_order.approved for unknown '{sid}'")
            return True
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        party_key = str(p.get("party") or ev.get("party") or ev.get("actor") or "").strip()
        abp = dict(d.get("approvals_by_party") or {})
        if party_key:
            abp[party_key] = {
                "actor": ev.get("actor"),
                "role": ev.get("role"),
                "timestamp": ev.get("timestamp"),
                "event_id": ev.get("event_id"),
                "note": str(p.get("approval_note") or ev.get("rationale") or "").strip(),
            }
        d["approvals_by_party"] = abp
        req_p = list(d.get("required_parties") or [])
        if not req_p or all(rp in abp for rp in req_p):
            d["status"] = "approved"
            d["approved_by"] = ev.get("actor")
            d["approved_at"] = ev.get("timestamp")
            ent["status"] = "Verified"
        else:
            d["status"] = "pending_approvals"
        d["approval_note"] = str(p.get("approval_note") or ev.get("rationale") or "").strip()
        bump_entity_version(ent, ev)
        return True

    return False
