"""Advisory subject leases: list/acquire/release, conflicts, diagnostics and fail-closed enforcement (split from core)."""
import contextlib
import copy
import datetime as dt
try:
    import fcntl
except ImportError:  # non-POSIX fallback
    fcntl = None
import hashlib
import io
import json
import os
import re
import tarfile
import zlib
from zoneinfo import ZoneInfo


from . import core as _core


# ---------------------------------------------------------------- advisory subject leases
def leases_path(log_path=None):
    lp = log_path or _core.LOG
    return os.path.join(os.path.dirname(lp), ".leases.json")


def _parse_iso_dt(val):
    if not isinstance(val, str) or not val:
        return None
    try:
        try:
            parsed = dt.datetime.fromisoformat(val)
        except ValueError:
            # Python 3.10 does not accept a trailing UTC "Z" in fromisoformat.
            if not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}"
                r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?Z", val
            ):
                raise
            parsed = dt.datetime.fromisoformat(val[:-1]).replace(tzinfo=dt.timezone.utc)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZoneInfo("America/Chicago"))
        return parsed
    except ValueError:
        return None


def _now_dt():
    return dt.datetime.now(ZoneInfo("America/Chicago"))


def _load_leases_unlocked(log_path=None):
    path = leases_path(log_path)
    if not os.path.isfile(path):
        return {}
    try:
        raw = _core.read_json(path)
    except Exception:
        return {}
    leases = raw.get("leases") if isinstance(raw, dict) else {}
    return leases if isinstance(leases, dict) else {}


def _save_leases_unlocked(leases, log_path=None):
    path = leases_path(log_path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + f".tmp.{os.getpid()}"
    payload = {"version": 1, "leases": leases}
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _prune_expired_leases(leases, now=None):
    cur = now or _now_dt()
    active = {}
    pruned = 0
    for sid, rec in (leases or {}).items():
        if not isinstance(rec, dict):
            pruned += 1
            continue
        exp = _parse_iso_dt(rec.get("expires_at"))
        if exp is None or exp <= cur:
            pruned += 1
        else:
            active[sid] = rec
    return active, pruned


def list_leases(include_expired=False, subject=None, log_path=None):
    """Return active (or all) advisory subject leases sorted by subject."""
    raw = _load_leases_unlocked(log_path)
    now = _now_dt()
    active, pruned = _prune_expired_leases(raw, now=now)
    items = raw if include_expired else active
    out = []
    for sid in sorted(items.keys()):
        if subject and sid != subject:
            continue
        rec = dict(items[sid])
        exp = _parse_iso_dt(rec.get("expires_at"))
        rem = int(max(0, (exp - now).total_seconds())) if exp else 0
        rec["remaining_seconds"] = rem
        rec["expired"] = (exp is None or exp <= now)
        out.append(rec)
    return out, pruned


def respect_leases_enabled(flag=False):
    """Opt-in lease enforcement: explicit flag or SOT_RESPECT_LEASES=1 in the environment."""
    return bool(flag) or os.environ.get("SOT_RESPECT_LEASES", "").strip().lower() in ("1", "true", "yes", "on")


def lease_conflicts(subjects, actor, log_path=None):
    """Read-only: active leases on the given subjects held by an actor other than 'actor' (sorted by subject)."""
    wanted = [s for s in dict.fromkeys(subjects or []) if isinstance(s, str) and s]
    if not wanted:
        return []
    active, _ = _prune_expired_leases(_load_leases_unlocked(log_path), now=_now_dt())
    out = []
    for sid in sorted(wanted):
        rec = active.get(sid)
        if rec and rec.get("holder") != actor:
            out.append({"subject": sid, "holder": rec.get("holder"), "role": rec.get("role"),
                        "purpose": rec.get("purpose", ""), "expires_at": rec.get("expires_at")})
    return out


def lease_diagnostics(subjects, actor, enforced, log_path=None):
    """Structured lease diagnostics for write planners (simulate/recompute output)."""
    return {"enforced": bool(enforced), "actor": actor, "conflicts": lease_conflicts(subjects, actor, log_path=log_path)}


def enforce_leases(subjects, actor, log_path=None):
    """Fail closed (LeaseConflictError) if any subject holds an active lease owned by a different actor."""
    wanted = [s for s in dict.fromkeys(subjects or []) if isinstance(s, str) and s]
    if not wanted:
        return []
    active, _ = _prune_expired_leases(_load_leases_unlocked(log_path), now=_now_dt())
    checked = []
    for sid in wanted:
        rec = active.get(sid)
        if rec and rec.get("holder") != actor:
            raise _core.LeaseConflictError(sid, rec)
        checked.append(sid)
    return checked


def check_lease_role(role):
    """Enforce RBAC for lease/release: role must be known and have 'propose' or 'lease' permission."""
    perms = _core.store_permissions()
    if role not in perms:
        known = ", ".join(_core.store_roles(include_system=False))
        raise _core.SotError(f"unknown role '{role}'. Known roles: {known}")
    role_ops = perms[role]
    if "propose" not in role_ops and "lease" not in role_ops:
        raise _core.SotError(
            f"role '{role}' is not permitted to acquire or release leases (requires 'propose' or 'lease' permission)"
        )


def acquire_lease(subject, holder, role, ttl_seconds=300, purpose="", force=False, log_path=None):
    """Acquire or renew an advisory subject lease with TTL in gitignored .leases.json."""
    if not isinstance(subject, str) or not subject.strip():
        raise _core.SotError("lease subject is required")
    if not isinstance(holder, str) or not holder.strip():
        raise _core.SotError("lease holder/actor is required")
    if role not in _core.store_permissions():
        raise _core.SotError(f"unknown role '{role}'")
    ttl = int(ttl_seconds)
    if ttl < 1 or ttl > 86400:
        raise _core.SotError("lease ttl_seconds must be between 1 and 86400")

    with _core.log_write_lock(log_path):
        now = _now_dt()
        raw = _load_leases_unlocked(log_path)
        active, _ = _prune_expired_leases(raw, now=now)
        existing = active.get(subject)
        if existing and existing.get("holder") != holder and not force:
            raise _core.LeaseConflictError(subject, existing)
        exp = now + dt.timedelta(seconds=ttl)
        token = _core.sha({"subject": subject, "holder": holder, "at": now.isoformat()})[:12]
        rec = {
            "subject": subject,
            "holder": holder,
            "role": role,
            "purpose": str(purpose or ""),
            "acquired_at": now.replace(microsecond=0).isoformat(),
            "expires_at": exp.replace(microsecond=0).isoformat(),
            "ttl_seconds": ttl,
            "token": token,
        }
        active[subject] = rec
        _save_leases_unlocked(active, log_path)
    out = dict(rec)
    out["remaining_seconds"] = ttl
    out["renewed"] = bool(existing and existing.get("holder") == holder)
    out["overridden"] = bool(existing and existing.get("holder") != holder and force)
    return out


def release_lease(subject, holder=None, force=False, log_path=None):
    """Release an advisory subject lease."""
    if not isinstance(subject, str) or not subject.strip():
        raise _core.SotError("lease subject is required")
    with _core.log_write_lock(log_path):
        now = _now_dt()
        raw = _load_leases_unlocked(log_path)
        active, _ = _prune_expired_leases(raw, now=now)
        existing = active.get(subject)
        if not existing:
            if len(active) != len(raw):
                _save_leases_unlocked(active, log_path)
            return {"released": False, "subject": subject, "reason": "not_found"}
        if holder and existing.get("holder") != holder and not force:
            raise _core.LeaseConflictError(subject, existing)
        del active[subject]
        _save_leases_unlocked(active, log_path)
    return {"released": True, "subject": subject, "previous": existing}
