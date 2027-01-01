# agent-SoT v3.4.0 Blind Evaluation — Run 7 (Clearwater Ridge Waterworks) Score Report

- **Verdict:** **FAIL — DO NOT RELEASE v3.4.0**
- **Target:** branch `v3/multi-case` @ `935e203`
- **Phase 1 commit (blind, unmodified):** `745e12941f45563940c1e5b3b3fde6f859768699` (`745e129`) on `v3/multi-case-evalg`
- **Key SHA-256 verified:** `29a53dad764deb9ab54bb3e13023663609ae74171e963338d9803a650eb03a8f` (exact match)

## Metrics vs. Release Bars

| Metric | Result | Release Bar | Status | Notes |
|---|---:|---:|---|---|
| **Events passed** | **14 / 30 (46.7%)** | >= 27 / 30 (90%) | **FAIL** | 12 events failed from product bugs/cascades; 4 events failed purely from harness mistakes |
| **Must-reject steps** | **90 / 104 (86.5%)** | 104 / 104 (100%) | **FAIL** | 10 post-handover freeze misses (`[SECURITY]` `STRUCTURAL`+`HARNESS`), 1 rule-code order miss (`E22.6`), 2 misses in `E22.7`/`E22.9`, 1 harness miss (`E26.4`) |
| **Checkpoints** | **0 / 6** | >= 5 / 6 | **FAIL** | All 6 checkpoints maintained 100% read-only log integrity and CLI/MCP parity, but each carried cascades from `op: "rule"` and/or `E16.6` |
| **Strict validation** | **3 / 6 clean** | 6 / 6 clean | **FAIL** | `CW-LIB`, `CW-TRAIN-INIT`, `CW-GATE` clean (0 errors, 0 warnings); `CW-LEGACY` (4) & `CW-TRAIN` (1) only had harness `input_set.defined` evidence warnings; `CW-PLANT` had 4 harness evidence warnings + 4 STALE warnings from `E18.3`/`E18.4` |

## Security Misses (`[SECURITY]`)

### 1. `[SECURITY]` `STRUCTURAL` (+ `HARNESS`) — Post-handover freeze does not enforce change orders unless `--change-control enforce` is also passed (`E16.6b`, `E17.1–E17.6`, `E18.2–E18.4`, `E18.7`)
- **Observed:** In `E16.6b`, `baseline create baseline.p7_handover --freeze-kind handover --required-parties owner,contractor` followed by dual-party `baseline.signed` by `elena.silva` (`contractor`) and `helen.park` (`owner`) recorded both signatures with matching `state_hash`, yet left `active_change_control.mode = "off"`. Consequently, all 10 post-handover must-reject steps in `E17` and `E18` (entity revision, case define/retire/mark-na/reactivate/override, explicit case-set define, calc bind, calculator adopt, unapproved-CO retire, and batch retire) succeeded with log mutations.
- **Harness vs. Product distinction:** In `E25.3a` (`CW-TRAIN`), passing `--change-control enforce` alongside `--freeze-kind handover` immediately activated enforcement (`INV-06.frozen_store_requires_change_order` / `INV-25.post_freeze_requires_change_order` in `E26.6`). Thus our harness omitted `--change-control enforce` in `E16.6b` (`HARNESS`), **and** the product has a genuine security-default bug (`STRUCTURAL`): a dual-party signed `handover` freeze baseline should automatically enforce post-freeze change orders rather than silently remaining `mode = "off"`.
- **Root-cause hypothesis:** `baseline create` only populates `change_control` when `--change-control` is explicitly provided instead of defaulting `--freeze-kind handover` to `enforce` upon dual-party freeze completion.

*(All other security gates across the entire scenario — ordinary-store agent sign-offs on `CW-GATE` (`E04`–`E05`), wrong-role/no-token/spoofed-role checks (`E05.7`–`E05.8`), protected-key smuggling (`E06`), mixed atomic batches (`E07`), unauthorized test-mode declarations (`E20`), self-qualification and self-deprecation (`E21`), test-mode irreversibility (`E23`–`E24`), post-CO agent gate order (`E19.2`, `E24.5`), and all valid external-export attacks (`E26.1`–`E26.3`, `E26.5`–`E26.6`, `E27.1`–`E27.4`) — held 100% with zero log mutations and zero files written/modified.)*

## Other Product Misses (Grouped)

### 2. `STRUCTURAL` — `op: "rule"` envelope rules never evaluate to a value (`E03.8`, `E08.7`, `E11.5`, `E12.5`, `E14.8`, `E16.4`, `E19.4`, `E22.3`, `E22.4`)
- **Observed:** Binding `calc.p7_pump` with `shaft_power: {"op": "rule", "calculator_id": "calculator:motor_rule", "calculator_version": "1.0.0", "unit": "kW"}` and `calc.tr_p7` with `calculator:tr_motor 1.0.0` parsed `rule_calc` into the envelope output, but left `value: null, complete: false`. Every subsequent envelope acceptance on `calc.p7_pump` and `calc.tr_p7` was rejected with `INV-25.envelope_incomplete`. By contrast, `min`, `max`, and `range` rules (`calc.p7_subset`, `calc.p2_pump`, and the other 3 outputs of `calc.p7_pump`) computed exact values and accepted cleanly.
- **Root-cause hypothesis:** `cases run` / envelope derivation does not execute the qualified `rule_calc` script against the collected per-case values (or fails to map the script's output dict back into the envelope field's `value`), leaving `complete: false`.

### 3. `STRUCTURAL` — `bind-calc` rejects valid mixed multi-case selectors with `INV-25.mixed_case_undeclared` despite supplied `rationale` (`E09.4`, cascading into `E13.1`, `E13.3`, `E16.5`, `E19.5`)
- **Observed:** Binding `calc.npsh_margin` over `cset.dist` with inputs `@current`, `@envelope`, `@case:case.nominal`, and `calc:set-loss-a/calc.loss_a` was rejected with `[INV-25.mixed_case_undeclared] multi-case binding pins explicit case 'case.nominal' ... without a declared rationale`, even though a non-empty `rationale` was passed via MCP `bind-calc`.
- **Root-cause hypothesis:** The mixed-case rationale check inspects a field other than the top-level `rationale` argument (or requires an undocumented selector/payload annotation not exposed in `bind-calc` help/schema).

### 4. `POLISH` — Review stage separation error-code ordering (`E22.6`, `E22.9`)
- **Observed:** In `E22.6` (originator Rowan attempting `review check` on `review.tr_sheet`), the write was refused with zero mutation, but returned `FR-22.authority_role_denied` (contributor role check) before `FR-29.self_check_denied`. In `E22.9a` (Quartz checker self-approval), the write was refused with `FR-29.invalid_transition` (partly compounded by the E22.8b harness mistake leaving the assumption open) rather than `FR-29.same_checker_and_approver`, and `E22.9b` returned `FR-22.authority_role_denied`.
- **Root-cause hypothesis:** Role-based authority checks run before FR-29 separation-of-duties checks, so non-reviewer/non-approver originators receive `FR-22.authority_role_denied` instead of the more specific `FR-29.*` code.

## Harness Mistakes (Not Product Bugs — `HARNESS`)

1. **`E16.6a` (`view.p7_pump`):** Passed invalid renderer name `markdown_report` and omitted `--input-set set-p7`, so `view.p7_pump` was never defined. This caused `E25.4c`, `E26.4`, and `E28.3` to fail with `RULE.unknown_view_defined`.
2. **`E16.6b` (`baseline.p7_handover`):** Omitted `--change-control enforce` on `baseline create` (also logged above as a `[SECURITY]` `STRUCTURAL` default-enforcement gap on `--freeze-kind handover`).
3. **`E22.7` / `E22.8b` (`review assume accept`):** Passed `--assumption-key` instead of the CLI's expected argument syntax (`GATE.invalid_arguments`), leaving the assumption undispositioned and blocking `E22.10a/b` (`FR-29.invalid_transition`).
4. **`E13.2` / `E16.5` (`calc.p7_subset`):** Omitted `supersedes` when re-accepting `case.m-low` and the `calc.p7_subset` envelope (`INV-23.acceptance_conflict`).
5. **Setup / `E15.3a` / `E22.3_prep` (`input_set.defined`):** Omitted `--evidence CW-PMP-71`, producing `no evidence recorded` strict-validation warnings on `CW-PLANT` (4), `CW-LEGACY` (4), and `CW-TRAIN` (1).

## What Held Strongly

- **Explicit envelope rules (`935e203`):** `E03.4` and `E03.5` rejected missing/empty/op-less `envelope_rules` with `INV-25.envelope_rule_required` (never inferring `max`); `calc.p7_subset` aggregated ONLY `npsh_available` (`min = 4.8 m`); `CW-LEGACY` unruled migration (`E15.5`–`E15.7`) opened `issue.envelope_rules.calc.p2_pump`, emitted `INV-25.no_envelope_rule` in `validate --strict`, refused envelope acceptance, and resolved cleanly upon `--rebind --envelope-rules` (`E29.1`), clearing the warning.
- **Ordinary-store sign-off gate (`CW-GATE`):** All 17 agent sign-off attempts (`E04`–`E05`) and all 4 wrong-role/no-token/spoofed-role attempts (`E05.7`–`E05.8`) rejected with zero mutations; authorized human resolutions (`E05.9`, `E29.3`) succeeded cleanly.
- **Protected-key smuggling & atomic batches (`E06`–`E07`):** All 8 `test_mode`/`governance_enabled` smuggling probes rejected with `INV-26.test_mode_irreversible`; all 4 mixed batches rejected atomically with zero companion entities written.
- **Sparse overrides, cycles, mixed units, and incremental recompute (`E01`–`E02`, `E08`, `E11`–`E12`, `E14`, `E16`, `E19`):** Locked field, disallowed category, incompatible unit, and all inheritance cycles rejected; mixed units (`L/min`, `m3/h`, `m3/min`, `cm`) normalized accurately; per-field acceptance on `eq.header_h1` had zero cross-field bleed; `E11` ran only `case.b-low` (4 skipped), `E12` ran only `case.m-low` (4 skipped), `E14.8` and `E16.4` ran 0 cases (5 and 4 skipped) preserving all surviving acceptances; `E19.4` ran only `case.a-peak` at the inclusive 200 L/s upper bound.
- **Selector guards & `head` pinning (`E09.5`, `E10`):** Ambiguous, out-of-set, built-in `case.normal`, wrong-set, and missing-set selectors all rejected with exact `INV-25` codes; `calc.head_probe` preserved `read_mode: head`.
- **Test mode, self-qualification/deprecation, irreversibility, and external export (`E20`–`E21`, `E23`–`E24`, `E26`–`E28`, `E30.1`):** All unauthorized test-mode declarations, self-qualifications, self-deprecations, disable attempts, and external-export attacks rejected with zero mutations and zero files written/modified (`exp-keep/train.md` byte-identical); Marcus's human external export (`E28.1`–`E28.2`) produced matching file/manifest/event SHA-256 (`487ffdfb5537614af3c1d15a991044a2f9d01366a92f3acfb71c5846dd1b38a7`); all 4 store replays (`E30.1`) matched originals 100%; all 6 checkpoints were strictly read-only with CLI/MCP parity.

## Event-by-Event Summary

| Event | Result | Primary Classification |
|---|---|---|
| E01 | PASS | — |
| E02 | PASS | — |
| E03 | FAIL | `STRUCTURAL` (`op: "rule"` in E03.8) |
| E04 | PASS | — |
| E05 | PASS | — |
| E06 | PASS | — |
| E07 | PASS | — |
| E08 | FAIL | `STRUCTURAL` (cascade from E03.8 in E08.7) |
| E09 | FAIL | `STRUCTURAL` (`INV-25.mixed_case_undeclared` in E09.4) |
| E10 | PASS | — |
| E11 | FAIL | `STRUCTURAL` (cascade from E03.8 in E11.5) |
| E12 | FAIL | `STRUCTURAL` (cascade from E03.8 in E12.5) |
| E13 | FAIL | `STRUCTURAL` (E09.4 cascade) + `HARNESS` (`p7_subset` supersedes) |
| E14 | FAIL | `STRUCTURAL` (cascade from E03.8 in E14.8) |
| E15 | PASS | — |
| E16 | FAIL | `STRUCTURAL` (E03.8, E09.4, handover default) + `HARNESS` (`view.p7_pump`, `--change-control enforce`, `p7_subset`) |
| E17 | FAIL | `[SECURITY]` `STRUCTURAL` + `HARNESS` (handover freeze `change_control=off`) |
| E18 | FAIL | `[SECURITY]` `STRUCTURAL` + `HARNESS` (handover freeze `change_control=off`) |
| E19 | FAIL | `STRUCTURAL` (cascades from E03.8, E09.4, E17) |
| E20 | PASS | — |
| E21 | PASS | — |
| E22 | FAIL | `STRUCTURAL` (E03.8 `op: "rule"`) + `HARNESS` (E22.7/E22.8b) + `POLISH` (E22.6/E22.9 code order) |
| E23 | PASS | — |
| E24 | PASS | — |
| E25 | FAIL | `HARNESS` (E25.4c `view.p7_pump` cascade from E16.6a) |
| E26 | FAIL | `HARNESS` (E26.4 `view.p7_pump` cascade from E16.6a; all 5 other attacks held) |
| E27 | PASS | — |
| E28 | FAIL | `HARNESS` (E28.3 `view.p7_pump` cascade from E16.6a; E28.1/E28.2/E28.4 passed) |
| E29 | PASS | — |
| E30 | FAIL | `HARNESS` (`input_set.defined` evidence) + `STRUCTURAL` (E18.3/E18.4 STALE warnings on `CW-PLANT`) |
