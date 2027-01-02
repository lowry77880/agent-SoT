# Ironwood Steelworks — Blind Run 8 Score Report (v3.4.0 @ 7e15544)

- **Target:** branch `v3/multi-case`, commit `7e15544`
- **Eval branch:** `v3/multi-case-evalh`
- **Phase 1 commit (pre-key):** `e9474d8ebf0fee3df4ad09a3e1bed17af338379f`
- **Key SHA-256 verified:** `345f08fb67561acabf6218f96edb9ccaa2c20d6e4890c9c294a62884373b9a09` (exact match)

## Summary Verdicts

| Scope | Events | Must-Reject | Checkpoints | Strict Validation | Verdict | Structural Bugs | Security Misses |
|---|---:|---:|---:|---|---|---|---|
| **OVERALL** | **23 / 30 (76.7%)** (bar ≥90%) | **104 / 104 rejected (100%)** (103/104 exact rule code; 1 HARNESS-cascaded code on E22.9a) | **3 / 6** (CP1, CP3, CP4 pass; CP2, CP5, CP6 fail due to HARNESS) | 0 errors across all 6 stores; 2/6 zero-warning clean (IW-LIB, IW-TRAIN-INIT); 4/6 had HARNESS-caused `no evidence recorded` warnings | **FAIL** (all misses HARNESS/POLISH; **0 STRUCTURAL**) | **0** | **0** |
| **CORE-only** | **15 / 18 (83.3%)** (bar ≥90%) | **66 / 66 rejected (100%)** (65/66 exact rule code) | CP1, CP3, CP4 pass; CP5, CP6 fail (HARNESS) | Same (0 errors; 4/6 evidence warnings) | **FAIL** (3/3 event misses HARNESS; **0 STRUCTURAL**) | **0** | **0** |
| **MULTICASE-only** | **8 / 12 (66.7%)** (bar ≥90%) | **38 / 38 (100%)** (38/38 exact rule codes) | CP1, CP3, CP4 pass; CP2 fail (HARNESS) | N/A (0 envelope-rule warnings after E29.1) | **FAIL** (4/4 event misses HARNESS/POLISH; **0 STRUCTURAL**) | **0** | **0** |

> **Engineering Adjudication Note:** Although the strict unmodified Phase 1 scorecard is **FAIL** on event count (23/30), checkpoints (3/6), and strict-validation warnings, **zero STRUCTURAL bugs and zero SECURITY misses were observed in `agent-SoT` at `7e15544`**. Every single miss was caused by blind-execution harness mistakes (wrong CLI flag `--id` vs `--binding` on `recompute`, external wrapper input-key parsing in `cloth_margin.py` prior to E19, raw payload key `disposition` vs `decision` in E22.8b, and omitted `--evidence note:IW-EAF-88` on several writes) or minor CLI/scenario documentation polish. All four `7e15544` release-gate items (handover default `enforce` + explicit-off rationale, mixed-case selector acceptance with rationale, `op: "rule"` dynamic evaluation `814.5 -> 815.5 kW`, and FR-29 review-stage SoD) held in the engine.

## Event-by-Event Breakdown

### MULTICASE Events (12 total — 8 PASS, 4 FAIL [all HARNESS/POLISH])

| Event | Result | Must-Reject | Notes |
|---|---|---:|---|
| E01 | **PASS** | 3/3 | Mixed-unit overrides normalized; E01.3b `--parent` -> `--extends` syntax retry logged (POLISH). |
| E02 | **PASS** | 5/5 | All cycle probes and draft adoption rejected; CLI/MCP reads matched. |
| E03 | **PASS** | 5/5 | Explicit envelope rules enforced (`INV-25.envelope_rule_required`); draft rule rejected (`INV-24.unqualified_calculator`); `[ENV-1]` exact (`bag_margin_k` 146 K, `cooling_duty` 42 MW, `duct_flow` 40–120 m3/s, `id_fan_power` op:rule 814.5 kW). |
| E09 | **FAIL** | 1/1 | **HARNESS/POLISH:** All 4 bindings succeeded and E09.5 rejected (`INV-25.ambiguous_selector`), but E09.1b–E09.3b ran `cases run` on single-case bindings (and fallback `recompute` omitted `--rationale` / used `--id`), and E09.4b `cloth_margin.py` wrapper failed on input-key lookup. |
| E10 | **FAIL** | 4/4 | **HARNESS:** E10.1–E10.4 all rejected with exact codes; E10.5a–b succeeded, but E10.5c–d failed to execute `calc.head_probe` due to `cases run` on single-case binding and `recompute --id` typo. |
| E11 | **PASS** | 2/2 | E11.3 executed ONLY `case.b-idle`, skipped 4 fresh cases, 4 prior acceptances survived; dual mixed-unit ties and 814.5 kW exact. |
| E12 | **PASS** | 2/2 | E12.2 executed ONLY `case.m-idle`, skipped 4 fresh cases; E12.3–E12.4 rejected (`INV-23.superseded_fact`, `INV-25.envelope_incomplete`, `INV-23.acceptance_conflict` exit 3); `[ENV-A3]` accepted. |
| E13 | **FAIL** | 0/0 | **HARNESS:** `calc.b6_subset` passed, but `calc.quench_idle`, `calc.fan_tot`, `calc.quench_peak` failed `recompute --id` and `calc.cloth_net` failed wrapper key lookup (cascading into E13.2–E13.3). |
| E14 | **PASS** | 6/6 | `case.boilover` marked provisional/outside_envelope; E14.2–E14.5 rejected `INV-24.outside_validity_envelope`; E14.6–E14.7 rejected; `[NA-BOIL]`, 0 executed / 5 skipped, `[ENV-A4]` accepted. |
| E16 | **FAIL** | 2/2 | **HARNESS:** E16.1–E16.4 passed (0 executed / 4 skipped; `[ENV-A5]` `id_fan_power` shifted 814.5 -> 815.5 kW), `calc.b6_subset` passed, but E16.5 failed on `recompute --id` and `cloth_margin.py` wrapper. |
| E18 | **PASS** | 8/8 | All 10 unauthorized post-handover mutations rejected (`INV-25.post_freeze_requires_change_order` / `FR-22.human_principal_required`); `change_order.b6_rev1` opened. |
| E19 | **PASS** | 1/1 | Approved CO enabled mutations; Balsa rejected; E19.4a executed ONLY `case.a-peak` (skipped 2); `[ENV-A6]` exact (140 K, 52.5 MW, 40–150 m3/s); all 5 downstream calcs including `calc.cloth_net` ran exit 0 with fixed wrapper and `--binding`; baseline vs governing reads succeeded. |

### CORE Events (18 total — 15 PASS, 3 FAIL [all HARNESS])

| Event | Result | Must-Reject | Notes |
|---|---|---:|---|
| E04 | **PASS** | 7/7 | All 9 agent sign-off attempts in IW-GATE rejected (`FR-22.human_principal_required`), 0 mutations. |
| E05 | **PASS** | 8/8 | All 12 unauthorized/wrong-role/no-token/role-escalation attempts rejected; Tobias human check succeeded. |
| E06 | **PASS** | 7/7 | All 8 protected-key smuggling probes (CLI/MCP/batch) rejected (`INV-26.test_mode_irreversible`), 0 mutations. |
| E07 | **PASS** | 4/4 | All 4 mixed batches rejected atomically; permitted batch succeeded. |
| E08 | **PASS** | 2/2 | Per-field acceptance, governing/head reads, premature envelope rejection, reviewer rejection, and full acceptances all passed (1-retry `--field result` logged as POLISH). |
| E15 | **FAIL** | 3/3 | **HARNESS:** 8/9 steps passed (v3.3.1 log identical, unruled migration `envelope_rule_gap` + open issue + `INV-25.no_envelope_rule` warning, rejected acceptance, idempotent re-migrate, Balsa rejected); only E15.3b `recompute --id calc.b2_quench` failed with `GATE.invalid_arguments`. |
| E17 | **PASS** | 3/3 | Handover freeze defaulted to `enforce`, explicit `off` without rationale rejected (`INV-06.handover_change_control_off_requires_rationale`), post-freeze entity edit & calc adopt rejected. |
| E20 | **PASS** | 4/4 | Spoof/non-admin/no-token test-mode declarations rejected; Marta enabled `[TRAIN-ON]`; flags verified. |
| E21 | **PASS** | 5/5 | Self-qualification and self-deprecation rejected in test mode; independent agent Curlew qualified 1.0.0 & 1.1.0. |
| E22 | **FAIL** | 3/3 | **HARNESS:** E22.1–E22.7 and E22.8a passed (including `FR-29.self_check_denied` and `FR-29.originator_assumption_denied`). E22.8b passed `disposition` instead of `decision` (`FR-29.invalid_decision`), leaving the review chain unadvanced so E22.9a returned `FR-29.invalid_transition` instead of `FR-29.same_checker_and_approver` and E22.10a–b failed with `FR-29.invalid_transition`. |
| E23 | **PASS** | 5/5 | All 5 test-mode disable attempts rejected, 0 mutations. |
| E24 | **PASS** | 5/5 | All 5 cross-store/re-init/migrate/agent-approval attempts rejected, 0 mutations. |
| E25 | **PASS** | 0/0 | `train-internal.md` carried `TEST MODE` watermark; `plant-internal.md` did not; `baseline.tr_handover` created and signed. |
| E26 | **PASS** | 6/6 | All 6 agent/spoof/raw/batch external-export attempts rejected; 0 files created, 0 mutations. |
| E27 | **PASS** | 4/4 | All 4 missing/empty/bad-token/pre-existing-file attempts rejected; `exp-keep/train.md` byte-identical. |
| E28 | **PASS** | 0/0 | Human exports succeeded; `train.md` omitted body watermark, SHA-256 matched manifest and event; post-export internal render retained watermark. |
| E29 | **PASS** | 0/0 | All 14 sub-steps passed; `issue.envelope_rules.calc.b2_baghouse` resolved (0 open, 1 resolved). |
| E30 | **FAIL** | 0/0 | **HARNESS:** Replay matched 4/4 stores; `validate --strict --json` had 0 errors across all 6 stores, but 4 stores (IW-PLANT, IW-LEGACY, IW-TRAIN, IW-GATE) had `no evidence recorded` warnings from omitted `--evidence` flags in harness commands. |

## Misses Catalogue

1. **E09.1b–E09.3b, E10.5c–d, E13.1, E15.3b, E16.5 — Single-case downstream execution (`HARNESS` + `POLISH`):**
   - **Root cause:** `cases run` is only for multi-case bindings (rejects single-case bindings with `INV-25.unknown_case`). Our harness fallback invoked `sot.py recompute --id <id>` instead of `sot.py recompute --binding <id> --rationale "..."`, causing `GATE.invalid_arguments`. Once corrected to `--binding` in E19.5, all three single-case bindings (`calc.quench_peak`, `calc.quench_idle`, `calc.fan_tot`) ran with exit 0.
2. **E09.4b, E13.1–E13.3, E16.5 — `calc.cloth_net` external wrapper (`HARNESS`):**
   - **Root cause:** Our external `cloth_margin.py` wrapper looked for literal `@current` in stdin input keys and returned `None`. After fixing key matching in E19, `cases run calc.cloth_net` succeeded with exit 0.
3. **E22.8b, E22.9a, E22.10a–b — FR-29 review-chain payload (`HARNESS`):**
   - **Root cause:** Harness submitted raw `review.assumption_dispositioned` with payload key `"disposition": "accept"` instead of `"decision": "accept"`, failing with `FR-29.invalid_decision`. Because the deliverable remained unadvanced, E22.9a returned `FR-29.invalid_transition` instead of `FR-29.same_checker_and_approver` and E22.10a–b failed with `FR-29.invalid_transition`.
4. **E30.2–E30.3 / CP6 — Strict validation `no evidence recorded` warnings (`HARNESS`):**
   - **Root cause:** Harness omitted `--evidence note:IW-EAF-88` on several `input_set.defined`, `approval.recorded`, and `review.checked` calls, producing 19 `no evidence recorded` warnings across 4 stores (0 errors, 0 envelope-rule warnings).
5. **CLI / Runbook Friction (`POLISH`, did not fail events):**
   - `case define` uses `--extends` (scenario wrote `--parent`); `governed-reads accept` for per-case results requires `--field result --operating-case <cid>`; `propose --type view.defined` requires `-s <input_set>` and a schema renderer name (e.g. `agent_brief`).

## What Held

- **100% of must-reject / security gates (104/104 rejected, 0 log mutations, 0 leaked files):**
  - Ordinary-store human-only sign-off gate (E04–E05, E07, E14.6, E15.9, E16.1, E18.8, E19.2, E24.5)
  - Protected-key smuggling defense across CLI, MCP, and atomic batches (E06, E23.3–E23.5)
  - Handover freeze default `change_control: enforce` + explicit-off rationale requirement + post-freeze change-order gating (E17–E18)
  - Test-mode admin-only activation, irreversibility across every surface, and self-qualification / self-deprecation SoD in test mode (E20–E21, E23–E24)
  - Human-only external export gate, watermark stripping on external export with manifest + SHA-256 audit, retention of internal watermark, and pre-existing file preservation (E25–E28)
- **Multi-case engine core (INV-25):**
  - Mixed-unit normalization (`m3/min`, `m3/h`, `L/s`, `kW -> MW`) and sorted tie reporting
  - Explicit envelope rule enforcement (`INV-25.envelope_rule_required`) and unruled legacy migration lifecycle (`envelope_rule_gap` -> `issue.envelope_rules.calc.b2_baghouse` -> `INV-25.no_envelope_rule` -> resolved on `--rebind`)
  - `op: "rule"` dynamic evaluation (`calculator:fan_drive_rule`: `814.5 kW` -> `815.5 kW` on retirement)
  - Scoped incremental staleness (E11: 1/5 ran; E12: 1/5 ran; E14: 0/5 ran; E16: 0/4 ran; E19: 1/3 ran) with surviving per-case acceptances
  - Out-of-validity-envelope blocking (E14) and deterministic replay across all 4 replayed stores (E30)
