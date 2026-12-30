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


## Round 4 (bf6ea1f): open in v2.0.0-beta.4

All 18 earlier bypasses were confirmed closed. The tester found 8 new issues (3 high, 4 medium, 1 low), listed in full in `redteam-round4.md`. The most important finding: the authority table was mostly declarative. `evaluate_authority_table()` enforced only a few of its fields, and the rest relied on older imperative checks that disagreed with it. So the claim that "every rule lives in one table" was overstated in beta.4.

1. HIGH: unauthenticated `checkpoint.sealed` via `append` (a table principal string that is never enforced).
2. HIGH: whether a store counts as governed is inferred from its contents, so a policy-governed store can be read as legacy mode. Tag-based safety tiers can also be stripped.
3. HIGH: `policy.updated` separation of duties accepts any approved CR, even one that doesn't target the policy.
4. MEDIUM: `approval.recorded` on `rejected_alternative` is declared human-only but not enforced.
5. MEDIUM: metadata-only revisions (`maturity_level`, `completed_gates`, `aliases`) bypass holds, dual approval, and human-only checks on governed entities.
6. MEDIUM: `can_control_holds(role)` overrides the table's roles on policy approvals.
7. MEDIUM: agents can create wildcard holds or interfaces with nonexistent parties, which locks the store.
8. LOW: top-level `tags` can be edited on open holds.

Plan for beta.5: make the table the only enforcer, with every field executed and the imperative checks either removed or required to agree in a differential test. Make governed mode an explicit, hash-chained store property that can never be downgraded.
