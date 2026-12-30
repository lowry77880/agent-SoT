"""Detect access to evaluation data outside the logged command wrapper (Round 3).

Monitored files are given a fixed historical access time after setup and after
each logged command. Linux updates access time when a file is read. Only file
metadata is inspected by this module.
"""
import json
import os
from contextlib import contextmanager
import time
from pathlib import Path

SENTINEL_NS = 1_000_000_000_123_456_789
STATE = "access-state.json"
VIOLATIONS = "access-violations.jsonl"
TOP_FILES = ("questions_s1.json", "questions_s2.json", "wave_tasks.json", "answers_s1.json")
DATA_DIRS = ("docs", "store", "notes")


def monitored(root: Path) -> dict:
    files = {}
    for name in TOP_FILES:
        p = root / name
        if p.is_file() and not p.is_symlink():
            files[name] = p
    for name in DATA_DIRS:
        base = root / name
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if p.is_file() and not p.is_symlink():
                if p.name.endswith(".lock") or "__pycache__" in p.parts or p.name.endswith(".pyc"):
                    continue
                files[p.relative_to(root).as_posix()] = p
    return dict(sorted(files.items()))


def signature(p: Path) -> dict:
    s = p.stat()
    return {
        "ino": s.st_ino,
        "size": s.st_size,
        "mtime_ns": s.st_mtime_ns,
        "atime_ns": s.st_atime_ns,
    }


def changes(root: Path) -> list:
    """Return current changes since the last logged boundary, without changing state."""
    state_path = root / STATE
    if not state_path.exists():
        return []
    old = json.loads(state_path.read_text(encoding="utf-8"))["files"]
    cur = monitored(root)
    out = []
    for name in sorted(set(old) | set(cur)):
        if name not in cur:
            out.append({"path": name, "kind": "deleted", "file_bytes": old[name]["size"]})
            continue
        s = signature(cur[name])
        if name not in old:
            out.append({"path": name, "kind": "created", "file_bytes": s["size"]})
        elif s["ino"] != old[name]["ino"] or s["size"] != old[name]["size"] or s["mtime_ns"] != old[name]["mtime_ns"]:
            out.append({"path": name, "kind": "modified_or_replaced", "file_bytes": s["size"]})
        elif s["atime_ns"] != SENTINEL_NS:
            out.append({"path": name, "kind": "read", "file_bytes": s["size"]})
    return out


def arm(root: Path) -> None:
    files = {}
    for name, p in monitored(root).items():
        try:
            s = p.stat()
            os.utime(p, ns=(SENTINEL_NS, s.st_mtime_ns))
            files[name] = signature(p)
        except FileNotFoundError:
            continue
    tmp = root / (STATE + ".tmp")
    tmp.write_text(json.dumps({"files": files}, separators=(",", ":")) + "\n", encoding="utf-8")
    os.replace(tmp, root / STATE)


def record_pending(root: Path, boundary: str, session: int | None = None) -> list:
    found = changes(root)
    if found:
        rec = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "boundary": boundary,
            "files": found,
        }
        if session is not None:
            rec["session"] = session
        with (root / VIOLATIONS).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    return found


@contextmanager
def preserve_access_times(root: Path):
    """Preserve participant access evidence while coordinator tools read a sandbox."""
    before = {}
    if (root / STATE).exists():
        for path in monitored(root).values():
            try:
                before[path] = path.stat()
            except FileNotFoundError:
                pass
    try:
        yield
    finally:
        for path, old in before.items():
            try:
                cur = path.stat()
                same = (cur.st_ino, cur.st_size, cur.st_mtime_ns) == (old.st_ino, old.st_size, old.st_mtime_ns)
                if same and cur.st_atime_ns != old.st_atime_ns:
                    # Keep any access that was already pending before the coordinator read.
                    os.utime(path, ns=(old.st_atime_ns, cur.st_mtime_ns))
            except FileNotFoundError:
                pass


def initialize(root: Path) -> bool:
    """Enable monitoring and verify that this filesystem updates access times."""
    probe = root / ".access-probe"
    probe.write_bytes(b"probe")
    try:
        os.utime(probe, ns=(SENTINEL_NS, probe.stat().st_mtime_ns))
        probe.read_bytes()
        supported = probe.stat().st_atime_ns != SENTINEL_NS
    finally:
        probe.unlink()
    arm(root)
    return supported


def all_violations(root: Path) -> list:
    out = []
    p = root / VIOLATIONS
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                entry = json.loads(line)
                for f in entry.get("files", []):
                    item = dict(f)
                    if "session" in entry:
                        item["session"] = entry["session"]
                    item["boundary"] = entry.get("boundary")
                    out.append(item)
    for f in changes(root):
        item = dict(f)
        item["boundary"] = "post_run_snapshot"
        out.append(item)
    return out
