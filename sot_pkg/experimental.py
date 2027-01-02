"""Experimental feature opt-in gating (v3.4.0). Stdlib-only."""
from .core import SotError

KNOWN_EXPERIMENTAL_FEATURES = frozenset({"multicase"})

MULTICASE_WRITE_EVENTS = frozenset({
    "cases.migrated",
    "case.defined",
    "case.override_updated",
    "case.activated",
    "case.retired",
    "case.reactivated",
    "case_set.defined",
    "case_set.updated",
    "case.not_applicable_declared",
    "calc.case_run_recorded",
})

_MULTICASE_HINT = (
    "Multi-case operating envelopes are experimental in v3.4.0 and disabled by default. "
    "Opt in as a human admin with: "
    'sot store enable-experimental --feature multicase --role admin --actor <human> --rationale "..."'
)


def is_experimental_enabled(st, feature="multicase"):
    """Return True iff the store has opted into the named experimental feature."""
    if not isinstance(st, dict):
        return False
    feats = st.get("experimental_features")
    return isinstance(feats, dict) and bool(feats.get(str(feature).strip().lower()))


def require_experimental_enabled(st, feature="multicase"):
    """Raise EXPERIMENTAL.feature_not_enabled with an actionable hint if feature is not enabled."""
    feat = str(feature).strip().lower()
    if is_experimental_enabled(st, feat):
        return
    hint = _MULTICASE_HINT if feat == "multicase" else (
        f"Opt in as a human admin with: "
        f'sot store enable-experimental --feature {feat} --role admin --actor <human> --rationale "..."'
    )
    raise SotError(f"[EXPERIMENTAL.feature_not_enabled] experimental feature '{feat}' is not enabled on this store. {hint}")


def _is_multicase_write(base_st, ev):
    t = ev.get("type")
    if t in MULTICASE_WRITE_EVENTS:
        return True
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    if t == "calc.bound" and bool(p.get("case_set")):
        return True
    if t == "calc.recomputed":
        b = ((base_st or {}).get("bindings") or {}).get(ev.get("subject"))
        if isinstance(b, dict) and bool(b.get("case_set")):
            return True
    return False


def validate_experimental_events(base_st, sealed_list):
    """Domain validator enforcing opt-in gating for experimental features.

    Human-admin authority for store.experimental_enabled is enforced centrally in gate_pipeline.
    """
    enabled = dict((base_st or {}).get("experimental_features") or {})
    for ev in sealed_list:
        t = ev.get("type")
        p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
        if t == "store.experimental_enabled":
            feat = str(p.get("feature") or "").strip().lower()
            if feat not in KNOWN_EXPERIMENTAL_FEATURES:
                raise SotError(
                    f"[EXPERIMENTAL.unknown_feature] unknown experimental feature '{feat}'. "
                    f"Supported: {', '.join(sorted(KNOWN_EXPERIMENTAL_FEATURES))}"
                )
            if p.get("enabled") is False:
                raise SotError("[EXPERIMENTAL.invalid_request] store.experimental_enabled requires enabled=true")
            enabled[feat] = True
            continue
        if _is_multicase_write(base_st, ev) and not enabled.get("multicase"):
            raise SotError(
                f"[EXPERIMENTAL.feature_not_enabled] experimental feature 'multicase' is not enabled on this store. {_MULTICASE_HINT}"
            )


def apply_experimental_event(st, ev):
    """Deterministic replay fold for store.experimental_enabled."""
    if ev.get("type") != "store.experimental_enabled":
        return False
    p = ev.get("payload") if isinstance(ev.get("payload"), dict) else {}
    feat = str(p.get("feature") or "").strip().lower()
    if feat:
        st.setdefault("experimental_features", {})[feat] = True
        st.setdefault("experimental_history", []).append({
            "feature": feat,
            "event_id": ev.get("event_id"),
            "actor": ev.get("actor"),
            "role": ev.get("role"),
            "rationale": ev.get("rationale"),
        })
    return True
