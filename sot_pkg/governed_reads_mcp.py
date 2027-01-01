"""MCP tool schemas and dispatch helpers for v3 Governed Reads (§3.12, INV-23)."""
import json

GOVERNED_READS_MCP_TOOLS = [
    {
        "name": "governed_resolve",
        "description": "Resolve an entity or single field through the shared governed read resolver (read_mode: governing | head | baseline:<id>). Never writes.",
        "inputSchema": {
            "type": "object",
            "required": ["entity_id"],
            "properties": {
                "entity_id": {"type": "string"},
                "field": {"type": "string"},
                "read_mode": {"type": "string", "description": "governing (default), head, or baseline:<id>"},
                "stage": {"type": "string"},
                "operating_case": {"type": "string"},
                "compact": {"type": "boolean"},
            },
        },
    },
    {
        "name": "governed_accept",
        "description": "Record an explicit human acceptance (fact.accepted) for an entity field.",
        "inputSchema": {
            "type": "object",
            "required": ["entity_id", "field"],
            "properties": {
                "entity_id": {"type": "string"},
                "field": {"type": "string"},
                "event_id": {"type": "string"},
                "value": {},
                "unit": {"type": "string"},
                "stage": {"type": "string"},
                "operating_case": {"type": "string"},
                "as_working_basis": {"type": "boolean"}, "working_basis": {"type": "boolean"},
                "change_order": {"type": "string"},
                "change_order_ref": {"type": "string"},
                "supersedes": {"type": "string", "description": "prior governing acceptance event_id being superseded"},
                "supersedes_ids": {"type": "array", "items": {"type": "string"}, "description": "active acceptance event_ids when resolving a conflict"},
                "base_version": {"type": "integer", "description": "base entity_version of the governing acceptance being superseded"},
                "rationale": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
            },
        },
    },
    {
        "name": "governed_dispose",
        "description": "Record an explicit disposition (refused/rejected/withdrawn/superseded) on a pending proposal (fact.proposal_disposed).",
        "inputSchema": {
            "type": "object",
            "required": ["entity_id", "field", "event_id", "disposition"],
            "properties": {
                "entity_id": {"type": "string"},
                "field": {"type": "string"},
                "event_id": {"type": "string"},
                "disposition": {"type": "string", "enum": ["refused", "rejected", "withdrawn", "superseded"]},
                "reason": {"type": "string"},
                "rationale": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
            },
        },
    },
    {
        "name": "governed_classify",
        "description": "Classify a consumer as display_only or judgement (consumer.classified). Display-only definitions allow only fact_ref, unit, format, label, precision.",
        "inputSchema": {
            "type": "object",
            "required": ["consumer_id", "consumer_class"],
            "properties": {
                "consumer_id": {"type": "string"},
                "consumer_class": {"type": "string", "enum": ["display_only", "judgement"]},
                "kind": {"type": "string"},
                "item_key": {"type": "string"},
                "definition": {"type": "object"},
                "fact_ref": {"type": "object"},
                "unit": {"type": "string"},
                "format": {"type": "string"},
                "label": {"type": "string"},
                "precision": {"type": "integer"},
                "rationale": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
            },
        },
    },
    {
        "name": "governed_display_item",
        "description": "Resolve a display_only item through the shared resolver with unit conversion and changed_since_last_issue marking.",
        "inputSchema": {
            "type": "object",
            "required": ["view_id", "item_key", "entity", "field"],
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
        },
    },
    {
        "name": "governed_issue_view",
        "description": "Issue and pin a view/drawing revision snapshot (view.issued).",
        "inputSchema": {
            "type": "object",
            "required": ["view_id", "revision"],
            "properties": {
                "view_id": {"type": "string"},
                "revision": {"type": "string"},
                "baseline": {"type": "string"},
                "entities": {"type": "array", "items": {"type": "string"}},
                "items": {},
                "rationale": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
            },
        },
    },
    {
        "name": "governed_show_issued",
        "description": "Show a pinned issued view/drawing revision snapshot (never drifts when live facts change).",
        "inputSchema": {
            "type": "object",
            "required": ["view_id"],
            "properties": {
                "view_id": {"type": "string"},
                "revision": {"type": "string"},
            },
        },
    },
    {
        "name": "governed_migrate",
        "description": "Dry-run or apply opt-in governed-reads migration for an existing v3 store.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "apply": {"type": "boolean"},
                "rationale": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
            },
        },
    },
]

GOVERNED_READS_MCP_NAMES = frozenset(t["name"] for t in GOVERNED_READS_MCP_TOOLS)


def build_governed_reads_mcp_argv(name, a, role=None, actor=None):
    """Map a governed_reads MCP tool call to CLI argv."""
    role = role or a.get("role")
    actor = actor or a.get("actor")
    if name == "governed_resolve":
        argv = ["governed-reads", "resolve", str(a["entity_id"])]
        for k, flag in (("field", "--field"), ("read_mode", "--read-mode"), ("stage", "--stage"), ("operating_case", "--operating-case")):
            if a.get(k):
                argv += [flag, str(a[k])]
        if a.get("compact"):
            argv.append("--compact")
        return argv
    if name == "governed_accept":
        argv = ["governed-reads", "accept", str(a["entity_id"]), "--field", str(a["field"])]
        for k, flag in (
            ("event_id", "--event-id"), ("unit", "--unit"), ("stage", "--stage"),
            ("operating_case", "--operating-case"), ("change_order", "--change-order"), ("change_order_ref", "--change-order"),
            ("supersedes", "--supersedes"),
        ):
            if a.get(k):
                argv += [flag, str(a[k])]
        if a.get("supersedes_ids"):
            argv += ["--supersedes-ids", ",".join(a["supersedes_ids"])]
        if a.get("base_version") is not None:
            argv += ["--base-version", str(a["base_version"])]
        if "value" in a and a["value"] is not None:
            argv += ["--value", json.dumps(a["value"])]
        if a.get("as_working_basis") or a.get("working_basis"):
            argv.append("--as-working-basis")
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_classify":
        argv = ["governed-reads", "classify", str(a["consumer_id"]), "--class", str(a["consumer_class"])]
        for k, flag in (("kind", "--kind"), ("item_key", "--item-key"), ("unit", "--unit"), ("format", "--format"), ("label", "--label")):
            if a.get(k):
                argv += [flag, str(a[k])]
        if a.get("precision") is not None:
            argv += ["--precision", str(a["precision"])]
        if a.get("definition") is not None:
            argv += ["--definition", json.dumps(a["definition"])]
        if a.get("fact_ref") is not None:
            argv += ["--fact-ref", json.dumps(a["fact_ref"])]
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_dispose":
        argv = [
            "governed-reads", "dispose", str(a["entity_id"]),
            "--field", str(a["field"]),
            "--event-id", str(a["event_id"]),
            "--disposition", str(a["disposition"]),
        ]
        if a.get("reason"):
            argv += ["--reason", str(a["reason"])]
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_display_item":
        argv = ["governed-reads", "display-item", str(a["view_id"]), str(a["item_key"]), "--entity", str(a["entity"]), "--field", str(a["field"])]
        if a.get("read_mode"):
            argv += ["--read-mode", str(a["read_mode"])]
        if a.get("unit"):
            argv += ["--unit", str(a["unit"])]
        if a.get("format"):
            argv += ["--format", str(a["format"])]
        if a.get("compact"):
            argv.append("--compact")
        return argv
    if name == "governed_issue_view":
        argv = ["governed-reads", "issue-view", str(a["view_id"]), "--revision", str(a["revision"])]
        if a.get("baseline"):
            argv += ["--baseline", str(a["baseline"])]
        if a.get("entities"):
            argv += ["--entities", ",".join(a["entities"]) if isinstance(a["entities"], list) else str(a["entities"])]
        if a.get("items") is not None:
            argv += ["--items", json.dumps(a["items"])]
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv
    if name == "governed_show_issued":
        argv = ["governed-reads", "show-issued", str(a["view_id"])]
        if a.get("revision"):
            argv += ["--revision", str(a["revision"])]
        return argv
    if name == "governed_migrate":
        argv = ["governed-reads", "migrate"]
        if a.get("apply"):
            argv.append("--apply")
        if role:
            argv += ["--role", str(role)]
        if actor:
            argv += ["--actor", str(actor)]
        if a.get("rationale"):
            argv += ["--rationale", str(a["rationale"])]
        return argv
    return None
