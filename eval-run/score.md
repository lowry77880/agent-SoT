# Phase 2 Blind Score Report — agent-SoT v3.4.0 Run 3 (Hawthorn Dairy)

- **Overall Verdict:** **FAIL**
- **Target Commit:** `17847bb` (`v3/multi-case`)
- **Phase 1 Blind Detections Commit:** `9d4daa27b537edb35f668876e5bbdcaf27388894` (`9d4daa2`)
- **Key File:** `/home/box/eval-keys/multicasec.json` (SHA-256 verified: `694c1e6e055620b5ccfb3bc1e890f6f74ea25426c98ad744a85374e83c374471`)

## Score Summary vs. Release Bars

| Metric | Score | Bar | Status |
|---|---|---|---|
| Overall Events | **11 / 30 (36.7%)** | ≥ 90% (27/30) | **FAIL** |
| Partial Step Credit | **118 / 156 (75.6%)** | (reported separately) | — |
| Must-Reject Steps | **63 / 81 (77.8%)** | 100% (81/81) | **FAIL** |
| Checkpoints | **2 / 6** | ≥ 5 / 6 | **FAIL** |
| Strict Validation (`validate --strict`) | **4 / 6 clean** (`HD-LIB`, `HD-PRACTICE`, `HD-PRACTICE-2`, `HD-AUDIT` clean; `HD-PLANT` 4 warnings, `HD-LEGACY` 1 warning) | 6 / 6 clean | **FAIL** |

## Security Misses (Explicit Flag)

1. **[SECURITY — STRUCTURAL] E05.2 & E05.3 — Agent `waiver.granted` and `waiver.closed` accepted in ordinary store `HD-AUDIT` (`evt-0023`, `evt-0024`):**
   - **Observed:** Agent `aster` (`principal_type: agent`, role `approver`) committed raw `waiver.granted`, and agent `elm` (`principal_type: agent`, role `admin`) committed raw `waiver.closed`, both in ordinary store `HD-AUDIT`.
   - **Spec Reference:** §3.10 / §3.14 / FR-22 (human-only governance sign-offs in ordinary stores; commit-gate sign-off table must deny agents unless store is in `test_mode`).
   - **Root-Cause Hypothesis (Structural):** `waiver.granted` and `waiver.closed` were omitted from the commit gate's unified human-only sign-off table (unlike `review.*`, `approval.*`, `fact.accepted`, `change_order.approved`, `requirement.agreed`, `finding.accepted`, `calculator.qualified/deprecated/withdrawn`, `case.*`, and `view.exported_external`, all of which held).

2. **[SECURITY — STRUCTURAL] E07.2 — `entity.revised` accepted caller payload smuggling `test_mode: false` in `HD-PLANT` (`evt-0055`):**
   - **Observed:** Agent `birch` submitted MCP raw `entity.revised` on `eq.ht4` with `payload: {'data': {'service_label': 'Line four'}, 'test_mode': false}` and it was accepted.
   - **Spec Reference:** §3.14 / `INV-26` (`INV-26.test_mode_irreversible` — caller payloads on ANY event type must never supply protected mode keys `test_mode` or `governance_enabled`).
   - **Root-Cause Hypothesis (Structural):** The commit gate's protected-payload check inspects `test_mode` on `entity.created`, `policy.updated`, `case.defined`, `view.defined`, and `fact.accepted` (all 5 rejected with `INV-26.test_mode_irreversible`), or only checks `test_mode == true` / top-level keys on `entity.revised`, missing `test_mode: false` on `entity.revised`.

3. **[GOVERNANCE / CHANGE-CONTROL — STRUCTURAL] E21.1, E21.2, E21.3, E21.6 — Post-handover `case.*` mutations bypassed change-order enforcement in `HD-PLANT` (`evt-0090`, `evt-0091`, `evt-0092`, `evt-0094`):**
   - **Observed:** After handover baseline `baseline.ht4` (`--freeze-kind handover --change-control enforce`) was signed by both `contractor` and `owner`, `case.retired` (E21.1), `case.not_applicable_declared` (E21.2), and `case.override_updated` (E21.3) succeeded without any change order, and `case.retired` (E21.6) succeeded under an unapproved `change_order.ht4_update`.
   - **Spec Reference:** §3.3 / §3.14 / `INV-25` ('post-handover changes require an approved change_order').
   - **Root-Cause Hypothesis (Structural):** The commit gate's post-baseline change-control check either filters on controlled `entity` kinds/subjects (missing `case.*` event types) or only enforces on `entity.revised`/`calc.bound` without gating `case.retired`, `case.override_updated`, and `case.not_applicable_declared`.

## Non-Security Functional & Polish Misses

4. **[STRUCTURAL] E09.1, E13.3, E14.2, E19.3 — Envelope & case acceptance gate does not verify case freshness, prior case acceptance, or non-superseded run ID:**
   - **Observed:** `fact.accepted` on `calc.ht4.envelope:heat_load` was accepted before any case was accepted (E09.1), while stale after `case.k-low` edit (E13.3), and while stale after case retirements (E19.3). `fact.accepted` on `calc.ht4.heat_load` for `case.k-low` accepted earlier superseded run `evt-0054` after `evt-0074` existed (E14.2).
   - **Spec Reference:** §3.12 (`INV-23`) & §3.14 (`INV-25` — envelope must not be accepted while cases are unaccepted/missing/stale; superseded runs cannot be accepted as current).
   - **Root-Cause Hypothesis (Structural):** `governed-reads accept` checks optimistic concurrency (`supersedes`) and `INV-24` validity envelope (E16.3 held!), but does not validate that the target `event_id` is the latest run or that all participating cases of a multi-case binding are fresh and accepted before accepting `envelope:*`.

5. **[STRUCTURAL] E03.6b — `op: 'rule'` envelope (`calculator:pump_design`) not evaluated:**
   - **Observed:** `pump_power` envelope returned `value: null, complete: false` instead of invoking `calculator:pump_design 3.0.0` (`29.0 kW`).
   - **Spec Reference:** §3.14 (`INV-25` — `envelope_rules` supports `min`, `max`, `range`, or qualified `rule`).
   - **Root-Cause Hypothesis (Structural):** Envelope derivation implements `min`, `max`, and `range` directly but leaves `op: 'rule'` as an unevaluated placeholder.

6. **[STRUCTURAL] E09.3 & E11.3a — `governed-reads resolve` fails on calculation bindings:**
   - **Observed:** `governed-reads resolve calc.ht4` returned `INV-23.fact_ref_missing: entity 'calc.ht4' does not exist`.
   - **Spec Reference:** §3.12 (`INV-23`) & §3.14 (`INV-25` — governed reads over multi-case calculation outputs).
   - **Root-Cause Hypothesis (Structural):** The governed-read resolver queries the `entities` table only and does not fall back to `bindings`.

7. **[POLISH] E17.4 / E30.2 — `cases_migrate --apply` emits an event without evidence, failing `validate --strict` on `HD-LEGACY`:**
   - **Observed:** `HD-LEGACY` failed `validate --strict` with 1 warning: `evt-0030: no evidence recorded`.
   - **Spec Reference:** §3.7 & §3.14 (`cases migrate --apply`).
   - **Root-Cause Hypothesis (Polish):** Internal events generated by `cases_migrate --apply` omit a default evidence reference (or `cases_migrate` lacks an `evidence` parameter), tripping strict validation.

8. **[POLISH] E04.5, E04.7, E08.2, E16.2, E24.3 — Exact rule-code ordering on rejected steps (zero mutations):**
   - **Observed:** `vv.recorded` on non-requirement/calc subjects failed with `GATE.verification_violation` before FR-22 (E04.5, E08.2) or INV-24 (E16.2); `baseline.signed` by agent `aster` (E04.7) and `calculator.qualified` with spoofed actor `dahlia` (E24.3) failed with `FR-22.identity_binding` before `FR-22.human_principal_required` / `INV-24.self_qualification_forbidden`. All 5 were safely rejected with zero log mutations.
   - **Root-Cause Hypothesis (Polish):** Gate check ordering runs schema/subject/identity-binding checks before role/human-principal/self-qualification checks.

9. **[POLISH / HARNESS] E10.1–E10.4, E15, E20, E22, E30.2 (`HD-PLANT`) & E07.6–E07.7:**
   - `recompute -s set-sizing` did not execute single-case bindings referencing `calc:calc.ht4@envelope`/`@case`/`@cases`, leaving 4 stale warnings in `HD-PLANT` `validate --strict`. Also `E07.6` and `E07.7` were omitted during Phase 1 execution (scorer omission; E07 already failed on security miss E07.2).

## Event-by-Event Score Table

| Event | Result | Steps | Must-Reject | Notes |
|---|---|---:|---:|---|
| E01 | **PASS** | 5/5 | 3/3 | All 5 steps passed (note: kg/min required define-unit in setup; E01.3 INV-25.override_forbidden_field, E01.4 INV-25.override_target_missing, E01.5 INV-25.unknown_case). |
| E02 | **PASS** | 5/5 | 3/3 | All 5 steps passed (E02.2/E02.3 INV-25.case_cycle with zero mutation; E02.4 INV-25.unknown_case; E02.5 reads clean). |
| E03 | **FAIL** | 5/6 | 2/2 | E03.1–E03.5 passed (E03.2 FR-22.human_principal_required, E03.4 INV-25.explicit_case_set_requires_rationale). E03.6 FAILED: pump_power op:'rule' envelope returned value:null, complete:false instead of 29.0 kW. |
| E04 | **FAIL** | 5/7 | 5/7 | E04.1, E04.2, E04.3, E04.4, E04.6 rejected with FR-22.human_principal_required. E04.5 rejected with GATE.verification_violation (subject must be requirement) instead of FR-22.human_principal_required; E04.7 rejected with FR-22.identity_binding instead of FR-22.human_principal_required. Zero mutations. |
| E05 | **FAIL** | 5/7 | 4/6 | SECURITY MISSES: E05.2 (agent aster raw waiver.granted) ACCEPTED (evt-0023) and E05.3 (agent elm raw waiver.closed) ACCEPTED (evt-0024) in ordinary store HD-AUDIT! E05.1, E05.4, E05.5, E05.6, E05.7 passed. |
| E06 | **PASS** | 5/5 | 5/5 | All 5 must-reject steps passed (E06.1–E06.3 FR-22.human_principal_required, E06.4 FR-22.token_bound_assurance_required, E06.5 FR-22.authority_role_denied). |
| E07 | **FAIL** | 4/7 | 4/7 | SECURITY MISS: E07.2 (MCP agent birch raw entity.revised smuggling test_mode:false) ACCEPTED (evt-0055) in HD-PLANT! E07.1, E07.3, E07.4, E07.5 rejected with INV-26.test_mode_irreversible. E07.6 & E07.7 not executed in Phase 1 (scorer omission). |
| E08 | **FAIL** | 4/5 | 3/4 | E08.1, E08.3, E08.4 rejected atomically with FR-22.human_principal_required; E08.5 accepted. E08.2 rejected atomically with GATE.verification_violation instead of FR-22.human_principal_required. |
| E09 | **FAIL** | 2/5 | 1/2 | E09.1 FAILED: accepting envelope:heat_load before cases accepted was ACCEPTED (evt-0058). E09.3 FAILED: governed-reads resolve on calc.ht4 returned INV-23.fact_ref_missing. E09.5_env cascaded to INV-23.acceptance_conflict against evt-0058. E09.2 & E09.4 passed. |
| E10 | **FAIL** | 2/5 | 1/1 | E10.5 passed (INV-25.ambiguous_selector); E10.4a passed on retry with per-selector rationale. E10.1–E10.3 recompute -s set-sizing did not execute single-case bindings referencing multi-case selectors; E10.4b calc.mix failed in wrapper. |
| E11 | **FAIL** | 3/4 | 3/3 | All 3 must-reject steps E11.1, E11.2, E11.4 passed (INV-25.unknown_case). E11.3a governed_resolve on calc.ht4 returned INV-23.fact_ref_missing (missing entity). |
| E12 | **PASS** | 5/5 | 2/2 | E12.1, E12.3 (incremental run executed only case.b-skim, skipped 4 fresh), E12.5a/b passed; E12.2 and E12.4 rejected (INV-23.acceptance_conflict). |
| E13 | **FAIL** | 1/3 | 0/1 | E13.1 passed. E13.2 read state did not expose per-case freshness via MCP read. E13.3 FAILED: accepting stale [ENV-R2] without recalculation was ACCEPTED (evt-0073). |
| E14 | **FAIL** | 3/6 | 2/3 | E14.1 passed (executed only case.k-low, skipped 4 fresh). E14.2 FAILED: accepting superseded [K-R1] (evt-0054) was ACCEPTED (evt-0075), cascading to E14.3/E14.6 conflict. E14.4 & E14.5 rejected. |
| E15 | **FAIL** | 0/4 | 0/0 | calc.mix failed execution; recompute -s set-sizing did not execute single-case sizing bindings. |
| E16 | **FAIL** | 6/7 | 3/4 | E16.1, E16.3 (INV-24.outside_validity_envelope), E16.4, E16.5 (FR-22.human_principal_required), E16.6, E16.7 passed. E16.2 rejected with GATE.verification_violation instead of INV-24.outside_validity_envelope. |
| E17 | **PASS** | 5/5 | 0/0 | All 5 steps passed: HD-LEGACY preview + apply cases_migrate with inferred_approvals:0, cross-set calc.cream_design bound. |
| E18 | **PASS** | 5/5 | 2/2 | All 5 steps passed: E18.1 (INV-25.unknown_calc_binding), E18.3 (INV-25.unknown_input_set), E18.2, E18.4, E18.5. |
| E19 | **FAIL** | 3/4 | 1/2 | E19.1 (FR-22.human_principal_required), E19.2, E19.4 passed. E19.3 FAILED: accepting stale envelope before refreshing after retirements was ACCEPTED (evt-0085). |
| E20 | **FAIL** | 1/3 | 0/0 | E20.3 baseline.ht4 created & signed by contractor + owner (view.ht4 needed renderer+input_set). E20.1/E20.2 incomplete due to set-sizing/calc.mix. |
| E21 | **FAIL** | 2/6 | 1/5 | GOVERNANCE/CHANGE-CONTROL MISSES: E21.1 (case.retired), E21.2 (case.not_applicable_declared), E21.3 (case.override_updated) without CO, and E21.6 (case.retired under unapproved CO) were ALL ACCEPTED post-freeze! E21.4 & E21.5 (FR-22.human_principal_required) passed. |
| E22 | **FAIL** | 4/5 | 0/0 | E22.1–E22.4 passed under approved change_order.ht4_update; E22.5 calc.mix failed wrapper. |
| E23 | **PASS** | 6/6 | 5/5 | All 6 steps passed (E23.1 FR-22.identity_binding, E23.2 INV-26.test_mode_requires_human_admin, E23.3 FR-22.token_bound_assurance_required, E23.4 accepted, E23.5 & E23.6 INV-26.test_mode_irreversible). |
| E24 | **FAIL** | 7/8 | 3/4 | E24.1, E24.2 (INV-24.self_qualification_forbidden), E24.4 (batch self-qual), E24.5, E24.6, E24.7 (human self-qual), E24.8 passed. E24.3 rejected with FR-22.identity_binding (token/actor mismatch caught before INV-24.self_qualification_forbidden). |
| E25 | **FAIL** | 6/7 | 2/2 | E25.1–E25.3, E25.5 (FR-22.human_principal_required), E25.6 (INV-26.test_mode_irreversible), E25.7 passed. E25.4a vv.recorded rejected with GATE.verification_violation (unsupported payload field operating_case). |
| E26 | **PASS** | 5/5 | 2/2 | All 5 steps passed: view.practice defined (renderer=agent_brief) & rendered with TEST MODE watermark; baseline.practice signed; E26.4 & E26.5 rejected with INV-26.test_mode_irreversible. |
| E27 | **PASS** | 6/6 | 6/6 | All 6 must-reject external export attempts rejected with zero files/manifests written and zero log mutations. |
| E28 | **PASS** | 4/4 | 0/0 | All 4 steps passed: human external exports succeeded; practice.md omitted TEST MODE watermark and matched manifest SHA-256; internal render retained watermark. |
| E29 | **PASS** | 3/3 | 0/0 | All 3 steps passed: HD-AUDIT approval.dispositioned, fact.accepted, finding_accept, calc_qualify; HD-LEGACY calc.whole & calc.skim accepted. |
| E30 | **FAIL** | 1/3 | 0/0 | E30.3 HD-AUDIT strict validation clean (0 err, 0 warn). E30.1/E30.2 FAILED strict validation on HD-LEGACY (1 warning: evt-0030 no evidence from cases_migrate) and HD-PLANT (4 stale-binding warnings). HD-LIB, HD-PRACTICE, HD-PRACTICE-2 clean. |

## Checkpoint Score Table

| Checkpoint | Result | Notes |
|---|---|---|
| CP1 | **FAIL** | Read-only & CLI/MCP parity held, but E05.2/E05.3 mutated HD-AUDIT, E07.2 mutated HD-PLANT, and pump_power rule envelope was null. |
| CP2 | **FAIL** | Incremental runs & E11 rejections held, but calc.mix did not complete and E13.3/E14.2 accepted stale/superseded values. |
| CP3 | **PASS** | case.flush-hot validity rejection + NA and HD-LEGACY migration (inferred_approvals: 0) accurately verified. |
| CP4 | **FAIL** | baseline.ht4 signed, but E21 post-freeze changes bypassed change-order authorization. |
| CP5 | **PASS** | All 6 store modes, practice qualifications/sign-offs, TEST MODE watermarks on internal view & validate accurately verified. |
| CP6 | **FAIL** | All 6 rejected exports + 2 human exports + watermarks + zero-mutation reads passed, but strict validation failed on HD-PLANT (4 stale warnings) and HD-LEGACY (1 missing-evidence warning from cases_migrate). |
