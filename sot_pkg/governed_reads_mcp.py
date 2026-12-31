"""MCP tool definitions & handlers for v3 Governed Reads (§3.12, INV-23)."""
import json

from .cli_governed_reads import build_governed_reads_subparser
from .gov_principals import get_principal_context

GOVERNED_READS_MCP_TOOLS = [
    {
        "name": "governed_resolve",
        "description": "Resolve an entity or single field through the shared governed read resolver (governing | head | baseline:<id>).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string"},
                "field": {"type": "string"},
                "read_mode": {"type": "string"},
                "stage": {"type": "string"},
                "operating_case": {"type": "string"},
                "compact": {"type": "boolean"},
                "role": {"type": "string"},
            },
            "required": ["entity_id"],
        },
    },
    {
        "name": "governed_accept",
        "description": "Accept a field value as governing (requires human approver/admin/reviewer authority).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "entity_id": {"type": "string"},
                "field": {"type": "string"},
                "event_id": {"type": "string"},
                "stage": {"type": "string"},
                "operating_case": {"type": "string"},
                "as_working_basis": {"type": "boolean"},
                "change_order": {"type": "string"},
                "parallel_conflict": {"type": "boolean"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
            "required": ["entity_id", "field"],
        },
    },
    {
        "name": "governed_classify",
        "description": "Classify a consumer as display_only or judgement.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "consumer_id": {"type": "string"},
                "consumer_class": {"type": "string", "enum": ["display_only", "judgement"]},
                "kind": {"type": "string"},
                "item_key": {"type": "string"},
                "fact_ref": {"type": "object"},
                "transform": {"type": "string"},
                "unit": {"type": "string"},
                "format": {"type": "string"},
                "expression": {"type": "string"},
                "formula": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
            "required": ["consumer_id", "consumer_class"],
        },
    },
    {
        "name": "governed_display_item",
        "description": "Resolve a display_only item with unit conversion and changed-since-last-issue marking.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "view_id": {"type": "string"},
                "item_key": {"type": "string"},
                "entity": {"type": "string"},
                "field": {"type": "string"},
                "read_mode": {"type": "string"},
                "unit": {"type": "string"},
                "format": {"type": "string"},
                "compact": {"type": "boolean"},
            },
            "required": ["view_id", "item_key", "entity", "field"],
        },
    },
    {
        "name": "governed_issue_view",
        "description": "Issue a pinned revision of a view or drawing.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "view_id": {"type": "string"},
                "revision": {"type": "string"},
                "baseline": {"type": "string"},
                "entities": {"type": "array", "items": {"type": "string"}},
                "items": {"type": "object"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
            "required": ["view_id", "revision"],
        },
    },
    {
        "name": "governed_show_issued",
        "description": "Inspect a pinned issued revision of a view or drawing.",
        "inputSchema": {
            "type": "object",
            "properties": {"view_id": {"type": "string"}, "revision": {"type": "string"}},
            "required": ["view_id"],
        },
    },
    {
        "name": "governed_migrate",
        "description": "Preview or apply opt-in governed reads migration on a v3 store.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "apply": {"type": "boolean"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
            },
        },
    },
]

GOVERNED_READS_MCP_NAMES = frozenset(t["name"] for t in GOVERNED_READS_MCP_TOOLS)


def _actor_role(args):
    ctx = get_principal_context() or {}
    actor = args.get("actor") or ctx.get("actor")
    role = args.get("role") or ctx.get("role")
    return actor, role


def build_governed_reads_mcp_argv(name, args):
    a = args or {}
    actor, role = _actor_role(a)
    if name == "governed_resolve":
        argv = ["governed-reads", "resolve", str(a["entity_id"])]
        if a.get("field"): argv += ["--field", str(a["field"])]
        if a.get("read_mode"): argv += ["--read-mode", str(a["read_mode"])]
        if a.get("stage"): argv += ["--stage", str(a["stage"])]
        if a.get("operating_case"): argv += ["--operating-case", str(a["operating_case"])]
        if a.get("compact"): argv.append("--compact")
        if role: argv += ["--role", str(role)]
        return argv
    if name == "governed_accept":
        argv = ["governed-reads", "accept", str(a["entity_id"]), "--field", str(a["field"])]
        if a.get("event_id"): argv += ["--event-id", str(a["event_id"])]
        if a.get("stage"): argv += ["--stage", str(a["stage"])]
        if a.get("operating_case"): argv += ["--operating-case", str(a["operating_case"])]
        if a.get("as_working_basis"): argv.append("--as-working-basis")
        if a.get("change_order"): argv += ["--change-order", str(a["change_order"])]
        if a.get("parallel_conflict"): argv.append("--parallel-conflict")
        if role: argv += ["--role", str(role)]
        if actor: argv += ["--actor", str(actor)]
        if a.get("rationale"): argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_classify":
        argv = ["governed-reads", "classify", str(a["consumer_id"]), "--class", str(a["consumer_class"])]
        for k, flag in (("kind", "--kind"), ("item_key", "--item-key"), ("transform", "--transform"),
                        ("unit", "--unit"), ("format", "--format"), ("expression", "--expression"), ("formula", "--formula")):
            if a.get(k): argv += [flag, str(a[k])]
        if a.get("fact_ref") is not None: argv += ["--fact-ref", json.dumps(a["fact_ref"])]
        if role: argv += ["--role", str(role)]
        if actor: argv += ["--actor", str(actor)]
        if a.get("rationale"): argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_display_item":
        argv = ["governed-reads", "display-item", str(a["view_id"]), str(a["item_key"]), "--entity", str(a["entity"]), "--field", str(a["field"])]
        if a.get("read_mode"): argv += ["--read-mode", str(a["read_mode"])]
        if a.get("unit"): argv += ["--unit", str(a["unit"])]
        if a.get("format"): argv += ["--format", str(a["format"])]
        if a.get("compact"): argv.append("--compact")
        return argv
    if name == "governed_issue_view":
        argv = ["governed-reads", "issue-view", str(a["view_id"]), "--revision", str(a["revision"])]
        if a.get("baseline"): argv += ["--baseline", str(a["baseline"])]
        if a.get("entities"): argv += ["--entities", ",".join(a["entities"]) if isinstance(a["entities"], list) else str(a["entities"])]
        if a.get("items") is not None: argv += ["--items", json.dumps(a["items"])]
        if role: argv += ["--role", str(role)]
        if actor: argv += ["--actor", str(actor)]
        if a.get("rationale"): argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_show_issued":
        argv = ["governed-reads", "show-issued", str(a["view_id"])]
        if a.get("revision"): argv += ["--revision", str(a["revision"])]
        return argv
    if name == "governed_migrate":
        argv = ["governed-reads", "migrate"]
        if a.get("apply"): argv.append("--apply")
        if role: argv += ["--role", str(role)]
        if actor: argv += ["--actor", str(actor)]
        if a.get("rationale"): argv += ["--rationale", str(a["rationale"])]
        return argv
    return None
