"""v3 Phase 3 asset continuity & lineage: immutable asset_id vs mutable tag, replacement, rerate, decommissioning (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .core import SotError
from .lifecycle_v3 import bump_entity_version
from .pid_graph import entity_tag, is_pid_deleted
from .stages import is_stage_envelope, make_stage_entry
from .v3_registry import is_v3_store

DECOMMISSION_DISPOSITIONS = (
    "removed",
    "left_in_place_inerted",
    "left_in_place_buried",
    "transferred",
)

LEFT_IN_PLACE_DISPOSITIONS = frozenset({"left_in_place_inerted", "left_in_place_buried"})


def asset_id_of(ent):
    if not isinstance(ent, dict):
        return None
    d = ent.get("data") if isinstance(ent.get("data"), dict) else {}
    return str(d.get("asset_id") or ent.get("id") or "").strip() or None


def _evidence_sha256(edata):
    if not isinstance(edata, dict):
        return ""
    art = edata.get("artifact")
    if isinstance(art, dict) and str(art.get("sha256") or "").strip():
        return str(art["sha256"]).strip()
    return str(edata.get("sha256") or "").strip()


def _serial_bound_evidence_ids(st, aid, serial):
    out = []
    for eid, ent in (st.get("entities") or {}).items():
        if ent.get("kind") != "evidence":
            continue
        edata = ent.get("data") or {}
        if edata.get("state") in ("superseded", "revoked"):
            continue
        for b in (edata.get("bindings") or []):
            if (isinstance(b, dict) and b.get("kind") == "asset_serial"
                    and str(b.get("asset_id") or "") == str(aid)
                    and str(b.get("serial_number") or "") == str(serial)):
                out.append(eid)
    return out


def _retired_serial_hashes(sim_ents, aid, exclude_serial=None):
    """Return {sha256: (evidence_id, serial_number)} for certificates bound to retired/other serials of aid."""
    retired = set()
    for ent in sim_ents.values():
        if asset_id_of(ent) == str(aid):
            for rs in ((ent.get("data") or {}).get("retired_serials") or []):
                if isinstance(rs, dict) and rs.get("serial_number"):
                    retired.add(str(rs["serial_number"]))
                elif isinstance(rs, str) and rs.strip():
                    retired.add(rs.strip())
    hashes = {}
    for eid, ent in sim_ents.items():
        if ent.get("kind") != "evidence":
            continue
        edata = ent.get("data") or {}
        sha = _evidence_sha256(edata)
        if not sha:
            continue
        for b in (edata.get("bindings") or []):
            if not isinstance(b, dict) or b.get("kind") != "asset_serial":
                continue
            if str(b.get("asset_id") or "") != str(aid):
                continue
            bser = str(b.get("serial_number") or "")
            if not bser or (exclude_serial is not None and bser == str(exclude_serial)):
                continue
            if bser in retired or exclude_serial is not None:
                hashes[sha] = (eid, bser)
    return hashes


def _policy_governs_decommission(policy):
    """Return True when an enforced project policy explicitly governs asset.decommissioned or remove."""
    if not isinstance(policy, dict) or str(policy.get("mode", "off")).lower() != "enforce":
        return False
    for r in (policy.get("rules") or []):
        if not isinstance(r, dict):
            continue
        acts = r.get("actions") or []
        if isinstance(acts, str):
            acts = [acts]
        for a in acts:
            if str(a).strip() in ("asset.decommissioned", "asset.*", "remove"):
                return True
    return False


def _has_enforcing_change_control(base_st):
    for bl in (base_st.get("baselines") or {}).values():
        if isinstance(bl, dict):
            cc = bl.get("change_control")
            if isinstance(cc, dict) and str(cc.get("mode") or "").lower() == "enforce":
                return True
    pol = base_st.get("policy")
    if isinstance(pol, dict) and (pol.get("require_approved_cr") or pol.get("require_approved_cr_for_rerate")):
        return True
    return False


def missing_replacement_certs(st):
    """Return list of {entity_id, asset_id, serial_number, missing_cert_types} for replaced assets lacking certs."""
    out = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        d = ent.get("data") or {}
        missing = list(d.get("missing_serial_certs") or [])
        if missing:
            out.append({
                "entity_id": eid,
                "asset_id": asset_id_of(ent),
                "serial_number": d.get("serial_number"),
                "missing_cert_types": missing,
            })
    return out


def incomplete_decommissioned_assets(st):
    """Return left_in_place_* assets missing isolation_points, residual_inventory, or regulatory_signoff_evidence."""
    out = []
    for eid, ent in sorted((st.get("entities") or {}).items()):
        d = ent.get("data") or {}
        dec = d.get("decommissioning")
        if not isinstance(dec, dict):
            continue
        if dec.get("disposition") not in LEFT_IN_PLACE_DISPOSITIONS:
            continue
        missing = []
        if not dec.get("isolation_points"):
            missing.append("isolation_points")
        if not str(dec.get("residual_inventory") or "").strip():
            missing.append("residual_inventory")
        if not str(dec.get("regulatory_signoff_evidence") or "").strip():
            missing.append("regulatory_signoff_evidence")
        if missing:
            out.append({"entity_id": eid, "asset_id": asset_id_of(ent), "missing": missing})
    return out


def check_asset_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for asset continuity events, certificate hash reuse, CR validation, and immutable asset_id."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_ents = _lazy_copy(base_st.get("entities") or {})
    enforcing_cc = _has_enforcing_change_control(base_st)
    policy = base_st.get("policy")

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        from .signoff_registry import is_effective_human_principal
        is_human = is_effective_human_principal(base_st, ev)

        if t == "entity.revised":
            ent = sim_ents.get(sid)
            if ent:
                old_aid = (ent.get("data") or {}).get("asset_id")
                new_data = p.get("data") if isinstance(p.get("data"), dict) else {}
                if old_aid and "asset_id" in new_data and str(new_data["asset_id"]) != str(old_aid):
                    raise SotError(
                        f"[INV-08.asset_id_immutable] cannot change immutable asset_id on '{sid}' "
                        f"from '{old_aid}' to '{new_data['asset_id']}'"
                    )
                ent.setdefault("data", {}).update(copy.deepcopy(new_data))
        elif t == "entity.created":
            if p.get("kind") == "evidence":
                edata = p.get("data") if isinstance(p.get("data"), dict) else {}
                sha = _evidence_sha256(edata)
                if sha:
                    for b in (edata.get("bindings") or []):
                        if not isinstance(b, dict) or b.get("kind") != "asset_serial":
                            continue
                        baid = str(b.get("asset_id") or "").strip()
                        bser = str(b.get("serial_number") or "").strip()
                        if baid and bser:
                            prior = _retired_serial_hashes(sim_ents, baid, exclude_serial=bser)
                            if sha in prior:
                                old_eid, old_ser = prior[sha]
                                raise SotError(
                                    f"[INV-08.certificate_hash_reused] evidence '{sid}' cannot bind certificate hash "
                                    f"'{sha}' to serial '{bser}' on asset '{baid}': hash is already bound to "
                                    f"retired/prior serial '{old_ser}' ({old_eid})"
                                )
            sim_ents[sid] = {"id": sid, "kind": p.get("kind"), "data": copy.deepcopy(p.get("data") or {})}

        elif t == "asset.renamed":
            ent = sim_ents.get(sid)
            if not ent or is_pid_deleted(ent):
                raise SotError(f"[INV-08.unknown_asset] asset.renamed targets unknown or removed entity '{sid}'")
            if (ent.get("data") or {}).get("lifecycle_stage") == "decommissioned":
                raise SotError(f"[INV-08.decommissioned_asset] cannot rename decommissioned asset '{sid}'")
            new_tag = str(p.get("new_tag") or "").strip()
            if not new_tag:
                raise SotError(f"[INV-08.missing_new_tag] asset.renamed on '{sid}' requires non-empty new_tag")
            for other_id, other in sim_ents.items():
                if other_id == sid or is_pid_deleted(other):
                    continue
                if entity_tag(other) == new_tag:
                    raise SotError(
                        f"[INV-08.duplicate_tag] cannot rename '{sid}' to '{new_tag}'; tag already used by '{other_id}'"
                    )
            ent.setdefault("data", {})["tag"] = new_tag

        elif t == "asset.replaced":
            ent = sim_ents.get(sid)
            if not ent or is_pid_deleted(ent):
                raise SotError(f"[INV-08.unknown_asset] asset.replaced targets unknown or removed entity '{sid}'")
            if (ent.get("data") or {}).get("lifecycle_stage") == "decommissioned":
                raise SotError(f"[INV-08.decommissioned_asset] cannot replace decommissioned asset '{sid}'")
            new_serial = str(p.get("new_serial") or "").strip()
            if not new_serial:
                raise SotError(f"[INV-08.missing_new_serial] asset.replaced on '{sid}' requires non-empty new_serial")
            cur_serial = str((ent.get("data") or {}).get("serial_number") or "").strip()
            old_serial = str(p.get("old_serial") or cur_serial).strip()
            if cur_serial and old_serial and cur_serial != old_serial:
                raise SotError(
                    f"[INV-08.serial_mismatch] asset.replaced old_serial '{old_serial}' does not match "
                    f"current serial_number '{cur_serial}' on '{sid}'"
                )
            if old_serial and new_serial == old_serial:
                raise SotError(f"[INV-08.same_serial] asset.replaced new_serial '{new_serial}' must differ from old_serial")
            d = ent.setdefault("data", {})
            if old_serial:
                d.setdefault("retired_serials", []).append({"serial_number": old_serial})
            d["serial_number"] = new_serial

        elif t == "asset.rerated":
            ent = sim_ents.get(sid)
            if not ent or is_pid_deleted(ent):
                raise SotError(f"[INV-08.unknown_asset] asset.rerated targets unknown or removed entity '{sid}'")
            if (ent.get("data") or {}).get("lifecycle_stage") == "decommissioned":
                raise SotError(f"[INV-08.decommissioned_asset] cannot rerate decommissioned asset '{sid}'")
            updates = p.get("design_updates")
            if not isinstance(updates, dict) or not updates:
                raise SotError(f"[INV-08.missing_design_updates] asset.rerated on '{sid}' requires non-empty design_updates")
            justification = str(p.get("justification") or ev.get("rationale") or "").strip()
            if not justification:
                raise SotError(f"[INV-08.missing_justification] asset.rerated on '{sid}' requires justification")
            cr = str(
                p.get("change_request") or ev.get("change_request")
                or p.get("change_order") or ev.get("change_order") or ""
            ).strip()
            if not cr:
                raise SotError(f"[INV-08.change_request_required] asset.rerated on '{sid}' requires a change_request")
            cr_ent = sim_ents.get(cr)
            if not cr_ent or cr_ent.get("kind") not in ("change_request", "change_order"):
                raise SotError(
                    f"[INV-08.unknown_change_request] asset.rerated change_request '{cr}' "
                    "does not exist as a registered change_request or change_order entity"
                )
            if cr_ent.get("kind") == "change_request":
                cr_status = str((cr_ent.get("data") or {}).get("cr_status") or "proposed").lower()
                if cr_status in ("rejected", "closed"):
                    raise SotError(
                        f"[INV-08.change_request_not_active] change_request '{cr}' is '{cr_status}' and cannot authorize rerate"
                    )
                if enforcing_cc and cr_status not in ("approved", "implemented"):
                    raise SotError(
                        f"[INV-08.change_request_not_approved] change_request '{cr}' has status '{cr_status}'; "
                        "approved change_request required by project policy / change control"
                    )
            elif cr_ent.get("kind") == "change_order":
                co_status = str((cr_ent.get("data") or {}).get("status") or "potential").lower()
                if co_status != "approved":
                    raise SotError(
                        f"[INV-08.change_order_not_approved] change_order '{cr}' has status '{co_status}'; "
                        "approved change_order required to authorize rerate"
                    )

        elif t == "asset.decommissioned":
            # INV-17: project policy governs decommission authority; default template requires token-bound human
            if not _policy_governs_decommission(policy) and not is_human:
                raise SotError(
                    f"[INV-08.human_decommission_required] asset.decommissioned on '{sid}' "
                    "requires a token-bound human principal under default policy (configure project policy per INV-17 to delegate)"
                )
            ent = sim_ents.get(sid)
            if not ent or is_pid_deleted(ent):
                raise SotError(f"[INV-08.unknown_asset] asset.decommissioned targets unknown or removed entity '{sid}'")
            disp = str(p.get("disposition") or "").strip()
            if disp not in DECOMMISSION_DISPOSITIONS:
                raise SotError(
                    f"[INV-08.invalid_disposition] disposition '{disp}' must be one of {', '.join(DECOMMISSION_DISPOSITIONS)}"
                )
            reg_ev = str(p.get("regulatory_signoff_evidence") or "").strip()
            if reg_ev:
                re_ent = sim_ents.get(reg_ev)
                if not re_ent or re_ent.get("kind") != "evidence":
                    raise SotError(
                        f"[INV-08.unknown_signoff_evidence] regulatory_signoff_evidence '{reg_ev}' is not a registered evidence entity"
                    )
            ent.setdefault("data", {})["lifecycle_stage"] = "decommissioned"


def apply_asset_event(st, ev):
    """Apply asset.renamed, asset.replaced, asset.rerated, asset.decommissioned to state. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    ents = st.get("entities") or {}

    if t == "asset.renamed":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: asset.renamed for unknown '{sid}'")
            return True
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        d.setdefault("asset_id", sid)
        old_tag = entity_tag(ent)
        new_tag = str(p.get("new_tag") or "").strip()
        if old_tag and old_tag != new_tag:
            aliases = d.setdefault("aliases", [])
            aliases.append({
                "tag": old_tag,
                "effective_until": p.get("effective_at") or ev.get("timestamp"),
                "event_id": ev.get("event_id"),
            })
        d["tag"] = new_tag
        if ent.get("kind") == "process_line":
            d["line_number"] = new_tag
        elif ent.get("kind") == "control_loop":
            d["loop_id"] = new_tag
        d.setdefault("asset_history", []).append({
            "event_type": t, "event_id": ev.get("event_id"), "timestamp": ev.get("timestamp"),
            "old_tag": old_tag, "new_tag": new_tag, "actor": ev.get("actor"), "rationale": ev.get("rationale"),
        })
        bump_entity_version(ent, ev)
        return True

    if t == "asset.replaced":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: asset.replaced for unknown '{sid}'")
            return True
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        aid = d.setdefault("asset_id", sid)
        old_serial = str(p.get("old_serial") or d.get("serial_number") or "").strip()
        new_serial = str(p.get("new_serial") or "").strip()
        if old_serial:
            d.setdefault("retired_serials", []).append({
                "serial_number": old_serial,
                "retired_at": ev.get("timestamp"),
                "event_id": ev.get("event_id"),
                "reason": p.get("reason") or ev.get("rationale"),
            })
        d["serial_number"] = new_serial
        if p.get("manufacturer"):
            d["manufacturer"] = p["manufacturer"]
        if p.get("model"):
            d["model"] = p["model"]
        old_certs = set(_serial_bound_evidence_ids(st, aid, old_serial)) if old_serial else set()
        if old_certs:
            for vv in (ent.get("vv_results") or {}).values():
                refs = {x.get("ref") if isinstance(x, dict) else x for x in (vv.get("evidence") or [])}
                if refs & old_certs:
                    vv["v3_suspect"] = True
                    vv["v3_suspect_reason"] = f"asset replaced ({old_serial} -> {new_serial}); certificate remains bound to {old_serial}"
        req_certs = list(p.get("required_cert_types") or ["vendor_test_cert"])
        existing_new = _serial_bound_evidence_ids(st, aid, new_serial)
        if not existing_new:
            d["missing_serial_certs"] = req_certs
        else:
            d["missing_serial_certs"] = []
        d.setdefault("asset_history", []).append({
            "event_type": t, "event_id": ev.get("event_id"), "timestamp": ev.get("timestamp"),
            "old_serial": old_serial, "new_serial": new_serial, "actor": ev.get("actor"),
            "rationale": ev.get("rationale"),
        })
        bump_entity_version(ent, ev)
        return True

    if t == "asset.rerated":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: asset.rerated for unknown '{sid}'")
            return True
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        d.setdefault("asset_id", sid)
        updates = copy.deepcopy(p.get("design_updates") or {})
        prior = {}
        for k, v in updates.items():
            prior[k] = copy.deepcopy(d.get(k))
            if is_stage_envelope(d.get(k)):
                d[k].setdefault("stages", {})["design"] = make_stage_entry(v, {"event_id": ev.get("event_id")})
                d[k]["governing"] = "design"
            else:
                d[k] = v
        cr_ref = p.get("change_request") or ev.get("change_request") or p.get("change_order") or ev.get("change_order")
        d.setdefault("rerate_history", []).append({
            "event_id": ev.get("event_id"),
            "timestamp": ev.get("timestamp"),
            "actor": ev.get("actor"),
            "change_request": cr_ref,
            "justification": p.get("justification") or ev.get("rationale"),
            "prior_design": prior,
            "new_design": updates,
        })
        d.setdefault("asset_history", []).append({
            "event_type": t, "event_id": ev.get("event_id"), "timestamp": ev.get("timestamp"),
            "fields": sorted(updates.keys()), "change_request": cr_ref,
            "actor": ev.get("actor"), "rationale": ev.get("rationale"),
        })
        for vv in (ent.get("vv_results") or {}).values():
            vv["v3_suspect"] = True
            vv["v3_suspect_reason"] = f"asset {sid} rerated ({ev.get('event_id')})"
        for container_key in ("bindings", "calcs"):
            for cid, calc in (st.get(container_key) or {}).items():
                if not isinstance(calc, dict):
                    continue
                refs = str(calc.get("inputs") or "") + str(calc.get("outputs") or "") + str(calc.get("subject") or "")
                if sid in refs or str(d.get("asset_id")) in refs:
                    calc["suspect"] = True
                    calc["suspect_reason"] = f"asset {sid} rerated ({ev.get('event_id')})"
        bump_entity_version(ent, ev)
        from .approvals_v3 import evaluate_approvals_for_entity_change
        evaluate_approvals_for_entity_change(st, sid, ev)
        return True

    if t == "asset.decommissioned":
        ent = ents.get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: asset.decommissioned for unknown '{sid}'")
            return True
        d = copy.deepcopy(ent.get("data") or {})
        ent["data"] = d
        d.setdefault("asset_id", sid)
        d["lifecycle_stage"] = "decommissioned"
        d["decommissioning"] = {
            "disposition": p.get("disposition"),
            "residual_inventory": p.get("residual_inventory") or "",
            "isolation_points": list(p.get("isolation_points") or []),
            "location_ref": p.get("location_ref") or "",
            "regulatory_signoff_evidence": p.get("regulatory_signoff_evidence") or "",
            "decommissioned_at": ev.get("timestamp"),
            "event_id": ev.get("event_id"),
            "actor": ev.get("actor"),
        }
        d.setdefault("asset_history", []).append({
            "event_type": t, "event_id": ev.get("event_id"), "timestamp": ev.get("timestamp"),
            "disposition": p.get("disposition"), "actor": ev.get("actor"), "rationale": ev.get("rationale"),
        })
        bump_entity_version(ent, ev)
        return True

    return False


def apply_asset_evidence_post_event(st, ev):
    """When new serial-bound evidence is created, clear matching missing_serial_certs on the asset."""
    if ev.get("type") != "entity.created":
        return
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if p.get("kind") != "evidence":
        return
    edata = p.get("data") if isinstance(p.get("data"), dict) else {}
    etypes = set()
    for k in ("evidence_type", "cert_type"):
        v = str(edata.get(k) or "").strip()
        if v:
            etypes.add(v)
    for ct in (edata.get("satisfies_cert_types") or []):
        if str(ct or "").strip():
            etypes.add(str(ct).strip())
    for b in (edata.get("bindings") or []):
        if not isinstance(b, dict) or b.get("kind") != "asset_serial":
            continue
        baid = str(b.get("asset_id") or "")
        bser = str(b.get("serial_number") or "")
        for ent in (st.get("entities") or {}).values():
            d = ent.get("data") or {}
            if asset_id_of(ent) == baid and str(d.get("serial_number") or "") == bser:
                missing = list(d.get("missing_serial_certs") or [])
                if not missing:
                    continue
                if etypes:
                    new_missing = [m for m in missing if m not in etypes]
                else:
                    new_missing = []
                if new_missing != missing:
                    d_copy = copy.deepcopy(d)
                    ent["data"] = d_copy
                    d_copy["missing_serial_certs"] = new_missing
