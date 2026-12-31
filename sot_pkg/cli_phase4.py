"""v3 Phase 4 CLI: external-system role registry, external model bindings, Role (b) 3D CAD adapter, import_debt, and roundtrip diff."""
import argparse
import hashlib
import json

from .commit_gate import commit_events_locked
from .core import SotError, cached_state, manifest
from .external_models_v3 import compute_push_stamp, extract_mapped_inputs
from .external_systems_v3 import VALID_EXTERNAL_ROLES, _manifest_external_systems, sync_external_system_to_manifest
from .roundtrip_v3 import DEBT_RESOLVED_STATUSES, open_import_debt, roundtrip_diff

PHASE4_VERB_SUBS = (
    ("ext-system", "register"),
    ("ext-system", "list"),
    ("ext-model", "register"),
    ("ext-model", "push"),
    ("ext-model", "pull"),
    ("ext-model", "status"),
    ("cad", "write"),
    ("cad", "show"),
    ("import-debt", "open"),
    ("import-debt", "reconcile"),
    ("import-debt", "list"),
    ("roundtrip", "diff"),
)


def _out(doc):
    print(json.dumps(doc, indent=2, ensure_ascii=False))


def _jparse(raw, flag):
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise SotError(f"{flag}: invalid JSON ({e})")


def _csv_or_json_list(raw, flag):
    if not raw:
        return []
    s = str(raw).strip()
    if s.startswith("["):
        val = _jparse(s, flag)
        if not isinstance(val, list):
            raise SotError(f"{flag}: expected JSON array or comma-separated list")
        return [str(x).strip() for x in val if str(x).strip()]
    return [x.strip() for x in s.split(",") if x.strip()]


def _add_write_args(ap):
    ap.add_argument("--role", required=True, help="Actor role (e.g. admin, contributor, reviewer)")
    ap.add_argument("--actor", default=None, help="Actor ID (optional if bound by principal token)")
    ap.add_argument("--rationale", required=True, help="Reason for this commit")
    ap.add_argument("--external-system", default=None, help="Registered external system ID originating this write (INV-04)")
    ap.add_argument("--dry-run", action="store_true", help="Validate without appending to log")


def _commit_one(ev_type, subject, payload, a, evidence=None):
    ev = {
        "type": ev_type,
        "subject": subject,
        "role": a.role,
        "actor": a.actor or f"{a.role}.cli",
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": list(evidence or []),
        "payload": payload,
    }
    if getattr(a, "external_system", None):
        ev["external_system"] = a.external_system
        payload.setdefault("external_system", a.external_system)
    sealed = commit_events_locked([ev], dry_run=bool(getattr(a, "dry_run", False)))
    _out({"ok": True, "type": ev_type, "subject": subject, "events": [e["event_id"] for e in sealed]})
    return 0


# ---------- ext-system ----------

def cmd_ext_system_register(a):
    payload = {
        "system_id": a.system_id,
        "name": a.name or a.system_id,
        "system_role": a.system_role,
        "bound_external_model": bool(a.bound_external_model),
        "deliverable_classes": _csv_or_json_list(a.deliverable_classes, "--deliverable-classes"),
        "description": a.description or "",
    }
    ev = {
        "type": "external_system.registered",
        "subject": a.system_id,
        "role": a.role,
        "actor": a.actor or f"{a.role}.cli",
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [],
        "payload": payload,
    }
    sealed = commit_events_locked([ev], dry_run=bool(a.dry_run))
    if not a.dry_run:
        sync_external_system_to_manifest({
            "id": a.system_id,
            "name": payload["name"],
            "role": payload["system_role"],
            "bound_external_model": payload["bound_external_model"],
            "deliverable_classes": payload["deliverable_classes"],
            "description": payload["description"],
        })
    _out({"ok": True, "system_id": a.system_id, "role": a.system_role, "events": [e["event_id"] for e in sealed]})
    return 0


def cmd_ext_system_list(_a):
    st = cached_state()
    reg = _manifest_external_systems(st, mdoc=manifest())
    _out({"external_systems": [reg[k] for k in sorted(reg)]})
    return 0


# ---------- ext-model ----------

def cmd_ext_model_register(a):
    payload = {
        "system_id": a.system,
        "title": a.title or a.model_id,
        "model_file": {"sha256": a.model_sha256, "uri": a.model_uri or f"file://{a.model_id}"},
        "input_map": _jparse(a.input_map, "--input-map"),
        "output_map": _jparse(a.output_map, "--output-map"),
        "metadata": _jparse(a.metadata, "--metadata") if a.metadata else {},
    }
    if a.deliverable_class:
        payload["deliverable_class"] = a.deliverable_class
    return _commit_one("external_model.registered", a.model_id, payload, a)


def cmd_ext_model_push(a):
    st = cached_state()
    ent = (st.get("entities") or {}).get(a.model_id)
    if not ent or ent.get("kind") != "external_model":
        raise SotError(f"[INV-18.unknown_model] unknown external_model '{a.model_id}'")
    d = ent.get("data") or {}
    pushed_inputs = extract_mapped_inputs(st, d.get("input_map") or {}, input_set=a.input_set, strict=True)
    stamp = compute_push_stamp(st, baseline_id=a.baseline or a.input_set or "head")
    sheet_doc = {
        "model_id": a.model_id,
        "system_id": d.get("system_id"),
        "model_sha256": (d.get("model_file") or {}).get("sha256"),
        "stamp": stamp,
        "transport": a.transport,
        "inputs": pushed_inputs,
    }
    sheet_bytes = json.dumps(sheet_doc, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
    sheet_sha = hashlib.sha256(sheet_bytes).hexdigest()
    if a.out_sheet and not a.dry_run:
        with open(a.out_sheet, "wb") as f:
            f.write(sheet_bytes + b"\n")
    payload = {
        "stamp": stamp,
        "input_set": a.input_set,
        "transport": a.transport,
        "pushed_inputs": pushed_inputs,
        "sheet_sha256": sheet_sha,
    }
    ev = {
        "type": "external_model.pushed",
        "subject": a.model_id,
        "role": a.role,
        "actor": a.actor or f"{a.role}.cli",
        "rationale": a.rationale,
        "status": "Preliminary",
        "evidence": [],
        "payload": payload,
    }
    if getattr(a, "external_system", None):
        ev["external_system"] = a.external_system
        payload["external_system"] = a.external_system
    sealed = commit_events_locked([ev], dry_run=bool(a.dry_run))
    _out({
        "ok": True,
        "model_id": a.model_id,
        "stamp": stamp,
        "pushed_inputs": pushed_inputs,
        "transport": a.transport,
        "sheet_sha256": sheet_sha,
        "events": [e["event_id"] for e in sealed],
    })
    return 0


def cmd_ext_model_pull(a):
    payload = {
        "stamp": _jparse(a.stamp, "--stamp"),
        "model_sha256": a.model_sha256,
        "readback_inputs": _jparse(a.readback, "--readback"),
        "outputs": _jparse(a.outputs, "--outputs"),
        "drift_mode": a.drift_mode,
        "allow_model_update": bool(a.allow_model_update),
    }
    return _commit_one("external_model.pulled", a.model_id, payload, a)


def cmd_ext_model_status(a):
    st = cached_state()
    ents = st.get("entities") or {}
    if a.model_id:
        ent = ents.get(a.model_id)
        if not ent or ent.get("kind") != "external_model":
            raise SotError(f"unknown external_model '{a.model_id}'")
        _out({"model_id": a.model_id, "version": ent.get("version"), "data": ent.get("data")})
        return 0
    items = [
        {
            "id": eid,
            "system_id": (e.get("data") or {}).get("system_id"),
            "model_sha256": ((e.get("data") or {}).get("model_file") or {}).get("sha256"),
            "suspect": bool((e.get("data") or {}).get("suspect")),
            "suspect_reason": (e.get("data") or {}).get("suspect_reason"),
            "provisional": bool((e.get("data") or {}).get("provisional")),
            "drift_detected": bool((e.get("data") or {}).get("drift_detected")),
        }
        for eid, e in sorted(ents.items())
        if e.get("kind") == "external_model"
    ]
    _out({"external_models": items})
    return 0


# ---------- cad (Role b 3D CAD / plot-plan adapter) ----------

def cmd_cad_write(a):
    from .gov_principals import get_principal_context
    eff_ext = a.external_system or get_principal_context().get("external_system")
    if not eff_ext:
        raise SotError("cad write requires an authenticated Role (b) external-system principal (or --external-system)")
    payload = {
        "external_system": eff_ext,
        "geometry": _jparse(a.geometry, "--geometry"),
        "attributes": _jparse(a.attributes, "--attributes") if a.attributes else {},
    }
    if a.kind:
        payload["kind"] = a.kind
    if a.title:
        payload["title"] = a.title
    return _commit_one("cad.geometry_updated", a.entity_id, payload, a)


def cmd_cad_show(a):
    st = cached_state()
    ent = (st.get("entities") or {}).get(a.entity_id)
    if not ent:
        raise SotError(f"unknown entity '{a.entity_id}'")
    _out({
        "entity_id": a.entity_id,
        "kind": ent.get("kind"),
        "version": ent.get("version"),
        "geometry_3d": (ent.get("data") or {}).get("geometry_3d"),
        "data": ent.get("data"),
    })
    return 0


# ---------- import-debt & roundtrip ----------

def cmd_import_debt_open(a):
    sp = {"doc_id": a.doc_id, "span_text": a.span_text}
    if a.rev:
        sp["rev"] = a.rev
    if a.page is not None:
        sp["page"] = a.page
    if a.field:
        sp["field"] = a.field
    payload = {
        "title": a.title or a.debt_id,
        "source_passage": sp,
        "reason": a.reason,
        "target_schema_item": a.target_schema_item,
        "affected_entities": _csv_or_json_list(a.affected_entities, "--affected-entities"),
    }
    return _commit_one("import_debt.opened", a.debt_id, payload, a)


def cmd_import_debt_reconcile(a):
    payload = {
        "status": a.status,
        "resolution_note": a.resolution_note,
        "modeled_in": _csv_or_json_list(a.modeled_in, "--modeled-in"),
    }
    return _commit_one("import_debt.reconciled", a.debt_id, payload, a)


def cmd_import_debt_list(a):
    st = cached_state()
    if a.all:
        items = [
            {"id": eid, **(e.get("data") or {})}
            for eid, e in sorted((st.get("entities") or {}).items())
            if e.get("kind") == "import_debt"
        ]
    else:
        items = open_import_debt(st)
    _out({"import_debt": items, "open_count": len(open_import_debt(st))})
    return 0


def cmd_roundtrip_diff(a):
    st = None
    try:
        st = cached_state()
    except Exception:
        st = None
    res = roundtrip_diff(a.source, a.regenerated, st=st)
    _out(res)
    return 0


# ---------- Parser wiring ----------

def _configure_subparser(ap, key):
    if key == ("ext-system", "register"):
        ap.add_argument("system_id")
        ap.add_argument("--system-role", required=True, choices=list(VALID_EXTERNAL_ROLES),
                        help="External system role: a=generated view, b=authoring tool writing through gate, c=non-engineering SoR")
        ap.add_argument("--name", default=None)
        ap.add_argument("--bound-external-model", action="store_true",
                        help="Allow Role (b) system to register bound external models (INV-17/INV-18)")
        ap.add_argument("--deliverable-classes", default=None, help="CSV or JSON array of allowed deliverable classes")
        ap.add_argument("--description", default=None)
        _add_write_args(ap)
        return cmd_ext_system_register
    if key == ("ext-system", "list"):
        return cmd_ext_system_list
    if key == ("ext-model", "register"):
        ap.add_argument("model_id")
        ap.add_argument("--system", required=True, help="Registered Role (b) external system ID")
        ap.add_argument("--model-sha256", required=True, help="Content SHA-256 hash of the bound model file")
        ap.add_argument("--model-uri", default=None)
        ap.add_argument("--input-map", required=True, help="JSON object: model_input -> {entity, field}")
        ap.add_argument("--output-map", required=True, help="JSON object: model_output -> {entity, field}")
        ap.add_argument("--deliverable-class", default=None)
        ap.add_argument("--metadata", default=None, help="JSON object of unmapped model settings (e.g. thermo package)")
        ap.add_argument("--title", default=None)
        _add_write_args(ap)
        return cmd_ext_model_register
    if key == ("ext-model", "push"):
        ap.add_argument("model_id")
        ap.add_argument("--input-set", default=None)
        ap.add_argument("--baseline", default=None)
        ap.add_argument("--transport", default="mcp", choices=["mcp", "manual_sheet"])
        ap.add_argument("--out-sheet", default=None, help="Optional path to write stamped JSON input sheet")
        _add_write_args(ap)
        return cmd_ext_model_push
    if key == ("ext-model", "pull"):
        ap.add_argument("model_id")
        ap.add_argument("--stamp", required=True, help="JSON stamp from ext-model push")
        ap.add_argument("--model-sha256", required=True, help="SHA-256 hash of model file used for run")
        ap.add_argument("--readback", required=True, help="JSON object of actual model inputs read back")
        ap.add_argument("--outputs", required=True, help="JSON object of model outputs to write to store")
        ap.add_argument("--drift-mode", default="reject", choices=["reject", "provisional"])
        ap.add_argument("--allow-model-update", action="store_true")
        _add_write_args(ap)
        return cmd_ext_model_pull
    if key == ("ext-model", "status"):
        ap.add_argument("model_id", nargs="?", default=None)
        return cmd_ext_model_status
    if key == ("cad", "write"):
        ap.add_argument("entity_id")
        ap.add_argument("--geometry", required=True, help="JSON 3D/plot-plan geometry; allowed keys: origin, bounds, envelope, orientation, nozzles, ports, centerline, level, sheet, unit, coord_frame")
        ap.add_argument("--attributes", default=None, help="Optional JSON engineering attributes to write through the gate")
        ap.add_argument("--kind", default=None, help="Entity kind when creating a new plot/equipment object")
        ap.add_argument("--title", default=None)
        _add_write_args(ap)
        return cmd_cad_write
    if key == ("cad", "show"):
        ap.add_argument("entity_id")
        return cmd_cad_show
    if key == ("import-debt", "open"):
        ap.add_argument("debt_id")
        ap.add_argument("--doc-id", required=True)
        ap.add_argument("--span-text", required=True)
        ap.add_argument("--reason", required=True)
        ap.add_argument("--rev", default=None)
        ap.add_argument("--page", type=int, default=None)
        ap.add_argument("--field", default=None, help="Optional source field name covered by this debt item")
        ap.add_argument("--target-schema-item", default=None)
        ap.add_argument("--affected-entities", default=None, help="CSV or JSON array of entity IDs marked provisional")
        ap.add_argument("--title", default=None)
        _add_write_args(ap)
        return cmd_import_debt_open
    if key == ("import-debt", "reconcile"):
        ap.add_argument("debt_id")
        ap.add_argument("--status", required=True, choices=list(DEBT_RESOLVED_STATUSES))
        ap.add_argument("--resolution-note", required=True)
        ap.add_argument("--modeled-in", default=None, help="CSV or JSON array of entity/field refs where modeled")
        _add_write_args(ap)
        return cmd_import_debt_reconcile
    if key == ("import-debt", "list"):
        ap.add_argument("--all", action="store_true", help="Include reconciled debt items")
        return cmd_import_debt_list
    if key == ("roundtrip", "diff"):
        ap.add_argument("source", help="Path to source brownfield document")
        ap.add_argument("regenerated", help="Path to store-regenerated document")
        return cmd_roundtrip_diff
    raise SotError(f"unknown Phase 4 command {key}")


def build_phase4_subparser(key):
    ap = argparse.ArgumentParser(prog=f"sot.py {key[0]} {key[1]}")
    fn = _configure_subparser(ap, key)
    return ap, fn


def register_phase4_subparsers(sp):
    """Register v3 Phase 4 command groups on the main CLI parser so --help and group help list them."""
    groups = {
        "ext-system": ("v3 external-system role registry (a/b/c, INV-04)", [
            ("register", "register an external system with role a, b, or c"),
            ("list", "list registered external systems and roles"),
        ]),
        "ext-model": ("v3 bound external models: register, push, pull, drift check (INV-18)", [
            ("register", "register a bound external model file by hash with input/output map"),
            ("push", "export stamped inputs for an external model run (MCP or manual sheet)"),
            ("pull", "pull results with stamp, model hash, and read-back drift check"),
            ("status", "show external model binding status, suspect, and drift state"),
        ]),
        "cad": ("v3 Role (b) 3D CAD / plot-plan adapter writing through the gate", [
            ("write", "write store-owned 3D/plot-plan geometry and attributes through the gate"),
            ("show", "inspect store-owned 3D/plot-plan geometry for an entity"),
        ]),
        "import-debt": ("v3 temporary brownfield import_debt lifecycle", [
            ("open", "record unmodeled brownfield content as temporary import_debt"),
            ("reconcile", "reconcile import_debt as modeled or excluded_non_engineering"),
            ("list", "list open (or all) import_debt items"),
        ]),
        "roundtrip": ("v3 brownfield document round-trip diff scorer", [
            ("diff", "compare source vs store-regenerated document (modeled, debt-held, lost)"),
        ]),
    }
    for gname, (ghelp, subs) in groups.items():
        gp = sp.add_parser(gname, help=ghelp)
        gsp = gp.add_subparsers(dest=f"{gname.replace('-', '_')}_cmd", required=True)
        for sname, shelp in subs:
            subp = gsp.add_parser(sname, help=shelp)
            fn = _configure_subparser(subp, (gname, sname))
            subp.set_defaults(fn=fn)
