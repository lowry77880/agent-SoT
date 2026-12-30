"""Content-addressed binary artifact references & verification (S5, v2.0-alpha.4).

Every artifact reference uses the canonical shape:
    {"$artifact": {"sha256": "<64-hex>", "uri": "...", "mime": "...", "bytes": <int>, "role"?: "..."}}

It flows through FieldClaim as value_type="artifact_ref", inheriting lifecycle stages,
candidate posture, single-point ACL, and canonical basis provenance with zero reader changes.
"""
import hashlib
import mimetypes
import os
import re
import shutil

from . import core
from .core import SotError

__all__ = [
    "ArtifactError",
    "is_artifact_ref",
    "artifact_meta",
    "make_artifact_ref",
    "validate_artifact_ref_shape",
    "hash_file",
    "guess_mime",
    "resolve_artifact_path",
    "ingest_artifact_blob",
    "collect_store_artifacts",
    "verify_store_artifacts",
    "artifact_change_suspect_items",
]

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_REMOTE_URI_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://")


class ArtifactError(SotError):
    """Raised on malformed artifact references or blob ingestion errors."""


def is_artifact_ref(val):
    """Return True iff val is a canonical {"$artifact": {...}} reference."""
    return isinstance(val, dict) and isinstance(val.get("$artifact"), dict) and "stages" not in val


def artifact_meta(val):
    """Return the inner $artifact metadata dict, or None."""
    if is_artifact_ref(val):
        return val["$artifact"]
    return None


def make_artifact_ref(sha256, uri, mime, size_bytes, role=None):
    """Construct a canonical content-addressed artifact reference."""
    inner = {
        "sha256": str(sha256).lower(),
        "uri": str(uri),
        "mime": str(mime),
        "bytes": int(size_bytes),
    }
    if role:
        inner["role"] = str(role)
    errs = validate_artifact_ref_shape({"$artifact": inner})
    if errs:
        raise ArtifactError("; ".join(errs))
    return {"$artifact": inner}


def validate_artifact_ref_shape(val, path=""):
    """Validate an artifact_ref dict shape; returns a list of error strings."""
    pfx = f"{path}: " if path else ""
    if not is_artifact_ref(val):
        return [f"{pfx}expected {{'$artifact': {{sha256, uri, mime, bytes}}}}"]
    meta = val["$artifact"]
    errs = []
    sha = meta.get("sha256")
    if not isinstance(sha, str) or not _SHA256_RE.match(sha):
        errs.append(f"{pfx}$artifact.sha256 must be a 64-character lowercase hex SHA-256 digest")
    uri = meta.get("uri")
    if not isinstance(uri, str) or not uri.strip():
        errs.append(f"{pfx}$artifact.uri must be a non-empty string")
    mime = meta.get("mime")
    if not isinstance(mime, str) or not mime.strip():
        errs.append(f"{pfx}$artifact.mime must be a non-empty string")
    nbytes = meta.get("bytes")
    if isinstance(nbytes, bool) or not isinstance(nbytes, int) or nbytes < 0:
        errs.append(f"{pfx}$artifact.bytes must be a non-negative integer")
    if "role" in meta and meta["role"] is not None:
        if not isinstance(meta["role"], str) or not meta["role"].strip():
            errs.append(f"{pfx}$artifact.role must be a non-empty string when provided")
    return errs


def hash_file(filepath):
    """Stream-hash a file with SHA-256 and return (hex_digest, byte_size)."""
    if not os.path.isfile(filepath):
        raise ArtifactError(f"artifact file not found: {filepath}")
    h = hashlib.sha256()
    total = 0
    with open(filepath, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def guess_mime(filepath):
    """Infer MIME type from filename, falling back to application/octet-stream."""
    mt, _ = mimetypes.guess_type(filepath)
    return mt or "application/octet-stream"


def _is_remote_uri(uri):
    if not isinstance(uri, str):
        return False
    if uri.startswith("file://"):
        return False
    return bool(_REMOTE_URI_RE.match(uri))


def resolve_artifact_path(uri, root=None):
    """Resolve a local artifact URI to a filesystem path, or None for remote URIs."""
    if not isinstance(uri, str) or not uri.strip():
        return None
    if uri.startswith("file://"):
        return uri[7:]
    if _is_remote_uri(uri):
        return None
    if os.path.isabs(uri):
        return uri
    base = root if root is not None else core.ROOT
    return os.path.join(base, uri)


def _find_cached_blob(sha256, root=None):
    base = root if root is not None else core.ROOT
    adir = os.path.join(base, "artifacts")
    if not os.path.isdir(adir):
        return None
    for name in sorted(os.listdir(adir)):
        if name == sha256 or name.startswith(sha256 + "."):
            p = os.path.join(adir, name)
            if os.path.isfile(p):
                return p
    return None


def ingest_artifact_blob(src_path, root=None, mime=None, uri=None, no_copy=False, artifact_role=None):
    """Hash src_path and optionally copy it into <root>/artifacts/<sha256><ext>.

    Returns (artifact_ref_dict, blob_path_or_None).
    """
    base = root if root is not None else core.ROOT
    digest, nbytes = hash_file(src_path)
    resolved_mime = mime or guess_mime(src_path)
    blob_path = None
    if uri:
        resolved_uri = uri
    elif no_copy:
        abs_src = os.path.abspath(src_path)
        abs_base = os.path.abspath(base)
        try:
            rel = os.path.relpath(abs_src, abs_base)
            resolved_uri = rel if not rel.startswith("..") else f"file://{abs_src}"
        except ValueError:
            resolved_uri = f"file://{abs_src}"
    else:
        _, ext = os.path.splitext(src_path)
        ext = ext.lower() if ext and len(ext) <= 16 and re.match(r"^\.[a-z0-9_+-]+$", ext.lower()) else ""
        adir = os.path.join(base, "artifacts")
        os.makedirs(adir, exist_ok=True)
        fname = f"{digest}{ext}"
        dest = os.path.join(adir, fname)
        if os.path.isfile(dest):
            existing_sha, _ = hash_file(dest)
            if existing_sha != digest:
                shutil.copy2(src_path, dest)
        else:
            shutil.copy2(src_path, dest)
        blob_path = dest
        resolved_uri = f"artifacts/{fname}"
    ref = make_artifact_ref(digest, resolved_uri, resolved_mime, nbytes, role=artifact_role)
    return ref, blob_path


def collect_store_artifacts(st, include_candidates=True):
    """Collect all artifact_ref FieldClaims across every entity in st."""
    from .claims import entity_claims
    items = []
    for eid in sorted((st.get("entities") or {}).keys()):
        ent = st["entities"][eid]
        for cl in entity_claims(ent, include_candidates=include_candidates):
            if cl.value_type == "artifact_ref":
                items.append({
                    "subject": eid,
                    "field": cl.attribute,
                    "coord": dict(cl.coord),
                    "posture": cl.posture,
                    "candidate_id": cl.candidate_id,
                    "artifact": dict(cl.value.get("$artifact") or {}),
                })
    return items


def verify_store_artifacts(st, root=None, verify_blobs=False):
    """Validate artifact_ref shapes and optionally verify on-disk blob integrity.

    When verify_blobs=False (offline metadata replay), missing local blobs emit a
    non-blocking [info:artifact-unverified] notice so log hash-chain replay still works
    offline. When verify_blobs=True, missing, tampered, or swapped blobs are errors.
    """
    errors, warnings, report = [], [], []
    items = collect_store_artifacts(st, include_candidates=True)
    if not items:
        return errors, warnings, report

    # Index expected sha256 -> owner labels to detect silent file swaps
    sha_owners = {}
    for it in items:
        meta = it["artifact"]
        sh = meta.get("sha256")
        if isinstance(sh, str) and _SHA256_RE.match(sh):
            sha_owners.setdefault(sh, []).append(f"{it['subject']}.{it['field']}")

    for it in items:
        subj, fld = it["subject"], it["field"]
        stage = (it.get("coord") or {}).get("stage")
        loc = f"{subj}.{fld}@{stage}" if stage else f"{subj}.{fld}"
        if it["posture"] == "candidate":
            loc = f"{loc}[candidate:{it.get('candidate_id') or '1'}]"
        raw_ref = {"$artifact": it["artifact"]}
        shape_errs = validate_artifact_ref_shape(raw_ref, path=loc)
        if shape_errs:
            errors.extend(shape_errs)
            report.append({**it, "status": "invalid_shape", "errors": shape_errs})
            continue
        meta = it["artifact"]
        exp_sha, exp_bytes, uri = meta["sha256"], meta["bytes"], meta["uri"]
        local_path = resolve_artifact_path(uri, root=root)
        if local_path is None:
            cached = _find_cached_blob(exp_sha, root=root)
            if not verify_blobs:
                report.append({**it, "status": "unverified_remote"})
                continue
            if cached is None:
                warnings.append(f"artifact_unverified: {loc} ({uri}): remote URI cannot be verified locally")
                report.append({**it, "status": "unverified_remote"})
                continue
            local_path = cached

        if not verify_blobs:
            if not os.path.isfile(local_path):
                warnings.append(
                    f"[info:artifact-unverified] artifact_unverified: {loc} ({uri}): "
                    f"local blob not present offline (run validate --verify-artifacts)"
                )
                report.append({**it, "status": "unverified_offline", "path": local_path})
            else:
                report.append({**it, "status": "present_unverified", "path": local_path})
            continue

        if not os.path.isfile(local_path):
            errors.append(
                f"artifact_missing: {loc} ({uri}) expected sha256={exp_sha} ({exp_bytes} B)"
            )
            report.append({**it, "status": "missing", "path": local_path})
            continue

        act_sha, act_bytes = hash_file(local_path)
        if act_sha != exp_sha:
            other_owners = [o for o in sha_owners.get(act_sha, []) if o != f"{subj}.{fld}"]
            swap_tag = f" [artifact_swapped: matches {', '.join(other_owners)}]" if other_owners else ""
            errors.append(
                f"artifact_hash_mismatch: {loc} ({uri}) expected sha256={exp_sha} "
                f"actual sha256={act_sha} (expected {exp_bytes} B, actual {act_bytes} B){swap_tag}"
            )
            report.append({
                **it,
                "status": "swapped" if other_owners else "hash_mismatch",
                "path": local_path,
                "actual_sha256": act_sha,
                "actual_bytes": act_bytes,
                **({"swapped_with": other_owners} if other_owners else {}),
            })
        elif act_bytes != exp_bytes:
            errors.append(
                f"artifact_size_mismatch: {loc} ({uri}) expected {exp_bytes} B, actual {act_bytes} B"
            )
            report.append({
                **it, "status": "size_mismatch", "path": local_path,
                "actual_sha256": act_sha, "actual_bytes": act_bytes,
            })
        else:
            report.append({**it, "status": "verified", "path": local_path})

    return errors, warnings, report


def _extract_governing_artifact_shas(data):
    """Return {field_name: sha256} for all governing artifact_ref fields in an entity data dict."""
    from .claims import resolve_claim
    out = {}
    if not isinstance(data, dict):
        return out
    fake_ent = {"id": "_", "data": data, "field_provenance": {}}
    for k in data:
        cl = resolve_claim(fake_ent, k, include_candidates=False)
        if cl is not None and cl.value_type == "artifact_ref":
            sh = (cl.value.get("$artifact") or {}).get("sha256")
            if isinstance(sh, str):
                out[k] = sh
    return out


def _entity_references_subject(ent, target_id):
    if target_id in (ent.get("refs") or []):
        return True
    fp = ent.get("field_provenance") or {}
    if isinstance(fp, dict):
        for entry in fp.values():
            if not isinstance(entry, dict):
                continue
            for src in (entry.get("sources") or []):
                if src == target_id or (isinstance(src, str) and src.startswith(target_id + ".")):
                    return True
    data = ent.get("data") or {}
    if isinstance(data, dict):
        for key in ("depends_on", "artifact_refs", "source_artifacts"):
            vals = data.get(key)
            if isinstance(vals, list) and target_id in vals:
                return True
            if isinstance(vals, str) and vals == target_id:
                return True
    return False


def artifact_change_suspect_items(st):
    """Flag entities dependent on an artifact_ref whose sha256 actually changed.

    Identical content (same sha256) never invalidates or flags dependents.
    """
    events = st.get("events") or []
    ents = st.get("entities") or {}
    if not events or not ents:
        return []

    # Track governing artifact sha256 per (subject, field) across replay
    current_shas = {}
    changes = []  # (seq, event_id, src_subject, field, old_sha, new_sha)
    last_touch_seq = {}  # subject -> latest seq revising or confirming suspect
    for ev in events:
        seq = ev.get("seq", 0)
        etype = ev.get("type")
        subj = ev.get("subject")
        payload = ev.get("payload") or {}
        if etype in ("entity.created", "requirement.defined", "decision.recorded", "project.defined"):
            data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
            for fld, sh in _extract_governing_artifact_shas(data).items():
                current_shas[(subj, fld)] = sh
            last_touch_seq[subj] = seq
        elif etype == "entity.revised":
            data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
            new_shas = _extract_governing_artifact_shas(data)
            for fld, new_sh in new_shas.items():
                old_sh = current_shas.get((subj, fld))
                if old_sh is not None and old_sh != new_sh:
                    changes.append((seq, ev.get("event_id"), subj, fld, old_sh, new_sh))
                current_shas[(subj, fld)] = new_sh
            last_touch_seq[subj] = seq
        elif etype == "suspect.confirmed":
            last_touch_seq[subj] = seq

    if not changes:
        return []

    # Keep only the latest sha change per (src_subject, field)
    latest_changes = {}
    for item in changes:
        latest_changes[(item[2], item[3])] = item

    suspects = []
    for (src_id, fld), (chg_seq, ev_id, _, _, old_sha, new_sha) in sorted(latest_changes.items()):
        for dep_id in sorted(ents.keys()):
            if dep_id == src_id:
                continue
            if not _entity_references_subject(ents[dep_id], src_id):
                continue
            if last_touch_seq.get(dep_id, 0) >= chg_seq:
                continue
            suspects.append({
                "kind": "artifact_changed",
                "subject": dep_id,
                "source": src_id,
                "field": fld,
                "event_id": ev_id,
                "old_sha256": old_sha,
                "new_sha256": new_sha,
                "reason": (
                    f"{dep_id} references {src_id}.{fld} whose artifact sha256 changed "
                    f"({old_sha[:12]} -> {new_sha[:12]}) in {ev_id}"
                ),
            })
    return suspects
