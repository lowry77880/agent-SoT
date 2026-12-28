# Agent-SoT v1.3.0 Friction Log — White Rose CCS FEED (Cycle 1)

Every item below was observed directly while seeding and running 4 engineering roles (`process_capture`, `pipeline_transport`, `offshore_storage`, `hse_controls`) plus read-only `reviewer` over 3 rounds strictly through the public `sot.py` CLI.

---

## P0 — Critical Architectural Blockers

### F-01 (P0): Multi-Entity Floor Requirement Deadlock Globally Write-Locks Single-Entity `propose`
- **Observed:** When `requirement.offshore_pressure_regime` (`layer: "policy"`, floor layer, targeting `pipeline_section.barm_land`, `pipeline_section.land_plat`, and `equipment.endurance_filters_fil32003` with `design_pressure_barg == 235`) existed while those 3 entities still held their legacy K29/K24 values (`182` / `200` barg), **every single-entity `propose` failed across the entire store**:
  - `process_capture` could not update the unrelated `equipment.opp_lox_storage` (WR-54).
  - `pipeline_transport` could not fix `pipeline_section.barm_land` to `235` because `land_plat` and `fil32003` were still non-compliant.
  - `offshore_storage` could not fix `equipment.endurance_filters_fil32003` to `235` because `barm_land` and `land_plat` were still non-compliant.
  - Even during seeding, creating the next unrelated requirement (`requirement.assumed_provenance_policy`) failed once `offshore_pressure_regime` was added.
- **Root cause:** `propose` validates *all* active floor requirements across the entire store instead of evaluating whether the proposed event *introduces* a new violation or *worsens* an existing one.
- **Workaround used:** `offshore_storage` had to release its lease on `fil32003` so `pipeline_transport` could commit a single atomic `simulate --patch ... --commit` touching all 3 entities under one actor—breaking role-isolated authorship.
- **Recommended architecture change (v1.4 / v2.0):**
  1. **Delta-violation / monotonic-repair semantics on `propose`:** Reject a write only if it *introduces* a new floor violation or *modifies a violating field without fixing it* (allow unrelated writes and allow partial repairs that strictly reduce the violation count, while `validate --strict` still reports the store non-compliant until 0 violations remain).
  2. **Per-revision `role` / `actor` (co-signed batches) in `simulate`:** Allow multi-role atomic change-sets so `pipeline_transport` and `offshore_storage` can co-sign a coupled migration without surrendering leases or authorship.

### F-02 (P0): No Native Field-Level Provenance (`sourced` / `assumed` / `conflicted`) or Overwrite Guard
- **Observed:** Agent-SoT v1.3.0 attaches `provenance` only at the **event envelope** level (`role`, `actor`, `timestamp`, `rationale`, `evidence[]`). To represent real-world FEED documents where one entity mixes sourced KKD parameters, conflicting citations, and agent-assumed values (e.g. `pipeline_section.camb_barm` has sourced `od_mm`, conflicted `length_km`, and assumed `roughness_mm: 0.045`), we had to invent a convention (`data._provenance.<field>`).
- **Empirical gap proven in Round 3:** A dry-run `simulate` adding `unflagged_ambient_temp_c: 10.0` to `station.drax` *without* any `_provenance` entry returned `ok: true`. Likewise, v1.3.0 cannot prevent an agent from silently overwriting a `sourced` value without citing a `decision.*` record.
- **Recommended architecture change (v1.4 / v2.0):**
  1. **First-class field provenance metadata** (a reserved `field_provenance` map on the entity envelope, merged recursively and never silently dropped by `context-pack`): each field carries `kind: "sourced" | "assumed" | "conflicted" | "derived"`, `sources: [{doc, page, ref}]`, `competing: [...]`, `rationale`, and `decision_ref`.
  2. **Declarative provenance guards in `manifest.json` / `requirement`:** e.g. `require_field_provenance: true` (reject any new/modified scalar field lacking a provenance entry; require `rationale` when `kind == "assumed"`) and `protect_sourced_fields: "require_decision_ref"` (reject overwriting a `sourced` field unless the event cites a `decision.*` entity).

---

## P1 — High-Impact Gaps & Token / Safety Friction

### F-03 (P1): `context-pack` Silently Strips Nested `_provenance` Under Small Token Budgets
- **Observed:** At `--budget 800`, `context-pack pipeline_section.land_plat` returned `2,488 B` (~622 tokens) and **silently omitted `_provenance` from `subject_record.data`** with no truncation flag on `subject_record`. At `--budget 4000`, `_provenance` reappeared (`8,198 B`).
- **Impact:** An agent working strictly from a budget-constrained `context-pack` sees `"design_pressure_barg": 182` as a plain unflagged fact and cannot tell it is `conflicted` or `assumed` without spending an extra `read` call.
- **Recommended architecture change:** Never silently prune field-level provenance metadata; emit a compact inline provenance summary (e.g. `design_pressure_barg: 182 [conflicted:WR-38]`) and always include an explicit `truncated_fields: [...]` array whenever `subject_record.data` is pruned.

### F-04 (P1): Requirement Predicates Cannot Express Cross-Entity Relational Invariants or Wildcard/Quantifier Rules
- **Observed:** Two of the five testbed requirements could not be expressed natively:
  1. *"One consistent offshore pressure regime across transport and storage entities"* had to be hardcoded to the literal `design_pressure_barg == 235` because v1.3.0 `constraints` only support `field <op> literal`, not `entityA.data.design_pressure_barg == entityB.data.design_pressure_barg`.
  2. *"Every agent-added value must carry an `assumed` provenance tag with a rationale"* could not be encoded as a machine-enforced constraint at all (no wildcard targets like `pipeline_section.*`, no `forall` over keys, no `exists` / `non_empty` / `regex` operator).
- **Recommended architecture change:** Add (a) cross-entity relational predicates (`op: "eq_ref"` / `all_equal` across `target[]`), (b) wildcard/kind-scoped targets (`target_kind: "stream"`), and (c) `exists` / `non_empty` operators.

### F-05 (P1): Cold-Start `sot.py schema` Payload Is 61 KB (~15,000 Tokens)
- **Observed:** Running `sot.py schema` dumped **61,168 bytes** (2,102 lines) in one response, overflowing tool output caps and wasting context budget. Targeted `sot.py schema --event <type>` was compact (~927 B), but `discover`'s `next_reads` hint literally tells agents to run `python3 sot.py schema --json`!
- **Recommended architecture change:** Make `schema` return a compact summary index by default (event names + required fields, <2 KB) and require `--full` for the 61 KB dump; update `discover`'s `next_reads` hint to point agents to `schema --event <type>` / `schema --op <op>`.

---

## P2 — Ergonomic & CLI Consistency Friction

### F-06 (P2): Inconsistent `--json` Flag Across Subcommands
- **Observed:** `discover --json`, `validate --json`, `delta --json`, `lease --json`, and `simulate --json` all accept `--json`, whereas `context-pack` and `read` reject `--json` with `rc=2` (`usage: sot.py ...`), causing 8 wasted CLI calls across Round 1 and Round 2.
- **Recommended architecture change:** Accept `--json` uniformly (as a no-op where JSON is already default) across every read/write subcommand.

### F-07 (P2): `propose --help` Omits `--evidence` Format (`kind:ref` Repeatable Flag)
- **Observed:** `sot.py propose --help` prints `[--evidence EVIDENCE]` with no help string, while `schemas/event.schema.json` shows `evidence` as an array of `{"kind": ..., "ref": ...}` objects. Passing a JSON array to `--evidence` failed all 43 initial seed attempts because the CLI splits on `:` (`kind:ref`).
- **Recommended architecture change:** Document `--evidence kind:ref (repeatable; also accepts JSON object/array)` in `--help` and accept JSON strings when the value starts with `{` or `[`.

### F-08 (P2): Single-Event `propose` Rejects Bidirectional / Cyclic `refs`
- **Observed:** Strict write-time referential integrity on `refs` prevented creating mutually referencing entities (e.g., `station.barm` <-> `equipment.barm_pumps_pu33001`, or `pipeline_section.land_plat` <-> `conflict.wr38_d19_propagation`) via sequential `propose` calls. Seeding had to be refactored into a strict unidirectional DAG.
- **Recommended architecture change:** Keep strict ref checking on single `propose`, but document the unidirectional-DAG convention (or `simulate --commit` atomic batch creation for cyclic graphs) in `discover` / Quickstart.

### F-09 (P2): `issue.raised` Uses a Different Payload Shape (`summary`/`affects`/`severity`) Than `entity.created` (`title`/`data`/`refs`)
- **Observed:** `hse_controls` hit a `schema_validation_failed` error on its first `issue.raised` call because it used `data`/`refs` (the pattern for `entity.created`, `decision.recorded`, `requirement.defined`) instead of `summary`/`affects`/`severity`.
- **Recommended architecture change:** Surface required payload keys for each event type in a compact `schema --summary` view, or accept `refs` as an alias for `affects` in `issue.raised`.

---

# Cycle 2 Friction Log (Agent-SoT v1.4.0 — Live 4-Agent Concurrent Run)

- **Date:** 2026-12-28 | **Store:** `experiments/white-rose-ccs/store` (`evt-0067` → `evt-0122`, 56 concurrent events across 4 simultaneous role agents)
- **What v1.4.0 fixed cleanly:**
  - Compact `sot.py schema` summary (~1.6 KB vs 61 KB in v1.3) — verified by all 4 agents.
  - Subject-level CAS (`--expected-subject-version`) + advisory leases (`--respect-leases`) — **0 collisions / 0 retries** across 56 interleaved events and 16 role switches.
  - First-class `field_provenance` + opt-in manifest guards — dry-run `simulate` confirmed both `require_field_provenance` and `protect_sourced_fields` reject bad writes.
  - `context-pack` now emits compact `provenance_tags` (`[sourced]`/`[derived]`/`[assumed]`/`[conflicted]`) instead of silently dropping all provenance at small budgets.

---

## P1 — High-Impact Multi-Agent & Provenance Friction

### F-10 (P1): `field_provenance` Item Schema Is Undocumented and Unenforced, Causing Live Cross-Agent Format Drift
- **Observed (all 4 roles):** `schema --event entity.revised` omits `field_provenance` entirely, and `schema --op propose` describes it only as a one-line comment. `propose --field-provenance` accepted both `sources: ["K05 p.9-10 (D-01)"]` (used by `process_capture`, `hse_controls`) and `sources: [{"document": "K23", "page": 22, "ref": "..."}]` (used by `pipeline_transport`), and mixed `competing[]` shapes (`string[]` vs `{value, source}[]`), all passing `validate --strict` with 0 warnings.
- **Impact:** Multi-agent stores accumulate incompatible provenance shapes that break downstream parsers and renderers.
- **Recommended v1.5 fix:** Publish the exact JSON Schema for `field_provenance` in `schema --event entity.created|entity.revised|decision.recorded` and `schema --op propose`, and enforce one canonical item schema for `sources[]` (`{doc/document, page?, ref?}`) and `competing[]` (`{value, sources, note?}`).

### F-11 (P1): `delta` Lacks Event Attribution & Key Diffs, and Payloads Explode (~40 KB)
- **Observed (all 4 roles):** `delta --since evt-0066` returned **40,595 bytes (1,446 lines)** for 18 events (and **38,402 bytes** for 26 events in Round 2) because it inlines the entire `field_provenance` map of every changed entity. At the same time, `changed_entities[]` omits `event_id`, `role`, `actor`, `rationale`, and which `data` keys/values actually changed — forcing N+1 `sot.py read` calls to review teammates' changes (e.g., `hse_controls` reviewing `offshore_storage`'s BHP assumption).
- **Recommended v1.5 fix:** Make `delta` return compact per-entity summaries by default (`{id, version, last_event_id, role, actor, rationale, changed_fields, assumed_or_conflicted_values}`) and put full `field_provenance` behind `--full-provenance`.

### F-12 (P1): Legacy Key Deletion / Unset Semantics on `entity.revised` Are Undocumented
- **Observed (`pipeline_transport`, `hse_controls`, `process_capture`):** `entity.revised` performs an RFC 7396 merge, leaving legacy v1.3 `_provenance` blobs inside `data` alongside v1.4 `field_provenance` (bloating `context-pack` and `delta`). Passing `{"_provenance": null}` deletes the key (`evt-0107`), but neither `schema --event entity.revised` nor `propose --help` documents null-tombstone deletion or an `--unset-keys` flag.
- **Recommended v1.5 fix:** Document null-tombstone deletion in `schema --event entity.revised` and add `--unset <key>` on `propose`.

### F-13 (P1): `view assumptions` Ignores v1.4 `field_provenance` and Rejects `-s @head`
- **Observed (`hse_controls`):**
  - `view assumptions --format markdown` → `rc=2` (`a named input set is required`), ignoring `manifest.default_input_set`.
  - `view assumptions -s @head --format markdown` → `rc=2` (`unknown input set '@head'`).
  - `view assumptions -s feed-baseline --format markdown` → returned only 1 item (`project.white_rose_ccs`), ignoring all 17 `kind: "assumed"` fields in `field_provenance`.
- **Recommended v1.5 fix:** Default `view` to `manifest.default_input_set` (and accept `-s @head`), and upgrade the `assumptions` renderer to aggregate all `field_provenance` entries with `kind in ("assumed", "conflicted")` across active entities.

### F-14 (P1): `context-pack` Still Silently Truncates `subject_record.data` Keys Without a Truncation Flag
- **Observed (`process_capture`):** `context-pack stream.s01_drax_out --role process_capture --json` returned 3,937 B (~985 tokens, well under the 2,000-token budget) and listed all 15 keys in `provenance_tags`, yet silently dropped the last 3 alphabetical keys from `subject_record.data` (`temp_c`, `turndown_min_mass_flow_kgh`, `volumetric_flow_m3h`) with no `truncated: true` or `truncated_fields` indicator. (At `--budget 800` on `barm_pumps_pu33001`, `truncated_fields` *was* emitted — so the bug is specific to the 12-key cap in summary/default mode.)
- **Recommended v1.5 fix:** Remove the silent 12-key cap when well under budget, and guarantee `truncated_fields` is populated whenever *any* key is omitted from `subject_record.data`.

### F-15 (P1): `require_field_provenance: true` Breaks Validation Retroactively on Structural Keys & Untouched Legacy Entities
- **Observed (Synthesis Pass):** Enabling `require_field_provenance: true` in `manifest.json` caused `validate --strict` to fail with **113 errors across 34 entities** (mostly structural/metadata keys like `from_station`, `wr_id`, `severity`, `summary`, `description`, and 6 untouched v1.3-seeded entities), even though `protect_sourced_fields: "require_decision_ref"` alone passed `validate --strict` cleanly and both guards worked as intended in dry-run `simulate`.
- **Recommended v1.5 fix:** Support `"require_field_provenance": "on_write"` (enforce on new/changed fields without breaking legacy history) and/or `provenance_exempt_kinds` / `provenance_exempt_keys` in `manifest.json`.

---

## P2 — CLI, Schema & Ergonomic Friction

### F-16 (P2): Inconsistent `--role` Support Across Read-Only Commands
- **Observed (`pipeline_transport`, `hse_controls`):** `validate --strict --role <r>` and `schema --role <r>` exit `rc=2` (`unrecognized arguments: --role`), breaking role-scoped agents instructed to always pass `--role`.
- **Fix:** Accept `--role` uniformly across all subcommands.

### F-17 (P2): No Dedicated `issues` List/Filter Subcommand & Singular `lease` Discovery Friction
- **Observed (all 4 roles):** `sot.py issues` and `sot.py leases` both exit `rc=2`. Agents must parse `discover` or `delta` to list open issues, and `lease --list` is singular.
- **Fix:** Add `sot.py issues [--state open|resolved] [--affects <id>]` and alias `leases` → `lease --list`.

### F-18 (P2): `evidence[].kind` Enum Lacks `issue`
- **Observed (`offshore_storage`):** Citing `--evidence "issue:issue.wr80_offshore_hydrotest_d19_gap"` failed with `rc=2` (`schema_validation_failed`), forcing fallback to `entity:issue.<id>`.
- **Fix:** Add `"issue"` to the `evidence[].kind` enum in `event.schema.json` and `simulate.schema.json`.

### F-19 (P2): Stale `store/schemas/*.json` in Upgraded Stores & Redundant `--data` on Provenance-Only Revisions
- **Observed (`pipeline_transport`, `hse_controls`):** v1.3-initialized stores keep stale `store/schemas/{entity,event}.schema.json` without `field_provenance`, and `propose --type entity.revised` requires non-empty `--data` even when only attaching `--field-provenance`.
- **Fix:** Add `sot.py upgrade-schemas` (or warn in `validate` on schema version drift) and allow `--data '{}'` / omitted `--data` when `--field-provenance` is supplied.

---

## Prioritized v1.5 Recommendations

1. **P1 — Canonical `field_provenance` schema & docs** (F-10): enforce one `sources[]` & `competing[]` shape and expose it in `schema --op propose` / `schema --event entity.*`.
2. **P1 — Compact, attributed `delta`** (F-11): add `last_event_id`, `role`, `actor`, `rationale`, `changed_fields`, and move full `field_provenance` behind `--full-provenance`.
3. **P1 — Incremental `require_field_provenance` guard** (F-15): add `"on_write"` mode and `provenance_exempt_kinds`/`keys` so existing stores can enable guards without failing `validate --strict` on metadata keys.
4. **P1 — Fix `view assumptions` & `context-pack` silent key drop** (F-13, F-14): aggregate `field_provenance` `assumed`/`conflicted` across `@head`, and never drop `subject_record.data` keys without setting `truncated_fields`.
5. **P1 — Document & expose key deletion** (F-12): document null-tombstone merge and add `--unset` on `propose`.
6. **P2 — CLI polish** (F-16–F-19): accept `--role` everywhere, add `issues` list/filter subcommand, add `"issue"` to `evidence[].kind`, allow provenance-only `entity.revised`, and add schema-upgrade support.
