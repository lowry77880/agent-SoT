"""v3 Phase 3 contractual handover freeze, post-freeze change-order gate, and PCO tracking (stdlib only)."""
import copy

from .approvals_v3 import unsettled_approvals
from .asset_lineage import incomplete_decommissioned_assets, missing_replacement_certs
from .core import SotError
from .findings_v3 import open_findings
from .lifecycle_v3 import bump_entity_version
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
    "connectivity.linked",
    "connectivity.unlinked",
    "pid.removed",
})

# Entity kinds that represent governance/evidence/change-order records and may be created post-freeze without a CO.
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


def active_frozen_baselines(st):
    """Return list of frozen handover_freeze / contract_freeze baseline dicts."""
    out = []
    for bid, bl in sorted((st.get("baselines") or {}).items()):
        if not isinstance(bl, dict):
            continue
        fk = bl.get("freeze_kind")
        if bl.get("freeze_state") == "frozen" and (
            fk == "handover_freeze" or (fk == "contract_freeze" and bool(bl.get("signatures")))
        ):
            out.append({"baseline_id": bid, **bl})
    return out


def check_handover_and_co_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for handover/decommissioning freeze readiness, post-freeze CO guard, and change_order events."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = copy.deepcopy(base_st.get("entities") or {})
    frozen_bls = active_frozen_baselines(base_st)

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        is_human = ev.get("principal_type") == "human" and ev.get("actor_assurance") == "token_bound"

        if t == "change_order.opened":
            if sid in sim_ents:
                raise SotError(f"[INV-06.duplicate_change_order] change_order '{sid}' already exists")
            title = str(p.get("title") or "").strip()
            if not title:
                raise SotError(f"[INV-06.missing_co_title] change_order.opened on '{sid}' requires a non-empty title")
            bl_id = str(p.get("baseline_id") or "").strip()
            if bl_id and bl_id not in (base_st.get("baselines") or {}):
                raise SotError(f"[INV-06.unknown_baseline] change_order '{sid}' references unknown baseline '{bl_id}'")
            sim_ents[sid] = {
                "id": sid,
                "kind": "change_order",
                "data": {"status": str(p.get("status") or "potential"), "baseline_id": bl_id, "title": title},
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
            if (ent.get("data") or {}).get("status") == "approved":
                raise SotError(f"[INV-06.already_approved] change_order '{sid}' is already approved")
            ent.setdefault("data", {})["status"] = "approved"
            continue

        if t == "baseline.created":
            fk = str(p.get("freeze_kind") or "").strip().lower()
            if fk in FREEZE_LOCK_KINDS:
                of = open_findings({"entities": sim_ents})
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
            elif fk == "decommissioning_freeze":
                inc = incomplete_decommissioned_assets({"entities": sim_ents})
                if inc:
                    ids = ", ".join(f"{x['entity_id']}[{','.join(x['missing'])}]" for x in inc[:5])
                    raise SotError(
                        f"[INV-08.incomplete_decommissioning_blocks_freeze] decommissioning_freeze '{sid}' blocked: "
                        f"left-in-place asset(s) missing required records ({ids})"
                    )
            continue

        # Post-freeze guard on engineering mutations
        if frozen_bls and t in POST_FREEZE_GATED_EVENTS:
            if t == "entity.created" and p.get("kind") in POST_FREEZE_EXEMPT_KINDS:
                sim_ents[sid] = {"id": sid, "kind": p.get("kind"), "data": copy.deepcopy(p.get("data") or {})}
                continue
            co_id = str(p.get("change_order") or ev.get("change_request") or "").strip()
            co_ent = sim_ents.get(co_id) if co_id else None
            if not co_ent or co_ent.get("kind") != "change_order" or (co_ent.get("data") or {}).get("status") != "approved":
                bl_names = ", ".join(b["baseline_id"] for b in frozen_bls)
                raise SotError(
                    f"[INV-06.frozen_store_requires_change_order] store is frozen by {bl_names}; "
                    f"event '{t}' on '{sid}' requires an approved change_order"
                )


def apply_handover_co_event(st, ev):
    """Apply change_order.opened and change_order.approved to state. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ents = st.setdefault("entities", {})

    if t == "change_order.opened":
        ents[sid] = {
            "id": sid,
            "kind": "change_order",
            "title": str(p.get("title") or sid),
            "version": 1,
            "status": "Draft",
            "data": {
                "title": str(p.get("title") or sid),
                "baseline_id": str(p.get("baseline_id") or "").strip() or None,
                "scope_summary": str(p.get("scope_summary") or ev.get("rationale") or "").strip(),
                "source_diff_ref": p.get("source_diff_ref"),
                "affected_entities": list(p.get("affected_entities") or []),
                "status": str(p.get("status") or "potential"),
                "opened_by": ev.get("actor"),
                "opened_at": ev.get("timestamp"),
                "approved_by": None,
                "approved_at": None,
            },
            "versions": {"1": {"data": {"status": str(p.get("status") or "potential")}}},
            "provenance": {"actor": ev.get("actor"), "role": ev.get("role"), "event_id": ev.get("event_id")},
            "history": [ev.get("event_id")],
        }
        return True

    if t == "change_order.approved":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: change_order.approved for unknown '{sid}'")
            return True
        d = ent.setdefault("data", {})
        d["status"] = "approved"
        d["approved_by"] = ev.get("actor")
        d["approved_at"] = ev.get("timestamp")
        d["approval_note"] = str(p.get("approval_note") or ev.get("rationale") or "").strip()
        ent["status"] = "Verified"
        bump_entity_version(ent, ev)
        return True

    return False
