"""v3 Phase 4 MCP tool definitions and argv dispatch (external systems, external models, 3D CAD adapter, import_debt, roundtrip)."""
import json


def _jstr(val):
    return val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)


def _add_opt(argv, flag, val):
    if val is not None:
        argv.extend([flag, str(val)])


def phase4_tool_definitions():
    wprops = {
        "role": {"type": "string"},
        "actor": {"type": "string"},
        "rationale": {"type": "string"},
        "external_system": {"type": "string"},
        "dry_run": {"type": "boolean"},
    }
    return [
        {
            "name": "ext_system_register",
            "description": "Register an external system in manifest.external_systems with role a, b, or c (INV-04).",
            "inputSchema": {"type": "object", "required": ["system_id", "system_role", "role", "rationale"],
                            "properties": {"system_id": {"type": "string"}, "system_role": {"type": "string", "enum": ["a", "b", "c"]},
                                           "name": {"type": "string"}, "bound_external_model": {"type": "boolean"},
                                           "deliverable_classes": {"type": ["array", "string"]}, "description": {"type": "string"}, **wprops}},
        },
        {
            "name": "ext_system_list",
            "description": "List registered external systems and their declared roles.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "ext_model_register",
            "description": "Register a bound external model file by content hash with mapped inputs/outputs (INV-18).",
            "inputSchema": {"type": "object", "required": ["model_id", "system", "model_sha256", "input_map", "output_map", "role", "rationale"],
                            "properties": {"model_id": {"type": "string"}, "system": {"type": "string"}, "model_sha256": {"type": "string"},
                                           "model_uri": {"type": "string"}, "input_map": {"type": "object"}, "output_map": {"type": "object"},
                                           "deliverable_class": {"type": "string"}, "metadata": {"type": "object"}, "title": {"type": "string"}, **wprops}},
        },
        {
            "name": "ext_model_push",
            "description": "Export stamped store inputs for an external model run (MCP or manual sheet).",
            "inputSchema": {"type": "object", "required": ["model_id", "role", "rationale"],
                            "properties": {"model_id": {"type": "string"}, "input_set": {"type": "string"}, "baseline": {"type": "string"},
                                           "transport": {"type": "string", "enum": ["mcp", "manual_sheet"]}, "out_sheet": {"type": "string"}, **wprops}},
        },
        {
            "name": "ext_model_pull",
            "description": "Pull external model results through the gate with stamp, model hash, and read-back drift check (INV-18).",
            "inputSchema": {"type": "object", "required": ["model_id", "stamp", "model_sha256", "readback", "outputs", "role", "rationale"],
                            "properties": {"model_id": {"type": "string"}, "stamp": {"type": "object"}, "model_sha256": {"type": "string"},
                                           "readback": {"type": "object"}, "outputs": {"type": "object"},
                                           "drift_mode": {"type": "string", "enum": ["reject", "provisional"]},
                                           "allow_model_update": {"type": "boolean"}, **wprops}},
        },
        {
            "name": "ext_model_status",
            "description": "Read external model binding status, suspect flags, and drift diffs.",
            "inputSchema": {"type": "object", "properties": {"model_id": {"type": "string"}}},
        },
        {
            "name": "cad_write",
            "description": "Role (b) 3D CAD / plot-plan adapter write of store-owned geometry and attributes through the gate.",
            "inputSchema": {"type": "object", "required": ["entity_id", "external_system", "geometry", "role", "rationale"],
                            "properties": {"entity_id": {"type": "string"}, "geometry": {"type": "object"}, "attributes": {"type": "object"},
                                           "kind": {"type": "string"}, "title": {"type": "string"}, **wprops}},
        },
        {
            "name": "cad_show",
            "description": "Read store-owned 3D / plot-plan geometry for an entity.",
            "inputSchema": {"type": "object", "required": ["entity_id"], "properties": {"entity_id": {"type": "string"}}},
        },
        {
            "name": "import_debt_open",
            "description": "Open a temporary brownfield import_debt item linked to a source passage.",
            "inputSchema": {"type": "object", "required": ["debt_id", "doc_id", "span_text", "reason", "role", "rationale"],
                            "properties": {"debt_id": {"type": "string"}, "doc_id": {"type": "string"}, "span_text": {"type": "string"},
                                           "reason": {"type": "string"}, "rev": {"type": "string"}, "page": {"type": "integer"},
                                           "field": {"type": "string"}, "target_schema_item": {"type": "string"},
                                           "affected_entities": {"type": ["array", "string"]}, "title": {"type": "string"}, **wprops}},
        },
        {
            "name": "import_debt_reconcile",
            "description": "Reconcile an open import_debt item as modeled or excluded_non_engineering.",
            "inputSchema": {"type": "object", "required": ["debt_id", "status", "resolution_note", "role", "rationale"],
                            "properties": {"debt_id": {"type": "string"}, "status": {"type": "string", "enum": ["modeled", "excluded_non_engineering"]},
                                           "resolution_note": {"type": "string"}, "modeled_in": {"type": ["array", "string"]}, **wprops}},
        },
        {
            "name": "import_debt_list",
            "description": "List open (or all) import_debt items in the store.",
            "inputSchema": {"type": "object", "properties": {"all": {"type": "boolean"}}},
        },
        {
            "name": "roundtrip_diff",
            "description": "Score a brownfield source document against a store-regenerated document (modeled, debt-held, lost).",
            "inputSchema": {"type": "object", "required": ["source", "regenerated"],
                            "properties": {"source": {"type": "string"}, "regenerated": {"type": "string"}}},
        },
    ]


def phase4_tool_args_to_argv(name, args):
    a = args if isinstance(args, dict) else {}

    def _w(argv):
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--external-system", a.get("external_system"))
        if a.get("dry_run"):
            argv.append("--dry-run")
        return argv

    if name == "ext_system_register":
        argv = ["ext-system", "register", str(a["system_id"])]
        _add_opt(argv, "--system-role", a.get("system_role"))
        _add_opt(argv, "--name", a.get("name"))
        if a.get("bound_external_model"):
            argv.append("--bound-external-model")
        if a.get("deliverable_classes") is not None:
            _add_opt(argv, "--deliverable-classes", _jstr(a["deliverable_classes"]))
        _add_opt(argv, "--description", a.get("description"))
        return _w(argv)
    if name == "ext_system_list":
        return ["ext-system", "list"]
    if name == "ext_model_register":
        argv = ["ext-model", "register", str(a["model_id"])]
        _add_opt(argv, "--system", a.get("system"))
        _add_opt(argv, "--model-sha256", a.get("model_sha256"))
        _add_opt(argv, "--model-uri", a.get("model_uri"))
        _add_opt(argv, "--input-map", _jstr(a["input_map"]))
        _add_opt(argv, "--output-map", _jstr(a["output_map"]))
        _add_opt(argv, "--deliverable-class", a.get("deliverable_class"))
        if a.get("metadata") is not None:
            _add_opt(argv, "--metadata", _jstr(a["metadata"]))
        _add_opt(argv, "--title", a.get("title"))
        return _w(argv)
    if name == "ext_model_push":
        argv = ["ext-model", "push", str(a["model_id"])]
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--baseline", a.get("baseline"))
        _add_opt(argv, "--transport", a.get("transport"))
        _add_opt(argv, "--out-sheet", a.get("out_sheet"))
        return _w(argv)
    if name == "ext_model_pull":
        argv = ["ext-model", "pull", str(a["model_id"])]
        _add_opt(argv, "--stamp", _jstr(a["stamp"]))
        _add_opt(argv, "--model-sha256", a.get("model_sha256"))
        _add_opt(argv, "--readback", _jstr(a["readback"]))
        _add_opt(argv, "--outputs", _jstr(a["outputs"]))
        _add_opt(argv, "--drift-mode", a.get("drift_mode"))
        if a.get("allow_model_update"):
            argv.append("--allow-model-update")
        return _w(argv)
    if name == "ext_model_status":
        argv = ["ext-model", "status"]
        if a.get("model_id"):
            argv.append(str(a["model_id"]))
        return argv
    if name == "cad_write":
        argv = ["cad", "write", str(a["entity_id"])]
        _add_opt(argv, "--geometry", _jstr(a["geometry"]))
        if a.get("attributes") is not None:
            _add_opt(argv, "--attributes", _jstr(a["attributes"]))
        _add_opt(argv, "--kind", a.get("kind"))
        _add_opt(argv, "--title", a.get("title"))
        return _w(argv)
    if name == "cad_show":
        return ["cad", "show", str(a["entity_id"])]
    if name == "import_debt_open":
        argv = ["import-debt", "open", str(a["debt_id"])]
        _add_opt(argv, "--doc-id", a.get("doc_id"))
        _add_opt(argv, "--span-text", a.get("span_text"))
        _add_opt(argv, "--reason", a.get("reason"))
        _add_opt(argv, "--rev", a.get("rev"))
        _add_opt(argv, "--page", a.get("page"))
        _add_opt(argv, "--field", a.get("field"))
        _add_opt(argv, "--target-schema-item", a.get("target_schema_item"))
        if a.get("affected_entities") is not None:
            _add_opt(argv, "--affected-entities", _jstr(a["affected_entities"]))
        _add_opt(argv, "--title", a.get("title"))
        return _w(argv)
    if name == "import_debt_reconcile":
        argv = ["import-debt", "reconcile", str(a["debt_id"])]
        _add_opt(argv, "--status", a.get("status"))
        _add_opt(argv, "--resolution-note", a.get("resolution_note"))
        if a.get("modeled_in") is not None:
            _add_opt(argv, "--modeled-in", _jstr(a["modeled_in"]))
        return _w(argv)
    if name == "import_debt_list":
        argv = ["import-debt", "list"]
        if a.get("all"):
            argv.append("--all")
        return argv
    if name == "roundtrip_diff":
        return ["roundtrip", "diff", str(a["source"]), str(a["regenerated"])]
    return None
