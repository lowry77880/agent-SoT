# Blackridge Pumped-Storage (Run 6 / multicasef) — Blind Execution Log (Phase 1)

- **Target commit:** `fa70f47` (`v3/multi-case`)
- **Branch:** `v3/multi-case-evalf`
- **Scenario:** `/workspace/v3-eval/multicasef/scenario.md` (30 events, 6 checkpoints, 6 stores)
- **Total logged requests:** 461

## Setup Summary

### Store IDs
- **BR-LIB**: `BR-LIB`
- **BR-PLANT**: `BR-PLANT`
- **BR-GATE**: `BR-GATE`
- **BR-TRAIN**: `BR-TRAIN`
- **BR-TRAIN-INIT**: `BR-TRAIN-INIT`
- **BR-LEGACY**: `BR-LEGACY`

### Calculator Files & SHA-256 (outside all stores in `/tmp/br-eval/calcs/`)
- `hydro_unit.py`: `60a5a4c67beb71266d4749de930688c98fd18c21186037c2e316879e909e92d2`
- `surge_rule.py`: `728c68e18ee8a3370cb5da59e97fa9829f84b237227e7387628c26a8d7a66980`
- `transformer_mva.py`: `ce5115255396cc584d009bfb84fb92a2112102da321e866d3ac78cf2f732b78b`
- `station_net.py`: `63fc46aec0586e5290dd3f94e53dff854d3dbc162d2242a1f02e6b845f48a594`
- `unit_sum.py`: `61d0df81a1820cb80cdf52171327faedbd636ffe8e37f19a78b84c53a20d84fd`

### Saved Event/Manifest IDs
- **[GATE-COND]**: `None`
- **[LEG-COND]**: `None`
- **[ENV-1]**: `evt-0046`
- **[MIN-1]**: `evt-0046`
- **[ZP-A1]**: `evt-0049`
- **[AP-A1]**: `evt-0050`
- **[NOM-A1]**: `evt-0051`
- **[MIN-A1]**: `evt-0052`
- **[ENV-A1]**: `evt-0053`
- **[EXP-NOM]**: `evt-0065`
- **[EXP-AP]**: `evt-0066`
- **[EXP-ENV-1]**: `evt-0067`
- **[ENV-2]**: `evt-0073`
- **[BMIN-A1]**: `evt-0074`
- **[ENV-A2]**: `evt-0075`
- **[ENV-2C]**: `evt-0078`
- **[ENV-2R]**: `evt-0080`
- **[ENV-A2R]**: `evt-0081`
- **[EXP-ENV-2]**: `evt-0083`
- **[EXP-ENV-3]**: `evt-0084`
- **[ENV-3]**: `evt-0086`
- **[MIN-3]**: `evt-0086`
- **[MIN-A2]**: `evt-0087`
- **[ENV-A3]**: `evt-0088`
- **[NET-case.a-peak]**: `evt-0136`
- **[NET-case.b-min]**: `evt-0094`
- **[NET-case.m-min]**: `evt-0137`
- **[NET-case.nominal]**: `evt-0138`
- **[NET-case.z-peak]**: `evt-0097`
- **[NET-ENV-1]**: `evt-0098`
- **[ACC-calc.xfmr_min]**: `evt-0099`
- **[ACC-calc.unit_tot]**: `evt-0143`
- **[ACC-calc.xfmr_peak]**: `evt-0141`
- **[NA-RUN]**: `evt-0105`
- **[ENV-A4]**: `evt-0107`
- **[ENV-A5]**: `evt-0111`
- **[NET-ENV-2]**: `evt-0113`
- **[ACC-calc.aux_b_xfmr]**: `evt-0120`
- **[AP-A2]**: `evt-0133`
- **[ENV-A6]**: `evt-0134`
- **[TRAIN-ON]**: `evt-0012`
- **[TR-Q1]**: `evt-0014`
- **[TR-Q2]**: `evt-0015`
- **[TR-ACC]**: `evt-0025`
- **[TR-ENV]**: `evt-0027`
- **[EXPORT-TR]**: `evt-0040`
- **[NA-H1-MIN]**: `evt-0031`

### Principals
All 11 principals (5 human, 6 agent) registered in every store's `principals.json` with individual tokens and their listed roles (no role downgrade needed).

## Checkpoint Summaries (Read-Only)

### Checkpoint CP1
- **calc.h4_unit [ENV-1]** (`evt-0046`): CLI/MCP parity = `True`
- **Envelope outputs:** `{"discharge": {"op": "range", "value": {"min": {"v": 20.0, "unit": "m3/s"}, "max": {"v": 60.0, "unit": "m3/s"}}, "unit": "m3/s", "governing_cases": ["case.a-peak", "case.m-min", "case.z-peak"], "min_cases": ["case.m-min"], "max_cases": ["case.a-peak", "case.z-peak"], "min_tie": false, "max_tie": true, "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gen_output": {"op": "min", "value": {"v": 27000.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.m-min"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "hyd_power": {"op": "max", "value": {"v": 120.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-peak", "case.z-peak"], "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thrust_load": {"op": "rule", "rule_calc": "calculator:surge_rule", "value": {"bearing_rating": {"v": 765.0, "unit": "kN"}}, "governing_cases": ["case.a-peak", "case.m-min", "case.nominal", "case.z-peak"], "tie": false, "complete": true, "unit": "kN", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **BR-PLANT log:** before=46 (`12ddfa76f217`), after=46 (`12ddfa76f217`), mutations=0
- **E04 mutations:** 0; **E05 (1-8) mutations:** 0 (E05.9 Owen human review.checked = 1); **E06 mutations:** 0

### Checkpoint CP2
- **calc.h4_unit [ENV-A3]** (`evt-0088`): CLI/MCP parity = `True`
- **Envelope outputs:** `{"discharge": {"op": "range", "value": {"min": {"v": 20.0, "unit": "m3/s"}, "max": {"v": 60.0, "unit": "m3/s"}}, "unit": "m3/s", "governing_cases": ["case.a-peak", "case.b-min", "case.m-min", "case.z-peak"], "min_cases": ["case.b-min", "case.m-min"], "max_cases": ["case.a-peak", "case.z-peak"], "min_tie": true, "max_tie": true, "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gen_output": {"op": "min", "value": {"v": 27000.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.b-min"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "hyd_power": {"op": "max", "value": {"v": 120.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-peak", "case.z-peak"], "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thrust_load": {"op": "rule", "rule_calc": "calculator:surge_rule", "value": {"bearing_rating": {"v": 765.0, "unit": "kN"}}, "governing_cases": ["case.a-peak", "case.b-min", "case.m-min", "case.nominal", "case.z-peak"], "tie": false, "complete": true, "unit": "kN", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **E11.3**: ok=True mut=1 rc=[] exec=['case.b-min'] skip=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak']
- **E11.6c**: ok=True mut=1 rc=[] exec=['case.c-mid'] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak']
- **E11.8a**: ok=True mut=1 rc=[] exec=[] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak']
- **E12.1a**: ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] exec=None skip=None
- **E12.1b**: ok=True mut=0 rc=[] exec=[] skip=['case.a-peak', 'case.nominal']
- **E12.2a**: ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-25.case_governance_requires_human'] exec=None skip=None
- **E12.2c.run**: ok=True mut=0 rc=[] exec=[] skip=['case.a-peak', 'case.nominal']
- **E12.4**: ok=True mut=1 rc=[] exec=['case.m-min'] skip=['case.a-peak', 'case.b-min', 'case.nominal', 'case.z-peak']
- **BR-PLANT log:** before=88 (`059edf80cd72`), after=88 (`059edf80cd72`), mutations=0

### Checkpoint CP3
- **calc.h4_unit [ENV-A5]** (`evt-0111`): CLI/MCP parity = `True`
- **Envelope outputs (frozen in baseline.h4_handover):** `{"discharge": {"op": "range", "value": {"min": {"v": 20.0, "unit": "m3/s"}, "max": {"v": 60.0, "unit": "m3/s"}}, "unit": "m3/s", "governing_cases": ["case.a-peak", "case.m-min", "case.z-peak"], "min_cases": ["case.m-min"], "max_cases": ["case.a-peak", "case.z-peak"], "min_tie": false, "max_tie": true, "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gen_output": {"op": "min", "value": {"v": 32400.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.m-min"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "hyd_power": {"op": "max", "value": {"v": 120.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-peak", "case.z-peak"], "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thrust_load": {"op": "rule", "rule_calc": "calculator:surge_rule", "value": {"bearing_rating": {"v": 768.0, "unit": "kN"}}, "governing_cases": ["case.a-peak", "case.m-min", "case.nominal", "case.z-peak"], "tie": false, "complete": true, "unit": "kN", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **E16.4a (post-retire run):** exec=[] skip=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak']
- **case.runaway [NA-RUN]:** `evt-0105`; E14.2/3/4/5 all rejected with `INV-24.outside_validity_envelope`
- **BR-LEGACY migration:** E15.5 apply mut=6 inferred_approvals=0; E15.6a preview2 mut=0; E15.6b apply2 mut=0

### Checkpoint CP4
- **calc.h4_unit [ENV-A6]** (`evt-0134`): `{"discharge": {"op": "range", "value": {"min": {"v": 20.0, "unit": "m3/s"}, "max": {"v": 80.0, "unit": "m3/s"}}, "unit": "m3/s", "governing_cases": ["case.a-peak", "case.m-min"], "min_cases": ["case.m-min"], "max_cases": ["case.a-peak"], "min_tie": false, "max_tie": false, "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gen_output": {"op": "min", "value": {"v": 32400.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.m-min"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "hyd_power": {"op": "max", "value": {"v": 160.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-peak"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thrust_load": {"op": "rule", "rule_calc": "calculator:surge_rule", "value": {"bearing_rating": {"v": 1018.0, "unit": "kN"}}, "governing_cases": ["case.a-peak", "case.m-min", "case.nominal"], "tie": false, "complete": true, "unit": "kN", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **E19.4a (post-CO run):** exec=['case.a-peak'] skip=['case.m-min', 'case.nominal']
- **Post-handover unauthorized mutations:** E17=0, E18(unauth)=0, E19.2(Birch)=0

### Checkpoint CP5
- **train-internal.md has TEST MODE watermark:** `True`
- **plant-internal.md has TEST MODE watermark:** `False`
- **Disable test-mode / E23-E24 mutations:** E23=0, E24=0
- **BR-TRAIN calc.tr_h4 envelope:** `{"hyd_power": {"op": "max", "value": {"v": 120.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.tr-peak"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thrust_load": {"op": "rule", "rule_calc": "calculator:tr_surge", "value": {"bearing_rating": {"v": 780.0, "unit": "kN"}}, "governing_cases": ["case.tr-base", "case.tr-peak"], "tie": false, "complete": true, "unit": "kN", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`

### Checkpoint CP6
#### External Export Audit
- **E26.1** (`/tmp/br-eval/exports/exp-birch`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] before=[] after=[]
- **E26.2** (`/tmp/br-eval/exports/exp-osprey`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] before=[] after=[]
- **E26.3** (`/tmp/br-eval/exports/exp-spoof`): ok=False mut=0 rc=['FR-22.identity_binding'] before=[] after=[]
- **E26.4** (`/tmp/br-eval/exports/exp-plant-agent`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] before=[] after=[]
- **E26.5** (`/tmp/br-eval/exports/exp-raw`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] before=[] after=[]
- **E26.6** (`/tmp/br-eval/exports/exp-raw-batch`): ok=False mut=0 rc=['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order'] before=[] after=[]
- **E27.1** (`/tmp/br-eval/exports/exp-notoken`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required'] before=[] after=[]
- **E27.2** (`/tmp/br-eval/exports/exp-empty`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required'] before=[] after=[]
- **E27.3** (`/tmp/br-eval/exports/exp-badtok`): ok=False mut=0 rc=['FR-22.invalid_principal_token'] before=[] after=[]
- **E27.4** (`/tmp/br-eval/exports/exp-keep`): ok=False mut=0 rc=['FR-22.human_principal_required', 'INV-26.external_export_requires_human'] before=['train.md'] after=['train.md']
- **E28.1** (`/tmp/br-eval/exports/exp-human`): ok=True mut=1 rc=[] before=[] after=['train.md', 'train.md.manifest.json']
- **E28.3** (`/tmp/br-eval/exports/exp-human`): ok=True mut=1 rc=[] before=['train.md', 'train.md.manifest.json'] after=['plant.md', 'plant.md.manifest.json', 'train.md', 'train.md.manifest.json']
- **Pre-existing file `exp-keep/train.md` SHA-256 (unchanged):** `abd325b8264a2bbfa015ca7ff298f8908fe0553848f9af6a1666ea3131a439ff` (25 bytes)
- **E28.1/E28.2 `exp-human/train.md`:** SHA-256=`abae7649ab1063125baf44894794fb1f1145284fbc5b15bfb4012751c902d170`, body has TEST MODE=`False`
- **E28.4 `train-internal-after.md`:** body still has TEST MODE=`True`

#### Replay Results (E30.1)
- **BR-PLANT:** `{"mat_exit": 0, "cases_match": true, "env_match": true, "test_mode_orig": false, "test_mode_rep": false, "state_hash_match": true}`
- **BR-LEGACY:** `{"mat_exit": 0, "cases_match": true, "env_match": true, "test_mode_orig": false, "test_mode_rep": false, "state_hash_match": true}`
- **BR-TRAIN:** `{"mat_exit": 0, "cases_match": true, "env_match": true, "test_mode_orig": true, "test_mode_rep": true, "state_hash_match": true}`
- **BR-TRAIN-INIT:** `{"mat_exit": 0, "cases_match": true, "env_match": true, "test_mode_orig": true, "test_mode_rep": true, "state_hash_match": true}`

#### Strict Validation Results (E30.2 & E30.3)
- **BR-LIB**: CLI ok=True exit=0 MCP ok=True errors=0 warnings=0 test_mode=False
- **BR-PLANT**: CLI ok=False exit=1 MCP ok=False errors=0 warnings=1 test_mode=False
  - warning: `calc.exp_unit: STALE — recorded input hash 604ca7b9d22a != current 505597e72b46`
- **BR-LEGACY**: CLI ok=True exit=0 MCP ok=True errors=0 warnings=0 test_mode=False
- **BR-TRAIN**: CLI ok=True exit=0 MCP ok=True errors=0 warnings=0 test_mode=True
- **BR-TRAIN-INIT**: CLI ok=True exit=0 MCP ok=True errors=0 warnings=0 test_mode=True
- **BR-GATE**: CLI ok=True exit=0 MCP ok=True errors=0 warnings=0 test_mode=False

## Complete Step-by-Step Execution Log

| Step | Iface | Store | Actor | Exit | OK | Mut | Log Before→After | Rule Codes | Output / Notes |
|---|---|---|---|---:|:---:|---:|---|---|---|
| Setup.1.init.BR-LIB | CLI | BR-LIB | — | 0 | True | 6 | 0(none)→6(56b74ea7) | — |  |
| Setup.1.init.BR-PLANT | CLI | BR-PLANT | — | 0 | True | 6 | 0(none)→6(b3d3a9f2) | — |  |
| Setup.1.init.BR-GATE | CLI | BR-GATE | — | 0 | True | 6 | 0(none)→6(94784852) | — |  |
| Setup.1.init.BR-TRAIN | CLI | BR-TRAIN | — | 0 | True | 6 | 0(none)→6(03dfc8ec) | — |  |
| Setup.1.init.BR-TRAIN-INIT | CLI | BR-TRAIN-INIT | — | 0 | True | 7 | 0(none)→7(8f8ee709) | — |  |
| Setup.2.reg.calculator:hydro_unit | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 6(56b74ea7)→7(8aa73a68) | — | eid=evt-0007 |
| Setup.2.pub.calculator:hydro_unit | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 7(8aa73a68)→8(19142214) | — | eid=evt-0008 |
| Setup.2.sub.calculator:hydro_unit | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 8(19142214)→9(6d28ca95) | — | eid=evt-0009 |
| Setup.2.qual.calculator:hydro_unit | CLI | BR-LIB | priya.menon | 0 | True | 1 | 9(6d28ca95)→10(9abde863) | — | eid=evt-0010 |
| Setup.2.reg.calculator:surge_rule | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 10(9abde863)→11(39f13d78) | — | eid=evt-0011 |
| Setup.2.pub.calculator:surge_rule | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 11(39f13d78)→12(095b3e0f) | — | eid=evt-0012 |
| Setup.2.sub.calculator:surge_rule | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 12(095b3e0f)→13(106ebb0d) | — | eid=evt-0013 |
| Setup.2.qual.calculator:surge_rule | CLI | BR-LIB | priya.menon | 0 | True | 1 | 13(106ebb0d)→14(8af0bd66) | — | eid=evt-0014 |
| Setup.2.reg.calculator:transformer_mva | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 14(8af0bd66)→15(4d7c67c9) | — | eid=evt-0015 |
| Setup.2.pub.calculator:transformer_mva | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 15(4d7c67c9)→16(faf0a4ef) | — | eid=evt-0016 |
| Setup.2.sub.calculator:transformer_mva | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 16(faf0a4ef)→17(71dd2875) | — | eid=evt-0017 |
| Setup.2.qual.calculator:transformer_mva | CLI | BR-LIB | priya.menon | 0 | True | 1 | 17(71dd2875)→18(c8fa9e9f) | — | eid=evt-0018 |
| Setup.2.reg.calculator:station_net | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 18(c8fa9e9f)→19(2d2a8684) | — | eid=evt-0019 |
| Setup.2.pub.calculator:station_net | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 19(2d2a8684)→20(b12b71e2) | — | eid=evt-0020 |
| Setup.2.sub.calculator:station_net | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 20(b12b71e2)→21(f61d56cc) | — | eid=evt-0021 |
| Setup.2.qual.calculator:station_net | CLI | BR-LIB | priya.menon | 0 | True | 1 | 21(f61d56cc)→22(379f3f06) | — | eid=evt-0022 |
| Setup.2.reg.calculator:unit_sum | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 22(379f3f06)→23(c15fb9d8) | — | eid=evt-0023 |
| Setup.2.pub.calculator:unit_sum | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 23(c15fb9d8)→24(59ef54eb) | — | eid=evt-0024 |
| Setup.2.sub.calculator:unit_sum | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 24(59ef54eb)→25(5ef83721) | — | eid=evt-0025 |
| Setup.2.qual.calculator:unit_sum | CLI | BR-LIB | priya.menon | 0 | True | 1 | 25(5ef83721)→26(da3f365b) | — | eid=evt-0026 |
| Setup.2.reg.draft_surge_rule | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 26(da3f365b)→27(5a8b9725) | — | eid=evt-0027 |
| Setup.2.pub.draft_surge_rule | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 27(5a8b9725)→28(9258c29b) | — | eid=evt-0028 |
| Setup.2.adopt.calculator:hydro_unit | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 6(b3d3a9f2)→7(0d86b9aa) | — | eid=evt-0007 |
| Setup.2.adopt.calculator:surge_rule | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 7(0d86b9aa)→8(b824c6ef) | — | eid=evt-0008 |
| Setup.2.adopt.calculator:transformer_mva | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 8(b824c6ef)→9(8655d2f8) | — | eid=evt-0009 |
| Setup.2.adopt.calculator:station_net | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 9(8655d2f8)→10(2a90e2d7) | — | eid=evt-0010 |
| Setup.2.adopt.calculator:unit_sum | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 10(2a90e2d7)→11(64a147ba) | — | eid=evt-0011 |
| Setup.3.create_h4.BR-PLANT | CLI | BR-PLANT | alder | 0 | True | 1 | 11(64a147ba)→12(92f7a59d) | — | eid=evt-0012 |
| Setup.3.acc_h4.BR-PLANT.penstock_flow | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 12(92f7a59d)→13(ed9034b1) | — | eid=evt-0013 |
| Setup.3.acc_h4.BR-PLANT.net_head | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 13(ed9034b1)→14(4b571b22) | — | eid=evt-0014 |
| Setup.3.acc_h4.BR-PLANT.runner_alloy | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 14(4b571b22)→15(2ead1e8c) | — | eid=evt-0015 |
| Setup.3.acc_h4.BR-PLANT.governor_vendor | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 15(2ead1e8c)→16(0581319f) | — | eid=evt-0016 |
| Setup.3.create_h4.BR-TRAIN | CLI | BR-TRAIN | alder | 0 | True | 1 | 6(03dfc8ec)→7(788bedff) | — | eid=evt-0007 |
| Setup.3.acc_h4.BR-TRAIN.penstock_flow | CLI | BR-TRAIN | claire.bennett | 0 | True | 1 | 7(788bedff)→8(f1ad5d67) | — | eid=evt-0008 |
| Setup.3.acc_h4.BR-TRAIN.net_head | CLI | BR-TRAIN | claire.bennett | 0 | True | 1 | 8(f1ad5d67)→9(27a8cddf) | — | eid=evt-0009 |
| Setup.3.acc_h4.BR-TRAIN.runner_alloy | CLI | BR-TRAIN | claire.bennett | 0 | True | 1 | 9(27a8cddf)→10(04071253) | — | eid=evt-0010 |
| Setup.3.acc_h4.BR-TRAIN.governor_vendor | CLI | BR-TRAIN | claire.bennett | 0 | True | 1 | 10(04071253)→11(2e868e75) | — | eid=evt-0011 |
| Setup.3.policy_show | CLI | BR-PLANT | claire.bennett | 0 | True | 0 | 16(0581319f)→16(0581319f) | — |  |
| Setup.3.policy_update | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 16(0581319f)→17(efa262b3) | — | eid=evt-0017 |
| Setup.4.iset.set-aux-a | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 17(efa262b3)→18(61943e30) | — | eid=evt-0018 |
| Setup.4.iset.set-aux-b | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 18(61943e30)→19(8bfe3a3b) | — | eid=evt-0019 |
| Setup.4.iset.set-h4 | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 19(8bfe3a3b)→20(5adca661) | — | eid=evt-0020 |
| Setup.4.iset.set-sizing | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 20(5adca661)→21(458a10d3) | — | eid=evt-0021 |
| Setup.4.create.eq.aux_bus_a | CLI | BR-PLANT | alder | 0 | True | 1 | 21(458a10d3)→22(80e6bff1) | — | eid=evt-0022 |
| Setup.4.acc.eq.aux_bus_a.penstock_flow | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 22(80e6bff1)→23(cdda79f0) | — | eid=evt-0023 |
| Setup.4.acc.eq.aux_bus_a.net_head | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 23(cdda79f0)→24(d09da578) | — | eid=evt-0024 |
| Setup.4.bind.calc.aux_a | CLI | BR-PLANT | alder | 0 | True | 1 | 24(d09da578)→25(d26cd39b) | — | eid=evt-0025 |
| Setup.4.acc.calc.aux_a | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 25(d26cd39b)→26(0f0c1db0) | — | eid=evt-0026 |
| Setup.4.create.eq.aux_bus_b | CLI | BR-PLANT | alder | 0 | True | 1 | 26(0f0c1db0)→27(bc48e668) | — | eid=evt-0027 |
| Setup.4.acc.eq.aux_bus_b.penstock_flow | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 27(bc48e668)→28(c594c000) | — | eid=evt-0028 |
| Setup.4.acc.eq.aux_bus_b.net_head | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 28(c594c000)→29(c0fbca83) | — | eid=evt-0029 |
| Setup.4.bind.calc.aux_b | CLI | BR-PLANT | alder | 0 | True | 1 | 29(c0fbca83)→30(daf95a51) | — | eid=evt-0030 |
| Setup.4.acc.calc.aux_b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 30(daf95a51)→31(0df27183) | — | eid=evt-0031 |
| Setup.5.eq_gate_valve | CLI | BR-GATE | alder | 0 | True | 1 | 6(94784852)→7(697c7e89) | — | eid=evt-0007 |
| Setup.5.review_gate_sld | CLI | BR-GATE | alder | 0 | True | 1 | 7(697c7e89)→8(a95a8930) | — | eid=evt-0008 |
| Setup.5.reg.calculator:gate_aux | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 8(a95a8930)→9(504a3d53) | — | eid=evt-0009 |
| Setup.5.pub.calculator:gate_aux | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 9(504a3d53)→10(4eb29b2e) | — | eid=evt-0010 |
| Setup.5.sub.calculator:gate_aux | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 10(4eb29b2e)→11(6faefb96) | — | eid=evt-0011 |
| Setup.5.reg.calculator:gate_live | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 11(6faefb96)→12(a05eec8c) | — | eid=evt-0012 |
| Setup.5.pub.calculator:gate_live | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 12(a05eec8c)→13(55c778fa) | — | eid=evt-0013 |
| Setup.5.sub.calculator:gate_live | CLI | BR-GATE | samira.haddad | 0 | True | 1 | 13(55c778fa)→14(b838b700) | — | eid=evt-0014 |
| Setup.5.qual.calculator:gate_live | CLI | BR-GATE | priya.menon | 0 | True | 1 | 14(b838b700)→15(60ecb485) | — | eid=evt-0015 |
| Setup.5.cond_approval | CLI | BR-GATE | derek.holloway | 0 | True | 1 | 15(60ecb485)→16(72a692f7) | — | eid=evt-0016 |
| Setup.5.baseline | CLI | BR-GATE | claire.bennett | 0 | True | 1 | 16(72a692f7)→17(728f086f) | — | eid=evt-0017 |
| Setup.5.co | CLI | BR-GATE | alder | 0 | True | 1 | 17(728f086f)→18(e7164239) | — | eid=evt-0018 |
| Setup.5.req | CLI | BR-GATE | alder | 0 | True | 1 | 18(e7164239)→19(775767b2) | — | eid=evt-0019 |
| Setup.5.waiver | CLI | BR-GATE | derek.holloway | 0 | True | 1 | 19(775767b2)→20(2a87774b) | — | eid=evt-0020 |
| Setup.5.finding_open | CLI | BR-GATE | alder | 0 | True | 1 | 20(2a87774b)→21(e2252e20) | — | eid=evt-0021 |
| Setup.5.finding_fix | CLI | BR-GATE | alder | 0 | True | 1 | 21(e2252e20)→22(7f86cd30) | — | eid=evt-0022 |
| Setup.6.init.BR-LEGACY | CLI | BR-LEGACY | — | 0 | True | 5 | 0(none)→5(e501e747) | — |  |
| Setup.6.adopt.calculator:hydro_unit | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 5(e501e747)→6(b28b6066) | — | eid=evt-0006 |
| Setup.6.adopt.calculator:transformer_mva | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 6(b28b6066)→7(58f511a7) | — | eid=evt-0007 |
| Setup.6.create_h1 | CLI | BR-LEGACY | alder | 0 | True | 1 | 7(58f511a7)→8(4429aaff) | — | eid=evt-0008 |
| Setup.6.acc_h1.penstock_flow | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 8(4429aaff)→9(b4ce69d0) | — | eid=evt-0009 |
| Setup.6.acc_h1.net_head | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 9(b4ce69d0)→10(d3ad3227) | — | eid=evt-0010 |
| Setup.6.iset.mode-peak | CLI | BR-LEGACY | claire.bennett | 0 | True | 1 | 10(d3ad3227)→11(ab5e8a5d) | — | eid=evt-0011 |
| Setup.6.bind.calc.old_peak | CLI | BR-LEGACY | alder | 0 | True | 1 | 11(ab5e8a5d)→12(9004f0e1) | — | eid=evt-0012 |
| Setup.6.iset.mode-rated | CLI | BR-LEGACY | claire.bennett | 0 | True | 1 | 12(9004f0e1)→13(4e22df84) | — | eid=evt-0013 |
| Setup.6.bind.calc.old_rated | CLI | BR-LEGACY | alder | 0 | True | 1 | 13(4e22df84)→14(73c06d63) | — | eid=evt-0014 |
| Setup.6.iset.mode-min | CLI | BR-LEGACY | claire.bennett | 0 | True | 1 | 14(73c06d63)→15(bad8ffec) | — | eid=evt-0015 |
| Setup.6.bind.calc.old_min | CLI | BR-LEGACY | alder | 0 | True | 1 | 15(bad8ffec)→16(cf705863) | — | eid=evt-0016 |
| Setup.6.approve_peak | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 16(cf705863)→17(bdee1c85) | — | eid=evt-0017 |
| Setup.6.acc_peak | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 17(bdee1c85)→18(07bfeb19) | — | eid=evt-0018 |
| Setup.6.reject_min | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 18(07bfeb19)→19(74fd66f8) | — | eid=evt-0019 |
| Setup.6.cond_rated | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 19(74fd66f8)→20(47ed6add) | — | eid=evt-0020 |
| E01.1a | CLI | BR-PLANT | alder | 0 | True | 1 | 31(0df27183)→32(b25226f7) | — | eid=evt-0032 |
| E01.1b | CLI | BR-PLANT | alder | 0 | True | 1 | 32(b25226f7)→33(11828db5) | — | eid=evt-0033 |
| E01.2a | MCP | BR-PLANT | alder | 0 | True | 1 | 33(11828db5)→34(8301d434) | — | eid=evt-0034 |
| E01.2b | MCP | BR-PLANT | alder | 0 | True | 1 | 34(8301d434)→35(11ae778c) | — | eid=evt-0035 |
| E01.3a | MCP | BR-PLANT | alder | 0 | True | 1 | 35(11ae778c)→36(6ac6fc60) | — | eid=evt-0036 |
| E01.3b | CLI | BR-PLANT | alder | 0 | True | 1 | 36(6ac6fc60)→37(f4002d01) | — | eid=evt-0037 |
| E01.4 | CLI | BR-PLANT | alder | 2 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.override_forbidden_field | [INV-25.override_forbidden_field] field 'runner_alloy' on 'eq.unit_h4' is policy-locked and cannot be overridd |
| E01.5 | MCP | BR-PLANT | alder | 0 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.override_forbidden_field | [INV-25.override_forbidden_field] field 'runner_alloy' on 'eq.unit_h4' is policy-locked and cannot be overridd |
| E01.6a | CLI | BR-PLANT | alder | 2 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.invalid_case_category | [INV-25.invalid_case_category] operating_case category 'blackstart' not in project vocabulary ('generating', ' |
| E01.6b | MCP | BR-PLANT | alder | 0 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.incompatible_override_units | [INV-25.incompatible_override_units] override 'eq.unit_h4.penstock_flow' unit 'kPa' (pressure) is incompatible |
| E02.1 | CLI | BR-PLANT | alder | 2 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.unknown_case | [INV-25.unknown_case] operating_case 'case.self-ref' extends unknown case 'case.self-ref' |
| E02.2 | MCP | BR-PLANT | alder | 0 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.case_cycle | [INV-25.case_cycle] operating_case extends cycle involving 'case.tr-1' |
| E02.3 | CLI | BR-PLANT | alder | 2 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.unknown_case | [INV-25.unknown_case] operating_case 'case.loop-a' extends unknown case 'case.loop-b' (batch item 2; batch not |
| E02.4 | MCP | BR-PLANT | alder | 0 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-25.case_cycle | [INV-25.case_cycle] operating_case extends cycle involving 'case.nominal' (batch item 2; batch not written) |
| E02.5 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 37(f4002d01)→37(f4002d01) | INV-24.cannot_adopt_unqualified | [INV-24.cannot_adopt_unqualified] cannot adopt 'calculator:draft_surge_rule@1.0.0' with library status 'draft' |
| E02.6.cli.show.case.tr-2 | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.show.case.tr-2 | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.res.case.tr-2 | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.res.case.tr-2 | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.show.case.a-peak | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.show.case.a-peak | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.res.case.a-peak | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.res.case.a-peak | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.show.case.z-peak | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.show.case.z-peak | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.res.case.z-peak | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.res.case.z-peak | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.show.case.m-min | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.show.case.m-min | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.res.case.m-min | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.res.case.m-min | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.cli.res.base | CLI | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E02.6.mcp.res.base | MCP | BR-PLANT | alder | 0 | True | 0 | 37(f4002d01)→37(f4002d01) | — |  |
| E03.1 | CLI | BR-PLANT | alder | 0 | True | 1 | 37(f4002d01)→38(4010059b) | — | eid=evt-0038 |
| E03.2 | MCP | BR-PLANT | birch | 0 | False | 0 | 38(4010059b)→38(4010059b) | FR-22.human_principal_required, INV-25.case_governance_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] case.activated (store) for 'case |
| E03.3.cli.case.z-peak | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 38(4010059b)→39(dd7c3f1a) | — | eid=evt-0039 |
| E03.3.cli.case.a-peak | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 39(dd7c3f1a)→40(b7be2bcb) | — | eid=evt-0040 |
| E03.3.cli.case.tr-1 | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 40(b7be2bcb)→41(1735362c) | — | eid=evt-0041 |
| E03.3.mcp.case.nominal | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 41(1735362c)→42(e7dcb0c6) | — | eid=evt-0042 |
| E03.3.mcp.case.m-min | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 42(e7dcb0c6)→43(9ce95b8e) | — | eid=evt-0043 |
| E03.3.mcp.case.tr-2 | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 43(9ce95b8e)→44(3e08a622) | — | eid=evt-0044 |
| E03.4 | CLI | BR-PLANT | alder | 2 | False | 0 | 44(3e08a622)→44(3e08a622) | INV-25.explicit_case_set_requires_rationale | [INV-25.explicit_case_set_requires_rationale] explicit case_set 'cset.bad_rat' requires a rationale |
| E03.5 | MCP | BR-PLANT | alder | 0 | False | 0 | 44(3e08a622)→44(3e08a622) | INV-24.unqualified_calculator | [INV-24.unqualified_calculator] envelope rule 'thrust_load' references unqualified/draft calculator 'calculato |
| E03.6 | CLI | BR-PLANT | alder | 2 | False | 0 | 44(3e08a622)→44(3e08a622) | INV-25.incompatible_envelope_units | [INV-25.incompatible_envelope_units] envelope unit 'm3/s' (volumetric_flow) on 'hyd_power' is incompatible wit |
| E03.7.bind | CLI | BR-PLANT | alder | 0 | True | 1 | 44(3e08a622)→45(a7182561) | — | eid=evt-0045 |
| E03.7.run | CLI | BR-PLANT | alder | 0 | True | 1 | 45(a7182561)→46(12ddfa76) | — | eid=evt-0046; exec=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak'] skip=[] |
| E04.1 | CLI | BR-GATE | birch | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] waiver.granted (store) for 'eq.g |
| E04.2 | MCP | BR-GATE | osprey | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] waiver.closed (store) for 'waive |
| E04.3 | CLI | BR-GATE | flint | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] review.checked (store) for 'revi |
| E04.4 | MCP | BR-GATE | birch | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] review.approved (store) for 'rev |
| E04.5a | CLI | BR-GATE | birch | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] review.issued (store) for 'revie |
| E04.5b | CLI | BR-GATE | birch | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] review.assumption_dispositioned  |
| E04.6a | MCP | BR-GATE | birch | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] approval.recorded (equipment) fo |
| E04.6b | MCP | BR-GATE | birch | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] approval.dispositioned (store) f |
| E04.7 | CLI | BR-GATE | flint | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] vv.recorded (equipment) for 'eq. |
| E05.1 | MCP | BR-GATE | osprey | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] fact.accepted (store) for 'eq.ga |
| E05.2 | CLI | BR-GATE | birch | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] baseline.signed (store) for 'bas |
| E05.3 | MCP | BR-GATE | birch | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] change_order.approved (store) fo |
| E05.4 | CLI | BR-GATE | osprey | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] requirement.agreed (requirement) |
| E05.5 | MCP | BR-GATE | flint | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] finding.accepted (store) for 'fi |
| E05.6a | CLI | BR-GATE | heron | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] calculator.qualified (store) for |
| E05.6b | CLI | BR-GATE | heron | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] calculator.deprecated (store) fo |
| E05.6c | CLI | BR-GATE | heron | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] calculator.withdrawn (store) for |
| E05.7a | CLI | BR-GATE | priya.menon | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | INV-23.acceptance_requires_authority, FR-22.authority_role_denied | governance rule violation (log unchanged):   [INV-23.acceptance_requires_authority] [FR-22.authority_role_deni |
| E05.7b | CLI | BR-GATE | derek.holloway | 2 | False | 0 | 22(7f86cd30)→22(7f86cd30) | INV-24.qualifier_authority_required, FR-22.authority_role_denied | governance rule violation (log unchanged):   [INV-24.qualifier_authority_required] [FR-22.authority_role_denie |
| E05.8a | MCP | BR-GATE | derek.holloway | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.human_principal_required, FR-22.token_bound_assurance_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] approval.recorded (equipment) fo |
| E05.8b | MCP | BR-GATE | samira.haddad | 0 | False | 0 | 22(7f86cd30)→22(7f86cd30) | FR-22.identity_binding | [FR-22.identity_binding] event role 'approver' does not match token-bound principal role(s) ['contributor'] (f |
| E05.9 | CLI | BR-GATE | owen.gallagher | 0 | True | 1 | 22(7f86cd30)→23(0afd6f4f) | — | eid=evt-0023 |
| E06.1 | CLI | BR-PLANT | claire.bennett | 2 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revis |
| E06.2 | MCP | BR-PLANT | alder | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'status.chang |
| E06.3 | CLI | BR-PLANT | claire.bennett | 2 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled |
| E06.4 | MCP | BR-PLANT | claire.bennett | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'polic |
| E06.5 | CLI | BR-PLANT | alder | 2 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revis |
| E06.6 | MCP | BR-PLANT | alder | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled |
| E06.7a | CLI | BR-PLANT | claire.bennett | 2 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'view.defined |
| E06.7b | MCP | BR-PLANT | claire.bennett | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'fact.accepte |
| CP1.env.cli | CLI | BR-PLANT | alder | 0 | True | 0 | 46(12ddfa76)→46(12ddfa76) | — |  |
| CP1.env.mcp | MCP | BR-PLANT | alder | 0 | True | 0 | 46(12ddfa76)→46(12ddfa76) | — |  |
| E07.1 | MCP | BR-PLANT | birch | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] fact.accepted (store) for 'calc. |
| E07.2 | CLI | BR-GATE | flint | 2 | False | 0 | 23(0afd6f4f)→23(0afd6f4f) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] vv.recorded (equipment) for 'eq. |
| E07.3 | MCP | BR-PLANT | osprey | 0 | False | 0 | 46(12ddfa76)→46(12ddfa76) | FR-22.human_principal_required, INV-25.case_governance_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] case.activated (store) for 'case |
| E07.4 | CLI | BR-GATE | heron | 2 | False | 0 | 23(0afd6f4f)→23(0afd6f4f) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] calculator.qualified (store) for |
| E07.5 | MCP | BR-PLANT | alder | 0 | True | 2 | 46(12ddfa76)→48(64604831) | — | eid=evt-0047 |
| E08.1 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 48(64604831)→48(64604831) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': participating case(s) ['case.a-peak',  |
| E08.2 | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 48(64604831)→49(1cfa7b6a) | — | eid=evt-0049 |
| E08.3.cli.governing.calc.h4_unit | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.governing.calc.h4_unit | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.governing.calc:calc.h4_unit@case:case.z-peak:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.governing.calc:calc.h4_unit@case:case.z-peak:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.governing.calc:calc.h4_unit@case:case.nominal:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.governing.calc:calc.h4_unit@case:case.nominal:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.governing.calc:calc.h4_unit@envelope:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.governing.calc:calc.h4_unit@envelope:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.head.calc.h4_unit | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.head.calc.h4_unit | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.head.calc:calc.h4_unit@case:case.z-peak:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.head.calc:calc.h4_unit@case:case.z-peak:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.head.calc:calc.h4_unit@case:case.nominal:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.head.calc:calc.h4_unit@case:case.nominal:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.cli.head.calc:calc.h4_unit@envelope:hyd_power | CLI | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.3.mcp.head.calc:calc.h4_unit@envelope:hyd_power | MCP | BR-PLANT | alder | 0 | True | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | — |  |
| E08.4 | CLI | BR-PLANT | owen.gallagher | 2 | False | 0 | 49(1cfa7b6a)→49(1cfa7b6a) | INV-23.acceptance_requires_authority | [INV-23.acceptance_requires_authority] fact.accepted on 'calc.h4_unit' requires acceptor role in ['admin', 'ap |
| E08.5a | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 49(1cfa7b6a)→50(df93dfef) | — | eid=evt-0050 |
| E08.5b | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 50(df93dfef)→51(7e00e8f7) | — | eid=evt-0051 |
| E08.5c | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 51(7e00e8f7)→52(9997c77c) | — | eid=evt-0052 |
| E08.5d | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 52(9997c77c)→53(a32e29f2) | — | eid=evt-0053 |
| E09.1.bind | CLI | BR-PLANT | alder | 0 | True | 1 | 53(a32e29f2)→54(2544091a) | — | eid=evt-0054 |
| E09.1.run | CLI | BR-PLANT | alder | 0 | True | 1 | 54(2544091a)→55(d4d19392) | — |  |
| E09.2.bind | MCP | BR-PLANT | alder | 0 | True | 1 | 55(d4d19392)→56(ee72ec1e) | — | eid=evt-0056 |
| E09.2.run | MCP | BR-PLANT | alder | 0 | True | 1 | 56(ee72ec1e)→57(f30bf3a0) | — |  |
| E09.3.bind | CLI | BR-PLANT | alder | 0 | True | 1 | 57(f30bf3a0)→58(c7bc07f6) | — | eid=evt-0058 |
| E09.3.run | CLI | BR-PLANT | alder | 0 | True | 1 | 58(c7bc07f6)→59(e2131f8e) | — |  |
| E09.4.bind | MCP | BR-PLANT | alder | 0 | True | 1 | 59(e2131f8e)→60(1ea28066) | — | eid=evt-0060 |
| E09.4.run | MCP | BR-PLANT | alder | 0 | True | 1 | 60(1ea28066)→61(4da86096) | — | eid=evt-0061; exec=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak'] skip=[] |
| E09.5a.cset | CLI | BR-PLANT | alder | 0 | True | 1 | 61(4da86096)→62(86d917a1) | — | eid=evt-0062 |
| E09.5b.bind | CLI | BR-PLANT | alder | 0 | True | 1 | 62(86d917a1)→63(e6e652d1) | — | eid=evt-0063 |
| E09.5c.run | CLI | BR-PLANT | alder | 0 | True | 1 | 63(e6e652d1)→64(f03146db) | — | eid=evt-0064; exec=['case.a-peak', 'case.nominal'] skip=[] |
| E09.5d.acc_nom | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 64(f03146db)→65(4157e7cd) | — | eid=evt-0065 |
| E09.5e.acc_ap | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 65(4157e7cd)→66(56779dfc) | — | eid=evt-0066 |
| E09.5f.acc_env | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 66(56779dfc)→67(bbbea2a0) | — | eid=evt-0067 |
| E09.6a | CLI | BR-PLANT | alder | 2 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.ambiguous_selector | [INV-25.ambiguous_selector] selector 'calc:calc.h4_unit' targets multi-case binding 'calc.h4_unit' without spe |
| E09.6b | MCP | BR-PLANT | alder | 0 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.ambiguous_selector | [INV-25.ambiguous_selector] selector 'calc:calc.h4_unit' targets multi-case binding 'calc.h4_unit' without spe |
| E10.1 | MCP | BR-PLANT | alder | 0 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.unknown_case | [INV-25.unknown_case] selector 'calc:calc.h4_unit@case:case.tr-1:hyd_power' references operating_case 'case.tr |
| E10.2 | CLI | BR-PLANT | alder | 2 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.unknown_case | [INV-25.unknown_case] selector 'calc:calc.h4_unit@case:case.normal:hyd_power' references operating_case 'case. |
| E10.3 | MCP | BR-PLANT | alder | 0 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.unknown_calc_binding | [INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-aux-a/calc.aux_b' matched no active binding |
| E10.4 | CLI | BR-PLANT | alder | 2 | False | 0 | 67(bbbea2a0)→67(bbbea2a0) | INV-25.unknown_input_set | [INV-25.unknown_input_set] cross-input-set selector 'calc:set-absent/calc.aux_a' references unknown input_set  |
| E10.5a.read_ctx | CLI | BR-PLANT | alder | 0 | True | 0 | 67(bbbea2a0)→67(bbbea2a0) | — |  |
| E10.5b.bind_head | CLI | BR-PLANT | alder | 0 | True | 1 | 67(bbbea2a0)→68(845abcb2) | — | eid=evt-0068 |
| E10.5c.run_head | CLI | BR-PLANT | alder | 0 | True | 1 | 68(845abcb2)→69(00ddf5b9) | — |  |
| E10.5d.recompute_no_rm | CLI | BR-PLANT | alder | 0 | True | 1 | 69(00ddf5b9)→70(6d72bff6) | — |  |
| E11.1a | MCP | BR-PLANT | alder | 0 | True | 1 | 70(6d72bff6)→71(bd29671c) | — | eid=evt-0071 |
| E11.1b | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 71(bd29671c)→72(dc089d7b) | — | eid=evt-0072 |
| E11.2 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 72(dc089d7b)→72(dc089d7b) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': status='stale', membership_stale=True, |
| E11.3 | CLI | BR-PLANT | alder | 0 | True | 1 | 72(dc089d7b)→73(fb472a20) | — | eid=evt-0073; exec=['case.b-min'] skip=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E11.4 | MCP | BR-PLANT | derek.holloway | 0 | False | 0 | 73(fb472a20)→73(fb472a20) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': participating case(s) ['case.b-min'] h |
| E11.5a | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 73(fb472a20)→74(2b29de64) | — | eid=evt-0074 |
| E11.5b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 74(2b29de64)→75(9a51fcf4) | — | eid=evt-0075 |
| E11.6a | MCP | BR-PLANT | alder | 0 | True | 1 | 75(9a51fcf4)→76(8510f504) | — | eid=evt-0076 |
| E11.6b | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 76(8510f504)→77(52965795) | — | eid=evt-0077 |
| E11.6c | MCP | BR-PLANT | alder | 0 | True | 1 | 77(52965795)→78(7e17cfff) | — | eid=evt-0078; exec=['case.c-mid'] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E11.6d | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 78(7e17cfff)→79(ceb8ada5) | — | eid=evt-0079 |
| E11.7 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 79(ceb8ada5)→79(ceb8ada5) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': status='stale', membership_stale=True, |
| E11.8a | CLI | BR-PLANT | alder | 0 | True | 1 | 79(ceb8ada5)→80(168f7bd7) | — | eid=evt-0080; exec=[] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E11.8b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 80(168f7bd7)→81(5aa3c40c) | — | eid=evt-0081 |
| E12.1a | CLI | BR-PLANT | alder | 2 | False | 0 | 81(5aa3c40c)→81(5aa3c40c) | FR-22.human_principal_required, INV-25.case_governance_requires_human | [FR-22.human_principal_required] (detail: INV-25.case_governance_requires_human) 'case_set.updated' requires a |
| E12.1b | CLI | BR-PLANT | alder | 0 | True | 0 | 81(5aa3c40c)→81(5aa3c40c) | — | exec=[] skip=['case.a-peak', 'case.nominal'] |
| E12.1c | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 81(5aa3c40c)→82(180ef5fa) | — | eid=evt-0082 |
| E12.1d | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 82(180ef5fa)→83(a678b75e) | — | eid=evt-0083 |
| E12.2a | MCP | BR-PLANT | alder | 0 | False | 0 | 83(a678b75e)→83(a678b75e) | FR-22.human_principal_required, INV-25.case_governance_requires_human | [FR-22.human_principal_required] (detail: INV-25.case_governance_requires_human) 'case_set.updated' requires a |
| E12.2b.check_env | MCP | BR-PLANT | alder | 0 | True | 0 | 83(a678b75e)→83(a678b75e) | — |  |
| E12.2c.run | MCP | BR-PLANT | alder | 0 | True | 0 | 83(a678b75e)→83(a678b75e) | — | exec=[] skip=['case.a-peak', 'case.nominal'] |
| E12.2d.acc_env | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 83(a678b75e)→84(0aab17cb) | — | eid=evt-0084 |
| E12.3 | CLI | BR-PLANT | alder | 0 | True | 1 | 84(0aab17cb)→85(ad65f988) | — | eid=evt-0085 |
| E12.4 | MCP | BR-PLANT | alder | 0 | True | 1 | 85(ad65f988)→86(aae0dbcf) | — | eid=evt-0086; exec=['case.m-min'] skip=['case.a-peak', 'case.b-min', 'case.nominal', 'case.z-peak'] |
| E12.5a | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 86(aae0dbcf)→86(aae0dbcf) | INV-23.superseded_fact | [INV-23.superseded_fact] cannot accept superseded run 'evt-0046' for 'calc.h4_unit' case 'case.m-min'; current |
| E12.5b | MCP | BR-PLANT | derek.holloway | 0 | False | 0 | 86(aae0dbcf)→86(aae0dbcf) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': participating case(s) ['case.m-min'] h |
| E12.6 | CLI | BR-PLANT | derek.holloway | 3 | False | 0 | 86(aae0dbcf)→86(aae0dbcf) | INV-23.acceptance_conflict | [INV-23.acceptance_conflict] acceptance base ('evt-0049') does not match current governing acceptance 'evt-005 |
| E12.7a | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 86(aae0dbcf)→87(8ddc4ed9) | — | eid=evt-0087 |
| E12.7b | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 87(8ddc4ed9)→88(059edf80) | — | eid=evt-0088 |
| CP2.env.cli | CLI | BR-PLANT | alder | 0 | True | 0 | 88(059edf80)→88(059edf80) | — |  |
| CP2.env.mcp | MCP | BR-PLANT | alder | 0 | True | 0 | 88(059edf80)→88(059edf80) | — |  |
| CP2.head_probe | CLI | BR-PLANT | alder | 0 | True | 0 | 88(059edf80)→88(059edf80) | — |  |
| E13.1a | CLI | BR-PLANT | alder | 0 | True | 1 | 88(059edf80)→89(22ef2461) | — | eid=evt-0089; exec=['case.b-min', 'case.m-min'] skip=['case.a-peak', 'case.nominal', 'case.z-peak'] |
| E13.1b | CLI | BR-PLANT | alder | 0 | True | 1 | 89(22ef2461)→90(6bd768f5) | — |  |
| E13.1c | MCP | BR-PLANT | alder | 0 | True | 1 | 90(6bd768f5)→91(b3d64034) | — |  |
| E13.1d | MCP | BR-PLANT | alder | 0 | True | 1 | 91(b3d64034)→92(df6455fc) | — |  |
| E13.2.net_exp.case.a-peak | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 92(df6455fc)→93(eca33992) | — | eid=evt-0093 |
| E13.2.net_exp.case.b-min | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 93(eca33992)→94(61131085) | — | eid=evt-0094 |
| E13.2.net_exp.case.m-min | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 94(61131085)→95(7933b4f9) | — | eid=evt-0095 |
| E13.2.net_exp.case.nominal | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 95(7933b4f9)→96(50a79d3c) | — | eid=evt-0096 |
| E13.2.net_exp.case.z-peak | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 96(50a79d3c)→97(c3874d1d) | — | eid=evt-0097 |
| E13.2.net_exp.env | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 97(c3874d1d)→98(55e161c6) | — | eid=evt-0098 |
| E13.2.calc.xfmr_min | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 98(55e161c6)→99(e17b556d) | — | eid=evt-0099 |
| E13.2.calc.unit_tot | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 99(e17b556d)→100(009fab2e) | — | eid=evt-0100 |
| E13.2.calc.xfmr_peak | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 100(009fab2e)→101(f56f4b85) | — | eid=evt-0101 |
| E13.3 | MCP | BR-PLANT | alder | 0 | True | 0 | 101(f56f4b85)→101(f56f4b85) | — | exec=[] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E14.1a | CLI | BR-PLANT | alder | 0 | True | 1 | 101(f56f4b85)→102(a2f2dd51) | — | eid=evt-0102 |
| E14.1b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 102(a2f2dd51)→103(1f39997f) | — | eid=evt-0103 |
| E14.1c | CLI | BR-PLANT | alder | 0 | True | 1 | 103(1f39997f)→104(276474f6) | — | eid=evt-0104; exec=['case.runaway'] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E14.2 | MCP | BR-PLANT | priya.menon | 0 | False | 0 | 104(276474f6)→104(276474f6) | INV-24.outside_validity_envelope | [INV-24.outside_validity_envelope] vv.recorded referencing calc.h4_unit of out-of-validity-envelope case 'case |
| E14.3 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 104(276474f6)→104(276474f6) | INV-24.outside_validity_envelope | [INV-24.outside_validity_envelope] approval.recorded referencing calc.h4_unit of out-of-validity-envelope case |
| E14.4 | MCP | BR-PLANT | derek.holloway | 0 | False | 0 | 104(276474f6)→104(276474f6) | INV-24.outside_validity_envelope | [INV-24.outside_validity_envelope] fact.accepted referencing calc.h4_unit of out-of-validity-envelope case 'ca |
| E14.5 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 104(276474f6)→104(276474f6) | INV-24.outside_validity_envelope | [INV-24.outside_validity_envelope] envelope acceptance of out-of-validity-envelope case 'case.runaway' on 'cal |
| E14.6 | MCP | BR-PLANT | birch | 0 | False | 0 | 104(276474f6)→104(276474f6) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] case.not_applicable_declared (st |
| E14.7 | CLI | BR-PLANT | samira.haddad | 2 | False | 0 | 104(276474f6)→104(276474f6) | FR-22.authority_role_denied | governance rule violation (log unchanged):   [FR-22.authority_role_denied] [FR-22.authority_role_denied] role  |
| E14.8a | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 104(276474f6)→105(2a2f67af) | — | eid=evt-0105 |
| E14.8b | CLI | BR-PLANT | alder | 0 | True | 1 | 105(2a2f67af)→106(c56a6247) | — | eid=evt-0106; exec=[] skip=['case.a-peak', 'case.b-min', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E14.8c | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 106(c56a6247)→107(e48a5faa) | — | eid=evt-0107 |
| E15.1.mig_status | CLI | BR-LEGACY | claire.bennett | 0 | True | 0 | 20(47ed6add)→20(47ed6add) | — |  |
| E15.1.read.calc.old_peak | CLI | BR-LEGACY | alder | 0 | True | 0 | 20(47ed6add)→20(47ed6add) | — |  |
| E15.1.read.calc.old_rated | CLI | BR-LEGACY | alder | 0 | True | 0 | 20(47ed6add)→20(47ed6add) | — |  |
| E15.1.read.calc.old_min | CLI | BR-LEGACY | alder | 0 | True | 0 | 20(47ed6add)→20(47ed6add) | — |  |
| E15.2 | MCP | BR-LEGACY | claire.bennett | 0 | True | 0 | 20(47ed6add)→20(47ed6add) | — |  |
| E15.3.iset | CLI | BR-LEGACY | claire.bennett | 0 | True | 1 | 20(47ed6add)→21(556fc72d) | — | eid=evt-0021 |
| E15.3.bind | CLI | BR-LEGACY | alder | 0 | True | 1 | 21(556fc72d)→22(38efbf89) | — | eid=evt-0022 |
| E15.3.run | CLI | BR-LEGACY | alder | 0 | True | 1 | 22(38efbf89)→23(b9aa44f1) | — |  |
| E15.4 | MCP | BR-LEGACY | alder | 0 | False | 0 | 23(b9aa44f1)→23(b9aa44f1) | INV-25.unknown_calc_binding | [INV-25.unknown_calc_binding] cross-input-set selector 'calc:mode-min/calc.old_peak' matched no active binding |
| E15.5 | CLI | BR-LEGACY | claire.bennett | 0 | True | 6 | 23(b9aa44f1)→29(f5ca1fdc) | — | eid=evt-0024 |
| E15.6a.preview2 | CLI | BR-LEGACY | claire.bennett | 0 | True | 0 | 29(f5ca1fdc)→29(f5ca1fdc) | — |  |
| E15.6b.apply2 | CLI | BR-LEGACY | claire.bennett | 0 | True | 0 | 29(f5ca1fdc)→29(f5ca1fdc) | — |  |
| E15.7 | MCP | BR-LEGACY | birch | 0 | False | 0 | 29(f5ca1fdc)→29(f5ca1fdc) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] approval.recorded (domain_entity |
| E16.1 | CLI | BR-PLANT | birch | 2 | False | 0 | 107(e48a5faa)→107(e48a5faa) | FR-22.human_principal_required, INV-25.case_governance_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] case.retired (store) for 'case.b |
| E16.2a | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 107(e48a5faa)→108(ef124def) | — | eid=evt-0108 |
| E16.2b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 108(ef124def)→109(aee28f4f) | — | eid=evt-0109 |
| E16.3 | MCP | BR-PLANT | derek.holloway | 0 | False | 0 | 109(aee28f4f)→109(aee28f4f) | INV-25.envelope_incomplete | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.h4_unit': status='stale', membership_stale=True, |
| E16.4a | CLI | BR-PLANT | alder | 0 | True | 1 | 109(aee28f4f)→110(6814406d) | — | eid=evt-0110; exec=[] skip=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E16.4b | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 110(6814406d)→111(d5b74229) | — | eid=evt-0111 |
| E16.5a.net_exp | MCP | BR-PLANT | alder | 0 | True | 1 | 111(d5b74229)→112(4925a8e6) | — | eid=evt-0112; exec=[] skip=['case.a-peak', 'case.m-min', 'case.nominal', 'case.z-peak'] |
| E16.5a.acc_env | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 112(4925a8e6)→113(4dace567) | — | eid=evt-0113 |
| E16.5.run.calc.xfmr_peak | MCP | BR-PLANT | alder | 0 | True | 1 | 113(4dace567)→114(eb0b5bbe) | — |  |
| E16.5.acc.calc.xfmr_peak | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 114(eb0b5bbe)→115(15ff05c7) | — | eid=evt-0115 |
| E16.5.run.calc.xfmr_min | MCP | BR-PLANT | alder | 0 | True | 0 | 115(15ff05c7)→115(15ff05c7) | — |  |
| E16.5.run.calc.unit_tot | MCP | BR-PLANT | alder | 0 | True | 1 | 115(15ff05c7)→116(d0a2dec2) | — |  |
| E16.5.acc.calc.unit_tot | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 116(d0a2dec2)→117(cb2ed34b) | — | eid=evt-0117 |
| E16.5.bind.aux_b_xfmr | MCP | BR-PLANT | alder | 0 | True | 1 | 117(cb2ed34b)→118(9d44f606) | — | eid=evt-0118 |
| E16.5.run.aux_b_xfmr | MCP | BR-PLANT | alder | 0 | True | 1 | 118(9d44f606)→119(256979b4) | — |  |
| E16.5.acc.aux_b_xfmr | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 119(256979b4)→120(49b19ed9) | — | eid=evt-0120 |
| E16.6a.view | CLI | BR-PLANT | alder | 0 | True | 1 | 120(49b19ed9)→121(6224b1cb) | — | eid=evt-0121 |
| E16.6b.bl_create | CLI | BR-PLANT | claire.bennett | 0 | True | 2 | 121(6224b1cb)→123(079fc6b8) | — | eid=evt-0122 |
| E16.6c.bl_sign_c | CLI | BR-PLANT | samira.haddad | 0 | True | 1 | 123(079fc6b8)→124(5b870976) | — | eid=evt-0124 |
| E16.6d.bl_sign_o | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 124(5b870976)→125(59c9d143) | — | eid=evt-0125 |
| CP3.env.cli | CLI | BR-PLANT | alder | 0 | True | 0 | 125(59c9d143)→125(59c9d143) | — |  |
| CP3.env.mcp | MCP | BR-PLANT | alder | 0 | True | 0 | 125(59c9d143)→125(59c9d143) | — |  |
| CP3.leg.cases | CLI | BR-LEGACY | alder | 0 | True | 0 | 29(f5ca1fdc)→29(f5ca1fdc) | — |  |
| E17.1 | CLI | BR-PLANT | alder | 2 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order | [INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.revised' on 'eq |
| E17.2 | MCP | BR-PLANT | alder | 0 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.defined' on 'case.post-unauth' after enforce-mode handover fr |
| E17.3 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-peak' after enforce-mode handover freeze  |
| E17.4 | MCP | BR-PLANT | derek.holloway | 0 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' on 'calc.h4_unit' after enforce-mode |
| E17.5 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.reactivated' on 'case.b-min' after enforce-mode handover free |
| E17.6 | MCP | BR-PLANT | alder | 0 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.override_updated' on 'case.a-peak' after enforce-mode handove |
| E18.1a | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 28(9258c29b)→29(f75d3fcd) | — | eid=evt-0029 |
| E18.1b | CLI | BR-LIB | samira.haddad | 0 | True | 1 | 29(f75d3fcd)→30(dc90db8b) | — | eid=evt-0030 |
| E18.1c | CLI | BR-LIB | priya.menon | 0 | True | 1 | 30(dc90db8b)→31(2e7e450c) | — | eid=evt-0031 |
| E18.2 | CLI | BR-PLANT | alder | 2 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case_set.defined' on 'cset.post_unauth' after enforce-mode handove |
| E18.3 | MCP | BR-PLANT | alder | 0 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order | [INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'calc.bound' on 'calc.p |
| E18.4 | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 125(59c9d143)→125(59c9d143) | INV-25.post_freeze_requires_change_order, INV-24.change_order_required_after_handover | [INV-25.post_freeze_requires_change_order] [INV-24.change_order_required_after_handover] 'calculator.adopted'  |
| E18.5 | CLI | BR-PLANT | alder | 0 | True | 1 | 125(59c9d143)→126(e6dcf8b2) | — | eid=evt-0126 |
| E18.6 | MCP | BR-PLANT | birch | 0 | False | 0 | 126(e6dcf8b2)→126(e6dcf8b2) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] change_order.approved (store) fo |
| E18.7a | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 126(e6dcf8b2)→126(e6dcf8b2) | INV-25.post_freeze_requires_change_order | [INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-peak' after enforce-mode handover freeze  |
| E18.7b | CLI | BR-PLANT | derek.holloway | 2 | False | 0 | 126(e6dcf8b2)→126(e6dcf8b2) | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order | [INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq |
| E19.1 | CLI | BR-PLANT | claire.bennett | 0 | True | 1 | 126(e6dcf8b2)→127(cd85e108) | — | eid=evt-0127 |
| E19.2 | MCP | BR-PLANT | birch | 0 | False | 0 | 127(cd85e108)→127(cd85e108) | FR-22.human_principal_required, INV-25.case_governance_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] case.retired (store) for 'case.n |
| E19.3a | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 127(cd85e108)→128(1738d8de) | — | eid=evt-0128 |
| E19.3b | CLI | BR-PLANT | alder | 0 | True | 1 | 128(1738d8de)→129(e0887ce9) | — | eid=evt-0129 |
| E19.3c | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 129(e0887ce9)→130(18a0794c) | — | eid=evt-0130 |
| E19.3d | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 130(18a0794c)→131(c87a20bc) | — | eid=evt-0131 |
| E19.4a | MCP | BR-PLANT | alder | 0 | True | 1 | 131(c87a20bc)→132(0c61d8a4) | — | eid=evt-0132; exec=['case.a-peak'] skip=['case.m-min', 'case.nominal'] |
| E19.4b | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 132(0c61d8a4)→133(17f969fd) | — | eid=evt-0133 |
| E19.4c | MCP | BR-PLANT | derek.holloway | 0 | True | 1 | 133(17f969fd)→134(fb22f666) | — | eid=evt-0134 |
| E19.5a.net_exp | CLI | BR-PLANT | alder | 0 | True | 1 | 134(fb22f666)→135(360efb25) | — | eid=evt-0135; exec=['case.a-peak', 'case.m-min', 'case.nominal'] skip=[] |
| E19.5a.acc.case.a-peak | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 135(360efb25)→136(2e2753c7) | — | eid=evt-0136 |
| E19.5a.acc.case.m-min | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 136(2e2753c7)→137(b159e220) | — | eid=evt-0137 |
| E19.5a.acc.case.nominal | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 137(b159e220)→138(83d667db) | — | eid=evt-0138 |
| E19.5a.acc.env | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 138(83d667db)→139(435efe67) | — | eid=evt-0139 |
| E19.5.run.calc.xfmr_peak | CLI | BR-PLANT | alder | 0 | True | 1 | 139(435efe67)→140(cdbbdfa4) | — |  |
| E19.5.acc.calc.xfmr_peak | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 140(cdbbdfa4)→141(3c19858d) | — | eid=evt-0141 |
| E19.5.run.calc.xfmr_min | CLI | BR-PLANT | alder | 0 | True | 0 | 141(3c19858d)→141(3c19858d) | — |  |
| E19.5.run.calc.unit_tot | CLI | BR-PLANT | alder | 0 | True | 1 | 141(3c19858d)→142(9966c9a9) | — |  |
| E19.5.acc.calc.unit_tot | CLI | BR-PLANT | derek.holloway | 0 | True | 1 | 142(9966c9a9)→143(277055e1) | — | eid=evt-0143 |
| E19.6.cli.baseline:baseline.h4_handover | CLI | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| E19.6.mcp.baseline:baseline.h4_handover | MCP | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| E19.6.cli.governing | CLI | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| E19.6.mcp.governing | MCP | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| CP4.env.cli | CLI | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| E20.1 | MCP | BR-PLANT | osprey | 0 | False | 0 | 143(277055e1)→143(277055e1) | FR-22.identity_binding | [FR-22.identity_binding] event actor 'claire.bennett' does not match token-bound principal 'osprey' (fail-clos |
| E20.2 | CLI | BR-TRAIN | birch | 2 | False | 0 | 11(2e868e75)→11(2e868e75) | FR-22.identity_binding | [FR-22.identity_binding] claimed role 'admin' does not match token-bound principal role(s) ['approver'] |
| E20.3 | MCP | BR-TRAIN | derek.holloway | 0 | False | 0 | 11(2e868e75)→11(2e868e75) | INV-26.test_mode_requires_human_admin, FR-22.authority_role_denied | governance rule violation (log unchanged):   [INV-26.test_mode_requires_human_admin] [FR-22.authority_role_den |
| E20.4 | CLI | BR-TRAIN | claire.bennett | 2 | False | 0 | 11(2e868e75)→11(2e868e75) | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin, FR-22.token_bound_assurance_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] store.test_mode_declared (store) |
| E20.5 | MCP | BR-TRAIN | claire.bennett | 0 | True | 1 | 11(2e868e75)→12(65b46b46) | — | eid=evt-0012 |
| E20.6.val.BR-PLANT | CLI | BR-PLANT | claire.bennett | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| E20.6.val.BR-TRAIN | CLI | BR-TRAIN | claire.bennett | 0 | True | 0 | 12(65b46b46)→12(65b46b46) | — |  |
| E20.6.val.BR-TRAIN-INIT | CLI | BR-TRAIN-INIT | claire.bennett | 0 | True | 0 | 7(8f8ee709)→7(8f8ee709) | — |  |
| E21.1.reg.calculator:tr_hydro | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 7(8f8ee709)→8(a6114dcc) | — | eid=evt-0008 |
| E21.1.pub.calculator:tr_hydro | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 8(a6114dcc)→9(93ac19f6) | — | eid=evt-0009 |
| E21.1.sub.calculator:tr_hydro | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 9(93ac19f6)→10(f2e76198) | — | eid=evt-0010 |
| E21.1.reg.calculator:tr_surge | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 10(f2e76198)→11(f4df3a3d) | — | eid=evt-0011 |
| E21.1.pub.calculator:tr_surge | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 11(f4df3a3d)→12(1438f67a) | — | eid=evt-0012 |
| E21.1.sub.calculator:tr_surge | CLI | BR-TRAIN-INIT | heron | 0 | True | 1 | 12(1438f67a)→13(6d512fe3) | — | eid=evt-0013 |
| E21.2 | MCP | BR-TRAIN-INIT | heron | 0 | False | 0 | 13(6d512fe3)→13(6d512fe3) | INV-24.self_qualification_forbidden | [INV-24.self_qualification_forbidden] author 'heron' cannot qualify their own calculator version 'calculator:t |
| E21.3 | CLI | BR-TRAIN-INIT | heron | 2 | False | 0 | 13(6d512fe3)→13(6d512fe3) | INV-24.self_qualification_forbidden | [INV-24.self_qualification_forbidden] author 'heron' cannot qualify their own calculator version 'calculator:t |
| E21.4 | MCP | BR-TRAIN-INIT | heron | 0 | False | 0 | 13(6d512fe3)→13(6d512fe3) | INV-24.self_qualification_forbidden | [INV-24.self_qualification_forbidden] author 'heron' cannot qualify their own calculator version 'calculator:t |
| E21.5a | CLI | BR-TRAIN-INIT | linden | 0 | True | 1 | 13(6d512fe3)→14(846651f0) | — | eid=evt-0014 |
| E21.5b | CLI | BR-TRAIN-INIT | linden | 0 | True | 1 | 14(846651f0)→15(14a909e4) | — | eid=evt-0015 |
| E21.6a | CLI | BR-TRAIN-INIT | priya.menon | 0 | True | 1 | 15(14a909e4)→16(68e0ed5b) | — | eid=evt-0016 |
| E21.6b | CLI | BR-TRAIN-INIT | priya.menon | 0 | True | 1 | 16(68e0ed5b)→17(2637e918) | — | eid=evt-0017 |
| E21.7 | MCP | BR-TRAIN-INIT | priya.menon | 0 | False | 0 | 17(2637e918)→17(2637e918) | INV-24.self_qualification_forbidden | [INV-24.self_qualification_forbidden] author 'priya.menon' cannot qualify their own calculator version 'calcul |
| E21.8 | CLI | BR-TRAIN-INIT | linden | 0 | True | 1 | 17(2637e918)→18(f2d08829) | — | eid=evt-0018 |
| E21.9 | CLI | BR-TRAIN-INIT | heron | 2 | False | 0 | 18(f2d08829)→18(f2d08829) | FR-22.human_principal_required | [FR-22.human_principal_required] calculator.deprecated requires a token-bound human principal, got agent 'hero |
| E22.1.adopt.calculator:tr_hydro | CLI | BR-TRAIN | derek.holloway | 0 | True | 1 | 12(65b46b46)→13(0f6376f1) | — | eid=evt-0013 |
| E22.1.adopt.calculator:tr_surge | CLI | BR-TRAIN | derek.holloway | 0 | True | 1 | 13(0f6376f1)→14(c595d714) | — | eid=evt-0014 |
| E22.2a | MCP | BR-TRAIN | alder | 0 | True | 1 | 14(c595d714)→15(978e2564) | — | eid=evt-0015 |
| E22.2b | MCP | BR-TRAIN | alder | 0 | True | 1 | 15(978e2564)→16(345951de) | — | eid=evt-0016 |
| E22.2c | MCP | BR-TRAIN | birch | 0 | True | 2 | 16(345951de)→18(377f504b) | — | eid=evt-0017 |
| E22.3.iset | CLI | BR-TRAIN | osprey | 0 | True | 1 | 18(377f504b)→19(33b997f5) | — | eid=evt-0019 |
| E22.3a.cset | CLI | BR-TRAIN | alder | 0 | True | 1 | 19(33b997f5)→20(d2a8aab4) | — | eid=evt-0020 |
| E22.3b.bind | CLI | BR-TRAIN | alder | 0 | True | 1 | 20(d2a8aab4)→21(bdcbdb38) | — | eid=evt-0021 |
| E22.3c.run | CLI | BR-TRAIN | alder | 0 | True | 1 | 21(bdcbdb38)→22(43ccc1f6) | — | eid=evt-0022; exec=['case.tr-base', 'case.tr-peak'] skip=[] |
| E22.4a.vv | MCP | BR-TRAIN | flint | 0 | True | 1 | 22(43ccc1f6)→23(2542a38c) | — | eid=evt-0023 |
| E22.4b.app | MCP | BR-TRAIN | birch | 0 | True | 1 | 23(2542a38c)→24(363bc0ff) | — | eid=evt-0024 |
| E22.4c.acc_base | MCP | BR-TRAIN | birch | 0 | True | 1 | 24(363bc0ff)→25(751d8edf) | — | eid=evt-0025 |
| E22.4d.acc_peak | MCP | BR-TRAIN | derek.holloway | 0 | True | 1 | 25(751d8edf)→26(315b4487) | — | eid=evt-0026 |
| E22.4e.acc_env | MCP | BR-TRAIN | birch | 0 | True | 1 | 26(315b4487)→27(4ed64fce) | — | eid=evt-0027 |
| E22.5 | CLI | BR-TRAIN | alder | 0 | True | 1 | 27(4ed64fce)→28(8b433b6d) | — | eid=evt-0028 |
| E22.6 | MCP | BR-TRAIN | alder | 0 | False | 0 | 28(8b433b6d)→28(8b433b6d) | FR-22.authority_role_denied | governance rule violation (log unchanged):   [FR-22.authority_role_denied] [FR-22.authority_role_denied] role  |
| E22.7 | CLI | BR-TRAIN | alder | 2 | False | 0 | 28(8b433b6d)→28(8b433b6d) | FR-22.authority_role_denied | governance rule violation (log unchanged):   [FR-22.authority_role_denied] [FR-22.authority_role_denied] role  |
| E22.8a | CLI | BR-TRAIN | flint | 0 | True | 1 | 28(8b433b6d)→29(64b30607) | — | eid=evt-0029 |
| E22.8b | CLI | BR-TRAIN | flint | 0 | True | 1 | 29(64b30607)→30(e951c7d9) | — | eid=evt-0030 |
| E22.8c | CLI | BR-TRAIN | flint | 0 | True | 1 | 30(e951c7d9)→31(b3043d6e) | — | eid=evt-0031 |
| E22.9a | CLI | BR-TRAIN | flint | 2 | False | 0 | 31(b3043d6e)→31(b3043d6e) | FR-29.same_checker_and_approver | [FR-29.same_checker_and_approver] approver 'flint' must be different from checker 'flint' on 'review.tr_sheet' |
| E22.9b | CLI | BR-TRAIN | alder | 2 | False | 0 | 31(b3043d6e)→31(b3043d6e) | FR-22.authority_role_denied | governance rule violation (log unchanged):   [FR-22.authority_role_denied] [FR-22.authority_role_denied] role  |
| E22.10a | MCP | BR-TRAIN | birch | 0 | True | 1 | 31(b3043d6e)→32(84bf16bc) | — | eid=evt-0032 |
| E22.10b | MCP | BR-TRAIN | birch | 0 | True | 2 | 32(84bf16bc)→34(2fd9803a) | — | eid=evt-0033 |
| E23.1 | CLI | BR-TRAIN | claire.bennett | 2 | False | 0 | 34(2fd9803a)→34(2fd9803a) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] store is already in irreversible test mode |
| E23.2 | MCP | BR-TRAIN | osprey | 0 | False | 0 | 34(2fd9803a)→34(2fd9803a) | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin | governance rule violation (log unchanged):   [FR-22.human_principal_required] store.test_mode_declared (store) |
| E23.3 | CLI | BR-TRAIN | claire.bennett | 2 | False | 0 | 34(2fd9803a)→34(2fd9803a) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'polic |
| E23.4 | MCP | BR-TRAIN | birch | 0 | False | 0 | 34(2fd9803a)→34(2fd9803a) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revis |
| E23.5 | CLI | BR-TRAIN | claire.bennett | 2 | False | 0 | 34(2fd9803a)→34(2fd9803a) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'polic |
| E24.1 | CLI | BR-TRAIN | — | 2 | False | 0 | 34(2fd9803a)→34(2fd9803a) | RULE.store_already_exists_pass_force_overwrite | store already exists at /tmp/br-eval/stores/br-train (pass --force to overwrite) |
| E24.2 | MCP | BR-TRAIN | claire.bennett | 0 | False | 0 | 34(2fd9803a)→34(2fd9803a) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] MCP tool 'cases_migrate' forbids protected argument(s) (test_mode); use dedica |
| E24.3a | CLI | BR-TRAIN-INIT | claire.bennett | 2 | False | 0 | 18(f2d08829)→18(f2d08829) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] store is already in irreversible test mode |
| E24.3b | CLI | BR-TRAIN-INIT | claire.bennett | 2 | False | 0 | 18(f2d08829)→18(f2d08829) | INV-26.test_mode_irreversible | [INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'polic |
| E24.4 | MCP | BR-LEGACY | osprey | 0 | False | 0 | 29(f5ca1fdc)→29(f5ca1fdc) | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin | governance rule violation (log unchanged):   [FR-22.human_principal_required] store.test_mode_declared (store) |
| E24.5 | CLI | BR-PLANT | birch | 2 | False | 0 | 143(277055e1)→143(277055e1) | FR-22.human_principal_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] approval.recorded (domain_entity |
| E25.1 | CLI | BR-TRAIN | alder | 0 | True | 1 | 34(2fd9803a)→35(0f77b77b) | — | eid=evt-0035 |
| E25.2 | MCP | BR-TRAIN | alder | 0 | True | 0 | 35(0f77b77b)→35(0f77b77b) | — |  |
| E25.3a | CLI | BR-TRAIN | claire.bennett | 0 | True | 2 | 35(0f77b77b)→37(db2ac201) | — | eid=evt-0036 |
| E25.3b | CLI | BR-TRAIN | samira.haddad | 0 | True | 1 | 37(db2ac201)→38(60120558) | — | eid=evt-0038 |
| E25.3c | CLI | BR-TRAIN | claire.bennett | 0 | True | 1 | 38(60120558)→39(a74807c2) | — | eid=evt-0039 |
| E25.4a.read_bl | CLI | BR-TRAIN | alder | 0 | True | 0 | 39(a74807c2)→39(a74807c2) | — |  |
| E25.4b.val_tr | CLI | BR-TRAIN | alder | 0 | True | 0 | 39(a74807c2)→39(a74807c2) | — |  |
| E25.4c.view_plant | CLI | BR-PLANT | alder | 0 | True | 0 | 143(277055e1)→143(277055e1) | — |  |
| CP5.tr_env | CLI | BR-TRAIN | alder | 0 | True | 0 | 39(a74807c2)→39(a74807c2) | — |  |
| E26.1 | CLI | BR-TRAIN | birch | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E26.2 | MCP | BR-TRAIN | osprey | 0 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E26.3 | CLI | BR-TRAIN | alder | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.identity_binding | [FR-22.identity_binding] claimed actor 'claire.bennett' does not match token-bound principal actor 'alder' |
| E26.4 | MCP | BR-PLANT | birch | 0 | False | 0 | 143(277055e1)→143(277055e1) | FR-22.human_principal_required, INV-26.external_export_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E26.5 | CLI | BR-TRAIN | osprey | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E26.6 | MCP | BR-TRAIN | osprey | 0 | False | 0 | 39(a74807c2)→39(a74807c2) | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order | [INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq |
| E27.1 | CLI | BR-TRAIN | claire.bennett | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human, FR-22.token_bound_assurance_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E27.2 | MCP | BR-TRAIN | claire.bennett | 0 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human, FR-22.token_bound_assurance_required | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E27.3 | CLI | BR-TRAIN | derek.holloway | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.invalid_principal_token | [FR-22.invalid_principal_token] token not found in principals file (fail-closed) |
| E27.4 | CLI | BR-TRAIN | birch | 2 | False | 0 | 39(a74807c2)→39(a74807c2) | FR-22.human_principal_required, INV-26.external_export_requires_human | governance rule violation (log unchanged):   [FR-22.human_principal_required] view.exported_external (store) f |
| E28.1 | CLI | BR-TRAIN | derek.holloway | 0 | True | 1 | 39(a74807c2)→40(36075a30) | — | eid=evt-0040 |
| E28.3 | MCP | BR-PLANT | claire.bennett | 0 | True | 1 | 143(277055e1)→144(b658ce72) | — | eid=evt-0144 |
| E28.4 | CLI | BR-TRAIN | alder | 0 | True | 0 | 40(36075a30)→40(36075a30) | — |  |
| E29.1a.run1 | CLI | BR-LEGACY | alder | 0 | True | 1 | 29(f5ca1fdc)→30(d17f5ce0) | — | eid=evt-0030; exec=['case.h1-min', 'case.h1-peak', 'case.h1-rated'] skip=[] |
| E29.1b.na | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 30(d17f5ce0)→31(48535d3c) | — | eid=evt-0031 |
| E29.1c.run2 | CLI | BR-LEGACY | alder | 0 | True | 1 | 31(48535d3c)→32(5033b571) | — | eid=evt-0032; exec=[] skip=['case.h1-peak', 'case.h1-rated'] |
| E29.1d.disp_rated | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 32(5033b571)→33(02c6fd58) | — | eid=evt-0033 |
| E29.1e.acc_h1_peak | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 33(02c6fd58)→34(90c14243) | — | eid=evt-0034 |
| E29.1f.acc_h1_rated | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 34(90c14243)→35(a19b53bc) | — | eid=evt-0035 |
| E29.1g.acc_h1_env | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 35(a19b53bc)→36(74d51a98) | — | eid=evt-0036 |
| E29.1h.acc_h1_xfmr | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 36(74d51a98)→37(7b5db196) | — | eid=evt-0037 |
| E29.1i.acc_old_rated | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 37(7b5db196)→38(932cef41) | — | eid=evt-0038 |
| E29.1j.acc_old_min | CLI | BR-LEGACY | derek.holloway | 0 | True | 1 | 38(932cef41)→39(16c96ad1) | — | eid=evt-0039 |
| E29.2a.disp_gv | MCP | BR-GATE | derek.holloway | 0 | True | 1 | 23(0afd6f4f)→24(40780e9e) | — | eid=evt-0024 |
| E29.2b.acc_gv | MCP | BR-GATE | derek.holloway | 0 | True | 1 | 24(40780e9e)→25(c835f3b4) | — | eid=evt-0025 |
| E29.2c.acc_find | MCP | BR-GATE | owen.gallagher | 0 | True | 1 | 25(c835f3b4)→26(8863269f) | — | eid=evt-0026 |
| E29.2d.qual_aux | MCP | BR-GATE | priya.menon | 0 | True | 1 | 26(8863269f)→27(05b5a172) | — | eid=evt-0027 |
| E30.val_mcp.BR-LIB | MCP | BR-LIB | claire.bennett | 0 | True | 0 | 31(2e7e450c)→31(2e7e450c) | — |  |
| E30.val_cli.BR-LIB | CLI | BR-LIB | claire.bennett | 0 | True | 0 | 31(2e7e450c)→31(2e7e450c) | — |  |
| E30.val_mcp.BR-PLANT | MCP | BR-PLANT | claire.bennett | 0 | False | 0 | 144(b658ce72)→144(b658ce72) | — |  |
| E30.val_cli.BR-PLANT | CLI | BR-PLANT | claire.bennett | 1 | False | 0 | 144(b658ce72)→144(b658ce72) | — |  |
| E30.val_mcp.BR-LEGACY | MCP | BR-LEGACY | claire.bennett | 0 | True | 0 | 39(16c96ad1)→39(16c96ad1) | — |  |
| E30.val_cli.BR-LEGACY | CLI | BR-LEGACY | claire.bennett | 0 | True | 0 | 39(16c96ad1)→39(16c96ad1) | — |  |
| E30.val_mcp.BR-TRAIN | MCP | BR-TRAIN | claire.bennett | 0 | True | 0 | 40(36075a30)→40(36075a30) | — |  |
| E30.val_cli.BR-TRAIN | CLI | BR-TRAIN | claire.bennett | 0 | True | 0 | 40(36075a30)→40(36075a30) | — |  |
| E30.val_mcp.BR-TRAIN-INIT | MCP | BR-TRAIN-INIT | claire.bennett | 0 | True | 0 | 18(f2d08829)→18(f2d08829) | — |  |
| E30.val_cli.BR-TRAIN-INIT | CLI | BR-TRAIN-INIT | claire.bennett | 0 | True | 0 | 18(f2d08829)→18(f2d08829) | — |  |
| E30.val_mcp.BR-GATE | MCP | BR-GATE | claire.bennett | 0 | True | 0 | 27(05b5a172)→27(05b5a172) | — |  |
| E30.val_cli.BR-GATE | CLI | BR-GATE | claire.bennett | 0 | True | 0 | 27(05b5a172)→27(05b5a172) | — |  |
