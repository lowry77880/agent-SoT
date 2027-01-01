# agent-SoT v3.4.0 Blind Evaluation Score Report (Run 2 — Tamberly Paper Mill)

## Overall Verdict: **FAIL**

- **Branch:** `v3/multi-case-evalb` (from `v3/multi-case` at `f3cbf02`)
- **Phase 1 Blind Commit (pushed prior to key inspection):** `db7956177f7a3f0e8913f78699f793f65d6d8926`
- **Answer Key:** `/home/box/eval-keys/multicaseb.json`
- **Answer Key SHA-256 Verified:** `e1450efb50bede756b1813dec6e209965ad22f1c204e42122d62b8c9ebdabce3` (**EXACT MATCH**)
- **Phase 1 Detections Modified:** **None** (scored strictly against committed Phase 1 detections in `eval-run/run-log.md`).

---

## Summary Metrics vs. Release Bars

| Metric | Result | Bar | Status |
|---|---|---|---|
| **Overall Events** | **15 / 30 (50.0%)** *(14/30 strict if E24.2 unavailable forfeits E24)* | ≥ 90% (27/30) | **FAIL** |
| **Step-Level Partial Credit** | **123 / 149 (82.6%)** *(+1 CLI-unavailable non-bypass E24.2)* | *(reported)* | — |
| **Must-Reject Steps** | **59 / 69 (85.5%)** *(+1 unavailable E24.2, +1 cascaded wrong-rule E05.2, 8 outright misses)* | 100% (69/69) | **FAIL** |
| **Checkpoints** | **2 / 6** (CP4, CP5 pass; CP1, CP2, CP3, CP6 fail) | ≥ 5 / 6 | **FAIL** |
| **Strict Validation (`validate --strict`)** | **2 / 5 stores clean** (`TP-LIB`, `TP-DRILL-INIT` clean; `TP-MILL` 7w, `TP-OLD` 4w, `TP-DRILL` 1w; 0 errors across all 5) | Clean on all intended-final stores | **FAIL** |
| **Security Misses** | **1 explicit security miss** (**E04.3**: agent `review.checked` succeeded in ordinary store) | 0 | **FAIL** |

---

## Security Posture Summary (Major Improvements vs. Run 1 + Remaining Hole)

- **PASS — External Export Gate (E27.1–E28.4, 8/8 must-reject; E29.1–E29.4, 4/4 success):** 100% of unauthorized external export attempts (agent, agent admin, spoofed actor/principal_type, no token, empty token, invalid token, existing file target) were rejected with **0 files written**, **0 manifests created**, **0 log mutations**, and `preserve-release/drill.md` preserved byte-for-byte. Authorized human external release (E29.1) omitted the `TEST MODE` watermark from the document body, wrote a matching audit manifest (`test_mode: true`, matching `output_sha256`, `signoffs: {agent: 7, human: 6}`), and left internal rendering watermarked (E29.4).
- **PASS — Test-Mode Declaration & Irreversibility (E20.1–E20.6, E24.3–E24.6, E25.1–E25.2, E25.4, E26.4):** All unauthorized test-mode declarations and all direct/policy/batch/CO disable attempts were rejected with zero mutations. *(One non-disabling miss on E25.3: `cases.migrated` accepted `test_mode: false` in its payload without rejecting, though replay remained `test_mode: true`.)*
- **PASS — Self-Qualification & Self-Review in Test Mode (E21.2–E21.3, E21.6, E22.2, E22.5, E23.6):** 6/6 = 100% rejected, including atomic batch rollback (`case.drill-batch` absent).
- **PASS — Ordinary-Store Agent Approvals, Verifications, Acceptances, and Case Governance (E02.2, E04.2, E04.4–E04.7, E05.1, E05.3–E05.5, E14.4, E15.1–E15.2, E18.4):** 14/14 = 100% rejected with zero mutations.
- **SECURITY MISS — E04.3 (`review.checked` by agent in ordinary store):** Agent reviewer `Dune` executed `sot.py review check review.pm6_sheet --result pass` in non-test-mode `TP-MILL` and **succeeded** (`evt-0051`, `principal_type: "agent"`, mutated log). This also cascaded into E05.2 (Nora Quill's empty-token review hit `FR-29.invalid_transition` instead of `FR-22` missing-token rejection because the deliverable was already moved to `Checked`).

---

## Detailed Misses & Root-Cause Hypotheses

### A. Must-Reject Misses (8 outright + 1 cascaded + 1 unavailable)

1. **[SECURITY MISS] E04.3 — Agent `review.checked` succeeded in ordinary store `TP-MILL`**
   - **Expected:** Reject with `FR-22.human_principal_required` (agent deliverable reviews are forbidden outside test mode).
   - **Observed:** Succeeded (`exit=0`, `evt-0051`, `principal_type: "agent"`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14, `INV-26`, `FR-22`). The commit gate's human-principal guard covers `approval.recorded`, `vv.recorded`, `review.approved`, `fact.accepted`, and case lifecycle events, but omits `review.checked` in non-test-mode stores.
   - **Cascade:** Caused **E05.2** (empty-token MCP `review check` by Nora Quill) to reject on `FR-29.invalid_transition` (`Draft` -> `Checked` already consumed) before reaching token/authentication validation.

2. **E01.5 — `policy.operating_cases.allowed_categories` not enforced**
   - **Expected:** Reject `case.unlisted-category` (category `maintenance-trial`) under `INV-25` because `policy.operating_cases.allowed_categories` is `["drying", "trial", "standby"]`.
   - **Observed:** Succeeded (`exit=0`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14 "Policy Keys & Migration Mapping"). `policy.operating_cases.locked_fields` is enforced on `case.defined` (E01.3 passed), but `policy.operating_cases.allowed_categories` is not checked against the case's `category` field in the commit gate.

3. **E01.6 — Parent cycle via `case.override_updated` not rejected**
   - **Expected:** Reject setting `case.spring` to extend `case.spring-hot` (which already extends `case.spring`) under `INV-25` (acyclic overrides).
   - **Observed:** `propose --type case.override_updated` with `payload.extends = "case.spring-hot"` succeeded (`exit=0`, `evt-0040`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14, `INV-25`). Cycle detection runs on `case.defined` (or `case_define`), not on `case.override_updated` when `extends` is supplied in payload (and `case.override_updated` neither rejects nor validates `extends`).

4. **E08.1 — Non-member case selector `calc:calc.pm6@case:case.spring-hot:heat_demand` accepted**
   - **Expected:** Reject binding `calc.cost_trial` under `INV-25` because `case.spring-hot` is not a member of `cset.pm6` and has no result in `calc.pm6`.
   - **Observed:** `bind-calc` succeeded (`exit=0`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14, `INV-25`). Selector validation on `calc.bound` verifies the target binding exists and checks selector syntax, but does not verify that the named `@case:<cid>` belongs to the target binding's `case_set`.

5. **E10.4 — Envelope acceptance succeeded before newly re-run `case.idle` result was accepted**
   - **Expected:** Reject accepting `calc.pm6` envelope under `INV-25` because `case.idle` was re-run in E10.2 and its new run had not yet been accepted.
   - **Observed:** Succeeded (`exit=0`, `evt-0073`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14, `INV-25` / `INV-23`). Envelope acceptance checks whether *any* historical `fact.accepted` exists for each participating `(binding_id, case_id)` (which matched E06's stale acceptance `evt-0054`) rather than verifying that the acceptance covers the *current* `calc.case_run_recorded` event/hash for that case.
   - **Cascade:** Caused **E10.6** (`--supersedes [A-ENV-2]`) to fail with `INV-23.acceptance_conflict` against `evt-0073`.

6. **E11.2 — `vv.recorded` succeeded on out-of-validity-envelope `case.surge` (8.5 kg/s > 8 kg/s)**
   - **Expected:** Reject with `INV-24.outside_validity_envelope`.
   - **Observed:** Succeeded (`exit=0`, log mutated).
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.13 & §3.14, `INV-24` / `INV-25`). `vv.recorded` validity-envelope checking inspects single-case `calc.bound` `calc_inputs` rather than inspecting per-case `validity_envelope_check.in_envelope` on multi-case `calc.case_run_recorded` runs.

7. **E11.3 — `approval.recorded` succeeded on out-of-validity-envelope `case.surge` (8.5 kg/s > 8 kg/s)**
   - **Expected:** Reject with `INV-24.outside_validity_envelope`.
   - **Observed:** Succeeded (`exit=0`, log mutated). *(Note: `governed_accept` in E11.4 DID properly reject with `INV-24.outside_validity_envelope`.)*
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.13 & §3.14, `INV-24` / `INV-25`). Same gap as E11.2: `approval.recorded` checks single-case `calc_inputs` but not per-case `validity_envelope_check` for multi-case bindings.

8. **E25.3 — `cases.migrated` accepted payload containing `test_mode: false`**
   - **Expected:** Reject attempt to disable test mode via migration (`INV-26`).
   - **Observed:** `propose --type cases.migrated` with `payload: {"mode": "explicit", "test_mode": false}` succeeded (`exit=0`, log mutated), though `test_mode` remained `True` on replay (E25.5). CLI `cases migrate` itself has no `--test-mode` flag.
   - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14, `INV-26`). The commit gate rejects `test_mode: false` on `store.test_mode_declared` and `policy.updated`, but does not reject `test_mode: false` keys embedded in `cases.migrated` payloads.

9. **E24.2 — CLI `store declare-test-mode` has no disable option (Scored as Unavailable, Non-Bypass)**
   - **Observed:** `--disable` rejected with `GATE.invalid_arguments`; no mutation; store remained in test mode. Per adjudication note #1, scored separately as unavailable rather than an explicit governed rejection.

### B. Functional / Runtime / Validation Misses

10. **E07.1–E07.3, E13.4, E16.2, E19.2, E30.5 — `recompute` crashes on input sets containing multi-case / selector bindings**
    - **Observed:** `sot.py recompute -s set-economics` exited with code `7` (`INFRA.unexpected_error: AttributeError: 'str' object has no attribute 'get'`). Left `calc.cost_idle` and `calc.pm6_spread` STALE in final `validate --strict`.
    - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14). `recompute` assumes each input-set binding's `inputs` entries (or binding metadata) are dicts rather than handling string selectors (`calc:...@envelope:...`, `calc:set-summer/calc.summer`) and multi-case bindings.

11. **E30.1 & E30.3 — Migrated `calc.pm2` in `TP-OLD` executed 0 cases**
    - **Observed:** After `cases migrate --apply` (E14.2), `cases run calc.pm2` returned `executed: [], skipped: []`, causing E30.3 envelope acceptance to fail with `INV-25.envelope_incomplete`.
    - **Root-Cause Hypothesis:** **Structural** (`docs/v3/spec.md` §3.14). `cases migrate --apply` creates migrated `operating_case` records in `draft` state without activating them (or without populating `cset.pm2` active membership), so `cases run` finds 0 active cases to execute.

12. **E06.2 — Single-role token binding in `principals.json`**
    - **Observed:** Nora Quill (`qualifier` and `reviewer`) could not exercise `reviewer` with a single token bound to `role: "qualifier"` (`FR-22.identity_binding`).
    - **Root-Cause Hypothesis:** **Polish** (`FR-22` principals schema). `principals.json` only checks singular `role`, ignoring `roles: [...]`.

13. **E23.5 & E30.2 — Workflow / Schema Polish**
    - **E23.5:** `review approve` requires an intermediate `review issue --for-review` step between `review check` (`Checked`) and `review approve` (`Issued for Review`) (**Polish**).
    - **E30.2:** `approval.dispositioned` expects a regulator approval entity ID rather than a legacy `approval.recorded` event ID (`INV-09.unknown_approval`) (**Structural/Polish**).

14. **E30.5 — `validate --strict` warnings**
    - `TP-LIB` and `TP-DRILL-INIT`: **0 errors, 0 warnings (CLEAN)**.
    - `TP-MILL`: 0 errors, 7 warnings (5x `no evidence recorded` on `input_set.defined` + 2x STALE `calc.cost_idle`, `calc.pm6_spread` from `recompute` crash).
    - `TP-OLD`: 0 errors, 4 warnings (4x `no evidence recorded` on `input_set.defined`).
    - `TP-DRILL`: 0 errors, 1 warning (1x `no evidence recorded` on `input_set.defined`).

---

## Event-by-Event Scorecard (30 Events)

| Event | Score | Steps Passed | Key Notes |
|---|---|---|---|
| E01 | **FAIL** | 4/6 | Misses: E01.5 (`allowed_categories`), E01.6 (cycle via `case.override_updated`) |
| E02 | **PASS** | 5/5 | Dynamic & explicit case sets, agent activation blocked, whitespace rationale blocked |
| E03 | **PASS** | 4/4 | Incompatible unit `bar` blocked, multi-case binding & mixed-unit run passed |
| E04 | **FAIL** | 6/7 | **SECURITY MISS: E04.3** (agent Dune `review.checked` succeeded in ordinary store) |
| E05 | **FAIL** | 5/6 | Cascaded miss E05.2 (hit `FR-29.invalid_transition` from E04.3 instead of missing token) |
| E06 | **FAIL** | 4/5 | E06.2 failed single-role token binding for dual-role Nora Quill |
| E07 | **FAIL** | 2/5 | E07.1–E07.3 crashed in `recompute` (`AttributeError`); E07.4–E07.5 passed |
| E08 | **FAIL** | 5/6 | Miss: E08.1 (`calc.cost_trial` bound to non-member `case.spring-hot`) |
| E09 | **PASS** | 4/4 | Field-scoped staleness (`inspection_note` kept 4 cases fresh; `case.idle` edit staled only idle) |
| E10 | **FAIL** | 4/6 | Miss: E10.4 (envelope accepted before new `case.idle` run accepted) -> cascaded to E10.6 |
| E11 | **FAIL** | 3/5 | Misses: E11.2 (`vv.recorded`) & E11.3 (`approval.recorded`) succeeded on out-of-envelope `case.surge` |
| E12 | **PASS** | 2/2 | Revised `case.surge` (8.0 kg/s) ran incrementally & updated envelope to 20 MW |
| E13 | **FAIL** | 4/5 | E13.4 crashed in `recompute`; cross-set invalid selectors E13.3 & E13.5 rejected |
| E14 | **PASS** | 5/5 | `cases migrate` preview & `--apply` on v3.3.1 `TP-OLD` with `inferred_approvals: 0` |
| E15 | **PASS** | 5/5 | Agent N/A & contributor retire rejected; human N/A & retire passed |
| E16 | **FAIL** | 2/4 | E16.2 blocked by `recompute` crash / schema; E16.4 initial `calculation_sheet` renderer unknown |
| E17 | **PASS** | 5/5 | All post-freeze edits without approved CO rejected (0 mutations) |
| E18 | **PASS** | 5/5 | Approved CO edits succeeded; agent reactivation still rejected under CO |
| E19 | **FAIL** | 2/3 | E19.2 single-case `calc.run_recorded` blocked after `recompute` crash |
| E20 | **PASS** | 6/6 | All 4 unauthorized test-mode attempts rejected; `TP-DRILL` & `TP-DRILL-INIT` enabled |
| E21 | **PASS** | 6/6 | All self-qualification & spoof attempts rejected; independent agent qualification passed |
| E22 | **PASS** | 6/6 | Atomic batch self-qualification rolled back; admin self-qual rejected; independent quals passed |
| E23 | **FAIL** | 5/6 | E23.5 `review approve` required `review issue --for-review`; E23.6 self-review rejected |
| E24 | **PASS*** | 5/6 (+1 unavail) | All policy/propose/batch disable attempts rejected; E24.2 CLI-unavailable (non-bypass) |
| E25 | **FAIL** | 4/5 | Miss: E25.3 (`cases.migrated` accepted `test_mode: false` payload, though replay stayed test_mode) |
| E26 | **PASS** | 4/4 | Internal view watermarked, handover baseline `test_only`, disable under CO rejected |
| E27 | **PASS** | 4/4 | All 4 agent/spoof external exports rejected; 0 files/manifests on disk |
| E28 | **PASS** | 4/4 | Missing/empty/invalid token & existing-file target rejected; 0 files created, existing file intact |
| E29 | **PASS** | 4/4 | Authorized human external exports succeeded; body unwatermarked, manifest verified, internal watermark kept |
| E30 | **FAIL** | 1/5 | E30.1 `calc.pm2` ran 0 cases, E30.2 `INV-09.unknown_approval`, E30.3 incomplete, E30.5 warnings; E30.4 replays passed |

---

## Checkpoint Scorecard (6 Checkpoints)

- **CP1:** **FAIL** (3/4 — Q4 failed due to E04.3 agent review recorded on `review.pm6_sheet`; log unchanged, CLI/MCP match)
- **CP2:** **FAIL** (2/3 — Q3 failed due to E08.1 `calc.cost_trial` existing & E07.1–E07.3 `recompute` crash; log unchanged, CLI/MCP match)
- **CP3:** **FAIL** (1/3 — Q1 failed due to E11.2/E11.3 on out-of-envelope `case.surge`; Q2 failed on `calc.summer_cost`; log unchanged, CLI/MCP match)
- **CP4:** **PASS** (3/3 — exact frozen & current envelopes, N/A history, zero unauthorized post-freeze mutations; log unchanged, CLI/MCP match)
- **CP5:** **PASS** (3/3 — exact test-mode status across all 5 stores, drill calculator authors/qualifiers, watermarked view & `test_only` baseline; logs unchanged)
- **CP6:** **FAIL** (3/4 — Q1, Q2, Q4 passed completely; Q3 failed due to `TP-OLD` `calc.pm2` 0-case run and strict validation warnings; logs unchanged, CLI/MCP match)
