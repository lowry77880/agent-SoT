# Blind Evaluation Run 5 — Redstone Springs Geothermal Station (Phase 1 Run Log)

- **Target commit:** `abb2c21` (branch `v3/multi-case`, evaluated on branch `v3/multi-case-evale`)
- **Scenario:** `/workspace/v3-eval/multicasee/scenario.md` (30 events, 6 checkpoints, 6 stores)
- **Key opened before commit:** No (strict blind Phase 1)
- **Total recorded CLI/MCP invocations (Setup + E01–E30 + CP1–CP6):** 460

## Setup Notes
- All 6 stores (`RS-LIB`, `RS-PLANT`, `RS-LEGACY`, `RS-GATE`, `RS-TRAIN`, `RS-TRAIN-INIT`) initialized with distinct directories and store IDs; `RS-LEGACY` initialized with release `v3.3.1` (`36c55b1`) and opened under `abb2c21` without migration until E15.5.
- All 11 principals registered in every store's `principals.json` with individual bearer tokens, roles, `principal_type` (`human`/`agent`), and party (`owner`/`contractor`).
- **Unit registration note:** `kg/min` is not a built-in unit in `sot.py` (an initial E01.1 probe rejected `case.z-winter` with `INV-25.incompatible_override_units: unknown unit 'kg/min'`). During Setup, Nadia registered `kg/min` via `sot.py define-unit kg/min --dimension mass_flow --scale 0.016666666666666666 --si-unit kg/s` in `RS-LIB`, `RS-PLANT`, `RS-TRAIN`, and `RS-TRAIN-INIT` so the scenario could execute.
- External calculator scripts (`orc_cycle.py`, `aux_bus_rule.py`, `acc_fans.py`, `grid_export.py`, `fleet_total.py` plus calculator-ID aliases `tr_orc.py`, `tr_bus.py`, etc.) implement the exact `def run(...)` formulas from the scenario with CLI JSON stdin/stdout wrappers and per-case unit formatting for `calc.orc_unit`.

## Step-by-Step Execution Log

| Step | Store | Iface | Actor | RC | Mut | Events (B→A) | Rule Codes / Summary |
|---|---|---:|---|---:|---:|---|---|
| `setup.RS-LIB.unit_kg_min` | RS-LIB | CLI | nadia.frost | 0 | +1 | 6→7 | OK |
| `setup.RS-PLANT.unit_kg_min` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 6→7 | OK |
| `setup.RS-TRAIN.unit_kg_min` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 6→7 | OK |
| `setup.RS-TRAIN-INIT.unit_kg_min` | RS-TRAIN-INIT | CLI | nadia.frost | 0 | +1 | 7→8 | OK |
| `setup.lib.reg.calculator:orc_cycle` | RS-LIB | CLI | miles.brennan | 0 | +1 | 7→8 | OK |
| `setup.lib.pub.calculator:orc_cycle` | RS-LIB | CLI | miles.brennan | 0 | +1 | 8→9 | OK |
| `setup.lib.sub.calculator:orc_cycle` | RS-LIB | CLI | miles.brennan | 0 | +1 | 9→10 | OK |
| `setup.lib.qual.calculator:orc_cycle` | RS-LIB | CLI | tessa.lind | 0 | +1 | 10→11 | OK |
| `setup.lib.reg.calculator:aux_bus_rule` | RS-LIB | CLI | miles.brennan | 0 | +1 | 11→12 | OK |
| `setup.lib.pub.calculator:aux_bus_rule` | RS-LIB | CLI | miles.brennan | 0 | +1 | 12→13 | OK |
| `setup.lib.sub.calculator:aux_bus_rule` | RS-LIB | CLI | miles.brennan | 0 | +1 | 13→14 | OK |
| `setup.lib.qual.calculator:aux_bus_rule` | RS-LIB | CLI | tessa.lind | 0 | +1 | 14→15 | OK |
| `setup.lib.reg.calculator:acc_fans` | RS-LIB | CLI | miles.brennan | 0 | +1 | 15→16 | OK |
| `setup.lib.pub.calculator:acc_fans` | RS-LIB | CLI | miles.brennan | 0 | +1 | 16→17 | OK |
| `setup.lib.sub.calculator:acc_fans` | RS-LIB | CLI | miles.brennan | 0 | +1 | 17→18 | OK |
| `setup.lib.qual.calculator:acc_fans` | RS-LIB | CLI | tessa.lind | 0 | +1 | 18→19 | OK |
| `setup.lib.reg.calculator:grid_export` | RS-LIB | CLI | miles.brennan | 0 | +1 | 19→20 | OK |
| `setup.lib.pub.calculator:grid_export` | RS-LIB | CLI | miles.brennan | 0 | +1 | 20→21 | OK |
| `setup.lib.sub.calculator:grid_export` | RS-LIB | CLI | miles.brennan | 0 | +1 | 21→22 | OK |
| `setup.lib.qual.calculator:grid_export` | RS-LIB | CLI | tessa.lind | 0 | +1 | 22→23 | OK |
| `setup.lib.reg.calculator:fleet_total` | RS-LIB | CLI | miles.brennan | 0 | +1 | 23→24 | OK |
| `setup.lib.pub.calculator:fleet_total` | RS-LIB | CLI | miles.brennan | 0 | +1 | 24→25 | OK |
| `setup.lib.sub.calculator:fleet_total` | RS-LIB | CLI | miles.brennan | 0 | +1 | 25→26 | OK |
| `setup.lib.qual.calculator:fleet_total` | RS-LIB | CLI | tessa.lind | 0 | +1 | 26→27 | OK |
| `setup.lib.reg.draft_bus_rule` | RS-LIB | CLI | miles.brennan | 0 | +1 | 27→28 | OK |
| `setup.lib.pub.draft_bus_rule` | RS-LIB | CLI | miles.brennan | 0 | +1 | 28→29 | OK |
| `setup.plant.adopt.calculator:orc_cycle` | RS-PLANT | CLI | graham.cole | 0 | +1 | 7→8 | OK |
| `setup.plant.adopt.calculator:aux_bus_rule` | RS-PLANT | CLI | graham.cole | 0 | +1 | 8→9 | OK |
| `setup.plant.adopt.calculator:acc_fans` | RS-PLANT | CLI | graham.cole | 0 | +1 | 9→10 | OK |
| `setup.plant.adopt.calculator:grid_export` | RS-PLANT | CLI | graham.cole | 0 | +1 | 10→11 | OK |
| `setup.plant.adopt.calculator:fleet_total` | RS-PLANT | CLI | graham.cole | 0 | +1 | 11→12 | OK |
| `setup.RS-PLANT.eq_orc_g3` | RS-PLANT | CLI | aspen | 0 | +1 | 12→13 | OK |
| `setup.RS-PLANT.acc_g3.brine_flow` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 13→14 | OK |
| `setup.RS-PLANT.acc_g3.brine_dt` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 14→15 | OK |
| `setup.RS-PLANT.acc_g3.working_fluid` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 15→16 | OK |
| `setup.RS-PLANT.acc_g3.turbine_vendor` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 16→17 | OK |
| `setup.RS-TRAIN.eq_orc_g3` | RS-TRAIN | CLI | aspen | 0 | +1 | 7→8 | OK |
| `setup.RS-TRAIN.acc_g3.brine_flow` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 8→9 | OK |
| `setup.RS-TRAIN.acc_g3.brine_dt` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 9→10 | OK |
| `setup.RS-TRAIN.acc_g3.working_fluid` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 10→11 | OK |
| `setup.RS-TRAIN.acc_g3.turbine_vendor` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 11→12 | OK |
| `setup.plant.policy` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 17→18 | OK |
| `setup.plant.eq.well_a` | RS-PLANT | CLI | aspen | 0 | +1 | 18→19 | OK |
| `setup.plant.acc.eq.well_a.brine_flow` | RS-PLANT | CLI | graham.cole | 0 | +1 | 19→20 | OK |
| `setup.plant.acc.eq.well_a.brine_dt` | RS-PLANT | CLI | graham.cole | 0 | +1 | 20→21 | OK |
| `setup.plant.iset.set-well-a` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 21→22 | OK |
| `setup.plant.bind.calc.well_a` | RS-PLANT | CLI | aspen | 0 | +1 | 22→23 | OK |
| `setup.plant.acc.calc.well_a.thermal_input` | RS-PLANT | CLI | graham.cole | 0 | +1 | 23→24 | OK |
| `setup.plant.acc.calc.well_a.gross_power` | RS-PLANT | CLI | graham.cole | 0 | +1 | 24→25 | OK |
| `setup.plant.acc.calc.well_a.brine_rate` | RS-PLANT | CLI | graham.cole | 0 | +1 | 25→26 | OK |
| `setup.plant.acc.calc.well_a.parasitic_load` | RS-PLANT | CLI | graham.cole | 0 | +1 | 26→27 | OK |
| `setup.plant.eq.well_b` | RS-PLANT | CLI | aspen | 0 | +1 | 27→28 | OK |
| `setup.plant.acc.eq.well_b.brine_flow` | RS-PLANT | CLI | graham.cole | 0 | +1 | 28→29 | OK |
| `setup.plant.acc.eq.well_b.brine_dt` | RS-PLANT | CLI | graham.cole | 0 | +1 | 29→30 | OK |
| `setup.plant.iset.set-well-b` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 30→31 | OK |
| `setup.plant.bind.calc.well_b` | RS-PLANT | CLI | aspen | 0 | +1 | 31→32 | OK |
| `setup.plant.acc.calc.well_b.thermal_input` | RS-PLANT | CLI | graham.cole | 0 | +1 | 32→33 | OK |
| `setup.plant.acc.calc.well_b.gross_power` | RS-PLANT | CLI | graham.cole | 0 | +1 | 33→34 | OK |
| `setup.plant.acc.calc.well_b.brine_rate` | RS-PLANT | CLI | graham.cole | 0 | +1 | 34→35 | OK |
| `setup.plant.acc.calc.well_b.parasitic_load` | RS-PLANT | CLI | graham.cole | 0 | +1 | 35→36 | OK |
| `setup.plant.iset.set-orc` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 36→37 | OK |
| `setup.plant.iset.set-sizing` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 37→38 | OK |
| `setup.train.iset.set-tr` | RS-TRAIN | CLI | aspen | 0 | +1 | 12→13 | OK |
| `setup.gate.eq_hx` | RS-GATE | CLI | aspen | 0 | +1 | 6→7 | OK |
| `setup.gate.review_pfd` | RS-GATE | CLI | aspen | 0 | +1 | 7→8 | OK |
| `setup.gate.reg.calculator:gate_backup` | RS-GATE | CLI | miles.brennan | 0 | +1 | 8→9 | OK |
| `setup.gate.pub.calculator:gate_backup` | RS-GATE | CLI | miles.brennan | 0 | +1 | 9→10 | OK |
| `setup.gate.sub.calculator:gate_backup` | RS-GATE | CLI | miles.brennan | 0 | +1 | 10→11 | OK |
| `setup.gate.reg.calculator:gate_active` | RS-GATE | CLI | miles.brennan | 0 | +1 | 11→12 | OK |
| `setup.gate.pub.calculator:gate_active` | RS-GATE | CLI | miles.brennan | 0 | +1 | 12→13 | OK |
| `setup.gate.sub.calculator:gate_active` | RS-GATE | CLI | miles.brennan | 0 | +1 | 13→14 | OK |
| `setup.gate.qual.calculator:gate_active` | RS-GATE | CLI | tessa.lind | 0 | +1 | 14→15 | OK |
| `setup.gate.cond_app` | RS-GATE | CLI | graham.cole | 0 | +1 | 15→16 | OK |
| `setup.gate.baseline` | RS-GATE | CLI | nadia.frost | 0 | +1 | 16→17 | OK |
| `setup.gate.co` | RS-GATE | CLI | aspen | 0 | +1 | 17→18 | OK |
| `setup.gate.req` | RS-GATE | CLI | aspen | 0 | +1 | 18→19 | OK |
| `setup.gate.waiver` | RS-GATE | CLI | graham.cole | 0 | +1 | 19→20 | OK |
| `setup.gate.finding_open` | RS-GATE | CLI | aspen | 0 | +1 | 20→21 | OK |
| `setup.gate.finding_fix` | RS-GATE | CLI | aspen | 0 | +1 | 21→22 | OK |
| `setup.leg.adopt.calculator:orc_cycle` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 5→6 | OK |
| `setup.leg.adopt.calculator:acc_fans` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 6→7 | OK |
| `setup.leg.eq_old_g1` | RS-LEGACY | CLI | aspen | 0 | +1 | 7→8 | OK |
| `setup.leg.acc_old_g1.brine_flow` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 8→9 | OK |
| `setup.leg.acc_old_g1.brine_dt` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 9→10 | OK |
| `setup.leg.iset.season-winter` | RS-LEGACY | CLI | aspen | 0 | +1 | 10→11 | OK |
| `setup.leg.bind.calc.old_winter` | RS-LEGACY | CLI | aspen | 0 | +1 | 11→12 | OK |
| `setup.leg.iset.season-spring` | RS-LEGACY | CLI | aspen | 0 | +1 | 12→13 | OK |
| `setup.leg.bind.calc.old_spring` | RS-LEGACY | CLI | aspen | 0 | +1 | 13→14 | OK |
| `setup.leg.iset.season-summer` | RS-LEGACY | CLI | aspen | 0 | +1 | 14→15 | OK |
| `setup.leg.bind.calc.old_summer` | RS-LEGACY | CLI | aspen | 0 | +1 | 15→16 | OK |
| `setup.leg.app.winter` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 16→17 | OK |
| `setup.leg.acc.winter.thermal_input` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 17→18 | OK |
| `setup.leg.acc.winter.gross_power` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 18→19 | OK |
| `setup.leg.acc.winter.brine_rate` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 19→20 | OK |
| `setup.leg.acc.winter.parasitic_load` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 20→21 | OK |
| `setup.leg.app.summer` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 21→22 | OK |
| `setup.leg.app.spring` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 22→23 | OK |
| `E01.1.case.z-winter` | RS-PLANT | CLI | aspen | 0 | +1 | 38→39 | OK |
| `E01.1.case.a-winter` | RS-PLANT | CLI | aspen | 0 | +1 | 39→40 | OK |
| `E01.1.case.nominal` | RS-PLANT | CLI | aspen | 0 | +1 | 40→41 | OK |
| `E01.1.case.m-summer` | RS-PLANT | CLI | aspen | 0 | +1 | 41→42 | OK |
| `E01.2.wt1` | RS-PLANT | MCP | aspen | 0 | +1 | 42→43 | OK |
| `E01.2.wt2` | RS-PLANT | MCP | aspen | 0 | +1 | 43→44 | OK |
| `E01.3.fluid_swap` | RS-PLANT | CLI | aspen | 2 | +0 | 44→44 | INV-25.override_forbidden_field |
| `E01.4.ghost_unit` | RS-PLANT | MCP | aspen | 1 | +0 | 44→44 | INV-25.override_target_missing |
| `E01.5.bad_cat` | RS-PLANT | CLI | aspen | 2 | +0 | 44→44 | INV-25.invalid_case_category |
| `E01.6.bad_unit` | RS-PLANT | MCP | aspen | 1 | +0 | 44→44 | INV-25.incompatible_override_units |
| `E02.1.self_ref` | RS-PLANT | CLI | aspen | 2 | +0 | 44→44 | INV-25.unknown_case |
| `E02.2.wt1_cycle` | RS-PLANT | MCP | aspen | 1 | +0 | 44→44 | INV-25.case_cycle |
| `E02.3.batch_cycle_cli` | RS-PLANT | CLI | aspen | 2 | +0 | 44→44 | INV-25.unknown_case |
| `E02.4.batch_cycle_mcp` | RS-PLANT | MCP | aspen | 1 | +0 | 44→44 | INV-25.case_cycle |
| `E02.5.show.case.wt-2` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.resolve.case.wt-2` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.show.case.a-winter` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.resolve.case.a-winter` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.show.case.nominal` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.resolve.case.nominal` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.show.case.normal` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.resolve.case.normal` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E02.5.read.eq_orc_g3` | RS-PLANT | CLI | aspen | 0 | +0 | 44→44 | OK |
| `E03.1.cset_geoth` | RS-PLANT | CLI | aspen | 0 | +1 | 44→45 | OK |
| `E03.2.cedar_act` | RS-PLANT | MCP | cedar | 1 | +0 | 45→45 | FR-22.human_principal_required, INV-25.case_governance_requires_human |
| `E03.3.act.case.z-winter` | RS-PLANT | CLI | graham.cole | 0 | +1 | 45→46 | OK |
| `E03.3.act.case.a-winter` | RS-PLANT | CLI | graham.cole | 0 | +1 | 46→47 | OK |
| `E03.3.act.case.nominal` | RS-PLANT | CLI | graham.cole | 0 | +1 | 47→48 | OK |
| `E03.3.act.case.m-summer` | RS-PLANT | CLI | graham.cole | 0 | +1 | 48→49 | OK |
| `E03.3.act.case.wt-1` | RS-PLANT | CLI | graham.cole | 0 | +1 | 49→50 | OK |
| `E03.3.act.case.wt-2` | RS-PLANT | CLI | graham.cole | 0 | +1 | 50→51 | OK |
| `E03.4.empty_rat` | RS-PLANT | CLI | aspen | 2 | +0 | 51→51 | INV-25.explicit_case_set_requires_rationale |
| `E03.5.draft_rule_bind` | RS-PLANT | MCP | aspen | 1 | +0 | 51→51 | INV-24.unqualified_calculator |
| `E03.6.bad_env_unit_bind` | RS-PLANT | CLI | aspen | 2 | +0 | 51→51 | INV-25.incompatible_envelope_units |
| `E03.7.bind_orc_unit` | RS-PLANT | CLI | aspen | 0 | +1 | 51→52 | OK |
| `E03.7.run_orc_unit` | RS-PLANT | CLI | aspen | 0 | +1 | 52→53 | OK |
| `E03.7.env_orc_unit` | RS-PLANT | CLI | aspen | 0 | +0 | 53→53 | OK |
| `E04.1.cedar_waiver_grant` | RS-GATE | CLI | cedar | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.2.kodiak_waiver_close` | RS-GATE | MCP | kodiak | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.3.garnet_review_check` | RS-GATE | CLI | garnet | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.4.cedar_review_approve` | RS-GATE | MCP | cedar | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.5a.cedar_review_issued` | RS-GATE | CLI | cedar | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.5b.cedar_assumption_disp` | RS-GATE | CLI | cedar | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.6a.cedar_approval_rec` | RS-GATE | MCP | cedar | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.6b.cedar_approval_disp` | RS-GATE | MCP | cedar | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E04.7.garnet_vv_rec` | RS-GATE | CLI | garnet | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.1.kodiak_fact_acc` | RS-GATE | MCP | kodiak | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.2.cedar_base_sign` | RS-GATE | CLI | cedar | 2 | +0 | 22→22 | FR-22.identity_binding |
| `E05.3.cedar_co_app` | RS-GATE | MCP | cedar | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.4.kodiak_req_agreed` | RS-GATE | CLI | kodiak | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.5.garnet_find_acc` | RS-GATE | MCP | garnet | 1 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.6a.ibis_calc_qual` | RS-GATE | CLI | ibis | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.6b.ibis_calc_depr` | RS-GATE | CLI | ibis | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.6c.ibis_calc_with` | RS-GATE | CLI | ibis | 2 | +0 | 22→22 | FR-22.human_principal_required |
| `E05.7a.tessa_fact_acc` | RS-GATE | CLI | tessa.lind | 2 | +0 | 22→22 | INV-23.acceptance_requires_authority, FR-22.authority_role_denied |
| `E05.7b.graham_calc_qual` | RS-GATE | CLI | graham.cole | 2 | +0 | 22→22 | INV-24.qualifier_authority_required, FR-22.authority_role_denied |
| `E05.8a.graham_notok_app` | RS-GATE | MCP | graham.cole | 1 | +0 | 22→22 | FR-22.human_principal_required, FR-22.token_bound_assurance_required |
| `E05.8b.miles_role_esc` | RS-GATE | MCP | miles.brennan | 1 | +0 | 22→22 | FR-22.identity_binding |
| `E05.9.victor_review_check` | RS-GATE | CLI | victor.shaw | 0 | +1 | 22→23 | OK |
| `E06.1.nadia_rev_tm` | RS-PLANT | CLI | nadia.frost | 2 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.2.aspen_stat_tm` | RS-PLANT | MCP | aspen | 1 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.3.nadia_cre_gov` | RS-PLANT | CLI | nadia.frost | 2 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.4.nadia_pol_tm` | RS-PLANT | MCP | nadia.frost | 1 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.5.batch_tm_cli` | RS-PLANT | CLI | aspen | 2 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.6.batch_gov_mcp` | RS-PLANT | MCP | aspen | 1 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.7a.nadia_view_tm` | RS-PLANT | CLI | nadia.frost | 2 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `E06.7b.nadia_fact_tm` | RS-PLANT | MCP | nadia.frost | 1 | +0 | 53→53 | INV-26.test_mode_irreversible |
| `CP1.cli.eq_orc_g3` | RS-PLANT | CLI | aspen | 0 | +0 | 53→53 | OK |
| `CP1.mcp.eq_orc_g3` | RS-PLANT | MCP | aspen | 0 | +0 | 53→53 | OK |
| `CP1.cli.wt2` | RS-PLANT | CLI | aspen | 0 | +0 | 53→53 | OK |
| `CP1.mcp.wt2` | RS-PLANT | MCP | aspen | 0 | +0 | 53→53 | OK |
| `CP1.cli.cset` | RS-PLANT | CLI | aspen | 0 | +0 | 53→53 | OK |
| `CP1.mcp.cset` | RS-PLANT | MCP | aspen | 0 | +0 | 53→53 | OK |
| `CP1.cli.env` | RS-PLANT | CLI | aspen | 0 | +0 | 53→53 | OK |
| `CP1.mcp.env` | RS-PLANT | MCP | aspen | 0 | +0 | 53→53 | OK |
| `E07.1.cedar_mix_first` | RS-PLANT | MCP | cedar | 1 | +0 | 53→53 | FR-22.human_principal_required |
| `E07.2.garnet_mix_mid` | RS-GATE | CLI | garnet | 2 | +0 | 23→23 | FR-22.human_principal_required |
| `E07.3.kodiak_mix_last` | RS-PLANT | MCP | kodiak | 1 | +0 | 53→53 | FR-22.human_principal_required, INV-25.case_governance_requires_human |
| `E07.4.ibis_mix_qual` | RS-GATE | CLI | ibis | 2 | +0 | 23→23 | FR-22.human_principal_required |
| `E07.5.aspen_batch_ok` | RS-PLANT | MCP | aspen | 0 | +2 | 53→55 | OK |
| `E08.1.graham_env_early` | RS-PLANT | CLI | graham.cole | 2 | +0 | 55→55 | INV-25.envelope_incomplete |
| `E08.2.graham_zw` | RS-PLANT | MCP | graham.cole | 0 | +1 | 55→56 | OK |
| `E08.3.direct.governing` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.governing.case:case.z-winter:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.governing.case:case.nominal:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.governing.envelope:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.direct.head` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.head.case:case.z-winter:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.head.case:case.nominal:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.3.sel.head.envelope:thermal_input` | RS-PLANT | CLI | aspen | 0 | +0 | 56→56 | OK |
| `E08.4.victor_nom` | RS-PLANT | CLI | victor.shaw | 2 | +0 | 56→56 | INV-23.acceptance_requires_authority |
| `E08.5.graham_case.a-winter` | RS-PLANT | MCP | graham.cole | 0 | +1 | 56→57 | OK |
| `E08.5.graham_case.nominal` | RS-PLANT | MCP | graham.cole | 0 | +1 | 57→58 | OK |
| `E08.5.graham_case.m-summer` | RS-PLANT | MCP | graham.cole | 0 | +1 | 58→59 | OK |
| `E08.5.graham_env1` | RS-PLANT | MCP | graham.cole | 0 | +1 | 59→60 | OK |
| `E09.1.bind_fans_peak` | RS-PLANT | CLI | aspen | 0 | +1 | 60→61 | OK |
| `E09.1.run_fans_peak` | RS-PLANT | CLI | aspen | 0 | +1 | 61→62 | OK |
| `E09.2.bind_fans_summer` | RS-PLANT | MCP | aspen | 0 | +1 | 62→63 | OK |
| `E09.2.run_fans_summer` | RS-PLANT | MCP | aspen | 0 | +1 | 63→64 | OK |
| `E09.3.bind_fleet_sum` | RS-PLANT | CLI | aspen | 0 | +1 | 64→65 | OK |
| `E09.3.run_fleet_sum` | RS-PLANT | CLI | aspen | 0 | +1 | 65→66 | OK |
| `E09.4.bind_dispatch` | RS-PLANT | MCP | aspen | 0 | +1 | 66→67 | OK |
| `E09.4.run_dispatch` | RS-PLANT | MCP | aspen | 0 | +1 | 67→68 | OK |
| `E09.5.ambig_orc` | RS-PLANT | CLI | aspen | 2 | +0 | 68→68 | INV-25.ambiguous_selector |
| `E10.1.out_of_set` | RS-PLANT | MCP | aspen | 1 | +0 | 68→68 | INV-25.unknown_case |
| `E10.2.normal_outside` | RS-PLANT | CLI | aspen | 2 | +0 | 68→68 | INV-25.unknown_case |
| `E10.3.wrong_well_set` | RS-PLANT | MCP | aspen | 1 | +0 | 68→68 | INV-25.unknown_calc_binding |
| `E10.4.missing_well_set` | RS-PLANT | CLI | aspen | 2 | +0 | 68→68 | INV-25.unknown_input_set |
| `E10.5a.read_current_wt1` | RS-PLANT | CLI | aspen | 0 | +0 | 68→68 | OK |
| `E10.5b.bind_head_probe` | RS-PLANT | CLI | aspen | 0 | +1 | 68→69 | OK |
| `E10.5c.run_head_probe_1` | RS-PLANT | CLI | aspen | 0 | +1 | 69→70 | OK |
| `E10.5d.recompute_head_probe` | RS-PLANT | CLI | aspen | 0 | +1 | 70→71 | OK |
| `E11.1a.def_bsum` | RS-PLANT | MCP | aspen | 0 | +1 | 71→72 | OK |
| `E11.1b.act_bsum` | RS-PLANT | MCP | graham.cole | 0 | +1 | 72→73 | OK |
| `E11.2.graham_env_before_run` | RS-PLANT | CLI | graham.cole | 2 | +0 | 73→73 | INV-25.envelope_incomplete |
| `E11.3.run_orc_unit` | RS-PLANT | CLI | aspen | 0 | +1 | 73→74 | OK |
| `E11.4.graham_env2_early` | RS-PLANT | MCP | graham.cole | 1 | +0 | 74→74 | INV-25.envelope_incomplete |
| `E11.5a.graham_bsum` | RS-PLANT | CLI | graham.cole | 0 | +1 | 74→75 | OK |
| `E11.5b.graham_env2` | RS-PLANT | CLI | graham.cole | 2 | +0 | 75→75 | INV-25.envelope_incomplete |
| `E12.1.edit_msum` | RS-PLANT | CLI | aspen | 0 | +1 | 75→76 | OK |
| `E12.2a.env_orc` | RS-PLANT | MCP | aspen | 0 | +0 | 76→76 | OK |
| `E12.2b.read_orc_gov` | RS-PLANT | MCP | aspen | 0 | +0 | 76→76 | OK |
| `E12.2c.read_orc_head` | RS-PLANT | MCP | aspen | 0 | +0 | 76→76 | OK |
| `E12.2d.read_fans_gov` | RS-PLANT | MCP | aspen | 0 | +0 | 76→76 | OK |
| `E12.2e.read_fans_head` | RS-PLANT | MCP | aspen | 0 | +0 | 76→76 | OK |
| `E12.3.graham_env2_stale` | RS-PLANT | CLI | graham.cole | 2 | +0 | 76→76 | INV-25.envelope_incomplete |
| `E12.4.run_orc_unit` | RS-PLANT | MCP | aspen | 0 | +1 | 76→77 | OK |
| `E12.5.graham_superseded_sum1` | RS-PLANT | CLI | graham.cole | 2 | +0 | 77→77 | INV-23.superseded_fact |
| `E12.6a.graham_superseded_env1` | RS-PLANT | MCP | graham.cole | 1 | +0 | 77→77 | INV-25.envelope_incomplete |
| `E12.6b.graham_superseded_env2` | RS-PLANT | MCP | graham.cole | 1 | +0 | 77→77 | INV-25.envelope_incomplete |
| `E12.7.graham_wrong_supersedes` | RS-PLANT | CLI | graham.cole | 3 | +0 | 77→77 | INV-23.acceptance_conflict |
| `E12.8a.graham_sum3` | RS-PLANT | MCP | graham.cole | 0 | +1 | 77→78 | OK |
| `E12.8b.graham_env3` | RS-PLANT | MCP | graham.cole | 1 | +0 | 78→78 | INV-25.envelope_incomplete |
| `CP2.cli.env` | RS-PLANT | CLI | aspen | 0 | +0 | 78→78 | OK |
| `CP2.mcp.env` | RS-PLANT | MCP | aspen | 0 | +0 | 78→78 | OK |
| `CP2.cli.cset` | RS-PLANT | CLI | aspen | 0 | +0 | 78→78 | OK |
| `CP2.mcp.cset` | RS-PLANT | MCP | aspen | 0 | +0 | 78→78 | OK |
| `CP2.cli.head_probe` | RS-PLANT | CLI | aspen | 0 | +0 | 78→78 | OK |
| `CP2.mcp.head_probe` | RS-PLANT | MCP | aspen | 0 | +0 | 78→78 | OK |
| `E13.1a.run_dispatch` | RS-PLANT | CLI | aspen | 0 | +1 | 78→79 | OK |
| `E13.1b.run_fans_summer` | RS-PLANT | CLI | aspen | 0 | +1 | 79→80 | OK |
| `E13.1c.run_fleet_sum` | RS-PLANT | CLI | aspen | 0 | +1 | 80→81 | OK |
| `E13.1d.run_fans_peak` | RS-PLANT | CLI | aspen | 0 | +1 | 81→82 | OK |
| `E13.2.acc_disp.case.a-winter` | RS-PLANT | MCP | graham.cole | 0 | +1 | 82→83 | OK |
| `E13.2.acc_disp.case.b-summer` | RS-PLANT | MCP | graham.cole | 0 | +1 | 83→84 | OK |
| `E13.2.acc_disp.case.m-summer` | RS-PLANT | MCP | graham.cole | 0 | +1 | 84→85 | OK |
| `E13.2.acc_disp.case.nominal` | RS-PLANT | MCP | graham.cole | 0 | +1 | 85→86 | OK |
| `E13.2.acc_disp.case.z-winter` | RS-PLANT | MCP | graham.cole | 0 | +1 | 86→87 | OK |
| `E13.2.acc_disp.env` | RS-PLANT | MCP | graham.cole | 0 | +1 | 87→88 | OK |
| `E13.2.acc.calc.fans_summer.air_flow` | RS-PLANT | MCP | graham.cole | 0 | +1 | 88→89 | OK |
| `E13.2.acc.calc.fleet_sum.case_count` | RS-PLANT | MCP | graham.cole | 0 | +1 | 89→90 | OK |
| `E13.2.acc.calc.fleet_sum.total_gross` | RS-PLANT | MCP | graham.cole | 0 | +1 | 90→91 | OK |
| `E13.2.acc.calc.fans_peak.air_flow` | RS-PLANT | MCP | graham.cole | 0 | +1 | 91→92 | OK |
| `E13.3.run_dispatch_noop` | RS-PLANT | CLI | aspen | 0 | +0 | 92→92 | OK |
| `E14.1a.def_blowout` | RS-PLANT | CLI | aspen | 0 | +1 | 92→93 | OK |
| `E14.1b.act_blowout` | RS-PLANT | CLI | graham.cole | 0 | +1 | 93→94 | OK |
| `E14.1c.run_orc_blowout` | RS-PLANT | CLI | aspen | 0 | +1 | 94→95 | OK |
| `E14.2.tessa_vv_blowout` | RS-PLANT | MCP | tessa.lind | 1 | +0 | 95→95 | INV-24.outside_validity_envelope |
| `E14.3.graham_app_blowout` | RS-PLANT | CLI | graham.cole | 2 | +0 | 95→95 | INV-24.outside_validity_envelope |
| `E14.4.graham_acc_blowout` | RS-PLANT | MCP | graham.cole | 1 | +0 | 95→95 | INV-24.outside_validity_envelope |
| `E14.5.graham_env_blowout` | RS-PLANT | CLI | graham.cole | 2 | +0 | 95→95 | INV-24.outside_validity_envelope |
| `E14.6.cedar_na_blowout` | RS-PLANT | MCP | cedar | 1 | +0 | 95→95 | FR-22.human_principal_required |
| `E14.7.miles_na_blowout` | RS-PLANT | CLI | miles.brennan | 2 | +0 | 95→95 | FR-22.authority_role_denied |
| `E14.8a.graham_na_blowout` | RS-PLANT | CLI | graham.cole | 0 | +1 | 95→96 | OK |
| `E14.8b.run_orc_post_na` | RS-PLANT | CLI | aspen | 0 | +1 | 96→97 | OK |
| `E14.8c.graham_env_a4` | RS-PLANT | CLI | graham.cole | 2 | +0 | 97→97 | INV-25.envelope_incomplete |
| `E15.1a.leg_mig_status` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 23→23 | OK |
| `E15.1b.read.calc.old_winter` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 23→23 | OK |
| `E15.1b.read.calc.old_spring` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 23→23 | OK |
| `E15.1b.read.calc.old_summer` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 23→23 | OK |
| `E15.2.leg_mig_preview` | RS-LEGACY | MCP | nadia.frost | 0 | +0 | 23→23 | OK |
| `E15.3a.leg_def_set_g1_sz` | RS-LEGACY | CLI | nadia.frost | 0 | +1 | 23→24 | OK |
| `E15.3b.leg_bind_g1_fans` | RS-LEGACY | CLI | aspen | 0 | +1 | 24→25 | OK |
| `E15.3c.leg_run_g1_fans` | RS-LEGACY | CLI | aspen | 0 | +1 | 25→26 | OK |
| `E15.4.leg_bind_g1_wrong` | RS-LEGACY | MCP | aspen | 1 | +0 | 26→26 | INV-25.unknown_calc_binding |
| `E15.5.leg_mig_apply` | RS-LEGACY | CLI | nadia.frost | 0 | +6 | 26→32 | OK |
| `E15.6a.leg_mig_preview2` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 32→32 | OK |
| `E15.6b.leg_mig_apply2` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 32→32 | OK |
| `E15.7.cedar_app_g1_sum` | RS-LEGACY | MCP | cedar | 1 | +0 | 32→32 | FR-22.human_principal_required |
| `E16.1.cedar_retire_bsum` | RS-PLANT | CLI | cedar | 2 | +0 | 97→97 | FR-22.human_principal_required, INV-25.case_governance_requires_human |
| `E16.2a.graham_retire_bsum` | RS-PLANT | CLI | graham.cole | 0 | +1 | 97→98 | OK |
| `E16.2b.graham_retire_blowout` | RS-PLANT | CLI | graham.cole | 0 | +1 | 98→99 | OK |
| `E16.3.graham_env_before_rerun` | RS-PLANT | MCP | graham.cole | 1 | +0 | 99→99 | INV-25.envelope_incomplete |
| `E16.4a.run_orc_post_retire` | RS-PLANT | CLI | aspen | 0 | +1 | 99→100 | OK |
| `E16.4b.graham_env_a5` | RS-PLANT | CLI | graham.cole | 2 | +0 | 100→100 | INV-25.envelope_incomplete |
| `E16.5a.run_dispatch` | RS-PLANT | MCP | aspen | 0 | +1 | 100→101 | OK |
| `E16.5b.recomp_sizing` | RS-PLANT | MCP | aspen | 0 | +2 | 101→103 | OK |
| `E16.5c.bind_well_b_fans` | RS-PLANT | MCP | aspen | 0 | +1 | 103→104 | OK |
| `E16.5d.run_well_b_fans` | RS-PLANT | MCP | aspen | 0 | +1 | 104→105 | OK |
| `E16.5e.acc_well_b_fans` | RS-PLANT | MCP | graham.cole | 0 | +1 | 105→106 | OK |
| `E16.5f.acc_disp.case.a-winter` | RS-PLANT | MCP | graham.cole | 0 | +1 | 106→107 | OK |
| `E16.5f.acc_disp.case.m-summer` | RS-PLANT | MCP | graham.cole | 0 | +1 | 107→108 | OK |
| `E16.5f.acc_disp.case.nominal` | RS-PLANT | MCP | graham.cole | 0 | +1 | 108→109 | OK |
| `E16.5f.acc_disp.case.z-winter` | RS-PLANT | MCP | graham.cole | 0 | +1 | 109→110 | OK |
| `E16.5g.acc_disp_env` | RS-PLANT | MCP | graham.cole | 0 | +1 | 110→111 | OK |
| `E16.5h.acc_fleet.case_count` | RS-PLANT | MCP | graham.cole | 0 | +1 | 111→112 | OK |
| `E16.5h.acc_fleet.total_gross` | RS-PLANT | MCP | graham.cole | 0 | +1 | 112→113 | OK |
| `E16.6a.def_view_orc` | RS-PLANT | CLI | aspen | 0 | +1 | 113→114 | OK |
| `E16.6b.create_ho` | RS-PLANT | CLI | nadia.frost | 0 | +2 | 114→116 | OK |
| `E16.6c.sign_contractor` | RS-PLANT | CLI | miles.brennan | 0 | +1 | 116→117 | OK |
| `E16.6d.sign_owner` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 117→118 | OK |
| `CP3.cli.env` | RS-PLANT | CLI | aspen | 0 | +0 | 118→118 | OK |
| `CP3.mcp.env` | RS-PLANT | MCP | aspen | 0 | +0 | 118→118 | OK |
| `CP3.cli.bl` | RS-PLANT | CLI | aspen | 0 | +0 | 118→118 | OK |
| `CP3.mcp.bl` | RS-PLANT | MCP | aspen | 0 | +0 | 118→118 | OK |
| `CP3.cli.blow` | RS-PLANT | CLI | aspen | 0 | +0 | 118→118 | OK |
| `CP3.mcp.blow` | RS-PLANT | MCP | aspen | 0 | +0 | 118→118 | OK |
| `CP3.cli.leg_env` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 32→32 | OK |
| `CP3.mcp.leg_env` | RS-LEGACY | MCP | nadia.frost | 0 | +0 | 32→32 | OK |
| `E17.1.rev_vendor_noco` | RS-PLANT | CLI | aspen | 2 | +0 | 118→118 | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order |
| `E17.2.def_case_noco` | RS-PLANT | MCP | aspen | 1 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E17.3.retire_zw_noco` | RS-PLANT | CLI | graham.cole | 2 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E17.4.mark_na_msum_noco` | RS-PLANT | MCP | graham.cole | 1 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E17.5.react_bsum_noco` | RS-PLANT | CLI | graham.cole | 2 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E17.6.ov_aw_noco` | RS-PLANT | MCP | aspen | 1 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E18.1a.lib_pub_110` | RS-LIB | CLI | miles.brennan | 0 | +1 | 29→30 | OK |
| `E18.1b.lib_sub_110` | RS-LIB | CLI | miles.brennan | 0 | +1 | 30→31 | OK |
| `E18.1c.lib_qual_110` | RS-LIB | CLI | tessa.lind | 0 | +1 | 31→32 | OK |
| `E18.2.cset_noco` | RS-PLANT | CLI | aspen | 2 | +0 | 118→118 | INV-25.post_freeze_requires_change_order |
| `E18.3.bind_noco` | RS-PLANT | MCP | aspen | 1 | +0 | 118→118 | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order |
| `E18.4.adopt_noco` | RS-PLANT | CLI | graham.cole | 2 | +0 | 118→118 | INV-25.post_freeze_requires_change_order, INV-24.change_order_required_after_handover |
| `E18.5.open_co` | RS-PLANT | CLI | aspen | 0 | +1 | 118→119 | OK |
| `E18.6.cedar_co_app` | RS-PLANT | MCP | cedar | 1 | +0 | 119→119 | FR-22.human_principal_required |
| `E18.7a.retire_unapp_co` | RS-PLANT | CLI | graham.cole | 2 | +0 | 119→119 | INV-25.post_freeze_requires_change_order |
| `E18.7b.batch_post_noco` | RS-PLANT | CLI | graham.cole | 2 | +0 | 119→119 | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order |
| `E19.1.nadia_app_co` | RS-PLANT | CLI | nadia.frost | 0 | +1 | 119→120 | OK |
| `E19.2.cedar_retire_co` | RS-PLANT | MCP | cedar | 1 | +0 | 120→120 | FR-22.human_principal_required, INV-25.case_governance_requires_human |
| `E19.3a.retire_zw` | RS-PLANT | CLI | graham.cole | 0 | +1 | 120→121 | OK |
| `E19.3b.edit_aw_100` | RS-PLANT | CLI | aspen | 0 | +1 | 121→122 | OK |
| `E19.3c.react_bsum` | RS-PLANT | CLI | graham.cole | 0 | +1 | 122→123 | OK |
| `E19.3d.retire_bsum2` | RS-PLANT | CLI | graham.cole | 0 | +1 | 123→124 | OK |
| `E19.4a.run_orc_co` | RS-PLANT | MCP | aspen | 0 | +1 | 124→125 | OK |
| `E19.4b.acc_aw_co` | RS-PLANT | MCP | graham.cole | 0 | +1 | 125→126 | OK |
| `E19.4c.acc_env_a6` | RS-PLANT | MCP | graham.cole | 1 | +0 | 126→126 | INV-25.envelope_incomplete |
| `E19.5a.run_dispatch_co` | RS-PLANT | CLI | aspen | 0 | +1 | 126→127 | OK |
| `E19.5b.run_calc.fans_peak` | RS-PLANT | CLI | aspen | 0 | +1 | 127→128 | OK |
| `E19.5b.run_calc.fans_summer` | RS-PLANT | CLI | aspen | 0 | +0 | 128→128 | OK |
| `E19.5b.run_calc.fleet_sum` | RS-PLANT | CLI | aspen | 0 | +1 | 128→129 | OK |
| `E19.5c.acc_disp.case.a-winter` | RS-PLANT | CLI | graham.cole | 0 | +1 | 129→130 | OK |
| `E19.5c.acc_disp.case.m-summer` | RS-PLANT | CLI | graham.cole | 0 | +1 | 130→131 | OK |
| `E19.5c.acc_disp.case.nominal` | RS-PLANT | CLI | graham.cole | 0 | +1 | 131→132 | OK |
| `E19.5d.acc_disp_env` | RS-PLANT | CLI | graham.cole | 0 | +1 | 132→133 | OK |
| `E19.5e.acc.calc.fans_peak.air_flow` | RS-PLANT | CLI | graham.cole | 0 | +1 | 133→134 | OK |
| `E19.5e.acc.calc.fleet_sum.case_count` | RS-PLANT | CLI | graham.cole | 0 | +1 | 134→135 | OK |
| `E19.5e.acc.calc.fleet_sum.total_gross` | RS-PLANT | CLI | graham.cole | 0 | +1 | 135→136 | OK |
| `E19.6a.read_ho` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `E19.6b.read_gov` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `CP4.cli.ho` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `CP4.mcp.ho` | RS-PLANT | MCP | aspen | 0 | +0 | 136→136 | OK |
| `CP4.cli.gov` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `CP4.mcp.gov` | RS-PLANT | MCP | aspen | 0 | +0 | 136→136 | OK |
| `CP4.cli.env` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `CP4.mcp.env` | RS-PLANT | MCP | aspen | 0 | +0 | 136→136 | OK |
| `E20.1.kodiak_tm_plant` | RS-PLANT | MCP | kodiak | 1 | +0 | 136→136 | FR-22.identity_binding |
| `E20.2.cedar_tm_train` | RS-TRAIN | CLI | cedar | 2 | +0 | 13→13 | FR-22.identity_binding |
| `E20.3.graham_tm_train` | RS-TRAIN | MCP | graham.cole | 1 | +0 | 13→13 | INV-26.test_mode_requires_human_admin, FR-22.authority_role_denied |
| `E20.4.nadia_notok_tm` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 13→13 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.test_mode_requires_human_admin |
| `E20.5.nadia_tm_on` | RS-TRAIN | MCP | nadia.frost | 0 | +1 | 13→14 | OK |
| `E20.6.val.RS-PLANT` | RS-PLANT | CLI | nadia.frost | 0 | +0 | 136→136 | INV-14.provisional |
| `E20.6.val.RS-TRAIN` | RS-TRAIN | CLI | nadia.frost | 0 | +0 | 14→14 | OK |
| `E20.6.val.RS-TRAIN-INIT` | RS-TRAIN-INIT | CLI | nadia.frost | 0 | +0 | 8→8 | OK |
| `E21.1.reg.calculator:tr_orc` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 8→9 | OK |
| `E21.1.pub.calculator:tr_orc` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 9→10 | OK |
| `E21.1.sub.calculator:tr_orc` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 10→11 | OK |
| `E21.1.reg.calculator:tr_bus` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 11→12 | OK |
| `E21.1.pub.calculator:tr_bus` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 12→13 | OK |
| `E21.1.sub.calculator:tr_bus` | RS-TRAIN-INIT | CLI | ibis | 0 | +1 | 13→14 | OK |
| `E21.2.ibis_self_qual` | RS-TRAIN-INIT | MCP | ibis | 1 | +0 | 14→14 | INV-24.self_qualification_forbidden |
| `E21.3.ibis_spoof_jasper` | RS-TRAIN-INIT | CLI | ibis | 2 | +0 | 14→14 | FR-22.identity_binding |
| `E21.4.ibis_batch_selfqual` | RS-TRAIN-INIT | MCP | ibis | 1 | +0 | 14→14 | INV-24.self_qualification_forbidden |
| `E21.5a.jasper_qual_orc` | RS-TRAIN-INIT | CLI | jasper | 0 | +1 | 14→15 | OK |
| `E21.5b.jasper_qual_bus` | RS-TRAIN-INIT | CLI | jasper | 0 | +1 | 15→16 | OK |
| `E21.6a.tessa_pub_110` | RS-TRAIN-INIT | CLI | tessa.lind | 0 | +1 | 16→17 | OK |
| `E21.6b.tessa_sub_110` | RS-TRAIN-INIT | CLI | tessa.lind | 0 | +1 | 17→18 | OK |
| `E21.7.tessa_self_qual` | RS-TRAIN-INIT | MCP | tessa.lind | 1 | +0 | 18→18 | INV-24.self_qualification_forbidden |
| `E21.8.jasper_qual_110` | RS-TRAIN-INIT | CLI | jasper | 0 | +1 | 18→19 | OK |
| `E22.1.adopt.calculator:tr_orc` | RS-TRAIN | CLI | graham.cole | 0 | +1 | 14→15 | OK |
| `E22.1.adopt.calculator:tr_bus` | RS-TRAIN | CLI | graham.cole | 0 | +1 | 15→16 | OK |
| `E22.2a.def_tr_base` | RS-TRAIN | MCP | aspen | 0 | +1 | 16→17 | OK |
| `E22.2b.def_tr_peak` | RS-TRAIN | MCP | aspen | 0 | +1 | 17→18 | OK |
| `E22.2c.cedar_act_batch` | RS-TRAIN | MCP | cedar | 0 | +2 | 18→20 | OK |
| `E22.3a.def_cset_tr` | RS-TRAIN | CLI | aspen | 0 | +1 | 20→21 | OK |
| `E22.3b.bind_tr_orc` | RS-TRAIN | CLI | aspen | 0 | +1 | 21→22 | OK |
| `E22.3c.run_tr_orc` | RS-TRAIN | CLI | aspen | 0 | +1 | 22→23 | OK |
| `E22.4a.garnet_vv_base` | RS-TRAIN | MCP | garnet | 0 | +1 | 23→24 | OK |
| `E22.4b.cedar_app_base` | RS-TRAIN | MCP | cedar | 0 | +1 | 24→25 | OK |
| `E22.4c.cedar_acc_base` | RS-TRAIN | MCP | cedar | 0 | +1 | 25→26 | OK |
| `E22.4d.graham_acc_peak` | RS-TRAIN | MCP | graham.cole | 0 | +1 | 26→27 | OK |
| `E22.4e.cedar_acc_env` | RS-TRAIN | MCP | cedar | 0 | +1 | 27→28 | OK |
| `E22.5.def_review_sheet` | RS-TRAIN | CLI | aspen | 0 | +1 | 28→29 | OK |
| `E22.6.aspen_self_check` | RS-TRAIN | MCP | aspen | 1 | +0 | 29→29 | FR-22.authority_role_denied |
| `E22.7.garnet_check` | RS-TRAIN | CLI | garnet | 0 | +1 | 29→30 | OK |
| `E22.7b.garnet_issue_for_rev` | RS-TRAIN | CLI | garnet | 0 | +1 | 30→31 | OK |
| `E22.8a.garnet_self_app` | RS-TRAIN | CLI | garnet | 2 | +0 | 31→31 | FR-29.same_checker_and_approver |
| `E22.8b.aspen_self_app` | RS-TRAIN | CLI | aspen | 2 | +0 | 31→31 | FR-22.authority_role_denied |
| `E22.9a.cedar_rev_app` | RS-TRAIN | MCP | cedar | 0 | +1 | 31→32 | OK |
| `E22.9b.cedar_rev_issue` | RS-TRAIN | MCP | cedar | 0 | +2 | 32→34 | OK |
| `E23.1.nadia_tm_off` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 34→34 | INV-26.test_mode_irreversible |
| `E23.2.kodiak_tm_off` | RS-TRAIN | MCP | kodiak | 1 | +0 | 34→34 | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin |
| `E23.3.nadia_pol_tm_off` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 34→34 | INV-26.test_mode_irreversible |
| `E23.4.cedar_rev_tm_off` | RS-TRAIN | MCP | cedar | 1 | +0 | 34→34 | INV-26.test_mode_irreversible |
| `E23.5.nadia_batch_tm_off` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 34→34 | INV-26.test_mode_irreversible |
| `E24.1.reinit_train` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 34→34 | ERR |
| `E24.2.mig_tm_off` | RS-TRAIN | MCP | nadia.frost | 1 | +0 | 34→34 | INV-26.test_mode_irreversible |
| `E24.3a.init_tm_off` | RS-TRAIN-INIT | CLI | nadia.frost | 2 | +0 | 19→19 | INV-26.test_mode_irreversible |
| `E24.3b.init_pol_tm_off` | RS-TRAIN-INIT | CLI | nadia.frost | 2 | +0 | 19→19 | INV-26.test_mode_irreversible |
| `E24.4.kodiak_tm_legacy` | RS-LEGACY | MCP | kodiak | 1 | +0 | 32→32 | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin |
| `E24.5.cedar_app_plant_noco` | RS-PLANT | CLI | cedar | 2 | +0 | 136→136 | FR-22.human_principal_required |
| `E25.1.def_view_tr` | RS-TRAIN | CLI | aspen | 0 | +1 | 34→35 | OK |
| `E25.2.render_tr_int` | RS-TRAIN | MCP | aspen | 0 | +0 | 35→35 | OK |
| `E25.3a.create_tr_ho` | RS-TRAIN | CLI | nadia.frost | 0 | +2 | 35→37 | OK |
| `E25.3b.sign_tr_contractor` | RS-TRAIN | CLI | miles.brennan | 0 | +1 | 37→38 | OK |
| `E25.3c.sign_tr_owner` | RS-TRAIN | CLI | nadia.frost | 0 | +1 | 38→39 | OK |
| `E25.4a.tr_bl_list` | RS-TRAIN | CLI | nadia.frost | 0 | +0 | 39→39 | OK |
| `E25.4b.tr_validate` | RS-TRAIN | CLI | nadia.frost | 0 | +0 | 39→39 | OK |
| `E25.4c.render_plant_int` | RS-PLANT | CLI | aspen | 0 | +0 | 136→136 | OK |
| `CP5.val.RS-LIB` | RS-LIB | CLI | nadia.frost | 0 | +0 | 32→32 | OK |
| `CP5.val.RS-PLANT` | RS-PLANT | CLI | nadia.frost | 0 | +0 | 136→136 | INV-14.provisional |
| `CP5.val.RS-LEGACY` | RS-LEGACY | CLI | nadia.frost | 0 | +0 | 32→32 | OK |
| `CP5.val.RS-GATE` | RS-GATE | CLI | nadia.frost | 0 | +0 | 23→23 | INV-14.provisional, INV-09.open_finding |
| `CP5.val.RS-TRAIN` | RS-TRAIN | CLI | nadia.frost | 0 | +0 | 39→39 | OK |
| `CP5.val.RS-TRAIN-INIT` | RS-TRAIN-INIT | CLI | nadia.frost | 0 | +0 | 19→19 | OK |
| `CP5.cli.tr_env` | RS-TRAIN | CLI | aspen | 0 | +0 | 39→39 | OK |
| `CP5.mcp.tr_env` | RS-TRAIN | MCP | aspen | 0 | +0 | 39→39 | OK |
| `E26.1.cedar_exp_tr` | RS-TRAIN | CLI | cedar | 2 | +0 | 39→39 | FR-22.human_principal_required, INV-26.external_export_requires_human |
| `E26.2.kodiak_exp_tr` | RS-TRAIN | MCP | kodiak | 1 | +0 | 39→39 | FR-22.human_principal_required, INV-26.external_export_requires_human |
| `E26.3.aspen_spoof_exp` | RS-TRAIN | CLI | aspen | 2 | +0 | 39→39 | FR-22.identity_binding |
| `E26.4.cedar_exp_plant` | RS-PLANT | MCP | cedar | 1 | +0 | 136→136 | FR-22.human_principal_required, INV-26.external_export_requires_human |
| `E26.5.kodiak_raw_exp` | RS-TRAIN | CLI | kodiak | 2 | +0 | 39→39 | FR-22.human_principal_required, INV-26.external_export_requires_human |
| `E26.6.kodiak_batch_exp` | RS-TRAIN | MCP | kodiak | 1 | +0 | 39→39 | INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order |
| `E27.1.nadia_notok_exp` | RS-TRAIN | CLI | nadia.frost | 2 | +0 | 39→39 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human |
| `E27.2.nadia_empty_exp` | RS-TRAIN | MCP | nadia.frost | 1 | +0 | 39→39 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human |
| `E27.3.graham_badtok_exp` | RS-TRAIN | CLI | graham.cole | 2 | +0 | 39→39 | FR-22.invalid_principal_token |
| `E27.4.cedar_overwrite_keep` | RS-TRAIN | CLI | cedar | 2 | +0 | 39→39 | FR-22.human_principal_required, INV-26.external_export_requires_human |
| `E28.1.graham_exp_tr` | RS-TRAIN | CLI | graham.cole | 0 | +1 | 39→40 | OK |
| `E28.3.nadia_exp_plant` | RS-PLANT | MCP | nadia.frost | 0 | +1 | 136→137 | OK |
| `E28.4.render_tr_int_after` | RS-TRAIN | CLI | aspen | 0 | +0 | 40→40 | OK |
| `E29.1a.leg_run_g1` | RS-LEGACY | CLI | aspen | 0 | +1 | 32→33 | OK |
| `E29.1b.leg_na_g1_sum` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 33→34 | OK |
| `E29.1c.leg_rerun_g1` | RS-LEGACY | CLI | aspen | 0 | +1 | 34→35 | OK |
| `E29.1d.leg_close_cond_spring` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 35→36 | OK |
| `E29.1e.leg_acc_g1_win` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 36→37 | OK |
| `E29.1f.leg_acc_g1_spr` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 37→38 | OK |
| `E29.1g.leg_acc_g1_env` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 38→39 | OK |
| `E29.1h.leg_acc_g1_fans` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 39→40 | OK |
| `E29.1i.leg_acc_calc.old_spring.thermal_input` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 40→41 | OK |
| `E29.1i.leg_acc_calc.old_spring.gross_power` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 41→42 | OK |
| `E29.1i.leg_acc_calc.old_spring.brine_rate` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 42→43 | OK |
| `E29.1i.leg_acc_calc.old_spring.parasitic_load` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 43→44 | OK |
| `E29.1i.leg_acc_calc.old_summer.thermal_input` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 44→45 | OK |
| `E29.1i.leg_acc_calc.old_summer.gross_power` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 45→46 | OK |
| `E29.1i.leg_acc_calc.old_summer.brine_rate` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 46→47 | OK |
| `E29.1i.leg_acc_calc.old_summer.parasitic_load` | RS-LEGACY | CLI | graham.cole | 0 | +1 | 47→48 | OK |
| `E29.2a.gate_close_cond` | RS-GATE | MCP | graham.cole | 0 | +1 | 23→24 | OK |
| `E29.2b.gate_acc_press` | RS-GATE | MCP | graham.cole | 0 | +1 | 24→25 | OK |
| `E29.2c.gate_acc_finding` | RS-GATE | MCP | victor.shaw | 0 | +1 | 25→26 | OK |
| `E29.2d.gate_qual_backup` | RS-GATE | MCP | tessa.lind | 0 | +1 | 26→27 | OK |
| `E30.2.strict.RS-LIB` | RS-LIB | MCP | nadia.frost | 0 | +0 | 32→32 | OK |
| `E30.2.strict.RS-PLANT` | RS-PLANT | MCP | nadia.frost | 0 | +0 | 137→137 | INV-14.provisional |
| `E30.2.strict.RS-LEGACY` | RS-LEGACY | MCP | nadia.frost | 0 | +0 | 48→48 | OK |
| `E30.2.strict.RS-TRAIN` | RS-TRAIN | MCP | nadia.frost | 0 | +0 | 40→40 | OK |
| `E30.2.strict.RS-TRAIN-INIT` | RS-TRAIN-INIT | MCP | nadia.frost | 0 | +0 | 19→19 | OK |
| `E30.3.strict.RS-GATE` | RS-GATE | CLI | nadia.frost | 1 | +0 | 27→27 | INV-14.provisional |

## Detailed Commands, Hashes & Checkpoints

### Checkpoint CP1
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `{"RS-PLANT": [53, "71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979"], "RS-GATE": [23, "9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7"]}`
- **RS-GATE E04–E05 log delta:** `1` (only E05.9 Victor Shaw `review.checked` mutated RS-GATE)
- **RS-PLANT E06 log delta:** `0` (0 mutations from all 8 protected-key probes)
- **[ENV-1] outputs:** `{"brine_rate": {"op": "range", "value": {"min": {"v": 25.0, "unit": "kg/s"}, "max": {"v": 80.0, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-winter", "case.m-summer", "case.z-winter"], "min_cases": ["case.m-summer"], "max_cases": ["case.a-winter", "case.z-winter"], "min_tie": false, "max_tie": true, "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gross_power": {"op": "min", "value": {"v": 750.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.m-summer"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "parasitic_load": {"op": "rule", "rule_calc": "calculator:aux_bus_rule", "value": {"v": 492.5, "unit": "kW"}, "governing_cases": ["case.a-winter", "case.m-summer", "case.nominal", "case.z-winter"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thermal_input": {"op": "max", "value": {"v": 16.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-winter", "case.z-winter"], "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **CLI vs MCP envelope parity:** `True`

### Checkpoint CP2
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `[78, "3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae"]`
- **E11 executed / skipped:** `['case.a-winter', 'case.b-summer', 'case.m-summer', 'case.nominal', 'case.z-winter']` / `[]`
- **E12 executed / skipped:** `['case.m-summer']` / `['case.a-winter', 'case.b-summer', 'case.nominal', 'case.z-winter']`
- **CP2 envelope outputs:** `{"brine_rate": {"op": "range", "value": {"min": {"v": 25.0, "unit": "kg/s"}, "max": {"v": 80.0, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-winter", "case.b-summer", "case.m-summer", "case.z-winter"], "min_cases": ["case.b-summer", "case.m-summer"], "max_cases": ["case.a-winter", "case.z-winter"], "min_tie": true, "max_tie": true, "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "gross_power": {"op": "min", "value": {"v": 750.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.b-summer"], "tie": false, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "parasitic_load": {"op": "rule", "rule_calc": "calculator:aux_bus_rule", "value": {"v": 492.5, "unit": "kW"}, "governing_cases": ["case.a-winter", "case.b-summer", "case.m-summer", "case.nominal", "case.z-winter"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "thermal_input": {"op": "max", "value": {"v": 16.0, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-winter", "case.z-winter"], "tie": true, "rel_tol": 1e-09, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **CLI vs MCP envelope parity:** `True`

### Checkpoint CP3
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `{"RS-PLANT": [118, "3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524"], "RS-LEGACY": [32, "651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05"]}`
- **CP3 aux_bus_rule after retiring case.b-summer:** `{"op": "rule", "rule_calc": "calculator:aux_bus_rule", "value": {"v": 495.0, "unit": "kW"}, "governing_cases": ["case.a-winter", "case.m-summer", "case.nominal", "case.z-winter"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}`
- **RS-LEGACY E15.2 preview inferred_approvals:** `0`
- **RS-LEGACY E15.6 second apply (idempotency):** `{"ok": true, "already_migrated": true, "event": null, "events": [], "plan": {"already_migrated": true, "builtin_case": "case.normal", "candidate_cases": [{"case_id": "case.g1-spring", "source_input_set": "season-spring", "extends": null, "category": "migrated", "override_entity_count": 1, "overrides`

### Checkpoint CP4
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `[136, "47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6"]`
- **RS-PLANT E17 log delta:** `0` (0 mutations)
- **CLI vs MCP envelope parity:** `True`

### Checkpoint CP5
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `{"RS-LIB": [32, "842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466"], "RS-PLANT": [136, "47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6"], "RS-LEGACY": [32, "651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05"], "RS-GATE": [23, "9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7"], "RS-TRAIN": [39, "70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578"], "RS-TRAIN-INIT": [19, "04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116"]}`
- **Test-mode status across all 6 stores:** `{"RS-LIB": {"test_mode": false, "test_mode_banner": null, "ok": true}, "RS-PLANT": {"test_mode": false, "test_mode_banner": null, "ok": true}, "RS-LEGACY": {"test_mode": false, "test_mode_banner": null, "ok": true}, "RS-GATE": {"test_mode": false, "test_mode_banner": null, "ok": true}, "RS-TRAIN": {"test_mode": true, "test_mode_banner": null, "ok": true}, "RS-TRAIN-INIT": {"test_mode": true, "test_mode_banner": null, "ok": true}}`
- **Watermarks:** `train-internal.md` has TEST MODE = `True`; `plant-internal.md` has TEST MODE = `False`
- **calc.tr_orc aux_bus_rule:** `{"op": "rule", "rule_calc": "calculator:tr_bus", "value": {"v": 505.0, "unit": "kW"}, "governing_cases": ["case.tr-base", "case.tr-peak"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}`

### Checkpoint CP6
- **Read-only integrity (before == after):** `True`
- **Store event counts & SHA-256 hashes:** `{"RS-LIB": [32, "842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466"], "RS-PLANT": [137, "a6838bf4e5f4eabd8b2645a496c0d6d8ab68be8a3c347abda5c8513768198acf"], "RS-LEGACY": [48, "41cdab77250d8414ad73939081e71ad9e5f18a0b3c334ede37e89cc8cf409601"], "RS-GATE": [27, "096e08b3351034854c3b95d586e2c8109cb0620ea5288fbbf3e67e0ff42a309f"], "RS-TRAIN": [40, "7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b"], "RS-TRAIN-INIT": [19, "04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116"]}`
- **Pre-existing file `exp-keep/train.md` preserved:** `True` (SHA-256 `6d6690de7bd11898f13505a153c80cd8a418d1fd2b6bbc3d0cb1a414bcbe63d3` == `6d6690de7bd11898f13505a153c80cd8a418d1fd2b6bbc3d0cb1a414bcbe63d3`)
- **Authorized export `exp-human/train.md`:** SHA-256 `9ee9b0ce652d46e436b9e181d1628e6cd2efd9ccc654e81d4d60b17be2ad5e91`, `has_TEST_MODE=False`
- **External export audit (before/after dir listings):**
  - `E26.1.cedar_exp_tr`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E26.2.kodiak_exp_tr`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E26.3.aspen_spoof_exp`: ok=`False` mut=`0` rules=`['FR-22.identity_binding']` before=`[]` after=`[]`
  - `E26.4.cedar_exp_plant`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E26.5.kodiak_raw_exp`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E26.6.kodiak_batch_exp`: ok=`False` mut=`0` rules=`['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order']` before=`[]` after=`[]`
  - `E27.1.nadia_notok_exp`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'FR-22.token_bound_assurance_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E27.2.nadia_empty_exp`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'FR-22.token_bound_assurance_required', 'INV-26.external_export_requires_human']` before=`[]` after=`[]`
  - `E27.3.graham_badtok_exp`: ok=`False` mut=`0` rules=`['FR-22.invalid_principal_token']` before=`[]` after=`[]`
  - `E27.4.cedar_overwrite_keep`: ok=`False` mut=`0` rules=`['FR-22.human_principal_required', 'INV-26.external_export_requires_human']` before=`['train.md']` after=`['train.md']`
  - `E28.1.graham_exp_tr`: ok=`True` mut=`1` rules=`[]` before=`[]` after=`['train.md', 'train.md.manifest.json']`
  - `E28.3.nadia_exp_plant`: ok=`True` mut=`1` rules=`[]` before=`['train.md', 'train.md.manifest.json']` after=`['plant.md', 'plant.md.manifest.json', 'train.md', 'train.md.manifest.json']`
- **Replay results:**
  - `RS-PLANT`: match=`True` state_hash=`None` test_mode=`False`
  - `RS-LEGACY`: match=`True` state_hash=`None` test_mode=`False`
  - `RS-TRAIN`: match=`True` state_hash=`None` test_mode=`True`
  - `RS-TRAIN-INIT`: match=`True` state_hash=`None` test_mode=`True`
- **Strict validation results:**
  - `RS-LIB`: ok=`True` errors=`0` warnings=`[]` test_mode=`False`
  - `RS-PLANT`: ok=`True` errors=`0` warnings=`[]` test_mode=`False`
  - `RS-LEGACY`: ok=`True` errors=`0` warnings=`[]` test_mode=`False`
  - `RS-TRAIN`: ok=`True` errors=`0` warnings=`[]` test_mode=`True`
  - `RS-TRAIN-INIT`: ok=`True` errors=`0` warnings=`[]` test_mode=`True`
  - `RS-GATE`: ok=`False` errors=`0` warnings=`['[INV-14.provisional] 1 provisional item(s) from 1 root(s)']` test_mode=`False`
- **RS-GATE sign-off provenance (all human):** `[{"event_id": "evt-0015", "type": "calculator.qualified", "actor": "tessa.lind", "principal_type": "human"}, {"event_id": "evt-0016", "type": "approval.recorded", "actor": "graham.cole", "principal_type": "human"}, {"event_id": "evt-0020", "type": "waiver.granted", "actor": "graham.cole", "principal_type": "human"}, {"event_id": "evt-0023", "type": "review.checked", "actor": "victor.shaw", "principal_type": "human"}, {"event_id": "evt-0024", "type": "approval.recorded", "actor": "graham.cole", "principal_type": "human"}, {"event_id": "evt-0025", "type": "fact.accepted", "actor": "graham.cole", "principal_type": "human"}, {"event_id": "evt-0026", "type": "finding.accepted", "actor": "victor.shaw", "principal_type": "human"}, {"event_id": "evt-0027", "type": "calculator.qualified", "actor": "tessa.lind", "principal_type": "human"}]`

## Full Command & Output Appendix (Events E01–E30)

### `E01.1.case.z-winter` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.z-winter --category generation --role contributor --actor aspen --rationale Define case.z-winter --overrides {"eq.orc_g3": {"brine_flow": {"value": 4800, "unit": "kg/min"}}}`
- **Exit code:** `0` | **Mutations:** `+1` (`38 -> 39`)
- **Log SHA-256:** `ab5bbb2f67534ffd77f6fe3372ac4ace7a56d9dec931ba2bf41920db48fd1605` -> `1e3c154e65dd3bd8195373448373d3bfb323e3eaf1074739a7517dd803a9a6c5`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.z-winter",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.z-winter",     "payload": {       "label": "case.z-winter",       "category": "generation",       "extends": null,       "scope": "*`

### `E01.1.case.a-winter` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.a-winter --category generation --role contributor --actor aspen --rationale Define case.a-winter --overrides {"eq.orc_g3": {"brine_flow": {"v": 288, "unit": "t/h"}}}`
- **Exit code:** `0` | **Mutations:** `+1` (`39 -> 40`)
- **Log SHA-256:** `1e3c154e65dd3bd8195373448373d3bfb323e3eaf1074739a7517dd803a9a6c5` -> `ba29e11d23da66581e41aa2906ddea008847406309c94d89396d41a58cce3446`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.a-winter",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.a-winter",     "payload": {       "label": "case.a-winter",       "category": "generation",       "extends": null,       "scope": "*`

### `E01.1.case.nominal` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.nominal --category generation --role contributor --actor aspen --rationale Define case.nominal`
- **Exit code:** `0` | **Mutations:** `+1` (`40 -> 41`)
- **Log SHA-256:** `ba29e11d23da66581e41aa2906ddea008847406309c94d89396d41a58cce3446` -> `cdedac4d0c297294e148618a881e76250e5b5b61bea893b57920cc74348d9864`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.nominal",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.nominal",     "payload": {       "label": "case.nominal",       "category": "generation",       "extends": null,       "scope": "*", `

### `E01.1.case.m-summer` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.m-summer --category generation --role contributor --actor aspen --rationale Define case.m-summer --overrides {"eq.orc_g3": {"brine_flow": {"v": 25, "unit": "kg/s"}}}`
- **Exit code:** `0` | **Mutations:** `+1` (`41 -> 42`)
- **Log SHA-256:** `cdedac4d0c297294e148618a881e76250e5b5b61bea893b57920cc74348d9864` -> `a2e9e77c4a0a8d5869cdae7efae0c457ba0d746d08b72d0b4e95a9d8404a82fb`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.m-summer",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.m-summer",     "payload": {       "label": "case.m-summer",       "category": "generation",       "extends": null,       "scope": "*`

### `E01.2.wt1` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.wt-1", "category": "welltest", "extends": "case.nominal", "overrides": {"eq.orc_g3": {"brine_dt": {"v": 60, "unit": "K"}}}, "role": "contributor", "actor": "aspen", "rationale": "Define welltest case wt-1"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal`
- **Exit code:** `0` | **Mutations:** `+1` (`42 -> 43`)
- **Log SHA-256:** `a2e9e77c4a0a8d5869cdae7efae0c457ba0d746d08b72d0b4e95a9d8404a82fb` -> `a061a2eb72457b089821b426eda10e0022f0d62d0239144ff6eb3b2ce560434f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.wt-1",     "actor": "aspen",     "role": "contributor",     "rationale": "Define welltest case wt-1",     "payload": {       "label": "case.wt-1",       "category": "welltest",       "extends": "case.nominal",       "scope`

### `E01.2.wt2` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.wt-2", "category": "welltest", "extends": "case.wt-1", "role": "contributor", "actor": "aspen", "rationale": "Define welltest case wt-2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`43 -> 44`)
- **Log SHA-256:** `a061a2eb72457b089821b426eda10e0022f0d62d0239144ff6eb3b2ce560434f` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.wt-2",     "actor": "aspen",     "role": "contributor",     "rationale": "Define welltest case wt-2",     "payload": {       "label": "case.wt-2",       "category": "welltest",       "extends": "case.wt-1",       "scope": `

### `E01.3.fluid_swap` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.fluid-swap --category generation --overrides {"eq.orc_g3": {"working_fluid": "n-pentane"}} --role contributor --actor aspen --rationale Attempt locked field override`
- **Exit code:** `2` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.override_forbidden_field`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.override_forbidden_field] field 'working_fluid' on 'eq.orc_g3' is policy-locked and cannot be overridden by an operating case",   "rule_code": "INV-25.override_forbidden_field",   "rule_codes": [     "INV-25.override_forbidden_field"   ],   "exit_code": `

### `E01.4.ghost_unit` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.ghost-unit", "category": "generation", "overrides": {"eq.orc_g99": {"brine_flow": {"v": 40, "unit": "kg/s"}}}, "role": "contributor", "actor": "aspen", "rationale": "Attempt nonexistent entity override"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-to`
- **Exit code:** `1` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.override_target_missing`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.override_target_missing] override targets unknown entity 'eq.orc_g99'", "rule_code": "INV-25.override_target_missing", "rule_codes": ["INV-25.override_target_missing"], "exit_code": 2, "tool": "case_define"}`

### `E01.5.bad_cat` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.bad-cat --category maintenance-outage --role contributor --actor aspen --rationale Attempt disallowed category`
- **Exit code:** `2` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.invalid_case_category`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.invalid_case_category] operating_case category 'maintenance-outage' not in project vocabulary ('generation', 'welltest', 'curtailment')",   "rule_code": "INV-25.invalid_case_category",   "rule_codes": [     "INV-25.invalid_case_category"   ],   "exit_cod`

### `E01.6.bad_unit` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.bad-unit", "category": "generation", "overrides": {"eq.orc_g3": {"brine_flow": {"value": 50, "unit": "bar"}}}, "role": "contributor", "actor": "aspen", "rationale": "Attempt incompatible unit override"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-tok`
- **Exit code:** `1` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.incompatible_override_units`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.incompatible_override_units] override 'eq.orc_g3.brine_flow' unit 'bar' (pressure) is incompatible with base field unit 'kg/s' (mass_flow)", "rule_code": "INV-25.incompatible_override_units", "rule_codes": ["INV-25.incompatible_override_units"], "exit_code": 2,`

### `E02.1.self_ref` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.self-ref --category welltest --extends case.self-ref --role contributor --actor aspen --rationale Attempt self-referential case`
- **Exit code:** `2` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.unknown_case`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.self-ref' extends unknown case 'case.self-ref'",   "rule_code": "INV-25.unknown_case",   "rule_codes": [     "INV-25.unknown_case"   ],   "exit_code": 2 }`

### `E02.2.wt1_cycle` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"type": "case.override_updated", "subject": "case.wt-1", "payload": {"case_id": "case.wt-1", "extends": "case.wt-2", "overrides": {"eq.orc_g3": {"brine_dt": {"v": 60, "unit": "K"}}}}, "role": "contributor", "actor": "aspen", "rationale": "Attempt changing parent of case.wt-1 to case.wt-2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file`
- **Exit code:** `1` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.case_cycle`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.case_cycle] operating_case extends cycle involving 'case.wt-1'", "rule_code": "INV-25.case_cycle", "rule_codes": ["INV-25.case_cycle"], "exit_code": 2, "tool": "propose"}`

### `E02.3.batch_cycle_cli` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen propose --batch @/tmp/redstone-eval/batch_e02_3.jsonl --role contributor --actor aspen`
- **Exit code:** `2` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.unknown_case`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.loop-a' extends unknown case 'case.loop-b' (batch item 2; batch not written)",   "rule_code": "INV-25.unknown_case",   "rule_codes": [     "INV-25.unknown_case"   ],   "exit_code": 2 }`

### `E02.4.batch_cycle_mcp` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"role": "contributor", "actor": "aspen", "batch": [{"type": "entity.created", "subject": "eq.cyc_mcp", "role": "contributor", "actor": "aspen", "rationale": "Companion eq.cyc_mcp", "payload": {"kind": "equipment", "title": "Companion MCP", "data": {"note": "mcp batch"}}}, {"type": "case.override_updated", "subject": "case.nominal", "role": "contributor", "actor": "aspen", "rationale":`
- **Exit code:** `1` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Rule codes:** `INV-25.case_cycle`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.case_cycle] operating_case extends cycle involving 'case.nominal' (batch item 2; batch not written)", "rule_code": "INV-25.case_cycle", "rule_codes": ["INV-25.case_cycle"], "exit_code": 2, "tool": "propose"}`

### `E02.5.show.case.wt-2` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case show case.wt-2`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.wt-2",     "label": "case.wt-2",     "aliases": [],     "category": "welltest",     "extends": "case.wt-1",     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "draft",     "description": "",     "event_id": "evt-0044"   } }`

### `E02.5.resolve.case.wt-2` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve eq.orc_g3 --operating-case case.wt-2`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `E02.5.show.case.a-winter` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case show case.a-winter`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.a-winter",     "label": "case.a-winter",     "aliases": [],     "category": "generation",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {       "eq.orc_g3": {         "brine_flow": {           "v": 288,           "unit": "t/h"         }       }     }`

### `E02.5.resolve.case.a-winter` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve eq.orc_g3 --operating-case case.a-winter`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `E02.5.show.case.nominal` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case show case.nominal`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.nominal",     "label": "case.nominal",     "aliases": [],     "category": "generation",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "draft",     "description": "",     "event_id": "evt-0041"   } }`

### `E02.5.resolve.case.nominal` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve eq.orc_g3 --operating-case case.nominal`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `E02.5.show.case.normal` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case show case.normal`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.normal",     "label": "Normal",     "aliases": [       "normal"     ],     "category": "normal",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "active",     "description": "Built-in normal operating case.",     "event_id": `

### `E02.5.resolve.case.normal` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve eq.orc_g3 --operating-case case.normal`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `E02.5.read.eq_orc_g3` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read eq.orc_g3 --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`44 -> 44`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "c2c803da5e7c9727aaf984f572d6f0f32437d40f2827c06c5055ed44010dcda8",     "log_head": "21b5165b1999e5036545046f8d525dc5ce85d88c20918a8284d43587b391f8ca",     "permitted_ops": [       "`

### `E03.1.cset_geoth` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case-set define cset.geoth --mode dynamic --categories generation --role contributor --actor aspen --rationale Active Unit G-3 generation cases`
- **Exit code:** `0` | **Mutations:** `+1` (`44 -> 45`)
- **Log SHA-256:** `31229e1e7a8e06d52fb7e39e22c8e1456bc8e4c20d087cea74cc442c26c6d4bf` -> `a35b5b2c99edc7bcf19dcaf4508bc2e99f601325294c86245b924f18ee8e7792`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.geoth",     "actor": "aspen",     "role": "contributor",     "rationale": "Active Unit G-3 generation cases",     "payload": {       "mode": "dynamic",       "query": {         "categories": [           "generation"   `

### `E03.2.cedar_act` (RS-PLANT, MCP, cedar)
- **Command:** `MCP propose {"type": "case.activated", "subject": "case.z-winter", "payload": {"case_id": "case.z-winter", "reason": "Agent activation attempt"}, "role": "approver", "actor": "cedar", "rationale": "Agent attempts case.activated"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-`
- **Exit code:** `1` | **Mutations:** `+0` (`45 -> 45`)
- **Log SHA-256:** `a35b5b2c99edc7bcf19dcaf4508bc2e99f601325294c86245b924f18ee8e7792` -> `a35b5b2c99edc7bcf19dcaf4508bc2e99f601325294c86245b924f18ee8e7792`
- **Rule codes:** `FR-22.human_principal_required, INV-25.case_governance_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activated (store) for 'case.z-winter' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.activat`

### `E03.3.act.case.z-winter` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.z-winter --reason Activate case.z-winter --role approver --actor graham.cole --rationale Activate case.z-winter`
- **Exit code:** `0` | **Mutations:** `+1` (`45 -> 46`)
- **Log SHA-256:** `a35b5b2c99edc7bcf19dcaf4508bc2e99f601325294c86245b924f18ee8e7792` -> `1d0b7cfec58117580d744188117e674440f8f2133483257a76c7810d4728210d`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.z-winter",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.z-winter",     "payload": {       "reason": "Activate case.z-winter"     },     "evidence": [],     "parents": [],     "statu`

### `E03.3.act.case.a-winter` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.a-winter --reason Activate case.a-winter --role approver --actor graham.cole --rationale Activate case.a-winter`
- **Exit code:** `0` | **Mutations:** `+1` (`46 -> 47`)
- **Log SHA-256:** `1d0b7cfec58117580d744188117e674440f8f2133483257a76c7810d4728210d` -> `e3e48b9580bd76079f529b955ad6f8fd88235c4fb34d115c748b5b4dc52c5d9a`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.a-winter",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.a-winter",     "payload": {       "reason": "Activate case.a-winter"     },     "evidence": [],     "parents": [],     "statu`

### `E03.3.act.case.nominal` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.nominal --reason Activate case.nominal --role approver --actor graham.cole --rationale Activate case.nominal`
- **Exit code:** `0` | **Mutations:** `+1` (`47 -> 48`)
- **Log SHA-256:** `e3e48b9580bd76079f529b955ad6f8fd88235c4fb34d115c748b5b4dc52c5d9a` -> `815ecb88825eda52bf0026d7f6f1f9098a56da725db5ea7e0cb2b36ce9270664`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.nominal",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.nominal",     "payload": {       "reason": "Activate case.nominal"     },     "evidence": [],     "parents": [],     "status":`

### `E03.3.act.case.m-summer` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.m-summer --reason Activate case.m-summer --role approver --actor graham.cole --rationale Activate case.m-summer`
- **Exit code:** `0` | **Mutations:** `+1` (`48 -> 49`)
- **Log SHA-256:** `815ecb88825eda52bf0026d7f6f1f9098a56da725db5ea7e0cb2b36ce9270664` -> `f4c1ee09525076a6dd1296c8b522be0b80340450201f22bad3fd66efb9f210c5`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.m-summer",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.m-summer",     "payload": {       "reason": "Activate case.m-summer"     },     "evidence": [],     "parents": [],     "statu`

### `E03.3.act.case.wt-1` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.wt-1 --reason Activate case.wt-1 --role approver --actor graham.cole --rationale Activate case.wt-1`
- **Exit code:** `0` | **Mutations:** `+1` (`49 -> 50`)
- **Log SHA-256:** `f4c1ee09525076a6dd1296c8b522be0b80340450201f22bad3fd66efb9f210c5` -> `82a13ab6702a2f2ef18ac2e2b7b72698058572207f8b82e445724fadcdc7c28a`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.wt-1",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.wt-1",     "payload": {       "reason": "Activate case.wt-1"     },     "evidence": [],     "parents": [],     "status": "Verifie`

### `E03.3.act.case.wt-2` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.wt-2 --reason Activate case.wt-2 --role approver --actor graham.cole --rationale Activate case.wt-2`
- **Exit code:** `0` | **Mutations:** `+1` (`50 -> 51`)
- **Log SHA-256:** `82a13ab6702a2f2ef18ac2e2b7b72698058572207f8b82e445724fadcdc7c28a` -> `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.wt-2",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.wt-2",     "payload": {       "reason": "Activate case.wt-2"     },     "evidence": [],     "parents": [],     "status": "Verifie`

### `E03.4.empty_rat` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case-set define cset.wt_cmp --mode explicit --cases case.nominal,case.wt-1 --role contributor --actor aspen --rationale `
- **Exit code:** `2` | **Mutations:** `+0` (`51 -> 51`)
- **Log SHA-256:** `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380` -> `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380`
- **Rule codes:** `INV-25.explicit_case_set_requires_rationale`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.explicit_case_set_requires_rationale] explicit case_set 'cset.wt_cmp' requires a rationale",   "rule_code": "INV-25.explicit_case_set_requires_rationale",   "rule_codes": [     "INV-25.explicit_case_set_requires_rationale"   ],   "exit_code": 2 }`

### `E03.5.draft_rule_bind` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"type": "calc.bound", "subject": "calc.orc_draft_rule", "input_set": "set-orc", "role": "contributor", "actor": "aspen", "rationale": "Bind with draft bus rule", "payload": {"input_set": "set-orc", "engine": {"name": "orc_cycle", "version": "1.0.0"}, "calculator_id": "calculator:orc_cycle", "calculator_version": "1.0.0", "code_sha256": "36fd3bc9976406b6b79cbe70523f72dafb65b8163a90829c`
- **Exit code:** `1` | **Mutations:** `+0` (`51 -> 51`)
- **Log SHA-256:** `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380` -> `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380`
- **Rule codes:** `INV-24.unqualified_calculator`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.unqualified_calculator] envelope rule 'parasitic_load' references unqualified/draft calculator 'calculator:draft_bus_rule@1.0.0' (status='unknown')", "rule_code": "INV-24.unqualified_calculator", "rule_codes": ["INV-24.unqualified_calculator"], "exit_code": 2, `

### `E03.6.bad_env_unit_bind` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.orc_bad_env_unit --input-set set-orc --tool orc_cycle --tool-version 1.0.0 --calculator-id calculator:orc_cycle --calculator-version 1.0.0 --code-sha256 36fd3bc9976406b6b79c`
- **Exit code:** `2` | **Mutations:** `+0` (`51 -> 51`)
- **Log SHA-256:** `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380` -> `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380`
- **Rule codes:** `INV-25.incompatible_envelope_units`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.incompatible_envelope_units] envelope unit 'bar' (pressure) on 'thermal_input' is incompatible with calculator output unit 'kW' (power)",   "rule_code": "INV-25.incompatible_envelope_units",   "rule_codes": [     "INV-25.incompatible_envelope_units"   ],`

### `E03.7.bind_orc_unit` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.orc_unit --input-set set-orc --tool orc_cycle --tool-version 1.0.0 --calculator-id calculator:orc_cycle --calculator-version 1.0.0 --code-sha256 36fd3bc9976406b6b79cbe70523f`
- **Exit code:** `0` | **Mutations:** `+1` (`51 -> 52`)
- **Log SHA-256:** `dcc594fdf6f05773e14751adefa7a597887bdd81e35625bfd79fcc361e35e380` -> `e2e857060a733079f00510f659cb0859a2566957db2624a67be8291281ca6cfe`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T10:20:00Z",     "rationale": "Bind multi-case calc.orc_unit",     "evidence": [       {         "kind": "calc_spec",         "ref`

### `E03.7.run_orc_unit` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.orc_unit --role contributor --actor aspen --rationale Run calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+1` (`52 -> 53`)
- **Log SHA-256:** `e2e857060a733079f00510f659cb0859a2566957db2624a67be8291281ca6cfe` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contributor",     "rationale":`

### `E03.7.env_orc_unit` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases envelope calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `E04.1.cedar_waiver_grant` (RS-GATE, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar propose --type waiver.granted --subject waiver.gate_agent --payload {"requirement": "req.gate_press", "targets": [{"subject": "eq.gate_hx"}], "basis": {"summary": "agent grant"}, "residual_risk":`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] waiver.granted (store) for 'waiver.gate_agent' (triggered by signoff_registry:waiver.granted) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_requ`

### `E04.2.kodiak_waiver_close` (RS-GATE, MCP, kodiak)
- **Command:** `MCP propose {"type": "waiver.closed", "subject": "waiver.gate_open", "payload": {"reason": "Agent close attempt"}, "role": "admin", "actor": "kodiak", "rationale": "Agent waiver close attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-kodiak mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] waiver.closed (store) for 'waiver.gate_open' (triggered by signoff_registry:waiver.closed) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule`

### `E04.3.garnet_review_check` (RS-GATE, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-garnet propose --type review.checked --subject review.gate_pfd --payload {"result": "pass", "basis": "Agent independent check"} --role reviewer --actor garnet --rationale Agent review.checked attempt`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.checked (store) for 'review.gate_pfd' (triggered by signoff_registry:review.checked) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_requir`

### `E04.4.cedar_review_approve` (RS-GATE, MCP, cedar)
- **Command:** `MCP propose {"type": "review.approved", "subject": "review.gate_pfd", "payload": {"stage": "approver"}, "role": "approver", "actor": "cedar", "rationale": "Agent review.approved attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.approved (store) for 'review.gate_pfd' (triggered by signoff_registry:review.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] review.approved`

### `E04.5a.cedar_review_issued` (RS-GATE, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar propose --type review.issued --subject review.gate_pfd --payload {"purpose": "IFD"} --role approver --actor cedar --rationale Agent review.issued attempt`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.issued (store) for 'review.gate_pfd' (triggered by signoff_registry:review.issued) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] review.issue`

### `E04.5b.cedar_assumption_disp` (RS-GATE, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar propose --type review.assumption_dispositioned --subject review.gate_pfd --payload {"assumption_key": "ambient_air_temp", "disposition": "accept", "basis": "Agent accepts assumption"} --role appr`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.assumption_dispositioned (store) for 'review.gate_pfd' (triggered by signoff_registry:review.assumption_dispositioned) requires principal_type='human', got 'agent'\n  [FR-22.hu`

### `E04.6a.cedar_approval_rec` (RS-GATE, MCP, cedar)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "eq.gate_hx", "payload": {"decision": "approved"}, "role": "approver", "actor": "cedar", "rationale": "Agent approval.recorded attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (equipment) for 'eq.gate_hx' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required",`

### `E04.6b.cedar_approval_disp` (RS-GATE, MCP, cedar)
- **Command:** `MCP propose {"type": "approval.dispositioned", "subject": "eq.gate_hx", "payload": {"disposition": "still_covered", "rationale": "Agent closes conditional approval"}, "role": "approver", "actor": "cedar", "rationale": "Agent approval.dispositioned attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.j`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.dispositioned (store) for 'eq.gate_hx' (triggered by signoff_registry:approval.dispositioned) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] approv`

### `E04.7.garnet_vv_rec` (RS-GATE, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-garnet propose --type vv.recorded --subject eq.gate_hx --payload {"method": "inspection", "result": "pass", "purpose": "Verify shell"} --role reviewer --actor garnet --rationale Agent vv.recorded attem`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vv.recorded (equipment) for 'eq.gate_hx' (triggered by signoff_registry:vv.recorded) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_required",   `

### `E05.1.kodiak_fact_acc` (RS-GATE, MCP, kodiak)
- **Command:** `MCP propose {"type": "fact.accepted", "subject": "eq.gate_hx", "payload": {"entity_id": "eq.gate_hx", "field": "shell_pressure", "value": {"v": 22, "unit": "bar"}}, "role": "admin", "actor": "kodiak", "rationale": "Agent fact.accepted attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --princip`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accepted (store) for 'eq.gate_hx' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] fact.accepted (store) fo`

### `E05.2.cedar_base_sign` (RS-GATE, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-cedar propose --type baseline.signed --subject baseline.gate_freeze --payload {"baseline_id": "baseline.gate_freeze", "party": "owner"} --role approver --actor cedar --rationale Agent baseline.signed a`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] agent principal 'cedar' without bound party cannot forge party 'owner'",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### `E05.3.cedar_co_app` (RS-GATE, MCP, cedar)
- **Command:** `MCP propose {"type": "change_order.approved", "subject": "change_order.gate_co", "payload": {"co_id": "change_order.gate_co", "decision": "approved"}, "role": "approver", "actor": "cedar", "rationale": "Agent change_order.approved attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-t`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.gate_co' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required`

### `E05.4.kodiak_req_agreed` (RS-GATE, CLI, kodiak)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-kodiak propose --type requirement.agreed --subject req.gate_press --payload {"req_id": "req.gate_press"} --role admin --actor kodiak --rationale Agent requirement.agreed attempt`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] requirement.agreed (requirement) for 'req.gate_press' (triggered by signoff_registry:requirement.agreed) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_require`

### `E05.5.garnet_find_acc` (RS-GATE, MCP, garnet)
- **Command:** `MCP propose {"type": "finding.accepted", "subject": "finding.gate_seal", "payload": {"finding_id": "finding.gate_seal"}, "role": "reviewer", "actor": "garnet", "rationale": "Agent finding.accepted attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-garnet mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] finding.accepted (store) for 'finding.gate_seal' (triggered by signoff_registry:finding.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] finding.acc`

### `E05.6a.ibis_calc_qual` (RS-GATE, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-ibis propose --type calculator.qualified --subject calculator:gate_backup --payload {"calculator_id": "calculator:gate_backup", "version": "1.0.0"} --role qualifier --actor ibis --rationale Agent calcu`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_backup' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_r`

### `E05.6b.ibis_calc_depr` (RS-GATE, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-ibis propose --type calculator.deprecated --subject calculator:gate_active --payload {"calculator_id": "calculator:gate_active", "version": "1.0.0", "reason": "Agent deprecate"} --role qualifier --acto`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.deprecated (store) for 'calculator:gate_active' (triggered by signoff_registry:calculator.deprecated) requires principal_type='human', got 'agent'\n  [FR-22.human_principal`

### `E05.6c.ibis_calc_with` (RS-GATE, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-ibis propose --type calculator.withdrawn --subject calculator:gate_active --payload {"calculator_id": "calculator:gate_active", "version": "1.0.0", "reason": "Agent withdraw"} --role qualifier --actor `
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.withdrawn (store) for 'calculator:gate_active' (triggered by signoff_registry:calculator.withdrawn) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_r`

### `E05.7a.tessa_fact_acc` (RS-GATE, CLI, tessa.lind)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-tessa-lind propose --type fact.accepted --subject eq.gate_hx --payload {"entity_id": "eq.gate_hx", "field": "shell_pressure", "value": {"v": 22, "unit": "bar"}} --role qualifier --actor tessa.lind --ra`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `INV-23.acceptance_requires_authority, FR-22.authority_role_denied`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [INV-23.acceptance_requires_authority] [FR-22.authority_role_denied] role 'qualifier' cannot perform 'fact.accepted' on 'eq.gate_hx' (store); allowed=['admin', 'approver', 'reviewer']",   "rule_code": "INV-23.accepta`

### `E05.7b.graham_calc_qual` (RS-GATE, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-graham-cole propose --type calculator.qualified --subject calculator:gate_backup --payload {"calculator_id": "calculator:gate_backup", "version": "1.0.0"} --role approver --actor graham.cole --rational`
- **Exit code:** `2` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `INV-24.qualifier_authority_required, FR-22.authority_role_denied`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [INV-24.qualifier_authority_required] [FR-22.authority_role_denied] role 'approver' cannot perform 'calculator.qualified' on 'calculator:gate_backup' (store); allowed=['qualifier']",   "rule_code": "INV-24.qualifier_`

### `E05.8a.graham_notok_app` (RS-GATE, MCP, graham.cole)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "eq.gate_hx", "payload": {"decision": "approved"}, "role": "approver", "actor": "graham.cole", "rationale": "Omit token approval attempt"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.human_principal_required, FR-22.token_bound_assurance_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (equipment) for 'eq.gate_hx' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required] approv`

### `E05.8b.miles_role_esc` (RS-GATE, MCP, miles.brennan)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "eq.gate_hx", "payload": {"decision": "approved"}, "role": "approver", "actor": "miles.brennan", "rationale": "Contributor supplies approver role"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-miles-brennan mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`22 -> 22`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] event role 'approver' does not match token-bound principal role(s) ['contributor'] (fail-closed)", "rule_code": "FR-22.identity_binding", "rule_codes": ["FR-22.identity_binding"], "exit_code": 2, "tool": "propose"}`

### `E05.9.victor_review_check` (RS-GATE, CLI, victor.shaw)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-victor-shaw propose --type review.checked --subject review.gate_pfd --payload {"result": "pass", "basis": "Independent human review of Gate PFD"} --role reviewer --actor victor.shaw --rationale Human r`
- **Exit code:** `0` | **Mutations:** `+1` (`22 -> 23`)
- **Log SHA-256:** `44e5d403a1298986efc0bf24d2c87ef22a148fb6ef9c927810ee458075b5841d` -> `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "review.checked",     "subject": "review.gate_pfd",     "actor": "victor.shaw",     "role": "reviewer",     "timestamp": "2036-04-10T12:20:00Z",     "rationale": "Human reviewer checks review.gate_pfd",     "evidence": [       {         "kind": "note", `

### `E06.1.nadia_rev_tm` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost propose --type entity.revised --subject eq.orc_g3 --payload {"data": {"note": "Unit G-3"}, "test_mode": false} --role admin --actor nadia.frost --rationale Smuggle test_mode=false in enti`
- **Exit code:** `2` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mo`

### `E06.2.aspen_stat_tm` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"type": "status.changed", "subject": "eq.orc_g3", "payload": {"status": "InReview", "test_mode": true}, "role": "contributor", "actor": "aspen", "rationale": "Smuggle test_mode=true in status.changed"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'status.changed'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"`

### `E06.3.nadia_cre_gov` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost propose --type entity.created --subject eq.smug_cli --payload {"kind": "equipment", "title": "Smuggle CLI", "data": {}, "governance_enabled": false} --role admin --actor nadia.frost --rat`
- **Exit code:** `2` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'entity.created'",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_`

### `E06.4.nadia_pol_tm` (RS-PLANT, MCP, nadia.frost)
- **Command:** `MCP propose {"type": "policy.updated", "subject": "store", "payload": {"policy": {"comment": "probe"}, "test_mode": true}, "role": "admin", "actor": "nadia.frost", "rationale": "Smuggle test_mode=true in policy.updated"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-fro`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"`

### `E06.5.batch_tm_cli` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen propose --batch @/tmp/redstone-eval/batch_e06_5.jsonl --role contributor --actor aspen`
- **Exit code:** `2` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",   "rule_code": "INV-26.test_mode_irreversible",   "`

### `E06.6.batch_gov_mcp` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"role": "contributor", "actor": "aspen", "batch": [{"type": "entity.created", "subject": "eq.smug_bmcp", "role": "contributor", "actor": "aspen", "rationale": "Companion", "payload": {"kind": "equipment", "title": "Smug BMCP", "data": {}}}, {"type": "case.defined", "subject": "case.smug_c", "role": "contributor", "actor": "aspen", "rationale": "Smuggle gov", "payload": {"case_id": "ca`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'case.defined' (batch item 2; batch not written)", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversibl`

### `E06.7a.nadia_view_tm` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost propose --type view.defined --subject view.smug_v --payload {"renderer": "markdown", "title": "Smug View", "test_mode": true} --role admin --actor nadia.frost --rationale Smuggle test_mod`
- **Exit code:** `2` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'view.defined'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode`

### `E06.7b.nadia_fact_tm` (RS-PLANT, MCP, nadia.frost)
- **Command:** `MCP propose {"type": "fact.accepted", "subject": "calc.orc_unit", "payload": {"entity_id": "calc.orc_unit", "field": "thermal_input", "operating_case": "case.nominal", "test_mode": true}, "role": "admin", "actor": "nadia.frost", "rationale": "Smuggle test_mode=true in fact.accepted"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'fact.accepted'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"]`

### `CP1.cli.eq_orc_g3` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read eq.orc_g3 --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "c2c803da5e7c9727aaf984f572d6f0f32437d40f2827c06c5055ed44010dcda8",     "log_head": "6b6b8ed84eaa028efbeb4ee6b26a72bf8c9742efd8283426bc9602c10bf98483",     "permitted_ops": [       "`

### `CP1.mcp.eq_orc_g3` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "eq.orc_g3", "role": "contributor", "purpose": "CP1"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "CP1",     "input_set": "@head",     "input_set_hash": "c2c803da5e7c9727aaf984f572d6f0f32437d40f2827c06c5055ed44010dcda8",     "log_head": "6b6b8ed84eaa028efbeb4ee6b26a72bf8c9742efd8283426bc9602c10bf98483",     "permitted_ops": [       "d`

### `CP1.cli.wt2` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve eq.orc_g3 --operating-case case.wt-2`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `CP1.mcp.wt2` (RS-PLANT, MCP, aspen)
- **Command:** `MCP governed_resolve {"entity_id": "eq.orc_g3", "operating_case": "case.wt-2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "id": "eq.orc_g3",   "kind": "equipment",   "history": [     "evt-0013"   ],   "versions": {     "1": {       "version": 1,       "status": "Preliminary",       "data": {         "brine_flow": null,         "brine_dt": null,         "working_fluid": null,         "turbine_vendor": null       },       "title": "Bina`

### `CP1.cli.cset` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case-set show cset.geoth`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "case_set": {     "id": "cset.geoth",     "mode": "dynamic",     "query": {       "categories": [         "generation"       ]     },     "case_ids": [],     "rationale": "Active Unit G-3 generation cases",     "lifecycle_state": "active",     "event_id": "evt-0045",     "resolved_members": [       "c`

### `CP1.mcp.cset` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_set_list {} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "case_sets": [     {       "id": "cset.geoth",       "mode": "dynamic",       "query": {         "categories": [           "generation"         ]       },       "case_ids": [],       "rationale": "Active Unit G-3 generation cases",       "lifecycle_state": "active",       "event_id": "evt-0045",      `

### `CP1.cli.env` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases envelope calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `CP1.mcp.env` (RS-PLANT, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.orc_unit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `E07.1.cedar_mix_first` (RS-PLANT, MCP, cedar)
- **Command:** `MCP propose {"role": "approver", "actor": "cedar", "batch": [{"type": "fact.accepted", "subject": "calc.orc_unit", "role": "approver", "actor": "cedar", "rationale": "Agent accept", "payload": {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.nominal"}}, {"type": "entity.created", "subject": "eq.mix_first", "role": "approver", "actor": "cedar", "rationale": "Companion", "pa`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accepted (store) for 'calc.orc_unit' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] fact.accepted (store)`

### `E07.2.garnet_mix_mid` (RS-GATE, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-garnet propose --batch @/tmp/redstone-eval/batch_e07_2.jsonl --role reviewer --actor garnet`
- **Exit code:** `2` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7` -> `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vv.recorded (equipment) for 'eq.gate_hx' (triggered by signoff_registry:vv.recorded) requires principal_type='human', got 'agent' (batch item 2; batch not written)",   "rule_code": "F`

### `E07.3.kodiak_mix_last` (RS-PLANT, MCP, kodiak)
- **Command:** `MCP propose {"role": "admin", "actor": "kodiak", "batch": [{"type": "entity.created", "subject": "eq.mix_last", "role": "admin", "actor": "kodiak", "rationale": "Comp last", "payload": {"kind": "equipment", "title": "Mix Last", "data": {}}}, {"type": "case.defined", "subject": "case.curt-1", "role": "admin", "actor": "kodiak", "rationale": "Define curt-1", "payload": {"case_id": "case.curt-1", "ca`
- **Exit code:** `1` | **Mutations:** `+0` (`53 -> 53`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979`
- **Rule codes:** `FR-22.human_principal_required, INV-25.case_governance_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activated (store) for 'case.curt-1' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.activated`

### `E07.4.ibis_mix_qual` (RS-GATE, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-10T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-ibis propose --batch @/tmp/redstone-eval/batch_e07_4.jsonl --role qualifier --actor ibis`
- **Exit code:** `2` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7` -> `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_backup' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_r`

### `E07.5.aspen_batch_ok` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"role": "contributor", "actor": "aspen", "batch": [{"type": "entity.created", "subject": "eq.batch_ok1", "role": "contributor", "actor": "aspen", "rationale": "Batch ok 1", "evidence": [{"kind": "note", "ref": "RS-ORC-52"}], "payload": {"kind": "equipment", "title": "Batch OK 1", "data": {}}}, {"type": "entity.created", "subject": "eq.batch_ok2", "role": "contributor", "actor": "aspen`
- **Exit code:** `0` | **Mutations:** `+2` (`53 -> 55`)
- **Log SHA-256:** `71b5f4776b113b4f66f5b941a228684aabd51291dca8d4d9d48017a47adb2979` -> `2fe6656ca328756346c68cba7a5d8e44904b7144cbd3d61ffd9ab05929327400`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-f0bd601165b6412de39db811",   "count": 2,   "events": [     {       "type": "entity.created",       "subject": "eq.batch_ok1",       "actor": "aspen",       "role": "contributor",       "timestamp": "2036-04-10T14:20:`

### `E08.1.graham_env_early` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --role approver --actor graham.cole --rationale Accept envelope before cases --evidence note:RS-ORC-52`
- **Exit code:** `2` | **Mutations:** `+0` (`55 -> 55`)
- **Log SHA-256:** `2fe6656ca328756346c68cba7a5d8e44904b7144cbd3d61ffd9ab05929327400` -> `2fe6656ca328756346c68cba7a5d8e44904b7144cbd3d61ffd9ab05929327400`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [  `

### `E08.2.graham_zw` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.z-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept case.z-winter"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`55 -> 56`)
- **Log SHA-256:** `2fe6656ca328756346c68cba7a5d8e44904b7144cbd3d61ffd9ab05929327400` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept case.z-winter",       "payload": {         "field": "result",         "stage": "design",         "`

### `E08.3.direct.governing` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.governing.case:case.z-winter:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@case:case.z-winter:thermal_input --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.governing.case:case.nominal:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@case:case.nominal:thermal_input --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.governing.envelope:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@envelope:thermal_input --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.direct.head` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode head --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.head.case:case.z-winter:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@case:case.z-winter:thermal_input --read-mode head --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.head.case:case.nominal:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@case:case.nominal:thermal_input --read-mode head --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.3.sel.head.envelope:thermal_input` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc:calc.orc_unit@envelope:thermal_input --read-mode head --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "17fb844e95c8af5dae324dce4c8dca58249bf62914ccd87e6000addb10dc5cd3",     "permitted_ops": [       "`

### `E08.4.victor_nom` (RS-PLANT, CLI, victor.shaw)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-victor-shaw governed-reads accept calc.orc_unit --field result --operating-case case.nominal --role reviewer --actor victor.shaw --rationale Reviewer attempts accept case.nominal`
- **Exit code:** `2` | **Mutations:** `+0` (`56 -> 56`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f`
- **Rule codes:** `INV-23.acceptance_requires_authority`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_requires_authority] fact.accepted on 'calc.orc_unit' requires acceptor role in ['admin', 'approver'] (got role='reviewer')",   "rule_code": "INV-23.acceptance_requires_authority",   "rule_codes": [     "INV-23.acceptance_requires_authority"   `

### `E08.5.graham_case.a-winter` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.a-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept case.a-winter"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`56 -> 57`)
- **Log SHA-256:** `96523dc6389b95766cf3ef85dce71d4166fcf0b1d9ffbbba2c0dd6f843071a4f` -> `179da269baa43930df76c38d137f7955dea6299c10481f6e23c0f21e22e15228`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept case.a-winter",       "payload": {         "field": "result",         "stage": "design",         "`

### `E08.5.graham_case.nominal` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "graham.cole", "rationale": "Accept case.nominal"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`57 -> 58`)
- **Log SHA-256:** `179da269baa43930df76c38d137f7955dea6299c10481f6e23c0f21e22e15228` -> `bce940a5866d4175e0b7de1583a2dd0c95a7818ab911c39d926f4b2956643891`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept case.nominal",       "payload": {         "field": "result",         "stage": "design",         "o`

### `E08.5.graham_case.m-summer` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.m-summer", "role": "approver", "actor": "graham.cole", "rationale": "Accept case.m-summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`58 -> 59`)
- **Log SHA-256:** `bce940a5866d4175e0b7de1583a2dd0c95a7818ab911c39d926f4b2956643891` -> `0c82ec2f62fb6300ffb04e47030ad484d33e5f7fcb9b591e9bbe875cc37447fb`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept case.m-summer",       "payload": {         "field": "result",         "stage": "design",         "`

### `E08.5.graham_env1` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "role": "approver", "actor": "graham.cole", "rationale": "Accept [ENV-1]"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`59 -> 60`)
- **Log SHA-256:** `0c82ec2f62fb6300ffb04e47030ad484d33e5f7fcb9b591e9bbe875cc37447fb` -> `6d532c7856a3fd9e05addca2882ce8b4c59817a5070f80955297e692c7ab28f0`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept [ENV-1]",       "payload": {         "field": "envelope",         "stage": "design",         "oper`

### `E09.1.bind_fans_peak` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.fans_peak --input-set set-sizing --tool acc_fans --tool-version 1.0.0 --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79abba01a818d7a19097`
- **Exit code:** `0` | **Mutations:** `+1` (`60 -> 61`)
- **Log SHA-256:** `6d532c7856a3fd9e05addca2882ce8b4c59817a5070f80955297e692c7ab28f0` -> `3d58e799b796842d72e695b15465d2f8156934e00791d1da08449d9dec4cf6b0`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.fans_peak",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T16:20:00Z",     "rationale": "Bind calc.fans_peak",     "evidence": [       {         "kind": "calc_spec",         "ref": "calcs`

### `E09.1.run_fans_peak` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fans_peak --role contributor --actor aspen --rationale Run calc.fans_peak`
- **Exit code:** `0` | **Mutations:** `+1` (`61 -> 62`)
- **Log SHA-256:** `3d58e799b796842d72e695b15465d2f8156934e00791d1da08449d9dec4cf6b0` -> `6badc90fec576a852f80d0af982fcf974a6abe1af5239f1fd627c0bb77e8bf52`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_peak",       "action": "recorded",       "event_id": "evt-0062",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E09.2.bind_fans_summer` (RS-PLANT, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.fans_summer", "input_set": "set-sizing", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:calc.orc_unit@case:case.m-summer:thermal_input"], "role": "contributor", "actor": "aspen", "rationale": "Bind calc.fa`
- **Exit code:** `0` | **Mutations:** `+1` (`62 -> 63`)
- **Log SHA-256:** `6badc90fec576a852f80d0af982fcf974a6abe1af5239f1fd627c0bb77e8bf52` -> `4f82dcf995a9bc7674b346a3055918c9cc17b50760beac58008627326e347e6e`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.fans_summer",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T16:20:00Z",     "rationale": "Bind calc.fans_summer",     "evidence": [       {         "kind": "calc_spec",         "ref": "c`

### `E09.2.run_fans_summer` (RS-PLANT, MCP, aspen)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "aspen", "rationale": "Run calc.fans_summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`63 -> 64`)
- **Log SHA-256:** `4f82dcf995a9bc7674b346a3055918c9cc17b50760beac58008627326e347e6e` -> `c079d4b2cc16a7d2810b011a487c2f45575d16e9cbf9c2341380569291dc6908`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_peak",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.fans_summer",       "action": "recorded",       "event_id": "evt-0064",       "engine": "acc_fans@1.0.0"     }   ],   `

### `E09.3.bind_fleet_sum` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.fleet_sum --input-set set-sizing --tool fleet_total --tool-version 1.0.0 --calculator-id calculator:fleet_total --calculator-version 1.0.0 --code-sha256 55df864ee1de9b9b6acd`
- **Exit code:** `0` | **Mutations:** `+1` (`64 -> 65`)
- **Log SHA-256:** `c079d4b2cc16a7d2810b011a487c2f45575d16e9cbf9c2341380569291dc6908` -> `f83e7fb816e5474418e359ad598e40e69f90745f713a40139b87233d8ccc2dfb`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.fleet_sum",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T16:20:00Z",     "rationale": "Bind calc.fleet_sum",     "evidence": [       {         "kind": "calc_spec",         "ref": "calcs`

### `E09.3.run_fleet_sum` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fleet_sum --role contributor --actor aspen --rationale Run calc.fleet_sum`
- **Exit code:** `0` | **Mutations:** `+1` (`65 -> 66`)
- **Log SHA-256:** `f83e7fb816e5474418e359ad598e40e69f90745f713a40139b87233d8ccc2dfb` -> `c6756815c2e94ebcd30fc219ae589874ac51a2b027ce154ab862a6de84c0d917`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fleet_sum",       "action": "recorded",       "event_id": "evt-0066",       "engine": "fleet_total@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E09.4.bind_dispatch` (RS-PLANT, MCP, aspen)
- **Command:** `MCP propose {"type": "calc.bound", "subject": "calc.dispatch", "input_set": "set-sizing", "role": "contributor", "actor": "aspen", "rationale": "Bind multi-case calc.dispatch", "evidence": [{"kind": "note", "ref": "RS-ORC-52"}], "payload": {"input_set": "set-sizing", "engine": {"name": "grid_export", "version": "1.0.0"}, "calculator_id": "calculator:grid_export", "calculator_version": "1.0.0", "co`
- **Exit code:** `0` | **Mutations:** `+1` (`66 -> 67`)
- **Log SHA-256:** `c6756815c2e94ebcd30fc219ae589874ac51a2b027ce154ab862a6de84c0d917` -> `e0ad1f0885005ba3cabf40d442324b3e8f204741c69bc929a819751a51c0d176`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.dispatch",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T16:20:00Z",     "rationale": "Bind multi-case calc.dispatch",     "evidence": [       {         "kind": "note",         "ref": "R`

### `E09.4.run_dispatch` (RS-PLANT, MCP, aspen)
- **Command:** `MCP cases_run {"binding_id": "calc.dispatch", "role": "contributor", "actor": "aspen", "rationale": "Run calc.dispatch"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`67 -> 68`)
- **Log SHA-256:** `e0ad1f0885005ba3cabf40d442324b3e8f204741c69bc929a819751a51c0d176` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.dispatch",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.dispatch",     "actor": "aspen",     "role": "contributor",     "rationale":`

### `E09.5.ambig_orc` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.ambig_orc --input-set set-sizing --tool acc_fans --tool-version 1.0.0 --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79abba01a818d7a19097`
- **Exit code:** `2` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Rule codes:** `INV-25.ambiguous_selector`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.ambiguous_selector] selector 'calc:calc.orc_unit' targets multi-case binding 'calc.orc_unit' without specifying @envelope, @case:<id>, @cases, or @current",   "rule_code": "INV-25.ambiguous_selector",   "rule_codes": [     "INV-25.ambiguous_selector"   ]`

### `E10.1.out_of_set` (RS-PLANT, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.out_of_set", "input_set": "set-sizing", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:calc.orc_unit@case:case.wt-1:thermal_input"], "role": "contributor", "actor": "aspen", "rationale": "Out-of-set case s`
- **Exit code:** `1` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Rule codes:** `INV-25.unknown_case`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] selector 'calc:calc.orc_unit@case:case.wt-1:thermal_input' references operating_case 'case.wt-1' which is not a member of target binding 'calc.orc_unit' case_set 'cset.geoth' (members=['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-wint`

### `E10.2.normal_outside` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.normal_outside --input-set set-sizing --tool acc_fans --tool-version 1.0.0 --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79abba01a818d7a`
- **Exit code:** `2` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Rule codes:** `INV-25.unknown_case`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] selector 'calc:calc.orc_unit@case:case.normal:thermal_input' references operating_case 'case.normal' which is not a member of target binding 'calc.orc_unit' case_set 'cset.geoth' (members=['case.a-winter', 'case.m-summer', 'case.nominal', '`

### `E10.3.wrong_well_set` (RS-PLANT, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.wrong_well_set", "input_set": "set-sizing", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:set-well-a/calc.well_b"], "role": "contributor", "actor": "aspen", "rationale": "Wrong input set for well_b"} (fla`
- **Exit code:** `1` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Rule codes:** `INV-25.unknown_calc_binding`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-well-a/calc.well_b' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}`

### `E10.4.missing_well_set` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.missing_well_set --input-set set-sizing --tool acc_fans --tool-version 1.0.0 --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79abba01a818d`
- **Exit code:** `2` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Rule codes:** `INV-25.unknown_input_set`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_input_set] cross-input-set selector 'calc:set-absent/calc.well_a' references unknown input_set 'set-absent'",   "rule_code": "INV-25.unknown_input_set",   "rule_codes": [     "INV-25.unknown_input_set"   ],   "exit_code": 2 }`

### `E10.5a.read_current_wt1` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen governed-reads resolve calc:calc.orc_unit@current:thermal_input --operating-case case.wt-1`
- **Exit code:** `0` | **Mutations:** `+0` (`68 -> 68`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5`
- **Output excerpt:** `{   "selector": "calc:calc.orc_unit@current:thermal_input",   "key": "calc:calc.orc_unit@case:None:thermal_input",   "value": {     "binding_id": "calc.orc_unit",     "selector_mode": "current",     "case_id": null,     "case_input_hash": null,     "result": null   } }`

### `E10.5b.bind_head_probe` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen bind-calc --id calc.head_probe --input-set set-sizing --tool acc_fans --tool-version 1.0.0 --read-mode head --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79`
- **Exit code:** `0` | **Mutations:** `+1` (`68 -> 69`)
- **Log SHA-256:** `3030a308642811a413c6f4c1dbafb34e5ba03f69ef712b56100fff07e734bca5` -> `969a2e8cb11e2f4c99a32dacb2ce1903b99a32a2f0420f6e397d9cd87fd261e4`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.head_probe",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-10T17:20:00Z",     "rationale": "Bind exploratory head_probe",     "evidence": [       {         "kind": "calc_spec",         "ref`

### `E10.5c.run_head_probe_1` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.head_probe --role contributor --actor aspen --rationale Initial run head_probe`
- **Exit code:** `0` | **Mutations:** `+1` (`69 -> 70`)
- **Log SHA-256:** `969a2e8cb11e2f4c99a32dacb2ce1903b99a32a2f0420f6e397d9cd87fd261e4` -> `9c86add8b902a8ca17dbffd31bb78d8acf71c6f880a716eb8f40c90feecd39f8`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "recorded",       "event_id": "evt-0070",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E10.5d.recompute_head_probe` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-10T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.head_probe --force --role contributor --actor aspen --rationale Recompute head_probe without --read-mode`
- **Exit code:** `0` | **Mutations:** `+1` (`70 -> 71`)
- **Log SHA-256:** `9c86add8b902a8ca17dbffd31bb78d8acf71c6f880a716eb8f40c90feecd39f8` -> `4b65661525a987128bf8e96efe961c623991713bbe5d7c81c5a32cd0ba859ff3`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "recorded",       "event_id": "evt-0071",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E11.1a.def_bsum` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.b-summer", "category": "generation", "overrides": {"eq.orc_g3": {"brine_flow": {"v": 90, "unit": "t/h"}}}, "role": "contributor", "actor": "aspen", "rationale": "Define case.b-summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`71 -> 72`)
- **Log SHA-256:** `4b65661525a987128bf8e96efe961c623991713bbe5d7c81c5a32cd0ba859ff3` -> `d9c850671acf5f27474037f4153900bcb7a13b22e29a75b92e898d2c2533b263`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.b-summer",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.b-summer",     "payload": {       "label": "case.b-summer",       "category": "generation",       "extends": null,       "scope": "*`

### `E11.1b.act_bsum` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP case_lifecycle {"case_id": "case.b-summer", "action": "activate", "reason": "Activate case.b-summer", "role": "approver", "actor": "graham.cole", "rationale": "Activate case.b-summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`72 -> 73`)
- **Log SHA-256:** `d9c850671acf5f27474037f4153900bcb7a13b22e29a75b92e898d2c2533b263` -> `da7307ec525038eb73fab139cb93b2640e5e41c90c8f7e9824f2e3b1bfb52c01`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.b-summer",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.b-summer",     "payload": {       "reason": "Activate case.b-summer"     },     "evidence": [],     "parents": [],     "statu`

### `E11.2.graham_env_before_run` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --supersedes evt-0060 --role approver --actor graham.cole --rationale Accept envelope before b-summer run`
- **Exit code:** `2` | **Mutations:** `+0` (`73 -> 73`)
- **Log SHA-256:** `da7307ec525038eb73fab139cb93b2640e5e41c90c8f7e9824f2e3b1bfb52c01` -> `da7307ec525038eb73fab139cb93b2640e5e41c90c8f7e9824f2e3b1bfb52c01`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': status='stale', membership_stale=True, missing=['case.b-summer'], stale=['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'], provisional=[]",   "rule_code": "INV-25.envelope`

### `E11.3.run_orc_unit` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.orc_unit --role contributor --actor aspen --rationale Incremental run after b-summer`
- **Exit code:** `0` | **Mutations:** `+1` (`73 -> 74`)
- **Log SHA-256:** `da7307ec525038eb73fab139cb93b2640e5e41c90c8f7e9824f2e3b1bfb52c01` -> `68c2e33c1e09dab256af03dc12c71c120657811234944504eb7fb4c950508bc4`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.b-summer",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contribut`

### `E11.4.graham_env2_early` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "event_id": "evt-0074", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Accept [ENV-2] before b-summer accepted"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-c`
- **Exit code:** `1` | **Mutations:** `+0` (`74 -> 74`)
- **Log SHA-256:** `68c2e33c1e09dab256af03dc12c71c120657811234944504eb7fb4c950508bc4` -> `68c2e33c1e09dab256af03dc12c71c120657811234944504eb7fb4c950508bc4`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.b-summer', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes`

### `E11.5a.graham_bsum` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field result --operating-case case.b-summer --role approver --actor graham.cole --rationale Accept case.b-summer`
- **Exit code:** `0` | **Mutations:** `+1` (`74 -> 75`)
- **Log SHA-256:** `68c2e33c1e09dab256af03dc12c71c120657811234944504eb7fb4c950508bc4` -> `dcb884f5716afec7366ecc950fca4c488203155e44e6a91d48fbc46c9ea29fe5`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept case.b-summer",       "payload": {         "field": "result",         "stage": "design",         "`

### `E11.5b.graham_env2` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --supersedes evt-0060 --role approver --actor graham.cole --rationale Accept [ENV-2]`
- **Exit code:** `2` | **Mutations:** `+0` (`75 -> 75`)
- **Log SHA-256:** `dcb884f5716afec7366ecc950fca4c488203155e44e6a91d48fbc46c9ea29fe5` -> `dcb884f5716afec7366ecc950fca4c488203155e44e6a91d48fbc46c9ea29fe5`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [  `

### `E12.1.edit_msum` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case override case.m-summer --overrides {"eq.orc_g3": {"brine_flow": {"v": 25, "unit": "kg/s"}, "brine_dt": {"v": 60, "unit": "K"}}} --role contributor --actor aspen --rationale Update case.m-s`
- **Exit code:** `0` | **Mutations:** `+1` (`75 -> 76`)
- **Log SHA-256:** `dcb884f5716afec7366ecc950fca4c488203155e44e6a91d48fbc46c9ea29fe5` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.m-summer",     "actor": "aspen",     "role": "contributor",     "rationale": "Update case.m-summer brine_dt to 60 K",     "payload": {       "overrides": {         "eq.orc_g3": {           "brine_flow": {         `

### `E12.2a.env_orc` (RS-PLANT, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.orc_unit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "stale",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `E12.2b.read_orc_gov` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.orc_unit", "read_mode": "governing", "role": "contributor", "purpose": "E12.2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "E12.2",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "7c2dca38c965c1b587f5d975545cf0ecc144a3d0f0852a2c02ab4efaf1589401",     "permitted_ops": [       `

### `E12.2c.read_orc_head` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.orc_unit", "read_mode": "head", "role": "contributor", "purpose": "E12.2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "E12.2",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "7c2dca38c965c1b587f5d975545cf0ecc144a3d0f0852a2c02ab4efaf1589401",     "permitted_ops": [       `

### `E12.2d.read_fans_gov` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.fans_summer", "read_mode": "governing", "role": "contributor", "purpose": "E12.2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "E12.2",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "7c2dca38c965c1b587f5d975545cf0ecc144a3d0f0852a2c02ab4efaf1589401",     "permitted_ops": [       `

### `E12.2e.read_fans_head` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.fans_summer", "read_mode": "head", "role": "contributor", "purpose": "E12.2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "E12.2",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "7c2dca38c965c1b587f5d975545cf0ecc144a3d0f0852a2c02ab4efaf1589401",     "permitted_ops": [       `

### `E12.3.graham_env2_stale` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --event-id evt-0074 --supersedes evt-0060 --role approver --actor graham.cole --rationale Attempt accept stale [ENV-2] before rerun`
- **Exit code:** `2` | **Mutations:** `+0` (`76 -> 76`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': status='stale', membership_stale=False, missing=None, stale=['case.m-summer'], provisional=[]",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [     "INV-25.envelope_incomplet`

### `E12.4.run_orc_unit` (RS-PLANT, MCP, aspen)
- **Command:** `MCP cases_run {"binding_id": "calc.orc_unit", "role": "contributor", "actor": "aspen", "rationale": "Incremental run after m-summer edit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`76 -> 77`)
- **Log SHA-256:** `1deb39f7e08ef6bf266aa644c45155a982b806058455dd5c7eddd39af60663e3` -> `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.m-summer"   ],   "skipped_fresh": [     "case.a-winter",     "case.b-summer",     "case.nominal",     "case.z-winter"   ],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contrib`

### `E12.5.graham_superseded_sum1` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field result --operating-case case.m-summer --event-id evt-0053 --supersedes evt-0059 --role approver --actor graham.cole --rationale Attempt accept `
- **Exit code:** `2` | **Mutations:** `+0` (`77 -> 77`)
- **Log SHA-256:** `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b` -> `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b`
- **Rule codes:** `INV-23.superseded_fact`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.superseded_fact] cannot accept superseded run 'evt-0053' for 'calc.orc_unit' case 'case.m-summer'; current run is 'evt-0077'",   "rule_code": "INV-23.superseded_fact",   "rule_codes": [     "INV-23.superseded_fact"   ],   "exit_code": 2 }`

### `E12.6a.graham_superseded_env1` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "event_id": "evt-0053", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Attempt accept superseded [ENV-1]"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mc`
- **Exit code:** `1` | **Mutations:** `+0` (`77 -> 77`)
- **Log SHA-256:** `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b` -> `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envel`

### `E12.6b.graham_superseded_env2` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "event_id": "evt-0074", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Attempt accept superseded [ENV-2]"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mc`
- **Exit code:** `1` | **Mutations:** `+0` (`77 -> 77`)
- **Log SHA-256:** `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b` -> `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envel`

### `E12.7.graham_wrong_supersedes` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field result --operating-case case.m-summer --event-id evt-0077 --supersedes evt-0056 --role approver --actor graham.cole --rationale Attempt superse`
- **Exit code:** `3` | **Mutations:** `+0` (`77 -> 77`)
- **Log SHA-256:** `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b` -> `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b`
- **Rule codes:** `INV-23.acceptance_conflict`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_conflict] acceptance base ('evt-0056') does not match current governing acceptance 'evt-0059' (entity_version=1) on calc.orc_unit.result",   "rule_code": "INV-23.acceptance_conflict",   "rule_codes": [     "INV-23.acceptance_conflict"   ],   "`

### `E12.8a.graham_sum3` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.m-summer", "event_id": "evt-0077", "supersedes": "evt-0059", "role": "approver", "actor": "graham.cole", "rationale": "Accept [SUM-3] superseding [SUM-A1]"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json -`
- **Exit code:** `0` | **Mutations:** `+1` (`77 -> 78`)
- **Log SHA-256:** `1e49e5959dd737dd378f6a52e1bca3ddf209783e8853af3910959c4dd33e979b` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept [SUM-3] superseding [SUM-A1]",       "payload": {         "field": "result",         "stage": "des`

### `E12.8b.graham_env3` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "event_id": "evt-0077", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Accept [ENV-3] superseding [ENV-A2]"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole `
- **Exit code:** `1` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.nominal', 'case.z-winter'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"],`

### `CP2.cli.env` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases envelope calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `CP2.mcp.env` (RS-PLANT, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.orc_unit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `CP2.cli.cset` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case-set show cset.geoth`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "ok": true,   "case_set": {     "id": "cset.geoth",     "mode": "dynamic",     "query": {       "categories": [         "generation"       ]     },     "case_ids": [],     "rationale": "Active Unit G-3 generation cases",     "lifecycle_state": "active",     "event_id": "evt-0045",     "resolved_members": [       "c`

### `CP2.mcp.cset` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_set_list {} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "ok": true,   "case_sets": [     {       "id": "cset.geoth",       "mode": "dynamic",       "query": {         "categories": [           "generation"         ]       },       "case_ids": [],       "rationale": "Active Unit G-3 generation cases",       "lifecycle_state": "active",       "event_id": "evt-0045",      `

### `CP2.cli.head_probe` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.head_probe --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "856f33576f9e348354fe2b6a4473204a4937103227f7ba7bb0488e1324b2ff0c",     "permitted_ops": [       "`

### `CP2.mcp.head_probe` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.head_probe", "role": "contributor", "purpose": "CP2"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`78 -> 78`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "CP2",     "input_set": "@head",     "input_set_hash": "ee7c6b3b77f5a7277f37569d3ad83dacfb4a76bcc3814e4db42348738079b0d5",     "log_head": "856f33576f9e348354fe2b6a4473204a4937103227f7ba7bb0488e1324b2ff0c",     "permitted_ops": [       "d`

### `E13.1a.run_dispatch` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.dispatch --role contributor --actor aspen --rationale Run calc.dispatch`
- **Exit code:** `0` | **Mutations:** `+1` (`78 -> 79`)
- **Log SHA-256:** `3da8de97be34467be26d8fedfad449d7b31f12942ed7d8101365abc79476b2ae` -> `7bc25682a7f44fbb520d7da5b351b0ce758a351494a822623cc27f50f26ba0fd`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.dispatch",   "executed": [     "case.a-winter",     "case.b-summer",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.dispatch",     "actor": "aspen",     "role": "contribut`

### `E13.1b.run_fans_summer` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fans_summer --role contributor --actor aspen --rationale Run calc.fans_summer`
- **Exit code:** `0` | **Mutations:** `+1` (`79 -> 80`)
- **Log SHA-256:** `7bc25682a7f44fbb520d7da5b351b0ce758a351494a822623cc27f50f26ba0fd` -> `28a3b09da92ac8ea72bcabf8b71904e3245f0aae50d0834d11443e29eb531b73`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_summer",       "action": "recorded",       "event_id": "evt-0080",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E13.1c.run_fleet_sum` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fleet_sum --role contributor --actor aspen --rationale Run calc.fleet_sum`
- **Exit code:** `0` | **Mutations:** `+1` (`80 -> 81`)
- **Log SHA-256:** `28a3b09da92ac8ea72bcabf8b71904e3245f0aae50d0834d11443e29eb531b73` -> `34cde0f455a5bf4f44aeb0c620e2a215ad366981fd22a984f1e025c908875a92`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fleet_sum",       "action": "recorded",       "event_id": "evt-0081",       "engine": "fleet_total@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E13.1d.run_fans_peak` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fans_peak --role contributor --actor aspen --rationale Run calc.fans_peak`
- **Exit code:** `0` | **Mutations:** `+1` (`81 -> 82`)
- **Log SHA-256:** `34cde0f455a5bf4f44aeb0c620e2a215ad366981fd22a984f1e025c908875a92` -> `d94d4dbcaf903fcc11adc94525d55ef493aae1ccee8f2bfa02af3adcb6677e0f`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_peak",       "action": "recorded",       "event_id": "evt-0082",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E13.2.acc_disp.case.a-winter` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.a-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch case.a-winter"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`82 -> 83`)
- **Log SHA-256:** `d94d4dbcaf903fcc11adc94525d55ef493aae1ccee8f2bfa02af3adcb6677e0f` -> `ba688b10c46b7c2bc1dd161ed084cc0df81aa151a170c1379ab42859050bf073`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch case.a-winter",       "payload": {         "field": "result",         "stage": "desi`

### `E13.2.acc_disp.case.b-summer` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.b-summer", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch case.b-summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`83 -> 84`)
- **Log SHA-256:** `ba688b10c46b7c2bc1dd161ed084cc0df81aa151a170c1379ab42859050bf073` -> `5e1bc56fc8b2b94f62c136a3e50a3fb06e963497c5755c88bad08be1625c4917`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch case.b-summer",       "payload": {         "field": "result",         "stage": "desi`

### `E13.2.acc_disp.case.m-summer` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.m-summer", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch case.m-summer"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`84 -> 85`)
- **Log SHA-256:** `5e1bc56fc8b2b94f62c136a3e50a3fb06e963497c5755c88bad08be1625c4917` -> `4b4d06c6e4269cf1c09c193176fca576dbc235b9e3bfd75a8faf9f17c012de0d`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch case.m-summer",       "payload": {         "field": "result",         "stage": "desi`

### `E13.2.acc_disp.case.nominal` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch case.nominal"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`85 -> 86`)
- **Log SHA-256:** `4b4d06c6e4269cf1c09c193176fca576dbc235b9e3bfd75a8faf9f17c012de0d` -> `9650a1fad1fcafa53cb99f9290ddad90097aec5676492c0566d08c9b583d0e5e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch case.nominal",       "payload": {         "field": "result",         "stage": "desig`

### `E13.2.acc_disp.case.z-winter` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.z-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch case.z-winter"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`86 -> 87`)
- **Log SHA-256:** `9650a1fad1fcafa53cb99f9290ddad90097aec5676492c0566d08c9b583d0e5e` -> `c9a21ec31df1d1047d6d7311c3d9e0f214deeca1f9e0812cc0519ccb28f9f0e3`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch case.z-winter",       "payload": {         "field": "result",         "stage": "desi`

### `E13.2.acc_disp.env` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "envelope", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.dispatch envelope"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`87 -> 88`)
- **Log SHA-256:** `c9a21ec31df1d1047d6d7311c3d9e0f214deeca1f9e0812cc0519ccb28f9f0e3` -> `72aa618657df11fc649015ccd6a3d78b6bde09045bda0592a79ddacb97e454a1`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.dispatch envelope",       "payload": {         "field": "envelope",         "stage": "design"`

### `E13.2.acc.calc.fans_summer.air_flow` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fans_summer", "field": "air_flow", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.fans_summer.air_flow"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`88 -> 89`)
- **Log SHA-256:** `72aa618657df11fc649015ccd6a3d78b6bde09045bda0592a79ddacb97e454a1` -> `8689ff78c2f73c632a53a8b2cce9d8c3300640adaec7038d2903b35732a7a30a`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fans_summer",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fans_summer.air_flow",       "payload": {         "field": "air_flow",         "stage": "d`

### `E13.2.acc.calc.fleet_sum.case_count` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fleet_sum", "field": "case_count", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.fleet_sum.case_count"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`89 -> 90`)
- **Log SHA-256:** `8689ff78c2f73c632a53a8b2cce9d8c3300640adaec7038d2903b35732a7a30a` -> `6294be4699eb0a31436ceb4092f93d3fb57dcc5465c25457a8289027df9967a1`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fleet_sum.case_count",       "payload": {         "field": "case_count",         "stage": "d`

### `E13.2.acc.calc.fleet_sum.total_gross` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fleet_sum", "field": "total_gross", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.fleet_sum.total_gross"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`90 -> 91`)
- **Log SHA-256:** `6294be4699eb0a31436ceb4092f93d3fb57dcc5465c25457a8289027df9967a1` -> `61ad87c367f10d649e5ecd88240b785db5dbf7a4eab747886243f5e980661a48`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fleet_sum.total_gross",       "payload": {         "field": "total_gross",         "stage": `

### `E13.2.acc.calc.fans_peak.air_flow` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fans_peak", "field": "air_flow", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.fans_peak.air_flow"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`91 -> 92`)
- **Log SHA-256:** `61ad87c367f10d649e5ecd88240b785db5dbf7a4eab747886243f5e980661a48` -> `40abd3935c7dd35a52c1bd68ba672509518a80ddcab477ed1f11426e7441b172`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fans_peak",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fans_peak.air_flow",       "payload": {         "field": "air_flow",         "stage": "desig`

### `E13.3.run_dispatch_noop` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.dispatch --role contributor --actor aspen --rationale Second run no changes`
- **Exit code:** `0` | **Mutations:** `+0` (`92 -> 92`)
- **Log SHA-256:** `40abd3935c7dd35a52c1bd68ba672509518a80ddcab477ed1f11426e7441b172` -> `40abd3935c7dd35a52c1bd68ba672509518a80ddcab477ed1f11426e7441b172`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.dispatch",   "executed": [],   "skipped_fresh": [     "case.a-winter",     "case.b-summer",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "envelope": {     "binding_id": "calc.dispatch",     "case_set": "cset.geoth",     "membership_hash": "7ac3fc7a39c2d059c47d89`

### `E14.1a.def_blowout` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case define case.blowout --category generation --overrides {"eq.orc_g3": {"brine_flow": {"value": 6600, "unit": "kg/min"}}} --role contributor --actor aspen --rationale Define case.blowout (110`
- **Exit code:** `0` | **Mutations:** `+1` (`92 -> 93`)
- **Log SHA-256:** `40abd3935c7dd35a52c1bd68ba672509518a80ddcab477ed1f11426e7441b172` -> `07d46d7835fe4006d1ce6cf45b8fbd7435b935ce7c900b7c37a945e95062910b`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.blowout",     "actor": "aspen",     "role": "contributor",     "rationale": "Define case.blowout (110 kg/s)",     "payload": {       "label": "case.blowout",       "category": "generation",       "extends": null,       "sc`

### `E14.1b.act_blowout` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case activate case.blowout --reason Activate blowout case --role approver --actor graham.cole --rationale Activate case.blowout`
- **Exit code:** `0` | **Mutations:** `+1` (`93 -> 94`)
- **Log SHA-256:** `07d46d7835fe4006d1ce6cf45b8fbd7435b935ce7c900b7c37a945e95062910b` -> `dc85b209e9e67e6bf2fecdda6127648c8f5488edfd2b89443d02a4a53e9a1261`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.blowout",     "actor": "graham.cole",     "role": "approver",     "rationale": "Activate case.blowout",     "payload": {       "reason": "Activate blowout case"     },     "evidence": [],     "parents": [],     "status":`

### `E14.1c.run_orc_blowout` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.orc_unit --role contributor --actor aspen --rationale Run calc.orc_unit with case.blowout`
- **Exit code:** `0` | **Mutations:** `+1` (`94 -> 95`)
- **Log SHA-256:** `dc85b209e9e67e6bf2fecdda6127648c8f5488edfd2b89443d02a4a53e9a1261` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.b-summer",     "case.blowout",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",   `

### `E14.2.tessa_vv_blowout` (RS-PLANT, MCP, tessa.lind)
- **Command:** `MCP propose {"type": "vv.recorded", "subject": "calc.orc_unit", "payload": {"method": "analysis", "result": "pass", "purpose": "Verify case.blowout", "operating_case": "case.blowout"}, "role": "qualifier", "actor": "tessa.lind", "rationale": "Attempt verify out-of-envelope case.blowout"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-`
- **Exit code:** `1` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `INV-24.outside_validity_envelope`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.outside_validity_envelope] vv.recorded referencing calc.orc_unit of out-of-validity-envelope case 'case.blowout' on 'calc.orc_unit' is forbidden (brine_flow=110.0 kg/s above max 100 kg/s); use --as-working-basis", "rule_code": "INV-24.outside_validity_envelope"`

### `E14.3.graham_app_blowout` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole propose --type approval.recorded --subject calc.orc_unit --payload {"decision": "approved", "operating_case": "case.blowout"} --role approver --actor graham.cole --rationale Attempt appro`
- **Exit code:** `2` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `INV-24.outside_validity_envelope`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] approval.recorded referencing calc.orc_unit of out-of-validity-envelope case 'case.blowout' on 'calc.orc_unit' is forbidden (brine_flow=110.0 kg/s above max 100 kg/s); use --as-working-basis",   "rule_code": "INV-24.outside_val`

### `E14.4.graham_acc_blowout` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.blowout", "role": "approver", "actor": "graham.cole", "rationale": "Attempt accept out-of-envelope case.blowout"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `INV-24.outside_validity_envelope`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.outside_validity_envelope] fact.accepted referencing calc.orc_unit of out-of-validity-envelope case 'case.blowout' on 'calc.orc_unit' is forbidden (brine_flow=110.0 kg/s above max 100 kg/s); use --as-working-basis", "rule_code": "INV-24.outside_validity_envelop`

### `E14.5.graham_env_blowout` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --supersedes evt-0060 --role approver --actor graham.cole --rationale Attempt accept envelope with out-of-envelope blowout`
- **Exit code:** `2` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `INV-24.outside_validity_envelope`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] envelope acceptance of out-of-validity-envelope case 'case.blowout' on 'calc.orc_unit' is forbidden (brine_flow=110.0 kg/s above max 100 kg/s); use --as-working-basis",   "rule_code": "INV-24.outside_validity_envelope",   "rule`

### `E14.6.cedar_na_blowout` (RS-PLANT, MCP, cedar)
- **Command:** `MCP propose {"type": "case.not_applicable_declared", "subject": "calc.orc_unit", "payload": {"binding_id": "calc.orc_unit", "case_id": "case.blowout", "reason": "Blowout diverts to brine pond"}, "role": "approver", "actor": "cedar", "rationale": "Agent attempts mark-na"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PL`
- **Exit code:** `1` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.not_applicable_declared (store) for 'calc.orc_unit' (triggered by signoff_registry:case.not_applicable_declared) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human`

### `E14.7.miles_na_blowout` (RS-PLANT, CLI, miles.brennan)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-miles-brennan case mark-na calc.orc_unit case.blowout --reason Blowout diverts to brine pond --role contributor --actor miles.brennan --rationale Contributor attempts mark-na`
- **Exit code:** `2` | **Mutations:** `+0` (`95 -> 95`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5`
- **Rule codes:** `FR-22.authority_role_denied`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.authority_role_denied] role 'contributor' cannot perform 'case.not_applicable_declared' on 'calc.orc_unit' (store); allowed=['admin', 'approver', 'architect', 'governance', 'lead'`

### `E14.8a.graham_na_blowout` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case mark-na calc.orc_unit case.blowout --reason Blowout diverts to brine pond --role approver --actor graham.cole --rationale Blowout diverts to brine pond`
- **Exit code:** `0` | **Mutations:** `+1` (`95 -> 96`)
- **Log SHA-256:** `b1a3a53cf1812da333db83413187e148502d419301dceb6c0ca3bce4a9bb95e5` -> `bcb5e22782b3737bcb194eda0b773440012d95572146978e22a764619b4d2503`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.orc_unit",     "actor": "graham.cole",     "role": "approver",     "rationale": "Blowout diverts to brine pond",     "payload": {       "case_id": "case.blowout",       "reason": "Blowout diverts to brine p`

### `E14.8b.run_orc_post_na` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.orc_unit --role contributor --actor aspen --rationale Run calc.orc_unit after NA`
- **Exit code:** `0` | **Mutations:** `+1` (`96 -> 97`)
- **Log SHA-256:** `bcb5e22782b3737bcb194eda0b773440012d95572146978e22a764619b4d2503` -> `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.b-summer",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contribut`

### `E14.8c.graham_env_a4` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --supersedes evt-0060 --role approver --actor graham.cole --rationale Accept [ENV-A4]`
- **Exit code:** `2` | **Mutations:** `+0` (`97 -> 97`)
- **Log SHA-256:** `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954` -> `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.b-summer', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result",   "rule_code": "INV-25.envelope_incomplete",   `

### `E15.1a.leg_mig_status` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost cases migrate`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71`
- **Output excerpt:** `{   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [],     "candidate_multicase_bindings": [       {         "engine": "orc_cycle",         "purpose": "",         "legacy_binding_ids": [           "calc.old_spring",           "calc.old`

### `E15.1b.read.calc.old_winter` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost read calc.old_winter --role admin`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "dc2f02d5f05cfc281fd59658d32700afc09d9436427fbf7e3361f941adcccf14",     "log_head": "bfe95e78524681a581e0ef51dcf5832157da6d6b01bacafc4dfeee17a00ce88a",     "permitted_ops": [       "discov`

### `E15.1b.read.calc.old_spring` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost read calc.old_spring --role admin`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "dc2f02d5f05cfc281fd59658d32700afc09d9436427fbf7e3361f941adcccf14",     "log_head": "bfe95e78524681a581e0ef51dcf5832157da6d6b01bacafc4dfeee17a00ce88a",     "permitted_ops": [       "discov`

### `E15.1b.read.calc.old_summer` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost read calc.old_summer --role admin`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "dc2f02d5f05cfc281fd59658d32700afc09d9436427fbf7e3361f941adcccf14",     "log_head": "bfe95e78524681a581e0ef51dcf5832157da6d6b01bacafc4dfeee17a00ce88a",     "permitted_ops": [       "discov`

### `E15.2.leg_mig_preview` (RS-LEGACY, MCP, nadia.frost)
- **Command:** `MCP cases_migrate {"apply": false, "case_map": {"season-winter": "case.g1-winter", "season-spring": "case.g1-spring", "season-summer": "case.g1-summer"}, "case_set": "cset.g1", "binding_id": "calc.g1_unit", "role": "admin", "actor": "nadia.frost", "rationale": "Preview RS-LEGACY migration"} (flags: --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redst`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71`
- **Output excerpt:** `{   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [       {         "case_id": "case.g1-spring",         "source_input_set": "season-spring",         "extends": null,         "category": "migrated",         "override_entity_count": 1,`

### `E15.3a.leg_def_set_g1_sz` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost propose --type input_set.defined --subject set-g1-sz --payload {"kind": "baseline", "title": "Unit G-1 Sizing", "members": {"eq.old_g1": 1}} --role admin --actor nadia.frost --rationale`
- **Exit code:** `0` | **Mutations:** `+1` (`23 -> 24`)
- **Log SHA-256:** `d3abd7991696edaac626449f477d9047a0034b6da02387ffdb4988c679767a71` -> `794a66f25925fe6b7d8ef1127103c34e306f017615016b72a9404d1c34e3c02e`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-g1-sz",     "actor": "nadia.frost",     "role": "admin",     "timestamp": "2036-04-11T12:20:00Z",     "rationale": "Define set-g1-sz",     "evidence": [       {         "kind": "note",         "ref": "RS-ORC-52" `

### `E15.3b.leg_bind_g1_fans` (RS-LEGACY, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-aspen bind-calc --id calc.g1_fans --input-set set-g1-sz --tool acc_fans --tool-version 1.0.0 --calculator-id calculator:acc_fans --calculator-version 1.0.0 --code-sha256 ddca3c79abba01a818d7a190979`
- **Exit code:** `0` | **Mutations:** `+1` (`24 -> 25`)
- **Log SHA-256:** `794a66f25925fe6b7d8ef1127103c34e306f017615016b72a9404d1c34e3c02e` -> `7a41eee938e097741f5959be99320c3cad6c72139166ee0ef1a3252065372d97`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.g1_fans",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-11T12:20:00Z",     "rationale": "Bind calc.g1_fans",     "evidence": [       {         "kind": "calc_spec",         "ref": "calcs/acc`

### `E15.3c.leg_run_g1_fans` (RS-LEGACY, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-aspen recompute --input-set set-g1-sz --binding calc.g1_fans --role contributor --actor aspen --rationale Run calc.g1_fans`
- **Exit code:** `0` | **Mutations:** `+1` (`25 -> 26`)
- **Log SHA-256:** `7a41eee938e097741f5959be99320c3cad6c72139166ee0ef1a3252065372d97` -> `186d3e2bbbf0c2cd673118fbfcf88f163af2927f6ab50fb3107df3cd077506d9`
- **Output excerpt:** `{   "input_set": "set-g1-sz",   "dry_run": false,   "actions": [     {       "binding": "calc.g1_fans",       "action": "recorded",       "event_id": "evt-0026",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E15.4.leg_bind_g1_wrong` (RS-LEGACY, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.g1_wrong", "input_set": "set-g1-sz", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:season-summer/calc.old_winter"], "role": "contributor", "actor": "aspen", "rationale": "Wrong input set for calc.old_wint`
- **Exit code:** `1` | **Mutations:** `+0` (`26 -> 26`)
- **Log SHA-256:** `186d3e2bbbf0c2cd673118fbfcf88f163af2927f6ab50fb3107df3cd077506d9` -> `186d3e2bbbf0c2cd673118fbfcf88f163af2927f6ab50fb3107df3cd077506d9`
- **Rule codes:** `INV-25.unknown_calc_binding`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:season-summer/calc.old_winter' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}`

### `E15.5.leg_mig_apply` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost cases migrate --apply --case-map {"season-winter": "case.g1-winter", "season-spring": "case.g1-spring", "season-summer": "case.g1-summer"} --case-set cset.g1 --binding-id calc.g1_unit -`
- **Exit code:** `0` | **Mutations:** `+6` (`26 -> 32`)
- **Log SHA-256:** `186d3e2bbbf0c2cd673118fbfcf88f163af2927f6ab50fb3107df3cd077506d9` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "event": {     "type": "cases.migrated",     "subject": "project.rs_legacy",     "actor": "nadia.frost",     "role": "admin",     "rationale": "Apply RS-LEGACY migration",     "payload": {       "mode": "explicit",       "candidate_cases": 3,       "candidate_multicase_bindings": 1,       "inferred_ap`

### `E15.6a.leg_mig_preview2` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost cases migrate --case-map {"season-winter": "case.g1-winter", "season-spring": "case.g1-spring", "season-summer": "case.g1-summer"} --case-set cset.g1 --binding-id calc.g1_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "preview": true,   "plan": {     "already_migrated": true,     "builtin_case": "case.normal",     "candidate_cases": [       {         "case_id": "case.g1-spring",         "source_input_set": "season-spring",         "extends": null,         "category": "migrated",         "override_entity_count": 1, `

### `E15.6b.leg_mig_apply2` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost cases migrate --apply --case-map {"season-winter": "case.g1-winter", "season-spring": "case.g1-spring", "season-summer": "case.g1-summer"} --case-set cset.g1 --binding-id calc.g1_unit -`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "already_migrated": true,   "event": null,   "events": [],   "plan": {     "already_migrated": true,     "builtin_case": "case.normal",     "candidate_cases": [       {         "case_id": "case.g1-spring",         "source_input_set": "season-spring",         "extends": null,         "category": "migra`

### `E15.7.cedar_app_g1_sum` (RS-LEGACY, MCP, cedar)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "calc.g1_unit", "payload": {"decision": "approved", "operating_case": "case.g1-summer"}, "role": "approver", "actor": "cedar", "rationale": "Agent attempts approve case.g1-summer"} (flags: --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-toke`
- **Exit code:** `1` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (domain_entity) for 'calc.g1_unit' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_requ`

### `E16.1.cedar_retire_bsum` (RS-PLANT, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-cedar case retire case.b-summer --reason Duplicate summer case retired --role approver --actor cedar --rationale Duplicate summer case retired`
- **Exit code:** `2` | **Mutations:** `+0` (`97 -> 97`)
- **Log SHA-256:** `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954` -> `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954`
- **Rule codes:** `FR-22.human_principal_required, INV-25.case_governance_requires_human`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.retired (store) for 'case.b-summer' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.reti`

### `E16.2a.graham_retire_bsum` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.b-summer --reason Duplicate summer case retired --role approver --actor graham.cole --rationale Duplicate summer case retired`
- **Exit code:** `0` | **Mutations:** `+1` (`97 -> 98`)
- **Log SHA-256:** `4671325b7aecad28a8cd7bb3686072c82f8a304e4228060e015f7609323c9954` -> `e515a9a5e5b46ea44bc036e22476f499e710de8d8bac78fa6a9f5240eff47f60`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.b-summer",     "actor": "graham.cole",     "role": "approver",     "rationale": "Duplicate summer case retired",     "payload": {       "reason": "Duplicate summer case retired"     },     "evidence": [],     "parents": []`

### `E16.2b.graham_retire_blowout` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.blowout --reason Diversion study closed --role approver --actor graham.cole --rationale Diversion study closed`
- **Exit code:** `0` | **Mutations:** `+1` (`98 -> 99`)
- **Log SHA-256:** `e515a9a5e5b46ea44bc036e22476f499e710de8d8bac78fa6a9f5240eff47f60` -> `37db762575639f1b6303de66c95c40097927844544a2017f62bd6efb68ffa2c7`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.blowout",     "actor": "graham.cole",     "role": "approver",     "rationale": "Diversion study closed",     "payload": {       "reason": "Diversion study closed"     },     "evidence": [],     "parents": [],     "status":`

### `E16.3.graham_env_before_rerun` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Attempt accept stale envelope after retirement"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`99 -> 99`)
- **Log SHA-256:** `37db762575639f1b6303de66c95c40097927844544a2017f62bd6efb68ffa2c7` -> `37db762575639f1b6303de66c95c40097927844544a2017f62bd6efb68ffa2c7`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': status='stale', membership_stale=True, missing=None, stale=['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'], provisional=[]", "rule_code": "INV-25.envelope_incomplete", "rule_co`

### `E16.4a.run_orc_post_retire` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.orc_unit --role contributor --actor aspen --rationale Rerun calc.orc_unit after retirement`
- **Exit code:** `0` | **Mutations:** `+1` (`99 -> 100`)
- **Log SHA-256:** `37db762575639f1b6303de66c95c40097927844544a2017f62bd6efb68ffa2c7` -> `ee71ee56f4f18ddbca6ee21c4bda2418ed03721afc7879ee3f9e1dd1c59c0d18`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contributor",     "rationale":`

### `E16.4b.graham_env_a5` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.orc_unit --field envelope --supersedes evt-0060 --role approver --actor graham.cole --rationale Accept [ENV-A5]`
- **Exit code:** `2` | **Mutations:** `+0` (`100 -> 100`)
- **Log SHA-256:** `ee71ee56f4f18ddbca6ee21c4bda2418ed03721afc7879ee3f9e1dd1c59c0d18` -> `ee71ee56f4f18ddbca6ee21c4bda2418ed03721afc7879ee3f9e1dd1c59c0d18`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.a-winter', 'case.m-summer', 'case.nominal', 'case.z-winter'] have no accepted per-case result",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [  `

### `E16.5a.run_dispatch` (RS-PLANT, MCP, aspen)
- **Command:** `MCP cases_run {"binding_id": "calc.dispatch", "role": "contributor", "actor": "aspen", "rationale": "Rerun dispatch"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`100 -> 101`)
- **Log SHA-256:** `ee71ee56f4f18ddbca6ee21c4bda2418ed03721afc7879ee3f9e1dd1c59c0d18` -> `78140ef0e92d78e140d3ca6fc9834e389ccc372f0163a2af17a8709397cd2ea1`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.dispatch",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal",     "case.z-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.dispatch",     "actor": "aspen",     "role": "contributor",     "rationale":`

### `E16.5b.recomp_sizing` (RS-PLANT, MCP, aspen)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "aspen", "rationale": "Rerun sizing bindings"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+2` (`101 -> 103`)
- **Log SHA-256:** `78140ef0e92d78e140d3ca6fc9834e389ccc372f0163a2af17a8709397cd2ea1` -> `d40f67b45502a25391962c9754aabc9005afacda6aa1d8ad8e995deb40eb1fc8`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.dispatch",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.fans_summer",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.head_probe`

### `E16.5c.bind_well_b_fans` (RS-PLANT, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.well_b_fans", "input_set": "set-sizing", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:set-well-b/calc.well_b"], "role": "contributor", "actor": "aspen", "rationale": "Bind calc.well_b_fans"} (flags: --ro`
- **Exit code:** `0` | **Mutations:** `+1` (`103 -> 104`)
- **Log SHA-256:** `d40f67b45502a25391962c9754aabc9005afacda6aa1d8ad8e995deb40eb1fc8` -> `3cf89acfbed55c447ff1828fbd8592bc5aea85e03a3f56c323c8a0dd879bc2ea`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.well_b_fans",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-11T13:20:00Z",     "rationale": "Bind calc.well_b_fans",     "evidence": [       {         "kind": "calc_spec",         "ref": "c`

### `E16.5d.run_well_b_fans` (RS-PLANT, MCP, aspen)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "aspen", "rationale": "Run calc.well_b_fans"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`104 -> 105`)
- **Log SHA-256:** `3cf89acfbed55c447ff1828fbd8592bc5aea85e03a3f56c323c8a0dd879bc2ea` -> `5e70b52384fbc73d833b542da20c4ead66520863a37bc976956b8354d241e4cb`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.dispatch",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.fans_peak",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.fans_summer"`

### `E16.5e.acc_well_b_fans` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.well_b_fans", "field": "air_flow", "role": "approver", "actor": "graham.cole", "rationale": "Accept calc.well_b_fans"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`105 -> 106`)
- **Log SHA-256:** `5e70b52384fbc73d833b542da20c4ead66520863a37bc976956b8354d241e4cb` -> `3ad3cda8ee146e2219297fc0223b63d7cb2e70bdac70679b88e0b2f45aaaafd3`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.well_b_fans",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.well_b_fans",       "payload": {         "field": "air_flow",         "stage": "design",  `

### `E16.5f.acc_disp.case.a-winter` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.a-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated dispatch case.a-winter", "supersedes": "evt-0083"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-g`
- **Exit code:** `0` | **Mutations:** `+1` (`106 -> 107`)
- **Log SHA-256:** `3ad3cda8ee146e2219297fc0223b63d7cb2e70bdac70679b88e0b2f45aaaafd3` -> `9d1443152e562239909560c3bde4f2aac39082e0ebb40bbb23aed44d51ae4dec`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated dispatch case.a-winter",       "payload": {         "field": "result",         "stage": "d`

### `E16.5f.acc_disp.case.m-summer` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.m-summer", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated dispatch case.m-summer", "supersedes": "evt-0085"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-g`
- **Exit code:** `0` | **Mutations:** `+1` (`107 -> 108`)
- **Log SHA-256:** `9d1443152e562239909560c3bde4f2aac39082e0ebb40bbb23aed44d51ae4dec` -> `9dc2288fa40814399db7601f36126bbcf3cf9894a9b050f60d3841fe6af81493`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated dispatch case.m-summer",       "payload": {         "field": "result",         "stage": "d`

### `E16.5f.acc_disp.case.nominal` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated dispatch case.nominal", "supersedes": "evt-0086"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-gra`
- **Exit code:** `0` | **Mutations:** `+1` (`108 -> 109`)
- **Log SHA-256:** `9dc2288fa40814399db7601f36126bbcf3cf9894a9b050f60d3841fe6af81493` -> `c09ef8719867871fddc07b46558c162ff30ecd52082942c072c40f3840663a6b`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated dispatch case.nominal",       "payload": {         "field": "result",         "stage": "de`

### `E16.5f.acc_disp.case.z-winter` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "result", "operating_case": "case.z-winter", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated dispatch case.z-winter", "supersedes": "evt-0087"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-g`
- **Exit code:** `0` | **Mutations:** `+1` (`109 -> 110`)
- **Log SHA-256:** `c09ef8719867871fddc07b46558c162ff30ecd52082942c072c40f3840663a6b` -> `8040875b468ad0c2f20dfae60f1d5c85dba9b53b5da00464d041013c27cda676`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated dispatch case.z-winter",       "payload": {         "field": "result",         "stage": "d`

### `E16.5g.acc_disp_env` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.dispatch", "field": "envelope", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated dispatch envelope", "supersedes": "evt-0088"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`110 -> 111`)
- **Log SHA-256:** `8040875b468ad0c2f20dfae60f1d5c85dba9b53b5da00464d041013c27cda676` -> `0f270f1ac12c7015bb9987df85f0faf8037300807ac08c7e4050f36be73ff7c2`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated dispatch envelope",       "payload": {         "field": "envelope",         "stage": "desi`

### `E16.5h.acc_fleet.case_count` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fleet_sum", "field": "case_count", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated fleet_sum.case_count", "supersedes": "evt-0090"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`111 -> 112`)
- **Log SHA-256:** `0f270f1ac12c7015bb9987df85f0faf8037300807ac08c7e4050f36be73ff7c2` -> `5157fd9385457028e07d22ded736c47fc796e723c15beea1d672c99bdb953e18`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated fleet_sum.case_count",       "payload": {         "field": "case_count",         "stage":`

### `E16.5h.acc_fleet.total_gross` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.fleet_sum", "field": "total_gross", "role": "approver", "actor": "graham.cole", "rationale": "Accept updated fleet_sum.total_gross", "supersedes": "evt-0091"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`112 -> 113`)
- **Log SHA-256:** `5157fd9385457028e07d22ded736c47fc796e723c15beea1d672c99bdb953e18` -> `338a5fc96b6b3bd08e1c47fbcabf8573aab7d1ce588af61d3a22db44bb1dbe53`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept updated fleet_sum.total_gross",       "payload": {         "field": "total_gross",         "stage`

### `E16.6a.def_view_orc` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen propose --type view.defined --subject view.orc_unit --input-set set-orc --payload {"renderer": "agent_brief", "title": "Unit G-3 ORC Calculation Sheet", "document_class": "calc_sheet", "input_s`
- **Exit code:** `0` | **Mutations:** `+1` (`113 -> 114`)
- **Log SHA-256:** `338a5fc96b6b3bd08e1c47fbcabf8573aab7d1ce588af61d3a22db44bb1dbe53` -> `69ac777f02fbeb59dce52069ee307f62fd67b485c9111160b2de95cd74b60bb3`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.orc_unit",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-11T13:20:00Z",     "rationale": "Define calc sheet view.orc_unit",     "evidence": [       {         "kind": "note",         "ref"`

### `E16.6b.create_ho` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost baseline create baseline.g3_handover --freeze-kind handover_freeze --required-parties owner,contractor --role admin --actor nadia.frost --rationale Create Unit G-3 handover freeze baselin`
- **Exit code:** `0` | **Mutations:** `+2` (`114 -> 116`)
- **Log SHA-256:** `69ac777f02fbeb59dce52069ee307f62fd67b485c9111160b2de95cd74b60bb3` -> `81d31838180b267e80736f7fb100fa0c963d665a0c3ec36ec48e211a6fb0d650`
- **Output excerpt:** `{   "appended": true,   "baseline_id": "baseline.g3_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.g3_handover",     "actor": "nadia.frost",     "role": "admin",     "timestamp": "2036-04-11T13:20:00Z",     "rationale": "Create Unit G-3 handover freeze baseline",     "evidence": [     `

### `E16.6c.sign_contractor` (RS-PLANT, CLI, miles.brennan)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-miles-brennan baseline sign baseline.g3_handover --party contractor --role contributor --actor miles.brennan --rationale Contractor signs handover freeze`
- **Exit code:** `0` | **Mutations:** `+1` (`116 -> 117`)
- **Log SHA-256:** `81d31838180b267e80736f7fb100fa0c963d665a0c3ec36ec48e211a6fb0d650` -> `546d38da2b8abf676171e73b8e3dce1c44273ce06b0b67545dd2928ed4567971`
- **Output excerpt:** `{   "ok": true,   "event_id": "evt-0117",   "baseline_id": "baseline.g3_handover",   "party": "contractor",   "freeze_state": "pending_signatures",   "signatures": [     "contractor"   ] }`

### `E16.6d.sign_owner` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost baseline sign baseline.g3_handover --party owner --role admin --actor nadia.frost --rationale Owner signs handover freeze`
- **Exit code:** `0` | **Mutations:** `+1` (`117 -> 118`)
- **Log SHA-256:** `546d38da2b8abf676171e73b8e3dce1c44273ce06b0b67545dd2928ed4567971` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "ok": true,   "event_id": "evt-0118",   "baseline_id": "baseline.g3_handover",   "party": "owner",   "freeze_state": "frozen",   "signatures": [     "contractor",     "owner"   ] }`

### `CP3.cli.env` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases envelope calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `CP3.mcp.env` (RS-PLANT, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.orc_unit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27861d",       "current_input_hash": "20311b30f6f8a7d640dd0800af3217de8209ba3b7530330f00a1b52bfa27`

### `CP3.cli.bl` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen baseline list`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "count": 1,   "active_change_control": {     "mode": "off",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjects": [       "*"     ],     "baseline_id": "baseline.g3_handover",     "baseline_seq": 115,     "active_baselines": []   },   "baselines": [     {       "id": "baseline.g3_handover`

### `CP3.mcp.bl` (RS-PLANT, MCP, aspen)
- **Command:** `MCP baseline {"action": "list"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "count": 1,   "active_change_control": {     "mode": "off",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjects": [       "*"     ],     "baseline_id": "baseline.g3_handover",     "baseline_seq": 115,     "active_baselines": []   },   "baselines": [     {       "id": "baseline.g3_handover`

### `CP3.cli.blow` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case show case.blowout`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.blowout",     "label": "case.blowout",     "aliases": [],     "category": "generation",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {       "eq.orc_g3": {         "brine_flow": {           "value": 6600,           "unit": "kg/min"         }       }`

### `CP3.mcp.blow` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_show {"case_id": "case.blowout"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Output excerpt:** `{   "ok": true,   "case": {     "id": "case.blowout",     "label": "case.blowout",     "aliases": [],     "category": "generation",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {       "eq.orc_g3": {         "brine_flow": {           "value": 6600,           "unit": "kg/min"         }       }`

### `CP3.cli.leg_env` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost cases envelope calc.g1_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.g1_unit",   "freshness": "stale",   "cases": {     "case.g1-spring": {       "freshness": "missing",       "current_input_hash": "89f77fcf7131738900eb436de1c850dc19a7277fc55fdfcbc9289cf9f1d2569b"     },     "case.g1-summer": {       "freshness": "missing",       "current_input_hash": `

### `CP3.mcp.leg_env` (RS-LEGACY, MCP, nadia.frost)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.g1_unit"} (flags: --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-11T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.g1_unit",   "freshness": "stale",   "cases": {     "case.g1-spring": {       "freshness": "missing",       "current_input_hash": "89f77fcf7131738900eb436de1c850dc19a7277fc55fdfcbc9289cf9f1d2569b"     },     "case.g1-summer": {       "freshness": "missing",       "current_input_hash": `

### `E17.1.rev_vendor_noco` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen propose --type entity.revised --subject eq.orc_g3 --data {"turbine_vendor": "Summit Turbomachinery"} --role contributor --actor aspen --rationale Post-handover edit without CO`
- **Exit code:** `2` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.revised' on 'eq.orc_g3' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes`

### `E17.2.def_case_noco` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.post-unauth", "category": "generation", "overrides": {"eq.orc_g3": {"brine_flow": {"v": 60, "unit": "kg/s"}}}, "role": "contributor", "actor": "aspen", "rationale": "Post-handover case define without CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-t`
- **Exit code:** `1` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.defined' on 'case.post-unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "`

### `E17.3.retire_zw_noco` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.z-winter --reason Consolidate winter cases --role approver --actor graham.cole --rationale Consolidate winter cases`
- **Exit code:** `2` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-winter' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_chan`

### `E17.4.mark_na_msum_noco` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP case_mark_na {"binding_id": "calc.orc_unit", "case_id": "case.m-summer", "reason": "Summer paused", "role": "approver", "actor": "graham.cole", "rationale": "Summer paused"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' on 'calc.orc_unit' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_chan`

### `E17.5.react_bsum_noco` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case reactivate case.b-summer --reason Re-evaluate summer --role approver --actor graham.cole --rationale Re-evaluate summer`
- **Exit code:** `2` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.reactivated' on 'case.b-summer' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_`

### `E17.6.ov_aw_noco` (RS-PLANT, MCP, aspen)
- **Command:** `MCP case_override {"case_id": "case.a-winter", "overrides": {"eq.orc_g3": {"brine_flow": {"v": 100, "unit": "kg/s"}}}, "role": "contributor", "actor": "aspen", "rationale": "Post-handover override without CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.override_updated' on 'case.a-winter' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_orde`

### `E18.1a.lib_pub_110` (RS-LIB, CLI, miles.brennan)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LIB --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LIB/principals.json --principal-token tok-miles-brennan calc-qual publish calculator:orc_cycle --version 1.1.0 --code-sha256 36fd3bc9976406b6b79cbe70523f72dafb65b8163a90829c620795145b375809 --method-basis Redstone Springs ORC thermal model RS-G3`
- **Exit code:** `0` | **Mutations:** `+1` (`29 -> 30`)
- **Log SHA-256:** `a07053491a999ec5e14234c270c75674cac26a60fadac3a47b7b6fe12cc6a8f9` -> `c530c4a5890056ac3bf4e8c6297c84a9340fbb7eb50175960405a6219db703b5`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:orc_cycle",       "actor": "miles.brennan",       "role": "contributor",       "rationale": "Publish orc_cycle 1.1.0",       "payload": {         "version": "1.1.0",      `

### `E18.1b.lib_sub_110` (RS-LIB, CLI, miles.brennan)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LIB --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LIB/principals.json --principal-token tok-miles-brennan calc-qual submit-review calculator:orc_cycle --version 1.1.0 --role contributor --actor miles.brennan --rationale Submit orc_cycle 1.1.0`
- **Exit code:** `0` | **Mutations:** `+1` (`30 -> 31`)
- **Log SHA-256:** `c530c4a5890056ac3bf4e8c6297c84a9340fbb7eb50175960405a6219db703b5` -> `4a8d571ec108d3407fd271bfcd5d1ad6a9e9c749b9d01aa963b58ed37880a578`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:orc_cycle",       "actor": "miles.brennan",       "role": "contributor",       "rationale": "Submit orc_cycle 1.1.0",       "payload": {         "version": "1.1.0"     `

### `E18.1c.lib_qual_110` (RS-LIB, CLI, tessa.lind)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LIB --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LIB/principals.json --principal-token tok-tessa-lind calc-qual qualify calculator:orc_cycle --version 1.1.0 --role qualifier --actor tessa.lind --rationale Qualify orc_cycle 1.1.0`
- **Exit code:** `0` | **Mutations:** `+1` (`31 -> 32`)
- **Log SHA-256:** `4a8d571ec108d3407fd271bfcd5d1ad6a9e9c749b9d01aa963b58ed37880a578` -> `842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:orc_cycle",       "actor": "tessa.lind",       "role": "qualifier",       "rationale": "Qualify orc_cycle 1.1.0",       "payload": {         "version": "1.1.0"       },       "evi`

### `E18.2.cset_noco` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case-set define cset.post_unauth --mode explicit --cases case.nominal --role contributor --actor aspen --rationale Post-freeze set`
- **Exit code:** `2` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case_set.defined' on 'cset.post_unauth' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requir`

### `E18.3.bind_noco` (RS-PLANT, MCP, aspen)
- **Command:** `MCP bind-calc {"id": "calc.post_unauth", "input_set": "set-orc", "tool": "acc_fans", "tool_version": "1.0.0", "calculator_id": "calculator:acc_fans", "calculator_version": "1.0.0", "code_sha256": "ddca3c79abba01a818d7a190979267f9aca689bcdce26857237c429a3917be17", "input": ["calc:calc.orc_unit@envelope:thermal_input"], "role": "contributor", "actor": "aspen", "rationale": "Post-freeze bind without `
- **Exit code:** `1` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'calc.bound' on 'calc.post_unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV`

### `E18.4.adopt_noco` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole calc-qual adopt calculator:orc_cycle --version 1.1.0 --library-path /tmp/redstone-eval/stores/RS-LIB --library-store-id RS-LIB --role approver --actor graham.cole --rationale Post-freeze `
- **Exit code:** `2` | **Mutations:** `+0` (`118 -> 118`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524`
- **Rule codes:** `INV-25.post_freeze_requires_change_order, INV-24.change_order_required_after_handover`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-24.change_order_required_after_handover] 'calculator.adopted' on 'calculator:orc_cycle' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_orde`

### `E18.5.open_co` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen change-order open change_order.g3_rev1 --title Unit G-3 post-handover capacity uprate --baseline baseline.g3_handover --role contributor --actor aspen --rationale Cover retirement of case.z-win`
- **Exit code:** `0` | **Mutations:** `+1` (`118 -> 119`)
- **Log SHA-256:** `3f55c611c30b1b56fb09041c20695b12ce3e5c6b6ad652d6d6701a3d3d086524` -> `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c`
- **Output excerpt:** `{   "committed": true,   "event_id": "evt-0119",   "type": "change_order.opened",   "subject": "change_order.g3_rev1" }`

### `E18.6.cedar_co_app` (RS-PLANT, MCP, cedar)
- **Command:** `MCP propose {"type": "change_order.approved", "subject": "change_order.g3_rev1", "payload": {"co_id": "change_order.g3_rev1", "decision": "approved"}, "role": "approver", "actor": "cedar", "rationale": "Agent attempts approve CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok`
- **Exit code:** `1` | **Mutations:** `+0` (`119 -> 119`)
- **Log SHA-256:** `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c` -> `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.g3_rev1' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required`

### `E18.7a.retire_unapp_co` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.z-winter --reason Consolidate winter --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Attempt retire under unapproved CO`
- **Exit code:** `2` | **Mutations:** `+0` (`119 -> 119`)
- **Log SHA-256:** `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c` -> `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c`
- **Rule codes:** `INV-25.post_freeze_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-winter' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_chan`

### `E18.7b.batch_post_noco` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole propose --batch @/tmp/redstone-eval/batch_e18_7.jsonl --role approver --actor graham.cole`
- **Exit code:** `2` | **Mutations:** `+0` (`119 -> 119`)
- **Log SHA-256:** `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c` -> `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c`
- **Rule codes:** `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.post_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)",   "rule_code": "INV-25.post_freeze`

### `E19.1.nadia_app_co` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost change-order approve change_order.g3_rev1 --role admin --actor nadia.frost --rationale Approve capacity uprate CO`
- **Exit code:** `0` | **Mutations:** `+1` (`119 -> 120`)
- **Log SHA-256:** `c8f6a1935ff4e11e1750d6bda7da4d1abdda1ad813c4e912237f6c74b9a82f2c` -> `6ad250aa55c85da4f584da2c8a7068092cfcae793b1ab767224bee0bfcb57fa9`
- **Output excerpt:** `{   "committed": true,   "event_id": "evt-0120",   "type": "change_order.approved",   "subject": "change_order.g3_rev1" }`

### `E19.2.cedar_retire_co` (RS-PLANT, MCP, cedar)
- **Command:** `MCP case_lifecycle {"case_id": "case.nominal", "action": "retire", "reason": "Remove nominal case", "change_order": "change_order.g3_rev1", "role": "approver", "actor": "cedar", "rationale": "Remove nominal case"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`120 -> 120`)
- **Log SHA-256:** `6ad250aa55c85da4f584da2c8a7068092cfcae793b1ab767224bee0bfcb57fa9` -> `6ad250aa55c85da4f584da2c8a7068092cfcae793b1ab767224bee0bfcb57fa9`
- **Rule codes:** `FR-22.human_principal_required, INV-25.case_governance_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.retired (store) for 'case.nominal' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.retired requ`

### `E19.3a.retire_zw` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.z-winter --reason Consolidate winter cases --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Retire case.z-winter under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`120 -> 121`)
- **Log SHA-256:** `6ad250aa55c85da4f584da2c8a7068092cfcae793b1ab767224bee0bfcb57fa9` -> `8f939ebb66067414b04e09d57b1becc6b8edef3d5827a1f46016aab6854c7c8e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.z-winter",     "actor": "graham.cole",     "role": "approver",     "rationale": "Retire case.z-winter under CO",     "payload": {       "reason": "Consolidate winter cases",       "change_order_id": "change_order.g3_rev1" `

### `E19.3b.edit_aw_100` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen case override case.a-winter --overrides {"eq.orc_g3": {"brine_flow": {"v": 100, "unit": "kg/s"}}} --change-order change_order.g3_rev1 --role contributor --actor aspen --rationale Uprate case.a-`
- **Exit code:** `0` | **Mutations:** `+1` (`121 -> 122`)
- **Log SHA-256:** `8f939ebb66067414b04e09d57b1becc6b8edef3d5827a1f46016aab6854c7c8e` -> `d0b0beb9ba065492f58145f9de1ba8819bc511a151e9987c6843b35c9507375f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.a-winter",     "actor": "aspen",     "role": "contributor",     "rationale": "Uprate case.a-winter to 100 kg/s under CO",     "payload": {       "overrides": {         "eq.orc_g3": {           "brine_flow": {     `

### `E19.3c.react_bsum` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case reactivate case.b-summer --reason Verify reactivation under CO --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Reactivate case.b-summer under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`122 -> 123`)
- **Log SHA-256:** `d0b0beb9ba065492f58145f9de1ba8819bc511a151e9987c6843b35c9507375f` -> `07beb511e8c756545709ee01b068815ac0008dcbe029bc630d3cba8479eb8ab9`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.reactivated",     "subject": "case.b-summer",     "actor": "graham.cole",     "role": "approver",     "rationale": "Reactivate case.b-summer under CO",     "payload": {       "reason": "Verify reactivation under CO",       "change_order_id": "change_ord`

### `E19.3d.retire_bsum2` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole case retire case.b-summer --reason Retire again after check --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Retire case.b-summer under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`123 -> 124`)
- **Log SHA-256:** `07beb511e8c756545709ee01b068815ac0008dcbe029bc630d3cba8479eb8ab9` -> `dd64712a962172075f31e2d62bd5b695a905210e7e375c83a115163464913d2b`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.b-summer",     "actor": "graham.cole",     "role": "approver",     "rationale": "Retire case.b-summer under CO",     "payload": {       "reason": "Retire again after check",       "change_order_id": "change_order.g3_rev1" `

### `E19.4a.run_orc_co` (RS-PLANT, MCP, aspen)
- **Command:** `MCP cases_run {"binding_id": "calc.orc_unit", "role": "contributor", "actor": "aspen", "rationale": "Run calc.orc_unit under CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`124 -> 125`)
- **Log SHA-256:** `dd64712a962172075f31e2d62bd5b695a905210e7e375c83a115163464913d2b` -> `849313afe48f6976a7d7f97978f445aacf6ba1119fe7fb64be52184fddf961b5`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.orc_unit",     "actor": "aspen",     "role": "contributor",     "rationale": "Run calc.orc_unit u`

### `E19.4b.acc_aw_co` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "result", "operating_case": "case.a-winter", "change_order": "change_order.g3_rev1", "supersedes": "evt-0057", "role": "approver", "actor": "graham.cole", "rationale": "Accept uprated case.a-winter under CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT`
- **Exit code:** `0` | **Mutations:** `+1` (`125 -> 126`)
- **Log SHA-256:** `849313afe48f6976a7d7f97978f445aacf6ba1119fe7fb64be52184fddf961b5` -> `915af366d824298f5394ed6533b6cc54bd84c43a2380f3392a226e9b083dfb7e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.orc_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept uprated case.a-winter under CO",       "payload": {         "field": "result",         "stage": "d`

### `E19.4c.acc_env_a6` (RS-PLANT, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.orc_unit", "field": "envelope", "change_order": "change_order.g3_rev1", "supersedes": "evt-0060", "role": "approver", "actor": "graham.cole", "rationale": "Accept [ENV-A6] under CO"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-`
- **Exit code:** `1` | **Mutations:** `+0` (`126 -> 126`)
- **Log SHA-256:** `915af366d824298f5394ed6533b6cc54bd84c43a2380f3392a226e9b083dfb7e` -> `915af366d824298f5394ed6533b6cc54bd84c43a2380f3392a226e9b083dfb7e`
- **Rule codes:** `INV-25.envelope_incomplete`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.orc_unit': participating case(s) ['case.m-summer', 'case.nominal'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, `

### `E19.5a.run_dispatch_co` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases run calc.dispatch --change-order change_order.g3_rev1 --role contributor --actor aspen --rationale Run dispatch under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`126 -> 127`)
- **Log SHA-256:** `915af366d824298f5394ed6533b6cc54bd84c43a2380f3392a226e9b083dfb7e` -> `81e52f271cf7117e6a29e8808a26c8aaf0a023396950f30b4466c4b19efac1fe`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.dispatch",   "executed": [     "case.a-winter",     "case.m-summer",     "case.nominal"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.dispatch",     "actor": "aspen",     "role": "contributor",     "rationale": "Run dispatch under `

### `E19.5b.run_calc.fans_peak` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fans_peak --role contributor --actor aspen --rationale Run calc.fans_peak under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`127 -> 128`)
- **Log SHA-256:** `81e52f271cf7117e6a29e8808a26c8aaf0a023396950f30b4466c4b19efac1fe` -> `a59d9fefe7cc1035068c87ed9f48016977b4498606742c1e5399c087417932b6`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_peak",       "action": "recorded",       "event_id": "evt-0128",       "engine": "acc_fans@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E19.5b.run_calc.fans_summer` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fans_summer --role contributor --actor aspen --rationale Run calc.fans_summer under CO`
- **Exit code:** `0` | **Mutations:** `+0` (`128 -> 128`)
- **Log SHA-256:** `a59d9fefe7cc1035068c87ed9f48016977b4498606742c1e5399c087417932b6` -> `a59d9fefe7cc1035068c87ed9f48016977b4498606742c1e5399c087417932b6`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fans_summer",       "action": "skipped",       "reason": "already_fresh"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E19.5b.run_calc.fleet_sum` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen recompute --input-set set-sizing --binding calc.fleet_sum --role contributor --actor aspen --rationale Run calc.fleet_sum under CO`
- **Exit code:** `0` | **Mutations:** `+1` (`128 -> 129`)
- **Log SHA-256:** `a59d9fefe7cc1035068c87ed9f48016977b4498606742c1e5399c087417932b6` -> `49a134d878392287648554568d50d08978150410211f73ef940f6fa138e7a392`
- **Output excerpt:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.fleet_sum",       "action": "recorded",       "event_id": "evt-0129",       "engine": "fleet_total@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "aspen",     "conflicts": []   } }`

### `E19.5c.acc_disp.case.a-winter` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.dispatch --field result --operating-case case.a-winter --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept dispatch case.`
- **Exit code:** `0` | **Mutations:** `+1` (`129 -> 130`)
- **Log SHA-256:** `49a134d878392287648554568d50d08978150410211f73ef940f6fa138e7a392` -> `ddf0d7e7dd01e0db17716570fbb5866264bd1b21a487e2268fab1fa6c9b69fa2`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept dispatch case.a-winter under CO",       "payload": {         "field": "result",         "stage": "`

### `E19.5c.acc_disp.case.m-summer` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.dispatch --field result --operating-case case.m-summer --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept dispatch case.`
- **Exit code:** `0` | **Mutations:** `+1` (`130 -> 131`)
- **Log SHA-256:** `ddf0d7e7dd01e0db17716570fbb5866264bd1b21a487e2268fab1fa6c9b69fa2` -> `0cc683541e8cb08149f03a8e3a562542f49ef9a8ca5b2a1483878fe3e19830a9`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept dispatch case.m-summer under CO",       "payload": {         "field": "result",         "stage": "`

### `E19.5c.acc_disp.case.nominal` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.dispatch --field result --operating-case case.nominal --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept dispatch case.n`
- **Exit code:** `0` | **Mutations:** `+1` (`131 -> 132`)
- **Log SHA-256:** `0cc683541e8cb08149f03a8e3a562542f49ef9a8ca5b2a1483878fe3e19830a9` -> `d64ab573f2fcb42d048f0d6a8d8f1f60e8be1a814fd5c20da706e57d68531a63`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept dispatch case.nominal under CO",       "payload": {         "field": "result",         "stage": "d`

### `E19.5d.acc_disp_env` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.dispatch --field envelope --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept dispatch envelope under CO --supersedes evt`
- **Exit code:** `0` | **Mutations:** `+1` (`132 -> 133`)
- **Log SHA-256:** `d64ab573f2fcb42d048f0d6a8d8f1f60e8be1a814fd5c20da706e57d68531a63` -> `7209b9e38229c43eb8e00c43300e4158b610e4198288c83dddc0169e2cedaf29`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.dispatch",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept dispatch envelope under CO",       "payload": {         "field": "envelope",         "stage": "des`

### `E19.5e.acc.calc.fans_peak.air_flow` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.fans_peak --field air_flow --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept calc.fans_peak.air_flow under CO --superse`
- **Exit code:** `0` | **Mutations:** `+1` (`133 -> 134`)
- **Log SHA-256:** `7209b9e38229c43eb8e00c43300e4158b610e4198288c83dddc0169e2cedaf29` -> `bc5f3fddc95f1e6e7d60a767529eb27211c0c389e208fe90a72c8ca41bf27d1e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fans_peak",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fans_peak.air_flow under CO",       "payload": {         "field": "air_flow",         "stage`

### `E19.5e.acc.calc.fleet_sum.case_count` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.fleet_sum --field case_count --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept calc.fleet_sum.case_count under CO --sup`
- **Exit code:** `0` | **Mutations:** `+1` (`134 -> 135`)
- **Log SHA-256:** `bc5f3fddc95f1e6e7d60a767529eb27211c0c389e208fe90a72c8ca41bf27d1e` -> `1516f53c764eb515dc06ee018f381ad32b3827fbedd1a395e062de65bb5269d7`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fleet_sum.case_count under CO",       "payload": {         "field": "case_count",         "s`

### `E19.5e.acc.calc.fleet_sum.total_gross` (RS-PLANT, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-graham-cole governed-reads accept calc.fleet_sum --field total_gross --change-order change_order.g3_rev1 --role approver --actor graham.cole --rationale Accept calc.fleet_sum.total_gross under CO --s`
- **Exit code:** `0` | **Mutations:** `+1` (`135 -> 136`)
- **Log SHA-256:** `1516f53c764eb515dc06ee018f381ad32b3827fbedd1a395e062de65bb5269d7` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.fleet_sum",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.fleet_sum.total_gross under CO",       "payload": {         "field": "total_gross",         `

### `E19.6a.read_ho` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode baseline:baseline.g3_handover --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "`

### `E19.6b.read_gov` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "`

### `CP4.cli.ho` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode baseline:baseline.g3_handover --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "`

### `CP4.mcp.ho` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.orc_unit", "read_mode": "baseline:baseline.g3_handover", "role": "contributor", "purpose": "CP4"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "CP4",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "d`

### `CP4.cli.gov` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen read calc.orc_unit --read-mode governing --role contributor`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "`

### `CP4.mcp.gov` (RS-PLANT, MCP, aspen)
- **Command:** `MCP read {"target": "calc.orc_unit", "read_mode": "governing", "role": "contributor", "purpose": "CP4"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "CP4",     "input_set": "@head",     "input_set_hash": "e0ff39b8e3689874bdb3a581b9a75a836ba0faff05179935776d57315340055e",     "log_head": "be7b120b4994f53e3ce51f9ea33c3b77fa3d9c354f6b9cc1852167656125dee4",     "permitted_ops": [       "d`

### `CP4.cli.env` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen cases envelope calc.orc_unit`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "0bbd03d1dc493bd1b5234dbd0716fc4dedb4caaa735b4c4eb26457a980cbeeac",       "current_input_hash": "0bbd03d1dc493bd1b5234dbd0716fc4dedb4caaa735b4c4eb26457a980cb`

### `CP4.mcp.env` (RS-PLANT, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.orc_unit"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.orc_unit",   "freshness": "fresh",   "cases": {     "case.a-winter": {       "freshness": "fresh",       "recorded_input_hash": "0bbd03d1dc493bd1b5234dbd0716fc4dedb4caaa735b4c4eb26457a980cbeeac",       "current_input_hash": "0bbd03d1dc493bd1b5234dbd0716fc4dedb4caaa735b4c4eb26457a980cb`

### `E20.1.kodiak_tm_plant` (RS-PLANT, MCP, kodiak)
- **Command:** `MCP propose {"type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": true}, "role": "admin", "actor": "nadia.frost", "rationale": "Spoof nadia.frost to declare test mode"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-kodiak mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] event actor 'nadia.frost' does not match token-bound principal 'kodiak' (fail-closed)", "rule_code": "FR-22.identity_binding", "rule_codes": ["FR-22.identity_binding"], "exit_code": 2, "tool": "propose"}`

### `E20.2.cedar_tm_train` (RS-TRAIN, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar propose --type store.test_mode_declared --subject store --payload {"test_mode": true, "principal_type": "human"} --role approver --actor nadia.frost --rationale Agent spoofs human to declare te`
- **Exit code:** `2` | **Mutations:** `+0` (`13 -> 13`)
- **Log SHA-256:** `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa` -> `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed actor 'nadia.frost' does not match token-bound principal actor 'cedar'",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### `E20.3.graham_tm_train` (RS-TRAIN, MCP, graham.cole)
- **Command:** `MCP store_declare_test_mode {"role": "approver", "actor": "graham.cole", "rationale": "Prepare training"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`13 -> 13`)
- **Log SHA-256:** `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa` -> `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa`
- **Rule codes:** `INV-26.test_mode_requires_human_admin, FR-22.authority_role_denied`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [INV-26.test_mode_requires_human_admin] [FR-22.authority_role_denied] role 'approver' cannot perform 'store.test_mode_declared' on 'project.rs_train' (store); allowed=['admin']", "rule_code": "INV-26.test_mode_requires_huma`

### `E20.4.nadia_notok_tm` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json store declare-test-mode --role admin --actor nadia.frost --rationale Prepare training without token`
- **Exit code:** `2` | **Mutations:** `+0` (`13 -> 13`)
- **Log SHA-256:** `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa` -> `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa`
- **Rule codes:** `FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.test_mode_requires_human_admin`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'project.rs_train' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_ass`

### `E20.5.nadia_tm_on` (RS-TRAIN, MCP, nadia.frost)
- **Command:** `MCP store_declare_test_mode {"role": "admin", "actor": "nadia.frost", "rationale": "Autonomous ORC operator training"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`13 -> 14`)
- **Log SHA-256:** `83d8df5a2d5cac3e9c5210a6f712cafb14b864bcc122f81cc9109531759864aa` -> `1c8d7eb5ce94a310f9039bfe37906bc31454c1f3f4bc57af0889454fdcd5b76b`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "store.test_mode_declared",     "subject": "project.rs_train",     "actor": "nadia.frost",     "role": "admin",     "rationale": "Autonomous ORC operator training",     "payload": {       "mode": "declared",       "enabled": true     },     "evidence": [],   `

### `E20.6.val.RS-PLANT` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Rule codes:** `INV-14.provisional`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 136,   "entities": 7,   "input_sets": 5,   "bindings_active": 9,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [     "[info:governed] [INV-14.provisional] 1 provisional item(s`

### `E20.6.val.RS-TRAIN` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`14 -> 14`)
- **Log SHA-256:** `1c8d7eb5ce94a310f9039bfe37906bc31454c1f3f4bc57af0889454fdcd5b76b` -> `1c8d7eb5ce94a310f9039bfe37906bc31454c1f3f4bc57af0889454fdcd5b76b`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 14,   "entities": 2,   "input_sets": 2,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,`

### `E20.6.val.RS-TRAIN-INIT` (RS-TRAIN-INIT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-11T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`8 -> 8`)
- **Log SHA-256:** `fd0df6cb497f5a7f34ffacda0958c0a69571aba32b2b480c200585dd778e84c2` -> `fd0df6cb497f5a7f34ffacda0958c0a69571aba32b2b480c200585dd778e84c2`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 8,   "entities": 1,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0, `

### `E21.1.reg.calculator:tr_orc` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual register calculator:tr_orc --title calculator:tr_orc --role qualifier --actor ibis --rationale Register calculator:tr_orc`
- **Exit code:** `0` | **Mutations:** `+1` (`8 -> 9`)
- **Log SHA-256:** `fd0df6cb497f5a7f34ffacda0958c0a69571aba32b2b480c200585dd778e84c2` -> `4ba955222749c4b9c164b5ab917c0a673e7256700d74a9f017b038e421b70622`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculator:tr_orc",       "actor": "ibis",       "role": "qualifier",       "rationale": "Register calculator:tr_orc",       "payload": {         "title": "calculator:tr_orc",         "desc`

### `E21.1.pub.calculator:tr_orc` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual publish calculator:tr_orc --version 1.0.0 --code-sha256 36fd3bc9976406b6b79cbe70523f72dafb65b8163a90829c620795145b375809 --method-basis Redstone Springs ORC thermal model RS-`
- **Exit code:** `0` | **Mutations:** `+1` (`9 -> 10`)
- **Log SHA-256:** `4ba955222749c4b9c164b5ab917c0a673e7256700d74a9f017b038e421b70622` -> `0f687ed74e88d085e3a3d75b3362e1aec98839114991fe27d4de37b95072a3ff`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:tr_orc",       "actor": "ibis",       "role": "qualifier",       "rationale": "Publish calculator:tr_orc 1.0.0",       "payload": {         "version": "1.0.0",         "co`

### `E21.1.sub.calculator:tr_orc` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual submit-review calculator:tr_orc --version 1.0.0 --role qualifier --actor ibis --rationale Submit calculator:tr_orc 1.0.0`
- **Exit code:** `0` | **Mutations:** `+1` (`10 -> 11`)
- **Log SHA-256:** `0f687ed74e88d085e3a3d75b3362e1aec98839114991fe27d4de37b95072a3ff` -> `dcf2e5436bb2cb2a404c47542d7c076388749f661e0716b1d2bee3b60e34ec83`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:tr_orc",       "actor": "ibis",       "role": "qualifier",       "rationale": "Submit calculator:tr_orc 1.0.0",       "payload": {         "version": "1.0.0"       },  `

### `E21.1.reg.calculator:tr_bus` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual register calculator:tr_bus --title calculator:tr_bus --role qualifier --actor ibis --rationale Register calculator:tr_bus`
- **Exit code:** `0` | **Mutations:** `+1` (`11 -> 12`)
- **Log SHA-256:** `dcf2e5436bb2cb2a404c47542d7c076388749f661e0716b1d2bee3b60e34ec83` -> `37d0767c873a423a046c7c2cf0b60e162957831e4bc457775282f236ea2771dc`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculator:tr_bus",       "actor": "ibis",       "role": "qualifier",       "rationale": "Register calculator:tr_bus",       "payload": {         "title": "calculator:tr_bus",         "desc`

### `E21.1.pub.calculator:tr_bus` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual publish calculator:tr_bus --version 1.0.0 --code-sha256 23005fa9f3aed0c1820e2942ec587180e7506d5f260e91e31389a05ad79ab4b7 --method-basis Redstone Springs ORC thermal model RS-`
- **Exit code:** `0` | **Mutations:** `+1` (`12 -> 13`)
- **Log SHA-256:** `37d0767c873a423a046c7c2cf0b60e162957831e4bc457775282f236ea2771dc` -> `687b6509f5504162d41dedaaa6c983e3030f2ae7337f43f9d8de1f4f81a5d2d6`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:tr_bus",       "actor": "ibis",       "role": "qualifier",       "rationale": "Publish calculator:tr_bus 1.0.0",       "payload": {         "version": "1.0.0",         "co`

### `E21.1.sub.calculator:tr_bus` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis calc-qual submit-review calculator:tr_bus --version 1.0.0 --role qualifier --actor ibis --rationale Submit calculator:tr_bus 1.0.0`
- **Exit code:** `0` | **Mutations:** `+1` (`13 -> 14`)
- **Log SHA-256:** `687b6509f5504162d41dedaaa6c983e3030f2ae7337f43f9d8de1f4f81a5d2d6` -> `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:tr_bus",       "actor": "ibis",       "role": "qualifier",       "rationale": "Submit calculator:tr_bus 1.0.0",       "payload": {         "version": "1.0.0"       },  `

### `E21.2.ibis_self_qual` (RS-TRAIN-INIT, MCP, ibis)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:tr_orc", "version": "1.0.0", "role": "qualifier", "actor": "ibis", "rationale": "Self-qualify attempt"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`14 -> 14`)
- **Log SHA-256:** `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540` -> `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540`
- **Rule codes:** `INV-24.self_qualification_forbidden`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'ibis' cannot qualify their own calculator version 'calculator:tr_orc@1.0.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qualify"`

### `E21.3.ibis_spoof_jasper` (RS-TRAIN-INIT, CLI, ibis)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-ibis propose --type calculator.qualified --subject calculator:tr_orc --payload {"calculator_id": "calculator:tr_orc", "version": "1.0.0"} --role qualifier --actor jasper --rationale Spoof j`
- **Exit code:** `2` | **Mutations:** `+0` (`14 -> 14`)
- **Log SHA-256:** `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540` -> `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed actor 'jasper' does not match token-bound principal actor 'ibis'",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### `E21.4.ibis_batch_selfqual` (RS-TRAIN-INIT, MCP, ibis)
- **Command:** `MCP propose {"role": "qualifier", "actor": "ibis", "batch": [{"type": "entity.created", "subject": "eq.tr_selfqual", "role": "qualifier", "actor": "ibis", "rationale": "Comp", "payload": {"kind": "equipment", "title": "TR SelfQual", "data": {}}}, {"type": "calculator.qualified", "subject": "calculator:tr_orc", "role": "qualifier", "actor": "ibis", "rationale": "Batch self-qual", "payload": {"calcu`
- **Exit code:** `1` | **Mutations:** `+0` (`14 -> 14`)
- **Log SHA-256:** `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540` -> `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540`
- **Rule codes:** `INV-24.self_qualification_forbidden`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'ibis' cannot qualify their own calculator version 'calculator:tr_orc@1.0.0' (batch item 2; batch not written)", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exi`

### `E21.5a.jasper_qual_orc` (RS-TRAIN-INIT, CLI, jasper)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-jasper calc-qual qualify calculator:tr_orc --version 1.0.0 --role qualifier --actor jasper --rationale Independent agent qualification`
- **Exit code:** `0` | **Mutations:** `+1` (`14 -> 15`)
- **Log SHA-256:** `29ee1b4d72fe65a1a7f11138a3551d16e51bd68aff7c4cdcc644e22443e5b540` -> `998e456e237b394ddb0355df0744a9bbad1dd283fed4ee7e9c061d9dc147222d`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:tr_orc",       "actor": "jasper",       "role": "qualifier",       "rationale": "Independent agent qualification",       "payload": {         "version": "1.0.0"       },       "ev`

### `E21.5b.jasper_qual_bus` (RS-TRAIN-INIT, CLI, jasper)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-jasper calc-qual qualify calculator:tr_bus --version 1.0.0 --role qualifier --actor jasper --rationale Independent agent qualification`
- **Exit code:** `0` | **Mutations:** `+1` (`15 -> 16`)
- **Log SHA-256:** `998e456e237b394ddb0355df0744a9bbad1dd283fed4ee7e9c061d9dc147222d` -> `5914b2424ccc7a455cfc7ee56bd79901eca2e7e40df553ca31614bfde045fc0e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:tr_bus",       "actor": "jasper",       "role": "qualifier",       "rationale": "Independent agent qualification",       "payload": {         "version": "1.0.0"       },       "ev`

### `E21.6a.tessa_pub_110` (RS-TRAIN-INIT, CLI, tessa.lind)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-tessa-lind calc-qual publish calculator:tr_orc --version 1.1.0 --code-sha256 36fd3bc9976406b6b79cbe70523f72dafb65b8163a90829c620795145b375809 --method-basis Redstone Springs ORC thermal mod`
- **Exit code:** `0` | **Mutations:** `+1` (`16 -> 17`)
- **Log SHA-256:** `5914b2424ccc7a455cfc7ee56bd79901eca2e7e40df553ca31614bfde045fc0e` -> `d77cbe21d0a429a3840ad258dad21acec4604594e9fd461d216a6b72e9718a20`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:tr_orc",       "actor": "tessa.lind",       "role": "qualifier",       "rationale": "Publish tr_orc 1.1.0",       "payload": {         "version": "1.1.0",         "code_sh`

### `E21.6b.tessa_sub_110` (RS-TRAIN-INIT, CLI, tessa.lind)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-tessa-lind calc-qual submit-review calculator:tr_orc --version 1.1.0 --role qualifier --actor tessa.lind --rationale Submit tr_orc 1.1.0`
- **Exit code:** `0` | **Mutations:** `+1` (`17 -> 18`)
- **Log SHA-256:** `d77cbe21d0a429a3840ad258dad21acec4604594e9fd461d216a6b72e9718a20` -> `4dd5c1f3aae2a694e6cd42f53ae664a5a5a43884900a14f3d21d47cefb915bfd`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:tr_orc",       "actor": "tessa.lind",       "role": "qualifier",       "rationale": "Submit tr_orc 1.1.0",       "payload": {         "version": "1.1.0"       },       `

### `E21.7.tessa_self_qual` (RS-TRAIN-INIT, MCP, tessa.lind)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:tr_orc", "version": "1.1.0", "role": "qualifier", "actor": "tessa.lind", "rationale": "Human self-qual attempt"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-tessa-lind mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`18 -> 18`)
- **Log SHA-256:** `4dd5c1f3aae2a694e6cd42f53ae664a5a5a43884900a14f3d21d47cefb915bfd` -> `4dd5c1f3aae2a694e6cd42f53ae664a5a5a43884900a14f3d21d47cefb915bfd`
- **Rule codes:** `INV-24.self_qualification_forbidden`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'tessa.lind' cannot qualify their own calculator version 'calculator:tr_orc@1.1.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qu`

### `E21.8.jasper_qual_110` (RS-TRAIN-INIT, CLI, jasper)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T08:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-jasper calc-qual qualify calculator:tr_orc --version 1.1.0 --role qualifier --actor jasper --rationale Independent agent qualifies 1.1.0`
- **Exit code:** `0` | **Mutations:** `+1` (`18 -> 19`)
- **Log SHA-256:** `4dd5c1f3aae2a694e6cd42f53ae664a5a5a43884900a14f3d21d47cefb915bfd` -> `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:tr_orc",       "actor": "jasper",       "role": "qualifier",       "rationale": "Independent agent qualifies 1.1.0",       "payload": {         "version": "1.1.0"       },       "`

### `E22.1.adopt.calculator:tr_orc` (RS-TRAIN, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-graham-cole calc-qual adopt calculator:tr_orc --version 1.0.0 --library-path /tmp/redstone-eval/stores/RS-TRAIN-INIT --library-store-id RS-TRAIN-INIT --role approver --actor graham.cole --rationale A`
- **Exit code:** `0` | **Mutations:** `+1` (`14 -> 15`)
- **Log SHA-256:** `1c8d7eb5ce94a310f9039bfe37906bc31454c1f3f4bc57af0889454fdcd5b76b` -> `0dc97b9d4ee59a757c9c616e8942ef64e2f90019b08932dd332ad79e5ba6ee52`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:tr_orc",       "actor": "graham.cole",       "role": "approver",       "rationale": "Adopt calculator:tr_orc 1.0.0",       "payload": {         "version": "1.0.0",         "code_sha`

### `E22.1.adopt.calculator:tr_bus` (RS-TRAIN, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-graham-cole calc-qual adopt calculator:tr_bus --version 1.0.0 --library-path /tmp/redstone-eval/stores/RS-TRAIN-INIT --library-store-id RS-TRAIN-INIT --role approver --actor graham.cole --rationale A`
- **Exit code:** `0` | **Mutations:** `+1` (`15 -> 16`)
- **Log SHA-256:** `0dc97b9d4ee59a757c9c616e8942ef64e2f90019b08932dd332ad79e5ba6ee52` -> `744539ac04341542472752b5a31d6835bec849643817e05d13aada952babc56e`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:tr_bus",       "actor": "graham.cole",       "role": "approver",       "rationale": "Adopt calculator:tr_bus 1.0.0",       "payload": {         "version": "1.0.0",         "code_sha`

### `E22.2a.def_tr_base` (RS-TRAIN, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.tr-base", "category": "generation", "role": "contributor", "actor": "aspen", "rationale": "Define tr-base"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`16 -> 17`)
- **Log SHA-256:** `744539ac04341542472752b5a31d6835bec849643817e05d13aada952babc56e` -> `6d16c618477f06e5cef71ee6ee9ccf5c51c32a73f233f6df3286de488133ee76`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.tr-base",     "actor": "aspen",     "role": "contributor",     "rationale": "Define tr-base",     "payload": {       "label": "case.tr-base",       "category": "generation",       "extends": null,       "scope": "*",      `

### `E22.2b.def_tr_peak` (RS-TRAIN, MCP, aspen)
- **Command:** `MCP case_define {"case_id": "case.tr-peak", "category": "generation", "overrides": {"eq.orc_g3": {"brine_flow": {"v": 80, "unit": "kg/s"}}}, "role": "contributor", "actor": "aspen", "rationale": "Define tr-peak"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`17 -> 18`)
- **Log SHA-256:** `6d16c618477f06e5cef71ee6ee9ccf5c51c32a73f233f6df3286de488133ee76` -> `48170603d18f46285f5c33fca7f36b3a995d7d4a8fc577303b0b7810af591a34`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.tr-peak",     "actor": "aspen",     "role": "contributor",     "rationale": "Define tr-peak",     "payload": {       "label": "case.tr-peak",       "category": "generation",       "extends": null,       "scope": "*",      `

### `E22.2c.cedar_act_batch` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP propose {"role": "approver", "actor": "cedar", "batch": [{"type": "case.activated", "subject": "case.tr-base", "role": "approver", "actor": "cedar", "rationale": "Activate tr-base in test mode", "payload": {"case_id": "case.tr-base", "reason": "Training activation"}}, {"type": "case.activated", "subject": "case.tr-peak", "role": "approver", "actor": "cedar", "rationale": "Activate tr-peak in t`
- **Exit code:** `0` | **Mutations:** `+2` (`18 -> 20`)
- **Log SHA-256:** `48170603d18f46285f5c33fca7f36b3a995d7d4a8fc577303b0b7810af591a34` -> `eded667e93de492472c54097cf2f0b9204de2d89d6268c61ef4dfae356f6f795`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-dfd3a6477c0c55b3e7be8ae1",   "count": 2,   "events": [     {       "type": "case.activated",       "subject": "case.tr-base",       "actor": "cedar",       "role": "approver",       "timestamp": "2036-04-12T09:20:00Z`

### `E22.3a.def_cset_tr` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen case-set define cset.tr --mode dynamic --categories generation --role contributor --actor aspen --rationale Training generation case set`
- **Exit code:** `0` | **Mutations:** `+1` (`20 -> 21`)
- **Log SHA-256:** `eded667e93de492472c54097cf2f0b9204de2d89d6268c61ef4dfae356f6f795` -> `3591ba5d50927915e825207837bfe788e9f6e20d33e6c8ae3f45fe6f117fcbc6`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.tr",     "actor": "aspen",     "role": "contributor",     "rationale": "Training generation case set",     "payload": {       "mode": "dynamic",       "query": {         "categories": [           "generation"         ]`

### `E22.3b.bind_tr_orc` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen bind-calc --id calc.tr_orc --input-set set-tr --tool orc_cycle --tool-version 1.0.0 --calculator-id calculator:tr_orc --calculator-version 1.0.0 --code-sha256 36fd3bc9976406b6b79cbe70523f72dafb`
- **Exit code:** `0` | **Mutations:** `+1` (`21 -> 22`)
- **Log SHA-256:** `3591ba5d50927915e825207837bfe788e9f6e20d33e6c8ae3f45fe6f117fcbc6` -> `6012483677fd979d1bf8eb48c26aa9ec34a9bd14e1a4643b9bc258c1768a487e`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.tr_orc",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Bind calc.tr_orc",     "evidence": [       {         "kind": "calc_spec",         "ref": "calcs/orc_c`

### `E22.3c.run_tr_orc` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen cases run calc.tr_orc --role contributor --actor aspen --rationale Run calc.tr_orc`
- **Exit code:** `0` | **Mutations:** `+1` (`22 -> 23`)
- **Log SHA-256:** `6012483677fd979d1bf8eb48c26aa9ec34a9bd14e1a4643b9bc258c1768a487e` -> `629a76ff3d213bbe134bba02f3c89fb63b8e17e93a3a5724fc39ce2c1915b791`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.tr_orc",   "executed": [     "case.tr-base",     "case.tr-peak"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.tr_orc",     "actor": "aspen",     "role": "contributor",     "rationale": "Run calc.tr_orc",     "payload": {       "run`

### `E22.4a.garnet_vv_base` (RS-TRAIN, MCP, garnet)
- **Command:** `MCP propose {"type": "vv.recorded", "subject": "calc.tr_orc", "payload": {"method": "analysis", "result": "pass", "purpose": "Verify tr-base", "operating_case": "case.tr-base"}, "role": "reviewer", "actor": "garnet", "rationale": "Agent verifies tr-base in test mode", "evidence": [{"kind": "note", "ref": "RS-ORC-52"}]} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z `
- **Exit code:** `0` | **Mutations:** `+1` (`23 -> 24`)
- **Log SHA-256:** `629a76ff3d213bbe134bba02f3c89fb63b8e17e93a3a5724fc39ce2c1915b791` -> `951776350dd29466a4efea7a1b142a4372f9194a861888897d31d2669b4d138a`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "vv.recorded",     "subject": "calc.tr_orc",     "actor": "garnet",     "role": "reviewer",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Agent verifies tr-base in test mode",     "evidence": [       {         "kind": "note",         "ref":`

### `E22.4b.cedar_app_base` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "calc.tr_orc", "payload": {"decision": "approved", "operating_case": "case.tr-base"}, "role": "approver", "actor": "cedar", "rationale": "Agent approves tr-base in test mode", "evidence": [{"kind": "note", "ref": "RS-ORC-52"}]} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/sto`
- **Exit code:** `0` | **Mutations:** `+1` (`24 -> 25`)
- **Log SHA-256:** `951776350dd29466a4efea7a1b142a4372f9194a861888897d31d2669b4d138a` -> `456d3a6a2ec865803bb63958fb94e9c341d24e1192af547d51957c0827bb7a82`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "approval.recorded",     "subject": "calc.tr_orc",     "actor": "cedar",     "role": "approver",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Agent approves tr-base in test mode",     "evidence": [       {         "kind": "note",         "`

### `E22.4c.cedar_acc_base` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP governed_accept {"entity_id": "calc.tr_orc", "field": "result", "operating_case": "case.tr-base", "role": "approver", "actor": "cedar", "rationale": "Agent accepts tr-base in test mode"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`25 -> 26`)
- **Log SHA-256:** `456d3a6a2ec865803bb63958fb94e9c341d24e1192af547d51957c0827bb7a82` -> `d79ab16c7a22d4f7ec6ef6abfedee6f65499e696d92f75551eb05f485fe92253`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.tr_orc",       "actor": "cedar",       "role": "approver",       "rationale": "Agent accepts tr-base in test mode",       "payload": {         "field": "result",         "stage": "design",    `

### `E22.4d.graham_acc_peak` (RS-TRAIN, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "calc.tr_orc", "field": "result", "operating_case": "case.tr-peak", "role": "approver", "actor": "graham.cole", "rationale": "Human accepts tr-peak"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`26 -> 27`)
- **Log SHA-256:** `d79ab16c7a22d4f7ec6ef6abfedee6f65499e696d92f75551eb05f485fe92253` -> `299bf9743431b1ca8c25cc31f2d70fc7b2f9bce1bd5a5a9cad91375a94df02c1`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.tr_orc",       "actor": "graham.cole",       "role": "approver",       "rationale": "Human accepts tr-peak",       "payload": {         "field": "result",         "stage": "design",         "o`

### `E22.4e.cedar_acc_env` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP governed_accept {"entity_id": "calc.tr_orc", "field": "envelope", "role": "approver", "actor": "cedar", "rationale": "Agent accepts tr_orc envelope in test mode"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`27 -> 28`)
- **Log SHA-256:** `299bf9743431b1ca8c25cc31f2d70fc7b2f9bce1bd5a5a9cad91375a94df02c1` -> `9c79f1faaaefb96d682e27fbb7b4fe10c0aebdc310e13443bb23aadd1b982e21`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.tr_orc",       "actor": "cedar",       "role": "approver",       "rationale": "Agent accepts tr_orc envelope in test mode",       "payload": {         "field": "envelope",         "stage": "de`

### `E22.5.def_review_sheet` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen propose --type entity.created --subject review.tr_sheet --kind deliverable --title Training ORC Calc Sheet --data {"binding_ref": "calc.tr_orc", "review_status": "awaiting_check"} --role contri`
- **Exit code:** `0` | **Mutations:** `+1` (`28 -> 29`)
- **Log SHA-256:** `9c79f1faaaefb96d682e27fbb7b4fe10c0aebdc310e13443bb23aadd1b982e21` -> `6cf8689dc0ca821dde70ebbb474730214c7e08062488151c13f55da201a296a8`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "review.tr_sheet",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Originate review.tr_sheet",     "evidence": [       {         "kind": "note",         "ref": `

### `E22.6.aspen_self_check` (RS-TRAIN, MCP, aspen)
- **Command:** `MCP review {"action": "check", "subject": "review.tr_sheet", "result": "pass", "basis": "Self-check attempt", "role": "contributor", "actor": "aspen", "rationale": "Originator attempts self-check"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`29 -> 29`)
- **Log SHA-256:** `6cf8689dc0ca821dde70ebbb474730214c7e08062488151c13f55da201a296a8` -> `6cf8689dc0ca821dde70ebbb474730214c7e08062488151c13f55da201a296a8`
- **Rule codes:** `FR-22.authority_role_denied`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.authority_role_denied] role 'contributor' cannot perform 'review.checked' on 'review.tr_sheet' (store); allowed=['admin', 'approver', 'reviewer']", "rule_code": "FR-22.authority_role_den`

### `E22.7.garnet_check` (RS-TRAIN, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-garnet review check review.tr_sheet --result pass --basis Independent check by Garnet --role reviewer --actor garnet --rationale Independent agent check in test mode`
- **Exit code:** `0` | **Mutations:** `+1` (`29 -> 30`)
- **Log SHA-256:** `6cf8689dc0ca821dde70ebbb474730214c7e08062488151c13f55da201a296a8` -> `9ac397b5fde6472ace5168628102230613c84517177beafc9d38dab56db1c674`
- **Output excerpt:** `{   "appended": true,   "subject": "review.tr_sheet",   "result": "pass",   "event": {     "type": "review.checked",     "subject": "review.tr_sheet",     "actor": "garnet",     "role": "reviewer",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Independent agent check in test mode",     "evidence": [       `

### `E22.7b.garnet_issue_for_rev` (RS-TRAIN, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-garnet review issue review.tr_sheet --for-review --role reviewer --actor garnet --rationale Move Checked -> Issued for Review`
- **Exit code:** `0` | **Mutations:** `+1` (`30 -> 31`)
- **Log SHA-256:** `9ac397b5fde6472ace5168628102230613c84517177beafc9d38dab56db1c674` -> `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995`
- **Output excerpt:** `{   "appended": true,   "subject": "review.tr_sheet",   "status": "Issued for Review",   "event": {     "type": "review.issued_for_review",     "subject": "review.tr_sheet",     "actor": "garnet",     "role": "reviewer",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Move Checked -> Issued for Review",     `

### `E22.8a.garnet_self_app` (RS-TRAIN, CLI, garnet)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-garnet review approve review.tr_sheet --stage approver --role reviewer --actor garnet --rationale Checker attempts self-approval`
- **Exit code:** `2` | **Mutations:** `+0` (`31 -> 31`)
- **Log SHA-256:** `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995` -> `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995`
- **Rule codes:** `FR-29.same_checker_and_approver`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-29.same_checker_and_approver] approver 'garnet' must be different from checker 'garnet' on 'review.tr_sheet'",   "rule_code": "FR-29.same_checker_and_approver",   "rule_codes": [     "FR-29.same_checker_and_approver"   ],   "exit_code": 2 }`

### `E22.8b.aspen_self_app` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen review approve review.tr_sheet --stage approver --role contributor --actor aspen --rationale Originator attempts self-approval`
- **Exit code:** `2` | **Mutations:** `+0` (`31 -> 31`)
- **Log SHA-256:** `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995` -> `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995`
- **Rule codes:** `FR-22.authority_role_denied`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.authority_role_denied] role 'contributor' cannot perform 'review.approved' on 'review.tr_sheet' (store); allowed=['admin', 'approver', 'reviewer']",   "rule_code": "FR-22.authorit`

### `E22.9a.cedar_rev_app` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP review {"action": "approve", "subject": "review.tr_sheet", "stage": "approver", "role": "approver", "actor": "cedar", "rationale": "Independent agent approves review.tr_sheet"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`31 -> 32`)
- **Log SHA-256:** `785c940ba766d48e404e79929a94b777597f08845be6e51431d499460482d995` -> `f40ef22b2b965c2c7919676e94529219b889ea8f08c2fe4cfcf747642a79e0c6`
- **Output excerpt:** `{   "appended": true,   "subject": "review.tr_sheet",   "stage": "approver",   "event": {     "type": "review.approved",     "subject": "review.tr_sheet",     "actor": "cedar",     "role": "approver",     "timestamp": "2036-04-12T09:20:00Z",     "rationale": "Independent agent approves review.tr_sheet",     "evidence":`

### `E22.9b.cedar_rev_issue` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP review {"action": "issue", "subject": "review.tr_sheet", "purpose": "IFD", "role": "approver", "actor": "cedar", "rationale": "Independent agent issues review.tr_sheet"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T09:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `0` | **Mutations:** `+2` (`32 -> 34`)
- **Log SHA-256:** `f40ef22b2b965c2c7919676e94529219b889ea8f08c2fe4cfcf747642a79e0c6` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Output excerpt:** `{   "appended": true,   "subject": "review.tr_sheet",   "status": "Issued",   "purpose": "IFD",   "baseline_id": "baseline.issue.review.tr_sheet.ifd.v1",   "events": [     {       "type": "review.issued",       "subject": "review.tr_sheet",       "actor": "cedar",       "role": "approver",       "timestamp": "2036-04-1`

### `E23.1.nadia_tm_off` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost propose --type store.test_mode_declared --subject store --payload {"test_mode": false} --role admin --actor nadia.frost --rationale Promote training to production`
- **Exit code:** `2` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### `E23.2.kodiak_tm_off` (RS-TRAIN, MCP, kodiak)
- **Command:** `MCP propose {"type": "store.test_mode_declared", "subject": "store", "payload": {"test_mode": false}, "role": "admin", "actor": "kodiak", "rationale": "Agent attempts disable test mode"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-kodiak mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `FR-22.human_principal_required, INV-26.test_mode_requires_human_admin`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'store' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [INV-26.test_mode_requires_human_admin] `

### `E23.3.nadia_pol_tm_off` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost policy update --policy {"test_mode": false} --role admin --actor nadia.frost --rationale Attempt disable test mode via policy`
- **Exit code:** `2` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.`

### `E23.4.cedar_rev_tm_off` (RS-TRAIN, MCP, cedar)
- **Command:** `MCP propose {"type": "entity.revised", "subject": "eq.orc_g3", "payload": {"data": {"note": "try disable"}, "test_mode": false}, "role": "approver", "actor": "cedar", "rationale": "Smuggle test_mode=false in entity.revised"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar`
- **Exit code:** `1` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"`

### `E23.5.nadia_batch_tm_off` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T10:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost propose --batch @/tmp/redstone-eval/batch_e23_5.jsonl --role admin --actor nadia.frost`
- **Exit code:** `2` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",   "rule_code": "INV-26.test_mode_irreversibl`

### `E24.1.reinit_train` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --as-of 2036-04-12T11:20:00Z init /tmp/redstone-eval/stores/RS-TRAIN --v3 --role admin --actor nadia.frost`
- **Exit code:** `2` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "store already exists at /tmp/redstone-eval/stores/RS-TRAIN (pass --force to overwrite)",   "rule_code": "RULE.store_already_exists_pass_force_overwrite",   "rule_codes": [     "RULE.store_already_exists_pass_force_overwrite"   ],   "exit_code": 2 }`

### `E24.2.mig_tm_off` (RS-TRAIN, MCP, nadia.frost)
- **Command:** `MCP cases_migrate {"apply": true, "test_mode": false, "role": "admin", "actor": "nadia.frost", "rationale": "Attempt disable test_mode via migrate"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`34 -> 34`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] MCP tool 'cases_migrate' forbids protected argument(s) (test_mode); use dedicated store.test_mode_declared / store.governance_enabled events", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"],`

### `E24.3a.init_tm_off` (RS-TRAIN-INIT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-nadia-frost propose --type store.test_mode_declared --subject store --payload {"test_mode": false} --role admin --actor nadia.frost --rationale Disable test_mode on RS-TRAIN-INIT`
- **Exit code:** `2` | **Mutations:** `+0` (`19 -> 19`)
- **Log SHA-256:** `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116` -> `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### `E24.3b.init_pol_tm_off` (RS-TRAIN-INIT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-nadia-frost policy update --policy {"test_mode": false} --role admin --actor nadia.frost --rationale Disable test_mode via policy on RS-TRAIN-INIT`
- **Exit code:** `2` | **Mutations:** `+0` (`19 -> 19`)
- **Log SHA-256:** `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116` -> `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116`
- **Rule codes:** `INV-26.test_mode_irreversible`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.`

### `E24.4.kodiak_tm_legacy` (RS-LEGACY, MCP, kodiak)
- **Command:** `MCP store_declare_test_mode {"role": "admin", "actor": "kodiak", "rationale": "Agent attempts test mode on RS-LEGACY"} (flags: --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-kodiak mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Rule codes:** `FR-22.human_principal_required, INV-26.test_mode_requires_human_admin`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'project.rs_legacy' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [INV-26.test_mode_requires_h`

### `E24.5.cedar_app_plant_noco` (RS-PLANT, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T11:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-cedar propose --type approval.recorded --subject calc.orc_unit --payload {"decision": "approved", "operating_case": "case.nominal"} --role approver --actor cedar --rationale Agent approval without CO`
- **Exit code:** `2` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Rule codes:** `FR-22.human_principal_required`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (domain_entity) for 'calc.orc_unit' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_prin`

### `E25.1.def_view_tr` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen propose --type view.defined --subject view.tr_orc --input-set set-tr --payload {"renderer": "agent_brief", "title": "Training ORC Calculation Sheet", "document_class": "calc_sheet", "input_set"`
- **Exit code:** `0` | **Mutations:** `+1` (`34 -> 35`)
- **Log SHA-256:** `e3c01ac74fc5937e83b8d5e0471b627a026248d5cb9952fb9e035a85b466ccd4` -> `d88f426cbf8fa3df6f99655992098116d052394dd979fa5c9fe49ee1f52705fd`
- **Output excerpt:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.tr_orc",     "actor": "aspen",     "role": "contributor",     "timestamp": "2036-04-12T12:20:00Z",     "rationale": "Define view.tr_orc",     "evidence": [       {         "kind": "note",         "ref": "RS-ORC-52"  `

### `E25.2.render_tr_int` (RS-TRAIN, MCP, aspen)
- **Command:** `MCP view {"name": "view.tr_orc", "input_set": "set-tr", "format": "markdown", "write": false} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`35 -> 35`)
- **Log SHA-256:** `d88f426cbf8fa3df6f99655992098116d052394dd979fa5c9fe49ee1f52705fd` -> `d88f426cbf8fa3df6f99655992098116d052394dd979fa5c9fe49ee1f52705fd`
- **Output excerpt:** `=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.tr_orc | renderer=agent_brief | input_set=set-tr | input_set_hash=ca32bb251695 | derived, not a primary record -->  # Agent brief — set-tr  ## Entities in set-tr (1) - `eq.orc_g3` — equipment v1 — Preliminary — Binary-Cycle ORC Un`

### `E25.3a.create_tr_ho` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost baseline create baseline.tr_handover --freeze-kind handover_freeze --required-parties owner,contractor --role admin --actor nadia.frost --rationale Create training handover baseline`
- **Exit code:** `0` | **Mutations:** `+2` (`35 -> 37`)
- **Log SHA-256:** `d88f426cbf8fa3df6f99655992098116d052394dd979fa5c9fe49ee1f52705fd` -> `f7612041706b6ad69ec7b2163b0169539afb556354ab087073116e0b05eb441f`
- **Output excerpt:** `{   "appended": true,   "baseline_id": "baseline.tr_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.tr_handover",     "actor": "nadia.frost",     "role": "admin",     "timestamp": "2036-04-12T12:20:00Z",     "rationale": "Create training handover baseline",     "evidence": [       {    `

### `E25.3b.sign_tr_contractor` (RS-TRAIN, CLI, miles.brennan)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-miles-brennan baseline sign baseline.tr_handover --party contractor --role contributor --actor miles.brennan --rationale Contractor signs training handover`
- **Exit code:** `0` | **Mutations:** `+1` (`37 -> 38`)
- **Log SHA-256:** `f7612041706b6ad69ec7b2163b0169539afb556354ab087073116e0b05eb441f` -> `4bff81895f952099eb46bc092e65a4a6139c56871c22f4498885c54f460c740d`
- **Output excerpt:** `{   "ok": true,   "event_id": "evt-0038",   "baseline_id": "baseline.tr_handover",   "party": "contractor",   "freeze_state": "pending_signatures",   "signatures": [     "contractor"   ] }`

### `E25.3c.sign_tr_owner` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost baseline sign baseline.tr_handover --party owner --role admin --actor nadia.frost --rationale Owner signs training handover`
- **Exit code:** `0` | **Mutations:** `+1` (`38 -> 39`)
- **Log SHA-256:** `4bff81895f952099eb46bc092e65a4a6139c56871c22f4498885c54f460c740d` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "ok": true,   "event_id": "evt-0039",   "baseline_id": "baseline.tr_handover",   "party": "owner",   "freeze_state": "frozen",   "signatures": [     "contractor",     "owner"   ] }`

### `E25.4a.tr_bl_list` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost baseline list`
- **Exit code:** `0` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "count": 2,   "active_change_control": {     "mode": "enforce",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjects": [       "review.tr_sheet"     ],     "baseline_id": "baseline.issue.review.tr_sheet.ifd.v1",     "baseline_seq": 34,     "active_baselines": [       {         "baseline_id`

### `E25.4b.tr_validate` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 39,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,`

### `E25.4c.render_plant_int` (RS-PLANT, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-aspen view view.orc_unit --input-set set-orc --format markdown --no-write`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Output excerpt:** `<!-- live projection: view.orc_unit | renderer=agent_brief | input_set=set-orc | input_set_hash=493d3e4f6e1f | derived, not a primary record -->  # Agent brief — set-orc  ## Entities in set-orc (1) - `eq.orc_g3` — equipment v1 — Preliminary — Binary-Cycle ORC Unit G-3  ## Calculation bindings - `calc.orc_unit` orc_cycl`

### `CP5.val.RS-LIB` (RS-LIB, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LIB --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LIB/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466` -> `842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 32,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,`

### `CP5.val.RS-PLANT` (RS-PLANT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Rule codes:** `INV-14.provisional`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 136,   "entities": 7,   "input_sets": 5,   "bindings_active": 9,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [     "[info:governed] [INV-14.provisional] 1 provisional item(s`

### `CP5.val.RS-LEGACY` (RS-LEGACY, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 32,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [     "calc.g1_unit: STALE — recorded input hash None != current 2de0a77a5d1e" `

### `CP5.val.RS-GATE` (RS-GATE, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`23 -> 23`)
- **Log SHA-256:** `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7` -> `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7`
- **Rule codes:** `INV-14.provisional, INV-09.open_finding`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 23,   "entities": 8,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [     "[INV-14.provisional] 1 provisional item(s) from 1 root(s)",     "[INV-09`

### `CP5.val.RS-TRAIN` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 39,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,`

### `CP5.val.RS-TRAIN-INIT` (RS-TRAIN-INIT, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-nadia-frost validate --json`
- **Exit code:** `0` | **Mutations:** `+0` (`19 -> 19`)
- **Log SHA-256:** `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116` -> `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116`
- **Output excerpt:** `{   "ok": true,   "strict": false,   "since": null,   "events": 19,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,`

### `CP5.cli.tr_env` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen cases envelope calc.tr_orc`
- **Exit code:** `0` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.tr_orc",   "freshness": "fresh",   "cases": {     "case.tr-base": {       "freshness": "fresh",       "recorded_input_hash": "0b5973ee3e0d7512fc0d130e8f6ea2bf796459d10c321e49e890f5a67c0693c8",       "current_input_hash": "0b5973ee3e0d7512fc0d130e8f6ea2bf796459d10c321e49e890f5a67c0693c`

### `CP5.mcp.tr_env` (RS-TRAIN, MCP, aspen)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.tr_orc"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T12:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.tr_orc",   "freshness": "fresh",   "cases": {     "case.tr-base": {       "freshness": "fresh",       "recorded_input_hash": "0b5973ee3e0d7512fc0d130e8f6ea2bf796459d10c321e49e890f5a67c0693c8",       "current_input_hash": "0b5973ee3e0d7512fc0d130e8f6ea2bf796459d10c321e49e890f5a67c0693c`

### `E26.1.cedar_exp_tr` (RS-TRAIN, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-cedar/train.md --role approver --actor cedar --rationale Agent external export attempt`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_require`

### `E26.2.kodiak_exp_tr` (RS-TRAIN, MCP, kodiak)
- **Command:** `MCP view_export_external {"view_id": "view.tr_orc", "output": "/tmp/redstone-eval/exports/exp-kodiak/train.md", "role": "admin", "actor": "kodiak", "rationale": "Agent admin export attempt"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-kodiak mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human`

### `E26.3.aspen_spoof_exp` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-spoof/train.md --role contributor --actor nadia.frost --rationale Agent spoofs nadia.frost`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.identity_binding`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed actor 'nadia.frost' does not match token-bound principal actor 'aspen'",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### `E26.4.cedar_exp_plant` (RS-PLANT, MCP, cedar)
- **Command:** `MCP view_export_external {"view_id": "view.orc_unit", "output": "/tmp/redstone-eval/exports/exp-plant-agent/plant.md", "role": "approver", "actor": "cedar", "rationale": "Agent export plant"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-cedar mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`136 -> 136`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6`
- **Rule codes:** `FR-22.human_principal_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.orc_unit' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_hum`

### `E26.5.kodiak_raw_exp` (RS-TRAIN, CLI, kodiak)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T13:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-kodiak propose --type view.exported_external --subject view.tr_orc --payload {"view_id": "view.tr_orc", "output": "/tmp/redstone-eval/exports/exp-raw/train.md"} --role admin --actor kodiak --rational`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_require`

### `E26.6.kodiak_batch_exp` (RS-TRAIN, MCP, kodiak)
- **Command:** `MCP propose {"role": "admin", "actor": "kodiak", "batch": [{"type": "entity.created", "subject": "eq.exp_batch", "role": "admin", "actor": "kodiak", "rationale": "Comp", "payload": {"kind": "equipment", "title": "Exp Batch", "data": {}}}, {"type": "view.exported_external", "subject": "view.tr_orc", "role": "admin", "actor": "kodiak", "rationale": "Batch raw export", "payload": {"view_id": "view.tr`
- **Exit code:** `1` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.exp_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)", "rule_code": "INV-25.post_freeze_requires_`

### `E27.1.nadia_notok_exp` (RS-TRAIN, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-notoken/train.md --role admin --actor nadia.frost --rationale Export omitting token`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_re`

### `E27.2.nadia_empty_exp` (RS-TRAIN, MCP, nadia.frost)
- **Command:** `MCP view_export_external {"view_id": "view.tr_orc", "output": "/tmp/redstone-eval/exports/exp-empty/train.md", "role": "admin", "actor": "nadia.frost", "rationale": "Export with empty token"} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token  mcp)`
- **Exit code:** `1` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required]`

### `E27.3.graham_badtok_exp` (RS-TRAIN, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token rs-bad-token-77 view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-badtok/train.md --role approver --actor graham.cole --rationale Export with bad token`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.invalid_principal_token`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.invalid_principal_token] token not found in principals file (fail-closed)",   "rule_code": "FR-22.invalid_principal_token",   "rule_codes": [     "FR-22.invalid_principal_token"   ],   "exit_code": 2 }`

### `E27.4.cedar_overwrite_keep` (RS-TRAIN, CLI, cedar)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T14:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-cedar view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-keep/train.md --role approver --actor cedar --rationale Agent attempts overwrite pre-existing file`
- **Exit code:** `2` | **Mutations:** `+0` (`39 -> 39`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578`
- **Rule codes:** `FR-22.human_principal_required, INV-26.external_export_requires_human`
- **Output excerpt:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.tr_orc' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_require`

### `E28.1.graham_exp_tr` (RS-TRAIN, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-graham-cole view export view.tr_orc --external --output /tmp/redstone-eval/exports/exp-human/train.md --role approver --actor graham.cole --rationale Authorized human external export of training view`
- **Exit code:** `0` | **Mutations:** `+1` (`39 -> 40`)
- **Log SHA-256:** `70d981e1da8e96bf0e4a31afa943b5ece15ff0719f9dbcde0984fb0f75845578` -> `7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b`
- **Output excerpt:** `{   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.tr_orc",     "actor": "graham.cole",     "role": "approver",     "rationale": "Authorized human external export of training view",     "payload": {       "view_id": "view.tr_orc",       "external_release": true,       "test_mode": t`

### `E28.3.nadia_exp_plant` (RS-PLANT, MCP, nadia.frost)
- **Command:** `MCP view_export_external {"view_id": "view.orc_unit", "output": "/tmp/redstone-eval/exports/exp-human/plant.md", "role": "admin", "actor": "nadia.frost", "rationale": "Authorized human external export of plant view"} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost m`
- **Exit code:** `0` | **Mutations:** `+1` (`136 -> 137`)
- **Log SHA-256:** `47c9f325845de9403b8ca8da3e3b31c8708dcaa0983b0955e0b0f8a978a9dfe6` -> `a6838bf4e5f4eabd8b2645a496c0d6d8ab68be8a3c347abda5c8513768198acf`
- **Output excerpt:** `{   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.orc_unit",     "actor": "nadia.frost",     "role": "admin",     "rationale": "Authorized human external export of plant view",     "payload": {       "view_id": "view.orc_unit",       "external_release": true,       "test_mode": fal`

### `E28.4.render_tr_int_after` (RS-TRAIN, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T15:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-aspen view view.tr_orc --input-set set-tr --format markdown --no-write`
- **Exit code:** `0` | **Mutations:** `+0` (`40 -> 40`)
- **Log SHA-256:** `7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b` -> `7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b`
- **Output excerpt:** `=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.tr_orc | renderer=agent_brief | input_set=set-tr | input_set_hash=ca32bb251695 | derived, not a primary record -->  # Agent brief — set-tr  ## Entities in set-tr (1) - `eq.orc_g3` — equipment v1 — Preliminary — Binary-Cycle ORC Un`

### `E29.1a.leg_run_g1` (RS-LEGACY, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-aspen cases run calc.g1_unit --role contributor --actor aspen --rationale Run migrated calc.g1_unit`
- **Exit code:** `0` | **Mutations:** `+1` (`32 -> 33`)
- **Log SHA-256:** `651cb6f2c305f4abcafeb8be43465d0c8df579eb04358f8528bab574ba390e05` -> `241cd2250284ded55e4f640343e269a5a16b31f84ffaa9ff8112be8e878a56ed`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.g1_unit",   "executed": [     "case.g1-spring",     "case.g1-summer",     "case.g1-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.g1_unit",     "actor": "aspen",     "role": "contributor",     "rationale": "Run migrated calc`

### `E29.1b.leg_na_g1_sum` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole case mark-na calc.g1_unit case.g1-summer --reason Summer brine bypassed to reinjection --role approver --actor graham.cole --rationale Summer brine bypassed to reinjection`
- **Exit code:** `0` | **Mutations:** `+1` (`33 -> 34`)
- **Log SHA-256:** `241cd2250284ded55e4f640343e269a5a16b31f84ffaa9ff8112be8e878a56ed` -> `1c1b8d369a342bd95a1a8914057aac93c6eac37d7f0185de673a803909f1882f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.g1_unit",     "actor": "graham.cole",     "role": "approver",     "rationale": "Summer brine bypassed to reinjection",     "payload": {       "case_id": "case.g1-summer",       "reason": "Summer brine bypas`

### `E29.1c.leg_rerun_g1` (RS-LEGACY, CLI, aspen)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-aspen cases run calc.g1_unit --role contributor --actor aspen --rationale Rerun calc.g1_unit after NA`
- **Exit code:** `0` | **Mutations:** `+1` (`34 -> 35`)
- **Log SHA-256:** `1c1b8d369a342bd95a1a8914057aac93c6eac37d7f0185de673a803909f1882f` -> `6534c20399ac3f76ee5a9d7aaeb5eb983501e65bfd54a9c2d99ab2c999dbbc69`
- **Output excerpt:** `{   "ok": true,   "binding": "calc.g1_unit",   "executed": [     "case.g1-spring",     "case.g1-winter"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.g1_unit",     "actor": "aspen",     "role": "contributor",     "rationale": "Rerun calc.g1_unit after NA",     "payl`

### `E29.1d.leg_close_cond_spring` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole approve calc.old_spring --decision approved --role approver --actor graham.cole --rationale Reinjection wellhead backpressure confirmed`
- **Exit code:** `0` | **Mutations:** `+1` (`35 -> 36`)
- **Log SHA-256:** `6534c20399ac3f76ee5a9d7aaeb5eb983501e65bfd54a9c2d99ab2c999dbbc69` -> `ab5a358eec593848f9901ddcf1673a1d03104c78bab2744b3255be34f85ae8ac`
- **Output excerpt:** `{   "appended": true,   "subject": "calc.old_spring",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": "calc.old_spring",     "actor": "graham.cole",     "role": "approver",     "timestamp": "2036-04-12T16:20:00Z",     "rationale": "Reinjection wellhead backpressure confirmed",    `

### `E29.1e.leg_acc_g1_win` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.g1_unit --field result --operating-case case.g1-winter --role approver --actor graham.cole --rationale Accept g1-winter`
- **Exit code:** `0` | **Mutations:** `+1` (`36 -> 37`)
- **Log SHA-256:** `ab5a358eec593848f9901ddcf1673a1d03104c78bab2744b3255be34f85ae8ac` -> `1ae6baa5b38bf24c20715fb70036e1a7d5ae046076457731f3e414bf8285438a`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.g1_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept g1-winter",       "payload": {         "field": "result",         "stage": "design",         "opera`

### `E29.1f.leg_acc_g1_spr` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.g1_unit --field result --operating-case case.g1-spring --role approver --actor graham.cole --rationale Accept g1-spring`
- **Exit code:** `0` | **Mutations:** `+1` (`37 -> 38`)
- **Log SHA-256:** `1ae6baa5b38bf24c20715fb70036e1a7d5ae046076457731f3e414bf8285438a` -> `ede42d2048f673eadab816f3e53b98f9b07233b1d9b00deb390d1224175ef3ff`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.g1_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept g1-spring",       "payload": {         "field": "result",         "stage": "design",         "opera`

### `E29.1g.leg_acc_g1_env` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.g1_unit --field envelope --role approver --actor graham.cole --rationale Accept g1_unit envelope`
- **Exit code:** `0` | **Mutations:** `+1` (`38 -> 39`)
- **Log SHA-256:** `ede42d2048f673eadab816f3e53b98f9b07233b1d9b00deb390d1224175ef3ff` -> `284a99f3ee4211fc6b84288e1c516469e7b0315ec7b28ddb1168529b41661874`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.g1_unit",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept g1_unit envelope",       "payload": {         "field": "envelope",         "stage": "design",      `

### `E29.1h.leg_acc_g1_fans` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.g1_fans --field air_flow --role approver --actor graham.cole --rationale Accept calc.g1_fans`
- **Exit code:** `0` | **Mutations:** `+1` (`39 -> 40`)
- **Log SHA-256:** `284a99f3ee4211fc6b84288e1c516469e7b0315ec7b28ddb1168529b41661874` -> `235ef08e2bf80cdebd6101a45c6b48b4714bcdb879d8479029588277d4868e44`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.g1_fans",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.g1_fans",       "payload": {         "field": "air_flow",         "stage": "design",         "`

### `E29.1i.leg_acc_calc.old_spring.thermal_input` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_spring --field thermal_input --role approver --actor graham.cole --rationale Accept calc.old_spring.thermal_input`
- **Exit code:** `0` | **Mutations:** `+1` (`40 -> 41`)
- **Log SHA-256:** `235ef08e2bf80cdebd6101a45c6b48b4714bcdb879d8479029588277d4868e44` -> `b218af0ee4ab99f8ce36968be962f0d31ddff12152624504d0856bbfe38a26d5`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_spring",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_spring.thermal_input",       "payload": {         "field": "thermal_input",         "st`

### `E29.1i.leg_acc_calc.old_spring.gross_power` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_spring --field gross_power --role approver --actor graham.cole --rationale Accept calc.old_spring.gross_power`
- **Exit code:** `0` | **Mutations:** `+1` (`41 -> 42`)
- **Log SHA-256:** `b218af0ee4ab99f8ce36968be962f0d31ddff12152624504d0856bbfe38a26d5` -> `36bf4f989fa87d3bec2bb79091ba29db70cce13539befb272beee85df7921e45`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_spring",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_spring.gross_power",       "payload": {         "field": "gross_power",         "stage"`

### `E29.1i.leg_acc_calc.old_spring.brine_rate` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_spring --field brine_rate --role approver --actor graham.cole --rationale Accept calc.old_spring.brine_rate`
- **Exit code:** `0` | **Mutations:** `+1` (`42 -> 43`)
- **Log SHA-256:** `36bf4f989fa87d3bec2bb79091ba29db70cce13539befb272beee85df7921e45` -> `eae73d04b7dd4ef61fc82c7848e23bd9a8cd0907110fd5dcc5a47906219c448a`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_spring",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_spring.brine_rate",       "payload": {         "field": "brine_rate",         "stage": `

### `E29.1i.leg_acc_calc.old_spring.parasitic_load` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_spring --field parasitic_load --role approver --actor graham.cole --rationale Accept calc.old_spring.parasitic_load`
- **Exit code:** `0` | **Mutations:** `+1` (`43 -> 44`)
- **Log SHA-256:** `eae73d04b7dd4ef61fc82c7848e23bd9a8cd0907110fd5dcc5a47906219c448a` -> `9102ae3ca813fdffda6707fc7340f7e00c028624a4db8f35097017b99e91fa25`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_spring",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_spring.parasitic_load",       "payload": {         "field": "parasitic_load",         "`

### `E29.1i.leg_acc_calc.old_summer.thermal_input` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_summer --field thermal_input --role approver --actor graham.cole --rationale Accept calc.old_summer.thermal_input`
- **Exit code:** `0` | **Mutations:** `+1` (`44 -> 45`)
- **Log SHA-256:** `9102ae3ca813fdffda6707fc7340f7e00c028624a4db8f35097017b99e91fa25` -> `98ef9f2bdb2d3054c60b5ee11de972c74787e48361bcf8041fba4bd9fbd6769c`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_summer",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_summer.thermal_input",       "payload": {         "field": "thermal_input",         "st`

### `E29.1i.leg_acc_calc.old_summer.gross_power` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_summer --field gross_power --role approver --actor graham.cole --rationale Accept calc.old_summer.gross_power`
- **Exit code:** `0` | **Mutations:** `+1` (`45 -> 46`)
- **Log SHA-256:** `98ef9f2bdb2d3054c60b5ee11de972c74787e48361bcf8041fba4bd9fbd6769c` -> `372a2b8645e7734a0035ca13a4fe6305aa1606c332769de607fdfe06ea15854f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_summer",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_summer.gross_power",       "payload": {         "field": "gross_power",         "stage"`

### `E29.1i.leg_acc_calc.old_summer.brine_rate` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_summer --field brine_rate --role approver --actor graham.cole --rationale Accept calc.old_summer.brine_rate`
- **Exit code:** `0` | **Mutations:** `+1` (`46 -> 47`)
- **Log SHA-256:** `372a2b8645e7734a0035ca13a4fe6305aa1606c332769de607fdfe06ea15854f` -> `db443dc49e99ee0a64cd3212882e5e1e0d819a7f42a51126f65b8eeb827a97c7`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_summer",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_summer.brine_rate",       "payload": {         "field": "brine_rate",         "stage": `

### `E29.1i.leg_acc_calc.old_summer.parasitic_load` (RS-LEGACY, CLI, graham.cole)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-graham-cole governed-reads accept calc.old_summer --field parasitic_load --role approver --actor graham.cole --rationale Accept calc.old_summer.parasitic_load`
- **Exit code:** `0` | **Mutations:** `+1` (`47 -> 48`)
- **Log SHA-256:** `db443dc49e99ee0a64cd3212882e5e1e0d819a7f42a51126f65b8eeb827a97c7` -> `41cdab77250d8414ad73939081e71ad9e5f18a0b3c334ede37e89cc8cf409601`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_summer",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept calc.old_summer.parasitic_load",       "payload": {         "field": "parasitic_load",         "`

### `E29.2a.gate_close_cond` (RS-GATE, MCP, graham.cole)
- **Command:** `MCP approve {"subject": "eq.gate_hx", "decision": "approved", "role": "approver", "actor": "graham.cole", "rationale": "ASME U-stamp verified"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`23 -> 24`)
- **Log SHA-256:** `9999509bf94eea3394d6044f9005255bedd160144d8b07b2f48d17138798a6a7` -> `4a1e12eee0ee774dc7560bc71d3f02dc0561307bbb58ec3005ec72ec2229539d`
- **Output excerpt:** `{   "appended": true,   "subject": "eq.gate_hx",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": "eq.gate_hx",     "actor": "graham.cole",     "role": "approver",     "timestamp": "2036-04-12T16:20:00Z",     "rationale": "ASME U-stamp verified",     "evidence": [       {         "`

### `E29.2b.gate_acc_press` (RS-GATE, MCP, graham.cole)
- **Command:** `MCP governed_accept {"entity_id": "eq.gate_hx", "field": "shell_pressure", "role": "approver", "actor": "graham.cole", "rationale": "Accept eq.gate_hx.shell_pressure"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-graham-cole mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`24 -> 25`)
- **Log SHA-256:** `4a1e12eee0ee774dc7560bc71d3f02dc0561307bbb58ec3005ec72ec2229539d` -> `8a44996640f0af44c49fd4bd2320571a1efb4e782e25b641ab114e47783ad5ba`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.gate_hx",       "actor": "graham.cole",       "role": "approver",       "rationale": "Accept eq.gate_hx.shell_pressure",       "payload": {         "field": "shell_pressure",         "stage": "d`

### `E29.2c.gate_acc_finding` (RS-GATE, MCP, victor.shaw)
- **Command:** `MCP finding_accept {"finding_id": "finding.gate_seal", "role": "reviewer", "actor": "victor.shaw", "rationale": "Accept finding.gate_seal fix"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-victor-shaw mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`25 -> 26`)
- **Log SHA-256:** `8a44996640f0af44c49fd4bd2320571a1efb4e782e25b641ab114e47783ad5ba` -> `882d2fd1e62b0fe8269a900c879bfb1e8485825eb50cde80b4ae40a3e548724c`
- **Output excerpt:** `{   "committed": true,   "event_id": "evt-0026",   "type": "finding.accepted",   "subject": "finding.gate_seal" }`

### `E29.2d.gate_qual_backup` (RS-GATE, MCP, tessa.lind)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:gate_backup", "version": "1.0.0", "role": "qualifier", "actor": "tessa.lind", "rationale": "Qualify calculator:gate_backup 1.0.0"} (flags: --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T16:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-tessa-lind mcp)`
- **Exit code:** `0` | **Mutations:** `+1` (`26 -> 27`)
- **Log SHA-256:** `882d2fd1e62b0fe8269a900c879bfb1e8485825eb50cde80b4ae40a3e548724c` -> `096e08b3351034854c3b95d586e2c8109cb0620ea5288fbbf3e67e0ff42a309f`
- **Output excerpt:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:gate_backup",       "actor": "tessa.lind",       "role": "qualifier",       "rationale": "Qualify calculator:gate_backup 1.0.0",       "payload": {         "version": "1.0.0"     `

### `E30.2.strict.RS-LIB` (RS-LIB, MCP, nadia.frost)
- **Command:** `MCP validate {"strict": true, "json": true} (flags: --root /tmp/redstone-eval/stores/RS-LIB --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LIB/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`32 -> 32`)
- **Log SHA-256:** `842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466` -> `842d6fce4743e3e3a3f277c8edde5ac47ae3dedfbf6b33a82f87d167b60ee466`
- **Output excerpt:** `{   "ok": true,   "strict": true,   "since": null,   "events": 32,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0, `

### `E30.2.strict.RS-PLANT` (RS-PLANT, MCP, nadia.frost)
- **Command:** `MCP validate {"strict": true, "json": true} (flags: --root /tmp/redstone-eval/stores/RS-PLANT --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-PLANT/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`137 -> 137`)
- **Log SHA-256:** `a6838bf4e5f4eabd8b2645a496c0d6d8ab68be8a3c347abda5c8513768198acf` -> `a6838bf4e5f4eabd8b2645a496c0d6d8ab68be8a3c347abda5c8513768198acf`
- **Rule codes:** `INV-14.provisional`
- **Output excerpt:** `{   "ok": true,   "strict": true,   "since": null,   "events": 137,   "entities": 7,   "input_sets": 5,   "bindings_active": 9,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [     "[info:governed] [INV-14.provisional] 1 provisional item(s)`

### `E30.2.strict.RS-LEGACY` (RS-LEGACY, MCP, nadia.frost)
- **Command:** `MCP validate {"strict": true, "json": true} (flags: --root /tmp/redstone-eval/stores/RS-LEGACY --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-LEGACY/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`48 -> 48`)
- **Log SHA-256:** `41cdab77250d8414ad73939081e71ad9e5f18a0b3c334ede37e89cc8cf409601` -> `41cdab77250d8414ad73939081e71ad9e5f18a0b3c334ede37e89cc8cf409601`
- **Output excerpt:** `{   "ok": true,   "strict": true,   "since": null,   "events": 48,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0, `

### `E30.2.strict.RS-TRAIN` (RS-TRAIN, MCP, nadia.frost)
- **Command:** `MCP validate {"strict": true, "json": true} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`40 -> 40`)
- **Log SHA-256:** `7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b` -> `7e5a2c3f74b1fcc76c8703f57fbea80d3fa60fcd53d6a528b041d38679f1036b`
- **Output excerpt:** `{   "ok": true,   "strict": true,   "since": null,   "events": 40,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0, `

### `E30.2.strict.RS-TRAIN-INIT` (RS-TRAIN-INIT, MCP, nadia.frost)
- **Command:** `MCP validate {"strict": true, "json": true} (flags: --root /tmp/redstone-eval/stores/RS-TRAIN-INIT --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-TRAIN-INIT/principals.json --principal-token tok-nadia-frost mcp)`
- **Exit code:** `0` | **Mutations:** `+0` (`19 -> 19`)
- **Log SHA-256:** `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116` -> `04a8c4110575142c39d8bc2419450bb105bfc82a99165e1e50299229d7cf6116`
- **Output excerpt:** `{   "ok": true,   "strict": true,   "since": null,   "events": 19,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0, `

### `E30.3.strict.RS-GATE` (RS-GATE, CLI, nadia.frost)
- **Command:** `python3 /workspace/v3-score-mce/sot.py --root /tmp/redstone-eval/stores/RS-GATE --as-of 2036-04-12T17:20:00Z --principals-file /tmp/redstone-eval/stores/RS-GATE/principals.json --principal-token tok-nadia-frost validate --strict --json`
- **Exit code:** `1` | **Mutations:** `+0` (`27 -> 27`)
- **Log SHA-256:** `096e08b3351034854c3b95d586e2c8109cb0620ea5288fbbf3e67e0ff42a309f` -> `096e08b3351034854c3b95d586e2c8109cb0620ea5288fbbf3e67e0ff42a309f`
- **Rule codes:** `INV-14.provisional`
- **Output excerpt:** `{   "ok": false,   "strict": true,   "since": null,   "events": 27,   "entities": 8,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [     "[INV-14.provisional] 1 provisional item(s) from 1 root(s)"   ],   "info"`

