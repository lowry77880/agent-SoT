"""Conservative disjoint-entity delta rebase for multi-store federation (stdlib only)."""
import copy
import json
import os

from . import core
from .core import (
    advance_state_cache,
    replay,
    seal,
    snapshot_path,
    write_snapshot,
)
from .sync import DeltaConflictError

ALLOWED_REBASE_TYPES = frozenset({
    "entity.created",
    "entity.revised",
    "decision.recorded",
    "status.changed",
})
FORBIDDEN_REBASE_KINDS = frozenset({"requirement", "project"})


class RebaseConflictError(DeltaConflictError):
    """Raised when --rebase cannot prove disjointness or strict merged validity (exit 3, zero mutation)."""

    def __init__(
        self,
        detail,
        conflicts=None,
        local_head_event=None,
        local_head=None,
        base_event=None,
        base_hash=None,
        fork=None,
    ):
        self.detail = detail
        self.conflicts = list(conflicts or [])
        super().__init__(
            "rebase_conflict",
            local_head_event=local_head_event,
            local_head=local_head,
            base_event=base_event,
            base_hash=base_hash,
            fork=fork,
        )


def _check_suffix_events(events, anc_st, side_label):
    """Verify every event in a divergent suffix is a single concrete non-protected entity mutation."""
    subjects = set()
    conflicts = []
    created_in_suffix = {}
    for ev in events:
        etype = ev.get("type")
        sid = ev.get("subject")
        eid = ev.get("event_id", "?")
        if etype not in ALLOWED_REBASE_TYPES:
            conflicts.append(f"{side_label} {eid}: global/structural event type '{etype}' cannot be auto-rebased")
            continue
        if not isinstance(sid, str) or not sid.strip():
            conflicts.append(f"{side_label} {eid}: missing concrete entity subject")
            continue
        pl = ev.get("payload") or {}
        pl_kind = pl.get("kind") if isinstance(pl, dict) else None
        anc_ent = anc_st["entities"].get(sid)
        if etype in ("entity.created", "decision.recorded"):
            eff_kind = pl_kind or ("decision" if etype == "decision.recorded" else None)
            if eff_kind in FORBIDDEN_REBASE_KINDS:
                conflicts.append(f"{side_label} {eid}: protected kind '{eff_kind}' on '{sid}' cannot be auto-rebased")
                continue
            created_in_suffix[sid] = eff_kind
        elif etype == "entity.revised":
            eff_kind = (anc_ent or {}).get("kind") or created_in_suffix.get(sid)
            if eff_kind in FORBIDDEN_REBASE_KINDS:
                conflicts.append(f"{side_label} {eid}: protected kind '{eff_kind}' on '{sid}' cannot be auto-rebased")
                continue
        elif etype == "status.changed":
            if sid not in anc_st["entities"] and sid not in created_in_suffix:
                conflicts.append(f"{side_label} {eid}: status.changed on non-entity subject '{sid}' cannot be auto-rebased")
                continue
            eff_kind = (anc_ent or {}).get("kind") or created_in_suffix.get(sid)
            if eff_kind in FORBIDDEN_REBASE_KINDS:
                conflicts.append(f"{side_label} {eid}: protected kind '{eff_kind}' on '{sid}' cannot be auto-rebased")
                continue
        subjects.add(sid)
    return subjects, conflicts


def rebase_delta_locked(local, base_idx, common_prefix_len, evs, delta, dry_run=False):
    """Conservatively rebase provably disjoint local entity edits onto an incoming remote delta.

    Must be called while holding core.log_write_lock(). Fails closed with RebaseConflictError
    (zero disk or cache mutation) on any shared-entity, global/structural, archive-boundary,
    schema, requirement, or strict validation conflict.
    """
    from .schema_check import SchemaValidationError, validate, validate_event_schema
    from .views import materialize

    lh = local[-1] if local else None
    anc_idx = base_idx + common_prefix_len
    prefix = local[:anc_idx + 1]
    local_suffix = local[anc_idx + 1:]
    remote_suffix = evs[common_prefix_len:]
    anc_ev = prefix[-1] if prefix else None

    if not remote_suffix:
        return {
            "dry_run": bool(dry_run),
            "base_event": delta.get("base_event"),
            "ancestor_event": anc_ev["event_id"] if anc_ev else None,
            "ancestor_hash": anc_ev["hash"] if anc_ev else None,
            "skipped_existing": common_prefix_len,
            "applied": 0,
            "would_apply": 0,
            "rebased_local_events": 0,
            "rebased_event_map": {},
            "head_event": lh["event_id"] if lh else None,
            "log_head": lh["hash"] if lh else None,
            "status": "up_to_date",
        }

    archive_count = sum(len(core._read_jsonl_file(seg)) for seg in core.archive_segments())
    if anc_idx + 1 < archive_count:
        raise RebaseConflictError(
            "common ancestor predates rotated archive segment",
            conflicts=[f"common ancestor seq {anc_idx + 1} is inside rotated archive (archive_count={archive_count})"],
            local_head_event=lh and lh["event_id"],
            local_head=lh and lh["hash"],
            base_event=delta.get("base_event"),
            base_hash=delta.get("base_hash"),
        )

    anc_st = replay(prefix)
    local_subjects, local_conflicts = _check_suffix_events(local_suffix, anc_st, "local")
    remote_subjects, remote_conflicts = _check_suffix_events(remote_suffix, anc_st, "remote")
    conflicts = local_conflicts + remote_conflicts
    overlap = sorted(local_subjects & remote_subjects)
    if overlap:
        conflicts.append("shared entity conflict: " + ", ".join(overlap))
    if conflicts:
        raise RebaseConflictError(
            "divergent logs are not provably disjoint",
            conflicts=conflicts,
            local_head_event=lh and lh["event_id"],
            local_head=lh and lh["hash"],
            base_event=delta.get("base_event"),
            base_hash=delta.get("base_hash"),
        )

    for re_ev in remote_suffix:
        try:
            validate_event_schema(re_ev)
        except SchemaValidationError as ex:
            raise RebaseConflictError(
                f"remote event {re_ev.get('event_id')} failed schema validation",
                conflicts=[str(v) for v in ex.violations],
                local_head_event=lh and lh["event_id"],
                local_head=lh and lh["hash"],
                base_event=delta.get("base_event"),
                base_hash=delta.get("base_hash"),
            ) from ex

    prev = remote_suffix[-1]
    id_map = {}
    rebased_local = []
    for le in local_suffix:
        ev_body = {k: copy.deepcopy(v) for k, v in le.items() if k not in ("seq", "event_id", "prev_hash", "hash")}
        if ev_body.get("parents"):
            ev_body["parents"] = [id_map.get(p, p) for p in ev_body["parents"]]
        new_ev = seal(ev_body, prev)
        try:
            validate_event_schema(new_ev)
        except SchemaValidationError as ex:
            raise RebaseConflictError(
                f"rebased local event {le.get('event_id')} failed schema validation",
                conflicts=[str(v) for v in ex.violations],
                local_head_event=lh and lh["event_id"],
                local_head=lh and lh["hash"],
                base_event=delta.get("base_event"),
                base_hash=delta.get("base_hash"),
            ) from ex
        id_map[le["event_id"]] = new_ev["event_id"]
        rebased_local.append(new_ev)
        prev = new_ev

    merged = prefix + remote_suffix + rebased_local
    merged_st = replay(merged)
    val_errors, _ = validate(merged_st)
    if val_errors:
        raise RebaseConflictError(
            "rebased state failed strict validation (log unchanged)",
            conflicts=val_errors,
            local_head_event=lh and lh["event_id"],
            local_head=lh and lh["hash"],
            base_event=delta.get("base_event"),
            base_hash=delta.get("base_hash"),
        )

    res = {
        "dry_run": bool(dry_run),
        "base_event": delta.get("base_event"),
        "ancestor_event": anc_ev["event_id"] if anc_ev else None,
        "ancestor_hash": anc_ev["hash"] if anc_ev else None,
        "skipped_existing": common_prefix_len,
        "applied": 0 if dry_run else len(remote_suffix),
        "would_apply": len(remote_suffix),
        "rebased_local_events": len(rebased_local),
        "rebased_event_map": id_map,
        "head_event": merged[-1]["event_id"],
        "log_head": merged[-1]["hash"],
        "status": "verified_rebase" if dry_run else "rebased",
    }
    if dry_run:
        return res

    active_merged = merged[archive_count:]
    tmp_path = core.LOG + ".rebase.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        for e in active_merged:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp_path, core.LOG)
    advance_state_cache(merged_st, core.LOG)
    if os.path.isfile(snapshot_path(core.LOG)):
        write_snapshot(merged_st, core.LOG)
    materialize(merged_st)
    return res


__all__ = ["ALLOWED_REBASE_TYPES", "FORBIDDEN_REBASE_KINDS", "RebaseConflictError", "rebase_delta_locked"]
