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
