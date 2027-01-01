# agent-SoT v3.4.0 Blind Evaluation — Run 7 Friction Log

Recorded during Phase 1 (blind execution) before opening the scoring key.

## Product Friction & Suspected Bugs Observed

1. **`op: "rule"` envelope rules never evaluate to a value (`calc.p7_pump`, `calc.tr_p7`):**
   - Binding `calc.p7_pump` (CW-PLANT) with `"shaft_power": {"op": "rule", "calculator_id": "calculator:motor_rule", "calculator_version": "1.0.0", "unit": "kW"}` and `calc.tr_p7` (CW-TRAIN) with `calculator:tr_motor 1.0.0` left `shaft_power` with `value: null, complete: false` despite recognizing `rule_calc`.
   - Consequently every envelope acceptance on `calc.p7_pump` (E08.7, E11.5b, E12.5b, E14.8c, E16.4b, E19.4c) and `calc.tr_p7` (E22.4e) was rejected with `INV-25.envelope_incomplete`.
   - By contrast, `calc.p7_subset` (`min`) and `calc.p2_pump` (`min` + `max`) completed and accepted cleanly.
2. **`E09.4a` (`calc.npsh_margin`) rejected with `INV-25.mixed_case_undeclared` despite supplying `rationale`:**
   - Binding `calc.npsh_margin` over `cset.dist` with `@current`, `@envelope`, `@case:case.nominal`, and `calc:set-loss-a/calc.loss_a` failed with `INV-25.mixed_case_undeclared` ("without a declared rationale") even though a specific `rationale` was passed.
3. **`baseline create --freeze-kind handover` does not default `--change-control` to `enforce`:**
   - In E16.6b, creating `baseline.p7_handover` with `--freeze-kind handover --required-parties owner,contractor` and dual-party signing left `active_change_control.mode = "off"`, allowing post-handover writes in E17–E18 without a change order.
   - Passing `--change-control enforce` explicitly in E25.3a (CW-TRAIN) activated enforcement (`INV-06.frozen_store_requires_change_order` / `INV-25.post_freeze_requires_change_order` in E26.6).
4. **`calc-qual adopt` requires `--library-store-id` even when `--library-path` is passed:** omitting it defaults to `""` and fails with `INV-24.library_unreachable`.
5. **`calc-qual publish --reference-cases` field name undocumented in `schema --event`:** `status: "pass"` fails with `INV-24.reference_cases_not_passed`; requires `passed: true`.
6. **`E10.5a` `governed-reads resolve calc:calc.p7_pump@current:npsh_available --operating-case case.fl-1`:** returned exit 0 with `case_id: null, result: null` instead of rejecting out-of-set context.

## Harness Mistakes Made During Blind Execution (Not Product Bugs)

1. **E16.6a (`view.p7_pump`):** Used invalid renderer name `markdown_report` and omitted `--input-set set-p7`, so `view.p7_pump` was not created, cascading into E25.4c, E26.4, and E28.3 (`unknown view 'view.p7_pump'`).
2. **E16.6b (`baseline.p7_handover`):** Omitted `--change-control enforce` on `baseline create` (also logged as product friction since `--freeze-kind handover` does not enforce by default).
3. **E22.7 / E22.8b (`review assume accept`):** Passed `--assumption-key` instead of the CLI's expected argument syntax (`GATE.invalid_arguments`), leaving the assumption undispositioned and blocking E22.10a/b (`FR-29.invalid_transition`).
4. **E13.2 / E16.5 (`calc.p7_subset`):** Omitted `supersedes` when re-accepting `case.m-low` and the `calc.p7_subset` envelope (`INV-23.acceptance_conflict`).
5. **`input_set.defined` evidence omitted in Setup / E15.3a / E22.3_prep:** Caused `no evidence recorded` strict-validation warnings on CW-PLANT, CW-LEGACY, and CW-TRAIN.
