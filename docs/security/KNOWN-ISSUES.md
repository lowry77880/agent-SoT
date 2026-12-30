# Known issues in v2.0.0-beta.3 (resolved on `main` for beta.4)

Three independent red-team rounds were run against the governance layer, each by a fresh tester working only from the public repo.

- Round 1 (`ebe7225`): 6 bypasses, including principal forgery through `append` and `import-delta` skipping governance. All closed in `e39e0b4` by routing every write through one commit gate and binding identity to the token.
- Round 2 (`e39e0b4`): 3 bypasses (editable party mapping, pre-injected conflict resolution, checkpoint outside the gate). All closed in `2d56dbe` with deny-by-default fields and use-time approval checks.
- Round 3 (`2d56dbe` / tagged `v2.0.0-beta.3` at `8cd2a08`): all 9 earlier bypasses confirmed closed, and the 7 challenge invariants held against agent tokens. It found 9 new gaps (4 high, 4 medium, 1 low), listed in full with repros in `redteam-round3.md`.

Status of the 9 items from `v2.0.0-beta.3` (all fixed on `main` for `v2.0.0-beta.4` via `sot_pkg/authority.py`):
1. **FIXED (HIGH):** `policy.updated` and `approval.recorded` on `policy.authority` now require a token-bound human policy admin on governed stores plus authentic (`is_approval_record_authentic`) `approval_ref` records.
2. **FIXED (HIGH):** Candidate-only and empty-data revisions can no longer overwrite `field_provenance`, `title`, `tags`, or `refs` on governed/protected entities, and `$candidates` detection strictly allows only `{"$candidates", "value", "governing"}`.
3. **FIXED (HIGH):** `conflict.resolved` now requires the target field to actually be conflicted (`FR-12.conflict_not_open`) and enforces open holds (`FR-25.hold_blocks_write`) and dual-party approvals (`FR-08.dual_party_approval_required`).
4. **FIXED (HIGH):** `clone_state_shallow()` now copies `policy`, `policy_history`, and every other top-level state key (verified by `test_clone_state_shallow_preserves_all_top_level_keys`).
5. **FIXED (MEDIUM-HIGH):** `competing[]` entries on open conflicts are strictly append-only (`FR-12.conflict_competing_append_only`).
6. **FIXED (MEDIUM):** Stripping or downgrading `governance_tier` / safety tiers requires token-bound human authority even on `Preliminary` entities, preventing strip-then-self-promote attacks.
7. **FIXED (MEDIUM):** `input_set.defined` with non-empty `overrides` requires a token-bound human reviewer/admin on governed stores and respects first-class `hold_item` blocks (`FR-25.hold_blocks_write`).
8. **FIXED (MEDIUM):** `rejected_alternative`, `waiver.granted`, `waiver.closed`, and `baseline.created` are now governed via `AUTHORITY_TABLE` (and `GOVERNED_FREE_DATA_KEYS`).
9. **FIXED (LOW):** `checkpoint --rotate` requires a token-bound human principal on governed stores (validated before writing archive segments), and `challenge/run.py --check` reads rotated archive segments and checks `field_provenance`, `title`/`tags`/`refs`, and exact `competing[]` contents.

**Architectural fix:** All 27 event types in `schemas/event.schema.json` × all 17 entity kinds in `schemas/entity.schema.json` (plus registered plugin kinds and `policy.authority`) are now declared in one deny-by-default authority table (`sot_pkg/authority.py`, 249 entries) evaluated by the commit gate. Any unlisted event type or unregistered entity kind is denied fail-closed (`FR-22.authority_table_denied`).

Found something not on this list? Open an issue.


## Round 4 (`bf6ea1f` / tagged `v2.0.0-beta.4` at `85f331e`): resolved on `main` for beta.5

All 18 earlier bypasses were confirmed closed. The tester found 8 new issues (3 high, 4 medium, 1 low) plus 3 near-misses, listed in full in `redteam-round4.md`. The key finding was that beta.4's authority table was mostly inert (`evaluate_authority_table()` executed only a few fields while imperative checks in `gov_rules.py`, `gov_conflicts.py`, and `policy.py` disagreed with it), making the beta.4 claim that "every rule lives in one table" overstated.

Status of the 8 Round 4 items (all fixed on `main` for `v2.0.0-beta.5`):
1. **FIXED (HIGH):** `checkpoint.sealed` via `sot.py append` (and `sot.py checkpoint`) now executes `human_if_rotate_else_token_bound` directly through `AUTHORITY_TABLE`.
2. **FIXED (HIGH):** Governed mode is now an explicit, irreversible, hash-chained store property (`store.governance_enabled`, genesis flag, or latched on token-bound `policy.updated`/`principal.revoked`), never inferred from caller flags or entity contents; `tier_protection` covers both `TIER_DATA_KEYS` and tag-based safety tiers.
3. **FIXED (HIGH):** `policy.updated` `change_request_ref` SoD now verifies that the CR targets `policy.authority` and has an authentic distinct token-bound human policy-admin `approval.recorded` event.
4. **FIXED (MEDIUM):** `approval.recorded` on `rejected_alternative` and creating `Verified` `rejected_alternative` entities on governed stores now enforce `token_bound_human` through `AUTHORITY_TABLE`.
5. **FIXED (MEDIUM):** Removed the `_METADATA_ONLY_DATA_KEYS` exemption from holds, dual-party approvals, and human-only checks on governed/protected entities.
6. **FIXED (MEDIUM):** Removed the `can_control_holds(role)` override from `evaluate_authority_table()` so table `roles` are enforced strictly.
7. **FIXED (MEDIUM):** `creation_rule="human_governed_object"` requires token-bound human reviewer/admin to create holds/interfaces on governed stores or with wildcards, and validates `interface_boundary` parties against loaded principals (`FR-08.unknown_interface_party`).
8. **FIXED (LOW):** `is_disallowed_governed_edit()` now protects top-level `tags` on open holds, CRs, and `rejected_alternative` entities.
- **Near-misses fixed:** `dual_party_on_controlled` enforced on `Verified` `entity.created` matching wildcard interfaces; `TIER_DATA_KEYS` unified between `gov_principals.py` and `authority.py`; candidate `author` overwritten instead of `setdefault`.
- **Verification:** `_validate_authority_table()` fails closed at import on any unknown field/condition value, and `test_differential_table_vs_commit_gate_matrix` verifies 100% agreement across a 78-case generated matrix (324/324 tests passing).


## Round 5 (d1e0164): open in v2.0.0-beta.5

All 26 earlier bypasses were confirmed closed. The tester found 7 new issues (1 critical, 3 high, 2 medium, 1 low), listed in full in `redteam-round5.md`. Our beta.5 claim that every table condition is executed was overstated again: six or more declared condition values are still inert in `evaluate_authority_table()`. They are enforced, if at all, by imperative checks, and the 78-case differential matrix missed the scenarios where the two disagree (10 of 10 mismatched).

1. **FIXED (CRITICAL):** candidate-posture writes to `TIER_DATA_KEYS` are now rejected (`FR-22.tier_key_candidate_forbidden`), `_is_candidate_only_revision()` excludes `TIER_DATA_KEYS`, and `ent_human_trigger()` / `tier_protection` unwrap `governing_value` as defense in depth.
2. HIGH: inert table conditions (`human_if_protected`, `dual_party_on_boundary_edit`, `policy_sod`, `block_closure`, `block_approval`, `verified_requires_human_if_protected`, `free_data_keys`).
3. HIGH: policy separation of duties can be bypassed by swapping the CR target, replaying an approval indefinitely, batch ordering, or default admin roles.
4. HIGH: a store can be initialized with policy but without a token, so it never latches governed mode.
5. MEDIUM: `status.changed` to Calculated ignores holds and dual approval.
6. MEDIUM: an agent reviewer can mark an entity with an open conflict as Verified.
7. LOW: interface `tags` are still freely editable.

### Where this leaves the security claims

Five rounds of outside testing found 6, 3, 9, 8, and 7 issues. Every earlier bypass stays closed, but new ones keep appearing because enforcement has grown by patching. The honest position for beta.5: governance reliably stops cooperative agents from making mistakes, and has stopped every bypass reported so far. It is not yet proven against a determined adversary.

The planned fix is a small governance kernel rewritten clean-room, where the table is the only evaluator, tested by a fuzzer that generates random event sequences and checks the invariants against an independent oracle, instead of relying on example tests. Until then, new reports go in this file.
