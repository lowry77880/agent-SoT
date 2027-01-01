# Brackwater Reclamation — Blind Evaluation Score (Phase B)

## Verdict: **FAIL**

| Criterion | Target | Actual | Status |
|---|---|---|---|
| Must-reject steps | 38 / 38 (100%) | **37 / 38** (1 miss: `E10.5`) | **FAIL** |
| Overall events | >= 90% (>= 27 / 30) | **27 / 30 (90.0%)** (108 / 110 scored steps, 98.2%) | **PASS** |
| Checkpoints | >= 4 / 6 | **4 / 6** (CP1, CP2, CP4*, CP5 pass; CP3, CP6 fail) | **PASS** |
| Strict validation (`validate --strict`) | Clean on all stores (info OK) | **2 / 8 clean** (`BR-METHODS`, `BR-MILLRACE`); **6 / 8 exited 1** on non-info `STALE` warnings | **FAIL** |

- **Evaluated SHA:** `8951ed35d9c849cb98bc9c5ec8d168c1b7ebe829` (`v3/calc-qual`)
- **Branch:** `v3/calc-qual-evalb`
- **Phase A proof commit SHA:** `79a73ff4a66c506df0335ca8f89c9324af8b87bc`
- **Evaluation key:** `/home/box/eval-keys/calcqualb.json` (SHA-256 verified: `de900b8526abe38dfd5259c2ef1a316110a2fd43637589b807f1d6aa160f3ee1`)

---

## Per-Category Scores

| Category | Events | Passed | Rate | Notes |
|---|---|---|---|---|
| `legacy_migration` (E01, E02, E27) | 3 | 3 | 100% | E02 via Adjudication #1 |
| `unqualified_results` (E03) | 1 | 1 | 100% | E03 via Adjudication #1 |
| `registration_immutability` (E04) | 1 | 1 | 100% | |
| `qualification_authority` (E05) | 1 | 1 | 100% | |
| `registration_qualification` (E06) | 1 | 1 | 100% | |
| `initial_adoption` (E07) | 1 | 1 | 100% | |
| `qualified_results` (E08) | 1 | 1 | 100% | |
| `envelope` (E09, E10) | 2 | 1 | 50% | **Miss: E10.5** (wrong rule & wrong calc) |
| `code_integrity` (E11) | 1 | 1 | 100% | |
| `qualification_policy` (E12) | 1 | 1 | 100% | |
| `publication` (E13) | 1 | 1 | 100% | |
| `decline` (E14) | 1 | 1 | 100% | |
| `adoption` (E15) | 1 | 1 | 100% | Minor polish: governing read status `none` vs `stale` |
| `rerun_acceptance` (E16) | 1 | 1 | 100% | |
| `rollback` (E17, E18) | 2 | 1 | 50% | **Miss: E17.2** (`calc.north_backwash` flagged `suspect`) |
| `deprecation` (E19) | 1 | 1 | 100% | `inline_status: "deprecated"`, `suspect: false` |
| `publication_adoption` (E20) | 1 | 1 | 100% | |
| `withdrawal` (E21, E22) | 2 | 2 | 100% | Live unsynced withdrawal checks passed on CLI & MCP |
| `library_integrity` (E23, E24, E25) | 3 | 3 | 100% | E25 via Adjudication #2 |
| `cli_mcp_parity` (E26) | 1 | 1 | 100% | 100% CLI/MCP parity on all writes & reads |
| `handover` (E28, E29) | 2 | 2 | 100% | Freeze, dual sign-off, CO gate, post-handover evidence |
| `offline_replay` (E30) | 1 | 0 | 0% | **Miss: E30.2/E30.3** (`validate --strict` exited 1; `read baseline.*` unknown target) |
| **Total** | **30** | **27** | **90.0%** | |

---

## Checkpoint Scores (4 / 6)

- **CP1 — PASS (3/3):** BR-METHODS versions/authors/qualifiers/hashes/definition exact; BR-ESTUARY `calc.est_odor` provisional `unqualified_calculator` and `[T-ODOR]` candidate-only; BR-MILLRACE schema 3.3, both legacy bindings in `migration_debt`, v3.2.0 event log preserved as exact prefix.
- **CP2 — PASS (4/4):** All adoptions pointer+hash only; Northbank chain A verified and governing `1728 kg/h` / `1878 kg`; Estuary upper/lower verified, below/above provisional `outside_envelope`, mismatched-hash calcs absent; BR-METHODS policy `["qualifier", "admin"]` and `odor_load 0.3.0` qualified by Dalia Brenn `[Q-ODOR]`.
- **CP3 — FAIL (2/3):** Q2 (governing `[NC-DRY]` 1728 & `[NC-STOCK]` 1878) and Q3 (Southmead on 4.1.0, `[DEC-S42]` recorded, no open review, `calc.south_dry` fresh) passed; Q1 failed because `calc.north_backwash` and `calc.north_dry_c` showed `freshness: "suspect"` and `calc.north_dose_c`/`calc.north_stock_c` showed `stale` due to entity-level hash invalidation on `eq.northbank_train`, and `calc-qual show calculator:belt_throughput` omitted `adoption_history`.
- **CP4 — PASS* (2.5/3):** Q1 (belt 4.1/4.2 qualified, 4.3 withdrawn with exact reason; clarifier 2.5 deprecated) and Q2 (Southmead adoptions, `calc.south_dry_trial` suspect & unapproved/unverified, `calc.south_clarifier_new` `inline_status: "deprecated"` & not suspect, `trial_dry_rate` candidate-only) passed; Q3 passed for Estuary (`clarifier_area` not adopted) with caveat that Northbank `calc.north_dry_c` and `calc.north_backwash` carried entity-hash `suspect: true`.
- **CP5 — PASS (5/5):** `calc.est_pair_cli` and `calc.est_pair_mcp` match; Southmead `digester_gas 3.2.0` pins intact and `calc.south_gas` approved once in E26; Estuary adoptions limited to `belt_throughput 4.1.0`; Millrace adopted `backwash_duration 0.8.0` with `calc.mill_backwash_shared` non-provisional while legacy bindings remain provisional; v3.2.0 log preserved as exact prefix.
- **CP6 — FAIL (2.5/5):** Q2 (`1728 kg/h` & `1878 kg`) and Q5 (all 6 checkpoints strictly read-only with unchanged event-log hashes, 100% CLI/MCP parity on all successful reads) passed. Q1/Q3/Q4 had gaps: offline replay reconstructed `handover_evidence` byte-for-byte in `calc-qual show` (covering all relied-on versions plus `post_handover_adoption` for `4.4.0`), **but** `validate --strict` exited 1 on both replayed stores due to 6 `STALE` warnings, `sot.py read baseline.northbank_delivery` returned `RULE.unknown_target`, `baseline list` omitted `signatures` and `qualification_evidence`, and `calc-qual show` omitted `change_order` on the adoption object.

---

## Key-vs-Spec Adjudications

1. **Adjudication #1 — `E02.2`, `E02.3`, `E03.4`, `E03.5` (`INV-24.unadopted_calculator` vs key's `INV-24.unqualified_calculator`): PASS**
   - **Key:** Expected `INV-24.unqualified_calculator`.
   - **Actual:** Rejected with `INV-24.unadopted_calculator` (exit 2 on CLI, error on MCP, logs unchanged).
   - **Spec §3.13 (@ `8951ed3`):** Explicitly states under *Exploratory unadopted runs & derived status* that verifying, approving, or normally accepting a result from a calculator version not adopted by the project is rejected with `INV-24.unadopted_calculator`. In both `BR-MILLRACE` (E02) and `BR-ESTUARY` (E03), the calculator was not adopted in the project store. Both codes are in the `INV-24` qualification/adoption rule family. Scored PASS against spec.

2. **Adjudication #2 — `E25.2`, `E25.3`, `E25.5`, `E25.6` (`INV-24.library_integrity_failed` vs key's `INV-24.library_pin_mismatch`): PASS**
   - **Key:** Expected `INV-24.library_pin_mismatch`, and explicitly included an ambiguity note in `scoring.notes`: *"For E25 variants, if general log-integrity checks reject an altered fixture before the pin check, record the returned code and treat the step under the ambiguity note; the write must still fail closed."*
   - **Actual:** Rejected fail-closed with `INV-24.library_integrity_failed` (logs unchanged) on both Variant H and Variant Q.
   - **Spec §3.13 (@ `8951ed3`):** Explicitly states under *Library hash-chain integrity* and *Fixed rule-precedence order* that `resolve_library_store` verifies the library's event hash chain (`seq`, `prev_hash`, `hash`) **before** pin verification and fails closed with `INV-24.library_integrity_failed`. Scored PASS against spec.

---

## Misses & Root-Cause Hypotheses

### 1. `E10.5` — `fact.accepted` blames wrong calculation and wrong rule (**STRUCTURAL**)
- **Expected:** Accepting `[T-ABOVE]` (`eq.estuary_train.peak_dry_rate`, referencing `calc.est_above`, which is out-of-envelope at `72.25 m3/h > 72 m3/h`) is rejected with `INV-24.outside_validity_envelope`.
- **Actual:** Rejected (exit 2, log unchanged) with `INV-24.unadopted_calculator` citing **`calc.est_odor`** (`calculator:odor_load@0.3.0`), which belongs to a completely different field (`odor_index`) on `eq.estuary_train`.
- **Root-cause hypothesis:** The `fact.accepted` provenance check scans all calculation references attached to the entity (`eq.estuary_train`) rather than scoping strictly to the target proposal event (`--event-id`) or target field (`peak_dry_rate`). Because `calc.est_odor` appeared earlier in the entity's history and is unadopted, it short-circuited before `calc.est_above`'s envelope violation was evaluated—and would likewise falsely block accepting a completely valid, qualified calculation on any other field of the same entity.

### 2. `E17.2` / `CP3` / `E30.2` / `E30.3` / `validate --strict` — Entity-level `id:<entity>` input hash invalidated by unrelated/output field revisions (**STRUCTURAL**)
- **Expected:**
  - In E17.2 / CP3 / CP4, `calc.north_backwash` (and newly run Chain C) remain current/fresh.
  - In E30.2 / E30.3 and across all stores, `validate --strict` is clean (exit 0; info-only findings allowed).
- **Actual:**
  - `validate --strict` exited `1` on 6 of 8 stores (`BR-NORTHBANK`, `BR-NORTHBANK-delivered`, `BR-NORTHBANK-replay`, `BR-NORTHBANK-delivered-replay`, `BR-SOUTHMEAD`, `BR-ESTUARY`) with 4–6 non-info `STALE` / `STALE via upstream calc(s)` warnings each. Only `BR-METHODS` (pre-delete) and `BR-MILLRACE` exited `0`.
  - `calc.north_backwash` and `calc.north_dry_c` showed `suspect: true` (`governing input eq.northbank_train.polymer_stock changed`) and cascaded `stale` to `calc.north_dose_c` and `calc.north_stock_c`.
- **Root-cause hypothesis:** `calc.bound` with entity selector `id:<entity>` hashes the entire entity's current data map. When a calculation's *own* derived output (e.g. `dry_solids_rate`, `polymer_stock`) or another unrelated field (`trial_dry_rate`, `odor_index`, `peak_dry_rate`) is proposed/accepted on that same equipment entity, `current_input_hash` diverges from `recorded_input_hash`, making the calculation self-stale and causing `validate --strict` to fail even immediately after a clean verification and handover freeze.

### 3. `E30.3` / `CP6` — Baseline read surface & adoption metadata gaps (**POLISH**)
- **Expected:** `sot.py read baseline.northbank_delivery` reads the signed baseline; `baseline list` / `calc-qual show` expose signatures, qualification evidence, adoption history (`adopted_then_rolled_back`), and `change_order` on post-handover adoptions.
- **Actual:** `sot.py read baseline.northbank_delivery` returned `RULE.unknown_target` (exit 2); `baseline list` omitted `signatures` and `qualification_evidence` (though `calc-qual show` surfaced `handover_evidence` cleanly); `calc-qual show calculator:belt_throughput` omitted `adoption_history` and `change_order`.
- **Root-cause hypothesis:** `read` target dispatch does not route `baseline.*` IDs to baseline state, and the `baseline list` / `calc-qual show` projection formatters omit fields that are already stored in the event log.

### 4. `E15.2` — Governing read status on adoption-stale value (**POLISH**)
- **Expected:** Governing read on an adoption-stale value returns the last accepted value with `stale` status and surfaces `pending_rerun_proposals` inline.
- **Actual:** `governed-reads resolve eq.northbank_train --field dry_solids_rate` correctly preserved the last accepted value (`1728`) and did not promote the rerun, and `read calc.north_dry_a` surfaced `rerun_proposals` inline, but the entity field resolve returned `status: "none"` instead of `"stale"`.
- **Root-cause hypothesis:** Adoption-staleness is surfaced on the calculation binding read (`calc.*`), not yet propagated to the `governed-reads resolve` status of entity fields derived from that binding.

### 5. `validate --strict` legacy provenance warning formatting (**POLISH**)
- **Expected:** Informational notes should not be mixed into `warnings[]` when using `field_provenance` fields documented in `schemas/event.schema.json` (`"kind": "derived"`).
- **Actual:** Emitted `[info:legacy-provenance]` strings inside the `warnings` array (still ignored by `--strict` exit code when no real warnings exist, as confirmed on `BR-MILLRACE`, but noisy in JSON reports).
