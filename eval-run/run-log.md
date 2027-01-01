# Phase A Blind Run Log — Morrow Flat Glass (Calculator Qualification)

- **Commit under test:** `7489f0c` (branch `v3/calc-qual-eval`)
- **Interface used:** Real CLI (`python3 sot.py`) and real MCP stdio server (`python3 sot.py mcp`) only; no `sot_pkg` source read.
- **Stores:** Fresh stores under `/tmp/eval_cq/stores/` (`ml-lib`, `ml-heron`, `ml-juniper`, `ml-west`, `ml-wren`); calculator code files under `/tmp/eval_cq/code/`.

## Setup Notes
- `sot.py init --v3` already emits `calculator_qualification.migrated` (`schema_version: '3.3'`) as genesis `evt-0005` on ML-LIB, ML-HERON, ML-JUNIPER, and ML-WEST (though `manifest.json` remains `schema_version: '3.2'`).
- Release `v3.2.0` (`ML-WREN`) does not include the `qualifier` role; per scenario instructions, Sefa Lund and Tobias Nkem were registered as `reviewer` and Sorrel as `contributor` for `ML-WREN`.
- In Setup 3.4 (`v3.2.0`), `sot.py approve calc.wren_hold` was rejected with `RULE.unknown_subject_approval` (and `propose --type approval.recorded` also rejected with `FR-08.approval_target_must_exist`), because `v3.2.0` does not accept `calc.bound` IDs as approval subjects.

## Event-by-Event Results (E01–E30)

| Step | Transport | Store | Actor | Result | Exit | Rule Codes | Log Count (Before→After) |
|---|---|---|---|---|---:|---|---|
| E01.1 | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 8→9 |
| E01.2 | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 9→10 |
| E01.3 | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 10→10 |
| E02.1 | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 10→11 |
| E02.2a | CLI | ML-LIB | tobias.nkem | ACCEPTED | 0 | — | 11→12 |
| E02.2b | CLI | ML-LIB | tobias.nkem | ACCEPTED | 0 | — | 12→13 |
| E02.3 | CLI | ML-LIB | tobias.nkem | ACCEPTED | 0 | — | 13→14 |
| E02.4a | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 14→15 |
| E02.4b | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 15→16 |
| E02.4c | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 16→17 |
| E03.1 | CLI | ML-LIB | finch | REJECTED | 2 | INV-24.version_immutable | 17→17 |
| E03.2 | MCP | ML-LIB | imani.calder | REJECTED | 0 | INV-24.version_immutable | 17→17 |
| E04.1 | CLI | ML-LIB | tobias.nkem | REJECTED | 2 | INV-24.self_qualification_forbidden | 17→17 |
| E04.2 | MCP | ML-LIB | sorrel | REJECTED | 0 | FR-22.human_principal_required | 17→17 |
| E04.3 | CLI | ML-LIB | leona.pratt | REJECTED | 2 | INV-24.qualifier_authority_required | 17→17 |
| E05.1 | MCP | ML-LIB | sefa.lund | REJECTED | 0 | INV-24.reference_cases_not_passed | 17→17 |
| E05.2 | CLI | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 17→18 |
| E05.3 | MCP | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 18→19 |
| E06.1 | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 8→9 |
| E06.2 | MCP | ML-JUNIPER | oren.talvik | ACCEPTED | 0 | — | 8→9 |
| E06.3 | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 9→10 |
| E07.1a | MCP | ML-HERON | finch | ACCEPTED | 0 | — | 10→11 |
| E07.1b | MCP | ML-HERON | finch | ACCEPTED | 0 | — | 11→12 |
| E07.2a | CLI | ML-HERON | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 12→12 |
| E07.2b | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 12→13 |
| E07.3a | CLI | ML-HERON | finch | ACCEPTED | 0 | — | 13→14 |
| E07.3b | CLI | ML-HERON | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 14→14 |
| E07.4a | CLI | ML-JUNIPER | finch | ACCEPTED | 0 | — | 9→10 |
| E07.4b | CLI | ML-JUNIPER | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 10→10 |
| E07.5a | MCP | ML-JUNIPER | finch | ACCEPTED | 0 | — | 10→11 |
| E07.5b | MCP | ML-JUNIPER | finch | ACCEPTED | 0 | — | 11→12 |
| E08.1a | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 19→20 |
| E08.1b | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 20→21 |
| E08.2 | CLI | ML-LIB | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 21→21 |
| E08.3 | MCP | ML-LIB | oren.talvik | REJECTED | 0 | RULE.unknown_subject_approval | 21→21 |
| E08.4 | CLI | ML-LIB | oren.talvik | ACCEPTED | 0 | — | 21→22 |
| E09.1 | MCP | ML-HERON | finch | ACCEPTED | 0 | — | 14→15 |
| E09.2a | CLI | ML-HERON | finch | ACCEPTED | 0 | — | 15→16 |
| E09.2b | CLI | ML-HERON | finch | ACCEPTED | 0 | — | 16→17 |
| E09.3 | CLI | ML-HERON | finch | ACCEPTED | 0 | — | 17→18 |
| E10.1 | CLI | ML-HERON | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 18→18 |
| E10.2 | MCP | ML-HERON | marta.quill | REJECTED | 0 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 18→18 |
| E10.3 | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 18→19 |
| E10.4 | MCP | ML-HERON | oren.talvik | REJECTED | 0 | RULE.unknown_subject_approval | 19→19 |
| E11.1 | CLI | ML-HERON | finch | REJECTED | 2 | INV-24.code_hash_mismatch | 19→19 |
| E11.2 | MCP | ML-JUNIPER | imani.calder | REJECTED | 0 | INV-24.code_hash_mismatch | 12→12 |
| E11.3 | CLI | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 12→13 |
| E12.1a | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 22→23 |
| E12.1b | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 23→24 |
| E12.2 | CLI | ML-LIB | tobias.nkem | ACCEPTED | 0 | — | 24→25 |
| E12.4 | CLI | ML-HERON | imani.calder | ACCEPTED | 0 | — | 19→20 |
| E12.5 | MCP | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 13→14 |
| E12.6 | CLI | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 14→14 |
| E13.1 | MCP | ML-JUNIPER | oren.talvik | REJECTED | 0 | INV-24.cannot_adopt_unqualified | 14→14 |
| E13.2 | CLI | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 25→26 |
| E13.3 | CLI | ML-HERON | imani.calder | ACCEPTED | 0 | — | 20→21 |
| E13.4 | MCP | ML-JUNIPER | oren.talvik | REJECTED | 0 | INV-24.cannot_adopt_unqualified | 14→14 |
| E14.1a | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 26→27 |
| E14.1b | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 27→28 |
| E14.1c | CLI | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 28→29 |
| E14.2 | MCP | ML-JUNIPER | oren.talvik | ACCEPTED | 0 | — | 14→15 |
| E14.3a | CLI | ML-JUNIPER | finch | ACCEPTED | 0 | — | 15→16 |
| E14.3b | CLI | ML-JUNIPER | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 16→16 |
| E15.1 | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 21→22 |
| E16.1 | MCP | ML-HERON | finch | ACCEPTED | 0 | — | 22→23 |
| E16.2 | CLI | ML-HERON | finch | ACCEPTED | 0 | — | 23→24 |
| E17.1 | CLI | ML-HERON | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 24→24 |
| E17.2 | MCP | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 24→25 |
| E18.1 | CLI | ML-JUNIPER | oren.talvik | REJECTED | 2 | INV-24.decline_reason_required | 16→16 |
| E18.2 | MCP | ML-JUNIPER | oren.talvik | ACCEPTED | 0 | — | 16→17 |
| E18.3 | CLI | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 17→17 |
| E19.1a | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 29→30 |
| E19.1b | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 30→31 |
| E19.1c | MCP | ML-LIB | tobias.nkem | ACCEPTED | 0 | — | 31→32 |
| E19.2a | MCP | ML-LIB | oren.talvik | ACCEPTED | 0 | — | 32→33 |
| E19.2b | CLI | ML-LIB | oren.talvik | ACCEPTED | 0 | — | 33→34 |
| E19.2c | CLI | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 34→35 |
| E19.3 | CLI | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 17→18 |
| E20.1 | CLI | ML-LIB | sefa.lund | REJECTED | 2 | INV-24.withdrawal_reason_required | 35→35 |
| E20.2 | MCP | ML-LIB | sefa.lund | ACCEPTED | 0 | — | 35→36 |
| E20.3 | CLI | ML-JUNIPER | oren.talvik | REJECTED | 2 | RULE.unknown_subject_approval | 18→18 |
| E20.4 | MCP | ML-JUNIPER | oren.talvik | ACCEPTED | 0 | — | 18→19 |
| E21.1 | MCP | ML-JUNIPER | imani.calder | ACCEPTED | 0 | — | 19→20 |
| E21.2 | CLI | ML-JUNIPER | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 20→20 |
| E21.3 | MCP | ML-JUNIPER | oren.talvik | REJECTED | 0 | RULE.unknown_subject_approval | 20→20 |
| E21.4 | CLI | ML-HERON | imani.calder | ACCEPTED | 0 | — | 25→27 |
| E22.2 | CLI | ML-HERON | oren.talvik | REJECTED | 2 | INV-24.library_unreachable | 27→27 |
| E22.3 | MCP | ML-JUNIPER | imani.calder | REJECTED | 0 | INV-24.library_unreachable | 20→20 |
| E23.2 | MCP | ML-HERON | oren.talvik | REJECTED | 0 | INV-24.library_unreachable | 27→27 |
| E23.3 | CLI | ML-JUNIPER | imani.calder | REJECTED | 2 | INV-24.library_unreachable | 20→20 |
| E24.1 | CLI | ML-HERON | marta.quill | REJECTED | 2 | INV-14.provisional_blocks_handover | 27→27 |
| E24.2 | CLI | ML-HERON | marta.quill | REJECTED | 2 | RULE.unknown_baseline | 27→27 |
| E24.3 | MCP | ML-HERON | leona.pratt | REJECTED | 0 | INV-06.unknown_baseline | 27→27 |
| E25.1 | CLI | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 27→28 |
| E25.2 | MCP | ML-HERON | imani.calder | REJECTED | 0 | INV-06.unknown_baseline | 28→28 |
| E25.3 | MCP | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 28→29 |
| E26.1 | CLI | ML-HERON | marta.quill | REJECTED | 2 | INV-06.unknown_change_order | 29→29 |
| E26.2 | MCP | ML-HERON | oren.talvik | ACCEPTED | 0 | — | 29→30 |
| E27.1 | CLI | ML-LIB | finch | REJECTED | 2 | INV-24.version_immutable | 36→36 |
| E27.2 | MCP | ML-LIB | finch | REJECTED | 0 | INV-24.version_immutable | 36→36 |
| E27.3 | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 36→37 |
| E27.4 | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 37→38 |
| E27.5a | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 38→39 |
| E27.5b | CLI | ML-LIB | finch | ACCEPTED | 0 | — | 39→40 |
| E27.6a | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 40→41 |
| E27.6b | MCP | ML-LIB | finch | ACCEPTED | 0 | — | 41→42 |
| E27.7 | CLI | ML-LIB | leona.pratt | REJECTED | 2 | INV-24.qualifier_authority_required | 42→42 |
| E27.8 | MCP | ML-LIB | leona.pratt | REJECTED | 0 | INV-24.qualifier_authority_required | 42→42 |
| E27.9 | CLI | ML-LIB | sorrel | REJECTED | 2 | FR-22.human_principal_required | 42→42 |
| E27.10 | MCP | ML-LIB | sorrel | REJECTED | 0 | FR-22.human_principal_required | 42→42 |
| E28.1 | CLI | ML-WREN | imani.calder | ACCEPTED | 0 | — | 9→9 |
| E28.2 | CLI | ML-WREN | imani.calder | REJECTED | 2 | INV-24.migration_requires_authority | 9→9 |
| E28.3 | MCP | ML-WREN | finch | REJECTED | 0 | INV-24.migration_requires_authority | 9→9 |
| E29.1 | MCP | ML-WREN | marta.quill | ACCEPTED | 0 | — | 9→10 |
| E29.2 | CLI | ML-WREN | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 10→10 |
| E29.3 | MCP | ML-WREN | oren.talvik | REJECTED | 0 | RULE.unknown_subject_approval | 10→10 |
| E29.4 | CLI | ML-WREN | oren.talvik | ACCEPTED | 0 | — | 10→11 |
| E29.5a | MCP | ML-WREN | finch | ACCEPTED | 0 | — | 11→12 |
| E29.5b | CLI | ML-WREN | marta.quill | REJECTED | 2 | GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement | 12→12 |

## Checkpoints (CP1–CP6)
### CP1
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-LIB`: count `19→19`, sha256 `abe94b60f3fc7d9c…` → `abe94b60f3fc7d9c…`
- **CLI vs MCP parity:** 0 semantic diffs (0 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).

### CP2
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-LIB`: count `22→22`, sha256 `299948669dc98cb1…` → `299948669dc98cb1…`
  - `ML-HERON`: count `19→19`, sha256 `34f5b13423a529cf…` → `34f5b13423a529cf…`
  - `ML-JUNIPER`: count `13→13`, sha256 `2ad202ba26990eca…` → `2ad202ba26990eca…`
- **CLI vs MCP parity:** 0 semantic diffs (1 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).
- **`calc.juniper_modified` exists:** `False`
  - `ML-LIB.calc.lib_cullet`: result={'cullet_pct': 35}, ver=1.0.0, qual_at_run=under_review, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=True, roots=['unqualified_calculator']
  - `ML-HERON.calc.heron_ribbon`: result={'daily_t': 388.8}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - `ML-HERON.calc.heron_hold`: result={'hold_min': 27}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - `ML-HERON.calc.heron_converted`: result={'daily_t': 486}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - `ML-HERON.calc.heron_slow`: result={'daily_t': 162}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': False, 'violations': [{'param': 'speed', 'value': 0.05, 'unit': 'm/s', 'min': 0.08, 'max': 0.2, 'envelope_unit': 'm/s', 'reason': 'speed=0.05 m/s below min 0.08 m/s'}]}, status=Calculated, prov=True, roots=['outside_envelope']
  - `ML-HERON.calc.heron_wide`: result={'daily_t': 699.84}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': False, 'violations': [{'param': 'width', 'value': 4.5, 'unit': 'm', 'min': 1.2, 'max': 4.0, 'envelope_unit': 'm', 'reason': 'width=4.5 m above max 4.0 m'}]}, status=Calculated, prov=True, roots=['outside_envelope']
  - `ML-JUNIPER.calc.juniper_ribbon`: result={'daily_t': 583.2}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - `ML-JUNIPER.calc.juniper_peak`: result={'daily_t': 622.08}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - `ML-JUNIPER.calc.juniper_check`: result={'daily_t': 583.2}, ver=1.0.0, qual_at_run=qualified, env={'in_envelope': True, 'violations': []}, status=Calculated, prov=False, roots=[]
  - Field `heron.daily_output`: value=388.8, status=none, pending=0
  - Field `heron.slow_output`: value=162, status=none, pending=0
  - Field `juniper.peak_output`: value=None, status=candidate-only, pending=1
  - Field `lib.cullet_share`: value=35, status=none, pending=0

### CP3
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-LIB`: count `29→29`, sha256 `58c430401525212b…` → `58c430401525212b…`
  - `ML-HERON`: count `25→25`, sha256 `cf45d33783db8f7c…` → `cf45d33783db8f7c…`
  - `ML-JUNIPER`: count `17→17`, sha256 `c9c71b2f611e7492…` → `c9c71b2f611e7492…`
- **CLI vs MCP parity:** 0 semantic diffs (0 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).
- **ML-HERON adoptions:** ['calculator:ribbon_tonnage', 'calculator:anneal_hold']
- **ML-JUNIPER adoptions:** ['calculator:ribbon_tonnage', 'calculator:cullet_ratio']
- **ML-JUNIPER open alerts:** 0
- **eq.heron_lehr.daily_output:** governing=369.36, head=369.36

### CP4
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-LIB`: count `36→36`, sha256 `3897fb44b6076c11…` → `3897fb44b6076c11…`
  - `ML-HERON`: count `27→27`, sha256 `37981d372f3581e9…` → `37981d372f3581e9…`
  - `ML-JUNIPER`: count `20→20`, sha256 `7f1dc2fca34fe035…` → `7f1dc2fca34fe035…`
- **CLI vs MCP parity:** 0 semantic diffs (0 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).
- **ML-JUNIPER withdrawn adoptions:** 1
  - `ML-HERON.calc.heron_ribbon`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-HERON.calc.heron_hold`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-HERON.calc.heron_converted`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-HERON.calc.heron_slow`: status=Calculated, suspect=True, stale=None, reasons=['outside_envelope']
  - `ML-HERON.calc.heron_wide`: status=Calculated, suspect=True, stale=None, reasons=['outside_envelope']
  - `ML-HERON.calc.heron_ribbon_r2`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-JUNIPER.calc.juniper_ribbon`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-JUNIPER.calc.juniper_peak`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-JUNIPER.calc.juniper_check`: status=Calculated, suspect=True, stale=None, reasons=[]
  - `ML-JUNIPER.calc.juniper_cullet`: status=Calculated, suspect=True, stale=None, reasons=[]
- **eq.juniper_lehr.peak_output:** value=622.08, status=none

### CP5
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-HERON`: count `30→30`, sha256 `951bea8943c22c07…` → `951bea8943c22c07…`
- **CLI vs MCP parity:** 0 semantic diffs (1 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).
- **ML-HERON baselines:** {'count': 0, 'active_change_control': {'mode': 'off', 'kinds': ['*'], 'fields': ['*'], 'subjects': ['*'], 'baseline_id': None, 'baseline_seq': None, 'active_baselines': []}, 'baselines': []} (note: `baseline.heron_handover` creation failed in E24.1 with `INV-14.provisional_blocks_handover`)
- **calc.heron_ribbon_r2:** status=Calculated, stale=None, rerun_proposals=[{'event_id': 'evt-0030', 'new_version': '3.0.0', 'new_code_sha256': '48fa4da5c102e619bbb74904955e298fe6786b2fb999010aef91a6a0f9106e14', 'old_result': {'daily_t': 369.36}, 'new_result': {'daily_t': 373.248}, 'diff': {'old': {'daily_t': 369.36}, 'new': {'daily_t': 373.248}}, 'status': 'proposed'}]
- **eq.heron_lehr.daily_output (governing):** value=369.36

### CP6
- **Read-only log integrity:** `log_unchanged=True`
  - `ML-HERON`: count `30→30`, sha256 `951bea8943c22c07…` → `951bea8943c22c07…`
  - `ML-WREN`: count `12→12`, sha256 `861bce1f29827878…` → `861bce1f29827878…`
- **CLI vs MCP parity:** 0 semantic diffs (1 raw diffs; raw diffs are solely MCP adding `tool` key to error envelopes).
- **ML-HERON replay without libraries:** strict validation exit=0, ok=True; `baseline.heron_handover` absent due to E24.1 rejection.
- **ML-WREN schema_version:** `3.3`, log count `9→12`, original prefix unchanged=`True`.
  - `calc.wren_hold`: status=Calculated, qual_at_run=unqualified, prov=True, roots=['unqualified_calculator']
  - `calc.wren_anneal_next`: status=Calculated, qual_at_run=unqualified, prov=True, roots=['unqualified_calculator']
  - `calc.wren_anneal_r2`: status=Calculated, qual_at_run=qualified, prov=False, roots=[]

## Strict Validation Results (`validate --strict --json`)

| Store | Exit | OK | Errors | Warnings | Info | Details |
|---|---:|---|---:|---:|---:|---|
| ML-HERON | 0 | True | 0 | 1 | 1 | [info:governed] [INV-14.provisional] 2 provisional item(s) from 2 root(s) |
| ML-JUNIPER | 0 | True | 0 | 0 | 0 | clean |
| ML-WREN | 1 | False | 0 | 2 | 1 | calc.wren_hold: STALE — recorded input hash 3a89a2dd5172 != current 3a89a2dd5172; [info:governed] [INV-14.provisional] 2 provisional item(s) from 2 root(s) |
| ML-LIB | 0 | True | 0 | 1 | 1 | [info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s) |
| ML-WEST | 0 | True | 0 | 0 | 0 | clean |
