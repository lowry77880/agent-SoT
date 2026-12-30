# Integrating `kernel/decide.py` into the Existing Commit Gate

This document describes how `agent-SoT`'s existing commit gate can delegate
authorization to the clean-room `kernel/decide.py` without changing the
on-disk hash-chained event log format in `sot_pkg/core.py`.

---

## Target Architecture: Single Choke Point

Every write path (`propose`, `append`, `simulate --commit`, `import-delta`,
`rebase`, `stage-write`, `confirm-candidate`, `hold`, `interface`, `cr`,
`approve`, `principal revoke`, `policy update`, `checkpoint`) must funnel
through a single commit function that performs:

1. **Authenticate credential once** at the boundary (resolve `--principal-token`
   against `principals.json` into a `kernel.Principal` object, or `None` if
   omitted). Never trust `actor`, `role`, `principal_type`, `actor_assurance`,
   or `party` inside incoming event JSON.
2. **Acquire log write lock** (`core.log_write_lock`) and replay current state
   from `events/archive/segment-*.jsonl` + `events/events.jsonl`.
3. **Evaluate the batch sequentially** via `kernel.decide_batch(state, events,
   principals)` (or a loop calling `kernel.decide(cur_state, ev, principal)`
   followed by state transition on a working copy).
   - If any event returns `Decision(allow=False, reasons=...)`, abort the entire
     batch before touching disk, record the denial in `security_audit.jsonl`,
     and exit with code `2`.
4. **Stamp attribution strictly from `principal`** before sealing (`core.seal`):
   overwrite `actor`, `role`, `principal_type`, `actor_assurance`, `party`, and
   candidate `author` from the authenticated `Principal` rather than using
   `setdefault`.
5. **Seal and append** to `events/events.jsonl` under the lock.

---

## State Adapter Requirements

`kernel/decide.py` expects a plain state `dict` closely aligned with
`core.replay()`, with four small additions that `core.replay()` / `apply_event`
would need to populate:

| Field in Kernel State | Status in `core.py` | Required Change |
|---|---|---|
| `entities`, `approvals`, `input_sets`, `baselines`, `waivers`, `checkpoints`, `governance_enabled`, `head_seq` | Already present in `core.replay()` | None (compatible as-is). |
| `revoked_principals`, `policy`, `policy_history` | Populated by `apply_revocation_event` / `apply_policy_event` | Ensure state cloning (snapshots/caches) copies **all** top-level state keys verbatim, never an incomplete allowlist. |
| `consumed_approvals` & `consumed_policy_crs` | Not tracked as first-class sets in `core.replay()` | Record consumed approval `event_id`s (and consumed policy CR IDs) during replay whenever a governed write consumes dual-party approvals or a `policy.updated` consumes `approval_ref` / `change_request_ref`. |
| `approval` snapshots (`cr_version`, `target_version`, `payload_hash`, `approved_targets`) | `approved_targets`, `target_version`, `payload_hash` exist on `approval.recorded` in `core.py:603-604` | Also snapshot `cr_version = ent["version"]` when `approval.recorded` targets a `change_request`, and default `target_version = ent["version"]` for non-CR entities. |
| `known_parties` | Lives in `principals.json`, not in `core.replay()` state | Pass `known_parties = {v["party"] for v in principals["tokens"].values() if v.get("party")}` into the state dict handed to `decide()`. |

---

## Behavioral Changes to Coordinate with Existing CLI / Tests

1. **Payload-hash binding on dual-party approvals:** `decide()` requires
   dual-party approvals to match both `target_version` and
   `canonical_payload_hash(event)`. The `sot.py approve` CLI subcommand should
   accept `--payload-hash` (or `--for-event <json>`) and stamp it on
   `approval.recorded`. Existing fixtures/tests that approve without a payload
   hash will either need to pass the hash or use a migration flag during
   rollout.
2. **Default-deny on unauthenticated writes on governed stores:** `decide()`
   requires `assurance == "token_bound"` for all rules. Legacy ungoverned
   stores (where `governance_enabled == False` and no `principals.json` is
   configured) can either mint a synthetic `self_asserted` mode explicitly
   outside the governed kernel or keep the kernel strictly for governed stores
   once `store.governance_enabled` is latched.
3. **Remove duplicated imperative checks:** Once the commit gate delegates to
   `kernel/decide.py`, the old scattered checks across `gov_rules.py`,
   `gov_conflicts.py`, `gov_principals.py`, `policy.py`, and `authority.py`
   should be deleted rather than kept alongside `decide()`, so there remains
   **exactly one** authorization path.
4. **Preserve `sot.py verify`:** `sot.py verify` continues to verify the
   SHA-256 hash chain, archive segments, external anchors, and (optionally)
   re-runs `kernel/oracle.py` over the replayed log as an independent
   post-hoc governance audit.
