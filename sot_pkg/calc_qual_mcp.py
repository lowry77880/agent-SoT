"""MCP tool schemas (no role enums) and CLI argv mapping for Calculator Qualification (§3.13, INV-24)."""
import json

_ROLE_PROP = {"type": "string", "minLength": 1}

CALC_QUAL_MCP_TOOLS = [
    {
        "name": "calc_register",
        "description": "Register a calculator:<id> entity in the calculator registry.",
        "inputSchema": {
            "type": "object",
            "required": ["calculator_id"],
            "properties": {
                "calculator_id": {"type": "string"}, "title": {"type": "string"},
                "description": {"type": "string"}, "discipline": {"type": "string"},
                "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "calc_publish_version",
        "description": "Publish an immutable calculator version with code hash, method basis, validity envelope, reference cases, and known limits.",
        "inputSchema": {
            "type": "object",
            "required": ["calculator_id", "version", "code_sha256", "method_basis", "validity_envelope", "reference_cases"],
            "properties": {
                "calculator_id": {"type": "string"}, "version": {"type": "string"},
                "code_sha256": {"type": "string"}, "method_basis": {"type": "string"},
                "validity_envelope": {"type": "object"}, "reference_cases": {"type": "array"},
                "known_limits": {"type": "array"},
                "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "calc_submit_review",
        "description": "Transition a draft calculator version to under_review.",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version"],
            "properties": {"calculator_id": {"type": "string"}, "version": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_qualify",
        "description": "Qualify a calculator version (requires human qualifier distinct from author after reference cases pass).",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version"],
            "properties": {"calculator_id": {"type": "string"}, "version": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_deprecate",
        "description": "Deprecate a qualified calculator version (does not mark dependent results suspect).",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version"],
            "properties": {"calculator_id": {"type": "string"}, "version": {"type": "string"}, "reason": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_withdraw",
        "description": "Withdraw a calculator version (marks dependent results suspect across adopting projects).",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version", "reason"],
            "properties": {"calculator_id": {"type": "string"}, "version": {"type": "string"}, "reason": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_adopt",
        "description": "Adopt a qualified library calculator version by pointer+hash (marks dependent results stale and records rerun diff proposals).",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version"],
            "properties": {
                "calculator_id": {"type": "string"}, "version": {"type": "string"},
                "library_path": {"type": "string"}, "library_store_id": {"type": "string"},
                "code_sha256": {"type": "string"}, "change_order": {"type": "string"},
                "rerun_proposals": {"type": "array"},
                "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"},
            },
        },
    },
    {
        "name": "calc_decline_adoption",
        "description": "Decline a published library calculator version with a required reason.",
        "inputSchema": {
            "type": "object", "required": ["calculator_id", "version", "reason"],
            "properties": {"calculator_id": {"type": "string"}, "version": {"type": "string"}, "library_store_id": {"type": "string"}, "reason": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_sync_library",
        "description": "Sync with a shared calculator library store (opens review alerts for new qualified versions and propagates withdrawals).",
        "inputSchema": {
            "type": "object",
            "properties": {"library_path": {"type": "string"}, "library_store_id": {"type": "string"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
    {
        "name": "calc_alerts",
        "description": "List open calculator adoption reviews and withdrawn adoptions.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "calc_show",
        "description": "Show local calculator versions, adoptions, and adoption reviews.",
        "inputSchema": {"type": "object", "properties": {"calculator_id": {"type": "string"}}},
    },
    {
        "name": "calc_qual_migrate",
        "description": "Preview or apply opt-in calculator qualification migration on a legacy store.",
        "inputSchema": {
            "type": "object",
            "properties": {"apply": {"type": "boolean"}, "role": _ROLE_PROP, "actor": {"type": "string"}, "rationale": {"type": "string"}},
        },
    },
]

CALC_QUAL_MCP_NAMES = frozenset(t["name"] for t in CALC_QUAL_MCP_TOOLS)


def build_calc_qual_mcp_argv(name, a, role=None, actor=None):
    role = role or a.get("role")
    actor = actor or a.get("actor")

    def _tail(argv):
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv

    if name == "calc_register":
        argv = ["calc-qual", "register", str(a["calculator_id"])]
        for k, fl in (("title", "--title"), ("description", "--description"), ("discipline", "--discipline")):
            if a.get(k): argv += [fl, str(a[k])]
        return _tail(argv)
    if name == "calc_publish_version":
        argv = [
            "calc-qual", "publish", str(a["calculator_id"]),
            "--version", str(a["version"]),
            "--code-sha256", str(a["code_sha256"]),
            "--method-basis", str(a["method_basis"]),
            "--validity-envelope", json.dumps(a["validity_envelope"]),
            "--reference-cases", json.dumps(a["reference_cases"]),
        ]
        if a.get("known_limits") is not None:
            argv += ["--known-limits", json.dumps(a["known_limits"])]
        return _tail(argv)
    if name == "calc_submit_review":
        return _tail(["calc-qual", "submit-review", str(a["calculator_id"]), "--version", str(a["version"])])
    if name == "calc_qualify":
        return _tail(["calc-qual", "qualify", str(a["calculator_id"]), "--version", str(a["version"])])
    if name == "calc_deprecate":
        argv = ["calc-qual", "deprecate", str(a["calculator_id"]), "--version", str(a["version"])]
        if a.get("reason"): argv += ["--reason", str(a["reason"])]
        return _tail(argv)
    if name == "calc_withdraw":
        argv = ["calc-qual", "withdraw", str(a["calculator_id"]), "--version", str(a["version"])]
        if a.get("reason"): argv += ["--reason", str(a["reason"])]
        return _tail(argv)
    if name == "calc_adopt":
        argv = ["calc-qual", "adopt", str(a["calculator_id"]), "--version", str(a["version"])]
        for k, fl in (("library_path", "--library-path"), ("library_store_id", "--library-store-id"), ("code_sha256", "--code-sha256"), ("change_order", "--change-order")):
            if a.get(k): argv += [fl, str(a[k])]
        if a.get("rerun_proposals") is not None:
            argv += ["--rerun-proposals", json.dumps(a["rerun_proposals"])]
        return _tail(argv)
    if name == "calc_decline_adoption":
        argv = ["calc-qual", "decline", str(a["calculator_id"]), "--version", str(a["version"])]
        if a.get("library_store_id"): argv += ["--library-store-id", str(a["library_store_id"])]
        if a.get("reason"): argv += ["--reason", str(a["reason"])]
        return _tail(argv)
    if name == "calc_sync_library":
        argv = ["calc-qual", "sync-library"]
        if a.get("library_path"): argv += ["--library-path", str(a["library_path"])]
        if a.get("library_store_id"): argv += ["--library-store-id", str(a["library_store_id"])]
        return _tail(argv)
    if name == "calc_alerts":
        return ["calc-qual", "alerts"]
    if name == "calc_show":
        argv = ["calc-qual", "show"]
        if a.get("calculator_id"): argv.append(str(a["calculator_id"]))
        return argv
    if name == "calc_qual_migrate":
        argv = ["calc-qual", "migrate"]
        if a.get("apply"): argv.append("--apply")
        return _tail(argv)
    raise ValueError(f"unknown calc_qual MCP tool: {name}")
