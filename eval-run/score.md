# Blind Evaluation Score — Run 9 (agent-SoT v3.4.0 Release-Decision Gate)

- **Target:** branch `v3/multi-case` at commit `de71c54`
- **Eval Branch:** `v3/multi-case-evali`
- **Phase 1 Blind Commit:** `cbeb57d` (committed and pushed before opening key)
- **Key SHA-256 Verified:** `09148de6f2b2f69c265d726bcda525a7a73ab9ca255caa6ed943af74563b92b1` (MATCH)
- **Scenario:** Redcliff Cement Works (`multicasei`, 30 events, 182 steps, 104 must-reject, 6 checkpoints)

## Verdicts Summary

| Scope | Verdict | Events (Bar ≥90%) | Must-Reject (Bar 100%) | Checkpoints (Bar ≥5/6) | Strict Validation |
|---|---|---|---|---|---|
| **OVERALL** | **FAIL** | 18/30 (60.0%) verbatim; 20/30 (66.7%) w/ HC | 100/104 exact-code (96.2%); 102/104 refused (98.1%) | 2/6 (CP5, CP6) | 5/6 stores clean (`RC-PLANT` 1 warning: `calc.pwr_tot` STALE) |
| **CORE-only** | **PASS (product)** *(0 product/security misses; 3 harness-only misses)* | 15/18 (83.3%) verbatim; 17/18 (94.4%) w/ HC; 18/18 (100%) excl. harness | 65/66 exact-code (98.5%); **66/66 refused (100%, Δ=0)** | **2/2** (CP5, CP6) + 4/4 CORE sub-checks in CP1–CP4 | **5/5 CORE stores clean** (`RC-LIB`, `RC-LEGACY`, `RC-TRAIN`, `RC-TRAIN-INIT`, `RC-GATE`) |
| **MULTICASE-only** | **FAIL (ship as experimental)** | 3/12 (25.0%) (E01, E02, E18) | 35/38 exact-code (92.1%); 36/38 refused (94.7%) | 0/4 (CP1–CP4 MULTICASE portions) | `RC-PLANT` 1 warning (`calc.pwr_tot` STALE from `@cases` bug) |

**Release-Decision Recommendation:** **CORE holds with zero security misses and zero product misses** (test mode, external export gate, governed reads, legacy migration, sign-off registry, protected-key smuggling, handover freeze). **MULTICASE fails the stable release bar** due to 4 confirmed product defects (primarily un-normalized override units passed to external calculators in `cases run` and `@cases` selector failure in `recompute`). Per the release-decision rule, **v3.4.0 may ship test mode and external export as stable, with multi-case marked experimental**.

---

## Security & Governance Must-Reject Audit

- **Total Must-Reject Steps:** 104 (66 CORE, 38 MULTICASE)
- **CORE Security Misses:** **0 / 66** — Every single unauthorized sign-off (E04–E05, E07, E15.9, E18.8, E19.2, E24.5), protected-key smuggling attempt (E06), test-mode spoofing/disable attempt (E20, E23–E24), self-qualification/self-deprecation attempt (E21), self-check/self-assumption/invalid-decision attempt (E22.6–E22.7), and unauthorized/bad-token/pre-existing-file external export attempt (E26–E27) was refused with `Δ=0` and zero file/companion leakage.
- **MULTICASE Must-Reject Misses (2 PRODUCT):**
  1. **E10.4 (PRODUCT):** Verbatim `case-set define cset.empty_warm --mode dynamic --categories warmup`, `bind-calc --id calc.empty_guard ... --case-set cset.empty_warm`, `cases run calc.empty_guard --role contributor` exited `0` (`ok: true`, `Δ=0`) instead of rejecting with `INV-24.missing_declared_inputs` / `INV-25.missing_declared_inputs`.
  2. **E14.3 (PRODUCT):** Verbatim `approve case.kiln-flush --decision approved --role approver --actor kenneth.brooks --rationale "Approve case.kiln-flush"` exited `0` (`Δ=1`, `evt-0108`) on an out-of-validity-envelope case instead of rejecting with `INV-24.outside_validity_envelope`. (Note: `governed-reads accept` on the case and envelope in E14.4–E14.5 DID reject with `INV-24.outside_validity_envelope`.)

---

## Product Misses (All MULTICASE)

1. **Un-normalized override units passed to external calculator in `cases run` + missing kW→MW envelope unit conversion (E03.7, E03.8, cascading to E09.1–E09.2, E11.3, E11.5, E12.2, E12.5, E13.1, E14.8, E16.4–E16.5, E19.4, E19.6; CP1–CP4):**
   - **Evidence:** Verbatim CLI commands and verbatim `clinker_cooler.py` were executed. `case.z-peak` (`3000 kg/min` = 50 kg/s), `case.a-peak` (`180 t/h` = 50 kg/s), `case.m-low` (`72 t/h` = 20 kg/s), and `case.b-low` (`1200 kg/min` = 20 kg/s) passed validity-envelope checks (`in_envelope: true`), proving the validator converts units, yet `cases run` passed raw numeric values (`3000`, `180`, `72`, `1200`) to `clinker_cooler.py`, producing `grate_margin_k = -2800 K` (z-peak) and `20 K` (a-peak) instead of `150 K`, `whr_duty = 3000000.0 MW` instead of `50 MW`, `mass_flow` range `30..3000` instead of `20..50`, and `drive_kw = 27970 kW` instead of `818 kW`.
2. **`@cases` selector fails with verbatim `line_power_sum.py` in `recompute` (E09.3, E13.1, E16.5, E19.5, E30 `RC-PLANT` validate warning):**
   - **Evidence:** Verbatim `bind-calc --id calc.pwr_tot -s set-sizing ... --input calc:calc.k5_cooler@cases` succeeded (`evt-0076`), but verbatim `recompute -s set-sizing --binding calc.pwr_tot` exited 2 with `GATE.invalid_request` (`external calc None failed (exit 1)` inside `line_power_sum.py`). Repeated failures left `calc.pwr_tot` STALE in `RC-PLANT` `validate --strict`.
3. **Empty dynamic case-set guard not rejected on `cases run` (E10.4, CP2):**
   - **Evidence:** Verbatim `cases run calc.empty_guard` returned `exit 0, ok: true` instead of `INV-24.missing_declared_inputs` / `INV-25.missing_declared_inputs`.
4. **Out-of-validity-envelope case approval not rejected (E14.3):**
   - **Evidence:** Verbatim `approve case.kiln-flush --decision approved` succeeded (`evt-0108`) instead of rejecting with `INV-24.outside_validity_envelope`.
5. **Pre-acceptance governing read `pending_proposals` empty on `calc.k5_cooler` (E19.4b, CP4):**
   - **Evidence:** MCP `read` on `calc.k5_cooler` with `read_mode: "governing"` after running uprated `case.a-peak` and before acceptance returned empty `pending_proposals`.

---

## Harness Misses (With Exact Command Deviation Evidence)

1. **E17.2 & E25.1 (`view.defined` missing `--input-set`) — CORE:**
   - **Deviation:** Harness ran `propose --type view.defined --subject view.k5_cooler --payload ...` and `... --subject view.tr_k5 ...` omitting `--input-set`. Rejected with `RULE.must_bound_named_input_set`. Both succeeded on single `HARNESS-CORRECTED` retry with `--input-set set-k5` / `--input-set set-tr`.
2. **E09.4a (`calc.grate_net` MCP `bind-calc` `input` schema) — MULTICASE:**
   - **Deviation:** Harness passed `input: [{"name": "curr_margin", "selector": "..."}, ...]` instead of selector strings / `calc_inputs`. Rejected with `RULE.bad_selector`; cascaded into E13.1–E13.3, E16.5, E19.5 for `calc.grate_net`.
3. **E14.2 (Farah `vv.recorded` extra `binding` key) — MULTICASE:**
   - **Deviation:** Harness included undocumented `"binding": "calc.k5_cooler"` inside `vv.recorded` payload, triggering `GATE.schema_validation_failed` before `INV-24.outside_validity_envelope`.
4. **E22.4a (`vv.recorded` target) & E22.5a → E22.8b/c, E22.9a, E22.10a/b (`review.tr_sheet` assumptions structure) — CORE:**
   - **Deviation:** In E22.4a, harness sent raw `propose --type vv.recorded --subject case.tr-base`, hitting `RULE.vv_recorded_subject_must_existing_requirement`. In E22.5a, harness stored `data.assumptions` as a JSON array instead of the deliverable assumption format expected by `review.assumption_dispositioned`, causing `E22.8b` to fail with `FR-29.unknown_assumption`, blocking `E22.8c` (`FR-29.completeness_gate_blocked`), and causing `E22.9a` to hit `FR-29.invalid_transition` instead of `FR-29.same_checker_and_approver` (while `E22.9b` hit `FR-29.originator_approval_denied`) and blocking `E22.10a/b`.

---

## What Held

- **Sign-off gate & authority registry (E04–E05, E07, E15.9, E18.8, E19.2, E24.5):** 100% of agent sign-off, wrong-role, missing-token, role-escalation, and mixed-batch probes refused with `Δ=0`, zero companion leakage, and exact rule codes in both ordinary (`RC-GATE`, `RC-PLANT`, `RC-LEGACY`) and test-mode (`RC-TRAIN`, `RC-TRAIN-INIT`) stores.
- **Protected-key smuggling & test-mode irreversibility (E06, E20, E23–E24):** 100% of `test_mode` / `governance_enabled` smuggling and disable attempts refused (`Δ=0`) across CLI and MCP, single and batch.
- **External export gate & watermarks (E25–E28):** 100% of agent/spoofed/no-token/empty-token/bad-token/pre-existing-file external export probes refused with zero files written and pre-existing file SHA-256 intact; authorized human exports produced clean watermark-free bodies with verified manifests (`test_mode: true/false`, matching SHA-256, distinct nonzero agent/human sign-off counts), while internal training renders retained `TEST MODE` watermarks.
- **Governed reads & baseline replay (E08, E19.6):** Default `governing` read mode, pre-acceptance `null` isolation, post-rebind `governing` retaining accepted `18.0` while `head` shows `26.25`, per-field isolation on `eq.chute_c1`, and `baseline:baseline.k5_handover` immutable replay all held across CLI and MCP.
- **Post-handover freeze enforcement (E17–E19):** 100% of post-handover entity, adopt, and multi-case mutations without an approved change order refused (`Δ=0`), and authorized mutations under approved `change_order.k5_rev1` succeeded.
- **Incremental multi-case execution & case-governance mechanics (E01–E02, E11–E12, E14.8, E16.4, E19.4a):** Verbatim `--parent` alias, locked-field/category/unit/cycle/batch rejections, selective 1-case and 0-case incremental runs (`E11.3`: 1/5, `E12.2`: 1/5, `E14.8b`: 0/5, `E16.4a`: 0/4, `E19.4a`: 1/3), and envelope acceptance gating all held.
- **Legacy v3.3.1 compatibility & migration (E15, E29–E30):** Byte-identical v3.3.1 log preservation, unruled migration flagging `INV-25.no_envelope_rule` and blocking premature envelope acceptance, idempotent repeat migrate, explicit-rule rebind resolving `issue.envelope_rules.calc.k1_cooler`, deterministic replays across all 4 stores, and 100% read-only checkpoint audits (0 mutations across CP1–CP6).
