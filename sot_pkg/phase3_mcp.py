"""MCP tool definitions and argv translation for agent-SoT v3 Phase 3 (stdlib only)."""
import json

from .approvals_v3 import VALID_DISPOSITIONS
from .asset_lineage import DECOMMISSION_DISPOSITIONS
from .lifecycle_v3 import V3_LIFECYCLE_STAGES


def _jstr(val):
    return val if isinstance(val, str) else json.dumps(val, ensure_ascii=False)


def _add_opt(argv, flag, val):
    if val is None or val is False:
        return
    if val is True:
        argv.append(flag)
    else:
        argv.extend([flag, str(val)])


def build_v3_phase3_mcp_tools(role_prop):
    wprops = {
        "role": role_prop,
        "actor": {"type": "string"},
        "rationale": {"type": "string", "minLength": 1},
        "dry_run": {"type": "boolean"},
    }
    wprops_co = {**wprops, "change_order": {"type": "string"}}
    return [
        {
            "name": "stage_transition",
            "description": "Transition project or entity lifecycle stage through the commit gate.",
            "inputSchema": {"type": "object", "required": ["subject", "to_stage", "role", "rationale"],
                            "properties": {"subject": {"type": "string"}, "to_stage": {"type": "string", "enum": list(V3_LIFECYCLE_STAGES)},
                                           "from_stage": {"type": "string", "enum": list(V3_LIFECYCLE_STAGES)},
                                           "as_built_deviations": {"type": "array"}, **wprops}},
        },
        {
            "name": "stage_status",
            "description": "Read current lifecycle stage, stage history, option sets, and as-built deviations.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "option_set_down_select",
            "description": "Down-select a concept option_set with documented rejection reasons for losing options.",
            "inputSchema": {"type": "object", "required": ["option_set_id", "selected", "rejected", "role", "rationale"],
                            "properties": {"option_set_id": {"type": "string"}, "selected": {"type": "string"},
                                           "rejected": {"type": ["object", "array"]}, **wprops}},
        },
        {
            "name": "asset_rename",
            "description": "Rename mutable tag on an immutable asset_id while retaining aliases and all references.",
            "inputSchema": {"type": "object", "required": ["entity_id", "new_tag", "role", "rationale"],
                            "properties": {"entity_id": {"type": "string"}, "new_tag": {"type": "string"}, **wprops_co}},
        },
        {
            "name": "asset_replace",
            "description": "Replace physical asset serial while keeping certificates bound to the retired serial.",
            "inputSchema": {"type": "object", "required": ["entity_id", "new_serial", "role", "rationale"],
                            "properties": {"entity_id": {"type": "string"}, "new_serial": {"type": "string"},
                                           "old_serial": {"type": "string"}, "required_certs": {"type": "array"}, **wprops_co}},
        },
        {
            "name": "asset_rerate",
            "description": "Rerate asset design basis under a change_request and flag dependent calcs/proofs/approvals suspect.",
            "inputSchema": {"type": "object", "required": ["entity_id", "updates", "change_request", "role", "rationale"],
                            "properties": {"entity_id": {"type": "string"}, "updates": {"type": "object"},
                                           "change_request": {"type": "string"}, **wprops_co}},
        },
        {
            "name": "asset_decommission",
            "description": "Decommission an asset with disposition (removed, left_in_place_*, transferred).",
            "inputSchema": {"type": "object", "required": ["entity_id", "disposition", "role", "rationale"],
                            "properties": {"entity_id": {"type": "string"}, "disposition": {"type": "string", "enum": list(DECOMMISSION_DISPOSITIONS)},
                                           "residual_inventory": {"type": "string"}, "isolation_points": {"type": "array"},
                                           "location_ref": {"type": "string"}, "signoff_evidence": {"type": "string"}, **wprops_co}},
        },
        {
            "name": "finding_open",
            "description": "Open an inspection finding with opening evidence hash/entity and claim.",
            "inputSchema": {"type": "object", "required": ["finding_id", "target", "claim", "role", "rationale"],
                            "properties": {"finding_id": {"type": "string"}, "target": {"type": "string"}, "claim": {"type": "string"},
                                           "evidence_id": {"type": "string"}, "evidence_artifact": {"type": "object"}, **wprops}},
        },
        {
            "name": "finding_submit_fix",
            "description": "Submit corrective-action fix evidence for an open inspection finding.",
            "inputSchema": {"type": "object", "required": ["finding_id", "role", "rationale"],
                            "properties": {"finding_id": {"type": "string"}, "summary": {"type": "string"},
                                           "evidence_id": {"type": "string"}, "evidence_artifact": {"type": "object"}, **wprops}},
        },
        {
            "name": "finding_accept",
            "description": "Accept submitted fix evidence on a finding (independent token-bound human reviewer only).",
            "inputSchema": {"type": "object", "required": ["finding_id", "role", "rationale"],
                            "properties": {"finding_id": {"type": "string"}, **wprops}},
        },
        {
            "name": "approval_disposition",
            "description": "Record human regulatory disposition (still_covered, amend, resubmit) on a flagged approval.",
            "inputSchema": {"type": "object", "required": ["approval_id", "disposition", "role", "rationale"],
                            "properties": {"approval_id": {"type": "string"}, "disposition": {"type": "string", "enum": list(VALID_DISPOSITIONS)}, **wprops}},
        },
        {
            "name": "status_alerts",
            "description": "List pre-expiry and expired approval/evidence alerts, open findings, unsettled approvals, and frozen baselines.",
            "inputSchema": {"type": "object", "properties": {"as_of": {"type": "string"}}},
        },
        {
            "name": "change_order_open",
            "description": "Open a potential or draft commercial/post-freeze change order.",
            "inputSchema": {"type": "object", "required": ["co_id", "title", "role", "rationale"],
                            "properties": {"co_id": {"type": "string"}, "title": {"type": "string"}, "baseline": {"type": "string"},
                                           "scope": {"type": "string"}, "source_diff_ref": {"type": "string"},
                                           "status": {"type": "string", "enum": ["potential", "open"]}, **wprops}},
        },
        {
            "name": "change_order_approve",
            "description": "Approve a change order (token-bound human only) to authorize post-freeze store edits.",
            "inputSchema": {"type": "object", "required": ["co_id", "role", "rationale"],
                            "properties": {"co_id": {"type": "string"}, **wprops}},
        },
    ] + __import__("sot_pkg.phase4_mcp", fromlist=["phase4_tool_definitions"]).phase4_tool_definitions() + __import__("sot_pkg.phase5_mcp", fromlist=["phase5_tool_definitions"]).phase5_tool_definitions() + __import__("sot_pkg.governed_reads_mcp", fromlist=["GOVERNED_READS_MCP_TOOLS"]).GOVERNED_READS_MCP_TOOLS + __import__("sot_pkg.calc_qual_mcp", fromlist=["CALC_QUAL_MCP_TOOLS"]).CALC_QUAL_MCP_TOOLS + __import__("sot_pkg.cases_mcp", fromlist=["CASES_MCP_TOOLS"]).CASES_MCP_TOOLS


def phase3_tool_args_to_argv(name, args):
    a = args if isinstance(args, dict) else {}

    def _w(argv, include_co=False):
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        if include_co:
            _add_opt(argv, "--change-order", a.get("change_order"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return argv

    if name == "stage_transition":
        argv = ["stage", "transition", str(a["subject"])]
        _add_opt(argv, "--to", a.get("to_stage"))
        _add_opt(argv, "--from", a.get("from_stage"))
        if a.get("as_built_deviations") is not None:
            _add_opt(argv, "--as-built-deviations", _jstr(a["as_built_deviations"]))
        return _w(argv)
    if name == "stage_status":
        return ["stage", "status"]
    if name == "option_set_down_select":
        argv = ["option-set", "down-select", str(a["option_set_id"])]
        _add_opt(argv, "--selected", a.get("selected"))
        _add_opt(argv, "--rejected", _jstr(a["rejected"]))
        return _w(argv)
    if name == "asset_rename":
        argv = ["asset", "rename", str(a["entity_id"])]
        _add_opt(argv, "--new-tag", a.get("new_tag"))
        return _w(argv, include_co=True)
    if name == "asset_replace":
        argv = ["asset", "replace", str(a["entity_id"])]
        _add_opt(argv, "--new-serial", a.get("new_serial"))
        _add_opt(argv, "--old-serial", a.get("old_serial"))
        if a.get("required_certs") is not None:
            _add_opt(argv, "--required-certs", _jstr(a["required_certs"]))
        return _w(argv, include_co=True)
    if name == "asset_rerate":
        argv = ["asset", "rerate", str(a["entity_id"])]
        _add_opt(argv, "--updates", _jstr(a["updates"]))
        _add_opt(argv, "--change-request", a.get("change_request"))
        return _w(argv, include_co=True)
    if name == "asset_decommission":
        argv = ["asset", "decommission", str(a["entity_id"])]
        _add_opt(argv, "--disposition", a.get("disposition"))
        _add_opt(argv, "--residual-inventory", a.get("residual_inventory"))
        if a.get("isolation_points") is not None:
            _add_opt(argv, "--isolation-points", _jstr(a["isolation_points"]))
        _add_opt(argv, "--location-ref", a.get("location_ref"))
        _add_opt(argv, "--signoff-evidence", a.get("signoff_evidence"))
        return _w(argv, include_co=True)
    if name == "finding_open":
        argv = ["finding", "open", str(a["finding_id"])]
        _add_opt(argv, "--target", a.get("target"))
        _add_opt(argv, "--claim", a.get("claim"))
        _add_opt(argv, "--evidence-id", a.get("evidence_id"))
        if a.get("evidence_artifact") is not None:
            _add_opt(argv, "--evidence-artifact", _jstr(a["evidence_artifact"]))
        return _w(argv)
    if name == "finding_submit_fix":
        argv = ["finding", "submit-fix", str(a["finding_id"])]
        _add_opt(argv, "--summary", a.get("summary"))
        _add_opt(argv, "--evidence-id", a.get("evidence_id"))
        if a.get("evidence_artifact") is not None:
            _add_opt(argv, "--evidence-artifact", _jstr(a["evidence_artifact"]))
        return _w(argv)
    if name == "finding_accept":
        return _w(["finding", "accept", str(a["finding_id"])])
    if name == "approval_disposition":
        argv = ["approval", "disposition", str(a["approval_id"])]
        _add_opt(argv, "--disposition", a.get("disposition"))
        return _w(argv)
    if name == "status_alerts":
        argv = ["status", "alerts"]
        _add_opt(argv, "--as-of", a.get("as_of"))
        return argv
    if name == "change_order_open":
        argv = ["change-order", "open", str(a["co_id"])]
        _add_opt(argv, "--title", a.get("title"))
        _add_opt(argv, "--baseline", a.get("baseline"))
        _add_opt(argv, "--scope", a.get("scope"))
        _add_opt(argv, "--source-diff-ref", a.get("source_diff_ref"))
        _add_opt(argv, "--status", a.get("status"))
        return _w(argv)
    if name == "change_order_approve":
        return _w(["change-order", "approve", str(a["co_id"])])
    from .phase4_mcp import phase4_tool_args_to_argv
    r4 = phase4_tool_args_to_argv(name, args)
    if r4 is not None:
        return r4
    from .phase5_mcp import phase5_tool_args_to_argv
    r5 = phase5_tool_args_to_argv(name, args)
    if r5 is not None:
        return r5
    from .calc_qual_mcp import CALC_QUAL_MCP_NAMES, build_calc_qual_mcp_argv
    if name in CALC_QUAL_MCP_NAMES:
        return build_calc_qual_mcp_argv(name, args)
    from .cases_mcp import CASES_MCP_NAMES, build_cases_mcp_argv
    if name in CASES_MCP_NAMES:
        return build_cases_mcp_argv(name, args)
    from .governed_reads_mcp import build_governed_reads_mcp_argv
    return build_governed_reads_mcp_argv(name, args)
