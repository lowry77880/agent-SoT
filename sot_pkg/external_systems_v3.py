"""v3 Phase 4: External-system role registry (INV-04), project deliverable policy (INV-17), and Role (b) 3D CAD / plot-plan adapter."""
import copy; from .perf_cache import lazy_copy as _lazy_copy
import json
import os

from .core import SotError, manifest
from .gov_principals import get_principal_context
from .lifecycle_v3 import bump_entity_version, make_initial_entity
from .stages import is_stage_envelope
from .v3_registry import is_v3_store

VALID_EXTERNAL_ROLES = ("a", "b", "c")

# Role (c) systems (historians, ERP, CMMS) own non-engineering/high-volume data and may only
# write derived operating readings, evidence records, or inspection findings with a source_pointer.
ROLE_C_ALLOWED_EVENTS = frozenset({
    "entity.created",
    "entity.revised",
    "finding.opened",
    "reference.recorded",
})


def _manifest_external_systems(st, mdoc=None):
    """Return normalized external_systems registry list from manifest + folded state."""
    m = mdoc if isinstance(mdoc, dict) else (manifest() or {})
    by_id = {}
    for item in (m.get("external_systems") or []):
        if isinstance(item, dict) and item.get("id"):
            by_id[str(item["id"])] = copy.deepcopy(item)
    for sid, item in ((st or {}).get("external_systems") or {}).items():
        if isinstance(item, dict):
            by_id[str(sid)] = copy.deepcopy(item)
    return by_id


def validate_external_systems_manifest(st, mdoc=None):
    """Validate manifest.external_systems[] role exclusivity (INV-04). Returns list of error strings."""
    m = mdoc if isinstance(mdoc, dict) else (manifest() or {})
    raw = m.get("external_systems")
    if raw is None:
        return []
    if not isinstance(raw, list):
        return ["[INV-04.invalid_registry] manifest.external_systems must be a list"]
    errors = []
    seen = set()
    for idx, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"[INV-04.invalid_registry] manifest.external_systems[{idx}] must be an object")
            continue
        sid = str(item.get("id") or "").strip()
        role = str(item.get("role") or "").strip().lower()
        if not sid:
            errors.append(f"[INV-04.invalid_registry] manifest.external_systems[{idx}] missing non-empty 'id'")
            continue
        if sid in seen:
            errors.append(f"[INV-04.role_exclusivity] duplicate external system id '{sid}' in manifest.external_systems")
        seen.add(sid)
        if role not in VALID_EXTERNAL_ROLES:
            errors.append(
                f"[INV-04.role_exclusivity] external system '{sid}' must declare exactly one role in (a, b, c), got '{item.get('role')}'"
            )
    return errors


def sync_external_system_to_manifest(entry, root_dir=None):
    """Persist registered external_system into manifest.json external_systems[] so manifest & log stay aligned."""
    from . import core as _core
    root = root_dir or _core.ROOT
    if not root:
        return
    mpath = os.path.join(root, "manifest.json")
    if not os.path.exists(mpath):
        return
    with open(mpath, "r", encoding="utf-8") as f:
        mdoc = json.load(f)
    lst = [x for x in (mdoc.get("external_systems") or []) if isinstance(x, dict) and x.get("id") != entry["id"]]
    lst.append(copy.deepcopy(entry))
    lst.sort(key=lambda x: str(x.get("id") or ""))
    mdoc["external_systems"] = lst
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(mdoc, f, indent=2, ensure_ascii=False)
        f.write("\n")


def project_allows_external_deliverable(st, system_entry, deliverable_class=None, mdoc=None):
    """Check per-project INV-17 policy for whether a deliverable_class / bound external model is allowed."""
    if not isinstance(system_entry, dict):
        return False, "external system entry missing"
    if str(system_entry.get("role") or "").lower() != "b":
        return False, f"bound external models require Role (b), got Role ({system_entry.get('role')})"
    if not system_entry.get("bound_external_model"):
        return False, f"external system '{system_entry.get('id')}' does not have bound_external_model=true"
    if not deliverable_class:
        return True, ""
    # Check project policy override if present (manifest or authority_policy.external_deliverables)
    m = mdoc if isinstance(mdoc, dict) else (manifest() or {})
    pol = (st or {}).get("authority_policy") or m.get("authority_policy") or {}
    ext_pol = pol.get("external_deliverables")
    if isinstance(ext_pol, dict):
        mode = str(ext_pol.get(deliverable_class) or ext_pol.get("default") or "").lower()
        if mode in ("store_rendered_only", "deny", "forbid"):
            return False, (
                f"[INV-17.external_deliverable_disallowed] project policy sets deliverable class "
                f"'{deliverable_class}' to store-rendered only"
            )
    allowed_classes = system_entry.get("deliverable_classes")
    if isinstance(allowed_classes, list) and allowed_classes and deliverable_class not in allowed_classes:
        return False, (
            f"[INV-17.deliverable_class_mismatch] external system '{system_entry.get('id')}' "
            f"is not authorized for deliverable class '{deliverable_class}' (allowed: {', '.join(allowed_classes)})"
        )
    return True, ""


def _is_role_c_derived_write(ev, sim_ents):
    """Return True iff ev is an allowed Role (c) derived-fact write (evidence, finding, or as_operated stage)."""
    t = ev.get("type")
    p = ev.get("payload") or {}
    if t == "finding.opened" or t == "reference.recorded":
        return True
    if t == "entity.created":
        return p.get("kind") in ("evidence", "finding")
    if t == "entity.revised":
        ent = sim_ents.get(ev.get("subject"))
        if ent and ent.get("kind") == "evidence":
            return True
        data = p.get("data")
        if isinstance(data, dict) and data:
            prev_data = (ent.get("data") or {}) if isinstance(ent, dict) else {}
            for fk, v in data.items():
                if not is_stage_envelope(v):
                    return False
                stgs = v.get("stages") or {}
                if "as_operated" not in stgs:
                    return False
                prev_v = prev_data.get(fk)
                if is_stage_envelope(prev_v):
                    if v.get("governing") != prev_v.get("governing"):
                        return False
                    prev_stgs = prev_v.get("stages") or {}
                    for sk, sv in stgs.items():
                        if sk != "as_operated" and sv != prev_stgs.get(sk):
                            return False
                else:
                    if prev_v is not None and v.get("governing") == "as_operated":
                        return False
                    for sk, sv in stgs.items():
                        if sk != "as_operated" and not (sv == prev_v or (isinstance(sv, dict) and sv.get("value") == prev_v)):
                            return False
            return True
    return False


def _validate_cad_geometry(geom):
    """Validate Role (b) 3D CAD / plot-plan store-owned geometry payload."""
    if not isinstance(geom, dict) or not geom:
        raise SotError("[INV-04.invalid_cad_geometry] cad.geometry_updated requires non-empty geometry object")
    allowed = {"origin", "bounds", "envelope", "orientation", "nozzles", "ports", "centerline", "level", "sheet", "unit", "coord_frame", "frame_id", "rotation", "shapes", "segments", "stage"}
    unknown = sorted(k for k in geom if k not in allowed)
    if unknown:
        raise SotError(f"[INV-04.invalid_cad_geometry] unknown geometry key(s): {', '.join(unknown)}")
    if "origin" in geom:
        o = geom["origin"]
        if not (isinstance(o, list) and len(o) in (2, 3) and all(isinstance(x, (int, float)) for x in o)):
            raise SotError("[INV-04.invalid_cad_geometry] geometry.origin must be a [x,y] or [x,y,z] numeric array")
    if "bounds" in geom:
        b = geom["bounds"]
        if not (isinstance(b, dict) and {"min", "max"} <= set(b.keys())):
            raise SotError("[INV-04.invalid_cad_geometry] geometry.bounds must have numeric 'min' and 'max' arrays")
    if "centerline" in geom:
        cl = geom["centerline"]
        if not (isinstance(cl, list) and len(cl) >= 2 and all(isinstance(pt, list) and len(pt) in (2, 3) for pt in cl)):
            raise SotError("[INV-04.invalid_cad_geometry] geometry.centerline must be a list of >=2 [x,y,(z)] points")


def check_external_system_events(base_st, sealed_list, mdoc=None):
    """Commit-gate enforcement of INV-04 external-system role taxonomy and Role (b) 3D CAD / plot-plan writes."""
    if not is_v3_store(base_st, mdoc):
        return
    reg_errs = validate_external_systems_manifest(base_st, mdoc=mdoc)
    if reg_errs:
        raise SotError("; ".join(reg_errs))

    sim_reg = _manifest_external_systems(base_st, mdoc=mdoc)
    sim_ents = _lazy_copy(base_st.get("entities") or {})

    for ev in sealed_list:
        t = ev.get("type")
        p = ev.get("payload") or {}
        sid = ev.get("subject")

        if t == "external_system.registered":
            sys_id = str(p.get("system_id") or sid or "").strip()
            role = str(p.get("system_role") or p.get("role") or "").strip().lower()
            if not sys_id:
                raise SotError("[INV-04.invalid_registry] external_system.registered requires system_id")
            if role not in VALID_EXTERNAL_ROLES:
                raise SotError(
                    f"[INV-04.role_exclusivity] external system '{sys_id}' must declare role in (a, b, c), got '{p.get('system_role') or p.get('role')}'"
                )
            if p.get("bound_external_model") and role != "b":
                raise SotError(
                    f"[INV-04.role_exclusivity] external system '{sys_id}' with bound_external_model=true must be Role (b), got Role ({role})"
                )
            sim_reg[sys_id] = {
                "id": sys_id,
                "name": str(p.get("name") or sys_id),
                "role": role,
                "bound_external_model": bool(p.get("bound_external_model", False)),
                "deliverable_classes": list(p.get("deliverable_classes") or []),
                "description": str(p.get("description") or ""),
            }
            continue

        # Enforce role taxonomy from authenticated external-system principal (never trust forged payload)
        pctx = get_principal_context()
        bound_ext = pctx.get("external_system") if pctx.get("actor_assurance") == "token_bound" else None
        claimed_ext = ev.get("external_system") or p.get("external_system")
        if bound_ext:
            if claimed_ext and str(claimed_ext).strip() != bound_ext:
                raise SotError(
                    f"[INV-04.external_system_principal_mismatch] claimed external_system '{claimed_ext}' "
                    f"does not match authenticated external system principal '{bound_ext}'"
                )
            ext_id = bound_ext
        elif pctx.get("actor_assurance") == "token_bound" and claimed_ext and t != "external_system.registered":
            raise SotError(
                f"[INV-04.external_system_principal_mismatch] payload claims external_system '{claimed_ext}' "
                "but authenticated principal is not bound to that external system"
            )
        elif claimed_ext and t != "external_system.registered":
            raise SotError(
                f"[INV-04.external_system_auth_required] write declaring external_system '{claimed_ext}' "
                "requires a token-bound principal bound to that external system (fail-closed)"
            )
        else:
            ext_id = None
        if ext_id is not None:
            ext_id = str(ext_id).strip()
            if ext_id not in sim_reg:
                raise SotError(
                    f"[INV-04.undeclared_external_system] external system '{ext_id}' is not registered in manifest.external_systems"
                )
            erole = str(sim_reg[ext_id].get("role") or "").lower()
            if erole == "a":
                raise SotError(
                    f"[INV-04.role_a_read_only] external system '{ext_id}' is Role (a) (generated view) and cannot write '{t}'"
                )
            if erole == "c":
                if t not in ROLE_C_ALLOWED_EVENTS or not _is_role_c_derived_write(ev, sim_ents):
                    raise SotError(
                        f"[INV-04.role_c_pointer_only] external system '{ext_id}' is Role (c) (non-engineering SoR) "
                        f"and cannot perform direct engineering write '{t}'; only derived as_operated readings, evidence, or findings with source_pointer are allowed"
                    )
                sp = p.get("source_pointer") or (p.get("data") or {}).get("source_pointer")
                if not isinstance(sp, dict) or not sp.get("record_ref"):
                    raise SotError(
                        f"[INV-04.role_c_pointer_required] Role (c) write from '{ext_id}' must include source_pointer with record_ref"
                    )

        if t == "cad.geometry_updated":
            ext_sys = str(ext_id or p.get("external_system") or ev.get("external_system") or "").strip()
            if not ext_sys:
                raise SotError("[INV-04.cad_requires_role_b] cad.geometry_updated requires registered Role (b) external_system")
            if ext_sys not in sim_reg:
                raise SotError(f"[INV-04.undeclared_external_system] external system '{ext_sys}' is not registered")
            if str(sim_reg[ext_sys].get("role") or "").lower() != "b":
                raise SotError(
                    f"[INV-04.cad_requires_role_b] cad.geometry_updated requires Role (b) authoring tool, "
                    f"got Role ({sim_reg[ext_sys].get('role')}) for '{ext_sys}'"
                )
            if p.get("private_copy_path") or p.get("authoritative_file"):
                raise SotError(
                    "[INV-04.no_private_copy] Role (b) 3D CAD / plot-plan adapter must write through the gate with no private authoritative copy"
                )
            _validate_cad_geometry(p.get("geometry"))
            if sid not in sim_ents:
                if not p.get("kind"):
                    raise SotError(f"[INV-04.unknown_cad_subject] entity '{sid}' does not exist; pass 'kind' to create it")
                sim_ents[sid] = make_initial_entity(
                    sid, p["kind"], p.get("title") or sid, ev.get("status", "Preliminary"), dict(p.get("attributes") or {}), ev
                )
            sim_ents[sid].setdefault("data", {})["geometry_3d"] = copy.deepcopy(p["geometry"])


def apply_external_system_event(st, ev):
    """Fold external_system.registered and cad.geometry_updated into state."""
    t = ev.get("type")
    p = ev.get("payload") or {}
    sid = ev.get("subject")

    if t == "external_system.registered":
        sys_id = str(p.get("system_id") or sid)
        entry = {
            "id": sys_id,
            "name": str(p.get("name") or sys_id),
            "role": str(p.get("system_role") or p.get("role")).lower(),
            "bound_external_model": bool(p.get("bound_external_model", False)),
            "deliverable_classes": list(p.get("deliverable_classes") or []),
            "description": str(p.get("description") or ""),
            "registered_event": ev.get("event_id"),
            "registered_by": ev.get("actor"),
        }
        st.setdefault("external_systems", {})[sys_id] = entry
        return True

    if t == "cad.geometry_updated":
        ents = st.setdefault("entities", {})
        attrs = dict(p.get("attributes") or {})
        geom = copy.deepcopy(p.get("geometry") or {})
        geom["authored_by_system"] = p.get("external_system") or ev.get("external_system")
        geom["updated_event"] = ev.get("event_id")
        if sid not in ents:
            data = dict(attrs)
            data["geometry_3d"] = geom
            ents[sid] = make_initial_entity(sid, p.get("kind") or "plot_object", p.get("title") or sid, ev.get("status", "Preliminary"), data, ev)
        else:
            ent = ents[sid]
            data = ent.setdefault("data", {})
            for k, v in attrs.items():
                data[k] = copy.deepcopy(v)
            data["geometry_3d"] = geom
            bump_entity_version(ent, ev)
        return True

    return False
