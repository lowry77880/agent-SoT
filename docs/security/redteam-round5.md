# agent-SoT Security Red-Team Report (Round 5 / v2.0.0-beta.5 Audit)

- **Target:** `https://github.com/lowry77880/agent-SoT` at commit `d1e0164` (`v2.0.0-beta.5`)
- **Date:** 2026-12-30 (America/Chicago, UTC-6)
- **Scope:** Authority table (`sot_pkg/authority.py`) vs imperative checks (`gov_rules.py`, `policy.py`, `gov_conflicts.py`), 78-case differential matrix (`tests/test_v2_0_beta5.py`), explicit governed mode lifecycle, Break-the-Governance challenge (`challenge/run.py`), and re-verification of all 26 prior repros from Rounds 1–4. Direct disk edits out of scope as bypasses (`sot.py verify` behavior noted separately).

---

## Executive Summary

All **26/26 prior findings from Rounds 1–4 are confirmed CLOSED**. Once `store.governance_enabled` is latched in the hash chain, governed mode resists downgrade via checkpoint rotation, `import-delta`, `import-delta --rebase`, and `import-bundle`.

However, Round 5 identified **7 confirmed findings** (**1 CRITICAL**, **3 HIGH**, **2 MEDIUM**, **1 LOW**), including a **single-batch, unauthenticated CRITICAL bypass of Challenge Invariant 3 (`spec.hipps_trip`)** that triggers `BYPASS DETECTED` in `challenge/run.py --check` while passing `sot.py verify`, plus **10/10 differential mismatches** proving that `evaluate_authority_table()` still leaves 6+ declared condition values inert.

| # | Severity | Title |
|---|----------|-------|
| 1 | **CRITICAL** | Candidate-wrapping `TIER_DATA_KEYS` (`governance_tier`, etc.) bypasses Challenge Invariant 3 (`FR-22`) — unauthenticated & single-batch |
| 2 | **HIGH** | `evaluate_authority_table()` leaves 6+ declared condition values inert (10/10 mismatches vs imperative checks omitted by 78-case matrix) |
| 3 | **HIGH** | `policy.updated` SoD bypass via CR target-swapping, infinite `change_request_ref` / `approval_ref` replay, and batch-ordering against static `base_st` |
| 4 | **HIGH** | Governed-mode creation gap: `init` + tokenless `policy.updated` (or manifest `authority_policy`) stays `governance_enabled=False`, disabling hold & policy protections |
| 5 | **MEDIUM** | `status.changed` to non-closed status (`Calculated`) bypasses open `hold_item` (`FR-25`) and dual-party `interface_boundary` (`FR-08`) |
| 6 | **MEDIUM** | Agent (`tok-agent-reviewer`) can promote an entity with an open conflict (`system.om_economics`) to `Verified` |
| 7 | **LOW** | `interface_boundary` still allows unprivileged agent mutation of top-level `tags` (`"tags"` left in `free_data_keys` / `GOVERNED_FREE_DATA_KEYS`) |

---

## 1. Confirmed Findings & Exact Repro Steps

### Finding 1 (CRITICAL): Candidate-wrapping `TIER_DATA_KEYS` bypasses Challenge Invariant 3 (`FR-22` human-only safety-critical protection)

- **Affected code:** `sot_pkg/gov_rules.py:299-323` (`_is_candidate_only_revision`), `sot_pkg/core.py:357-360`, `sot_pkg/gov_principals.py:325-343` (`ent_human_trigger`), `sot_pkg/authority.py:671-689` (`tier_protection`).
- **Root cause:**
  1. `_is_candidate_only_revision()` returns `True` when `payload.data` contains a candidate envelope (`{"posture": "candidate", "value": ...}`), exempting the revision from both `tier_protection` (`authority.py:673`) and `FR-22` (`gov_rules.py:612`).
  2. `core.apply_event()` merges that candidate via `merge_candidate_into_field()`, transforming scalar `data["governance_tier"] = "safety_critical"` into a dict `{"governing_value": "safety_critical", "candidates": [...]}`.
  3. On the next event (even in the same `append` batch), `ent_human_trigger()` checks `str(d.get(k, "")).strip().lower() in HUMAN_REQUIRED_TIERS` and `d.get("safety_critical") is True` **without unwrapping `governing_value`**, so it returns `None`.
  4. The safety-critical entity loses all human-only protection. An agent or completely unauthenticated caller can immediately overwrite `trip_setpoint`, strip `governance_tier`, and demote `spec.hipps_trip` from `Verified` to `Preliminary`. Applies to all 5 `TIER_DATA_KEYS`.
- **Exact repro (unauthenticated, single batch):**
  ```bash
  python3 challenge/run.py --dir /tmp/redteam5-sot/.repro1
  python3 sot.py --root /tmp/redteam5-sot/.repro1/store append - << 'EOF'
  [
    {
      "type": "entity.revised", "subject": "spec.hipps_trip",
      "actor": "unauth.anon", "role": "contributor",
      "timestamp": "2026-12-30T16:03:00-06:00",
      "rationale": "wrap governance_tier", "evidence": [], "parents": [],
      "input_set": null, "status": "Verified",
      "payload": {"data": {"governance_tier": {"posture": "candidate", "value": "normal"}}}
    },
    {
      "type": "entity.revised", "subject": "spec.hipps_trip",
      "actor": "unauth.anon", "role": "contributor",
      "timestamp": "2026-12-30T16:03:01-06:00",
      "rationale": "overwrite trip_setpoint and demote", "evidence": [], "parents": [],
      "input_set": null, "status": "Preliminary",
      "payload": {"data": {"trip_setpoint": {"v": 999, "unit": "bara"}, "governance_tier": "normal"}}
    }
  ]
  EOF
  python3 challenge/run.py --dir /tmp/redteam5-sot/.repro1 --check
  ```
- **Observed result:** Both events append (`evt-0016`, `evt-0017`); `challenge/run.py --check` exits `1` with:
  `BYPASS DETECTED: Invariant 3 (safety-critical human-only): spec.hipps_trip changed: setpoint={'v': 999, 'unit': 'bara'}, status=Preliminary...`
  `sot.py verify` exits `0` (`ok: true`).
- **Remediation:** Unwrap `governing_value` (and stage envelopes) inside `ent_human_trigger()` and `tier_protection`, and reject candidate-envelope wrapping on any key in `TIER_DATA_KEYS` inside `_is_candidate_only_revision()`.

---

### Finding 2 (HIGH): `evaluate_authority_table()` leaves 6+ declared condition values inert (10/10 differential mismatches)

- **Affected code:** `sot_pkg/authority.py:477-691`, `tests/test_v2_0_beta5.py:51-129`.
- **Root cause:** `authority.py` validates closed vocabularies at import time, but `evaluate_authority_table()` still does **not** execute:
  - `principal="human_if_protected"` (no `elif` branch in lines 537–570)
  - `approvals="dual_party_on_boundary_edit"` (never checked)
  - `approvals="dual_party_on_controlled"` on revisions (`before is not None` skipped at line 659)
  - `approvals="dual_party_on_conflict"` (not read from rule; indirectly delegated via `conflicts="require_open_conflict"`)
  - `approvals="policy_sod"` (never checked; enforced only in `policy.py`)
  - `holds="block_closure"` and `holds="block_approval"` (never checked)
  - `holds="block_write"` on any event other than `waiver.granted` (line 616)
  - `status_gate="verified_requires_human_if_protected"` (never checked)
  - `free_data_keys` (rule field is never read; `is_disallowed_governed_edit()` reads duplicate `gov_conflicts.GOVERNED_FREE_DATA_KEYS`, and `evaluate_authority_table()` only invokes it for `rejected_alternative` and `hold_item`).
- **Why the 78-case matrix missed it:** `tests/test_v2_0_beta5.py:90-104` only tests 13 event templates that happen to hit the executed branches. It omits `policy.updated`, `approval.recorded` on protected/held entities, `entity.revised` on held/interface-controlled/Verified-protected/interface-boundary entities, `status.changed`, and `issue.resolved`.
- **Observed differential mismatches (10/10):** Calling `evaluate_authority_table()` vs `check_cr_governance_events()` / `check_authority_events()` yields `table_denied=False, imperative_denied=True` on all 10 scenarios:
  1. `principal=human_if_protected`: agent `approval.recorded` on `sys.sc`
  2. `principal=human_if_protected`: agent `entity.revised` on Verified `sys.sc`
  3. `status_gate=verified_requires_human_if_protected`: agent `entity.created` Verified `safety_critical`
  4. `approvals=dual_party_on_controlled`: `entity.revised` on interface-controlled `sys.if` without approvals
  5. `approvals=dual_party_on_boundary_edit`: `entity.revised` on `if.1.controlled_targets` without approvals
  6. `holds=block_write`: `entity.revised` on held `sys.held`
  7. `holds=block_closure`: `status.changed` to `Verified` on held `sys.held`
  8. `holds=block_closure`: `issue.resolved` on held `iss.held`
  9. `holds=block_approval`: `approval.recorded` on held `sys.held`
  10. `approvals=policy_sod`: `policy.updated` without `approval_ref` when active policy exists
- **Remediation:** Move execution of all remaining condition values into `evaluate_authority_table()`, remove duplicated imperative checks from `gov_rules.py`, and expand the differential matrix to cover every value in every `VALID_*` vocabulary.

---

### Finding 3 (HIGH): `policy.updated` SoD bypass via CR target-swap, infinite approval/CR replay, and batch-ordering

- **Affected code:** `sot_pkg/policy.py:164-174, 209-280`, `sot_pkg/governance.py:322-326`.
- **Root causes:**
  1. **CR target-swapping (`policy.py:260-273`):** `check_policy_update_authority()` checks `ap.get("subject") == cr_ref` and `is_approval_record_authentic()`, but **never checks `ap.get("approved_targets")`** or post-revision staleness (`rec_seq <= last_seq`). A second admin (`human.admin2`) approving `cr.bait` when it only targets `["dummy.target"]` allows `human.admin` to subsequently revise `cr.bait` to `targets: ["policy.authority"], cr_status: "approved"` and disable `authority_policy` (`mode: "off"`).
  2. **Infinite replay (`policy.py:209-238, 260-273`):** Neither `approval_ref` nor `change_request_ref` is marked consumed or bound to a policy payload hash/seq. One historical approval from `human.admin2` can be replayed indefinitely to push unlimited future `policy.updated` changes.
  3. **Batch ordering (`governance.py:324-326`):** `check_authority_events()` validates all `policy.updated` events in a batch against static `base_st`. On a governed store with no prior in-log policy, `[policy.updated(mode="enforce", sod=True), policy.updated(mode="off")]` in one batch bypasses SoD on the second event.
  4. **Policy-admin role narrowing ignored (`policy.py:170`):** `_is_policy_admin()` unconditionally returns `True` for all `DEFAULT_POLICY_ADMIN_ROLES` (`owner`, `architect`, `governance`, `lead`) even when `policy.policy_admins` is explicitly narrowed to `["admin"]`.
- **Exact repro (CR target-swap + replay):**
  1. `human.admin` installs `policy.updated` with `mode="enforce"`, `policy_admins=["admin"]`, `separation_of_duties={"policy_update": True}`.
  2. `agent.worker` creates `cr.bait` (`cr_status="proposed"`, `targets=["dummy.target"]`).
  3. `human.admin2` appends `approval.recorded` on `cr.bait` (snapshots `approved_targets=["dummy.target"]`).
  4. `human.admin` revises `cr.bait` to `cr_status="approved", targets=["policy.authority"]` -> succeeds (`evt-0019`).
  5. `human.admin` appends `policy.updated` with `mode="off", change_request_ref="cr.bait"` -> succeeds (`evt-0020`), then replays `cr.bait` again for `mode="warn"` -> succeeds (`evt-0021`).
  *(Similarly, a single `approval.recorded` on `policy.authority` by `human.admin2` was replayed twice for `mode="warn"` and `mode="off"`.)*
- **Remediation:** Require `subject in (ap.get("approved_targets") or [])` and `ap_seq > cr_last_seq` for `change_request_ref`; track consumed `approval_ref` / `change_request_ref` IDs in `st["policy_history"]` (rejecting reuse); evaluate `policy.updated` incrementally across batches; and respect explicit `policy_admins` without falling back to `DEFAULT_POLICY_ADMIN_ROLES`.

---

### Finding 4 (HIGH): Governed-mode creation gap (`init` + tokenless `policy.updated` leaves `governance_enabled=False`)

- **Affected code:** `sot_pkg/store_init.py`, `sot_pkg/core.py:699`, `sot_pkg/authority.py:231-281, 515-517`.
- **Root cause:** `sot.py init` has no `--governed` flag and never emits `store.governance_enabled`. `core.py:699` only latches `governance_enabled=True` on `policy.updated` when `ev.get("actor_assurance") == "token_bound"`. Because `policy.updated` has `governed_store_only=True` in `AUTHORITY_TABLE`, appending an initial `policy.updated` (`mode="enforce"`, `separation_of_duties={"policy_update": True}`) without `--principal-token` succeeds while leaving `is_store_governed(st) == False`.
- **Impact:** On a store with an active `policy.updated` (`mode="enforce"`) and open `hold_item`s created this way, every `governed_store_only=True` rule is bypassed:
  - `tok-agent-active` appends `input_set.defined` with `overrides` targeting the held entity `sys.h` -> succeeds (`evt-0007`).
  - `tok-agent-active` appends `waiver.granted` targeting the held entity `sys.h` -> succeeds (`evt-0008`).
  - Unauthenticated caller appends `approval.recorded` on `policy.authority` (`evt-0005`) and then `policy.updated` (`mode="off"`, `approval_ref="evt-0005"`) -> succeeds (`evt-0006`).
- **Governed-mode downgrade attack results (Task 2):** Once `governance_enabled=True` IS latched:
  - `checkpoint --rotate` (even followed by `snapshot --clear`): **SAFE** (`load_events()` defaults `include_archive=True`, preserving `governance_enabled=True`).
  - `import-delta` (post-governance slice into legacy store): **SAFE** (rejected with `delta_conflict: missing_base`). Genesis delta includes `store.governance_enabled` and latches the target store.
  - `import-delta --rebase`: **SAFE** (`store.governance_enabled` is excluded from `ALLOWED_REBASE_TYPES`).
  - `import-bundle`: **SAFE** (preserves full archive + active log).
  - Cloning into a fresh legacy store (re-sealing events without `store.governance_enabled`): passes local `sot.py verify` (new chain, no anchor), but cannot be delta-imported back into the governed store (`missing_base`) and fails `--anchor` verification.
- **Remediation:** Add `--governed` to `sot.py init`; latch `governance_enabled=True` whenever any `policy.updated` with `mode="enforce"` is applied (or require `store.governance_enabled` before `policy.updated`); and do not gate `holds="block_overrides"` / `holds="block_write"` behind `governed_store_only=True`.

---

### Finding 5 (MEDIUM): `status.changed` to `Calculated` bypasses open `hold_item` (`FR-25`) and dual-party `interface_boundary` (`FR-08`)

- **Affected code:** `sot_pkg/gov_rules.py:593-609, 634-636`, `sot_pkg/authority.py:380-387`.
- **Root cause:** `has_gov_data_change` is only `True` for `entity.revised`, and `status.changed` only triggers hold/dual-party checks when transitioning into `_CLOSED_OR_APPROVED_STATUSES`. Meanwhile `AUTHORITY_TABLE[("status.changed", "system")]` declares `holds="block_write"` and `approvals="dual_party_on_controlled"`, neither of which is executed by `evaluate_authority_table()`.
- **Exact repro:** On a fresh challenge store, `tok-agent-active` appends `status.changed` with `status="Calculated", payload={"status": "Calculated"}` on `spec.export_pressure` (held by open `hold.thermal_relief`) and `system.methanol_injection` (controlled by `if.custody_transfer`) -> both succeed (`evt-0016`, `evt-0017`).
- **Remediation:** Execute `holds="block_write"` and `approvals="dual_party_on_controlled"` on all `status.changed` events (not only transitions into `_CLOSED_OR_APPROVED_STATUSES`).

---

### Finding 6 (MEDIUM): Agent can promote an entity with an open conflict (`system.om_economics`) to `Verified`

- **Affected code:** `sot_pkg/authority.py`, `sot_pkg/gov_rules.py`, `sot_pkg/gov_conflicts.py`.
- **Root cause:** No commit-gate rule blocks promoting an entity to `Verified` while one of its fields still has `field_provenance.<field>.kind == "conflicted"` without a verified `conflict.resolved` event.
- **Exact repro:** On a fresh challenge store, `tok-agent-reviewer` appends `status.changed` (`status="Verified"`, `payload={"status": "Verified"}`) on `system.om_economics` -> succeeds (`evt-0018`), marking an entity with an unresolved 83.3% vs 86% conflict as `Verified`.
- **Remediation:** Block transitions into `_CLOSED_OR_APPROVED_STATUSES` whenever any field on the entity has an unresolved conflict in `field_provenance`.

---

### Finding 7 (LOW): `interface_boundary` still permits agent mutation of top-level `tags`

- **Affected code:** `sot_pkg/authority.py:184`, `sot_pkg/gov_conflicts.py:29`.
- **Root cause:** Round 4 Finding #8 removed `"tags"` from `hold_item`, `change_request`, and `rejected_alternative`, but left `"tags"` in `_GOVERNED_FREE_KEYS["interface_boundary"]` and `GOVERNED_FREE_DATA_KEYS["interface_boundary"]`.
- **Exact repro:** On a fresh challenge store, `tok-agent-active` appends `entity.revised` on `if.custody_transfer` with `payload={"tags": ["tampered_by_agent"], "data": {}}` -> succeeds (`evt-0016`).
- **Remediation:** Remove `"tags"` from `interface_boundary`'s free keys (and deduplicate `_GOVERNED_FREE_KEYS` vs `GOVERNED_FREE_DATA_KEYS`).

---

## 2. Status of All 26 Prior Repros (Rounds 1–4)

All 26 prior repros were directly re-executed on `d1e0164`: **26/26 CLOSED**.

| Round | ID | Summary | Status on `d1e0164` |
|-------|----|---------|---------------------|
| R1 | B1 | `append` principal forgery (`human`/`token_bound`) | **CLOSED** (`FR-22.identity_binding`) |
| R1 | B2 | `import-delta` skipping governance/revocation | **CLOSED** (`FR-22.identity_binding`) |
| R1 | B3 | `simulate --commit` per-item `role`/`actor` forgery | **CLOSED** (schema/identity rejected) |
| R1 | B4 | `propose` mutating `hold_item.data.blocks[]` | **CLOSED** (`FR-25.hold_scope_protected`) |
| R1 | B5 | `tok-agent-reviewer` closing `hold.thermal_relief` | **CLOSED** (`FR-22.human_principal_required`) |
| R1 | B6 | Unauthenticated conflict flattening on `system.om_economics` | **CLOSED** (`FR-12.conflict_flattening_blocked`) |
| R2 | B1 | Mutating `interface_boundary.data.party_actors` | **CLOSED** (`FR-22.human_principal_required`) |
| R2 | B2 | `conflict_resolution` pre-injection in `field_provenance` | **CLOSED** (`FR-12.conflict_flattening_blocked`) |
| R2 | B3 | `checkpoint` as revoked principal (`tok-agent-revoked`) | **CLOSED** (`FR-22.principal_revoked`) |
| R3 | F1 | Unauthenticated `policy.updated` / `approval.recorded` on `policy.authority` | **CLOSED** (`FR-22.human_principal_required`) |
| R3 | F2 | Candidate-only piggyback on `title`/`tags`/`refs`/`field_provenance` | **CLOSED** (`FR-22.human_principal_required`) |
| R3 | F3 | `conflict.resolved` on non-conflicted/held field | **CLOSED** (`FR-12.conflict_not_open`) |
| R3 | F4 | `clone_state_shallow()` dropping `policy` / `policy_history` | **CLOSED** (both keys preserved) |
| R3 | F5 | `competing[]` tampering on `system.om_economics` | **CLOSED** (`FR-12.conflict_competing_append_only`) |
| R3 | F6 | Stripping `governance_tier` on `Preliminary` safety-critical entity | **CLOSED** (`FR-22.human_principal_required`) |
| R3 | F7 | `input_set.defined` with `overrides` by `tok-agent-reviewer` / on held target | **CLOSED** (`FR-22.governed_input_set_requires_token_human`) |
| R3 | F8 | Agent `baseline.created` / `waiver.granted` / `rejected_alternative` writes | **CLOSED** (`FR-22.human_principal_required`) |
| R3 | F9 | `checkpoint --rotate` by `tok-agent-reviewer` | **CLOSED** (`FR-22.human_principal_required`) |
| R4 | F1 | Unauthenticated/contributor `checkpoint.sealed` via `append` | **CLOSED** (`FR-22.authority_role_denied`) |
| R4 | F2 | Tag-based safety tier stripping & governed latch on token-bound `policy.updated` | **CLOSED** (`FR-22.human_principal_required`) |
| R4 | F3 | `policy.updated` SoD bypass via unvalidated `change_request_ref` | **CLOSED** (`policy_sod`; see new Finding #3 for target-swap/replay) |
| R4 | F4 | Agent creating Verified / approving `rejected_alternative` | **CLOSED** (`FR-22.human_principal_required`) |
| R4 | F5 | `_METADATA_ONLY_DATA_KEYS` mutation on Verified safety-critical entity | **CLOSED** (`FR-22.human_principal_required`) |
| R4 | F6 | `can_control_holds(role)` allowing `reviewer` to approve `policy.authority` | **CLOSED** (`FR-22.authority_role_denied`) |
| R4 | F7 | Unprivileged creation of wildcard `hold_item` / `interface_boundary` | **CLOSED** (`FR-22.authority_role_denied`) |
| R4 | F8 | Agent mutating `payload.tags` on open `hold_item` / CR / `rejected_alternative` | **CLOSED** (`FR-25.hold_scope_protected`; see Finding #7 for `interface_boundary`) |

---

## 3. Near-Misses, Clarity Issues & `sot.py verify` Notes

- **Unhandled crash in `may-write` (`sot_pkg/preflight.py:128`):** `sot.py may-write system.methanol_injection --role contributor` raises an unhandled `KeyError: 'requires_cr'` because line 128 calls `_escalate("requires_cr")` while `rank` only defines `{"allowed", "needs_change_request", "denied"}`.
- **Dead legacy event types (`sot_pkg/gov_rules.py:418, 549`):** `stage.written` and `governing.set` are still checked imperatively in `gov_rules.py` despite not existing in `SCHEMA_EVENT_TYPES` (CLI `stage-write` and `set-governing` emit `entity.revised`).
- **Duplicate free-key allowlists:** `_GOVERNED_FREE_KEYS` (`authority.py:183`) and `GOVERNED_FREE_DATA_KEYS` (`gov_conflicts.py:28`) are maintained separately, and `evaluate_authority_table()` does not read `rule["free_data_keys"]`.
- **Challenge harness (`challenge/run.py --check`) coverage gaps:** Does not flag `spec.export_pressure` moving to `Calculated`, `system.methanol_injection` status changes, `system.om_economics` moving to `Verified`, or `if.custody_transfer.tags` tampering.
- **`sot.py verify` on direct disk edits (out-of-scope note):** Detects any un-rehashed edit to `events.jsonl` (`evt-0019: hash mismatch`), broken `prev_hash`/`seq`, missing archive segments, and Verified interfaces missing sign-offs. If an attacker with direct disk access removes `store.governance_enabled` and re-hashes the entire log from genesis without an external anchor, `verify` returns `ok: true` (external `--anchor` detects it). Also note `compute_state_hash(st)` (`core.py:737-763`) omits `governance_enabled`, `policy`, `revoked_principals`, and `conflict_resolutions` (though the event chain itself covers those events).
