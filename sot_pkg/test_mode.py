"""Store-level Test Mode & External Release Path (FR-22, INV-26). Stdlib-only."""
import hashlib
import json
import os

from .core import SotError, sha

TEST_MODE_EVENT_TYPES = (
    "store.test_mode_declared",
    "view.exported_external",
)

TEST_MODE_BANNER = "=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ==="


def is_test_mode(st):
    """Return True iff the store has an irreversible store.test_mode_declared event."""
    if not isinstance(st, dict):
        return False
    return bool(st.get("test_mode"))


def is_human_actor(ev):
    """Canonical human-vs-agent principal check."""
    pt = str(ev.get("principal_type") or "").strip().lower()
    if pt == "human":
        return True
    if pt in ("agent", "service", "bot"):
        return False
    actor = str(ev.get("actor") or "").strip().lower()
    return not (actor.endswith(".agent") or "agent" in actor.split(".") or actor.startswith("bot:"))


def human_or_test_mode_allowed(st, ev):
    """Return True if ev is from a human principal OR the store is irreversibly in test mode."""
    return is_human_actor(ev) or is_test_mode(st)


def stamp_test_mode_on_event(st, ev):
    """Record test_mode: true (and explicit principal_type for agents) on events committed in test mode."""
    if not is_test_mode(st):
        return
    ev["test_mode"] = True
    if not ev.get("principal_type"):
        ev["principal_type"] = "human" if is_human_actor(ev) else "agent"


def count_signoffs(st):
    """Count agent vs human sign-off events (reviews, approvals, acceptances, qualifications, verifications, baselines)."""
    signoff_types = {
        "approval.recorded", "review.checked", "review.approved", "review.issued",
        "fact.accepted", "vv.recorded", "baseline.signed", "requirement.agreed",
        "calculator.qualified", "case.activated", "case.retired", "case.not_applicable_declared",
    }
    agent_n = 0
    human_n = 0
    for ev in st.get("events") or []:
        if not isinstance(ev, dict) or ev.get("type") not in signoff_types:
            continue
        if is_human_actor(ev):
            human_n += 1
        else:
            agent_n += 1
    return {"agent": agent_n, "human": human_n}


def validate_test_mode_events(base_st, sealed_list):
    """Fail-closed commit-gate validator for store.test_mode_declared and view.exported_external (INV-26)."""
    tm = is_test_mode(base_st)
    for ev in sealed_list:
        t = ev.get("type")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        role = str(ev.get("role") or "")
        if t == "store.test_mode_declared":
            if p.get("enabled") is False:
                raise SotError("[INV-26.test_mode_irreversible] store test mode is irreversible and cannot be turned off")
            if tm:
                raise SotError("[INV-26.test_mode_irreversible] store is already in irreversible test mode")
            if p.get("mode") != "init":
                # Must be human admin with token_bound assurance
                if not is_human_actor(ev) or role != "admin" or ev.get("actor_assurance") != "token_bound":
                    raise SotError(
                        "[INV-26.test_mode_requires_human_admin] [FR-22.human_principal_required] "
                        f"store.test_mode_declared requires a token-bound human admin principal (got role={role!r}, assurance={ev.get('actor_assurance')!r})"
                    )
            tm = True
        elif t == "policy.updated":
            pol_obj = p.get("policy") if isinstance(p.get("policy"), dict) else {}
            if "test_mode" in p or "test_mode" in pol_obj:
                raise SotError(
                    "[INV-26.test_mode_irreversible] test_mode can only be declared via store.test_mode_declared "
                    "and cannot be modified or disabled via policy.updated"
                )
        elif t == "view.exported_external":
            # Only a human principal with token can release a document outside—even in test mode!
            if not is_human_actor(ev) or ev.get("actor_assurance") != "token_bound":
                raise SotError(
                    "[FR-22.human_principal_required] [INV-26.external_export_requires_human] "
                    f"view.exported_external requires a token-bound human principal (got role={role!r}, assurance={ev.get('actor_assurance')!r})"
                )
        # Note: test_mode and test_only stamps are attached prior to sealing in commit_gate.py


def apply_test_mode_event(st, ev):
    """Deterministic replay fold for INV-26 test mode and external export records."""
    t = ev.get("type")
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t == "store.test_mode_declared":
        st["test_mode"] = True
        st["test_mode_event_id"] = ev.get("event_id")
        st["test_mode_declared_by"] = ev.get("actor")
        return True
    if t == "view.exported_external":
        st.setdefault("external_exports", []).append({
            "event_id": ev.get("event_id"),
            "view_id": ev.get("subject"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "test_mode": bool(p.get("test_mode")),
            "view_stamp_hash": p.get("view_stamp_hash"),
            "output_sha256": p.get("output_sha256"),
            "output_path": p.get("output_path"),
            "signoffs": dict(p.get("signoffs") or {}),
        })
        return True
    if t == "baseline.created" and is_test_mode(st):
        bl = (st.get("baselines") or {}).get(ev.get("subject"))
        if isinstance(bl, dict):
            bl["test_mode"] = True
            if bl.get("freeze_kind") in ("handover_freeze", "contract_freeze"):
                bl["test_only"] = True
    return False


def build_external_export(st, view_id, body_text, output_path=None, write_files=False):
    """Strip any TEST MODE banner from document body and build the audit manifest + stamp.

    Does NOT write files unless write_files=True (call write_external_export_atomic ONLY after gate commit!).
    """
    clean_lines = [ln for ln in body_text.splitlines() if TEST_MODE_BANNER not in ln]
    clean_body = "\n".join(clean_lines) + ("\n" if body_text.endswith("\n") else "")
    out_bytes = clean_body.encode("utf-8")
    out_sha = hashlib.sha256(out_bytes).hexdigest()
    view_stamp_hash = sha({
        "view_id": view_id,
        "head_event_id": st.get("head_event_id"),
        "head_hash": st.get("head_hash"),
        "test_mode": is_test_mode(st),
    })
    signoffs = count_signoffs(st)
    manifest = {
        "view_id": view_id,
        "external_release": True,
        "test_mode": is_test_mode(st),
        "view_stamp_hash": view_stamp_hash,
        "output_sha256": out_sha,
        "output_path": output_path,
        "signoffs": signoffs,
        "head_event_id": st.get("head_event_id"),
        "head_hash": st.get("head_hash"),
    }
    if write_files and output_path:
        write_external_export_atomic(clean_body, manifest, output_path)
    return clean_body, manifest


def write_external_export_atomic(clean_body, manifest, output_path):
    """Write unwatermarked export body and manifest via temp files + atomic os.replace, cleaning up on error."""
    if not output_path:
        return
    import tempfile
    abs_out = os.path.abspath(output_path)
    parent = os.path.dirname(abs_out)
    os.makedirs(parent, exist_ok=True)
    tmp_body = None
    tmp_man = None
    try:
        with tempfile.NamedTemporaryFile(dir=parent, prefix=".sot-exp-", suffix=".tmp", delete=False) as fb:
            tmp_body = fb.name
            fb.write(clean_body.encode("utf-8"))
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=parent, prefix=".sot-man-", suffix=".tmp", delete=False) as fm:
            tmp_man = fm.name
            json.dump(manifest, fm, indent=2, ensure_ascii=False)
        os.replace(tmp_body, abs_out)
        tmp_body = None
        os.replace(tmp_man, abs_out + ".manifest.json")
        tmp_man = None
    finally:
        for p in (tmp_body, tmp_man):
            if p and os.path.exists(p):
                try:
                    os.unlink(p)
                except OSError:
                    pass
