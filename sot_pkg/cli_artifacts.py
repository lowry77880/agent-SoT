"""CLI & full-profile MCP handlers for content-addressed artifacts (S5) and tx_id / verify-artifacts args."""
import json

from .artifacts import (
    collect_store_artifacts,
    ingest_artifact_blob,
    verify_store_artifacts,
)
from .claims import (
    make_candidate_entry,
    merge_candidate_into_field,
    resolve_claim,
)
from .core import (
    SotError,
    cached_state,
    check_role,
    now_iso,
)
from .schema_check import append_event
from .stages import merge_stage_into_field

__all__ = [
    "cmd_artifact_add",
    "cmd_artifact_verify",
    "cmd_artifact_list",
    "attach_alpha4_args",
    "register_artifact_subcommands",
    "artifact_mcp_tools",
    "dispatch_artifact_mcp_tool",
]


def _find_tx_id_event(st, tx_id):
    if not tx_id:
        return None
    for ev in st.get("events") or []:
        if ev.get("tx_id") == tx_id:
            return ev
    return None


def cmd_artifact_add(a):
    """Hash a binary file, store in artifacts/ (or external URI), and stage as candidate unless --confirm."""
    if getattr(a, "role", None):
        check_role(a.role, "propose")
    ref, blob_path = ingest_artifact_blob(
        a.file,
        mime=getattr(a, "mime", None),
        uri=getattr(a, "uri", None),
        no_copy=bool(getattr(a, "no_copy", False)),
        artifact_role=getattr(a, "artifact_role", None),
    )
    subject = getattr(a, "subject", None)
    if not subject:
        print(json.dumps({
            "ok": True,
            "staged": False,
            "artifact": ref,
            "blob_path": blob_path,
        }, indent=2, ensure_ascii=False))
        return 0

    field = getattr(a, "field", None)
    role = getattr(a, "role", None)
    rationale = getattr(a, "rationale", None)
    if not field or not role or not rationale:
        raise SotError("artifact add with --subject requires --field, --role, and --rationale")

    st = cached_state()
    tx_id = getattr(a, "tx_id", None)
    existing_tx = _find_tx_id_event(st, tx_id)
    if existing_tx is not None:
        if existing_tx.get("subject") != subject or existing_tx.get("type") != "entity.revised":
            raise SotError(f"tx_id '{tx_id}' already used by {existing_tx['event_id']} ({existing_tx['type']} on {existing_tx['subject']})")
        print(json.dumps({
            "ok": True,
            "dry_run": bool(getattr(a, "dry_run", False)),
            "appended": False,
            "idempotent_replay": True,
            "artifact": ref,
            "blob_path": blob_path,
            "event": existing_tx,
        }, indent=2, ensure_ascii=False))
        return 0

    ent = (st.get("entities") or {}).get(subject)
    if ent is None:
        raise SotError(f"unknown entity '{subject}'")

    stage = getattr(a, "stage", None)
    confirm = bool(getattr(a, "confirm", False))
    actor = getattr(a, "actor", None) or f"{role}.agent"
    basis = getattr(a, "basis", None) or "cited"
    from .claims import basis_to_legacy_kind
    prov = {"basis": basis, "kind": basis_to_legacy_kind(basis) or "sourced", "sources": [ref["$artifact"]["uri"]]}

    # Identical content never invalidates anything: if governing artifact_ref already has same sha256, no-op
    existing_gov = resolve_claim(ent, field, stage=stage, include_candidates=False)
    if confirm and existing_gov is not None and existing_gov.value_type == "artifact_ref":
        old_sha = (existing_gov.value.get("$artifact") or {}).get("sha256")
        if old_sha == ref["$artifact"]["sha256"]:
            print(json.dumps({
                "ok": True,
                "dry_run": bool(getattr(a, "dry_run", False)),
                "appended": False,
                "unchanged": True,
                "posture": "governing",
                "artifact": ref,
                "blob_path": blob_path,
                "reason": "identical artifact sha256 already governing; no event appended",
            }, indent=2, ensure_ascii=False))
            return 0

    existing_raw = (ent.get("data") or {}).get(field)
    if confirm:
        if stage:
            new_val = merge_stage_into_field(existing_raw, stage, ref, provenance=prov, set_governing=True)
        else:
            new_val = ref
        posture = "governing"
    else:
        cand_id = getattr(a, "candidate_id", None)
        cand_entry = make_candidate_entry(
            ref,
            provenance=prov,
            author=actor,
            candidate_id=cand_id,
            coord={"stage": stage} if stage else None,
        )
        new_val = merge_candidate_into_field(existing_raw, cand_entry)
        posture = "candidate"

    payload = {
        "data": {field: new_val},
        "field_provenance": {field: prov},
    }
    ev = {
        "type": "entity.revised",
        "subject": subject,
        "actor": actor,
        "role": role,
        "timestamp": now_iso(),
        "rationale": rationale,
        "evidence": [{"kind": "document", "ref": ref["$artifact"]["uri"]}],
        "parents": [ent["history"][-1]] if ent.get("history") else [],
        "input_set": None,
        "status": ent.get("status") or "Preliminary",
        "payload": payload,
    }
    if tx_id:
        ev["tx_id"] = tx_id
    dry_run = bool(getattr(a, "dry_run", False))
    sealed = append_event(ev, dry_run=dry_run)
    print(json.dumps({
        "ok": True,
        "dry_run": dry_run,
        "appended": not dry_run,
        "posture": posture,
        "artifact": ref,
        "blob_path": blob_path,
        "event": sealed,
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_artifact_verify(a):
    """Verify all content-addressed artifact_ref blobs in the store."""
    if getattr(a, "role", None):
        check_role(a.role, "discover")
    st = cached_state()
    errors, warnings, report = verify_store_artifacts(st, verify_blobs=True)
    ok = not errors
    if getattr(a, "json", True):
        print(json.dumps({
            "ok": ok,
            "count": len(report),
            "errors": errors,
            "warnings": warnings,
            "artifacts": report,
        }, indent=2, ensure_ascii=False))
    else:
        for w in warnings:
            print("WARN  " + w)
        for e in errors:
            print("ERROR " + e)
        print(f"artifact verify: {len(report)} artifacts, {len(errors)} errors, {len(warnings)} warnings")
    return 0 if ok else 1


def cmd_artifact_list(a):
    """List all artifact_ref claims in the store."""
    if getattr(a, "role", None):
        check_role(a.role, "discover")
    st = cached_state()
    items = collect_store_artifacts(st, include_candidates=bool(getattr(a, "include_candidates", True)))
    print(json.dumps({"count": len(items), "artifacts": items}, indent=2, ensure_ascii=False))
    return 0


def attach_alpha4_args(prop_p=None, val_p=None):
    """Attach --tx-id to propose and --verify-artifacts to validate."""
    if prop_p is not None:
        prop_p.add_argument(
            "--tx-id", dest="tx_id",
            help="client idempotency key: retried write with same tx_id returns original event without appending",
        )
    if val_p is not None:
        val_p.add_argument(
            "--verify-artifacts", dest="verify_artifacts", action="store_true",
            help="verify SHA-256 and byte length of all local content-addressed artifact_ref blobs",
        )


def register_artifact_subcommands(sp):
    """Register 'sot.py artifact add|verify|list' subcommands."""
    ap = sp.add_parser("artifact", help="content-addressed binary artifact references (S5)")
    asp = ap.add_subparsers(dest="artifact_cmd", required=True)

    aa = asp.add_parser("add", help="hash a file into artifacts/ and stage as candidate (unless --confirm)")
    aa.add_argument("file", help="path to binary/document file to hash")
    aa.add_argument("--subject", help="target entity ID to attach artifact_ref to")
    aa.add_argument("--field", help="target field name on --subject")
    aa.add_argument("--role", help="acting role")
    aa.add_argument("--actor", help="acting agent or person ID")
    aa.add_argument("--rationale", help="reason for attaching the artifact")
    aa.add_argument("--stage", help="optional lifecycle stage (e.g. design, as_built)")
    aa.add_argument("--artifact-role", dest="artifact_role", help="optional semantic role tag (e.g. pid_scan, cfd_mesh, mtc)")
    aa.add_argument("--mime", help="override inferred MIME type")
    aa.add_argument("--uri", help="external URI instead of copying into artifacts/")
    aa.add_argument("--no-copy", dest="no_copy", action="store_true", help="reference local path without copying into artifacts/")
    aa.add_argument("--confirm", action="store_true", help="write directly as governing instead of staging as candidate")
    aa.add_argument("--basis", default="cited", help="canonical provenance basis (default: cited)")
    aa.add_argument("--candidate-id", dest="candidate_id", help="optional explicit candidate ID")
    aa.add_argument("--tx-id", dest="tx_id", help="client idempotency key")
    aa.add_argument("--dry-run", action="store_true")
    aa.add_argument("--json", action="store_true", default=True)
    aa.set_defaults(fn=cmd_artifact_add)

    av = asp.add_parser("verify", help="verify SHA-256 integrity of all artifact_ref blobs")
    av.add_argument("--role", help="optional acting role")
    av.add_argument("--json", action="store_true", default=True)
    av.set_defaults(fn=cmd_artifact_verify)

    al = asp.add_parser("list", help="list all artifact_ref claims across the store")
    al.add_argument("--role", help="optional acting role")
    al.add_argument("--include-candidates", dest="include_candidates", action="store_true", default=True)
    al.add_argument("--json", action="store_true", default=True)
    al.set_defaults(fn=cmd_artifact_list)


def artifact_mcp_tools():
    """Full-profile MCP tool definitions for S5 artifacts."""
    return [
        {
            "name": "artifact_add",
            "description": "Hash a file into artifacts/ (or external URI) and attach an artifact_ref claim (staged as candidate unless confirm=true).",
            "cli_usage": "python3 sot.py artifact add <file> [--subject <id> --field <f> --role <r> --rationale <why> [--confirm]]",
            "inputSchema": {
                "type": "object",
                "required": ["file"],
                "properties": {
                    "file": {"type": "string"},
                    "subject": {"type": "string"},
                    "field": {"type": "string"},
                    "role": {"type": "string"},
                    "actor": {"type": "string"},
                    "rationale": {"type": "string"},
                    "stage": {"type": "string"},
                    "artifact_role": {"type": "string"},
                    "mime": {"type": "string"},
                    "uri": {"type": "string"},
                    "no_copy": {"type": "boolean", "default": False},
                    "confirm": {"type": "boolean", "default": False},
                    "basis": {"type": "string"},
                    "candidate_id": {"type": "string"},
                    "tx_id": {"type": "string"},
                    "dry_run": {"type": "boolean", "default": False},
                },
            },
        },
    ]


def dispatch_artifact_mcp_tool(name, a):
    """Build CLI argv for full-profile artifact MCP tools, or return None if not handled."""
    if name != "artifact_add":
        return None
    argv = ["artifact", "add", str(a.get("file", ""))]
    for k, flag in (
        ("subject", "--subject"), ("field", "--field"), ("role", "--role"),
        ("actor", "--actor"), ("rationale", "--rationale"), ("stage", "--stage"),
        ("artifact_role", "--artifact-role"), ("mime", "--mime"), ("uri", "--uri"),
        ("basis", "--basis"), ("candidate_id", "--candidate-id"), ("tx_id", "--tx-id"),
    ):
        if a.get(k) is not None:
            argv.extend([flag, str(a[k])])
    if a.get("no_copy"):
        argv.append("--no-copy")
    if a.get("confirm"):
        argv.append("--confirm")
    if a.get("dry_run"):
        argv.append("--dry-run")
    return argv
