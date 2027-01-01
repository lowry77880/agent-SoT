"""v3 Phase 3 lifecycle stages, concept ranges, option_set down-selection, and as-built deviations (stdlib only)."""
import copy; from .perf_cache import lazy_copy as _lazy_copy

from .core import SotError
from .stages import is_stage_envelope, stage_entry_value
from .v3_registry import is_v3_store

V3_LIFECYCLE_STAGES = (
    "concept",
    "design",
    "specified",
    "purchased",
    "as_built",
    "as_operated",
    "decommissioned",
)

STAGE_ALIASES = {
    "concept": "concept",
    "pre_feed": "concept",
    "pre-feed": "concept",
    "fel1": "concept",
    "fel-1": "concept",
    "fel2": "concept",
    "fel-2": "concept",
    "select": "concept",
    "feasibility": "concept",
    "design": "design",
    "feed": "design",
    "fel3": "design",
    "fel-3": "design",
    "detailed_design": "design",
    "detailed-design": "design",
    "detail_design": "design",
    "detail-design": "design",
    "engineering": "design",
    "specified": "specified",
    "spec": "specified",
    "datasheet": "specified",
    "purchased": "purchased",
    "procurement": "purchased",
    "purchasing": "purchased",
    "as_built": "as_built",
    "as-built": "as_built",
    "construction": "as_built",
    "fabrication": "as_built",
    "installation": "as_built",
    "commissioning": "as_built",
    "as_operated": "as_operated",
    "as-operated": "as_operated",
    "operations": "as_operated",
    "operating": "as_operated",
    "ops": "as_operated",
    "decommissioned": "decommissioned",
    "decommissioning": "decommissioned",
    "closure": "decommissioned",
    "abandonment": "decommissioned",
    "demolition": "decommissioned",
}

STAGE_PHASE_MAP = {
    "concept": ["pre-FEED", "FEL-1", "FEL-2", "select", "feasibility"],
    "design": ["FEED", "FEL-3", "detailed design", "engineering"],
    "specified": ["specification", "datasheet issue"],
    "purchased": ["procurement", "purchasing"],
    "as_built": ["construction", "fabrication", "installation", "commissioning"],
    "as_operated": ["operations", "operating"],
    "decommissioned": ["decommissioning", "closure", "abandonment"],
}

STAGE_ORDER = {s: i for i, s in enumerate(V3_LIFECYCLE_STAGES)}

POST_CONCEPT_STAGES = frozenset(V3_LIFECYCLE_STAGES[1:])


def normalize_stage_name(raw):
    """Map canonical stage names or common project phase aliases to a canonical v3 lifecycle stage."""
    key = str(raw or "").strip().lower().replace(" ", "_")
    return STAGE_ALIASES.get(key, str(raw or "").strip())


def _ev_provenance(ev):
    return {
        "event_id": ev.get("event_id"),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "timestamp": ev.get("timestamp"),
        "rationale": ev.get("rationale"),
        "evidence": copy.deepcopy(ev.get("evidence") or []),
    }


def make_initial_entity(eid, kind, title, status, data, ev, refs=None, tags=None):
    """Create a complete entity dict with a full, independent versions['1'] snapshot."""
    data_copy = copy.deepcopy(data or {})
    refs_list = list(refs or [])
    tags_list = list(tags or [])
    prov = _ev_provenance(ev)
    snap = {
        "version": 1,
        "event_id": ev.get("event_id"),
        "timestamp": ev.get("timestamp"),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "title": title or eid,
        "status": status or "Preliminary",
        "data": copy.deepcopy(data_copy),
        "refs": list(refs_list),
        "tags": list(tags_list),
        "provenance": copy.deepcopy(prov),
    }
    return {
        "id": eid,
        "kind": kind,
        "title": snap["title"],
        "version": 1,
        "status": snap["status"],
        "data": data_copy,
        "refs": refs_list,
        "tags": tags_list,
        "provenance": prov,
        "history": [ev.get("event_id")],
        "versions": {"1": snap},
    }


def bump_entity_version(ent, ev):
    """Increment entity version and record a complete, independent snapshot in ent['versions']."""
    new_ver = int(ent.get("version", 1)) + 1
    ent["version"] = new_ver
    prov = _ev_provenance(ev)
    ent["provenance"] = prov
    ent.setdefault("history", []).append(ev.get("event_id"))
    snap = {
        "version": new_ver,
        "event_id": ev.get("event_id"),
        "timestamp": ev.get("timestamp"),
        "actor": ev.get("actor"),
        "role": ev.get("role"),
        "title": ent.get("title") or ent.get("id") or "",
        "status": ent.get("status", "Preliminary"),
        "data": copy.deepcopy(ent.get("data") or {}),
        "refs": list(ent.get("refs") or []),
        "tags": list(ent.get("tags") or []),
        "provenance": copy.deepcopy(prov),
    }
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    co_ref = p.get("change_order") or p.get("change_request_ref") or ev.get("change_order") or ev.get("change_request_ref") or ev.get("change_request")
    if co_ref:
        snap["change_order"] = str(co_ref)
    ent.setdefault("versions", {})[str(new_ver)] = snap


def is_concept_range(val):
    """Return True if val is an explicit concept range dict {min, max, ...}."""
    if not isinstance(val, dict):
        return False
    if "min" in val and "max" in val:
        return isinstance(val["min"], (int, float)) and isinstance(val["max"], (int, float))
    return False


def _find_ranges_in_data(data, prefix="", inside_concept_stage=False):
    """Yield (field_path, val, historical_only) for every concept range found in entity data."""
    if not isinstance(data, dict):
        return
    _NON_CONCEPT_RANGE_KEYS = frozenset({"measuring_range", "measurement_range", "operating_range", "calibrated_range", "span"})
    for k, v in data.items():
        if k in _NON_CONCEPT_RANGE_KEYS:
            continue
        path = f"{prefix}.{k}" if prefix else str(k)
        if is_stage_envelope(v):
            stages = v.get("stages") or {}
            gov = v.get("governing")
            for sk, entry in stages.items():
                sv = stage_entry_value(entry)
                if is_concept_range(sv):
                    yield f"{path}@{sk}", sv, (sk == "concept" and gov != sk)
            continue
        if is_concept_range(v):
            yield path, v, inside_concept_stage
        elif isinstance(v, dict):
            yield from _find_ranges_in_data(v, path, inside_concept_stage=inside_concept_stage)


def current_project_stage(st, mdoc=None):
    """Return active project lifecycle stage (defaults to 'design' for stores without explicit stage)."""
    if st and st.get("v3_lifecycle_stage"):
        return str(st["v3_lifecycle_stage"])
    for ent in (st.get("entities") or {}).values() if st else []:
        if ent.get("kind") == "project":
            s = (ent.get("data") or {}).get("lifecycle_stage")
            if s:
                return normalize_stage_name(s)
    return "design"


def compute_as_built_deviations(ent):
    """Compare as_built vs design stage values on an entity without overwriting design."""
    data = ent.get("data") if isinstance(ent, dict) else {}
    if not isinstance(data, dict):
        return []
    out = []
    for k, v in sorted(data.items()):
        if not is_stage_envelope(v):
            continue
        stages = v.get("stages") or {}
        if "design" in stages and "as_built" in stages:
            dv = stage_entry_value(stages["design"])
            abv = stage_entry_value(stages["as_built"])
            if dv != abv:
                out.append({"field": k, "design": dv, "as_built": abv})
    for rec in data.get("as_built_deviations") or []:
        if isinstance(rec, dict):
            out.append(copy.deepcopy(rec))
    return out


def _open_hold_targets(st):
    targets = set()
    for ent in (st.get("entities") or {}).values():
        if ent.get("kind") in ("hold_item", "missing_input"):
            d = ent.get("data") or {}
            if str(d.get("state") or ent.get("status") or "open").lower() not in ("resolved", "closed", "superseded"):
                t = d.get("target_entity") or d.get("entity_id") or d.get("target")
                if t:
                    targets.add(str(t))
    return targets


def check_lifecycle_events(base_st, sealed_list, mdoc=None):
    """Commit-gate checks for lifecycle stage transitions, option_set down-selection, and concept ranges."""
    if not is_v3_store(base_st, mdoc):
        return
    sim_stage = current_project_stage(base_st, mdoc)
    sim_ents = _lazy_copy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        sid = ev.get("subject")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        from .signoff_registry import is_effective_human_principal
        is_human = is_effective_human_principal(base_st, ev)

        if t == "option_set.down_selected":
            if not is_human:
                raise SotError(
                    f"[INV-07.human_down_select_required] option_set.down_selected on '{sid}' "
                    "requires a token-bound human principal"
                )
            ent = sim_ents.get(sid)
            if not ent or ent.get("kind") != "option_set":
                raise SotError(f"[INV-07.unknown_option_set] option_set.down_selected targets unknown option_set '{sid}'")
            edata = ent.get("data") or {}
            if edata.get("state") == "down_selected":
                raise SotError(f"[INV-07.already_down_selected] option_set '{sid}' is already down-selected")
            options = edata.get("options") or []
            opt_ids = [str(o.get("id") if isinstance(o, dict) else o) for o in options]
            selected = str(p.get("selected_option") or "").strip()
            if not selected or selected not in opt_ids:
                raise SotError(
                    f"[INV-07.invalid_selected_option] selected_option '{selected}' is not in option_set '{sid}' options {opt_ids}"
                )
            rationale = str(p.get("selection_rationale") or ev.get("rationale") or "").strip()
            if not rationale:
                raise SotError(f"[INV-07.missing_selection_rationale] option_set.down_selected on '{sid}' requires selection_rationale")
            rej_map = {}
            for r in (p.get("rejected_options") or []):
                if isinstance(r, dict) and r.get("option_id") and str(r.get("reason") or "").strip():
                    rej_map[str(r["option_id"])] = str(r["reason"]).strip()
            if isinstance(p.get("rejected_reasons"), dict):
                for k, v in p["rejected_reasons"].items():
                    if str(v or "").strip():
                        rej_map[str(k)] = str(v).strip()
            missing_rej = [oid for oid in opt_ids if oid != selected and oid not in rej_map]
            if missing_rej:
                raise SotError(
                    f"[INV-07.missing_rejection_rationale] option_set '{sid}' down-selection must record "
                    f"rejection reasons for losing options: {', '.join(missing_rej)}"
                )
            edata["state"] = "down_selected"
            edata["selected_option"] = selected

        elif t == "stage.transitioned":
            if not is_human:
                raise SotError(
                    f"[INV-07.human_stage_transition_required] stage.transitioned on '{sid}' "
                    "requires a token-bound human principal"
                )
            to_stage = normalize_stage_name(p.get("to_stage"))
            if to_stage not in STAGE_ORDER:
                raise SotError(
                    f"[INV-07.invalid_stage] unknown lifecycle stage '{p.get('to_stage')}' "
                    f"(allowed: {', '.join(V3_LIFECYCLE_STAGES)})"
                )
            from_stage = normalize_stage_name(p.get("from_stage") or sim_stage)
            if from_stage not in STAGE_ORDER:
                raise SotError(f"[INV-07.invalid_stage] unknown from_stage '{p.get('from_stage')}'")
            has_explicit_stage = any(
                (e.get("data") or {}).get("lifecycle_stage")
                for e in sim_ents.values() if e.get("kind") == "project"
            )
            if has_explicit_stage and STAGE_ORDER[to_stage] < STAGE_ORDER[from_stage] and not p.get("allow_rollback"):
                raise SotError(
                    f"[INV-07.stage_regression] cannot transition backward from '{from_stage}' to '{to_stage}'"
                )
            if from_stage == "concept" and to_stage in POST_CONCEPT_STAGES:
                open_sets = [
                    eid for eid, e in sim_ents.items()
                    if e.get("kind") == "option_set" and (e.get("data") or {}).get("state", "open") != "down_selected"
                ]
                if open_sets:
                    raise SotError(
                        f"[INV-07.open_option_set_blocks_gate] cannot transition from 'concept' to '{to_stage}' "
                        f"with open option_set(s): {', '.join(sorted(open_sets))}"
                    )
                hold_targets = _open_hold_targets({"entities": sim_ents})
                unresolved = []
                for eid, e in sorted(sim_ents.items()):
                    if e.get("kind") in ("option_set", "rejected_alternative"):
                        continue
                    for fpath, _rv, historical_only in _find_ranges_in_data(e.get("data") or {}):
                        if not historical_only and eid not in hold_targets:
                            unresolved.append(f"{eid}.{fpath}")
                if unresolved:
                    raise SotError(
                        f"[INV-07.unresolved_concept_ranges] cannot transition from 'concept' to '{to_stage}' "
                        f"while concept ranges remain unresolved (narrow to point values or open a hold/missing_input): "
                        f"{', '.join(unresolved[:5])}"
                    )
            sim_stage = to_stage

        elif t in ("entity.created", "entity.revised"):
            kind = p.get("kind") or (sim_ents.get(sid) or {}).get("kind")
            data = p.get("data") if isinstance(p.get("data"), dict) else {}
            if kind == "option_set" and "options" in data:
                opts = data.get("options")
                if not isinstance(opts, list) or not opts:
                    raise SotError(f"[INV-07.invalid_option_item] option_set '{sid}' options[] must be a non-empty list")
                allowed_okeys = {"id", "name", "title", "description", "summary", "metrics", "pros", "cons", "cost", "notes", "data"}
                for idx, o in enumerate(opts):
                    if isinstance(o, str):
                        if not o.strip():
                            raise SotError(f"[INV-07.invalid_option_item] option_set '{sid}' options[{idx}] must be non-empty")
                    elif isinstance(o, dict):
                        unknown = sorted(set(o.keys()) - allowed_okeys)
                        if unknown:
                            raise SotError(
                                f"[INV-07.invalid_option_item] option_set '{sid}' options[{idx}] has unknown key(s): "
                                f"{', '.join(unknown)} (use 'id' for option identifier; allowed: {', '.join(sorted(allowed_okeys))})"
                            )
                        if not str(o.get("id") or "").strip():
                            raise SotError(
                                f"[INV-07.invalid_option_item] option_set '{sid}' options[{idx}] requires non-empty string 'id'"
                            )
                    else:
                        raise SotError(f"[INV-07.invalid_option_item] option_set '{sid}' options[{idx}] must be string or object")
            if kind == "project" and data.get("lifecycle_stage"):
                ls = normalize_stage_name(data["lifecycle_stage"])
                if ls in STAGE_ORDER:
                    sim_stage = ls
            if kind not in ("option_set", "rejected_alternative"):
                ent_stage = normalize_stage_name(data.get("lifecycle_stage") or sim_stage)
                if ent_stage in POST_CONCEPT_STAGES:
                    bad = [fp for fp, _rv, hist in _find_ranges_in_data(data) if not hist]
                    if bad:
                        raise SotError(
                            f"[INV-07.range_not_allowed_post_concept] concept range values are only allowed "
                            f"in 'concept' stage (current stage '{ent_stage}'): {', '.join(bad)}"
                        )
            if t == "entity.created":
                sim_ents[sid] = {"id": sid, "kind": kind, "data": copy.deepcopy(data)}
            elif sid in sim_ents:
                sim_ents[sid].setdefault("data", {}).update(copy.deepcopy(data))


def apply_lifecycle_event(st, ev):
    """Apply stage.transitioned and option_set.down_selected events to state. Returns True if handled."""
    t = ev.get("type")
    sid = ev.get("subject")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}

    if t == "stage.transitioned":
        to_stage = normalize_stage_name(p.get("to_stage"))
        from_stage = normalize_stage_name(p.get("from_stage") or current_project_stage(st))
        rec = {
            "event_id": ev.get("event_id"),
            "subject": sid,
            "from_stage": from_stage,
            "to_stage": to_stage,
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "timestamp": ev.get("timestamp"),
            "rationale": ev.get("rationale"),
        }
        st.setdefault("v3_stage_history", []).append(rec)
        ent = (st.get("entities") or {}).get(sid)
        if ent is None or ent.get("kind") == "project" or p.get("scope") == "project":
            st["v3_lifecycle_stage"] = to_stage
        if ent is not None:
            edata = copy.deepcopy(ent.get("data") or {})
            ent["data"] = edata
            edata["lifecycle_stage"] = to_stage
            if p.get("as_built_deviations"):
                edata.setdefault("as_built_deviations", []).extend(copy.deepcopy(p["as_built_deviations"]))
            bump_entity_version(ent, ev)
        return True

    if t == "option_set.down_selected":
        ent = (st.get("entities") or {}).get(sid)
        if not ent:
            st.setdefault("errors", []).append(f"{ev.get('event_id')}: option_set.down_selected for unknown '{sid}'")
            return True
        edata = copy.deepcopy(ent.get("data") or {})
        ent["data"] = edata
        selected = str(p.get("selected_option") or "").strip()
        rationale = str(p.get("selection_rationale") or ev.get("rationale") or "").strip()
        rej_map = {}
        for r in (p.get("rejected_options") or []):
            if isinstance(r, dict) and r.get("option_id"):
                rej_map[str(r["option_id"])] = str(r.get("reason") or "").strip()
        if isinstance(p.get("rejected_reasons"), dict):
            for k, v in p["rejected_reasons"].items():
                rej_map[str(k)] = str(v or "").strip()
        edata["state"] = "down_selected"
        edata["selected_option"] = selected
        edata["selection_rationale"] = rationale
        edata["down_selected_by"] = ev.get("actor")
        edata["down_selected_at"] = ev.get("timestamp")
        edata["down_selected_event_id"] = ev.get("event_id")
        edata["rejected_options"] = [
            {"option_id": oid, "reason": rsn}
            for oid, rsn in sorted(rej_map.items())
        ]
        # Retain losing options as first-class rejected_alternative records (complete versions["1"])
        options_by_id = {}
        for o in (edata.get("options") or []):
            if isinstance(o, dict) and o.get("id"):
                options_by_id[str(o["id"])] = copy.deepcopy(o)
        rej_ids = []
        for oid, rsn in sorted(rej_map.items()):
            slug = "".join(c if c.isalnum() or c in "_-" else "_" for c in oid.lower())
            base_slug = "".join(c if c.isalnum() or c in "_-" else "_" for c in sid.lower().replace("option_set.", ""))
            ra_id = f"rejected_alternative.{base_slug}_{slug}"
            rej_ids.append(ra_id)
            ra_data = {
                "option_set_id": sid,
                "option_id": oid,
                "selected_option": selected,
                "reason": rsn,
                "option_snapshot": options_by_id.get(oid, {"id": oid}),
            }
            st.setdefault("entities", {})[ra_id] = make_initial_entity(
                ra_id,
                "rejected_alternative",
                f"Rejected option {oid} from {sid}",
                "Verified",
                ra_data,
                ev,
                refs=[sid],
            )
        edata["rejected_alternative_ids"] = rej_ids
        bump_entity_version(ent, ev)
        return True

    return False
