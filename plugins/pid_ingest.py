"""4-stage P&ID & HMB ingestion pipeline for agent-SoT (stdlib + poppler).

Stages:
  1. identify_pdf      - SHA-256 hash, caption drawing number, vector vs raster detection
  2. load_transcription - load/validate tiled visual transcription JSON with bboxes & uncertainty
  3. ingest_candidate_entity - idempotent candidate-only ingestion with stable internal IDs,
                         preserving any existing governing values untouched
  4. confirm_field     - separation-of-duties candidate confirmation (different reviewer actor)

All machine-read values enter as posture="candidate" and NEVER overwrite governing values.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SOT_PY = REPO_ROOT / "sot.py"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from sot_pkg.claims import merge_candidate_into_field  # noqa: E402

_DRAWING_RE = re.compile(r"C\d{3}/\d{2}/\d{2}/\d{2}/[A-Z0-9]+/\d{4}")
_FIG_RE = re.compile(r"Figure\s+(\d+\.\d+)")
_TAG_IN_TEXT_RE = re.compile(
    r"\b(?:\d{2}-(?:VE|FIL|EX|PU)\d{4,6}|\d{2,3}-[A-Z]{2}-\d{2}-\d{3}-[A-Z0-9]+)\b"
)


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def stable_id(prefix: str, key: str) -> str:
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}.{digest}"


def identify_pdf(pdf_path: str | Path, pdf_page: int = 1) -> dict[str, Any]:
    """Stage 1: Identify drawing number, hash, and detect raster-only sheets via poppler."""
    p = Path(pdf_path)
    file_hash = sha256_file(p)
    txt = subprocess.run(
        ["pdftotext", "-layout", str(p), "-"],
        capture_output=True, text=True, check=False,
    ).stdout
    imgs_out = subprocess.run(
        ["pdfimages", "-list", str(p)],
        capture_output=True, text=True, check=False,
    ).stdout
    img_lines = [ln for ln in imgs_out.splitlines()[2:] if ln.strip()]
    m_dwg = _DRAWING_RE.search(txt)
    m_fig = _FIG_RE.search(txt)
    drawing_tags = _TAG_IN_TEXT_RE.findall(txt)
    is_raster = len(drawing_tags) == 0 and len(img_lines) > 0
    return {
        "file": str(p.name),
        "sha256": file_hash,
        "pdf_page": pdf_page,
        "drawing": m_dwg.group(0) if m_dwg else None,
        "figure": m_fig.group(1) if m_fig else None,
        "image_count": len(img_lines),
        "drawing_tag_count": len(drawing_tags),
        "is_raster": is_raster,
        "status": "needs_transcription" if is_raster else "vector_ready",
        "source_revision": "unknown",
    }


def run_sot(store_root: str | Path, args: list[str], check: bool = True) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(SOT_PY), "--root", str(store_root), *args],
        capture_output=True, text=True, cwd=str(REPO_ROOT),
    )
    out = proc.stdout.strip()
    if check and proc.returncode != 0:
        raise RuntimeError(
            f"sot.py {' '.join(args)} failed (rc={proc.returncode}): {proc.stderr.strip() or out}"
        )
    try:
        parsed = json.loads(out) if out else {}
    except json.JSONDecodeError:
        parsed = {"raw_stdout": out}
    return {"rc": proc.returncode, "out": parsed, "stderr": proc.stderr.strip()}


def make_candidate_field(
    value: Any,
    *,
    author_role: str,
    author_actor: str,
    drawing: str,
    pdf_page: int,
    file_sha256: str,
    bbox: list[int] | None = None,
    confidence: float = 0.9,
    candidate_id: str | None = None,
) -> dict[str, Any]:
    prov = {
        "kind": "sourced",
        "basis": "cited",
        "sources": [{
            "document": "K31",
            "drawing": drawing,
            "page": pdf_page,
            "sha256": file_sha256,
            "source_revision": "unknown",
            **({"bbox": bbox} if bbox else {}),
        }],
    }
    entry: dict[str, Any] = {
        "posture": "candidate",
        "value": value,
        "author": {"role": author_role, "actor": author_actor},
        "provenance": prov,
        "confidence": confidence,
    }
    if candidate_id:
        entry["candidate_id"] = candidate_id
    return entry


def ingest_candidate_entity(
    store_root: str | Path,
    *,
    subject: str,
    kind: str,
    title: str,
    fields: dict[str, Any],
    role: str,
    actor: str,
    drawing: str,
    pdf_page: int,
    file_sha256: str,
    bbox: list[int] | None = None,
    confidence: float = 0.9,
    tags: list[str] | None = None,
    refs: list[str] | None = None,
    tx_prefix: str = "ingest",
) -> dict[str, Any]:
    """Create or merge candidate-only fields onto a subject without ever overwriting governing values."""
    chk = run_sot(
        store_root,
        ["read", subject, "--role", role, "--purpose", "ingest-check", "--json"],
        check=False,
    )
    exists = chk["rc"] == 0

    if not exists:
        cand_data = {
            k: make_candidate_field(
                v,
                author_role=role,
                author_actor=actor,
                drawing=drawing,
                pdf_page=pdf_page,
                file_sha256=file_sha256,
                bbox=bbox,
                confidence=confidence,
                candidate_id=f"cand-{file_sha256[:8]}-{k}",
            )
            for k, v in fields.items()
        }
        fprov = {k: v["provenance"] for k, v in cand_data.items()}
        payload = {
            "kind": kind,
            "title": title,
            "data": cand_data,
            "field_provenance": fprov,
            "tags": tags or ["pid-extracted", "unconfirmed"],
            "refs": refs or [],
        }
        tx_id = f"{tx_prefix}-{file_sha256[:12]}-{subject}-create"
        res = run_sot(store_root, [
            "propose", "--type", "entity.created", "--subject", subject,
            "--role", role, "--actor", actor,
            "--rationale", f"Ingest unconfirmed candidate extraction from {drawing} p.{pdf_page}",
            "--evidence", f"drawing:{drawing}#p{pdf_page}@{file_sha256[:12]}",
            "--tx-id", tx_id,
            "--payload", json.dumps(payload),
        ])
        return {
            "subject": subject,
            "action": "created",
            "idempotent_replay": bool(res["out"].get("idempotent_replay")),
        }

    # Entity exists: check if this exact file_sha256 was already ingested for all fields (idempotent no-op)
    out_obj = chk["out"] if isinstance(chk["out"], dict) else {}
    ent_obj = out_obj.get("result") or out_obj.get("record") or out_obj.get("entity") or out_obj
    existing_data = (ent_obj.get("data") or {}) if isinstance(ent_obj, dict) else {}
    all_present = True
    for k in fields:
        cid = f"cand-{file_sha256[:8]}-{k}"
        cur = existing_data.get(k)
        if isinstance(cur, dict) and cur.get("candidate_id") == cid:
            continue
        if isinstance(cur, dict) and any(
            isinstance(c, dict) and c.get("candidate_id") == cid
            for c in (cur.get("candidates") or [])
        ):
            continue
        all_present = False
        break
    if all_present:
        return {
            "subject": subject,
            "action": "noop",
            "fields": list(fields.keys()),
            "idempotent_replay": True,
        }

    patch_data = {}
    fprov = {}
    for k, v in fields.items():
        cand = make_candidate_field(
            v,
            author_role=role,
            author_actor=actor,
            drawing=drawing,
            pdf_page=pdf_page,
            file_sha256=file_sha256,
            bbox=bbox,
            confidence=confidence,
            candidate_id=f"cand-{file_sha256[:8]}-{k}",
        )
        patch_data[k] = merge_candidate_into_field(existing_data.get(k), cand)
        fprov[k] = cand["provenance"]

    tx_id = f"{tx_prefix}-{file_sha256[:12]}-{subject}-merge"
    res = run_sot(store_root, [
        "propose", "--type", "entity.revised", "--subject", subject,
        "--role", role, "--actor", actor,
        "--rationale", f"Merge candidate extraction from {drawing} p.{pdf_page} without overwriting governing values",
        "--evidence", f"drawing:{drawing}#p{pdf_page}@{file_sha256[:12]}",
        "--tx-id", tx_id,
        "--payload", json.dumps({"data": patch_data, "field_provenance": fprov}),
    ])
    return {
        "subject": subject,
        "action": "merged_candidates",
        "fields": list(fields.keys()),
        "idempotent_replay": bool(res["out"].get("idempotent_replay")),
    }


def confirm_field(
    store_root: str | Path,
    *,
    subject: str,
    field: str,
    role: str,
    actor: str,
    rationale: str,
    candidate_id: str | None = None,
    check: bool = True,
) -> dict[str, Any]:
    """Stage 4: Confirm a candidate claim with a reviewer actor distinct from the transcriber."""
    args = [
        "confirm-candidate", subject, field,
        "--role", role,
        "--actor", actor,
        "--rationale", rationale,
    ]
    if candidate_id:
        args.extend(["--candidate-id", candidate_id])
    return run_sot(store_root, args, check=check)
