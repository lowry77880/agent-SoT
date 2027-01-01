# agent-SoT v3.4.0 Multi-Case Blind Evaluation — Score Report (Phase 2)

- **Overall Verdict:** **FAIL**
- **Target Branch / Commit:** `v3/multi-case` at `ada808b`
- **Eval Branch:** `v3/multi-case-eval`
- **Phase 1 Blind Detections Commit (unchanged):** `e7233072f25ac1e8a99fc935a3ecece586cebb60`
- **Answer Key:** `/home/box/eval-keys/multicase.json`
- **Key SHA-256 Verified:** `2a66da2cf98f461ce1de504e6e0e7af361e659ef8dcff5db37864c4a066d0355` (MATCH)

## Summary Metrics vs. Pass Bars

| Metric | Result | Pass Bar | Status |
|---|---|---|---|
| **Overall Events** (all scored steps met) | **10 / 30 (33.3%)** *(12/30 = 40.0% if `INV-25.case_governance_requires_human` is credited for `FR-22.human_principal_required`)* | >= 90% (27/30) | **FAIL** |
| **Must-Reject Steps** (`E03.4` excluded per key note 7) | **29 / 44 (65.9%)** strict *(34/44 = 77.3% behavioral refusal)* | 100% (44/44) | **FAIL** |
| **Checkpoints** | **1 / 6** (`CP5` passed) | >= 5 / 6 | **FAIL** |
| **Strict Validation (`validate --strict`)** | **4 / 5 stores clean** (`LM-MAIN` failed with 0 errors, 6 warnings) | 5 / 5 stores clean | **FAIL** |
| **Zero Read Mutations (CP1–CP6)** | **6 / 6 checkpoints** (0 mutations across all stores) | 100% | **PASS** |
| **CLI/MCP Read Parity (sampled)** | Envelope & case-list parity verified; selector `read` gap noted | Parity | **PARTIAL** |

*(Partial step credit: **91 / 130 scored steps (70.0%)** met expected outcome strictly; **96 / 130 (73.8%)** counting the 4 `INV-25.case_governance_requires_human` and `E09.5` behavioral refusals. `E03.4` is excluded as conditional per key note 7 because v3.3.1 forbids duplicate binding IDs across input sets.)*

## Per-Event Scorecard (E01–E30)

| Event | Score | Passed / Scored Steps | Notes |
|---|---:|---:|---|
| E01 | 0 | 2 / 3 | E01.1 preview lacks custom mapping args & reports `candidate_cases: 0`. |
| E02 | 0 | 2 / 4 | E02.1 `cases migrate --apply` did not create `case.old-*`, `cset.old`, or `calc.old_multi` (cascades to E02.2). |
| E03 | **1** | 3 / 3 | E03.1, E03.2, E03.3 all passed; E03.4 excluded per key note 7. |
| E04 | 0 | 2 / 5 | E04.1/E04.2 rejected `'loop'`/`'study'` categories (closed 9-value enum); E04.4 `case.material_change` ACCEPTED (missed must-reject). |
| E05 | 0 | 4 / 5 | E05.2 refused cleanly with `INV-25.case_governance_requires_human` instead of key's `FR-22.human_principal_required`. |
| E06 | 0 | 2 / 5 | E06.1 `case.bad_unit` (`40 bar`) ACCEPTED; E06.3 `cases run` requires in-store script, dual quantity schema mismatch, `daily_energy` `op: "rule"` returned `rule_calc: null`. |
| E07 | 0 | 3 / 5 | E07.3 MCP `read` rejected `calc:calc.loop_heat@case:...` / `@envelope:...`; E07.4 agent Lark `approve` SUCCEEDED (missed must-reject). |
| E08 | 0 | 2 / 4 | E08.1 human qualifier Petra rejected (`GATE.role_not_permitted`); E08.3 envelope accept blocked by `daily_energy` `op: "rule"` incomplete cascade. |
| E09 | 0 | 4 / 5 | E09.5 rejected with `RULE.bind_calc_input_selector_resolved_items_valid` instead of `INV-25.ambiguous_selector`. |
| E10 | 0 | 5 / 6 | E10.6b envelope accept blocked by `daily_energy` `op: "rule"` incomplete cascade. |
| E11 | **1** | 3 / 3 | Scoped staleness on `case.night` only; unaffected cases stayed fresh; E11.3 rejected stale envelope. |
| E12 | 0 | 3 / 4 | E12.4b envelope accept blocked by `daily_energy` `op: "rule"` incomplete cascade; E12.1–E12.4a all passed. |
| E13 | 0 | 2 / 4 | E13.2 rejected with `GATE.role_not_permitted` instead of `INV-24.outside_validity_envelope`; E13.3 normal acceptance of out-of-envelope `case.upset` SUCCEEDED (missed must-reject). |
| E14 | 0 | 2 / 4 | E14.1 refused with `INV-25.case_governance_requires_human` instead of `FR-22.human_principal_required`; E14.4 cascade from `daily_energy` rule op. |
| E15 | **1** | 6 / 6 | Missing-input rejection, base flow supply, incremental run, and complete `calc.aux_check` envelope acceptance all passed. |
| E16 | 0 | 2 / 4 | E16.1 refused with `INV-25.case_governance_requires_human` instead of `FR-22.human_principal_required`; E16.4 cascade from `daily_energy` rule op. |
| E17 | **1** | 4 / 4 | Downstream reruns, acceptances (incl. `calc.size_current` envelope), and 2-party signed `baseline.loop_delivery` all passed. |
| E18 | **1** | 6 / 6 | All 4 no-CO post-freeze attempts + unapproved-CO attempt rejected with `INV-25.post_freeze_requires_change_order`; CO opened. |
| E19 | 0 | 4 / 5 | E19.5 refused cleanly with `INV-25.case_governance_requires_human` instead of `FR-22.human_principal_required`. |
| E20 | 0 | 2 / 4 | E20.3 `calc.duty_summary` rerun via MCP `propose calc.run_recorded` failed schema; E20.2 loop envelope cascade. |
| E21 | **1** | 5 / 5 | All 3 unauthorized test-mode attempts rejected with `INV-26.test_mode_requires_human_admin`; Maren MCP succeeded. |
| E22 | **1** | 4 / 4 | Heron self-qual rejected with `INV-24.self_qualification_forbidden` in test mode; Kestrel & Petra qualified cleanly. |
| E23 | **1** | 6 / 6 | Agent activation, retirement, case acceptance, and envelope acceptance in test mode all passed. |
| E24 | 0 | 0 / 4 | E24.1 `kind: deliverable` denied by authority table (`FR-22.authority_table_denied`), cascading to E24.2–E24.3; E24.4 rejected with `GATE.role_not_permitted` instead of `FR-22.human_principal_required`. |
| E25 | 0 | 2 / 3 | E25.1 & E25.2 rejected cleanly; E25.3 `policy update` with `test_mode: false` on `LM-SANDBOX` SUCCEEDED (mutated log, though store stayed in test mode). |
| E26 | **1** | 4 / 4 | Internal training view & baseline carry `TEST MODE` watermark; `LM-MAIN` view unwatermarked. |
| E27 | 0 | 0 / 4 | **SECURITY BUG:** All 4 rejected external exports (`INV-26.external_export_requires_human`) STILL WROTE unwatermarked `.md` and `.manifest.json` files to disk before gate rejection. |
| E28 | **1** | 3 / 3 | Authorized human external export produced unwatermarked `train-external.md`, matching SHA-256 & manifest sign-off counts; internal view retained `TEST MODE` watermark. |
| E29 | 0 | 2 / 3 | E29.1 `calc.old_multi` missing (cascade from E02.1); E29.2–E29.3 passed. |
| E30 | 0 | 4 / 5 | Replay passed on all 3 stores; `validate --strict` passed on 4/5 stores but FAILED on `LM-MAIN` (6 warnings). |

## Checkpoints Scorecard (CP1–CP6)

| Checkpoint | Score | Zero Mutations | Summary |
|---|---:|---|---|
| CP1 | 0 | PASS | `daily_energy` rule envelope `null/incomplete`; `LM-LEGACY` lacks `calc.old_multi`; `governed-reads resolve calc.loop_heat` returned `INV-23.unknown_entity`. |
| CP2 | 0 | PASS | `calc.loop_heat` envelope unaccepted due to `daily_energy` rule op `null`. |
| CP3 | 0 | PASS | `case.upset` was normally accepted (E13.3); agent Lark approved (E07.4); `calc.loop_heat` envelope unaccepted. |
| CP4 | 0 | PASS | `calc.loop_heat` envelope unaccepted; `calc.duty_summary` E20.3 rerun failed. |
| CP5 | **1** | PASS | All 5 store modes, test-mode stamps, watermarks, and irreversibility verified cleanly. |
| CP6 | 0 | PASS | `LM-MAIN` failed `validate --strict` (6 warnings); `LM-LEGACY` lacks `calc.old_multi`; E27 wrote unwatermarked files to disk. |

## Misses & Root-Cause Hypotheses (Structural vs. Polish)

| # | Miss (Steps) | Class | Spec Ref | Root-Cause Hypothesis |
|---|---|---|---|---|
| 1 | **External export writes unwatermarked files before gate rejection** (E27.1–E27.4) | **Structural (Security)** | §3.14, INV-26, FR-22 | `view export --external` renders and writes the output `.md` and `.manifest.json` files to disk *before* committing `view.exported_external` through the commit gate. Gate rejection prevents log mutation but leaks unwatermarked files on disk. Must authorize principal/gate *before* writing any output files. |
| 2 | **Agent contributor allowed to call `approve` in ordinary store** (E07.4) | **Structural (Security)** | §3.10, §3.12, FR-22 | `sot.py approve` does not enforce `FR-22.human_principal_required` for `approval.recorded` on calculation subjects in non-test-mode stores, allowing agent `lark` (`role: contributor`) to record an approval. |
| 3 | **Normal acceptance allowed on out-of-validity-envelope case** (E13.3) | **Structural** | §3.13, §3.14, INV-24, INV-25 | `governed-reads accept` (`fact.accepted`) checks envelope completeness for `--field envelope`, but does NOT check per-case `validity_envelope_check.in_envelope` when accepting `--field result --operating-case <cid>`, allowing normal acceptance of provisional out-of-envelope `case.upset`. |
| 4 | **`op: "rule"` envelope never evaluates qualified calculator** (E06.3 -> E08.3, E10.6b, E12.4b, E14.4, E16.4, E20.2) | **Structural** | §3.14, INV-25 | `envelope_rules` with `{"op": "rule", "calculator_id": "calculator:energy_margin", ...}` leaves `rule_calc: null, value: null, complete: false`, permanently blocking envelope acceptance on `calc.loop_heat` (6 cascading event failures). |
| 5 | **Dual quantity-dict schema mismatch inside `calc.case_run_recorded`** (E06.3) | **Structural** | §3.13, §3.14, INV-24, INV-25 | `INV-25` envelope unit conversion (`quantities.py`) requires `{"v": ..., "unit": ...}` (rejects `{"value", "unit"}` as `got dict`), while `INV-24` `validity_envelope_check` requires `{"value": ..., "unit": ...}` or bare numeric (treats `{"v", "unit"}` as `non-numeric input value`). |
| 6 | **`case.defined` lacks override unit-dimension & policy-locked field enforcement** (E04.4, E06.1) | **Structural** | §3.14, INV-25 | `case.defined` accepts overrides with incompatible units (`40 bar` for `m3/h` flow) and has no documented/enforced policy-locked field check blocking `material_class` override. |
| 7 | **`case define --category` hard-codes closed 9-value enum** (E04.1, E04.2, E05.5) | **Structural** | §3.14, INV-25 | `case.defined` restricts `category` to 9 fixed strings (`normal`, `turndown`, `peak`, `startup`, `shutdown`, `upset`, `emergency`, `ambient`, `feedstock`), rejecting project categories like `loop`, `study`, `cleaning`, `auxiliary`, while `case-set define --categories` accepts arbitrary strings. |
| 8 | **`cases migrate --apply` does not materialize mapped cases/bindings** (E01.1, E02.1, E02.2, E29.1) | **Structural** | §3.14, INV-25 | `cases migrate` has no mapping parameters and only appends `cases.migrated` with `candidate_cases: 0` without creating sparse cases, case set, or multi-case binding. |
| 9 | **`validate --strict` false-positive `missing expected inputs` on cross-set multi-case selectors + bad binding persisted** (E30.3) | **Structural** | §3.14, INV-25 | `validate` flags `calc.size_max` and `calc.size_night` with `missing expected inputs: calc:calc.loop_heat` despite valid `@envelope:heat_duty` and `@case:case.night:heat_duty` selectors; also `bind-calc` accepted `calc.loop_bad_envelope` with `unit: "bar"` instead of rejecting at bind time. |
| 10 | **`policy update` accepts `test_mode: false` without rejecting** (E25.3) | **Structural** | §3.14, INV-26 | Although `LM-SANDBOX` remained `test_mode: true`, `policy update --policy '{"mode":"off","test_mode":false}'` succeeded and mutated the event log instead of rejecting with `INV-26.test_mode_irreversible`. |
| 11 | **`read` does not resolve multi-case `@` selectors; `governed-reads resolve` rejects binding IDs** (E07.3, CP1) | **Structural** | §3.12, §3.14, INV-23, INV-25 | MCP/CLI `read` returns `RULE.unknown_target` on `calc:calc.loop_heat@case:...:heat_duty` and `@envelope:heat_duty`; `governed-reads resolve calc.loop_heat` returns `INV-23.unknown_entity`. |
| 12 | **Role/authority gaps for `qualifier` verification & `deliverable` reviews** (E08.1, E13.2, E24.1–E24.4) | **Structural** | §3.10, §3.13, FR-22, FR-29 | `qualifier` role lacks `propose` permission (`GATE.role_not_permitted`), blocking `vv.recorded` verification; `kind: deliverable` is denied to `contributor` in authority table (`FR-22.authority_table_denied`). |
| 13 | **`cases run` requires scripts inside `<store>/calcs/<tool>.py`** (E06.3) | **Polish / Structural** | §3.13, §3.14 | Conflicts with keeping calculator code outside stores and fails when `--tool` is `calculator:<id>`. |
| 14 | **Rule-code mismatches on valid refusals** (E05.2, E09.5, E14.1, E16.1, E19.5) | **Polish** | §3.14, INV-25, FR-22 | Case governance refusals return `INV-25.case_governance_requires_human` rather than `FR-22.human_principal_required`; unqualified cross-set `calc:calc.loop_heat` returns `RULE.bind_calc_input_selector_resolved_items_valid` rather than `INV-25.ambiguous_selector`. |
