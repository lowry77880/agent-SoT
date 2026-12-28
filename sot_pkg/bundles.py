"""Portable verified store bundles (export_bundle / import_bundle).

Split out of sot_pkg/core.py in Cycle 36; re-exported by sot_pkg.core and sot.py.
"""
import hashlib
import io
import json
import os
import tarfile

from . import core as _core

__all__ = [
    "_sha256_bytes",
    "_collect_bundle_files",
    "export_bundle",
    "_safe_bundle_member_name",
    "import_bundle",
]


def _sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def _collect_bundle_files(root_dir, include_snapshot=True, include_calcs=True):
    """Collect deterministic sorted relative paths for a portable verified store bundle."""
    rel_paths = []

    def _add_file(rel):
        rel_norm = rel.replace("\\", "/").lstrip("/")
        full = os.path.join(root_dir, rel_norm)
        if os.path.isfile(full) and rel_norm not in rel_paths:
            rel_paths.append(rel_norm)

    _add_file("manifest.json")
    _add_file("events/events.jsonl")

    arch = os.path.join(root_dir, "events", "archive")
    if os.path.isdir(arch):
        for name in sorted(os.listdir(arch)):
            if name.endswith(".json") or name.endswith(".jsonl"):
                _add_file(f"events/archive/{name}")

    if include_snapshot:
        _add_file("events/.state.snapshot.json")

    schemas_d = os.path.join(root_dir, "schemas")
    if os.path.isdir(schemas_d):
        for name in sorted(os.listdir(schemas_d)):
            if name.endswith(".json"):
                _add_file(f"schemas/{name}")

    man_path = os.path.join(root_dir, "manifest.json")
    man = _core.read_json(man_path) if os.path.isfile(man_path) else {}
    for plug in man.get("plugins") or []:
        if isinstance(plug, str):
            _add_file(plug)

    if include_calcs:
        cdir_rel = man.get("calcs_dir") or "calcs"
        cdir = os.path.join(root_dir, cdir_rel)
        if os.path.isdir(cdir):
            for dirpath, dirnames, filenames in os.walk(cdir):
                dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not d.startswith("."))
                for fn in sorted(filenames):
                    if fn.endswith(".pyc") or fn.startswith("."):
                        continue
                    rel = os.path.relpath(os.path.join(dirpath, fn), root_dir)
                    _add_file(rel)

    return sorted(rel_paths)


def export_bundle(output_path, include_snapshot=True, include_calcs=True, root=None):
    """Export a hash-verified portable .tar.gz store bundle (manifest, events, archives, schemas, plugins, optional snapshot/calcs)."""
    prev_root = _core.ROOT
    target_root = os.path.abspath(root) if root else _core.ROOT
    if target_root != prev_root:
        _core.set_root(target_root)
    try:
        ver = _core.verify_checkpoints()
        if not ver.get("ok"):
            raise _core.SotError(f"cannot export bundle: checkpoint/chain verification failed: {ver.get('errors')}")
        st = _core.cached_state()
        head_evt, head_hash, _, ev_count = _core.state_head(st)
        man = _core.manifest()
        if include_snapshot and not os.path.isfile(_core.snapshot_path(_core.LOG)):
            _core.write_snapshot(st, _core.LOG)
        rel_files = _collect_bundle_files(target_root, include_snapshot=include_snapshot, include_calcs=include_calcs)
        file_entries = []
        file_blobs = {}
        for rel in rel_files:
            full = os.path.join(target_root, rel)
            with open(full, "rb") as f:
                raw = f.read()
            file_blobs[rel] = raw
            file_entries.append({
                "path": rel,
                "sha256": _sha256_bytes(raw),
                "bytes": len(raw),
            })

        bman = {
            "bundle_version": 1,
            "sot_version": man.get("version", "0.20.0"),
            "created_at": _core.now_iso(),
            "store_name": man.get("name", os.path.basename(target_root)),
            "head_event": head_evt,
            "log_head": head_hash,
            "event_count": ev_count,
            "include_snapshot": bool(include_snapshot),
            "include_calcs": bool(include_calcs),
            "files": file_entries,
        }
        bman["bundle_hash"] = _core.sha(bman)
        bman_bytes = (json.dumps(bman, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

        out_abs = os.path.abspath(output_path)
        os.makedirs(os.path.dirname(out_abs) or ".", exist_ok=True)
        tmp = out_abs + f".tmp.{os.getpid()}"
        with tarfile.open(tmp, "w:gz") as tf:
            mi = tarfile.TarInfo(name="bundle_manifest.json")
            mi.size = len(bman_bytes)
            mi.mode = 0o644
            tf.addfile(mi, io.BytesIO(bman_bytes))
            for rel in rel_files:
                blob = file_blobs[rel]
                ti = tarfile.TarInfo(name=rel)
                ti.size = len(blob)
                ti.mode = 0o644
                tf.addfile(ti, io.BytesIO(blob))
        os.replace(tmp, out_abs)
        return {
            "ok": True,
            "path": out_abs,
            "bytes": os.path.getsize(out_abs),
            "file_count": len(file_entries),
            "store_name": bman["store_name"],
            "head_event": head_evt,
            "log_head": head_hash,
            "event_count": ev_count,
            "bundle_hash": bman["bundle_hash"],
        }
    finally:
        if target_root != prev_root:
            _core.set_root(prev_root)


def _safe_bundle_member_name(name):
    if not isinstance(name, str) or not name or name.startswith("/") or name.startswith("\\"):
        raise _core.SotError(f"unsafe bundle member path: {name!r}")
    norm = os.path.normpath(name).replace("\\", "/")
    if norm in (".", "..") or norm.startswith("../") or "/../" in norm:
        raise _core.SotError(f"path traversal in bundle member: {name!r}")
    return norm


def import_bundle(bundle_path, dest_dir=None, overwrite=False, materialize_views=True, verify_only=False):
    """Verify and optionally extract a portable .tar.gz store bundle, validating its hashes and event chain."""
    bpath = os.path.abspath(bundle_path)
    if not os.path.isfile(bpath):
        raise _core.SotError(f"bundle not found: {bpath}")

    blobs = {}
    try:
        with tarfile.open(bpath, "r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    raise _core.SotError(f"unsupported non-file member in bundle: {member.name!r}")
                safe_name = _safe_bundle_member_name(member.name)
                if safe_name in blobs:
                    raise _core.SotError(f"duplicate member in bundle: {safe_name}")
                fobj = tf.extractfile(member)
                if fobj is None:
                    raise _core.SotError(f"unable to read bundle member: {safe_name}")
                blobs[safe_name] = fobj.read()
    except tarfile.TarError as e:
        raise _core.SotError(f"invalid bundle archive: {e}")

    if "bundle_manifest.json" not in blobs:
        raise _core.SotError("bundle missing bundle_manifest.json")
    try:
        bman = json.loads(blobs["bundle_manifest.json"].decode("utf-8"))
    except Exception as e:
        raise _core.SotError(f"invalid bundle_manifest.json: {e}")

    if bman.get("bundle_version") != 1:
        raise _core.SotError(f"unsupported bundle_version: {bman.get('bundle_version')}")
    recorded_hash = bman.get("bundle_hash")
    check_copy = dict(bman)
    check_copy.pop("bundle_hash", None)
    if not recorded_hash or _core.sha(check_copy) != recorded_hash:
        raise _core.SotError("bundle_manifest.json bundle_hash mismatch (tampered or corrupted)")

    expected_files = {}
    for ent in bman.get("files") or []:
        rel = _safe_bundle_member_name(ent.get("path", ""))
        expected_files[rel] = ent

    actual_files = set(blobs.keys()) - {"bundle_manifest.json"}
    if actual_files != set(expected_files.keys()):
        missing = sorted(set(expected_files.keys()) - actual_files)
        extra = sorted(actual_files - set(expected_files.keys()))
        raise _core.SotError(f"bundle file set mismatch: missing={missing}, extra={extra}")

    for rel, ent in expected_files.items():
        raw = blobs[rel]
        if len(raw) != ent.get("bytes") or _sha256_bytes(raw) != ent.get("sha256"):
            raise _core.SotError(f"bundle integrity failure on '{rel}': hash or byte-length mismatch")

    if verify_only:
        return {
            "ok": True,
            "verified_only": True,
            "bundle_path": bpath,
            "store_name": bman.get("store_name"),
            "head_event": bman.get("head_event"),
            "log_head": bman.get("log_head"),
            "event_count": bman.get("event_count"),
            "file_count": len(expected_files),
            "bundle_hash": recorded_hash,
        }

    if not dest_dir:
        raise _core.SotError("--dest is required unless --verify-only is set")
    dest_abs = os.path.abspath(dest_dir)
    if os.path.exists(dest_abs):
        if not os.path.isdir(dest_abs):
            raise _core.SotError(f"destination exists and is not a directory: {dest_abs}")
        if os.listdir(dest_abs) and not overwrite:
            raise _core.SotError(f"destination directory is not empty (pass --overwrite to replace): {dest_abs}")
    os.makedirs(dest_abs, exist_ok=True)

    for rel, raw in sorted(blobs.items()):
        if rel == "bundle_manifest.json":
            continue
        out_p = os.path.join(dest_abs, rel)
        os.makedirs(os.path.dirname(out_p), exist_ok=True)
        with open(out_p, "wb") as f:
            f.write(raw)

    prev_root = _core.ROOT
    _core.set_root(dest_abs)
    try:
        from .schema_check import validate
        from .views import materialize
        ver = _core.verify_checkpoints()
        if not ver.get("ok"):
            raise _core.SotError(f"imported store failed checkpoint verification: {ver.get('errors')}")
        st = _core.replay(_core.load_events())
        head_evt, head_hash, _, ev_count = _core.state_head(st)
        if head_evt != bman.get("head_event") or head_hash != bman.get("log_head"):
            raise _core.SotError(
                f"imported store head mismatch: expected {bman.get('head_event')}/{bman.get('log_head')}, "
                f"got {head_evt}/{head_hash}"
            )
        errs, _ = validate(st)
        if errs:
            raise _core.SotError(f"imported store failed validation ({len(errs)} error(s)): {errs[:3]}")
        if materialize_views:
            materialize(st)
    finally:
        _core.set_root(prev_root)

    return {
        "ok": True,
        "verified_only": False,
        "bundle_path": bpath,
        "dest": dest_abs,
        "store_name": bman.get("store_name"),
        "head_event": head_evt,
        "log_head": head_hash,
        "event_count": ev_count,
        "file_count": len(expected_files),
        "bundle_hash": recorded_hash,
        "materialized": bool(materialize_views),
    }
