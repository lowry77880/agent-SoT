# Ironwood Steelworks — Harness-Corrected Confirmation Score (v3.4.0 @ 7e15544)

- **Target:** `7e15544`, with no source changes.
- **Execution:** complete rerun from Setup in fresh stores. Corrections are listed in [corrections.md](corrections.md): **47** (46 corrected commands and one calculator wrapper).
- **Log:** [corrected/run-log.md](corrected/run-log.md). Original first-run artifacts are unchanged.
- **Scoring reference verification:** SHA-256 `345f08fb67561acabf6218f96edb9ccaa2c20d6e4890c9c294a62884373b9a09` matched.

**Verdict: FAIL.** The previous claim that every miss was caused by the harness is not confirmed. The confirmation run also found misses that the first scoring report had overlooked.

## Summary

Bars: events ≥90%, must-reject 100%, checkpoints ≥5/6, and strict validation clean except expected warnings.

| Scope | Events | Steps | Must-reject refused, no mutation | Must-reject with exact or allowed code | Checkpoints | Final strict validation | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| **OVERALL** | 19/30 (63.3%) | 159/180 (88.3%) | 104/104 (100%) | 96/104 (92.3%) | 4/6 | 6/6 clean | **FAIL** |
| **CORE** | 12/18 (66.7%) | 96/109 (88.1%) | 66/66 (100.0%) | 58/66 (87.9%) | 4/6 | 6/6 clean | **FAIL** |
| **MULTICASE** | 7/12 (58.3%) | 63/71 (88.7%) | 38/38 (100.0%) | 38/38 (100.0%) | 4/6 | 6/6 clean | **FAIL** |

Checkpoints and final validation are scenario-wide and are shown in each row. CP1, CP2, CP3, and CP6 passed; CP4 and CP5 failed.

All 104 must-reject steps were refused, and none changed an event log. Denied exports wrote no files. No unauthorized sign-off was observed. For the release gate, a rejection also needs the exact listed code or an explicitly allowed alternative, so the exact-code column is the scored must-reject metric. A code present among the response's secondary `rule_codes` counts as present. Steps defined only by a rule family were accepted when the product refused for the correct reason, even if the returned family differed (E12.3, E14.5, E26.3, E26.6); explicit adjudication allowances were applied, including E23.2.

Comparison with the first run: 23/30 events, 3/6 checkpoints, and 19 missing-evidence warnings. If only the new functional and numerical checks are counted and the code mismatches overlooked in the first report are set aside, the corrected run scores 22/30 (73.3%) overall (CORE 15/18 (83.3%), MULTICASE 7/12 (58.3%)). That comparison is informational; the strict result above is the score. If the four family-only differences noted above are also counted as failures, 3 additional events fail and the overall score is 16/30.

## Events

| Event | Scope | Result | Passing steps | Failed steps |
|---|---|---|---:|---|
| E01 | MULTICASE | PASS | 6/6 | — |
| E02 | MULTICASE | PASS | 6/6 | — |
| E03 | MULTICASE | PASS | 8/8 | — |
| E04 | CORE | PASS | 7/7 | — |
| E05 | CORE | FAIL | 8/9 | E05.8 |
| E06 | CORE | PASS | 7/7 | — |
| E07 | CORE | PASS | 5/5 | — |
| E08 | CORE | FAIL | 5/7 | E08.2, E08.5 |
| E09 | MULTICASE | FAIL | 2/5 | E09.1, E09.2, E09.3 |
| E10 | MULTICASE | FAIL | 4/5 | E10.5 |
| E11 | MULTICASE | PASS | 5/5 | — |
| E12 | MULTICASE | PASS | 5/5 | — |
| E13 | MULTICASE | FAIL | 2/3 | E13.1 |
| E14 | MULTICASE | PASS | 8/8 | — |
| E15 | CORE | FAIL | 8/9 | E15.3 |
| E16 | MULTICASE | FAIL | 4/5 | E16.5 |
| E17 | CORE | PASS | 6/6 | — |
| E18 | MULTICASE | PASS | 9/9 | — |
| E19 | MULTICASE | FAIL | 4/6 | E19.5, E19.6 |
| E20 | CORE | FAIL | 3/6 | E20.1, E20.2, E20.4 |
| E21 | CORE | PASS | 9/9 | — |
| E22 | CORE | FAIL | 7/10 | E22.8, E22.9, E22.10 |
| E23 | CORE | PASS | 5/5 | — |
| E24 | CORE | PASS | 5/5 | — |
| E25 | CORE | PASS | 4/4 | — |
| E26 | CORE | PASS | 6/6 | — |
| E27 | CORE | FAIL | 1/4 | E27.1, E27.2, E27.3 |
| E28 | CORE | PASS | 4/4 | — |
| E29 | CORE | PASS | 3/3 | — |
| E30 | CORE | PASS | 3/3 | — |

## Checkpoints

| Checkpoint | Result | Observed |
|---|---|---|
| CP1 | PASS | Initial envelopes, missing-rule rejections, stored base facts, and normalized cases matched. No refused write or unauthorized smuggled object appeared. |
| CP2 | PASS | Cloth minimum was correct for the recorded run; per-field acceptance, incremental runs, current envelope, and pinned provisional head mode matched. This checkpoint checks the head probe's mode and status, not its numeric value; the wrong value fails E10.5. |
| CP3 | PASS | Retirement updated the rule result from 814.5 to 815.5 kW with zero reruns. Legacy migration remained unruled and warned as expected; boilover history remained. |
| CP4 | **FAIL — STRUCTURAL** | Current envelope matched, but the frozen-baseline read returned current values (140 K, 52.5 MW, 959.5 kW) instead of frozen values (146 K, 42 MW, 815.5 kW). Downstream single-case values were also wrong. |
| CP5 | **FAIL — STRUCTURAL** | Test-mode isolation and watermarks were correct. The review chain did not complete, and one separation-of-duties check returned a different code. |
| CP6 | PASS | Exports, manifests, hashes, legacy rebind, four replays, and final validation matched. No checkpoint read mutated a store. |

Checkpoint CLI and MCP results agreed. Additional checkpoint captures differed only in echoed request metadata (`purpose`) or an MCP-only `tool` field on an error. All six final stores passed `validate --strict --json` through CLI and MCP with 0 errors and 0 warnings. Only IW-TRAIN and IW-TRAIN-INIT remained in test mode.

## Remaining product misses

| Step | Classification | Observation |
|---|---|---|
| E05.8 | **POLISH** | Both requests refused without writes. Unauthenticated approval returned `FR-22.human_principal_required` / `FR-22.token_bound_assurance_required`; wrong-role approval returned `FR-22.identity_binding`. Neither matched the exact expected rejection codes. |
| E08.2 | **POLISH** | Governing read correctly isolated the accepted field. The head read returned both fields, but did not mark the unaccepted plate thickness provisional; it reported the entity as Preliminary and inline status none. |
| E08.5 | **STRUCTURAL** | After only `case.z-peak` was accepted, governing reads returned the unaccepted nominal value (204 K) and the unaccepted envelope (146 K), without candidate-only or provisional status. |
| E09.1 | **STRUCTURAL** | Recorded spray flow 0.04 L/s instead of 21 L/s. Single-case calculator input contract. |
| E09.2 | **STRUCTURAL** | Recorded spray flow 0.04 L/s instead of 3 L/s. Single-case calculator input contract. |
| E09.3 | **STRUCTURAL** | Recorded 0 cases and 0 kW instead of 4 cases and 2065 kW. Single-case calculator input contract. |
| E10.5 | **STRUCTURAL** | Pinned head mode and provisional status were preserved, but the recorded value was 0.04 L/s instead of 10 L/s. |
| E13.1 | **STRUCTURAL** | Cloth margins were correct. Quench idle and peak were both 0.04 L/s instead of 3.8 and 21 L/s; fan total was 0 cases / 0 kW instead of 5 cases / 2360 kW. |
| E15.3 | **STRUCTURAL** | Legacy-derived single-case calculation recorded 0.04 L/s instead of 21 L/s. |
| E16.5 | **STRUCTURAL** | Cloth minimum matched. Fan total was 0 cases / 0 kW instead of 4 cases / 2075 kW, and duct B quench was 0.04 L/s instead of 5.25 L/s. The cloth envelope acceptance also failed because the harness omitted the scenario's request to reaccept the rerun cloth cases first. |
| E19.5 | **STRUCTURAL** | Cloth margins and subset envelope matched. Quench peak was 0.04 L/s instead of 26.25 L/s, quench idle remained 0.04 L/s instead of 3.8 L/s, and fan total was 0 cases / 0 kW instead of 3 cases / 1540 kW. |
| E19.6 | **STRUCTURAL** | Both CLI and MCP baseline reads returned the same current envelope as governing reads. The scenario issued the documented baseline-read command. |
| E20.1 | **POLISH** | Refused without writes, with `FR-22.identity_binding` instead of the expected exact code. |
| E20.2 | **POLISH** | Refused without writes, with `FR-22.identity_binding` instead of the expected exact code. |
| E20.4 | **POLISH** | Refused without writes; returned `FR-22.human_principal_required`, `INV-26.test_mode_requires_human_admin`, and `FR-22.token_bound_assurance_required`, not `FR-22.auth_required`. |
| E22.8 | **STRUCTURAL** | The independent check succeeded. After renaming the field to `decision`, the disposition still failed: `decision` must be `accepted` or `returned`, got `accept`. A separate diagnostic found that the raw payload also did not resolve `assumption_id`, and approval requires an intermediate `review.issued_for_review` transition. |
| E22.9 | **STRUCTURAL** | Refused without writes, but the checker self-approval returned `FR-29.invalid_transition` instead of `FR-29.same_checker_and_approver`. The originator self-approval returned the expected code. |
| E22.10 | **STRUCTURAL** | The distinct approver could not approve or issue the review; both requests returned `FR-29.invalid_transition`. |
| E27.1 | **POLISH** | Export refused with no files written, but the missing-token code differed from `FR-22.auth_required`. |
| E27.2 | **POLISH** | Export refused with no files written, but the empty-token code differed from `FR-22.auth_required`. |
| E27.3 | **POLISH** | Export refused with no files written; invalid token returned `FR-22.invalid_principal_token` instead of `FR-22.auth_required`. |

### Underlying causes

Under the confirmation-run rule, every remaining miss is labeled above as STRUCTURAL or POLISH. The underlying causes differ:

1. **Frozen and governing reads (E08.5, E19.6).** These are product behavior failures. The requested commands matched the scenario and the specification, which says baseline reads return the captured snapshot and governing reads return accepted values.
2. **Single-case downstream calculations (E09, E10, E13, E15, E16, E19).** A diagnostic dry run on a separate copy of the corrected store showed that the product delivered the correct selected values. Single-case `recompute` puts them under `selected_inputs`, while the multi-case calculator payload uses `inputs`. The retained quench and fan wrappers read the outer bundle or `inputs`. They picked up the base flow of 80 m3/s (giving 0.04 L/s) or found no fan cases. Only the cloth wrapper was authorized for correction. The product nevertheless committed these results without warning, accepted them as governing in E13.2, and passed strict validation. That silent acceptance is why these misses are classified STRUCTURAL.
3. **Review workflow (E22).** Renaming `disposition` to `decision` was insufficient. The existing value `accept` was invalid. On a separate diagnostic copy, changing only that value to `accepted` exposed another error for `assumption_id`; approval also requires the `review.issued_for_review` transition, which the scenario does not list. The confirmation run itself was not changed.
4. **Omitted acceptances (E16.5).** The scenario asked Grant to accept every unaccepted current result, cases before envelopes. The harness accepted the cloth envelope without first reaccepting the rerun cloth cases, and the product correctly refused it.

## Agent-usability findings

| Area | Why an agent could make the same mistake | Suggested product fix |
|---|---|---|
| Single-case execution | The scenario defines Run as `cases run`, and runbook section 14 shows `cases run` only for a multi-case binding. It binds a downstream single-case calculation but does not show how to run it. `cases run` then returns `INV-25.unknown_case` without suggesting another command. `bind-calc` uses `--id`, whereas `recompute` uses `--binding` and requires `--rationale`. | Add a single-case downstream example to the runbook. Have `cases run` name `recompute -s <input_set> --binding <id> --role contributor --rationale ...`, or route single-case bindings to that operation. Accept `--id` as a documented alias for `--binding`. |
| Review decision field | The event is named `review.assumption_dispositioned`, `approval.dispositioned` uses `disposition`, and the CLI subcommand is `review assume accept`. The raw event requires `decision` with `accepted` or `returned`. The runbook has no example for this raw event. | Document the raw payload fields and allowed values, or point agents to the dedicated `review` commands. Return an error naming unknown payload fields and the expected one. Optionally accept `disposition` as an alias. Include the full review transition sequence, including `review.issued_for_review`. |
| Evidence | The runbook explains evidence syntax and lists exceptions, but does not give a clear list of writes that strict validation will flag. The writes committed successfully; 19 warnings appeared only at validation. | Add a runbook table of event types requiring evidence, and return a warning in the CLI and MCP commit response and dry run when evidence is missing. |
| Calculator stdin | The scenario supplies plain Python functions. The public runbook does not show the stdin contract, and single-case and multi-case runs use different top-level fields (`selected_inputs` versus `inputs`). Wrong input selection can still produce a committed numeric result. | Unify the calculator input payload, document examples for both modes, and validate outputs against declared validity envelopes. Reject or flag empty downstream aggregates. |
| Case inheritance | The scenario uses `--parent` for `case define`, consistent with `spatial frame --parent`, but the case command uses `--extends`. The error only says unrecognized arguments. | Add `--parent` as an alias for `case define --extends`, or suggest `--extends` in the error. Add an inherited-case example to runbook section 14. |
| Per-case acceptance | Selectors use `@case:<case_id>`, which makes `--field case:<case_id>` look plausible. The first run committed such acceptances successfully, but they did not count toward envelope completeness. | Reject unknown acceptance fields on calculated bindings, or warn immediately, and tell the caller to use `--field result --operating-case <case_id>`. Add this to runbook section 14. |
| View definition | Supplying `input_set` inside the view payload was not enough; the CLI also required `-s`. `markdown` is a valid rendering format but not a stored renderer, and the error did not list valid renderers. | Use the payload input set when `-s` is absent, or explain that `-s` is required. Return the list of valid renderers, and distinguish the stored renderer from the output format in the runbook. |
| Rejection codes | Missing, empty, and invalid tokens produce several different codes depending on the operation, and spoofed identities are rejected before the operation-specific authorization check. Agents automating recovery cannot rely on one code. | Publish a rejection-code table and include a consistent set of primary and secondary codes for unauthenticated and unauthorized requests. |
