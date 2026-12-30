"""Lean and full MCP tool profiles (--mcp-profile lean|full, SOT_MCP_PROFILE) (v2.0-alpha.3).

Exposes two MCP tool profiles:
- "full" (default in v2.0.0-alpha.3 for backward compatibility): all 28+ existing tools.
- "lean" (recommended; scheduled to become default at v2.0 final): 10 orthogonal core verbs
  covering the entire agent-SoT read, preflight, write/governance, lease, validate & sync
  contract in a fraction of the system-prompt schema byte budget.
"""
import json
import os

from .core import SotError

__all__ = [
    "MCP_PROFILES",
    "DEFAULT_MCP_PROFILE",
    "LEAN_TOOLS",
    "resolve_mcp_profile",
    "get_profile_tools",
    "dispatch_lean_tool",
    "measure_profile_schema_bytes",
]

MCP_PROFILES = ("full", "lean")
DEFAULT_MCP_PROFILE = "full"

LEAN_TOOLS = [
    {
        "name": "sot_brief",
        "description": "Orient on the store: discover counts, governance/baselines summary, active leases, and optional compact schema.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "role": {"type": "string"},
                "include_schema": {"type": "boolean", "default": False},
                "json": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "sot_query",
        "description": "Read or search store data with role ACL and truncation envelope. mode: query|read|view|issues|context_pack.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["query", "read", "view", "issues", "context_pack"], "default": "query"},
                "subject": {"type": "string"},
                "kind": {"type": "string", "enum": ["entity", "binding", "issue", "input_set"]},
                "view_name": {"type": "string"},
                "input_set": {"type": "string"},
                "where": {"type": "string"},
                "fields": {"type": "string"},
                "state": {"type": "string", "enum": ["open", "resolved", "all"]},
                "budget": {"type": "integer", "default": 2000},
                "depth": {"type": "integer", "default": 2},
                "since": {"type": "string"},
                "limit": {"type": "integer"},
                "cursor": {"type": "string"},
                "role": {"type": "string"},
                "stage": {"type": "string"},
                "as_of": {"type": "string"},
                "effective_at": {"type": "string"},
                "include_candidates": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "sot_subject",
        "description": "Inspect one subject as normalized FieldClaims (governing values, lifecycle stages, basis/provenance, pending candidates, change control).",
        "inputSchema": {
            "type": "object",
            "required": ["subject"],
            "properties": {
                "subject": {"type": "string"},
                "role": {"type": "string"},
                "stage": {"type": "string"},
                "as_of": {"type": "string"},
                "effective_at": {"type": "string"},
                "include_candidates": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "sot_diff",
        "description": "Compute log delta since an event/checkpoint (mode='delta') or compare two input sets (mode='compare').",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["delta", "compare"], "default": "delta"},
                "since": {"type": "string"},
                "set_a": {"type": "string"},
                "set_b": {"type": "string"},
                "limit": {"type": "integer"},
                "cursor": {"type": "string"},
                "role": {"type": "string"},
            },
        },
    },
    {
        "name": "sot_impact",
        "description": "Analyze lineage, downstream impact, stale calcs, or run a counterfactual simulation.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mode": {"type": "string", "enum": ["lineage", "impact", "check_stale", "simulate"], "default": "impact"},
                "subject": {"type": "string"},
                "depth": {"type": "integer", "default": 2},
                "direction": {"type": "string", "enum": ["upstream", "downstream", "both"]},
                "patch": {"type": "string"},
                "role": {"type": "string"},
                "commit": {"type": "boolean", "default": False},
                "input_set": {"type": "string"},
            },
        },
    },
    {
        "name": "sot_preflight",
        "description": "Check whether a role/actor may write to a subject or field (may-write) without mutating the store.",
        "inputSchema": {
            "type": "object",
            "required": ["subject", "role"],
            "properties": {
                "subject": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "op": {"type": "string"},
                "stage": {"type": "string"},
            },
        },
    },
    {
        "name": "sot_commit",
        "description": "Unified governed write verb. Select sub-operation via 'op'.",
        "inputSchema": {
            "type": "object",
            "required": ["op", "role"],
            "properties": {
                "op": {
                    "type": "string",
                    "enum": [
                        "propose", "stage_write", "set_governing",
                        "confirm_candidate", "reject_candidate", "artifact_add",
                        "cr", "approve", "waiver", "baseline",
                        "policy_update", "migrate_policy",
                        "record_drift", "bind_calc", "recompute", "confirm_suspect",
                    ],
                },
                "type": {"type": "string"},
                "subject": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "rationale": {"type": "string"},
                "payload": {},
                "field": {"type": "string"},
                "value": {},
                "stage": {"type": "string"},
                "posture": {"type": "string", "enum": ["governing", "candidate"]},
                "candidate_id": {"type": "string"},
                "provenance": {"type": "object"},
                "policy": {"type": "object"},
                "approval_ref": {"type": "string"},
                "change_request": {"type": "string"},
                "action": {"type": "string"},
                "decision": {"type": "string"},
                "evidence": {"type": "array", "items": {"type": "string"}},
                "input_set": {"type": "string"},
                "expected_head": {"type": "string"},
                "expected_subject_version": {"type": "integer"},
                "tx_id": {"type": "string", "description": "Client idempotency key for retried writes."},
                "file": {"type": "string", "description": "File path for op='artifact_add'."},
                "artifact_role": {"type": "string"},
                "mime": {"type": "string"},
                "uri": {"type": "string"},
                "no_copy": {"type": "boolean", "default": False},
                "confirm": {"type": "boolean", "default": False},
                "basis": {"type": "string"},
                "dry_run": {"type": "boolean", "default": False},
                "respect_leases": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "sot_lease",
        "description": "Acquire, release, or list advisory subject leases.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["list", "acquire", "release"], "default": "list"},
                "subject": {"type": "string"},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "ttl": {"type": "integer"},
                "purpose": {"type": "string"},
                "force": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "sot_validate",
        "description": "Validate store hash chain, schema, requirements, units, stages, provenance, and optional checkpoints.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "strict": {"type": "boolean", "default": False},
                "since": {"type": "string"},
                "as_of": {"type": "string"},
                "effective_at": {"type": "string"},
                "role": {"type": "string"},
                "verify_checkpoints": {"type": "boolean", "default": False},
                "verify_artifacts": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "sot_sync",
        "description": "Export/import event deltas or sync with another store.",
        "inputSchema": {
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {"type": "string", "enum": ["export_delta", "import_delta", "sync"]},
                "since": {"type": "string"},
                "from_path": {"type": "string"},
                "to_path": {"type": "string"},
                "rebase": {"type": "boolean", "default": False},
                "role": {"type": "string"},
                "actor": {"type": "string"},
                "dry_run": {"type": "boolean", "default": False},
            },
        },
    },
]


def resolve_mcp_profile(cli_profile=None):
    """Resolve active MCP profile from CLI arg > SOT_MCP_PROFILE env var > default ('full')."""
    raw = cli_profile if cli_profile is not None else os.environ.get("SOT_MCP_PROFILE")
    if raw is None or not str(raw).strip():
        return DEFAULT_MCP_PROFILE
    prof = str(raw).strip().lower()
    if prof not in MCP_PROFILES:
        raise SotError(f"invalid --mcp-profile '{raw}' (must be one of: {', '.join(MCP_PROFILES)})")
    return prof


def get_profile_tools(profile, full_tools):
    """Return the tool schema list for the requested profile."""
    prof = resolve_mcp_profile(profile)
    return list(LEAN_TOOLS) if prof == "lean" else list(full_tools)


def measure_profile_schema_bytes(full_tools):
    """Measure compact JSON byte sizes for both full and lean MCP tool schemas."""
    full_b = len(json.dumps(full_tools, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    lean_b = len(json.dumps(LEAN_TOOLS, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    red = full_b - lean_b
    pct = round((red / full_b) * 100.0, 1) if full_b else 0.0
    return {
        "full": {"tool_count": len(full_tools), "schema_bytes": full_b},
        "lean": {"tool_count": len(LEAN_TOOLS), "schema_bytes": lean_b},
        "reduction_bytes": red,
        "reduction_pct": pct,
    }


def _add_opt(argv, flag, val):
    if val is None or val is False:
        return
    if val is True:
        argv.append(flag)
    else:
        argv.extend([flag, str(val)])


def _json_str(v):
    return json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)


def _handle_sot_subject(a):
    from .acl import assert_subject_readable, scoped_state
    from .claims import entity_claims
    from .core import cached_state, load_events
    from .governance import subject_change_control
    from .temporal import replay_bitemporal

    subj = a.get("subject")
    if not subj:
        raise SotError("sot_subject requires 'subject'")
    role = a.get("role")
    as_of = a.get("as_of")
    eff_at = a.get("effective_at")
    if as_of or eff_at:
        st = replay_bitemporal(load_events(), as_of=as_of, effective_at=eff_at)
    else:
        st = cached_state()
    if role:
        assert_subject_readable(st, subj, role=role)
        st, scope_meta = scoped_state(st, role=role)
    else:
        scope_meta = None
    ent = (st.get("entities") or {}).get(subj)
    if ent is None:
        raise SotError(f"unknown subject '{subj}'")
    inc_cands = bool(a.get("include_candidates", True))
    stage_filter = a.get("stage")
    claims = [
        c.to_dict() for c in entity_claims(ent, include_candidates=inc_cands)
        if stage_filter is None or c.coord.get("stage") == stage_filter
    ]
    scc = subject_change_control(st, subj)
    out = {
        "id": subj,
        "kind": ent.get("kind"),
        "title": ent.get("title"),
        "version": ent.get("version"),
        "status": ent.get("status"),
        "under_change_control": scc["under_change_control"],
        "baselines": scc.get("baselines") or [],
        "claims": claims,
    }
    if scope_meta:
        out["role_scope"] = scope_meta
    return out


def dispatch_lean_tool(name, args, run_cli_fn):
    """Execute one lean-profile tool call via run_cli_fn(argv) or direct core helper."""
    a = args if isinstance(args, dict) else {}

    if name == "sot_subject":
        return _handle_sot_subject(a)

    if name == "sot_brief":
        argv = ["discover", "--json"]
        _add_opt(argv, "--role", a.get("role"))
        res = run_cli_fn(argv)
        if a.get("include_schema"):
            s_argv = ["schema", "--summary", "--json"]
            _add_opt(s_argv, "--role", a.get("role"))
            schema_res = run_cli_fn(s_argv)
            if isinstance(res, dict):
                res = dict(res, schema_summary=schema_res)
        return res

    if name == "sot_query":
        mode = a.get("mode", "query")
        if mode == "read":
            argv = ["read", str(a.get("subject") or ""), "--json"]
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--stage", a.get("stage"))
            _add_opt(argv, "--as-of", a.get("as_of"))
            _add_opt(argv, "--effective-at", a.get("effective_at"))
            _add_opt(argv, "--include-candidates", bool(a.get("include_candidates", False)))
            return run_cli_fn(argv)
        if mode == "view":
            argv = ["view", str(a.get("view_name") or a.get("subject") or ""), "--no-write"]
            _add_opt(argv, "--input-set", a.get("input_set"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--as-of", a.get("as_of"))
            _add_opt(argv, "--effective-at", a.get("effective_at"))
            return run_cli_fn(argv)
        if mode == "issues":
            argv = ["issues", "--json"]
            _add_opt(argv, "--state", a.get("state"))
            _add_opt(argv, "--affects", a.get("subject"))
            _add_opt(argv, "--role", a.get("role"))
            return run_cli_fn(argv)
        if mode == "context_pack":
            argv = ["context-pack", str(a.get("subject") or ""), "--budget", str(a.get("budget", 2000))]
            _add_opt(argv, "--depth", a.get("depth"))
            _add_opt(argv, "--since", a.get("since"))
            _add_opt(argv, "--role", a.get("role"))
            return run_cli_fn(argv)
        argv = ["query", "--kind", str(a.get("kind") or "entity"), "--json"]
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--where", a.get("where"))
        _add_opt(argv, "--fields", a.get("fields"))
        _add_opt(argv, "--limit", a.get("limit"))
        _add_opt(argv, "--cursor", a.get("cursor"))
        _add_opt(argv, "--role", a.get("role"))
        return run_cli_fn(argv)

    if name == "sot_diff":
        if a.get("mode") == "compare":
            argv = ["compare", str(a.get("set_a") or ""), str(a.get("set_b") or ""), "--format", "json"]
            _add_opt(argv, "--role", a.get("role"))
            return run_cli_fn(argv)
        argv = ["delta"]
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--limit", a.get("limit"))
        _add_opt(argv, "--cursor", a.get("cursor"))
        _add_opt(argv, "--role", a.get("role"))
        return run_cli_fn(argv)

    if name == "sot_impact":
        mode = a.get("mode", "impact")
        if mode == "lineage":
            argv = ["lineage", str(a.get("subject") or ""), "--json"]
            _add_opt(argv, "--depth", a.get("depth"))
            _add_opt(argv, "--direction", a.get("direction"))
            _add_opt(argv, "--role", a.get("role"))
            return run_cli_fn(argv)
        if mode == "check_stale":
            argv = ["check-stale"]
            _add_opt(argv, "--input-set", a.get("input_set"))
            return run_cli_fn(argv)
        if mode == "simulate":
            argv = ["simulate", "--json"]
            _add_opt(argv, "--patch", a.get("patch"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--commit", bool(a.get("commit", False)))
            return run_cli_fn(argv)
        argv = ["impact", str(a.get("subject") or ""), "--json"]
        _add_opt(argv, "--role", a.get("role"))
        return run_cli_fn(argv)

    if name == "sot_preflight":
        argv = ["may-write", str(a.get("subject") or ""), "--role", str(a.get("role") or ""), "--json"]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--op", a.get("op"))
        _add_opt(argv, "--stage", a.get("stage"))
        return run_cli_fn(argv)

    if name == "sot_lease":
        act = a.get("action", "list")
        if act == "release":
            argv = ["release", "--json"]
            _add_opt(argv, "--subject", a.get("subject"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--force", bool(a.get("force", False)))
            return run_cli_fn(argv)
        argv = ["lease", "--json"]
        if act == "list":
            argv.append("--list")
        else:
            _add_opt(argv, "--subject", a.get("subject"))
            _add_opt(argv, "--role", a.get("role"))
            _add_opt(argv, "--actor", a.get("actor"))
            _add_opt(argv, "--ttl", a.get("ttl"))
            _add_opt(argv, "--purpose", a.get("purpose"))
            _add_opt(argv, "--force", bool(a.get("force", False)))
        return run_cli_fn(argv)

    if name == "sot_validate":
        if a.get("verify_checkpoints"):
            return run_cli_fn(["checkpoint", "--verify", "--json"])
        argv = ["validate", "--json"]
        _add_opt(argv, "--strict", bool(a.get("strict", False)))
        _add_opt(argv, "--since", a.get("since"))
        _add_opt(argv, "--as-of", a.get("as_of"))
        _add_opt(argv, "--effective-at", a.get("effective_at"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--verify-artifacts", bool(a.get("verify_artifacts", False)))
        return run_cli_fn(argv)

    if name == "sot_sync":
        act = a.get("action")
        if act == "export_delta":
            argv = ["export-delta"]
            _add_opt(argv, "--since", a.get("since"))
            _add_opt(argv, "--out", a.get("to_path"))
            return run_cli_fn(argv)
        if act == "import_delta":
            argv = ["import-delta", str(a.get("from_path") or "")]
            _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
            return run_cli_fn(argv)
        argv = ["sync", str(a.get("from_path") or "")]
        _add_opt(argv, "--rebase", bool(a.get("rebase", False)))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if name == "sot_commit":
        return _dispatch_commit(a, run_cli_fn)

    raise SotError(f"unknown lean MCP tool '{name}'")


def _dispatch_commit(a, run_cli_fn):
    op = a.get("op")
    if op == "propose":
        argv = ["propose", "--type", str(a.get("type") or "entity.revised"), "--subject", str(a.get("subject") or ""),
                "--role", str(a.get("role") or ""), "--rationale", str(a.get("rationale") or "")]
        if a.get("payload") is not None:
            argv.extend(["--payload", _json_str(a["payload"])])
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--change-request", a.get("change_request"))
        _add_opt(argv, "--expected-head", a.get("expected_head"))
        _add_opt(argv, "--expected-subject-version", a.get("expected_subject_version"))
        _add_opt(argv, "--tx-id", a.get("tx_id"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        _add_opt(argv, "--respect-leases", bool(a.get("respect_leases", False)))
        for ev in (a.get("evidence") or []):
            argv.extend(["--evidence", str(ev)])
        return run_cli_fn(argv)

    if op == "stage_write":
        argv = ["stage-write", str(a.get("subject") or ""), str(a.get("field") or ""),
                "--stage", str(a.get("stage") or "design"), "--value", _json_str(a.get("value")),
                "--role", str(a.get("role") or ""), "--rationale", str(a.get("rationale") or "")]
        _add_opt(argv, "--actor", a.get("actor"))
        if a.get("provenance") is not None:
            argv.extend(["--provenance", _json_str(a["provenance"])])
        _add_opt(argv, "--posture", a.get("posture"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op == "set_governing":
        argv = ["set-governing", str(a.get("subject") or ""), str(a.get("field") or ""),
                "--stage", str(a.get("stage") or ""), "--role", str(a.get("role") or ""),
                "--rationale", str(a.get("rationale") or "")]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--change-request", a.get("change_request"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op in ("confirm_candidate", "reject_candidate"):
        cmd = "confirm-candidate" if op == "confirm_candidate" else "reject-candidate"
        argv = [cmd, str(a.get("subject") or ""), str(a.get("field") or ""),
                "--role", str(a.get("role") or ""), "--rationale", str(a.get("rationale") or "")]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--stage", a.get("stage"))
        _add_opt(argv, "--candidate-id", a.get("candidate_id"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op == "policy_update":
        argv = ["policy", "update", "--policy", _json_str(a.get("policy") or a.get("payload") or {}),
                "--role", str(a.get("role") or ""), "--rationale", str(a.get("rationale") or "")]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--approval-ref", a.get("approval_ref"))
        _add_opt(argv, "--change-request", a.get("change_request"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op == "migrate_policy":
        argv = ["migrate-policy", "--role", str(a.get("role") or ""),
                "--rationale", str(a.get("rationale") or "Migrate manifest authority_policy into event log")]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op == "approve":
        argv = ["approve", str(a.get("subject") or ""), "--role", str(a.get("role") or ""),
                "--rationale", str(a.get("rationale") or ""), "--json"]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--decision", a.get("decision"))
        return run_cli_fn(argv)

    if op == "artifact_add":
        argv = ["artifact", "add", str(a.get("file") or "")]
        _add_opt(argv, "--subject", a.get("subject"))
        _add_opt(argv, "--field", a.get("field"))
        _add_opt(argv, "--role", a.get("role"))
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--rationale", a.get("rationale"))
        _add_opt(argv, "--stage", a.get("stage"))
        _add_opt(argv, "--artifact-role", a.get("artifact_role"))
        _add_opt(argv, "--mime", a.get("mime"))
        _add_opt(argv, "--uri", a.get("uri"))
        _add_opt(argv, "--basis", a.get("basis"))
        _add_opt(argv, "--candidate-id", a.get("candidate_id"))
        _add_opt(argv, "--tx-id", a.get("tx_id"))
        _add_opt(argv, "--no-copy", bool(a.get("no_copy", False)))
        _add_opt(argv, "--confirm", bool(a.get("confirm", False)))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    if op == "recompute":
        argv = ["recompute", "--role", str(a.get("role") or ""), "--rationale", str(a.get("rationale") or "Recompute")]
        _add_opt(argv, "--actor", a.get("actor"))
        _add_opt(argv, "--input-set", a.get("input_set"))
        _add_opt(argv, "--dry-run", bool(a.get("dry_run", False)))
        return run_cli_fn(argv)

    raise SotError(f"unsupported sot_commit op '{op}'")
