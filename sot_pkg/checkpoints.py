"""Durable agent workspace checkpoints for cold-start task recovery (QA-02).

Stores append-only JSONL workspace checkpoints under <store_root>/workspaces/<workspace_id>.jsonl.
A fresh agent with zero prior conversation history calls:
  sot.py workspace resume <workspace_id>
and reconstructs in 1 call:
  - exact checkpoint state (task_summary, verified_fact_ids, pending_queue, open_blockers, notes)
  - base_head_event / base_head_hash at checkpoint time
  - delta_since_checkpoint (all store changes since the checkpoint was saved)
"""
import json
import os
import re

from . import core
from .core import SotError, cached_state, compute_delta, now_iso, state_head

__all__ = [
    "WorkspaceError",
    "workspaces_dir",
    "save_workspace_checkpoint",
    "load_workspace_checkpoint",
    "resume_workspace_checkpoint",
    "list_workspace_checkpoints",
    "delete_workspace_checkpoint",
]

_WS_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class WorkspaceError(SotError):
    """Raised on invalid workspace IDs or missing workspace checkpoints."""


def _validate_ws_id(workspace_id):
    if not isinstance(workspace_id, str) or not _WS_ID_RE.match(workspace_id):
        raise WorkspaceError(
            f"invalid workspace_id {workspace_id!r}; use 1-128 chars matching [A-Za-z0-9._-]"
        )
    return workspace_id


def workspaces_dir(root=None):
    base = root if root is not None else core.ROOT
    return os.path.join(base, "workspaces")


def _ws_path(workspace_id, root=None):
    _validate_ws_id(workspace_id)
    return os.path.join(workspaces_dir(root), f"{workspace_id}.jsonl")


def load_workspace_checkpoint(workspace_id, root=None, history=False):
    """Load the latest checkpoint record (or full history list) for workspace_id."""
    p = _ws_path(workspace_id, root=root)
    if not os.path.isfile(p):
        raise WorkspaceError(f"workspace checkpoint '{workspace_id}' not found")
    records = []
    with open(p, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    if not records:
        raise WorkspaceError(f"workspace checkpoint '{workspace_id}' is empty")
    return records if history else records[-1]


def save_workspace_checkpoint(
    workspace_id,
    *,
    role=None,
    agent_id=None,
    task_summary=None,
    verified_fact_ids=None,
    pending_queue=None,
    open_blockers=None,
    notes=None,
    root=None,
):
    """Append a durable workspace checkpoint anchored to the current store head."""
    _validate_ws_id(workspace_id)
    st = cached_state()
    head_ev, head_hash = state_head(st)[:2]
    prev = None
    p = _ws_path(workspace_id, root=root)
    if os.path.isfile(p):
        try:
            prev = load_workspace_checkpoint(workspace_id, root=root)
        except WorkspaceError:
            prev = None
    version = (int(prev.get("version", 0)) + 1) if isinstance(prev, dict) else 1
    rec = {
        "workspace_id": workspace_id,
        "version": version,
        "saved_at": now_iso(),
        "role": role if role is not None else (prev.get("role") if prev else None),
        "agent_id": agent_id if agent_id is not None else (prev.get("agent_id") if prev else None),
        "base_head_event": head_ev,
        "base_head_hash": head_hash,
        "task_summary": task_summary if task_summary is not None else (prev.get("task_summary", "") if prev else ""),
        "verified_fact_ids": list(verified_fact_ids) if verified_fact_ids is not None else list((prev or {}).get("verified_fact_ids") or []),
        "pending_queue": list(pending_queue) if pending_queue is not None else list((prev or {}).get("pending_queue") or []),
        "open_blockers": list(open_blockers) if open_blockers is not None else list((prev or {}).get("open_blockers") or []),
        "notes": dict(notes) if notes is not None else dict((prev or {}).get("notes") or {}),
    }
    wdir = workspaces_dir(root)
    os.makedirs(wdir, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return rec


def resume_workspace_checkpoint(workspace_id, root=None):
    """Resume a workspace checkpoint with live store delta since base_head_event."""
    cp = load_workspace_checkpoint(workspace_id, root=root)
    st = cached_state()
    cur_ev, cur_hash = state_head(st)[:2]
    base_ev = cp.get("base_head_event")
    delta = None
    if base_ev and cur_ev and base_ev != cur_ev:
        try:
            delta = compute_delta(st, base_ev)
        except Exception:
            delta = {"error": f"could not compute delta from {base_ev} to {cur_ev}"}
    elif base_ev == cur_ev:
        delta = {
            "from_event": base_ev,
            "head_event": cur_ev,
            "new_events_count": 0,
            "changed_entities": [],
            "opened_issues": [],
            "resolved_issues": [],
            "stale_bindings": [],
        }
    return {
        "op": "workspace_resume",
        "workspace_id": workspace_id,
        "checkpoint": cp,
        "current_head_event": cur_ev,
        "current_head_hash": cur_hash,
        "store_advanced": base_ev != cur_ev,
        "delta_since_checkpoint": delta,
    }


def list_workspace_checkpoints(root=None):
    """List all saved workspace checkpoints in the store."""
    wdir = workspaces_dir(root)
    if not os.path.isdir(wdir):
        return []
    out = []
    for fname in sorted(os.listdir(wdir)):
        if not fname.endswith(".jsonl"):
            continue
        wid = fname[:-6]
        try:
            cp = load_workspace_checkpoint(wid, root=root)
            out.append({
                "workspace_id": wid,
                "version": cp.get("version", 1),
                "saved_at": cp.get("saved_at"),
                "role": cp.get("role"),
                "agent_id": cp.get("agent_id"),
                "base_head_event": cp.get("base_head_event"),
                "task_summary": cp.get("task_summary", ""),
                "verified_count": len(cp.get("verified_fact_ids") or []),
                "pending_count": len(cp.get("pending_queue") or []),
                "blockers_count": len(cp.get("open_blockers") or []),
            })
        except WorkspaceError:
            continue
    return out


def delete_workspace_checkpoint(workspace_id, root=None):
    """Remove a workspace checkpoint file."""
    p = _ws_path(workspace_id, root=root)
    if not os.path.isfile(p):
        raise WorkspaceError(f"workspace checkpoint '{workspace_id}' not found")
    os.remove(p)
    return {"op": "workspace_delete", "workspace_id": workspace_id, "deleted": True}
