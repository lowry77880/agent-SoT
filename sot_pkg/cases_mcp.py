"""MCP tool schemas (no role enums) and CLI argv mapping for Multi-Case Operating Envelopes (§3.14, INV-25)."""
import json

_ROLE_PROP = {"type": "string", "minLength": 1}

CASES_MCP_TOOLS = [
    {
        "name": "case_define",
        "description": "Define a new operating_case with sparse field overrides over base or a parent case.",
        "inputSchema": {
            "type": "object",
            "required": ["case_id"],
            "properties": {
                "case_id": {"type": "string"},
                "label": {"type": "string"},
                "category": {"type": "string"},
                "extends": {"type": "string"},
                "scope": {},
                "aliases": {"type": "array", "items": {"type": "string"}},
                "tags": {"type": "array", "items": {"type": "string"}},
                "overrides": {"type": "object"},
                "description": {"type": "string"},
                "activate": {"type": "boolean"},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_override",
        "description": "Update or remove sparse field overrides on an active or draft operating_case.",
        "inputSchema": {
            "type": "object",
            "required": ["case_id", "overrides"],
            "properties": {
                "case_id": {"type": "string"},
                "overrides": {"type": "object"},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_lifecycle",
        "description": "Activate, retire, or reactivate an operating_case (human approver required).",
        "inputSchema": {
            "type": "object",
            "required": ["case_id", "action"],
            "properties": {
                "case_id": {"type": "string"},
                "action": {"type": "string", "enum": ["activate", "retire", "reactivate"]},
                "reason": {"type": "string"},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_list",
        "description": "List registered operating_case records.",
        "inputSchema": {
            "type": "object",
            "properties": {"category": {"type": "string"}, "state": {"type": "string"}},
        },
    },
    {
        "name": "case_show",
        "description": "Show one registered operating_case record.",
        "inputSchema": {"type": "object", "required": ["case_id"], "properties": {"case_id": {"type": "string"}}},
    },
    {
        "name": "case_mark_na",
        "description": "Declare an operating_case not applicable to a multi-case calc binding (human approver required).",
        "inputSchema": {
            "type": "object",
            "required": ["binding_id", "case_id", "reason"],
            "properties": {
                "binding_id": {"type": "string"},
                "case_id": {"type": "string"},
                "reason": {"type": "string"},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_set_define",
        "description": "Define a dynamic or explicit case_set over registered operating cases.",
        "inputSchema": {
            "type": "object",
            "required": ["case_set_id"],
            "properties": {
                "case_set_id": {"type": "string"},
                "mode": {"type": "string", "enum": ["dynamic", "explicit"]},
                "query": {"type": "object"},
                "categories": {"type": "array", "items": {"type": "string"}},
                "cases": {"type": "array", "items": {"type": "string"}},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_set_update",
        "description": "Update an existing case_set query or explicit member list (human approver required).",
        "inputSchema": {
            "type": "object",
            "required": ["case_set_id"],
            "properties": {
                "case_set_id": {"type": "string"},
                "mode": {"type": "string", "enum": ["dynamic", "explicit"]},
                "query": {"type": "object"},
                "categories": {"type": "array", "items": {"type": "string"}},
                "cases": {"type": "array", "items": {"type": "string"}},
                "change_order": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "case_set_list",
        "description": "List all case_set records with resolved active members and membership_hash.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "calc_envelope_read",
        "description": "Inspect per-case freshness, validity checks, and derived governing envelope for a multi-case calc binding.",
        "inputSchema": {"type": "object", "required": ["binding_id"], "properties": {"binding_id": {"type": "string"}}},
    },
    {
        "name": "cases_run",
        "description": "Execute only stale or missing cases (or one specific case) on a multi-case calc binding and update its envelope.",
        "inputSchema": {
            "type": "object",
            "required": ["binding_id"],
            "properties": {
                "binding_id": {"type": "string"},
                "case_id": {"type": "string"},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "store_enable_experimental",
        "description": "Enable an experimental feature on this store (human admin required).",
        "inputSchema": {
            "type": "object",
            "required": ["feature"],
            "properties": {
                "feature": {"type": "string", "enum": ["multicase"]},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "store_declare_test_mode",
        "description": "Irreversibly declare store-level test mode (requires token-bound human admin, INV-26).",
        "inputSchema": {"type": "object", "properties": {"role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}}},
    },
    {
        "name": "view_export_external",
        "description": "Export a view for external release without TEST MODE watermark; records manifest/stamp & view.exported_external (requires human token, INV-26).",
        "inputSchema": {
            "type": "object", "required": ["view_id"],
            "properties": {"view_id": {"type": "string"}, "output": {"type": "string"}, "input_set": {"type": "string"}, "format": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "cases_migrate",
        "description": "Preview or apply opt-in INV-25 multi-case migration without inferring unrecorded approvals.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "apply": {"type": "boolean"},
                "case_map": {"type": "object"},
                "case_set": {"type": "string"},
                "binding_id": {"type": "string"},
                "base_input_set": {"type": "string"},
                "envelope_rules": {"type": "object"},
                "rules": {"type": "object", "description": "Alias for envelope_rules. If omitted, migrated bindings record an open item for missing envelope rules."},
                "role": _ROLE_PROP,
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
]

CASES_MCP_NAMES = {t["name"] for t in CASES_MCP_TOOLS}


def _common_flags(a, role=None, actor=None):
    out = []
    r = a.get("role") or role
    act = a.get("actor") or actor
    if r:
        out += ["--role", str(r)]
    if act:
        out += ["--actor", str(act)]
    if a.get("rationale"):
        out += ["--rationale", str(a["rationale"])]
    if a.get("change_order"):
        out += ["--change-order", str(a["change_order"])]
    return out


def build_cases_mcp_argv(name, a, role=None, actor=None):
    cf = _common_flags(a, role=role, actor=actor)
    if name == "case_define":
        av = ["case", "define", str(a["case_id"])] + cf
        if a.get("label"): av += ["--label", str(a["label"])]
        if a.get("category"): av += ["--category", str(a["category"])]
        if a.get("extends"): av += ["--extends", str(a["extends"])]
        if a.get("scope") is not None:
            av += ["--scope", json.dumps(a["scope"]) if isinstance(a["scope"], list) else str(a["scope"])]
        if a.get("aliases"): av += ["--aliases", ",".join(a["aliases"])]
        if a.get("tags"): av += ["--tags", ",".join(a["tags"])]
        if a.get("overrides") is not None: av += ["--overrides", json.dumps(a["overrides"])]
        if a.get("description"): av += ["--description", str(a["description"])]
        if a.get("activate"): av.append("--activate")
        return av
    if name == "case_override":
        return ["case", "override", str(a["case_id"]), "--overrides", json.dumps(a["overrides"])] + cf
    if name == "case_lifecycle":
        act = str(a["action"])
        av = ["case", act, str(a["case_id"])] + cf
        if a.get("reason"): av += ["--reason", str(a["reason"])]
        return av
    if name == "case_list":
        av = ["case", "list"]
        if a.get("category"): av += ["--category", str(a["category"])]
        if a.get("state"): av += ["--state", str(a["state"])]
        return av
    if name == "case_show":
        return ["case", "show", str(a["case_id"])]
    if name == "case_mark_na":
        return ["case", "mark-na", str(a["binding_id"]), str(a["case_id"]), "--reason", str(a["reason"])] + cf
    if name in ("case_set_define", "case_set_update"):
        sub = "define" if name == "case_set_define" else "update"
        av = ["case-set", sub, str(a["case_set_id"])] + cf
        if a.get("mode"): av += ["--mode", str(a["mode"])]
        if a.get("query") is not None: av += ["--query", json.dumps(a["query"])]
        if a.get("categories"): av += ["--categories", ",".join(a["categories"])]
        if a.get("cases") is not None: av += ["--cases", ",".join(a["cases"])]
        return av
    if name == "case_set_list":
        return ["case-set", "list"]
    if name == "calc_envelope_read":
        return ["cases", "envelope", str(a["binding_id"])]
    if name == "cases_run":
        av = ["cases", "run", str(a["binding_id"])] + cf
        if a.get("case_id"): av += ["--case", str(a["case_id"])]
        return av
    if name == "store_enable_experimental":
        return ["store", "enable-experimental", "--feature", str(a["feature"])] + cf
    if name == "store_declare_test_mode":
        return ["store", "declare-test-mode"] + cf
    if name == "view_export_external":
        av = ["view", "export", str(a["view_id"]), "--external"] + cf
        if a.get("output"): av += ["--output", str(a["output"])]
        if a.get("input_set"): av += ["--input-set", str(a["input_set"])]
        if a.get("format"): av += ["--format", str(a["format"])]
        return av
    if name == "cases_migrate":
        av = ["cases", "migrate"] + cf
        if a.get("apply"): av.append("--apply")
        if a.get("case_map") is not None: av += ["--case-map", json.dumps(a["case_map"]) if isinstance(a["case_map"], dict) else str(a["case_map"])]
        if a.get("case_set"): av += ["--case-set", str(a["case_set"])]
        if a.get("binding_id"): av += ["--binding-id", str(a["binding_id"])]
        if a.get("base_input_set"): av += ["--base-input-set", str(a["base_input_set"])]
        migration_rules = a.get("envelope_rules") if a.get("envelope_rules") is not None else a.get("rules")
        if a.get("envelope_rules") is not None and a.get("rules") is not None and a["envelope_rules"] != a["rules"]:
            from .core import SotError
            raise SotError("[INV-25.envelope_rule_required] cases_migrate received conflicting rules and envelope_rules")
        if migration_rules is not None: av += ["--envelope-rules", json.dumps(migration_rules) if isinstance(migration_rules, dict) else str(migration_rules)]
        return av
    raise ValueError(f"unknown cases MCP tool: {name}")
