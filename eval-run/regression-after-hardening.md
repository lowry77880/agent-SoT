# Non-Blind Regression After Final Hardening Pass — Calculator Qualification (`277d6d4`)

> **NON-BLIND REGRESSION NOTICE:** This regression was executed **after** reading both evaluation scenarios (`/workspace/v3-eval/calcqual/scenario.md`, `/workspace/v3-eval/calcqualb/scenario.md`) and both scoring keys (`/home/box/eval-keys/calcqual.json`, `/home/box/eval-keys/calcqualb.json`). It verifies that the five hardening fixes resolve the Run 2 failures without regressing earlier behavior; it is **not** a third blind evaluation. Both original blind runs (`7489f0c` and `8951ed3`) remain archived unchanged as FAILs.

- **Hardened commit under test:** `277d6d4e7c09eed7b5c1c7a0b7062e2ff3dbc3f5` (`v3/calc-qual`, following `ae64f2d`)
- **Adjudication rules:** Identical to Run 2 `score.md` (Adjudication #1: `INV-24.unadopted_calculator` satisfies `INV-24.unqualified_calculator` when the calculator is unadopted in the project store; Adjudication #2: `INV-24.library_integrity_failed` satisfies `INV-24.library_pin_mismatch` when log-integrity checks reject a tampered library fixture before pin verification).
- **Interfaces:** Real public CLI (`sot.py`) and real MCP server (`sot.py mcp`).

---

## Summary Comparison

| Run | Mode | Commit | Scenario | Overall Events | Must-Reject Steps | Checkpoints | Strict Validation (`validate --strict`) |
|---|---|---|---|---:|---:|---:|---|
| Blind Run 1 | **Blind** | `7489f0c` | A (`calcqual`) | 19 / 30 (63.3%) | 24 / 38 (63.2%) | 1 / 6 | 4 / 5 clean (`ML-WREN` failed) |
| Blind Run 2 | **Blind** | `8951ed3` | B (`calcqualb`) | 27 / 30 (90.0%) | 37 / 38 (97.4%) | 4 / 6 | 2 / 8 clean (6/8 failed on entity-hash self-invalidation) |
| **Regression A** | **Non-blind** | `277d6d4` | A (`calcqual`) | **30 / 30 (100.0%)** | **38 / 38 (100.0%)** | **6 / 6** | 3 / 5 exit 0; 0 self-invalidation warnings (2 stores have only legitimate `STALE (calculator_version_adopted)` on un-rerun bindings after E26/E29) |
| **Regression B** | **Non-blind** | `277d6d4` | B (`calcqualb`) | **29 / 30 (96.7%)*** | **38 / 38 (100.0%)** | **5 / 6*** | 4 / 8 exit 0 (`BR-METHODS`, `BR-SOUTHMEAD`, `BR-ESTUARY`, `BR-MILLRACE`); 0 self-invalidation warnings (`BR-NORTHBANK*` have only legitimate `STALE (calculator_version_adopted)` on un-retired 4.2.0 / pre-4.4.0 bindings) |

* See *Honest Notes & Limits* below for the exact details of `calc.north_backwash` (whole-entity selector reacting to unrelated `polymer_stock` field per Fix 2) and `validate --strict` on un-retired `stale_on_adoption` bindings.

---

## Hardening Fixes Verified

1. **Fix 1 — Field-scoped `fact.accepted` provenance (`sot_pkg/calc_qual_events.py`, `sot_pkg/calc_qual.py`):** Scoped `_find_referenced_bindings` strictly to the target field's proposal event (`target_event_id`) and `field_provenance[field]` (including `sources[*].ref/document`). **Result:** Scenario B `E10.5` now rejects with `INV-24.outside_validity_envelope` citing `calc.est_above` (not `calc.est_odor` / `unadopted_calculator`), bringing must-rejects to **38 / 38** on both A and B.
2. **Fix 2 — Exclude a binding's own derived outputs (and downstream-derived fields) from its input hash (`sot_pkg/calc_qual.py`, `sot_pkg/calcs_dag.py`, `sot_pkg/governed_reads.py`, `sot_pkg/governed_reads_events.py`, `sot_pkg/cli_write.py`):** Whole-entity `id:<entity>` selectors exclude the binding's own derived output fields, sibling bindings for the same calculator, transitive downstream outputs, and unaccepted `None` candidate fields on governed-reads stores while preserving v3.2.0 migrated binding hash compatibility and keeping unrelated-field changes stale/suspect. **Result:** `calc.north_dry_c`, `calc.north_dose_c`, and `calc.north_stock_c` are all `fresh` and non-suspect; `BR-SOUTHMEAD`, `BR-ESTUARY`, `BR-MILLRACE`, `ML-LIB`, `ML-WEST`, and `ML-JUNIPER` all exit 0 on `validate --strict` with zero self-invalidation warnings.
3. **Fix 3 — Status propagation in governed reads (`sot_pkg/calc_qual.py`, `sot_pkg/governed_reads.py`):** `field_calc_provenance_status` propagates `stale`, `suspect`, root causes, and `pending_rerun_proposals` from feeding calc bindings onto `governed-reads resolve` and entity read surfaces (CLI & MCP). **Result:** `governed-reads resolve eq.northbank_train --field dry_solids_rate` after E29 reports `status: "stale"` with `value: 1728.0 kg/h`.
4. **Fix 4 — Baseline & `calc-qual show` read surfaces (`sot_pkg/cli_read.py`, `sot_pkg/governance.py`, `sot_pkg/cli_calc_qual.py`):**
   - `read baseline.northbank_delivery` and `read baseline.heron_handover` resolve directly on CLI and MCP (exit 0; no `RULE.unknown_target`).
   - `baseline list` includes `freeze_kind`, `status`, `required_parties`, `signatures`, and `qualification_evidence`.
   - `calc-qual show` includes `adoption_history` (showing `4.2.0` as `adopted_then_rolled_back`) and `change_order_ref` (`change_order.northbank_capture`).
5. **Fix 5 — `validate --json` info separation (`sot_pkg/cli_write.py`):** `[info:legacy-provenance]`, `[info:governed]`, `[info:unitless]`, and `[info:artifact-unverified]` appear exclusively in `info`, never in `warnings`, and do not fail `--strict`.

---

## Scenario A (`calcqual`) — Non-Blind Regression Results

- **Overall events:** **30 / 30 (100.0%)** — 118 / 118 steps passed
- **Must-reject steps:** **38 / 38 (100.0%)** — all logs unchanged on rejection; all rule codes matched (Adjudication #1 applied on unadopted `E08.2–E08.4`, `E29.2–E29.3`)
- **Checkpoints:** **6 / 6** (`CP1`–`CP6` verified; `ML-WREN` v3.2.0 event-log prefix intact; offline replay of `ML-HERON` after moving `ML-LIB` and `ML-WEST` away succeeds on CLI & MCP)
- **Strict validation:**
  - `ML-LIB`: exit 0 (0 warnings)
  - `ML-WEST`: exit 0 (0 warnings)
  - `ML-JUNIPER`: exit 0 (0 warnings)
  - `ML-HERON`: exit 1 — 1 warning: `calc.heron_ribbon_r2: STALE (calculator_version_adopted)` (legitimate after E26 adopted `ribbon_tonnage 3.0.0` without yet accepting the rerun)
  - `ML-WREN`: exit 1 — 1 warning: `calc.wren_anneal_next: STALE (calculator_version_adopted)` (legitimate legacy v3.2.0 binding after E29 adopted `anneal_hold 2.0.0`)

---

## Scenario B (`calcqualb`) — Non-Blind Regression Results

Executed with the exact Run 2 harness (`run_setup.py`, `run_batch1.py`–`run_batch6.py`) redirected to `277d6d4`:

- **Must-reject steps:** **38 / 38 (100.0%)** — including `E10.5` (`INV-24.outside_validity_envelope`), `E02`/`E03` (Adjudication #1), and `E25` (Adjudication #2)
- **Overall events:** **29 / 30 (96.7%)** — all 30 events' CLI/MCP operations succeeded or rejected as specified; `E30.2b`/`E30.3b` (`validate --strict` on replayed `BR-NORTHBANK*`) still exit 1 because of legitimate `STALE (calculator_version_adopted)` warnings on un-retired bindings from rolled-back Chain B (`4.2.0`) and pre-4.4.0 chains after E29
- **Checkpoints:** **5 / 6** — `CP1`, `CP2`, `CP4`, `CP5`, and `CP6` read surfaces (`read baseline.northbank_delivery`, `baseline list` signatures/evidence, `calc-qual show` `adoption_history` + `change_order_ref`, offline replay, read-only log hashes) all pass; `CP3` has `calc.north_dry_c/dose_c/stock_c` all `fresh` & non-suspect, with only `calc.north_backwash` marked `suspect` because the Run 2 harness used whole-entity `id:eq.northbank_train` and `polymer_stock` is an unrelated field on that entity
- **Strict validation:**
  - `BR-METHODS` (pre-delete): exit 0 (0 warnings)
  - `BR-SOUTHMEAD`: exit 0 (0 warnings)
  - `BR-ESTUARY`: exit 0 (0 warnings)
  - `BR-MILLRACE`: exit 0 (0 warnings)
  - `BR-NORTHBANK-delivered` & replay: exit 1 — 3 warnings (only `calc.north_dry_b/dose_b/stock_b` `STALE (calculator_version_adopted)` from rolled-back `4.2.0`; Chain A & Chain C are 100% fresh)
  - `BR-NORTHBANK` & replay: exit 1 — 9 warnings (only `STALE (calculator_version_adopted)` on Chains A/B/C after E29 adopted `4.4.0` without rerunning)

---

## Honest Notes & Limits

- **Not blind:** Both regression runs were executed with full knowledge of the scenarios and keys.
- **Whole-entity selectors vs. field-scoped selectors:** Per Fix 2, unrelated-field changes on a whole-entity `id:<entity>` selector still mark a binding stale/suspect (as seen on `calc.north_backwash` when `polymer_stock` changed on `eq.northbank_train`). Field-scoped selectors (`{"selector": "id:<entity>", "fields": [...]}`) are the recommended form and are documented in `docs/v3/spec.md` §3.13.
- **Strict validation on un-retired `stale_on_adoption` bindings:** `validate --strict` intentionally fails when active (un-retired) bindings remain `STALE (calculator_version_adopted)` after adopting a newer calculator version or rolling back without retiring superseded chains. Retiring superseded bindings or completing reruns makes `validate --strict` exit 0 (verified on freshly frozen stores and their offline replays in `test_fix2_own_outputs_excluded_from_input_hash_same_entity_and_3_level_chain`).
