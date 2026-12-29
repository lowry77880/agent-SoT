"""HMAC-SHA256 checkpoint signing and external anchor export/verification (stdlib only).

Keys are always held outside the store (via --signing-key-file, SOT_SIGNING_KEY_FILE, or
SOT_SIGNING_KEY) and are never written into events or manifest files. Only a 16-hex-char
key fingerprint (key_id) and the HMAC-SHA256 signature are recorded.
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import sys

from . import core as _core

__all__ = [
    "SIGNING_KEY_ENV",
    "SIGNING_KEY_FILE_ENV",
    "SIG_ALG",
    "ANCHOR_FORMAT",
    "resolve_signing_key",
    "key_fingerprint",
    "sign_checkpoint_payload",
    "verify_checkpoint_signature",
    "export_anchor",
    "load_anchor",
    "verify_anchor_against_events",
    "cmd_anchor",
    "cmd_verify",
]

SIGNING_KEY_ENV = "SOT_SIGNING_KEY"
SIGNING_KEY_FILE_ENV = "SOT_SIGNING_KEY_FILE"
SIG_ALG = "hmac-sha256"
ANCHOR_FORMAT = "sot.anchor.v1"


def _canonical_bytes(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _hmac_hex(key_bytes, obj):
    return hmac.new(key_bytes, _canonical_bytes(obj), hashlib.sha256).hexdigest()


def resolve_signing_key(signing_key=None, signing_key_file=None):
    """Resolve HMAC signing key bytes from explicit argument, key file, or environment.

    Precedence:
      1. signing_key (bytes or str, for programmatic/test callers)
      2. signing_key_file path (flag)
      3. SOT_SIGNING_KEY_FILE env var
      4. SOT_SIGNING_KEY env var
    Returns bytes or None if no signing key is configured.
    """
    if signing_key is not None:
        raw = signing_key if isinstance(signing_key, (bytes, bytearray)) else str(signing_key).encode("utf-8")
        if not raw:
            raise _core.SotError("signing key must not be empty")
        return bytes(raw)
    kfile = signing_key_file or os.environ.get(SIGNING_KEY_FILE_ENV)
    if kfile:
        if not os.path.isfile(kfile):
            raise _core.SotError(f"signing key file not found: {kfile}")
        with open(kfile, "rb") as f:
            raw = f.read().rstrip(b"\r\n")
        if not raw:
            raise _core.SotError(f"signing key file is empty: {kfile}")
        return raw
    env_val = os.environ.get(SIGNING_KEY_ENV)
    if env_val:
        raw = env_val.encode("utf-8")
        if not raw:
            raise _core.SotError(f"{SIGNING_KEY_ENV} must not be empty")
        return raw
    return None


def key_fingerprint(key_bytes):
    """Return a non-secret 16-hex-char key identifier derived from key_bytes."""
    return hashlib.sha256(b"sot-key-id-v1:" + key_bytes).hexdigest()[:16]


def _checkpoint_signing_body(payload, key_id):
    return {
        "kind": "sot.checkpoint.v1",
        "sealed_through_event": payload.get("sealed_through_event"),
        "sealed_through_seq": payload.get("sealed_through_seq"),
        "sealed_through_hash": payload.get("sealed_through_hash"),
        "state_hash": payload.get("state_hash"),
        "event_count": payload.get("event_count"),
        "archive_segment": payload.get("archive_segment"),
        "key_id": key_id,
    }


def sign_checkpoint_payload(payload, key_bytes):
    """Return a copy of checkpoint.sealed payload signed with HMAC-SHA256."""
    kid = key_fingerprint(key_bytes)
    out = dict(payload)
    out["sig_alg"] = SIG_ALG
    out["key_id"] = kid
    out["signature"] = _hmac_hex(key_bytes, _checkpoint_signing_body(out, kid))
    return out


def verify_checkpoint_signature(payload, key_bytes=None):
    """Verify a checkpoint.sealed payload's HMAC signature.

    Returns (status, message) where status is one of:
      'verified', 'unsigned', 'unverified', 'invalid'.
    """
    sig = payload.get("signature")
    if not sig:
        return "unsigned", "checkpoint is unsigned (no HMAC signature)"
    alg = payload.get("sig_alg")
    kid = payload.get("key_id")
    if alg != SIG_ALG:
        return "invalid", f"unsupported checkpoint sig_alg {alg!r} (expected {SIG_ALG!r})"
    if not kid:
        return "invalid", "signed checkpoint missing key_id"
    if key_bytes is None:
        return "unverified", f"checkpoint is signed (key_id={kid}) but no signing key was provided"
    actual_kid = key_fingerprint(key_bytes)
    if not hmac.compare_digest(str(kid), actual_kid):
        return "invalid", f"checkpoint key_id mismatch (checkpoint={kid}, provided key={actual_kid})"
    expected = _hmac_hex(key_bytes, _checkpoint_signing_body(payload, kid))
    if not hmac.compare_digest(str(sig), expected):
        return "invalid", f"checkpoint HMAC signature invalid (key_id={kid})"
    return "verified", f"HMAC-SHA256 verified (key_id={kid})"


def _anchor_signing_body(doc):
    return {
        "format": doc.get("format"),
        "store_name": doc.get("store_name"),
        "head_event_id": doc.get("head_event_id"),
        "head_seq": doc.get("head_seq"),
        "head_hash": doc.get("head_hash"),
        "event_count": doc.get("event_count"),
        "state_hash": doc.get("state_hash"),
        "timestamp": doc.get("timestamp"),
        "key_id": doc.get("key_id"),
    }


def export_anchor(log_path=None, signing_key=None, signing_key_file=None, out_path=None):
    """Export a compact external anchor record pinning the current store head.

    When a signing key is available (via argument, key file, or env), signs the anchor
    with HMAC-SHA256 and records only key_id + signature.
    """
    lp = log_path or _core.LOG
    all_events = _core.load_events(lp, include_archive=True)
    if not all_events:
        raise _core.SotError("cannot export anchor on empty event log")
    st = _core.replay(all_events)
    if st["errors"]:
        raise _core.SotError(f"cannot export anchor with replay errors: {st['errors'][0]}")
    last_ev = all_events[-1]
    state_hash = _core.compute_state_hash(st)
    mdoc = _core.manifest()
    doc = {
        "format": ANCHOR_FORMAT,
        "store_name": mdoc.get("name"),
        "head_event_id": last_ev["event_id"],
        "head_seq": last_ev["seq"],
        "head_hash": last_ev["hash"],
        "event_count": len(all_events),
        "state_hash": state_hash,
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "signed": False,
    }
    key_bytes = resolve_signing_key(signing_key=signing_key, signing_key_file=signing_key_file)
    if key_bytes is not None:
        kid = key_fingerprint(key_bytes)
        doc["signed"] = True
        doc["sig_alg"] = SIG_ALG
        doc["key_id"] = kid
        doc["signature"] = _hmac_hex(key_bytes, _anchor_signing_body(doc))
    if out_path:
        abs_out = os.path.abspath(out_path)
        parent = os.path.dirname(abs_out)
        if parent:
            os.makedirs(parent, exist_ok=True)
        tmp = abs_out + f".tmp.{os.getpid()}"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2, ensure_ascii=False)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, abs_out)
    return doc


def load_anchor(path):
    """Read and minimally validate an external anchor JSON file."""
    if not os.path.isfile(path):
        raise _core.SotError(f"anchor file not found: {path}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, json.JSONDecodeError) as ex:
        raise _core.SotError(f"invalid anchor JSON in {path}: {ex}") from ex
    if not isinstance(doc, dict):
        raise _core.SotError(f"invalid anchor file {path}: expected JSON object")
    for req in ("head_event_id", "head_seq", "head_hash"):
        if req not in doc:
            raise _core.SotError(f"invalid anchor file {path}: missing required field '{req}'")
    return doc


def verify_anchor_against_events(anchor_doc, events, state_hash_at_seq=None,
                                 signing_key=None, signing_key_file=None):
    """Verify an external anchor record against a replayed event list.

    Returns (errors, warnings, summary).
    """
    errors = []
    warnings = []
    key_bytes = resolve_signing_key(signing_key=signing_key, signing_key_file=signing_key_file)
    sig_status = "unsigned"
    if anchor_doc.get("signature"):
        alg = anchor_doc.get("sig_alg")
        kid = anchor_doc.get("key_id")
        if alg != SIG_ALG:
            sig_status = "invalid"
            errors.append(f"anchor signature invalid: unsupported sig_alg {alg!r}")
        elif not kid:
            sig_status = "invalid"
            errors.append("anchor signature invalid: missing key_id")
        elif key_bytes is None:
            sig_status = "unverified"
            warnings.append(
                f"anchor is signed (key_id={kid}) but no signing key was provided; verifying chain match only"
            )
        else:
            actual_kid = key_fingerprint(key_bytes)
            if not hmac.compare_digest(str(kid), actual_kid):
                sig_status = "invalid"
                errors.append(
                    f"anchor signature verification failed: key_id mismatch (anchor={kid}, provided key={actual_kid})"
                )
            else:
                expected = _hmac_hex(key_bytes, _anchor_signing_body(anchor_doc))
                if not hmac.compare_digest(str(anchor_doc["signature"]), expected):
                    sig_status = "invalid"
                    errors.append(f"anchor signature verification failed: HMAC mismatch (key_id={kid})")
                else:
                    sig_status = "verified"
    else:
        warnings.append("anchor is unsigned (no HMAC signature)")

    target_seq = anchor_doc.get("head_seq")
    target_eid = anchor_doc.get("head_event_id")
    target_hash = anchor_doc.get("head_hash")
    chain_matched = False
    if not isinstance(target_seq, int) or target_seq < 1:
        errors.append(f"anchor invalid: head_seq must be a positive integer, got {target_seq!r}")
    elif len(events) < target_seq:
        errors.append(
            f"anchor mismatch: store truncated (anchor expects at least seq {target_seq} / {target_eid}, "
            f"store has {len(events)} events)"
        )
    else:
        ev = events[target_seq - 1]
        if ev.get("event_id") != target_eid or ev.get("hash") != target_hash:
            errors.append(
                f"anchor mismatch: history rewritten or forked at seq {target_seq} "
                f"(anchor={target_eid}@{str(target_hash)[:12]}, store={ev.get('event_id')}@{str(ev.get('hash'))[:12]})"
            )
        else:
            expected_sh = anchor_doc.get("state_hash")
            if expected_sh and state_hash_at_seq is not None:
                actual_sh = state_hash_at_seq.get(target_seq)
                if actual_sh != expected_sh:
                    errors.append(
                        f"anchor mismatch: state_hash diverged at seq {target_seq} "
                        f"(anchor={str(expected_sh)[:12]}, store={str(actual_sh)[:12]})"
                    )
                else:
                    chain_matched = True
            else:
                chain_matched = True

    summary = {
        "head_event_id": target_eid,
        "head_seq": target_seq,
        "head_hash": target_hash,
        "signature_status": sig_status,
        "key_id": anchor_doc.get("key_id"),
        "chain_matched": chain_matched,
        "ok": len(errors) == 0,
    }
    return errors, warnings, summary


def cmd_anchor(a):
    sub = getattr(a, "anchor_cmd", None)
    if sub != "export":
        raise _core.SotError("anchor expects subcommand: export")
    out_path = getattr(a, "out", None)
    if out_path:
        try:
            rel = os.path.relpath(os.path.abspath(out_path), os.path.abspath(_core.ROOT))
            if not rel.startswith("..") and not os.path.isabs(rel):
                print(
                    "WARN  anchor output path is inside the store directory; store anchors outside the store "
                    "(e.g. a separate repo, git tag, release asset, or separate host)",
                    file=sys.stderr,
                )
        except ValueError:
            pass
    doc = export_anchor(
        signing_key_file=getattr(a, "signing_key_file", None),
        out_path=out_path,
    )
    if out_path and not getattr(a, "json", False):
        sig_note = f", signed key_id={doc['key_id']}" if doc.get("signed") else ", unsigned"
        print(
            f"anchor exported to {out_path}: {doc['head_event_id']} "
            f"(seq={doc['head_seq']}, hash={_core.short(doc['head_hash'])}{sig_note})"
        )
    else:
        print(json.dumps(doc, indent=2, ensure_ascii=False))
    return 0


def cmd_verify(a):
    from .snapshots import verify_checkpoints

    res = verify_checkpoints(
        signing_key_file=getattr(a, "signing_key_file", None),
        anchor_path=getattr(a, "anchor", None),
    )
    if getattr(a, "json", False):
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        status = "OK" if res["ok"] else "FAILED"
        anc = ""
        if res.get("anchor"):
            anc = f", anchor={'OK' if res['anchor']['ok'] else 'FAILED'}"
        print(
            f"verify {status}: {res['total_events']} events across "
            f"{len(res['archive_segments'])} archive segment(s), "
            f"{len(res['checkpoints_verified'])} checkpoint(s) verified{anc}, "
            f"{len(res['errors'])} errors, {len(res['warnings'])} warnings"
        )
        for w in res["warnings"]:
            print(f"  WARN: {w}", file=sys.stderr)
        for err in res["errors"]:
            print(f"  ERROR: {err}", file=sys.stderr)
    return 0 if res["ok"] else 1
