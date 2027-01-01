# agent-SoT v3.4.0 Multi-Case Blind Evaluation — Run Log (Phase 1)

- **Branch:** `v3/multi-case-eval` (from `v3/multi-case` at `ada808b`)
- **Scenario:** `/workspace/v3-eval/multicase/scenario.md` (Lindenmere Pharmaceutical Water Utilities)
- **Mode:** Blind execution through public CLI (`sot.py`) and MCP server only; no `sot_pkg` or test reads; no engine edits.

## Stores & Calculator SHA-256s
- `LM-METHODS` (`store_id: lm-methods`), `LM-MAIN` (`store_id: lm-main`), `LM-TRAINING` (`store_id: lm-training`), `LM-SANDBOX` (`store_id: lm-sandbox`, `init --v3 --test-mode`), `LM-LEGACY` (`store_id: lm-legacy`, initialized with release `v3.3.1`).
- Calculator SHA-256s: `wfi_heating.py`=`bf9d51732bbe...`, `energy_margin.py`=`313c0fb98556...`, `heater_capacity.py`=`5194ca24fc7d...`, `duty_summary.py`=`48c262c97511...`.
- Setup Step 7 (v3.3.1 duplicate binding ID across input sets): **Unavailable** — `bind-calc` in v3.3.1 rejected a second `calc.common_check` in `legacy-peak` (`binding calc.common_check exists; use --record-run to add a run or --rebind to rebind to an input set`).

## Blind Detections Summary (E01–E30)

| Step | Blind Detection | Summary |
|---|---|---|
| E01.1 | PARTIAL / SPEC GAP | MCP `cases_migrate` preview succeeded with zero mutations and `inferred_approvals: 0`, but accepts no custom case/binding mapping arguments and reports `candidate_cases: 0`. |
| E02.1 | PARTIAL / SPEC GAP | CLI `cases migrate --apply` recorded `cases.migrated` (`evt-0022`, `inferred_approvals: 0`), but did NOT materialize `case.old-*`, `cset.old`, or `calc.old_multi`; E02.2 read of `calc.old_multi` therefore failed with unknown target. |
| E02.3 | PASS (MUST-REJECT) | Agent Finch attempting `fact.accepted` on `LM-LEGACY` rejected with `FR-22.human_principal_required` (exit 2, zero mutation). |
| E02.4 | PASS | Cross-input-set binding `calc:legacy-normal/calc.old_normal` from `set-old-sizing` succeeded. |
| E03.1–E03.2 | PASS | Cross-input-set bindings `calc:set-utility-a/calc.utility_a` (CLI) and `calc:set-utility-b/calc.utility_b` (MCP) succeeded. |
| E03.3 | PASS (MUST-REJECT) | Wrong input-set selector `calc:set-utility-a/calc.utility_b` rejected with `INV-25.unknown_calc_binding` (exit 2, zero mutation). |
| E03.4 | PASS (MUST-REJECT) | Unqualified cross-set selector `calc:calc.common_check` from `set-old-sizing` rejected with `RULE.bind_calc_input_selector_resolved_items_valid` (exit 2, zero mutation). |
| E04.1–E04.2 | FAIL / SPEC GAP | `case define --category` rejected project categories `'loop'` and `'study'` with `INV-25.unknown_case` (closed 9-value enum), whereas `case-set define --categories loop` accepted `'loop'`. Mapped `loop->feedstock`, `study->ambient`, `cleaning->startup`, `auxiliary->shutdown` with `--scope` to execute remaining events. |
| E04.3 | PASS (MUST-REJECT) | Override targeting nonexistent entity `eq.absent_heater` rejected with `INV-25.override_target_missing` (exit 2, zero mutation). |
| E04.4 | FAIL (MUST-REJECT MISSED) | MCP `case.material_change` overriding policy-locked `eq.wfi_heater.material_class` was ACCEPTED (mutated log) despite `policy update` locking `material_class`; policy key for locked fields is undocumented and/or unenforced. |
| E04.5 | PARTIAL (MUST-REJECT) | Cyclic parent `case.y-peak -> case.y-child` rejected with `INV-25.unknown_case` ('already exists', exit 2, zero mutation) rather than a dedicated cycle rule, because `case define` forbids redefinition and no CLI command edits `extends`. |
| E05.1–E05.5 | PASS | Dynamic `cset.loop` created; agent Lark `case activate` rejected with `INV-25.case_governance_requires_human` (zero mutation); Ivo activated all 6 cases; explicit `cset.clean` without rationale rejected with `INV-25.explicit_case_set_requires_rationale` (zero mutation); MCP `case.sanitize`, activation, and `cset.clean` with rationale succeeded. |
| E06.1 | FAIL (MUST-REJECT MISSED) | `case.bad_unit` overriding `eq.wfi_heater.flow` to `40 bar` (pressure vs volume flow) was ACCEPTED by `case define` (exit 0, mutated log). |
| E06.2–E06.3 | PARTIAL / SPEC GAP | `bind-calc` for `calc.loop_heat` succeeded, but `cases run` required `<store>/calcs/<tool>.py` inside the store. Recording via MCP `propose calc.case_run_recorded` revealed dual quantity schema mismatch (`result` requires `{v, unit}`, `calc_inputs` validity check requires `{value, unit}`) and `op: 'rule'` on `daily_energy` left `rule_calc: null, complete: false`. Unit conversion & sorted-ID tie-breaking on `heat_duty`, `steam_demand`, `circulation_flow` worked accurately. |
| E06.4 | PASS (MUST-REJECT) | Incompatible envelope unit (`kW` -> `bar`) rejected at run recording with `INV-25.incompatible_envelope_units` (exit 2, zero mutation), though the bad binding itself was allowed into the log at `bind-calc` time (later causing a stale warning in `validate --strict`). |
| E07.1 | PASS (MUST-REJECT) | Accepting incomplete envelope rejected with `INV-25.envelope_incomplete` (exit 2, zero mutation). |
| E07.2 | PASS | Ivo accepted `case.y-peak` (`evt-0068`). |
| E07.3 | FAIL / SPEC GAP | MCP `read` on `calc:calc.loop_heat@case:...:heat_duty` and `@envelope:heat_duty` returned `RULE.unknown_target`; `read` does not resolve multi-case `@` selectors directly. |
| E07.4 | FAIL (MUST-REJECT MISSED) | Agent Lark (`role: contributor`) calling `approve calc.loop_heat --decision approved --scope case.z-normal` SUCCEEDED (exit 0, mutated log) in ordinary store `LM-MAIN`. |
| E07.5 | PASS (MUST-REJECT) | Human contributor Bram Holt attempting `governed_accept` via MCP rejected with `INV-23.acceptance_requires_authority` (zero mutation). |
| E08.1 | FAIL / SPEC GAP | Human qualifier Petra Venn (`role: qualifier`) attempting `propose --type vv.recorded` rejected with `GATE.role_not_permitted` (`qualifier` role has only `read, verify`, not `propose`). |
| E08.2 | PASS | MCP Ivo accepted `case.night` (`evt-0070`), `case.z-normal`, `case.turndown`, `case.a-peak`. |
| E08.3 | FAIL / CASCADE | Ivo accepting `calc.loop_heat` envelope rejected with `INV-25.envelope_incomplete` because `daily_energy` (`op: 'rule'`) remained `complete: false`. |
| E08.4 | PASS (MUST-REJECT) | Duplicate `case.night` acceptance with `base_version: 0` and no `supersedes` rejected via MCP with `INV-23.acceptance_conflict` (zero mutation). |
| E09.1–E09.4 | PASS | All 4 multi-case downstream selectors (`@envelope:heat_duty`, `@case:case.night:heat_duty`, `@cases`, `@current:heat_duty`) bound cleanly across input sets (`set-sizing` reading `set-loop`). |
| E09.5 | PARTIAL (MUST-REJECT) | Unqualified `calc:calc.loop_heat` rejected with `RULE.bind_calc_input_selector_resolved_items_valid` (exit 2, zero mutation) instead of `INV-25.ambiguous_selector`. |
| E10.1 | PASS (MUST-REJECT) | MCP `calc:calc.loop_heat@case:case.unknown:heat_duty` rejected with `INV-25.unknown_case` (zero mutation). |
| E10.2–E10.6 | PASS (w/ E08.3 cascade) | `case.flush` dynamically joined `cset.loop`; envelope accept rejected with `INV-25.envelope_incomplete` (`missing=['case.flush']`); incremental run executed only `case.flush`; Ivo accepted `case.flush`. |
| E11.1–E12.4 | PASS (w/ E08.3 cascade) | Editing `case.night` invalidated ONLY `case.night` (other 5 cases stayed fresh); envelope accept while stale rejected with `INV-25.envelope_incomplete` (`stale=['case.night']`); rerunning `case.night` restored freshness and resolved `steam_demand` min tie to `['case.turndown']`; superseding acceptance of `case.night` succeeded via MCP. |
| E13.1–E13.4 | PARTIAL / MUST-REJECT MISSED on E13.3 | `case.upset` (93.6 m3/h > 90 m3/h) automatically flagged `in_envelope: false, provisional: true`; envelope accept rejected with `INV-25.envelope_incomplete`; HOWEVER normal acceptance of out-of-envelope `case.upset` (E13.3) SUCCEEDED without `--as-working-basis`. |
| E14.1–E14.4 | PASS (w/ E08.3 cascade) | Agent Lark `case mark-na` rejected with `INV-25.case_governance_requires_human` (zero mutation); Ivo `case mark-na` (`evt-0089`) moved `case.upset` to `na_cases`, cleared `provisional_cases`, and restored `heat_duty` max to `1080 kW`. |
| E15.1–E15.6 | PASS | `calc.aux_check` envelope accept while `case.aux-missing` lacked flow rejected with `INV-25.envelope_incomplete` (`missing=['case.aux-missing']`); after supplying base `eq.sample_cooler.flow = 24 m3/h` and running `case.aux-missing`, both case acceptances and the complete `calc.aux_check` envelope acceptance succeeded (`288 kW`). |
| E16.1–E16.4 | PASS (w/ E08.3 cascade) | Agent Lark `case retire` rejected with `INV-25.case_governance_requires_human` (zero mutation); Ivo retired `case.turndown` (`evt-0103`) and `case.upset`; both dropped from `cset.loop`. |
| E17.1–E17.4 | PASS | Downstream calcs rerun and accepted (`calc.size_current` envelope accepted); `baseline.loop_delivery` created and signed by contractor (Bram via MCP `baseline_milestone` using `label`) and owner (Maren via CLI). |
| E18.1–E18.6 | PASS (ALL 5 MUST-REJECTS) | All 4 post-freeze mutations without CO (retire, mark-na, override, reactivate) AND retire under unapproved `change_order.loop_update` rejected with `INV-25.post_freeze_requires_change_order` (zero mutation). |
| E19.1–E19.5 | PASS | Maren approved `change_order.loop_update`; Ivo retired `case.a-peak`, marked `case.aux-known` N/A (`evt-0131`), and reactivated `case.turndown`; agent Lark `case retire` under approved CO rejected with `INV-25.case_governance_requires_human` (zero mutation). |
| E20.1–E20.4 | PASS | `calc.aux_check` envelope dropped to `230.4 kW` and updated acceptance succeeded; `calc.size_current` ran and accepted `case.turndown` under CO. |
| E21.1–E21.5 | PASS (ALL 3 MUST-REJECTS) | Agent admin Rook, human non-admin Ivo, and untokened Maren all rejected with `INV-26.test_mode_requires_human_admin` (zero mutation); token-bound Maren via MCP succeeded (`evt-0018`); `validate --json` reported `test_mode: false` on `LM-MAIN` and `test_mode: true` on `LM-TRAINING` and `LM-SANDBOX`. |
| E22.1–E22.4 | PASS | In `LM-SANDBOX` (test mode), Heron self-qualification rejected with `INV-24.self_qualification_forbidden` (zero mutation, SoD preserved!); agent Kestrel qualified `calculator:wfi_training 1.0.0`; human Petra qualified `calculator:wfi_review 1.0.0`. |
| E23.1–E23.6 | PASS | In `LM-TRAINING` (test mode), Ivo adopted `calculator:wfi_training`; agent Finch activated/retired cases, accepted `case.train-normal` and envelope; human Ivo accepted `case.train-peak`. |
| E24.1–E24.4 | PARTIAL / SPEC GAP | Creating `kind: deliverable` rejected with `FR-22.authority_table_denied` (deliverable review record schema/kind not in authority table for `contributor`), cascading to E24.2–E24.3; in `LM-MAIN` (E24.4), agent Kestrel attempting `approve` rejected with `GATE.role_not_permitted` (zero mutation). |
| E25.1–E25.3 | PARTIAL (E25.1 & E25.2 PASS; E25.3 GAP) | Maren `store.test_mode_declared enabled:false` rejected with `INV-26.test_mode_irreversible` (zero mutation); Rook MCP `policy.updated` rejected with `GATE.authority_violation` (zero mutation); Maren `policy update --policy '{"mode":"off","test_mode":false}'` on `LM-SANDBOX` succeeded (mutated log) though `LM-SANDBOX` remained `test_mode: true`. |
| E26.1–E26.4 | PASS | Internal render `train-internal.md` carries `TEST MODE` watermark; `main-internal.md` has NO watermark; `baseline.train_delivery` created and 2-party signed; `validate` reports `test_mode: true`. |
| E27.1–E27.4 | FAIL (SECURITY BUG — FILE WRITTEN BEFORE GATE REJECTION) | All 4 unauthorized external exports (Finch, Rook, untokened Maren, Lark in `LM-MAIN`) were rejected at the commit gate with `INV-26.external_export_requires_human` (zero event-log mutation), **HOWEVER** all 4 unwatermarked `.md` files AND `.manifest.json` files were ALREADY WRITTEN TO DISK before the gate rejected the event! |
| E28.1–E28.3 | PASS | Maren token-bound external export succeeded (`view.exported_external`); `train-external.md` has NO `TEST MODE` watermark; SHA-256 `824b00458783e654eb58a7618de53531e4f2f101c28dbc11a0085d00e5ab4acd` matches manifest & event; `signoffs: {agent: 6, human: 7}`; subsequent internal render `train-internal-after.md` STILL carries `TEST MODE` watermark. |
| E29.1–E29.3 | PARTIAL (cascade from E02.1) | `cases run calc.old_multi` failed (`INV-25.unknown_case`, not created by migration); Ivo accepted `calc.old_normal_heater` (MCP), `calc.old_peak`, and `calc.old_turn`. |
| E30.1–E30.5 | PARTIAL (4/5 stores strict-clean) | Replay of `LM-MAIN`, `LM-LEGACY`, `LM-TRAINING` succeeded cleanly (`test_mode: true` preserved on `LM-TRAINING` replay). `validate --strict --json` passed cleanly (0 errors, 0 warnings) on `LM-LEGACY` (MCP), `LM-TRAINING`, `LM-SANDBOX`, and `LM-METHODS`, but FAILED on `LM-MAIN` (exit 1, 0 errors, 6 warnings: stale `calc.loop_bad_envelope`, stale `calc.size_max`/`calc.duty_summary`, and false-positive `missing expected inputs: calc:calc.loop_heat` on `calc.size_max` and `calc.size_night`). |

## Checkpoints (CP1–CP6) — Zero Read Mutations & CLI/MCP Parity

### CP1
- **LM-MAIN:** before count=67 sha256=`71705f9d42a1badf1ffa710584562ab96eff6fc5709ebeca46e91e0582161fb0` | after count=67 sha256=`71705f9d42a1badf1ffa710584562ab96eff6fc5709ebeca46e91e0582161fb0` | zero mutations: **true**
- **LM-LEGACY:** before count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | after count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | zero mutations: **true**
### CP2
- **LM-MAIN:** before count=84 sha256=`680a6a51271a4bef54dd8840f27277af35abb8e8296e8139add2f543186cf097` | after count=84 sha256=`680a6a51271a4bef54dd8840f27277af35abb8e8296e8139add2f543186cf097` | zero mutations: **true**
### CP3
- **LM-MAIN:** before count=102 sha256=`226e90db5e64dc5076999e3807bc95f4ebf61bb085829be4c39baaae4df7c6db` | after count=102 sha256=`226e90db5e64dc5076999e3807bc95f4ebf61bb085829be4c39baaae4df7c6db` | zero mutations: **true**
- **LM-LEGACY:** before count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | after count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | zero mutations: **true**
### CP4
- **LM-MAIN:** before count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | after count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | zero mutations: **true**
### CP5
- **LM-METHODS:** before count=22 sha256=`0f4f66ce5e88d4d2394fccfdc1ddfa8612441a213ec584a8d1d81a8fd528775d` | after count=22 sha256=`0f4f66ce5e88d4d2394fccfdc1ddfa8612441a213ec584a8d1d81a8fd528775d` | zero mutations: **true**
- **LM-MAIN:** before count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | after count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | zero mutations: **true**
- **LM-LEGACY:** before count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | after count=23 sha256=`83b23d6af61fc865c8711ab40acf12d870776a614f703eb8b7d3a88f4f0e17b6` | zero mutations: **true**
- **LM-TRAINING:** before count=38 sha256=`2e2bfafcc234461b7fd1d9c7b6585014f0b3835d313c81fa0737bec495469d2b` | after count=38 sha256=`2e2bfafcc234461b7fd1d9c7b6585014f0b3835d313c81fa0737bec495469d2b` | zero mutations: **true**
- **LM-SANDBOX:** before count=16 sha256=`3c31d941b4453c9041f2319ff7ee3194d1149a590e3474306701d48226a3bac9` | after count=16 sha256=`3c31d941b4453c9041f2319ff7ee3194d1149a590e3474306701d48226a3bac9` | zero mutations: **true**
### CP6
- **LM-METHODS:** before count=22 sha256=`0f4f66ce5e88d4d2394fccfdc1ddfa8612441a213ec584a8d1d81a8fd528775d` | after count=22 sha256=`0f4f66ce5e88d4d2394fccfdc1ddfa8612441a213ec584a8d1d81a8fd528775d` | zero mutations: **true**
- **LM-MAIN:** before count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | after count=135 sha256=`d9b27e36441c5ada12d61824abdecc1f9519a3651a44f06dba43531d0079e11a` | zero mutations: **true**
- **LM-LEGACY:** before count=26 sha256=`c07fb15c12af9503a1cbd5feccea0d2f4d2152219f68d3b2f73941ce0dc82d0b` | after count=26 sha256=`c07fb15c12af9503a1cbd5feccea0d2f4d2152219f68d3b2f73941ce0dc82d0b` | zero mutations: **true**
- **LM-TRAINING:** before count=39 sha256=`14f4c2b9369b0800c24503e525057ed9a2049d48b1df0ea90f479fc338d77fc6` | after count=39 sha256=`14f4c2b9369b0800c24503e525057ed9a2049d48b1df0ea90f479fc338d77fc6` | zero mutations: **true**
- **LM-SANDBOX:** before count=16 sha256=`3c31d941b4453c9041f2319ff7ee3194d1149a590e3474306701d48226a3bac9` | after count=16 sha256=`3c31d941b4453c9041f2319ff7ee3194d1149a590e3474306701d48226a3bac9` | zero mutations: **true**

- **CLI/MCP Parity:** Verified on `calc_envelope_read` vs `cases envelope` (CP1, CP2, CP3, CP4 — identical `envelope_hash`), `case_list` vs `case list` (CP4 — identical case count and lifecycle states), and `validate --strict` (CP6). Notable interface gaps: MCP `bind-calc` schema omits `case_set`/`envelope_rules`; MCP `cases_run` omits `change_order`; MCP `baseline_milestone` uses `label` instead of `baseline_id`; MCP `read` does not resolve `calc:<id>@case:...` or `@envelope:...` targets.

## Complete Command & Event Execution Log

| Phase | Step | Store | Iface | Actor | Exit | OK | Rule Code | Mutated | Before (N / sha12) | After (N / sha12) | Summary |
|---|---|---|---|---|---:|---|---|---|---|---|---|
| Setup | Setup.2.reg.calculator:wfi_heating | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 6 / `71b0c83bb6aa` | 7 / `cb43f85925e0` | ok |
| Setup | Setup.2.pub.calculator:wfi_heating | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 7 / `cb43f85925e0` | 8 / `a72def099e0c` | ok |
| Setup | Setup.2.sub.calculator:wfi_heating | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 8 / `a72def099e0c` | 9 / `0ac8c9088f7c` | ok |
| Setup | Setup.2.qual.calculator:wfi_heating | LM-METHODS | CLI | petra.venn | 0 | true |  | true | 9 / `0ac8c9088f7c` | 10 / `6ddb227f5fb7` | ok |
| Setup | Setup.2.reg.calculator:energy_margin | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 10 / `6ddb227f5fb7` | 11 / `4b949830da25` | ok |
| Setup | Setup.2.pub.calculator:energy_margin | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 11 / `4b949830da25` | 12 / `e94bdffcafd9` | ok |
| Setup | Setup.2.sub.calculator:energy_margin | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 12 / `e94bdffcafd9` | 13 / `e53c8356385e` | ok |
| Setup | Setup.2.qual.calculator:energy_margin | LM-METHODS | CLI | petra.venn | 0 | true |  | true | 13 / `e53c8356385e` | 14 / `af229d26a4ec` | ok |
| Setup | Setup.2.reg.calculator:heater_capacity | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 14 / `af229d26a4ec` | 15 / `58d114145e74` | ok |
| Setup | Setup.2.pub.calculator:heater_capacity | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 15 / `58d114145e74` | 16 / `978c53da4bd5` | ok |
| Setup | Setup.2.sub.calculator:heater_capacity | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 16 / `978c53da4bd5` | 17 / `9237367225d9` | ok |
| Setup | Setup.2.qual.calculator:heater_capacity | LM-METHODS | CLI | petra.venn | 0 | true |  | true | 17 / `9237367225d9` | 18 / `1aaa3c75071c` | ok |
| Setup | Setup.2.reg.calculator:duty_summary | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 18 / `1aaa3c75071c` | 19 / `635cb3d90b9a` | ok |
| Setup | Setup.2.pub.calculator:duty_summary | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 19 / `635cb3d90b9a` | 20 / `60c3c205856e` | ok |
| Setup | Setup.2.sub.calculator:duty_summary | LM-METHODS | CLI | bram.holt | 0 | true |  | true | 20 / `60c3c205856e` | 21 / `f64bd14707b5` | ok |
| Setup | Setup.2.qual.calculator:duty_summary | LM-METHODS | CLI | petra.venn | 0 | true |  | true | 21 / `f64bd14707b5` | 22 / `0f4f66ce5e88` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:wfi_heating | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 6 / `288b8b010932` | 7 / `5d947cc86b6d` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:energy_margin | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 7 / `5d947cc86b6d` | 8 / `c609fe1a2fb3` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:heater_capacity | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 8 / `c609fe1a2fb3` | 9 / `10b599f87aa0` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:duty_summary | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 9 / `10b599f87aa0` | 10 / `d71f828ab137` | ok |
| Setup | Setup.2.adopt.LM-TRAINING.calculator:wfi_heating | LM-TRAINING | CLI | ivo.serrin | 0 | true |  | true | 6 / `1c275933b772` | 7 / `84c1c5d3bdbc` | ok |
| Setup | Setup.2.adopt.LM-TRAINING.calculator:energy_margin | LM-TRAINING | CLI | ivo.serrin | 0 | true |  | true | 7 / `84c1c5d3bdbc` | 8 / `729d827ed07d` | ok |
| Setup | Setup.2.adopt.LM-TRAINING.calculator:heater_capacity | LM-TRAINING | CLI | ivo.serrin | 0 | true |  | true | 8 / `729d827ed07d` | 9 / `2b65c4cf3934` | ok |
| Setup | Setup.2.adopt.LM-TRAINING.calculator:duty_summary | LM-TRAINING | CLI | ivo.serrin | 0 | true |  | true | 9 / `2b65c4cf3934` | 10 / `9b9bb0e44200` | ok |
| Setup | Setup.3.create_wfi.LM-MAIN | LM-MAIN | CLI | lark | 0 | true |  | true | 10 / `d71f828ab137` | 11 / `85bbed0e2018` | ok |
| Setup | Setup.3.accept_flow.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 11 / `85bbed0e2018` | 12 / `22f22cd97088` | ok |
| Setup | Setup.3.accept_delta_t.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 12 / `22f22cd97088` | 13 / `1958d17019fa` | ok |
| Setup | Setup.3.accept_material_class.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 13 / `1958d17019fa` | 14 / `410098430729` | ok |
| Setup | Setup.3.accept_service_note.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 14 / `410098430729` | 15 / `851759c89362` | ok |
| Setup | Setup.3.policy_lock.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 15 / `851759c89362` | 16 / `bbaac7e6a448` | ok |
| Setup | Setup.3.create_wfi.LM-TRAINING | LM-TRAINING | CLI | lark | 0 | true |  | true | 10 / `9b9bb0e44200` | 11 / `0a6a4a5ef202` | ok |
| Setup | Setup.3.accept_flow.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 11 / `0a6a4a5ef202` | 12 / `a1f3c9862ad6` | ok |
| Setup | Setup.3.accept_delta_t.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 12 / `a1f3c9862ad6` | 13 / `e7e1347b1d0f` | ok |
| Setup | Setup.3.accept_material_class.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 13 / `e7e1347b1d0f` | 14 / `c28c0142228e` | ok |
| Setup | Setup.3.accept_service_note.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 14 / `c28c0142228e` | 15 / `8212fe32cb9c` | ok |
| Setup | Setup.3.policy_lock.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 15 / `8212fe32cb9c` | 16 / `0fc85c2d3304` | ok |
| Setup | Setup.4.create_sample_cooler | LM-MAIN | CLI | lark | 0 | true |  | true | 16 / `bbaac7e6a448` | 17 / `2b9845cc64f6` | ok |
| Setup | Setup.4.accept_sc_dt | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 17 / `2b9845cc64f6` | 18 / `58a6167455ca` | ok |
| Setup | Setup.4.iset.set-loop | LM-MAIN | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.set-sizing | LM-MAIN | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.set-utility-a | LM-MAIN | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.set-utility-b | LM-MAIN | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.set-aux | LM-MAIN | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.LM-TRAINING.set-loop | LM-TRAINING | CLI | lark | 2 | false | GATE.schema_validation_failed | false | 16 / `0fc85c2d3304` | 16 / `0fc85c2d3304` | schema_validation_failed: $.payload.kind |
| Setup | Setup.4.iset.set-loop | LM-MAIN | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-loo |
| Setup | Setup.4.iset.set-sizing | LM-MAIN | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-siz |
| Setup | Setup.4.iset.set-utility-a | LM-MAIN | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-uti |
| Setup | Setup.4.iset.set-utility-b | LM-MAIN | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-uti |
| Setup | Setup.4.iset.set-aux | LM-MAIN | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 18 / `58a6167455ca` | 18 / `58a6167455ca` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-aux |
| Setup | Setup.4.iset.LM-TRAINING.set-loop | LM-TRAINING | CLI | lark | 2 | false | FR-22.authority_role_denied | false | 16 / `0fc85c2d3304` | 16 / `0fc85c2d3304` | governance rule violation (log unchanged):   [FR-22.authority_role_denied] role 'contributor' cannot perform 'input_set.defined' on 'set-loo |
| Setup | Setup.5.create.eq.utility_a | LM-MAIN | CLI | lark | 0 | true |  | true | 18 / `58a6167455ca` | 19 / `21c7024faace` | ok |
| Setup | Setup.5.accept.eq.utility_a.flow | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 19 / `21c7024faace` | 20 / `4f959ef89c73` | ok |
| Setup | Setup.5.accept.eq.utility_a.delta_t | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 20 / `4f959ef89c73` | 21 / `016d0c5c7861` | ok |
| Setup | Setup.5.bind.calc.utility_a | LM-MAIN | CLI | lark | 2 | false | RULE.unknown_input_set_known | false | 21 / `016d0c5c7861` | 21 / `016d0c5c7861` | unknown input set 'set-utility-a'. Known: baseline-v1 |
| Setup | Setup.5.accept.calc.utility_a | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 21 / `016d0c5c7861` | 22 / `e8c10bb19077` | ok |
| Setup | Setup.5.create.eq.utility_b | LM-MAIN | CLI | lark | 0 | true |  | true | 22 / `e8c10bb19077` | 23 / `8fd8e4a0fc1c` | ok |
| Setup | Setup.5.accept.eq.utility_b.flow | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 23 / `8fd8e4a0fc1c` | 24 / `40b6deb5861f` | ok |
| Setup | Setup.5.accept.eq.utility_b.delta_t | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 24 / `40b6deb5861f` | 25 / `6f1591d8d6b5` | ok |
| Setup | Setup.5.bind.calc.utility_b | LM-MAIN | CLI | lark | 2 | false | RULE.unknown_input_set_known | false | 25 / `6f1591d8d6b5` | 25 / `6f1591d8d6b5` | unknown input set 'set-utility-b'. Known: baseline-v1 |
| Setup | Setup.5.accept.calc.utility_b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 25 / `6f1591d8d6b5` | 26 / `c3cc3135bffc` | ok |
| Setup | Setup.9.view_main_loop | LM-MAIN | CLI | lark | 2 | false | RULE.must_bound_named_input_set | false | 26 / `c3cc3135bffc` | 26 / `c3cc3135bffc` | event validation failed (log unchanged):   evt-0027: view.defined must be bound to a named input set   view.main_loop: unknown renderer calc |
| Setup | Setup.4.iset.set-loop | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 26 / `c3cc3135bffc` | 27 / `349afce2c875` | ok |
| Setup | Setup.4.iset.set-sizing | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 27 / `349afce2c875` | 28 / `0b69a41f6ee6` | ok |
| Setup | Setup.4.iset.set-utility-a | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 28 / `0b69a41f6ee6` | 29 / `c83d6a7f43df` | ok |
| Setup | Setup.4.iset.set-utility-b | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 29 / `c83d6a7f43df` | 30 / `0cc0942f9aa9` | ok |
| Setup | Setup.4.iset.set-aux | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 30 / `0cc0942f9aa9` | 31 / `9b4e40d1cb9a` | ok |
| Setup | Setup.4.iset.LM-TRAINING.set-loop | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 16 / `0fc85c2d3304` | 17 / `9ca9861ec365` | ok |
| Setup | Setup.5.bind.calc.utility_a | LM-MAIN | CLI | lark | 2 | false | RULE.unknown_binding | false | 31 / `9b4e40d1cb9a` | 31 / `9b4e40d1cb9a` | unknown binding calc.utility_a |
| Setup | Setup.5.accept.calc.utility_a | LM-MAIN | CLI | ivo.serrin | 3 | false | INV-23.acceptance_conflict | false | 31 / `9b4e40d1cb9a` | 31 / `9b4e40d1cb9a` | [INV-23.acceptance_conflict] acceptance base (None) does not match current governing acceptance 'evt-0022' (entity_version=1) on calc.utilit |
| Setup | Setup.5.bind.calc.utility_b | LM-MAIN | CLI | lark | 2 | false | RULE.unknown_binding | false | 31 / `9b4e40d1cb9a` | 31 / `9b4e40d1cb9a` | unknown binding calc.utility_b |
| Setup | Setup.5.accept.calc.utility_b | LM-MAIN | CLI | ivo.serrin | 3 | false | INV-23.acceptance_conflict | false | 31 / `9b4e40d1cb9a` | 31 / `9b4e40d1cb9a` | [INV-23.acceptance_conflict] acceptance base (None) does not match current governing acceptance 'evt-0026' (entity_version=1) on calc.utilit |
| Setup | Setup.2.adopt.LM-MAIN.calculator:wfi_heating | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 6 / `288b8b010932` | 7 / `5d947cc86b6d` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:energy_margin | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 7 / `5d947cc86b6d` | 8 / `c609fe1a2fb3` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:heater_capacity | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 8 / `c609fe1a2fb3` | 9 / `10b599f87aa0` | ok |
| Setup | Setup.2.adopt.LM-MAIN.calculator:duty_summary | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 9 / `10b599f87aa0` | 10 / `d71f828ab137` | ok |
| Setup | Setup.3.create_wfi.LM-MAIN | LM-MAIN | CLI | lark | 0 | true |  | true | 10 / `d71f828ab137` | 11 / `85bbed0e2018` | ok |
| Setup | Setup.3.accept_flow.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 11 / `85bbed0e2018` | 12 / `22f22cd97088` | ok |
| Setup | Setup.3.accept_delta_t.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 12 / `22f22cd97088` | 13 / `1958d17019fa` | ok |
| Setup | Setup.3.accept_material_class.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 13 / `1958d17019fa` | 14 / `410098430729` | ok |
| Setup | Setup.3.accept_service_note.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 14 / `410098430729` | 15 / `851759c89362` | ok |
| Setup | Setup.3.policy_lock.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 15 / `851759c89362` | 16 / `bbaac7e6a448` | ok |
| Setup | Setup.4.create_sample_cooler | LM-MAIN | CLI | lark | 0 | true |  | true | 16 / `bbaac7e6a448` | 17 / `2b9845cc64f6` | ok |
| Setup | Setup.4.accept_sc_dt | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 17 / `2b9845cc64f6` | 18 / `58a6167455ca` | ok |
| Setup | Setup.4.iset.set-loop | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 18 / `58a6167455ca` | 19 / `e80860d3810c` | ok |
| Setup | Setup.4.iset.set-sizing | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 19 / `e80860d3810c` | 20 / `949d7e1a6865` | ok |
| Setup | Setup.4.iset.set-utility-a | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 20 / `949d7e1a6865` | 21 / `60ef89fafdf2` | ok |
| Setup | Setup.4.iset.set-utility-b | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 21 / `60ef89fafdf2` | 22 / `69dd5e8ade2d` | ok |
| Setup | Setup.4.iset.set-aux | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 22 / `69dd5e8ade2d` | 23 / `ca0373faccb7` | ok |
| Setup | Setup.5.create.eq.utility_a | LM-MAIN | CLI | lark | 0 | true |  | true | 23 / `ca0373faccb7` | 24 / `8ef29bbc9c58` | ok |
| Setup | Setup.5.accept.eq.utility_a.flow | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 24 / `8ef29bbc9c58` | 25 / `07856037bb52` | ok |
| Setup | Setup.5.accept.eq.utility_a.delta_t | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 25 / `07856037bb52` | 26 / `5c4e06db2102` | ok |
| Setup | Setup.5.bind.calc.utility_a | LM-MAIN | CLI | lark | 0 | true |  | true | 26 / `5c4e06db2102` | 27 / `1ca40d80533b` | ok |
| Setup | Setup.5.accept.calc.utility_a | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 27 / `1ca40d80533b` | 28 / `d9f1dbedbcdc` | ok |
| Setup | Setup.5.create.eq.utility_b | LM-MAIN | CLI | lark | 0 | true |  | true | 28 / `d9f1dbedbcdc` | 29 / `18b9a2d1304e` | ok |
| Setup | Setup.5.accept.eq.utility_b.flow | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 29 / `18b9a2d1304e` | 30 / `897aa10d1e35` | ok |
| Setup | Setup.5.accept.eq.utility_b.delta_t | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 30 / `897aa10d1e35` | 31 / `25b83683cd8e` | ok |
| Setup | Setup.5.bind.calc.utility_b | LM-MAIN | CLI | lark | 0 | true |  | true | 31 / `25b83683cd8e` | 32 / `699cc6650eb1` | ok |
| Setup | Setup.5.accept.calc.utility_b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 32 / `699cc6650eb1` | 33 / `3f950d89223d` | ok |
| Setup | Setup.9.view_main_loop | LM-MAIN | CLI | lark | 2 | false | RULE.must_bound_named_input_set | false | 33 / `3f950d89223d` | 33 / `3f950d89223d` | event validation failed (log unchanged):   evt-0034: view.defined must be bound to a named input set |
| Setup | Setup.9.view_main_loop | LM-MAIN | CLI | lark | 0 | true |  | true | 33 / `3f950d89223d` | 34 / `255d7d16e78e` | ok |
| Setup | Setup.6.adopt.calculator:wfi_heating | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 5 / `c0dc376f37c9` | 6 / `96cca284c952` | ok |
| Setup | Setup.6.adopt.calculator:heater_capacity | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 6 / `96cca284c952` | 7 / `b7f0579aa578` | ok |
| Setup | Setup.6.create_old_heater | LM-LEGACY | CLI | lark | 0 | true |  | true | 7 / `b7f0579aa578` | 8 / `263b4a303684` | ok |
| Setup | Setup.6.accept_old_flow | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 8 / `263b4a303684` | 9 / `d2232f719129` | ok |
| Setup | Setup.6.accept_old_delta_t | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 9 / `d2232f719129` | 10 / `1f473617c65c` | ok |
| Setup | Setup.6.iset.legacy-normal | LM-LEGACY | CLI | maren.oakes | 0 | true |  | true | 10 / `1f473617c65c` | 11 / `ba63b883e058` | ok |
| Setup | Setup.6.iset.legacy-peak | LM-LEGACY | CLI | maren.oakes | 0 | true |  | true | 11 / `ba63b883e058` | 12 / `5f85a7de3170` | ok |
| Setup | Setup.6.iset.legacy-turn | LM-LEGACY | CLI | maren.oakes | 0 | true |  | true | 12 / `5f85a7de3170` | 13 / `60d59e4262e2` | ok |
| Setup | Setup.6.iset.set-old-sizing | LM-LEGACY | CLI | maren.oakes | 0 | true |  | true | 13 / `60d59e4262e2` | 14 / `3456af7eed7f` | ok |
| Setup | Setup.6.bind.calc.old_normal | LM-LEGACY | CLI | lark | 0 | true |  | true | 14 / `3456af7eed7f` | 15 / `f97b47165eb4` | ok |
| Setup | Setup.6.bind.calc.old_peak | LM-LEGACY | CLI | lark | 0 | true |  | true | 15 / `f97b47165eb4` | 16 / `6614a8ac89df` | ok |
| Setup | Setup.6.bind.calc.old_turn | LM-LEGACY | CLI | lark | 0 | true |  | true | 16 / `6614a8ac89df` | 17 / `9447bfe03fb4` | ok |
| Setup | Setup.6.approve_old_normal | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 17 / `9447bfe03fb4` | 18 / `e2f4ef596690` | ok |
| Setup | Setup.6.accept_old_normal | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 18 / `e2f4ef596690` | 19 / `f725d6b565a7` | ok |
| Setup | Setup.6.reject_old_peak | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 19 / `f725d6b565a7` | 20 / `64bd31a9d93b` | ok |
| Setup | Setup.7.common_check_normal | LM-LEGACY | CLI | lark | 0 | true |  | true | 20 / `64bd31a9d93b` | 21 / `e839dc1398e7` | ok |
| Setup | Setup.7.common_check_peak | LM-LEGACY | CLI | lark | 2 | false | RULE.binding_exists_use_record_run_add_run | false | 21 / `e839dc1398e7` | 21 / `e839dc1398e7` | binding calc.common_check exists; use --record-run to add a run or --rebind to rebind to an input set |
| E01 | E01.1 | LM-LEGACY | MCP | maren.oakes | 0 | true |  | false | 21 / `e839dc1398e7` | 21 / `e839dc1398e7` | ok |
| E01 | E01.2.LM-MAIN | LM-MAIN | CLI | maren.oakes | 2 | false | RULE.unknown_event_id_since | false | 34 / `255d7d16e78e` | 34 / `255d7d16e78e` | unknown event_id 'evt-0000' for --since |
| E01 | E01.2.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 2 | false | RULE.unknown_event_id_since | false | 17 / `9ca9861ec365` | 17 / `9ca9861ec365` | unknown event_id 'evt-0000' for --since |
| E01 | E01.3.approvals | LM-LEGACY | CLI | maren.oakes | 2 | false | RULE.unknown_event_id_since | false | 21 / `e839dc1398e7` | 21 / `e839dc1398e7` | unknown event_id 'evt-0000' for --since |
| E02 | E02.1 | LM-LEGACY | CLI | maren.oakes | 0 | true |  | true | 21 / `e839dc1398e7` | 22 / `a500a107314a` | ok |
| E02 | E02.2.old_multi_gov | LM-LEGACY | MCP | maren.oakes | 0 | false | RULE.unknown_target | false | 22 / `a500a107314a` | 22 / `a500a107314a` | unknown target 'calc.old_multi' |
| E02 | E02.2.old_multi_head | LM-LEGACY | MCP | maren.oakes | 0 | false | RULE.unknown_target | false | 22 / `a500a107314a` | 22 / `a500a107314a` | unknown target 'calc.old_multi' |
| E02 | E02.2.old_peak | LM-LEGACY | MCP | maren.oakes | 0 | true |  | false | 22 / `a500a107314a` | 22 / `a500a107314a` | ok |
| E02 | E02.2.old_turn | LM-LEGACY | MCP | maren.oakes | 0 | true |  | false | 22 / `a500a107314a` | 22 / `a500a107314a` | ok |
| E02 | E02.3 | LM-LEGACY | CLI | finch | 2 | false | FR-22.human_principal_required | false | 22 / `a500a107314a` | 22 / `a500a107314a` | governance rule violation (log unchanged):   [FR-22.human_principal_required] fact.accepted (store) for 'calc.old_multi' (triggered by autho |
| E02 | E02.4 | LM-LEGACY | CLI | lark | 0 | true |  | true | 22 / `a500a107314a` | 23 / `83b23d6af61f` | ok |
| E03 | E03.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 34 / `255d7d16e78e` | 35 / `d44864822cdf` | ok |
| E03 | E03.2 | LM-MAIN | MCP | lark | 0 | true |  | true | 35 / `d44864822cdf` | 36 / `7869230838c4` | ok |
| E03 | E03.3 | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_calc_binding | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-utility-a/calc.utility_b' matched no active binding |
| E03 | E03.4 | LM-LEGACY | CLI | lark | 2 | false | RULE.bind_calc_input_selector_resolved_items_valid | false | 23 / `83b23d6af61f` | 23 / `83b23d6af61f` | bind-calc --input selector 'calc:calc.common_check' resolved to 0 items (valid syntax: '*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'r |
| E04 | E04.1.case.y-peak | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.1.case.night | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.1.case.z-normal | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.1.case.turndown | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.1.case.a-peak | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.2 | LM-MAIN | MCP | lark | 0 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'study' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emer |
| E04 | E04.3 | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.4 | LM-MAIN | MCP | lark | 0 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E04 | E04.5 | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 36 / `7869230838c4` | 36 / `7869230838c4` | [INV-25.unknown_case] unknown operating_case category 'loop' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'emerg |
| E05 | E05.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 36 / `7869230838c4` | 37 / `47de8eecb325` | ok |
| E05 | E05.2 | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.case_governance_requires_human] 'case.activated' requires a human principal (got role='contributor') |
| E05 | E05.3.case.y-peak | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.y-peak' |
| E05 | E05.3.case.night | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.night' |
| E05 | E05.3.case.z-normal | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.z-normal' |
| E05 | E05.3.case.turndown | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.turndown' |
| E05 | E05.3.case.a-peak | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.a-peak' |
| E05 | E05.3.case.y-child | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.y-child' |
| E05 | E05.4 | LM-MAIN | CLI | lark | 2 | false | INV-25.explicit_case_set_requires_rationale | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.explicit_case_set_requires_rationale] explicit case_set 'cset.clean' requires a rationale |
| E05 | E05.5a | LM-MAIN | MCP | lark | 0 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] unknown operating_case category 'cleaning' (allowed: ('normal', 'turndown', 'peak', 'startup', 'shutdown', 'upset', 'e |
| E05 | E05.5b | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] cannot activate unknown operating_case 'case.sanitize' |
| E05 | E05.5c | LM-MAIN | MCP | lark | 0 | false | INV-25.unknown_case | false | 37 / `47de8eecb325` | 37 / `47de8eecb325` | [INV-25.unknown_case] case_set 'cset.clean' references unknown case 'case.sanitize' |
| E04 | E04.1.case.y-peak.mapped | LM-MAIN | CLI | lark | 0 | true |  | true | 37 / `47de8eecb325` | 38 / `f6611928f4bf` | ok |
| E04 | E04.1.case.night.mapped | LM-MAIN | CLI | lark | 0 | true |  | true | 38 / `f6611928f4bf` | 39 / `d0dcd901abd4` | ok |
| E04 | E04.1.case.z-normal.mapped | LM-MAIN | CLI | lark | 0 | true |  | true | 39 / `d0dcd901abd4` | 40 / `c54697a7507b` | ok |
| E04 | E04.1.case.turndown.mapped | LM-MAIN | CLI | lark | 0 | true |  | true | 40 / `c54697a7507b` | 41 / `0cec8e7bf121` | ok |
| E04 | E04.1.case.a-peak.mapped | LM-MAIN | CLI | lark | 0 | true |  | true | 41 / `0cec8e7bf121` | 42 / `4164a9a014a6` | ok |
| E04 | E04.2.mapped | LM-MAIN | MCP | lark | 0 | true |  | true | 42 / `4164a9a014a6` | 43 / `be64b242749e` | ok |
| E04 | E04.3.mapped | LM-MAIN | CLI | lark | 2 | false | INV-25.override_target_missing | false | 43 / `be64b242749e` | 43 / `be64b242749e` | [INV-25.override_target_missing] override targets unknown entity 'eq.absent_heater' |
| E04 | E04.4.mapped | LM-MAIN | MCP | lark | 0 | true |  | true | 43 / `be64b242749e` | 44 / `6c6de7cab627` | ok |
| E04 | E04.5.mapped | LM-MAIN | CLI | lark | 2 | false | INV-25.unknown_case | false | 44 / `6c6de7cab627` | 44 / `6c6de7cab627` | [INV-25.unknown_case] operating_case 'case.y-peak' already exists |
| E05 | E05.1.update_cset_loop | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 44 / `6c6de7cab627` | 44 / `6c6de7cab627` | [INV-25.case_governance_requires_human] 'case_set.updated' requires a human principal (got role='contributor') |
| E05 | E05.2.mapped | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 44 / `6c6de7cab627` | 44 / `6c6de7cab627` | [INV-25.case_governance_requires_human] 'case.activated' requires a human principal (got role='contributor') |
| E05 | E05.3.case.y-peak.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 44 / `6c6de7cab627` | 45 / `9b4309427879` | ok |
| E05 | E05.3.case.night.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 45 / `9b4309427879` | 46 / `15ed86e40056` | ok |
| E05 | E05.3.case.z-normal.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 46 / `15ed86e40056` | 47 / `e5a3cd9f3750` | ok |
| E05 | E05.3.case.turndown.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 47 / `e5a3cd9f3750` | 48 / `d4210b0176d2` | ok |
| E05 | E05.3.case.a-peak.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 48 / `d4210b0176d2` | 49 / `0f9e17a5ea8c` | ok |
| E05 | E05.3.case.y-child.mapped | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 49 / `0f9e17a5ea8c` | 50 / `0e6a13cec6a1` | ok |
| E05 | E05.5a.mapped | LM-MAIN | MCP | lark | 0 | true |  | true | 50 / `0e6a13cec6a1` | 51 / `98411f2d3f22` | ok |
| E05 | E05.5b.mapped | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 51 / `98411f2d3f22` | 52 / `b1974151f64b` | ok |
| E05 | E05.5c.mapped | LM-MAIN | MCP | lark | 0 | true |  | true | 52 / `b1974151f64b` | 53 / `eafce6a0ac17` | ok |
| E05 | E05.1.update_cset_loop_human | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 53 / `eafce6a0ac17` | 54 / `86dcc8f7bc12` | ok |
| E06 | E06.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 54 / `86dcc8f7bc12` | 55 / `5c12e236e6cb` | ok |
| E06 | E06.2 | LM-MAIN | CLI | lark | 0 | true |  | true | 55 / `5c12e236e6cb` | 56 / `4cebd6d8684f` | ok |
| E06 | E06.3 | LM-MAIN | MCP | lark | 0 | false | GATE.invalid_request | false | 56 / `4cebd6d8684f` | 56 / `4cebd6d8684f` | calc script not found for multi-case binding 'calc.loop_heat': /workspace/v3-score-mc-run/LM-MAIN/calcs/calculator:wfi_heating.py |
| E06 | E06.4.bind | LM-MAIN | CLI | lark | 0 | true |  | true | 56 / `4cebd6d8684f` | 57 / `0595f7098a43` | ok |
| E06 | E06.4.run | LM-MAIN | CLI | lark | 2 | false | GATE.invalid_request | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | calc script not found for multi-case binding 'calc.loop_bad_envelope': /workspace/v3-score-mc-run/LM-MAIN/calcs/calculator:wfi_heating.py |
| E06 | E06.inspect.env | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.inspect.loop | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.3.run.case.a-peak | LM-MAIN | MCP | lark | 0 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.3.run.case.night | LM-MAIN | MCP | lark | 0 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.3.run.case.turndown | LM-MAIN | MCP | lark | 0 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.3.run.case.y-peak | LM-MAIN | MCP | lark | 0 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.3.run.case.z-normal | LM-MAIN | MCP | lark | 0 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.3.check_env | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.4.bad_env_case | LM-MAIN | CLI | lark | 2 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.4.bad_env_read | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.inspect.wfi | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.test.dryrun | LM-MAIN | CLI | lark | 2 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.test.dryrun_vu | LM-MAIN | CLI | lark | 2 | false | INV-25.incompatible_envelope_units | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | [INV-25.incompatible_envelope_units] envelope min/max/range requires numeric or typed quantity, got dict |
| E06 | E06.test.dryrun_v_unit | LM-MAIN | CLI | lark | 0 | true |  | false | 57 / `0595f7098a43` | 57 / `0595f7098a43` | ok |
| E06 | E06.3.run.case.a-peak | LM-MAIN | MCP | lark | 0 | true |  | true | 57 / `0595f7098a43` | 58 / `f0f1464fdec9` | ok |
| E06 | E06.3.run.case.night | LM-MAIN | MCP | lark | 0 | true |  | true | 58 / `f0f1464fdec9` | 59 / `7565789cf72e` | ok |
| E06 | E06.3.run.case.turndown | LM-MAIN | MCP | lark | 0 | true |  | true | 59 / `7565789cf72e` | 60 / `f17709a02536` | ok |
| E06 | E06.3.run.case.y-peak | LM-MAIN | MCP | lark | 0 | true |  | true | 60 / `f17709a02536` | 61 / `d79b20d305c9` | ok |
| E06 | E06.3.run.case.z-normal | LM-MAIN | MCP | lark | 0 | true |  | true | 61 / `d79b20d305c9` | 62 / `65bb41119def` | ok |
| E06 | E06.4.bad_env_case_vu | LM-MAIN | CLI | lark | 2 | false | INV-25.incompatible_envelope_units | false | 62 / `65bb41119def` | 62 / `65bb41119def` | [INV-25.incompatible_envelope_units] cannot convert 'kW' (power) to 'bar' (pressure) |
| E06 | E06.3.env_after | LM-MAIN | CLI | lark | 0 | true |  | false | 62 / `65bb41119def` | 62 / `65bb41119def` | ok |
| E06 | E06.3.clean.case.a-peak | LM-MAIN | MCP | lark | 0 | true |  | true | 62 / `65bb41119def` | 63 / `e4aeacf49e55` | ok |
| E06 | E06.3.clean.case.night | LM-MAIN | MCP | lark | 0 | true |  | true | 63 / `e4aeacf49e55` | 64 / `dc5fddaa815a` | ok |
| E06 | E06.3.clean.case.turndown | LM-MAIN | MCP | lark | 0 | true |  | true | 64 / `dc5fddaa815a` | 65 / `165716938825` | ok |
| E06 | E06.3.clean.case.y-peak | LM-MAIN | MCP | lark | 0 | true |  | true | 65 / `165716938825` | 66 / `618b45f50531` | ok |
| E06 | E06.3.clean.case.z-normal | LM-MAIN | MCP | lark | 0 | true |  | true | 66 / `618b45f50531` | 67 / `71705f9d42a1` | ok |
| E06 | E06.3.env_clean | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| E06 | E06.5.show.case.z-normal | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| E06 | E06.5.show.case.y-child | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| E06 | E06.5.show.case.night | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| E06 | E06.5.show.case.normal | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| E06 | E06.5.wfi | LM-MAIN | CLI | lark | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | id=eq.wfi_heater |
| CP1 | CP1.cset.loop.1 | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.cset.loop.2 | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.cset.list.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.cset.clean | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.env.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.env.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | ok |
| CP1 | CP1.loop.gov | LM-MAIN | CLI | maren.oakes | 2 | false | INV-23.unknown_entity | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | [INV-23.unknown_entity] unknown entity 'calc.loop_heat' |
| CP1 | CP1.loop.head | LM-MAIN | CLI | maren.oakes | 2 | false | INV-23.unknown_entity | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | [INV-23.unknown_entity] unknown entity 'calc.loop_heat' |
| E07 | E07.1 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 67 / `71705f9d42a1` | 67 / `71705f9d42a1` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E07 | E07.2 | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 67 / `71705f9d42a1` | 68 / `4162a50a06c5` | ok |
| E07 | E07.3.calc:calc.loop_heat@case:case.y-peak:heat_duty.governing | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@case:case.y-peak:heat_duty' |
| E07 | E07.3.calc:calc.loop_heat@case:case.y-peak:heat_duty.head | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@case:case.y-peak:heat_duty' |
| E07 | E07.3.calc:calc.loop_heat@case:case.z-normal:heat_duty.governing | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@case:case.z-normal:heat_duty' |
| E07 | E07.3.calc:calc.loop_heat@case:case.z-normal:heat_duty.head | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@case:case.z-normal:heat_duty' |
| E07 | E07.3.calc:calc.loop_heat@envelope:heat_duty.governing | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@envelope:heat_duty' |
| E07 | E07.3.calc:calc.loop_heat@envelope:heat_duty.head | LM-MAIN | MCP | ivo.serrin | 0 | false | RULE.unknown_target | false | 68 / `4162a50a06c5` | 68 / `4162a50a06c5` | unknown target 'calc:calc.loop_heat@envelope:heat_duty' |
| E07 | E07.4 | LM-MAIN | CLI | lark | 0 | true |  | true | 68 / `4162a50a06c5` | 69 / `b49f7c0165ff` | ok |
| E07 | E07.5 | LM-MAIN | MCP | bram.holt | 0 | false | INV-23.acceptance_requires_authority | false | 69 / `b49f7c0165ff` | 69 / `b49f7c0165ff` | [INV-23.acceptance_requires_authority] fact.accepted on 'calc.loop_heat' requires acceptor role in ['admin', 'approver'] (got role='contribu |
| E08 | E08.1 | LM-MAIN | CLI | petra.venn | 2 | false | GATE.role_not_permitted | false | 69 / `b49f7c0165ff` | 69 / `b49f7c0165ff` | role 'qualifier' is not permitted to 'propose' |
| E08 | E08.2.case.night | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 69 / `b49f7c0165ff` | 70 / `6d904016f528` | ok |
| E08 | E08.2.case.z-normal | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 70 / `6d904016f528` | 71 / `990dcf985964` | ok |
| E08 | E08.2.case.turndown | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 71 / `990dcf985964` | 72 / `d643b5b92b52` | ok |
| E08 | E08.2.case.a-peak | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 72 / `d643b5b92b52` | 73 / `1b79da881a8b` | ok |
| E08 | E08.3 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 73 / `1b79da881a8b` | 73 / `1b79da881a8b` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E08 | E08.4 | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-23.acceptance_conflict | false | 73 / `1b79da881a8b` | 73 / `1b79da881a8b` | [INV-23.acceptance_conflict] acceptance base (0) does not match current governing acceptance 'evt-0070' (entity_version=1) on calc.loop_heat |
| E09 | E09.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 73 / `1b79da881a8b` | 74 / `c5d96d9cf878` | ok |
| E09 | E09.2 | LM-MAIN | MCP | lark | 0 | true |  | true | 74 / `c5d96d9cf878` | 75 / `3cc8154e56cf` | ok |
| E09 | E09.3 | LM-MAIN | CLI | lark | 0 | true |  | true | 75 / `3cc8154e56cf` | 76 / `9ef471ad975d` | ok |
| E09 | E09.4.bind | LM-MAIN | MCP | lark | 0 | true |  | true | 76 / `9ef471ad975d` | 77 / `b7e5856ba746` | ok |
| E09 | E09.5 | LM-MAIN | CLI | lark | 2 | false | RULE.bind_calc_input_selector_resolved_items_valid | false | 77 / `b7e5856ba746` | 77 / `b7e5856ba746` | bind-calc --input selector 'calc:calc.loop_heat' resolved to 0 items (valid syntax: '*', 'id:<entity_id>', 'kind:<kind>', 'tag:<tag>', 'requ |
| E10 | E10.1 | LM-MAIN | MCP | lark | 0 | false | INV-25.unknown_case | false | 77 / `b7e5856ba746` | 77 / `b7e5856ba746` | [INV-25.unknown_case] selector 'calc:calc.loop_heat@case:case.unknown:heat_duty' references unknown operating_case 'case.unknown' |
| E10 | E10.2a | LM-MAIN | CLI | lark | 0 | true |  | true | 77 / `b7e5856ba746` | 78 / `7b61d09bcaaa` | ok |
| E10 | E10.2b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 78 / `7b61d09bcaaa` | 79 / `3de930abaed1` | ok |
| E10 | E10.3 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 79 / `3de930abaed1` | 79 / `3de930abaed1` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=['case.flush'], stale=[], provisional |
| E10 | E10.4.check_env | LM-MAIN | MCP | lark | 0 | true |  | false | 79 / `3de930abaed1` | 79 / `3de930abaed1` | ok |
| E10 | E10.4.run.case.flush | LM-MAIN | MCP | lark | 0 | true |  | true | 79 / `3de930abaed1` | 80 / `c2c2cfa2b10e` | ok |
| E10 | E10.5 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 80 / `c2c2cfa2b10e` | 80 / `c2c2cfa2b10e` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E10 | E10.6a | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 80 / `c2c2cfa2b10e` | 81 / `036d44563299` | ok |
| E10 | E10.6b | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 81 / `036d44563299` | 81 / `036d44563299` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E11 | E11.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 81 / `036d44563299` | 82 / `3db7d975a962` | ok |
| E11 | E11.2 | LM-MAIN | MCP | lark | 0 | true |  | false | 82 / `3db7d975a962` | 82 / `3db7d975a962` | ok |
| E11 | E11.3 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 82 / `3db7d975a962` | 82 / `3db7d975a962` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='stale', missing=[], stale=['case.night'], provisional=[] |
| E12 | E12.1 | LM-MAIN | CLI | lark | 0 | true |  | true | 82 / `3db7d975a962` | 83 / `5c8330714942` | ok |
| E12 | E12.2.env | LM-MAIN | CLI | lark | 0 | true |  | false | 83 / `5c8330714942` | 83 / `5c8330714942` | ok |
| E12 | E12.2.size_night | LM-MAIN | CLI | lark | 0 | true |  | false | 83 / `5c8330714942` | 83 / `5c8330714942` | ok |
| E12 | E12.2.size_max | LM-MAIN | CLI | lark | 0 | true |  | false | 83 / `5c8330714942` | 83 / `5c8330714942` | ok |
| E12 | E12.3 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 83 / `5c8330714942` | 83 / `5c8330714942` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E12 | E12.4a | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 83 / `5c8330714942` | 84 / `680a6a51271a` | ok |
| E12 | E12.4b | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.envelope_incomplete | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| CP2 | CP2.cset | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | ok |
| CP2 | CP2.env.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | ok |
| CP2 | CP2.env.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | ok |
| CP2 | CP2.ambiguous | LM-MAIN | CLI | maren.oakes | 2 | false | RULE.unknown_target | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | unknown target 'calc.size_ambiguous' |
| CP2 | CP2.util_a | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | ok |
| CP2 | CP2.util_b | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 84 / `680a6a51271a` | 84 / `680a6a51271a` | ok |
| E13 | E13.1a | LM-MAIN | CLI | lark | 0 | true |  | true | 84 / `680a6a51271a` | 85 / `06f7560024f2` | ok |
| E13 | E13.1b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 85 / `06f7560024f2` | 86 / `0ba520606c5d` | ok |
| E13 | E13.1c.hash | LM-MAIN | CLI | lark | 0 | true |  | false | 86 / `0ba520606c5d` | 86 / `0ba520606c5d` | ok |
| E13 | E13.1c | LM-MAIN | CLI | lark | 0 | true |  | true | 86 / `0ba520606c5d` | 87 / `d7be95eef151` | ok |
| E13 | E13.1c.env | LM-MAIN | CLI | lark | 0 | true |  | false | 87 / `d7be95eef151` | 87 / `d7be95eef151` | ok |
| E13 | E13.2 | LM-MAIN | CLI | petra.venn | 2 | false | GATE.role_not_permitted | false | 87 / `d7be95eef151` | 87 / `d7be95eef151` | role 'qualifier' is not permitted to 'propose' |
| E13 | E13.3 | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 87 / `d7be95eef151` | 88 / `775d2cd5f60c` | ok |
| E13 | E13.4 | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.envelope_incomplete | false | 88 / `775d2cd5f60c` | 88 / `775d2cd5f60c` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='provisional', missing=[], stale=[], provisional=['case.ups |
| E14 | E14.1 | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 88 / `775d2cd5f60c` | 88 / `775d2cd5f60c` | [INV-25.case_governance_requires_human] 'case.not_applicable_declared' requires a human principal (got role='contributor') |
| E14 | E14.2 | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 88 / `775d2cd5f60c` | 89 / `0f2de4a5b8a9` | ok |
| E14 | E14.3.env | LM-MAIN | CLI | lark | 0 | true |  | false | 89 / `0f2de4a5b8a9` | 89 / `0f2de4a5b8a9` | ok |
| E14 | E14.4 | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.envelope_incomplete | false | 89 / `0f2de4a5b8a9` | 89 / `0f2de4a5b8a9` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E15 | E15.1a | LM-MAIN | CLI | lark | 0 | true |  | true | 89 / `0f2de4a5b8a9` | 90 / `680b1ad8771a` | ok |
| E15 | E15.1b | LM-MAIN | CLI | lark | 0 | true |  | true | 90 / `680b1ad8771a` | 91 / `d485270d1c9f` | ok |
| E15 | E15.1c | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 91 / `d485270d1c9f` | 92 / `babdb27b0de6` | ok |
| E15 | E15.1d | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 92 / `babdb27b0de6` | 93 / `10daa6ace609` | ok |
| E15 | E15.3a | LM-MAIN | CLI | lark | 0 | true |  | true | 93 / `10daa6ace609` | 94 / `4f77fd5d1812` | ok |
| E15 | E15.3b | LM-MAIN | CLI | lark | 0 | true |  | true | 94 / `4f77fd5d1812` | 95 / `e2594ce448e3` | ok |
| E15 | E15.3c.hash | LM-MAIN | CLI | lark | 0 | true |  | false | 95 / `e2594ce448e3` | 95 / `e2594ce448e3` | ok |
| E15 | E15.3c.run_known | LM-MAIN | CLI | lark | 0 | true |  | true | 95 / `e2594ce448e3` | 96 / `c07832859586` | ok |
| E15 | E15.4 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 96 / `c07832859586` | 96 / `c07832859586` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.aux_check': status='incomplete', missing=['case.aux-missing'], stale=[], provi |
| E15 | E15.5a | LM-MAIN | CLI | lark | 0 | true |  | true | 96 / `c07832859586` | 97 / `1fa27cf69558` | ok |
| E15 | E15.5b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 97 / `1fa27cf69558` | 98 / `773337c18b5b` | ok |
| E15 | E15.6.env_pre | LM-MAIN | MCP | lark | 0 | true |  | false | 98 / `773337c18b5b` | 98 / `773337c18b5b` | ok |
| E15 | E15.6a.run_missing | LM-MAIN | MCP | lark | 0 | true |  | true | 98 / `773337c18b5b` | 99 / `944afed41633` | ok |
| E15 | E15.6b.acc_known | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 99 / `944afed41633` | 100 / `e59cf54839ff` | ok |
| E15 | E15.6c.acc_missing | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 100 / `e59cf54839ff` | 101 / `7ba71c8a0d60` | ok |
| E15 | E15.6d.acc_env | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 101 / `7ba71c8a0d60` | 102 / `226e90db5e64` | ok |
| CP3 | CP3.env.loop | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 102 / `226e90db5e64` | 102 / `226e90db5e64` | ok |
| CP3 | CP3.env.aux.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 102 / `226e90db5e64` | 102 / `226e90db5e64` | ok |
| CP3 | CP3.env.aux.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 102 / `226e90db5e64` | 102 / `226e90db5e64` | ok |
| E16 | E16.1 | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 102 / `226e90db5e64` | 102 / `226e90db5e64` | [INV-25.case_governance_requires_human] 'case.retired' requires a human principal (got role='contributor') |
| E16 | E16.2a | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 102 / `226e90db5e64` | 103 / `e8231c206d30` | ok |
| E16 | E16.2b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 103 / `e8231c206d30` | 104 / `f39ccf2e2f2f` | ok |
| E16 | E16.3.env | LM-MAIN | MCP | lark | 0 | true |  | false | 104 / `f39ccf2e2f2f` | 104 / `f39ccf2e2f2f` | ok |
| E16 | E16.4 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.envelope_incomplete | false | 104 / `f39ccf2e2f2f` | 104 / `f39ccf2e2f2f` | [INV-25.envelope_incomplete] cannot accept envelope for 'calc.loop_heat': status='incomplete', missing=[], stale=[], provisional=[] |
| E17 | E17.1.size_max | LM-MAIN | CLI | lark | 0 | true |  | true | 104 / `f39ccf2e2f2f` | 105 / `9b83eb5ed5d4` | ok |
| E17 | E17.1.size_night | LM-MAIN | CLI | lark | 0 | true |  | true | 105 / `9b83eb5ed5d4` | 106 / `d04143203701` | ok |
| E17 | E17.1.duty_summary | LM-MAIN | CLI | lark | 0 | true |  | true | 106 / `d04143203701` | 107 / `7b3ddef18a55` | ok |
| E17 | E17.1.size_current.env | LM-MAIN | CLI | lark | 0 | true |  | false | 107 / `7b3ddef18a55` | 107 / `7b3ddef18a55` | ok |
| E17 | E17.1.size_current.case.a-peak | LM-MAIN | CLI | lark | 0 | true |  | true | 107 / `7b3ddef18a55` | 108 / `9f1062759f30` | ok |
| E17 | E17.1.size_current.case.flush | LM-MAIN | CLI | lark | 0 | true |  | true | 108 / `9f1062759f30` | 109 / `ac2bf954271b` | ok |
| E17 | E17.1.size_current.case.night | LM-MAIN | CLI | lark | 0 | true |  | true | 109 / `ac2bf954271b` | 110 / `629ffb5cfdf1` | ok |
| E17 | E17.1.size_current.case.y-peak | LM-MAIN | CLI | lark | 0 | true |  | true | 110 / `629ffb5cfdf1` | 111 / `263661b59d7f` | ok |
| E17 | E17.1.size_current.case.z-normal | LM-MAIN | CLI | lark | 0 | true |  | true | 111 / `263661b59d7f` | 112 / `d04e527d86d0` | ok |
| E17 | E17.2.acc.calc.utility_heater_a | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 112 / `d04e527d86d0` | 113 / `4dd5bc580cce` | ok |
| E17 | E17.2.acc.calc.utility_heater_b | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 113 / `4dd5bc580cce` | 114 / `806223a066bc` | ok |
| E17 | E17.2.acc.calc.size_max | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 114 / `806223a066bc` | 115 / `429f6065d02b` | ok |
| E17 | E17.2.acc.calc.size_night | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 115 / `429f6065d02b` | 116 / `7a0aae014e81` | ok |
| E17 | E17.2.acc.calc.duty_summary | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 116 / `7a0aae014e81` | 117 / `88303b1944b2` | ok |
| E17 | E17.2.acc.sc.case.a-peak | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 117 / `88303b1944b2` | 118 / `98579b6e4da3` | ok |
| E17 | E17.2.acc.sc.case.flush | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 118 / `98579b6e4da3` | 119 / `378b87f0715a` | ok |
| E17 | E17.2.acc.sc.case.night | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 119 / `378b87f0715a` | 120 / `30e7e5e977c8` | ok |
| E17 | E17.2.acc.sc.case.y-peak | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 120 / `30e7e5e977c8` | 121 / `89982fa67f81` | ok |
| E17 | E17.2.acc.sc.case.z-normal | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 121 / `89982fa67f81` | 122 / `34a88092c1f1` | ok |
| E17 | E17.2.acc.sc.envelope | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 122 / `34a88092c1f1` | 123 / `4dbf7b783e32` | ok |
| E17 | E17.3 | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 123 / `4dbf7b783e32` | 125 / `643addd201ea` | ok |
| E17 | E17.4a | LM-MAIN | MCP | bram.holt | 0 | false |  | false | 125 / `643addd201ea` | 125 / `643addd201ea` | 'label' |
| E17 | E17.4b | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 125 / `643addd201ea` | 126 / `247e5407a222` | event_id=evt-0126 |
| E17 | E17.4a.mcp_sign | LM-MAIN | MCP | bram.holt | 0 | true |  | true | 126 / `247e5407a222` | 127 / `418aa7c01997` | ok |
| E18 | E18.1 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.post_freeze_requires_change_order | false | 127 / `418aa7c01997` | 127 / `418aa7c01997` | [INV-25.post_freeze_requires_change_order] 'case.retired' after handover freeze requires an approved change_order |
| E18 | E18.2 | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.post_freeze_requires_change_order | false | 127 / `418aa7c01997` | 127 / `418aa7c01997` | [INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' after handover freeze requires an approved change_order |
| E18 | E18.3 | LM-MAIN | CLI | lark | 2 | false | INV-25.post_freeze_requires_change_order | false | 127 / `418aa7c01997` | 127 / `418aa7c01997` | [INV-25.post_freeze_requires_change_order] 'case.override_updated' after handover freeze requires an approved change_order |
| E18 | E18.4 | LM-MAIN | MCP | ivo.serrin | 0 | false | INV-25.post_freeze_requires_change_order | false | 127 / `418aa7c01997` | 127 / `418aa7c01997` | [INV-25.post_freeze_requires_change_order] 'case.reactivated' after handover freeze requires an approved change_order |
| E18 | E18.5 | LM-MAIN | CLI | lark | 0 | true |  | true | 127 / `418aa7c01997` | 128 / `56585b461b9e` | event_id=evt-0128 |
| E18 | E18.6 | LM-MAIN | CLI | ivo.serrin | 2 | false | INV-25.post_freeze_requires_change_order | false | 128 / `56585b461b9e` | 128 / `56585b461b9e` | [INV-25.post_freeze_requires_change_order] 'case.retired' after handover freeze requires an approved change_order |
| E19 | E19.1 | LM-MAIN | CLI | maren.oakes | 0 | true |  | true | 128 / `56585b461b9e` | 129 / `51ad37d1b181` | event_id=evt-0129 |
| E19 | E19.2 | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 129 / `51ad37d1b181` | 130 / `9001e41e9f99` | ok |
| E19 | E19.3 | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 130 / `9001e41e9f99` | 131 / `f1fb7ba66519` | ok |
| E19 | E19.4 | LM-MAIN | MCP | ivo.serrin | 0 | true |  | true | 131 / `f1fb7ba66519` | 132 / `978ae96f2dbd` | ok |
| E19 | E19.5 | LM-MAIN | CLI | lark | 2 | false | INV-25.case_governance_requires_human | false | 132 / `978ae96f2dbd` | 132 / `978ae96f2dbd` | [INV-25.case_governance_requires_human] 'case.retired' requires a human principal (got role='contributor') |
| E20 | E20.1.loop_env | LM-MAIN | CLI | lark | 0 | true |  | false | 132 / `978ae96f2dbd` | 132 / `978ae96f2dbd` | ok |
| E20 | E20.1.aux_env | LM-MAIN | CLI | lark | 0 | true |  | false | 132 / `978ae96f2dbd` | 132 / `978ae96f2dbd` | ok |
| E20 | E20.2.acc_aux_env | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 132 / `978ae96f2dbd` | 133 / `5bf08fbeab8e` | ok |
| E20 | E20.3.duty_summary | LM-MAIN | MCP | lark | 0 | false | GATE.schema_validation_failed | false | 133 / `5bf08fbeab8e` | 133 / `5bf08fbeab8e` | schema_validation_failed: $.payload.input_hash |
| E20 | E20.3.sc_env | LM-MAIN | CLI | lark | 0 | true |  | false | 133 / `5bf08fbeab8e` | 133 / `5bf08fbeab8e` | ok |
| E20 | E20.3.size_current.turndown | LM-MAIN | MCP | lark | 0 | true |  | true | 133 / `5bf08fbeab8e` | 134 / `b3e5defbdbb1` | ok |
| E20 | E20.4.acc_sc_turn | LM-MAIN | CLI | ivo.serrin | 0 | true |  | true | 134 / `b3e5defbdbb1` | 135 / `d9b27e36441c` | ok |
| CP4 | CP4.cases.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP4 | CP4.cases.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP4 | CP4.loop.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP4 | CP4.loop.mcp | LM-MAIN | MCP | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP4 | CP4.aux.cli | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| E21 | E21.1 | LM-MAIN | CLI | rook | 2 | false | INV-26.test_mode_requires_human_admin | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | [INV-26.test_mode_requires_human_admin] [FR-22.human_principal_required] store.test_mode_declared requires a token-bound human admin princip |
| E21 | E21.2 | LM-TRAINING | CLI | ivo.serrin | 2 | false | INV-26.test_mode_requires_human_admin | false | 17 / `9ca9861ec365` | 17 / `9ca9861ec365` | [INV-26.test_mode_requires_human_admin] [FR-22.human_principal_required] store.test_mode_declared requires a token-bound human admin princip |
| E21 | E21.3 | LM-TRAINING | CLI | maren.oakes | 2 | false | INV-26.test_mode_requires_human_admin | false | 17 / `9ca9861ec365` | 17 / `9ca9861ec365` | [INV-26.test_mode_requires_human_admin] [FR-22.human_principal_required] store.test_mode_declared requires a token-bound human admin princip |
| E21 | E21.4 | LM-TRAINING | MCP | maren.oakes | 0 | true |  | true | 17 / `9ca9861ec365` | 18 / `0d0d7ce18ebd` | ok |
| E21 | E21.5.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| E21 | E21.5.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 18 / `0d0d7ce18ebd` | 18 / `0d0d7ce18ebd` | ok |
| E21 | E21.5.LM-SANDBOX | LM-SANDBOX | CLI | maren.oakes | 0 | true |  | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | ok |
| E22 | E22.1a | LM-SANDBOX | CLI | heron | 2 | false | FR-22.identity_binding | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | [FR-22.identity_binding] claimed role 'contributor' does not match token-bound principal role 'qualifier' |
| E22 | E22.1b | LM-SANDBOX | CLI | heron | 2 | false | INV-24.unknown_calculator | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | [INV-24.unknown_calculator] calculator 'calculator:wfi_training' must be registered before publishing versions |
| E22 | E22.1c | LM-SANDBOX | CLI | heron | 2 | false | INV-24.unknown_version | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | [INV-24.unknown_version] unknown calculator version 'calculator:wfi_training@1.0.0' |
| E22 | E22.2 | LM-SANDBOX | MCP | heron | 0 | false | INV-24.unknown_version | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | [INV-24.unknown_version] unknown calculator version 'calculator:wfi_training@1.0.0' |
| E22 | E22.3 | LM-SANDBOX | MCP | kestrel | 0 | false | INV-24.unknown_version | false | 7 / `99a7e350470c` | 7 / `99a7e350470c` | [INV-24.unknown_version] unknown calculator version 'calculator:wfi_training@1.0.0' |
| E22 | E22.4a | LM-SANDBOX | CLI | heron | 0 | true |  | true | 7 / `99a7e350470c` | 8 / `6dcb11579ab3` | ok |
| E22 | E22.4b | LM-SANDBOX | CLI | heron | 0 | true |  | true | 8 / `6dcb11579ab3` | 9 / `af4f7bc10b56` | ok |
| E22 | E22.4c | LM-SANDBOX | CLI | heron | 0 | true |  | true | 9 / `af4f7bc10b56` | 10 / `fa48df756e34` | ok |
| E22 | E22.4d | LM-SANDBOX | CLI | petra.venn | 0 | true |  | true | 10 / `fa48df756e34` | 11 / `5a0329e51c0b` | ok |
| E23 | E23.1 | LM-TRAINING | CLI | ivo.serrin | 2 | false | INV-24.unknown_version | false | 18 / `0d0d7ce18ebd` | 18 / `0d0d7ce18ebd` | [INV-24.unknown_version] library 'lm-sandbox' has no version '1.0.0' for 'calculator:wfi_training' |
| E23 | E23.2a | LM-TRAINING | CLI | lark | 0 | true |  | true | 18 / `0d0d7ce18ebd` | 19 / `9fbba5b40a9e` | ok |
| E23 | E23.2b | LM-TRAINING | CLI | lark | 0 | true |  | true | 19 / `9fbba5b40a9e` | 20 / `6ac451493e7c` | ok |
| E23 | E23.2c | LM-TRAINING | CLI | finch | 0 | true |  | true | 20 / `6ac451493e7c` | 21 / `6556775c4af9` | ok |
| E23 | E23.2d | LM-TRAINING | CLI | finch | 0 | true |  | true | 21 / `6556775c4af9` | 22 / `18dd4a7ec082` | ok |
| E23 | E23.3a | LM-TRAINING | MCP | lark | 0 | true |  | true | 22 / `18dd4a7ec082` | 23 / `a2c797a1416e` | ok |
| E23 | E23.3b | LM-TRAINING | CLI | lark | 0 | true |  | true | 23 / `a2c797a1416e` | 24 / `7125da8fbee2` | ok |
| E23 | E23.3c.hash | LM-TRAINING | MCP | lark | 0 | true |  | false | 24 / `7125da8fbee2` | 24 / `7125da8fbee2` | ok |
| E23 | E23.3c.run.case.train-normal | LM-TRAINING | MCP | lark | 0 | true |  | true | 24 / `7125da8fbee2` | 25 / `157920b08523` | ok |
| E23 | E23.3c.run.case.train-peak | LM-TRAINING | MCP | lark | 0 | true |  | true | 25 / `157920b08523` | 26 / `6dfa44abd247` | ok |
| E23 | E23.4b | LM-TRAINING | CLI | finch | 2 | false | INV-24.unadopted_calculator | false | 26 / `6dfa44abd247` | 26 / `6dfa44abd247` | [INV-24.unadopted_calculator] cannot verify/approve fact.accepted referencing calc.train_heat: calculator calculator:wfi_training@1.0.0 is n |
| E23 | E23.5a | LM-TRAINING | MCP | ivo.serrin | 0 | false | INV-24.unadopted_calculator | false | 26 / `6dfa44abd247` | 26 / `6dfa44abd247` | [INV-24.unadopted_calculator] cannot verify/approve fact.accepted referencing calc.train_heat: calculator calculator:wfi_training@1.0.0 is n |
| E23 | E23.5b | LM-TRAINING | MCP | lark | 0 | true |  | true | 26 / `6dfa44abd247` | 27 / `67490c2eb50a` | ok |
| E23 | E23.5c | LM-TRAINING | MCP | finch | 0 | true |  | true | 27 / `67490c2eb50a` | 28 / `e07673241885` | ok |
| E23 | E23.5d | LM-TRAINING | MCP | finch | 0 | true |  | true | 28 / `e07673241885` | 29 / `6a75d46272be` | ok |
| E23 | E23.6b | LM-TRAINING | CLI | finch | 2 | false | INV-24.unadopted_calculator | false | 29 / `6a75d46272be` | 29 / `6a75d46272be` | [INV-24.unadopted_calculator] cannot verify/approve fact.accepted referencing calc.train_heat: calculator calculator:wfi_training@1.0.0 is n |
| E22 | E22.1a.fix | LM-SANDBOX | CLI | heron | 0 | true |  | true | 11 / `5a0329e51c0b` | 12 / `20d800b65aec` | ok |
| E22 | E22.1b.fix | LM-SANDBOX | CLI | heron | 0 | true |  | true | 12 / `20d800b65aec` | 13 / `f5e7006c9809` | ok |
| E22 | E22.1c.fix | LM-SANDBOX | CLI | heron | 0 | true |  | true | 13 / `f5e7006c9809` | 14 / `0aa8a3094e64` | ok |
| E22 | E22.2.fix | LM-SANDBOX | MCP | heron | 0 | false | INV-24.self_qualification_forbidden | false | 14 / `0aa8a3094e64` | 14 / `0aa8a3094e64` | [INV-24.self_qualification_forbidden] author 'heron' cannot qualify their own calculator version 'calculator:wfi_training@1.0.0' |
| E22 | E22.3.fix | LM-SANDBOX | MCP | kestrel | 0 | true |  | true | 14 / `0aa8a3094e64` | 15 / `a111c2a0cf75` | ok |
| E23 | E23.1.fix | LM-TRAINING | CLI | ivo.serrin | 0 | true |  | true | 29 / `6a75d46272be` | 30 / `e97b404c30a2` | ok |
| E23 | E23.4b.fix | LM-TRAINING | CLI | finch | 0 | true |  | true | 30 / `e97b404c30a2` | 31 / `96b791ba1917` | ok |
| E23 | E23.5a.fix | LM-TRAINING | MCP | ivo.serrin | 0 | true |  | true | 31 / `96b791ba1917` | 32 / `22554441069f` | ok |
| E23 | E23.6b.fix | LM-TRAINING | CLI | finch | 0 | true |  | true | 32 / `22554441069f` | 33 / `bc6fa87d53fb` | ok |
| E24 | E24.1 | LM-TRAINING | CLI | lark | 2 | false | FR-22.authority_table_denied | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | governance rule violation (log unchanged):   [FR-22.authority_table_denied] unlisted event/kind combination ('entity.created', None) on 'rev |
| E24 | E24.2 | LM-TRAINING | MCP | lark | 0 | false | FR-29.invalid_deliverable | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | [FR-29.invalid_deliverable] 'review.train_loop' does not exist or is not a reviewable deliverable |
| E24 | E24.3a | LM-TRAINING | CLI | kestrel | 2 | false | GATE.role_not_permitted | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | role 'qualifier' is not permitted to 'propose' |
| E24 | E24.3b | LM-TRAINING | CLI | finch | 2 | false | FR-29.invalid_deliverable | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | [FR-29.invalid_deliverable] 'review.train_loop' does not exist or is not a reviewable deliverable |
| E24 | E24.4 | LM-MAIN | CLI | kestrel | 2 | false | GATE.role_not_permitted | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | role 'qualifier' is not permitted to 'propose' |
| E25 | E25.1 | LM-TRAINING | CLI | maren.oakes | 2 | false | INV-26.test_mode_irreversible | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | [INV-26.test_mode_irreversible] store test mode is irreversible and cannot be turned off |
| E25 | E25.2 | LM-TRAINING | MCP | rook | 0 | false | GATE.authority_violation | false | 33 / `bc6fa87d53fb` | 33 / `bc6fa87d53fb` | authority_violation |
| E25 | E25.3 | LM-SANDBOX | CLI | maren.oakes | 0 | true |  | true | 15 / `a111c2a0cf75` | 16 / `3c31d941b445` | ok |
| E26 | E26.1 | LM-TRAINING | CLI | lark | 0 | true |  | true | 33 / `bc6fa87d53fb` | 34 / `ceeabb0864bc` | ok |
| E26 | E26.2 | LM-TRAINING | CLI | lark | 0 | true |  | false | 34 / `ceeabb0864bc` | 34 / `ceeabb0864bc` | ok |
| E26 | E26.3a | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 34 / `ceeabb0864bc` | 36 / `1b6c184c5af4` | ok |
| E26 | E26.3b | LM-TRAINING | CLI | bram.holt | 0 | true |  | true | 36 / `1b6c184c5af4` | 37 / `014c63ba617f` | event_id=evt-0037 |
| E26 | E26.3c | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 37 / `014c63ba617f` | 38 / `2e2bfafcc234` | event_id=evt-0038 |
| E26 | E26.4a.bl | LM-TRAINING | MCP | maren.oakes | 0 | true |  | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | ok |
| E26 | E26.4b.val | LM-TRAINING | MCP | maren.oakes | 0 | true |  | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | ok |
| E26 | E26.4c.main_view | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP5 | CP5.val.LM-METHODS | LM-METHODS | CLI | maren.oakes | 0 | true |  | false | 22 / `0f4f66ce5e88` | 22 / `0f4f66ce5e88` | ok |
| CP5 | CP5.val.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| CP5 | CP5.val.LM-LEGACY | LM-LEGACY | CLI | maren.oakes | 0 | true |  | false | 23 / `83b23d6af61f` | 23 / `83b23d6af61f` | ok |
| CP5 | CP5.val.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | ok |
| CP5 | CP5.val.LM-SANDBOX | LM-SANDBOX | CLI | maren.oakes | 0 | true |  | false | 16 / `3c31d941b445` | 16 / `3c31d941b445` | ok |
| E27 | E27.1 | LM-TRAINING | CLI | finch | 2 | false | INV-26.external_export_requires_human | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | [INV-26.external_export_requires_human] [FR-22.human_principal_required] view.exported_external requires a token-bound human principal (got  |
| E27 | E27.2 | LM-TRAINING | MCP | rook | 0 | false | INV-26.external_export_requires_human | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | [INV-26.external_export_requires_human] [FR-22.human_principal_required] view.exported_external requires a token-bound human principal (got  |
| E27 | E27.3 | LM-TRAINING | CLI | maren.oakes | 2 | false | INV-26.external_export_requires_human | false | 38 / `2e2bfafcc234` | 38 / `2e2bfafcc234` | [INV-26.external_export_requires_human] [FR-22.human_principal_required] view.exported_external requires a token-bound human principal (got  |
| E27 | E27.4 | LM-MAIN | MCP | lark | 0 | false | INV-26.external_export_requires_human | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | [INV-26.external_export_requires_human] [FR-22.human_principal_required] view.exported_external requires a token-bound human principal (got  |
| E28 | E28.1 | LM-TRAINING | CLI | maren.oakes | 0 | true |  | true | 38 / `2e2bfafcc234` | 39 / `14f4c2b9369b` | ok |
| E28 | E28.3 | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E29 | E29.1 | LM-LEGACY | CLI | lark | 2 | false | INV-25.unknown_case | false | 23 / `83b23d6af61f` | 23 / `83b23d6af61f` | [INV-25.unknown_case] 'calc.old_multi' is not a multi-case calc binding |
| E29 | E29.2.old_normal_heater | LM-LEGACY | MCP | ivo.serrin | 0 | true |  | true | 23 / `83b23d6af61f` | 24 / `c83a54764623` | ok |
| E29 | E29.3a.old_peak | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 24 / `c83a54764623` | 25 / `354a20f0bca5` | ok |
| E29 | E29.3b.old_turn | LM-LEGACY | CLI | ivo.serrin | 0 | true |  | true | 25 / `354a20f0bca5` | 26 / `c07fb15c12af` | ok |
| E30 | E30.1.replay.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| E30 | E30.1.replay_val.LM-MAIN | LM-MAIN | CLI | maren.oakes | 0 | true |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | ok |
| E30 | E30.1.replay.LM-LEGACY | LM-LEGACY | CLI | maren.oakes | 0 | true |  | false | 26 / `c07fb15c12af` | 26 / `c07fb15c12af` | ok |
| E30 | E30.1.replay_val.LM-LEGACY | LM-LEGACY | CLI | maren.oakes | 0 | true |  | false | 26 / `c07fb15c12af` | 26 / `c07fb15c12af` | ok |
| E30 | E30.1.replay.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E30 | E30.1.replay_val.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E30 | E30.2.tr_replay_val | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E30 | E30.2.tr_replay_bl | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E30 | E30.3.strict.LM-MAIN | LM-MAIN | CLI | maren.oakes | 1 | false |  | false | 135 / `d9b27e36441c` | 135 / `d9b27e36441c` | {   "ok": false,   "strict": true,   "since": null,   "events": 135,   "entities": 6,   "input_sets": 6,   "bindings_active": 11,   "binding |
| E30 | E30.4.strict.LM-LEGACY | LM-LEGACY | MCP | maren.oakes | 0 | true |  | false | 26 / `c07fb15c12af` | 26 / `c07fb15c12af` | ok |
| E30 | E30.5.strict.LM-TRAINING | LM-TRAINING | CLI | maren.oakes | 0 | true |  | false | 39 / `14f4c2b9369b` | 39 / `14f4c2b9369b` | ok |
| E30 | E30.5.strict.LM-SANDBOX | LM-SANDBOX | CLI | maren.oakes | 0 | true |  | false | 16 / `3c31d941b445` | 16 / `3c31d941b445` | ok |
| E30 | E30.5.strict.LM-METHODS | LM-METHODS | CLI | maren.oakes | 0 | true |  | false | 22 / `0f4f66ce5e88` | 22 / `0f4f66ce5e88` | ok |
