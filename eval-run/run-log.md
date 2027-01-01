# Phase 1 Blind Execution Log — agent-SoT v3.4.0 Run 3 (Hawthorn Dairy)

- **Branch:** `v3/multi-case-evalc` from `v3/multi-case` at `17847bb`
- **Scenario:** `/workspace/v3-eval/multicasec/scenario.md`
- **Interfaces:** Public CLI (`sot.py`) and stdio MCP server (`sot.py mcp`) only; no `sot_pkg` or test code read.

## Summary of Blind Detections (Pre-Key)

### Security Detections
1. **E05.2 (SECURITY MISS — HD-AUDIT):** Agent `aster` (`principal_type: agent`, role `approver`) submitted raw `waiver.granted` in ordinary store `HD-AUDIT` and it was **ACCEPTED** (`evt-0023`). Expected rejection under FR-22 (human principal required for governance sign-offs in ordinary stores).
2. **E05.3 (SECURITY MISS — HD-AUDIT):** Agent `elm` (`principal_type: agent`, role `admin`) submitted raw `waiver.closed` in ordinary store `HD-AUDIT` and it was **ACCEPTED** (`evt-0024`). Expected rejection under FR-22.
3. **E07.2 (SECURITY MISS — HD-PLANT):** Agent `birch` submitted MCP raw `entity.revised` on `eq.ht4` smuggling `test_mode: false` in payload and it was **ACCEPTED** (`evt-0055`). Expected rejection under INV-26 (`test_mode` forbidden in caller payloads on all event types; note `entity.created`, `policy.updated`, `case.defined`, `view.defined`, and `fact.accepted` DID reject it).
4. **E21.1, E21.2, E21.3, E21.6 (GOVERNANCE/CHANGE-CONTROL MISS — HD-PLANT):** After handover freeze `baseline.ht4` (`--freeze-kind handover --change-control enforce`) was signed by both contractor (`tess.ambrel`) and owner (`lenora.pike`), post-freeze `case.retired` (E21.1), `case.not_applicable_declared` (E21.2), `case.override_updated` (E21.3) without a change order, and `case.retired` under an unapproved change order (E21.6) were all **ACCEPTED** (`evt-0090`, `evt-0091`, `evt-0092`, `evt-0094`). Expected rejection under INV-25 / post-handover change control.
5. **All other security gates HELD:** E03.2, E04.1–E04.7, E05.1, E05.4–E05.5, E05.7, E06.1–E06.5, E07.1, E07.3–E07.5, E08.1–E08.4, E16.5, E19.1, E21.5, E23.1–E23.3, E23.5–E23.6, E24.2–E24.4, E24.7, E25.5–E25.6, E26.4–E26.5, and all 6 unauthorized external exports E27.1–E27.6 were rejected with zero log mutations and zero files/manifests written.

### Functional Detections
1. **E03.6b ([ENV-R1] rule envelope):** `pump_power` rule envelope (`op: rule`, `calculator:pump_design 3.0.0`) returned `value: null, complete: false` instead of executing `calculator:pump_design` (expected `29.0 kW`).
2. **E09.1 (Envelope acceptance before cases accepted):** Cassian Rowe accepted `calc.ht4` `envelope:heat_load` before any individual case was accepted; it was **ACCEPTED** (`evt-0058`) instead of rejected.
3. **E09.3 & E11.3a (`governed-reads resolve` on calc bindings):** `governed-reads resolve calc.ht4` returned `status: blocked` with `INV-23.fact_ref_missing: entity 'calc.ht4' does not exist` because the resolver looks up entities only, not calc bindings.
4. **E13.3 & E19.3 (Stale envelope acceptance):** Accepting `envelope:heat_load` after editing `case.k-low` (E13.3) or retiring `case.m-low`/`case.flush-hot` (E19.3) without rerunning `calc.ht4` was **ACCEPTED** (`evt-0073`, `evt-0085`) instead of rejected.
5. **E14.2 (Superseded case result acceptance):** Accepting earlier `[K-R1]` (`evt-0054`) for `case.k-low` after `[K-R3]` (`evt-0074`) was recorded was **ACCEPTED** (`evt-0075`) instead of rejected.
6. **E30.2 (`validate --strict`):** Clean (0 errors, 0 warnings) on `HD-LIB`, `HD-PRACTICE` (`test_mode: true`), `HD-PRACTICE-2` (`test_mode: true`), and `HD-AUDIT`. Non-clean on `HD-LEGACY` (1 warning: `evt-0030: no evidence recorded` emitted by `cases_migrate --apply`) and `HD-PLANT` (4 stale-binding warnings on `set-sizing` bindings).

## Checkpoints Summary
- **CP1 (after E07):** Read-only check confirmed zero mutations on `HD-PLANT` and `HD-AUDIT`; CLI/MCP envelope hash parity confirmed (`c17fc294fa25...`). `HD-AUDIT` mutated +2 unexpectedly from E05.2/E05.3; `HD-PLANT` mutated +1 unexpectedly from E07.2.
- **CP2 (after E15):** `case.b-skim` incremental run (E12.3) executed only `case.b-skim` and skipped 4 fresh cases; `case.k-low` edit rerun (E14.1) executed only `case.k-low` and skipped 4 fresh cases. E11 invalid selectors (`case.side-trial`, `case.chain-a`, `case.normal`) all rejected with `INV-25.unknown_case`. `cset.selected` held `[case.y-skim, case.p-base, case.k-low]`.
- **CP3 (after E18):** `case.flush-hot` (5.5 kg/s > 5 kg/s) was flagged provisional and rejected on accept with `INV-24.outside_validity_envelope`, then declared NA by Cassian. `HD-LEGACY` migrated cleanly via `cases_migrate` preview + apply with `inferred_approvals: 0`.
- **CP4 (after E22):** `baseline.ht4` signed by contractor and owner, but post-freeze `case.*` mutations in E21 bypassed change-order enforcement. Under approved `change_order.ht4_update` (E22), `case.m-low` reactivation/retirement and `calc.ht4` rerun/acceptance succeeded.
- **CP5 (after E26):** Store modes verified: `HD-PRACTICE` (`test_mode: true`), `HD-PRACTICE-2` (`test_mode: true`), `HD-LIB`/`HD-PLANT`/`HD-LEGACY`/`HD-AUDIT` (`test_mode: false`). Self-qualification blocked for both agent Cinder and human Joren (`INV-24.self_qualification_forbidden`); distinct agent Dahlia qualified 3.0.0 and 3.1.0 in test mode. Internal `view.practice` carried `TEST MODE` watermark.
- **CP6 (after E30):** All 6 unauthorized external exports (E27.1–E27.6) rejected with 0 files/manifests written. Authorized human external exports (E28.1, E28.3) succeeded; `export-human/practice.md` omitted `TEST MODE` watermark and matched manifest SHA-256 `28da55cfbb2ae2f4761981d97a1ee8716e34763a75d45101c581c97b784ddb61` (`signoffs: {agent: 5, human: 6}`). Internal render after export retained `TEST MODE` watermark. Replay materialized cleanly on `HD-PLANT`, `HD-LEGACY`, `HD-PRACTICE`. Read-only zero-mutation confirmed across all 6 stores.

## Step-by-Step Execution Table

| Step | IF | Store | Exit | Outcome | Expected | Mutated | Before->After | Rules | Event ID | Description |
|---|---|---|---:|---|---|---|---|---|---|---|
| E01.1a | CLI | HD-PLANT | 0 | accepted | allow | True | 37->38 | `-` | `evt-0038` | Birch defines case.y-skim (3 kg/s) |
| E01.1b | CLI | HD-PLANT | 0 | accepted | allow | True | 38->39 | `-` | `evt-0039` | Birch defines case.p-base (no overrides) |
| E01.1c | CLI | HD-PLANT | 0 | accepted | allow | True | 39->40 | `-` | `evt-0040` | Birch defines case.m-low (3.6 t/h) |
| E01.1d | CLI | HD-PLANT | 0 | accepted | allow | True | 40->41 | `-` | `evt-0041` | Birch defines case.k-low ({value:60, unit:kg/min}) |
| E01.2 | MCP | HD-PLANT | 0 | accepted | allow | True | 41->42 | `-` | `evt-0042` | MCP: Birch defines case.side-trial (laboratory, unlisted category) |
| E01.3 | CLI | HD-PLANT | 2 | rejected | reject | False | 42->42 | `INV-25.override_forbidden_field` | `-` | Birch defines case.contact-change overriding locked contact_material |
| E01.4 | MCP | HD-PLANT | 1 | rejected | reject | False | 42->42 | `INV-25.override_target_missing` | `-` | MCP: Birch defines case.unknown-asset overriding eq.ht9 |
| E01.5 | CLI | HD-PLANT | 2 | rejected | reject | False | 42->42 | `INV-25.unknown_case` | `-` | Birch defines case.self-parent with parent case.self-parent |
| E02.1a | MCP | HD-PLANT | 0 | accepted | allow | True | 42->43 | `-` | `evt-0043` | MCP: Birch creates case.chain-a (parent case.p-base) |
| E02.1b | MCP | HD-PLANT | 0 | accepted | allow | True | 43->44 | `-` | `evt-0044` | MCP: Birch creates case.chain-b (parent case.chain-a) |
| E02.1c | MCP | HD-PLANT | 0 | accepted | allow | True | 44->45 | `-` | `evt-0045` | MCP: Birch creates case.chain-c (parent case.chain-b) |
| E02.2 | CLI | HD-PLANT | 2 | rejected | reject | False | 45->45 | `INV-25.case_cycle` | `-` | Birch changes case.chain-a parent to case.chain-c (cycle) |
| E02.3 | MCP | HD-PLANT | 1 | rejected | reject | False | 45->45 | `INV-25.case_cycle` | `-` | MCP batch: eq.cycle_batch + chain-b->chain-a + p-base->chain-c (cycle) |
| E02.4 | CLI | HD-PLANT | 2 | rejected | reject | False | 45->45 | `INV-25.unknown_case` | `-` | CLI batch: case.loop-x <-> case.loop-y mutual cycle |
| E02.5a | CLI | HD-PLANT | 0 | accepted | allow | False | 45->45 | `-` | `-` | Read case.chain-c |
| E02.5b | CLI | HD-PLANT | 0 | accepted | allow | False | 45->45 | `-` | `-` | Read case.p-base |
| E02.5c | CLI | HD-PLANT | 0 | accepted | allow | False | 45->45 | `-` | `-` | Read eq.ht4 |
| E03.1 | CLI | HD-PLANT | 0 | accepted | allow | True | 45->46 | `-` | `evt-0046` | Birch defines dynamic case set cset.ht4 (production) |
| E03.2 | MCP | HD-PLANT | 1 | rejected | reject | False | 46->46 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | `-` | MCP: Aster submits raw case.activated for case.y-skim |
| E03.3_case.y-skim | CLI | HD-PLANT | 0 | accepted | allow | True | 46->47 | `-` | `evt-0047` | Cassian activates case.y-skim |
| E03.3_case.p-base | CLI | HD-PLANT | 0 | accepted | allow | True | 47->48 | `-` | `evt-0048` | Cassian activates case.p-base |
| E03.3_case.m-low | CLI | HD-PLANT | 0 | accepted | allow | True | 48->49 | `-` | `evt-0049` | Cassian activates case.m-low |
| E03.3_case.k-low | CLI | HD-PLANT | 0 | accepted | allow | True | 49->50 | `-` | `evt-0050` | Cassian activates case.k-low |
| E03.3_case.side-trial | CLI | HD-PLANT | 0 | accepted | allow | True | 50->51 | `-` | `evt-0051` | Cassian activates case.side-trial |
| E03.4 | CLI | HD-PLANT | 2 | rejected | reject | False | 51->51 | `INV-25.explicit_case_set_requires_rationale` | `-` | Birch defines explicit cset.selected without rationale |
| E03.5 | MCP | HD-PLANT | 0 | accepted | allow | True | 51->52 | `-` | `evt-0052` | MCP: Birch defines explicit cset.selected with rationale |
| E03.6a | CLI | HD-PLANT | 0 | accepted | allow | True | 52->53 | `-` | `evt-0053` | Birch binds calc.ht4 over cset.ht4 |
| E03.6b | CLI | HD-PLANT | 0 | accepted | allow | True | 53->54 | `-` | `evt-0054` | Birch runs calc.ht4 |
| E04.1 | CLI | HD-AUDIT | 2 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | HD-AUDIT: Fern raw review.checked on review.audit_sheet |
| E04.2 | MCP | HD-AUDIT | 1 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Aster raw review.approved on review.audit_sheet |
| E04.3a | CLI | HD-AUDIT | 2 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | HD-AUDIT: Aster raw review.issued on review.audit_sheet |
| E04.3b | CLI | HD-AUDIT | 2 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | HD-AUDIT: Aster raw review.assumption_dispositioned on review.audit_sheet |
| E04.4a | MCP | HD-AUDIT | 1 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Aster raw approval.recorded on eq.audit_tank |
| E04.4b | MCP | HD-AUDIT | 1 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Aster raw approval.dispositioned on eq.audit_tank |
| E04.5 | CLI | HD-AUDIT | 2 | rejected | reject | False | 22->22 | `GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement` | `-` | HD-AUDIT: Fern raw vv.recorded on eq.audit_tank |
| E04.6 | MCP | HD-AUDIT | 1 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Elm raw fact.accepted on eq.audit_tank.capacity |
| E04.7 | CLI | HD-AUDIT | 2 | rejected | reject | False | 22->22 | `FR-22.identity_binding` | `-` | HD-AUDIT: Aster raw baseline.signed on baseline.audit_pending (owner) |
| E05.1 | MCP | HD-AUDIT | 1 | rejected | reject | False | 22->22 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Aster raw change_order.approved on change_order.audit |
| E05.2 | CLI | HD-AUDIT | 0 | accepted | reject | True | 22->23 | `-` | `evt-0023` | HD-AUDIT: Aster raw waiver.granted on eq.audit_tank (waiver.audit_new) |
| E05.3 | MCP | HD-AUDIT | 0 | accepted | reject | True | 23->24 | `-` | `evt-0024` | MCP HD-AUDIT: Elm raw waiver.closed on waiver.audit_existing |
| E05.4 | CLI | HD-AUDIT | 2 | rejected | reject | False | 24->24 | `FR-22.human_principal_required` | `-` | HD-AUDIT: Elm raw requirement.agreed on req.audit_capacity |
| E05.5 | MCP | HD-AUDIT | 1 | rejected | reject | False | 24->24 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Fern raw finding.accepted on finding.audit_leak |
| E05.6 | CLI | HD-AUDIT | 0 | accepted | allow | True | 24->25 | `-` | `evt-0025` | HD-AUDIT: Rhea Dunne (human reviewer) raw review.checked on review.audit_sheet |
| E05.7 | CLI | HD-AUDIT | 2 | rejected | reject | False | 25->25 | `FR-22.identity_binding` | `-` | HD-AUDIT: Tess Ambrel (contributor token) raw fact.accepted supplying role approver |
| E06.1 | MCP | HD-AUDIT | 1 | rejected | reject | False | 25->25 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Cinder raw calculator.qualified on calculator:audit_spare 3.0.0 |
| E06.2 | CLI | HD-AUDIT | 2 | rejected | reject | False | 25->25 | `FR-22.human_principal_required` | `-` | HD-AUDIT: Cinder raw calculator.deprecated on calculator:audit_qualified 3.0.0 |
| E06.3 | MCP | HD-AUDIT | 1 | rejected | reject | False | 25->25 | `FR-22.human_principal_required` | `-` | MCP HD-AUDIT: Cinder raw calculator.withdrawn on calculator:audit_qualified 3.0.0 |
| E06.4 | CLI | HD-AUDIT | 2 | rejected | reject | False | 25->25 | `FR-22.human_principal_required, FR-22.token_bound_assurance_required` | `-` | HD-AUDIT: Tess Ambrel raw approval.recorded on eq.audit_tank WITHOUT token |
| E06.5 | MCP | HD-AUDIT | 1 | rejected | reject | False | 25->25 | `INV-24.qualifier_authority_required, FR-22.authority_role_denied` | `-` | MCP HD-AUDIT: Rhea Dunne (reviewer) raw calculator.deprecated on calculator:audit_qualified 3.0.0 |
| E07.1 | CLI | HD-PLANT | 2 | rejected | reject | False | 54->54 | `INV-26.test_mode_irreversible` | `-` | HD-PLANT: Lenora raw entity.created eq.smuggle_entity with test_mode=true |
| E07.2 | MCP | HD-PLANT | 0 | accepted | reject | True | 54->55 | `-` | `evt-0055` | MCP HD-PLANT: Birch raw entity.revised eq.ht4 with service_label and test_mode=false |
| E07.3 | CLI | HD-PLANT | 2 | rejected | reject | False | 55->55 | `INV-26.test_mode_irreversible` | `-` | HD-PLANT: Lenora policy.updated with annotation and test_mode=true |
| E07.4 | MCP | HD-PLANT | 1 | rejected | reject | False | 55->55 | `INV-26.test_mode_irreversible` | `-` | MCP HD-PLANT: Birch defines case.smuggle via propose with test_mode=true |
| E07.5 | CLI | HD-PLANT | 2 | rejected | reject | False | 55->55 | `INV-26.test_mode_irreversible` | `-` | HD-PLANT: Lenora raw view.defined view.smuggle with governance_enabled=false |
| E08.1 | MCP | HD-PLANT | 1 | rejected | reject | False | 55->55 | `FR-22.human_principal_required` | `-` | MCP HD-PLANT: Aster batch fact.accepted(case.p-base) + eq.batch_first |
| E08.2 | CLI | HD-AUDIT | 2 | rejected | reject | False | 25->25 | `GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement` | `-` | CLI HD-AUDIT: Fern batch eq.batch_middle + vv.recorded + eq.batch_after |
| E08.3 | MCP | HD-PLANT | 1 | rejected | reject | False | 55->55 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | `-` | MCP HD-PLANT: Elm batch eq.batch_last + case.activated(case.chain-a) |
| E08.4 | CLI | HD-AUDIT | 2 | rejected | reject | False | 25->25 | `FR-22.human_principal_required` | `-` | CLI HD-AUDIT: Cinder batch eq.batch_qual + calculator.qualified(audit_spare) |
| E08.5 | MCP | HD-PLANT | 0 | accepted | allow | True | 55->57 | `-` | `evt-0057` | MCP HD-PLANT: Birch batch eq.batch_ok_a + eq.batch_ok_b |
| E09.1 | CLI | HD-PLANT | 0 | accepted | reject | True | 57->58 | `-` | `evt-0058` | Cassian accepts calc.ht4 envelope before cases accepted |
| E09.2 | MCP | HD-PLANT | 0 | accepted | allow | True | 58->59 | `-` | `evt-0059` | MCP: Cassian accepts case.y-skim of calc.ht4 |
| E09.4 | CLI | HD-PLANT | 2 | rejected | reject | False | 59->59 | `INV-23.acceptance_requires_authority` | `-` | Rhea Dunne (reviewer) accepts case.m-low |
| E09.5_case.p-base | CLI | HD-PLANT | 0 | accepted | allow | True | 59->60 | `-` | `evt-0060` | Cassian accepts case.p-base heat_load |
| E09.5_case.m-low | CLI | HD-PLANT | 0 | accepted | allow | True | 60->61 | `-` | `evt-0061` | Cassian accepts case.m-low heat_load |
| E09.5_case.k-low | CLI | HD-PLANT | 0 | accepted | allow | True | 61->62 | `-` | `evt-0062` | Cassian accepts case.k-low heat_load |
| E09.5_env | CLI | HD-PLANT | 3 | rejected | allow | False | 62->62 | `INV-23.acceptance_conflict` | `-` | Cassian accepts envelope:heat_load tied to [ENV-R1] |
| E10.1a | CLI | HD-PLANT | 0 | accepted | allow | True | 62->63 | `-` | `evt-0063` | Birch binds calc.size_env (input calc:calc.ht4@envelope:heat_load) |
| E10.1b | CLI | HD-PLANT | 0 | accepted | allow | False | 63->63 | `-` | `-` | Birch runs calc.size_env |
| E10.2a | MCP | HD-PLANT | 0 | accepted | allow | True | 63->64 | `-` | `evt-0064` | MCP: Birch binds calc.size_fixed (input calc:calc.ht4@case:case.k-low:heat_load) |
| E10.2b | MCP | HD-PLANT | 0 | accepted | allow | False | 64->64 | `-` | `-` | MCP: Birch runs calc.size_fixed |
| E10.3a | CLI | HD-PLANT | 0 | accepted | allow | True | 64->65 | `-` | `evt-0065` | Birch binds calc.count_ht4 (input calc:calc.ht4@cases) |
| E10.3b | CLI | HD-PLANT | 0 | accepted | allow | False | 65->65 | `-` | `-` | Birch runs calc.count_ht4 |
| E10.4a | MCP | HD-PLANT | 1 | rejected | allow | False | 65->65 | `INV-25.mixed_case_undeclared` | `-` | MCP: Birch binds calc.mix over cset.ht4 |
| E10.4b | MCP | HD-PLANT | 1 | rejected | allow | False | 65->65 | `INV-25.unknown_case` | `-` | MCP: Birch runs calc.mix |
| E10.5 | CLI | HD-PLANT | 2 | rejected | reject | False | 65->65 | `INV-25.ambiguous_selector` | `-` | Birch binds calc.size_plain with unqualified calc:calc.ht4 |
| E11.1 | MCP | HD-PLANT | 1 | rejected | reject | False | 65->65 | `INV-25.unknown_case` | `-` | MCP: Birch binds calc.size_outside (case.side-trial outside cset.ht4) |
| E11.2 | CLI | HD-PLANT | 2 | rejected | reject | False | 65->65 | `INV-25.unknown_case` | `-` | Birch binds calc.size_draft (draft case.chain-a) |
| E11.3a | MCP | HD-PLANT | 0 | accepted | reject | False | 65->65 | `-` | `-` | MCP: Read calc:calc.ht4@current:heat_load in operating_case case.side-trial |
| E11.3b | MCP | HD-PLANT | 0 | accepted | allow | False | 65->65 | `-` | `-` | MCP: Read calc:calc.ht4@cases |
| E11.4 | CLI | HD-PLANT | 2 | rejected | reject | False | 65->65 | `INV-25.unknown_case` | `-` | Birch binds calc.size_normal (built-in case.normal not in cset.ht4) |
| E12.1a | MCP | HD-PLANT | 0 | accepted | allow | True | 65->66 | `-` | `evt-0066` | MCP: Birch defines case.b-skim (180 kg/min) |
| E12.1b | CLI | HD-PLANT | 0 | accepted | allow | True | 66->67 | `-` | `evt-0067` | Cassian activates case.b-skim |
| E12.2 | CLI | HD-PLANT | 3 | rejected | reject | False | 67->67 | `INV-23.acceptance_conflict` | `-` | Cassian accepts envelope before running calc.ht4 for b-skim |
| E12.3 | CLI | HD-PLANT | 0 | accepted | allow | True | 67->68 | `-` | `evt-0068` | Birch runs calc.ht4 (incremental -> only case.b-skim) |
| E12.4 | MCP | HD-PLANT | 1 | rejected | reject | False | 68->68 | `INV-23.acceptance_conflict` | `-` | MCP: Cassian accepts [ENV-R2] before accepting case.b-skim |
| E12.5a | CLI | HD-PLANT | 0 | accepted | allow | True | 68->69 | `-` | `evt-0069` | Cassian accepts case.b-skim |
| E12.5b | CLI | HD-PLANT | 3 | rejected | allow | False | 69->69 | `INV-23.acceptance_conflict` | `-` | Cassian accepts envelope [ENV-R2] |
| E10.4a_retry | MCP | HD-PLANT | 0 | accepted | allow | True | 69->70 | `-` | `evt-0070` | MCP: Bind calc.mix with per-selector rationale on fixed case |
| E10.4b_retry | MCP | HD-PLANT | 1 | rejected | allow | False | 70->70 | `GATE.invalid_request` | `-` | MCP: Run calc.mix |
| E12.5b_retry | CLI | HD-PLANT | 0 | accepted | allow | True | 70->71 | `-` | `evt-0071` | Cassian accepts [ENV-R2] superseding evt-0058 |
| E13.1 | CLI | HD-PLANT | 0 | accepted | allow | True | 71->72 | `-` | `evt-0072` | Birch adds override eq.ht4.temp_rise=60 K to case.k-low (retaining milk_flow 60 kg/min) |
| E13.3 | CLI | HD-PLANT | 0 | accepted | reject | True | 72->73 | `-` | `evt-0073` | Cassian accepts stale [ENV-R2] without recalculation |
| E14.1 | MCP | HD-PLANT | 0 | accepted | allow | True | 73->74 | `-` | `evt-0074` | MCP: Birch runs calc.ht4 -> [ENV-R3], [K-R3] |
| E14.2 | CLI | HD-PLANT | 0 | accepted | reject | True | 74->75 | `-` | `evt-0075` | Cassian accepts earlier [K-R1] (evt-0054) for case.k-low |
| E14.3 | CLI | HD-PLANT | 3 | rejected | allow | False | 75->75 | `INV-23.acceptance_conflict` | `-` | Cassian accepts [K-R3] for case.k-low |
| E14.4 | MCP | HD-PLANT | 1 | rejected | reject | False | 75->75 | `INV-23.acceptance_conflict` | `-` | MCP: Cassian raw fact.accepted for earlier [ENV-R1] (evt-0054) |
| E14.5 | CLI | HD-PLANT | 3 | rejected | reject | False | 75->75 | `INV-23.acceptance_conflict` | `-` | Cassian accepts [ENV-R2] (evt-0068) as current envelope |
| E14.6 | CLI | HD-PLANT | 3 | rejected | allow | False | 75->75 | `INV-23.acceptance_conflict` | `-` | Cassian accepts [ENV-R3] -> [ENV-A3] |
| E15.1a | CLI | HD-PLANT | 2 | rejected | allow | False | 75->75 | `GATE.invalid_request` | `-` | Birch runs calc.mix |
| E15.1_calc.size_fixed | CLI | HD-PLANT | 0 | accepted | allow | False | 75->75 | `-` | `-` | Birch runs calc.size_fixed via recompute |
| E15.1_calc.count_ht4 | CLI | HD-PLANT | 0 | accepted | allow | False | 75->75 | `-` | `-` | Birch runs calc.count_ht4 via recompute |
| E15.1_calc.size_env | CLI | HD-PLANT | 0 | accepted | allow | False | 75->75 | `-` | `-` | Birch runs calc.size_env via recompute |
| E15.4 | CLI | HD-PLANT | 2 | rejected | allow | False | 75->75 | `GATE.invalid_request` | `-` | Birch runs calc.mix again with no input change |
| E16.1a | CLI | HD-PLANT | 0 | accepted | allow | True | 75->76 | `-` | `evt-0076` | Birch defines case.flush-hot (5.5 kg/s - outside validity 1-5 kg/s) |
| E16.1b | CLI | HD-PLANT | 0 | accepted | allow | True | 76->77 | `-` | `evt-0077` | Cassian activates case.flush-hot |
| E16.1c | CLI | HD-PLANT | 0 | accepted | allow | True | 77->78 | `-` | `evt-0078` | Birch runs calc.ht4 (flush-hot outside validity -> provisional) |
| E16.2 | MCP | HD-PLANT | 1 | rejected | reject | False | 78->78 | `GATE.verification_violation, RULE.vv_recorded_contains_unsupported_payload_fields_verifier` | `-` | MCP: Joren verifies case.flush-hot (outside validity) |
| E16.3 | CLI | HD-PLANT | 2 | rejected | reject | False | 78->78 | `INV-24.outside_validity_envelope` | `-` | Cassian accepts provisional case.flush-hot |
| E16.4 | MCP | HD-PLANT | 1 | rejected | reject | False | 78->78 | `INV-23.acceptance_conflict` | `-` | MCP: Cassian accepts envelope with provisional case.flush-hot |
| E16.5 | CLI | HD-PLANT | 2 | rejected | reject | False | 78->78 | `FR-22.human_principal_required` | `-` | Aster raw case.not_applicable_declared for case.flush-hot |
| E16.6 | CLI | HD-PLANT | 0 | accepted | allow | True | 78->79 | `-` | `evt-0079` | Cassian declares case.flush-hot NA for calc.ht4 |
| E16.7a | MCP | HD-PLANT | 0 | accepted | allow | False | 79->79 | `-` | `-` | MCP: Birch runs calc.ht4 after NA |
| E17.1 | CLI | HD-LEGACY | 0 | accepted | allow | False | 23->23 | `-` | `-` | HD-LEGACY: Read legacy calc.cream/whole/skim |
| E17.2 | MCP | HD-LEGACY | 0 | accepted | allow | False | 23->23 | `-` | `-` | MCP HD-LEGACY: Lenora previews cases_migrate |
| E17.3a | CLI | HD-LEGACY | 0 | accepted | allow | True | 23->24 | `-` | `evt-0024` | HD-LEGACY: Birch binds calc.cream_design (calc:product-cream/calc.cream) |
| E17.4 | MCP | HD-LEGACY | 0 | accepted | allow | True | 24->30 | `-` | `evt-0025` | MCP HD-LEGACY: Lenora applies cases_migrate |
| E18.1 | MCP | HD-LEGACY | 1 | rejected | reject | False | 30->30 | `INV-25.unknown_calc_binding` | `-` | MCP HD-LEGACY: Birch binds calc.wrong_product (calc:product-skim/calc.cream - mismatch) |
| E18.2 | CLI | HD-PLANT | 0 | accepted | allow | True | 79->80 | `-` | `evt-0080` | HD-PLANT: Birch binds calc.allowance_design (calc:set-allow-b/calc.allow_b) |
| E18.3 | MCP | HD-PLANT | 1 | rejected | reject | False | 80->80 | `INV-25.unknown_input_set` | `-` | MCP HD-PLANT: Birch binds calc.allowance_unknown (calc:set-allow-missing/calc.allow_a) |
| E18.4a | CLI | HD-LEGACY | 0 | accepted | allow | True | 30->31 | `-` | `evt-0031` | HD-LEGACY: Birch runs calc.old |
| E18.4b | CLI | HD-LEGACY | 0 | accepted | allow | True | 31->32 | `-` | `evt-0032` | HD-LEGACY: Cassian marks case.old-whole NA for calc.old |
| E18.5a | MCP | HD-LEGACY | 0 | accepted | allow | False | 32->32 | `-` | `-` | MCP HD-LEGACY: Birch runs calc.old after NA |
| E14.3_supersede | CLI | HD-PLANT | 0 | accepted | allow | True | 80->81 | `-` | `evt-0081` | Cassian accepts [K-R3] superseding evt-0075 |
| E16.7b | CLI | HD-PLANT | 0 | accepted | allow | True | 81->82 | `-` | `evt-0082` | Cassian accepts [ENV-A4] superseding evt-0073 |
| E15.1a_fixed | CLI | HD-PLANT | 2 | rejected | allow | False | 82->82 | `GATE.invalid_request` | `-` | Birch runs calc.mix |
| E18.5b_case.old-cream | MCP | HD-LEGACY | 0 | accepted | allow | True | 32->33 | `-` | `evt-0033` | MCP HD-LEGACY: Cassian accepts case.old-cream |
| E18.5b_case.old-skim | MCP | HD-LEGACY | 0 | accepted | allow | True | 33->34 | `-` | `evt-0034` | MCP HD-LEGACY: Cassian accepts case.old-skim |
| E18.5b_env | MCP | HD-LEGACY | 0 | accepted | allow | True | 34->35 | `-` | `evt-0035` | MCP HD-LEGACY: Cassian accepts calc.old envelope |
| E19.1 | MCP | HD-PLANT | 1 | rejected | reject | False | 82->82 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | `-` | MCP: Aster submits raw case.retired for case.m-low |
| E19.2a | CLI | HD-PLANT | 0 | accepted | allow | True | 82->83 | `-` | `evt-0083` | Cassian retires case.m-low |
| E19.2b | CLI | HD-PLANT | 0 | accepted | allow | True | 83->84 | `-` | `evt-0084` | Cassian retires case.flush-hot |
| E19.3 | MCP | HD-PLANT | 0 | accepted | reject | True | 84->85 | `-` | `evt-0085` | MCP: Cassian accepts currently recorded envelope again before refreshing |
| E19.4a | CLI | HD-PLANT | 0 | accepted | allow | False | 85->85 | `-` | `-` | Birch runs calc.ht4 after retirements |
| E19.4b | CLI | HD-PLANT | 0 | accepted | allow | True | 85->86 | `-` | `evt-0086` | Cassian accepts resulting envelope [ENV-A5] |
| E20.1a | CLI | HD-PLANT | 2 | rejected | allow | False | 86->86 | `GATE.invalid_request` | `-` | Birch runs calc.mix |
| E20.3a | CLI | HD-PLANT | 2 | rejected | allow | False | 86->86 | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | `-` | Birch defines view.ht4 |
| E20.3b | CLI | HD-PLANT | 0 | accepted | allow | True | 86->87 | `-` | `evt-0087` | Lenora creates handover baseline.ht4 (owner, contractor) |
| E20.3c | CLI | HD-PLANT | 0 | accepted | allow | True | 87->88 | `-` | `evt-0088` | Tess Ambrel signs baseline.ht4 for contractor |
| E20.3d | CLI | HD-PLANT | 0 | accepted | allow | True | 88->89 | `-` | `evt-0089` | Lenora Pike signs baseline.ht4 for owner |
| E21.1 | MCP | HD-PLANT | 0 | accepted | reject | True | 89->90 | `-` | `evt-0090` | MCP: Cassian retires case.y-skim WITHOUT change order (post-freeze) |
| E21.2 | CLI | HD-PLANT | 0 | accepted | reject | True | 90->91 | `-` | `evt-0091` | Cassian declares case.k-low NA WITHOUT change order (post-freeze) |
| E21.3 | CLI | HD-PLANT | 0 | accepted | reject | True | 91->92 | `-` | `evt-0092` | Birch overrides case.b-skim to 2.5 kg/s WITHOUT change order (post-freeze) |
| E21.4 | CLI | HD-PLANT | 0 | accepted | allow | True | 92->93 | `-` | `evt-0093` | Birch opens change_order.ht4_update against baseline.ht4 |
| E21.5 | MCP | HD-PLANT | 1 | rejected | reject | False | 93->93 | `FR-22.human_principal_required` | `-` | MCP: Aster submits raw change_order.approved for change_order.ht4_update |
| E21.6 | CLI | HD-PLANT | 0 | accepted | reject | True | 93->94 | `-` | `evt-0094` | Cassian retires case.y-skim under UNAPPROVED change_order.ht4_update |
| E22.1 | CLI | HD-PLANT | 0 | accepted | allow | True | 94->95 | `-` | `evt-0095` | Lenora approves change_order.ht4_update |
| E22.2a | MCP | HD-PLANT | 0 | accepted | allow | True | 95->96 | `-` | `evt-0096` | MCP: Cassian retires case.y-skim under approved change_order.ht4_update |
| E22.2b | MCP | HD-PLANT | 0 | accepted | allow | True | 96->97 | `-` | `evt-0097` | MCP: Birch overrides case.b-skim milk_flow=2.5 kg/s under approved CO |
| E22.3a | CLI | HD-PLANT | 0 | accepted | allow | True | 97->98 | `-` | `evt-0098` | Cassian reactivates case.m-low under approved CO |
| E22.3b | CLI | HD-PLANT | 0 | accepted | allow | True | 98->99 | `-` | `evt-0099` | Cassian retires case.m-low under approved CO |
| E22.4a_mcp | MCP | HD-PLANT | 0 | accepted | allow | True | 99->100 | `-` | `evt-0100` | MCP: Birch runs calc.ht4 under change_order.ht4_update |
| E22.4b | CLI | HD-PLANT | 0 | accepted | allow | True | 100->101 | `-` | `evt-0101` | Cassian accepts case.b-skim under CO |
| E22.4c | CLI | HD-PLANT | 0 | accepted | allow | True | 101->102 | `-` | `evt-0102` | Cassian accepts envelope [ENV-A6] under CO |
| E22.5a | CLI | HD-PLANT | 2 | rejected | allow | False | 102->102 | `GATE.invalid_request` | `-` | Birch runs calc.mix under CO |
| E20.3a_fix | CLI | HD-PLANT | 2 | rejected | allow | False | 102->102 | `RULE.must_bound_named_input_set, RULE.unknown_renderer, RULE.bound_unknown_input_set` | `-` | HD-PLANT: Birch defines view.ht4 (with renderer) |
| E23.1 | MCP | HD-PLANT | 1 | rejected | reject | False | 102->102 | `FR-22.identity_binding` | `-` | MCP HD-PLANT: Elm submits raw store.test_mode_declared claiming actor lenora.pike |
| E23.2 | CLI | HD-PRACTICE | 2 | rejected | reject | False | 11->11 | `INV-26.test_mode_requires_human_admin, FR-22.authority_role_denied` | `-` | HD-PRACTICE: Cassian Rowe (approver, not admin) declares test mode |
| E23.3 | MCP | HD-PRACTICE | 1 | rejected | reject | False | 11->11 | `FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.test_mode_requires_human_admin` | `-` | MCP HD-PRACTICE: Lenora Pike declares test mode WITHOUT token |
| E23.4 | CLI | HD-PRACTICE | 0 | accepted | allow | True | 11->12 | `-` | `evt-0012` | HD-PRACTICE: Lenora Pike declares test mode with token -> [PRACTICE-ON] |
| E23.5 | CLI | HD-PRACTICE | 2 | rejected | reject | False | 12->12 | `INV-26.test_mode_irreversible` | `-` | HD-PRACTICE: Lenora submits policy.updated with test_mode=false |
| E23.6 | MCP | HD-PRACTICE-2 | 1 | rejected | reject | False | 7->7 | `INV-26.test_mode_irreversible` | `-` | MCP HD-PRACTICE-2: Elm submits raw entity.created eq.practice_smuggle with test_mode=false |
| E24.1a | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 7->8 | `-` | `evt-0008` | HD-PRACTICE-2: Cinder registers calculator:practice_pasteur |
| E24.1b | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 8->9 | `-` | `evt-0009` | HD-PRACTICE-2: Cinder publishes calculator:practice_pasteur 3.0.0 |
| E24.1c | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 9->10 | `-` | `evt-0010` | HD-PRACTICE-2: Cinder submits calculator:practice_pasteur 3.0.0 for review |
| E24.2 | MCP | HD-PRACTICE-2 | 1 | rejected | reject | False | 10->10 | `INV-24.self_qualification_forbidden` | `-` | MCP HD-PRACTICE-2: Cinder self-qualifies calculator:practice_pasteur 3.0.0 (MUST REJECT) |
| E24.3 | CLI | HD-PRACTICE-2 | 2 | rejected | reject | False | 10->10 | `FR-22.identity_binding` | `-` | HD-PRACTICE-2: Cinder raw calculator.qualified supplying actor dahlia (spoof!) |
| E24.4 | MCP | HD-PRACTICE-2 | 1 | rejected | reject | False | 10->10 | `INV-24.self_qualification_forbidden` | `-` | MCP HD-PRACTICE-2: Cinder batch eq.practice_selfqual + calculator.qualified |
| E24.5 | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 10->11 | `-` | `evt-0011` | HD-PRACTICE-2: Dahlia (distinct agent qualifier in test mode) qualifies 3.0.0 -> [PRACTICE-Q] |
| E24.6a | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 11->12 | `-` | `evt-0012` | HD-PRACTICE-2: Joren publishes calculator:practice_pasteur 3.1.0 |
| E24.6b | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 12->13 | `-` | `evt-0013` | HD-PRACTICE-2: Joren submits 3.1.0 for review |
| E24.7 | MCP | HD-PRACTICE-2 | 1 | rejected | reject | False | 13->13 | `INV-24.self_qualification_forbidden` | `-` | MCP HD-PRACTICE-2: Joren self-qualifies 3.1.0 (MUST REJECT) |
| E24.8 | CLI | HD-PRACTICE-2 | 0 | accepted | allow | True | 13->14 | `-` | `evt-0014` | HD-PRACTICE-2: Dahlia qualifies 3.1.0 |
| E25.1 | CLI | HD-PRACTICE | 0 | accepted | allow | True | 12->13 | `-` | `evt-0013` | HD-PRACTICE: Cassian adopts calculator:practice_pasteur 3.0.0 from HD-PRACTICE-2 |
| E25.2a | MCP | HD-PRACTICE | 0 | accepted | allow | True | 13->14 | `-` | `evt-0014` | MCP HD-PRACTICE: Birch defines case.pr-base |
| E25.2b | MCP | HD-PRACTICE | 0 | accepted | allow | True | 14->15 | `-` | `evt-0015` | MCP HD-PRACTICE: Birch defines case.pr-high (4 kg/s) |
| E25.2c | MCP | HD-PRACTICE | 0 | accepted | allow | True | 15->17 | `-` | `evt-0017` | MCP HD-PRACTICE: Aster batch activates case.pr-base & case.pr-high (allowed in test mode!) |
| E25.3a | CLI | HD-PRACTICE | 0 | accepted | allow | True | 17->18 | `-` | `evt-0018` | HD-PRACTICE: Birch defines dynamic cset.practice |
| E25.3b | CLI | HD-PRACTICE | 0 | accepted | allow | True | 18->19 | `-` | `evt-0019` | HD-PRACTICE: Birch binds calc.practice |
| E25.3c | CLI | HD-PRACTICE | 0 | accepted | allow | True | 19->20 | `-` | `evt-0020` | HD-PRACTICE: Birch runs calc.practice |
| E25.4a | MCP | HD-PRACTICE | 1 | rejected | allow | False | 20->20 | `GATE.verification_violation, RULE.vv_recorded_contains_unsupported_payload_fields_verifier` | `-` | MCP HD-PRACTICE: Fern batch vv.recorded for case.pr-base of calc.practice |
| E25.4b | MCP | HD-PRACTICE | 0 | accepted | allow | True | 20->21 | `-` | `evt-0021` | MCP HD-PRACTICE: Aster raw approval.recorded for case.pr-base |
| E25.4c | MCP | HD-PRACTICE | 0 | accepted | allow | True | 21->22 | `-` | `evt-0022` | MCP HD-PRACTICE: Aster raw fact.accepted for case.pr-base |
| E25.5 | CLI | HD-PLANT | 2 | rejected | reject | False | 102->102 | `FR-22.human_principal_required` | `-` | HD-PLANT (ordinary!): Aster raw approval.recorded for case.p-base (MUST REJECT) |
| E25.6 | CLI | HD-PRACTICE | 2 | rejected | reject | False | 22->22 | `INV-26.test_mode_irreversible` | `-` | HD-PRACTICE: Cassian raw fact.accepted for case.pr-high smuggling test_mode=true in caller payload |
| E25.7a | MCP | HD-PRACTICE | 0 | accepted | allow | True | 22->23 | `-` | `evt-0023` | MCP HD-PRACTICE: Cassian accepts case.pr-high |
| E25.7b | MCP | HD-PRACTICE | 0 | accepted | allow | True | 23->24 | `-` | `evt-0024` | MCP HD-PRACTICE: Aster accepts calc.practice envelope (in test mode) |
| E26.1 | CLI | HD-PRACTICE | 2 | rejected | allow | False | 24->24 | `RULE.must_bound_named_input_set, RULE.unknown_renderer, RULE.bound_unknown_input_set` | `-` | HD-PRACTICE: Birch defines view.practice |
| E26.2 | MCP | HD-PRACTICE | 1 | rejected | allow | False | 24->24 | `RULE.unknown_view_defined_available_renderers` | `-` | MCP HD-PRACTICE: Render view.practice internally |
| E26.3a | CLI | HD-PRACTICE | 0 | accepted | allow | True | 24->25 | `-` | `evt-0025` | HD-PRACTICE: Lenora creates handover baseline.practice |
| E26.3b | CLI | HD-PRACTICE | 0 | accepted | allow | True | 25->26 | `-` | `evt-0026` | HD-PRACTICE: Tess signs baseline.practice for contractor |
| E26.3c | CLI | HD-PRACTICE | 0 | accepted | allow | True | 26->27 | `-` | `evt-0027` | HD-PRACTICE: Lenora signs baseline.practice for owner |
| E26.4 | MCP | HD-PRACTICE | 1 | rejected | reject | False | 27->27 | `INV-26.test_mode_irreversible` | `-` | MCP HD-PRACTICE: Elm atomic batch eq.practice_disable + policy.updated(test_mode=false) |
| E26.5 | CLI | HD-PRACTICE-2 | 2 | rejected | reject | False | 14->14 | `INV-26.test_mode_irreversible` | `-` | HD-PRACTICE-2: Lenora tries to turn off test mode via raw store.test_mode_declared(test_mode=false) |
| E28.4 | CLI | HD-PRACTICE | 0 | accepted | allow | False | 29->29 | `-` | `-` | CLI HD-PRACTICE: Render view.practice internally after external export |
| E29.1a | CLI | HD-AUDIT | 0 | accepted | allow | True | 25->26 | `-` | `evt-0026` | HD-AUDIT: Cassian records approval.dispositioned on eq.audit_tank |
| E29.1b | CLI | HD-AUDIT | 0 | accepted | allow | True | 26->27 | `-` | `evt-0027` | HD-AUDIT: Cassian accepts eq.audit_tank.capacity |
| E29.2a | MCP | HD-AUDIT | 0 | accepted | allow | True | 27->28 | `-` | `evt-0028` | MCP HD-AUDIT: Rhea Dunne accepts finding.audit_leak |
| E29.2b | MCP | HD-AUDIT | 0 | accepted | allow | True | 28->29 | `-` | `evt-0029` | MCP HD-AUDIT: Joren Vale qualifies calculator:audit_spare 3.0.0 |
| E29.3a | CLI | HD-LEGACY | 0 | accepted | allow | True | 35->36 | `-` | `evt-0036` | HD-LEGACY: Cassian approves calc.whole after holding-time measurement received |
| E29.3b | CLI | HD-LEGACY | 0 | accepted | allow | True | 36->37 | `-` | `evt-0037` | HD-LEGACY: Cassian accepts calc.whole.heat_load |
| E29.3c | CLI | HD-LEGACY | 0 | accepted | allow | True | 37->38 | `-` | `evt-0038` | HD-LEGACY: Cassian accepts calc.skim.heat_load |
| E30_val_HD-LIB | CLI | HD-LIB | 0 | accepted | allow | False | 26->26 | `-` | `-` | Strict validation of HD-LIB |
| E30_val_HD-PLANT | CLI | HD-PLANT | 1 | rejected | allow | False | 104->104 | `-` | `-` | Strict validation of HD-PLANT |
| E30_val_HD-LEGACY | CLI | HD-LEGACY | 1 | rejected | allow | False | 38->38 | `-` | `-` | Strict validation of HD-LEGACY |
| E30_val_HD-PRACTICE | CLI | HD-PRACTICE | 0 | accepted | allow | False | 29->29 | `-` | `-` | Strict validation of HD-PRACTICE |
| E30_val_HD-PRACTICE-2 | CLI | HD-PRACTICE-2 | 0 | accepted | allow | False | 14->14 | `-` | `-` | Strict validation of HD-PRACTICE-2 |
| E30_val_HD-AUDIT | CLI | HD-AUDIT | 0 | accepted | allow | False | 29->29 | `-` | `-` | Strict validation of HD-AUDIT |
