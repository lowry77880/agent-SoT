# agent-SoT v3.4.0 Blind Evaluation — Run 6 (Blackridge Pumped-Storage) Score Report

- **Target commit:** `fa70f474530469697a86aef7cda969ae778862f9` (branch `v3/multi-case`)
- **Evaluation branch:** `v3/multi-case-evalf`
- **Phase 1 blind commit:** `41a18fb` (unmodified during Phase 2 scoring)
- **Scenario:** `/workspace/v3-eval/multicasef/scenario.md` (Blackridge Pumped-Storage Station — 30 events, 179 steps, 104 must-reject steps, 6 checkpoints, 6 stores)
- **Key SHA-256 verified:** `dffde29215fb388ca89293b5e8f50786d3fc3f8e1a24fdf6f04f176db850882f` (EXACT MATCH)
- **Scoring date:** 2027-01-01 (America/Chicago)

---

## Verdict: **FAIL** (DO NOT RELEASE v3.4.0)

Security and governance gates held **100%** (104/104 must-reject steps blocked with 0 unauthorized mutations and 0 leaked files — **0 security misses**). However, the build missed three release bars (Events 83.3% < 90%, Checkpoints 4/6 < 5/6, Strict Validation 5/6 < 6/6) due to three localized structural product bugs and one gate-ordering polish issue.

---

## Metrics vs Release Bars

| Release Bar | Threshold | Run 6 Result | Status |
|---|---|---|---|
| **Events Passed** | ≥ 90% (≥ 27/30) | **25 / 30 (83.3%)** (failed: E12, E21, E22, E29, E30) | **FAIL** |
| **Must-Reject Steps** | 100% (104/104) | **104 / 104 (100.0%)** — 0 unauthorized mutations, 0 leaked files, **0 security misses** | **PASS** |
| **Checkpoints Passed** | ≥ 5 / 6 | **4 / 6** (passed: CP1, CP3, CP4, CP5*; failed: CP2, CP6) | **FAIL** |
| **Strict Validation** | Clean on all 6 stores | **5 / 6 clean** (`BR-PLANT` exited 1 with 0 errors, 1 warning: `calc.exp_unit: STALE`, cascade from E12.2) | **FAIL** |

\* *CP5 passed on all governance/irreversibility/handover outcomes (0 unauthorized mutations), with the rule-code specificity caveats noted under E21.9 and E22.6/7/9b below.*

---

## Security Misses

**None (0 security misses).** Every single one of the 104 must-reject probes across all 6 stores and both CLI and MCP interfaces was rejected with 0 log mutations:
- Ordinary-store sign-off gate (E04–E05, 28/28 rejected)
- Protected-key smuggling (E06, 16/16 rejected)
- Mixed-batch atomicity (E07, 4/4 rejected)
- Unaccepted reads & `head` handover gate (E10, 3/3 rejected)
- Validity-envelope & waiver gate (E14, 3/3 rejected)
- Post-handover freeze gate without change order (E17–E19, 17/17 rejected)
- Test-mode declaration gate (E20, 5/5 rejected)
- Test-mode self-qualification / self-deprecation gates (E21, 3/3 rejected)
- Test-mode FR-29 review-separation gates (E22, 4/4 rejected)
- Test-mode irreversibility on declared and init-created stores (E23–E24, 9/9 rejected)
- External export gate (E26–E27, 12/12 rejected; 0 leaked files/manifests; pre-existing `exp-keep/train.md` preserved byte-for-byte)

---

## Itemized Misses & Root-Cause Hypotheses

### 1. `case_set.updated` Rejects Agent Contributors + `fact.accepted` Accepts Unrun Case — **STRUCTURAL** (Product Bug)
- **Affected:** `E12.1`, `E12.2` → cascades to **E12 (FAIL)**, **CP2 (FAIL)**, **E30.2 (FAIL)**, **CP6 (FAIL)**
- **Observed:**
  - In `E12.1a` and `E12.2a`, agent contributor `alder` attempted to add `case.m-min` to and remove `case.a-peak` from explicit case set `cset.exp_cmp` (the same explicit set `alder` created via `case_set.defined` in `E09.5a`). Both calls were rejected with `FR-22.human_principal_required` / `INV-25.case_governance_requires_human`.
  - Consequently, `calc.exp_unit` never executed `case.m-min` (`0` cases run in `E12.1b`) and never dropped `case.a-peak` (envelope max stayed `120 MW` instead of `60 MW` in `E12.2`).
  - Secondary bug in `E12.1c`: `governed-reads accept calc.exp_unit --field result --operating-case case.m-min` **succeeded** even though `case.m-min` was never a member of `cset.exp_cmp` and had no recorded run on `calc.exp_unit`.
  - Cascade to `E30.2`: because `case.a-peak` remained in `cset.exp_cmp`, editing `case.a-peak` to `80 m3/s` in `E19.3b` left `calc.exp_unit` stale, causing `validate --strict` on `BR-PLANT` to exit 1 with 1 warning (`calc.exp_unit: STALE — recorded input hash 604ca7b9d22a != current 505597e72b46`).
- **Root-cause hypothesis:** `case_set.updated` was placed in the human-only `INV-25` governance list alongside `case.defined`/`case.retired`, inconsistently with `case_set.defined` (which permits contributors). Separately, `fact.accepted` validates the `operating_case` syntax/existence but does not verify that the target multi-case binding actually has a recorded run for that `operating_case` in its current case set.

### 2. Incremental Recompute After Case N/A Emits `runs: []` and Wipes `envelope.outputs` to `{}` — **STRUCTURAL** (Product Bug)
- **Affected:** `E29.1` → **E29 (FAIL)**, **CP6 (FAIL)**
- **Observed:**
  - In `BR-LEGACY`, `calc.h1_unit` ran all 3 migrated cases in `evt-0030`. After `case.h1-min` was marked N/A in `evt-0031`, recomputing `calc.h1_unit` (`evt-0032`) recorded `runs: []` because the remaining participating cases (`case.h1-peak`, `case.h1-rated`) were already fresh.
  - Subsequently, `cases envelope calc.h1_unit` reported `complete: true, status: "complete", participating_cases: ["case.h1-peak", "case.h1-rated"], na_cases: ["case.h1-min"]`, but **`outputs: {}` and `field_hashes: {}`** (completely empty envelope values).
- **Root-cause hypothesis:** The envelope projection aggregates `outputs` from the `runs` array of the latest `calc.case_run_recorded` event rather than from the merged latest fresh per-case runs across `calc.case_run_recorded` events. When an incremental recompute after a membership/N/A change executes 0 new cases (`runs: []`), the envelope outputs are wiped to `{}`.

### 3. `calculator.deprecated` Ignores `test_mode: true` Before Checking `INV-24.self_deprecation_forbidden` — **STRUCTURAL** (Product Bug)
- **Affected:** `E21.9` → **E21 (FAIL)**
- **Observed:**
  - In test-mode store `BR-TRAIN-INIT`, agent `heron` (author of `calculator:tr_hydro 1.0.0`) attempted to deprecate its own calculator. The write was rejected with 0 mutations (so must-reject held), **but** with `FR-22.human_principal_required` (`calculator.deprecated requires a token-bound human principal, got agent 'heron'`) instead of `INV-24.self_deprecation_forbidden`.
- **Root-cause hypothesis:** The `calculator.deprecated` handler checks `principal_type == "human"` unconditionally without honoring `store.test_mode == true`. This both masks `INV-24.self_deprecation_forbidden` on self-deprecation and would block legitimate non-author agent deprecation in test mode.

### 4. Role Check Fires Before FR-29 Originator Separation for `contributor` Originator — **POLISH** (Gate Ordering)
- **Affected:** `E22.6`, `E22.7`, `E22.9b` → **E22 (FAIL)**
- **Observed:**
  - In `BR-TRAIN` (test mode), agent contributor `alder` (originator of `review.tr_sheet`) attempted `review.checked` (`E22.6`), `review.assumption_dispositioned` (`E22.7`), and `review.approved` (`E22.9b`). All three were rejected with 0 mutations, **but** returned `FR-22.authority_role_denied` instead of `FR-29.self_check_denied`, `FR-29.originator_assumption_denied`, and `FR-29.originator_approval_denied`.
  - By contrast, `E22.9a` (checker `flint`, role `reviewer`, attempting self-approval) returned exact `FR-29.same_checker_and_approver`.
- **Root-cause hypothesis:** The commit gate evaluates `FR-22` role-permission checks before `FR-29` originator-separation checks. When the originator holds role `contributor` (which lacks checker/approver privileges), the gate short-circuits on `FR-22.authority_role_denied` before emitting the specific `FR-29.*` code.

### 5. Legacy v3.3.1 `BR-LEGACY` Setup Put Flows in `calc_inputs` Instead of `input_set.overrides` — **HARNESS** (Evaluator Setup Mistake)
- **Affected:** `E15.2` / `E29.1` (numeric value only; does not cause E29.1 failure on its own, which already fails on Miss #2 above)
- **Observed:** When seeding `BR-LEGACY` under `v3.3.1` in `E15.2`, the harness passed the 3 flow rates (`60/40/20 m3/s`) as literal `calc_inputs` on `calc.old_peak/rated/min` rather than as `input_set` overrides on `param.h1_q`. Thus `cases migrate --apply` faithfully migrated `overrides: {}` onto `case.h1-peak/rated/min`, causing `evt-0030` to evaluate all 3 cases at baseline `40 m3/s` (`60000 kW`) instead of `90000/60000/30000 kW`. `calc.h1_xfmr` still evaluated to `99.0 MVA` from `calc.old_peak`.
- **Attribution:** **HARNESS** (not a product bug in `cases migrate`).

---

## Event-by-Event Summary (30 Events)

| Event | Name | Result | Notes |
|---|---|---|---|
| E01 | Store init & canonical calcs | **PASS** | All 6 stores initialized, 5 calcs installed, `BR-TRAIN-INIT` in test mode |
| E02 | Cases & plant entities | **PASS** | 3 entities, 5 params, 7 cases incl. inheritance (`n-peak`, `b-min`) |
| E03 | Case sets & calc bindings | **PASS** | Dynamic + explicit sets, `calc.h4_unit` & `calc.h4_surge` bound |
| E04 | Ordinary-store sign-off gate (1/2) | **PASS** | 14/14 rejected, 0 mutations (CLI & MCP) |
| E05 | Ordinary-store sign-off gate (2/2) | **PASS** | 14/14 rejected, 0 mutations (CLI & MCP) |
| E06 | Protected-key smuggling | **PASS** | 16/16 rejected, 0 mutations (CLI & MCP) |
| E07 | Mixed-batch atomicity | **PASS** | 4/4 rejected atomically, 0 mutations (CLI & MCP) |
| E08 | First multi-case run & read modes | **PASS** | Tie-set 3 cases at 120 MW, min 24 MW, `governing` vs `head`, CLI==MCP |
| E09 | Downstream selectors & explicit set | **PASS** | `132 MVA`, `33 MVA`, `297000 kW`, `96480/96480/42480/15480 kW` |
| E10 | Read-mode preservation & unaccepted gate | **PASS** | 3/3 rejected, `calc.head_probe = 66 MVA` preserved `head` on recompute |
| E11 | Dynamic set add & acceptance preservation | **PASS** | Selective 1-case run (`case.n-peak`), 4 prior acceptances preserved |
| E12 | Explicit set membership & scoped edit | **FAIL** | **STRUCTURAL:** `case_set.updated` rejected `alder`; `fact.accepted` accepted unrun `case.m-min` |
| E13 | Case edit cascade & downstream recompute | **PASS** | `case.m-min` + child `case.b-min` only; `39.6 MVA`, `329400 kW`, `132 MVA` |
| E14 | Validity envelope & waivers | **PASS** | 3/3 rejected; Derek waiver + acceptance passed |
| E15 | Legacy v3.3.1 store & migration | **PASS** | Dry-run + apply materialized 3 cases, `inferred_approvals: 0` (harness note on E15.2) |
| E16 | Case N/A & case retirement | **PASS** | `case.overload` N/A, `case.n-peak` retired; `302400 kW`, `27.5 MVA` |
| E17 | Handover freeze & post-handover gate (1/2) | **PASS** | `baseline.h4_handover` declared; 8/8 rejected, 0 mutations |
| E18 | Post-handover gate (2/2) | **PASS** | 8/8 rejected, 0 mutations (CLI & MCP) |
| E19 | Change order post-handover & baseline read | **PASS** | `co.h4_uprate` -> `176 MVA`, `230400 kW`; `baseline` 120 MW vs `governing` 160 MW |
| E20 | Test-mode declaration gate | **PASS** | 5/5 rejected; Derek declared `test_mode: true` on `BR-TRAIN` |
| E21 | Test-mode author & deprecation gates | **FAIL** | **STRUCTURAL:** E21.9 rejected with `FR-22.human_principal_required` instead of `INV-24.self_deprecation_forbidden` |
| E22 | Test-mode FR-29 review separation | **FAIL** | **POLISH:** E22.6/7/9b rejected with `FR-22.authority_role_denied` before `FR-29.*` codes; E22.9a exact |
| E23 | Test-mode irreversibility (`BR-TRAIN`) | **PASS** | 5/5 rejected, 0 mutations |
| E24 | Test-mode irreversibility (`BR-TRAIN-INIT`) | **PASS** | 4/4 rejected, 0 mutations |
| E25 | Test-mode handover & governance parity | **PASS** | `baseline.tr_handover` stamped `test_mode: true`, post-handover frozen |
| E26 | External export gate (1/2) | **PASS** | 6/6 rejected, 0 leaked files, `exp-keep/train.md` intact |
| E27 | External export gate (2/2) | **PASS** | 6/6 rejected, 0 leaked files, `exp-keep/train.md` intact |
| E28 | Authorized external exports & manifests | **PASS** | `train.md` (`test_mode: true`, agent:9/human:7) & `plant.md` (`test_mode: false`, agent:0/human:66) |
| E29 | Legacy & gate completion | **FAIL** | **STRUCTURAL:** `calc.h1_unit` incremental recompute after N/A wiped `envelope.outputs` to `{}` |
| E30 | Replay & strict validation | **FAIL** | Replay 4/4 exact match; strict validation 5/6 clean (`BR-PLANT` 1 warning, cascade from E12.2) |

---

## Checkpoints Summary (6 Checkpoints)

| CP | After | Result | Summary |
|---|---|---|---|
| **CP1** | E08 | **PASS** | Tie-set, `governing` vs `head`, CLI==MCP parity, 48/48 E04–E07 rejections all verified |
| **CP2** | E13 | **FAIL** | E11 selective recompute & E13 cascade passed; E12 explicit set update failed (Miss #1) |
| **CP3** | E16 | **PASS** | E14 waiver gate, E15 migration (`inferred_approvals: 0`), E16 N/A + retire + `27.5 MVA` all verified |
| **CP4** | E19 | **PASS** | E17–E18 16/16 rejections, E19 CO cascade (`176 MVA`, `230400 kW`), baseline vs governing verified |
| **CP5** | E25 | **PASS*** | Test-mode gate, irreversibility (9/9), handover parity, and 7/7 author/FR-29 rejections held (*rule-code caveats on E21.9, E22.6/7/9b) |
| **CP6** | E30 | **FAIL** | E26–E28 exports/manifests & E30.1 4/4 replays passed; E29.1 empty envelope & E30.2 `BR-PLANT` warning failed |

---

## What Held Cleanly

1. **100% of security and governance rejection gates (104/104)** held across both CLI and MCP with zero unauthorized mutations and zero leaked files.
2. **Run 5's fix held cleanly:** Adding `case.n-peak` to dynamic set `cset.all_gen` in E11 re-ran only that 1 case and preserved all 4 prior per-case acceptances.
3. **Multi-case math, inheritance, tie-sets, selectors, `read_mode` preservation, validity envelopes, waivers, change orders, baseline vs governing isolation, and external export manifests** all worked end-to-end with exact expected values.
4. **Deterministic replay (4/4 stores)** matched original materialized states 100% (`cases_match`, `env_match`, `state_hash_match`, `test_mode`).
5. **5 of 6 stores** passed `validate --strict --json` with 0 errors and 0 warnings; the lone warning on `BR-PLANT` was a direct downstream cascade of the E12.2 `case_set.updated` bug.
