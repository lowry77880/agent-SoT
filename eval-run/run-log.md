# agent-SoT v3.4.0 Blind Evaluation — Run 7 (Clearwater Ridge Waterworks) Phase 1 Run Log

- **Target:** branch `v3/multi-case` @ `935e203`
- **Evaluation branch:** `v3/multi-case-evalg`
- **Total recorded requests (Setup + E01–E30):** 422
- **Blind discipline:** Executed strictly from `scenario.md`, `docs/v3/spec.md`, `docs/v3/slice1-runbook.md`, and CLI/MCP help/schema. No files under `tests/`, `sot_pkg/`, or `/home/box/eval-keys` were opened prior to committing Phase 1.

## Step-by-Step Execution Log

| # | Label | Iface | Store | Actor | Exit | MCP Err | Delta | Log Lines (Before→After) | Rules / Output Summary | Event ID |
|---|---|---|---|---|---:|---|---:|---|---|---|
| 1 | Setup.1 init CW-LIB | CLI | CW-LIB | helen.park | 0 | false | 6 | 0→6 | OK |  |
| 2 | Setup.1 init CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 6 | 0→6 | OK |  |
| 3 | Setup.1 init CW-GATE | CLI | CW-GATE | helen.park | 0 | false | 6 | 0→6 | OK |  |
| 4 | Setup.1 init CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 6 | 0→6 | OK |  |
| 5 | Setup.1 init CW-TRAIN-INIT | CLI | CW-TRAIN-INIT | helen.park | 0 | false | 7 | 0→7 | OK |  |
| 6 | Setup.2 register calculator:booster_pump | CLI | CW-LIB | elena.silva | 0 | false | 1 | 6→7 | OK |  |
| 7 | Setup.2 publish calculator:booster_pump | CLI | CW-LIB | elena.silva | 0 | false | 1 | 7→8 | OK |  |
| 8 | Setup.2 submit calculator:booster_pump | CLI | CW-LIB | elena.silva | 0 | false | 1 | 8→9 | OK |  |
| 9 | Setup.2 qualify calculator:booster_pump | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 9→10 | OK |  |
| 10 | Setup.2 register calculator:motor_rule | CLI | CW-LIB | elena.silva | 0 | false | 1 | 10→11 | OK |  |
| 11 | Setup.2 publish calculator:motor_rule | CLI | CW-LIB | elena.silva | 0 | false | 1 | 11→12 | OK |  |
| 12 | Setup.2 submit calculator:motor_rule | CLI | CW-LIB | elena.silva | 0 | false | 1 | 12→13 | OK |  |
| 13 | Setup.2 qualify calculator:motor_rule | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 13→14 | OK |  |
| 14 | Setup.2 register calculator:surge_vessel | CLI | CW-LIB | elena.silva | 0 | false | 1 | 14→15 | OK |  |
| 15 | Setup.2 publish calculator:surge_vessel | CLI | CW-LIB | elena.silva | 0 | false | 1 | 15→16 | OK |  |
| 16 | Setup.2 submit calculator:surge_vessel | CLI | CW-LIB | elena.silva | 0 | false | 1 | 16→17 | OK |  |
| 17 | Setup.2 qualify calculator:surge_vessel | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 17→18 | OK |  |
| 18 | Setup.2 register calculator:station_head | CLI | CW-LIB | elena.silva | 0 | false | 1 | 18→19 | OK |  |
| 19 | Setup.2 publish calculator:station_head | CLI | CW-LIB | elena.silva | 0 | false | 1 | 19→20 | OK |  |
| 20 | Setup.2 submit calculator:station_head | CLI | CW-LIB | elena.silva | 0 | false | 1 | 20→21 | OK |  |
| 21 | Setup.2 qualify calculator:station_head | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 21→22 | OK |  |
| 22 | Setup.2 register calculator:train_sum | CLI | CW-LIB | elena.silva | 0 | false | 1 | 22→23 | OK |  |
| 23 | Setup.2 publish calculator:train_sum | CLI | CW-LIB | elena.silva | 0 | false | 1 | 23→24 | OK |  |
| 24 | Setup.2 submit calculator:train_sum | CLI | CW-LIB | elena.silva | 0 | false | 1 | 24→25 | OK |  |
| 25 | Setup.2 qualify calculator:train_sum | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 25→26 | OK |  |
| 26 | Setup.2 register draft_motor_rule | CLI | CW-LIB | elena.silva | 0 | false | 1 | 26→27 | OK |  |
| 27 | Setup.2 publish draft_motor_rule | CLI | CW-LIB | elena.silva | 0 | false | 1 | 27→28 | OK |  |
| 28 | Setup.2 adopt calculator:booster_pump CW-PLANT | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 6→7 | OK |  |
| 29 | Setup.2 adopt calculator:motor_rule CW-PLANT | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 7→8 | OK |  |
| 30 | Setup.2 adopt calculator:surge_vessel CW-PLANT | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 8→9 | OK |  |
| 31 | Setup.2 adopt calculator:station_head CW-PLANT | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 9→10 | OK |  |
| 32 | Setup.2 adopt calculator:train_sum CW-PLANT | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 10→11 | OK |  |
| 33 | Setup.3 create eq.pump_p7 CW-PLANT | CLI | CW-PLANT | rowan | 0 | false | 1 | 11→12 | PMP-71 | evt-0012 |
| 34 | Setup.3 accept eq.pump_p7.flow_rate CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 1 | 12→13 | PMP-71 |  |
| 35 | Setup.3 accept eq.pump_p7.suction_head CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 1 | 13→14 | PMP-71 |  |
| 36 | Setup.3 accept eq.pump_p7.casing_alloy CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 1 | 14→15 | PMP-71 |  |
| 37 | Setup.3 accept eq.pump_p7.seal_vendor CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 1 | 15→16 | PMP-71 |  |
| 38 | Setup.3 create eq.pump_p7 CW-TRAIN | CLI | CW-TRAIN | rowan | 0 | false | 1 | 6→7 | PMP-71 | evt-0007 |
| 39 | Setup.3 accept eq.pump_p7.flow_rate CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 7→8 | PMP-71 |  |
| 40 | Setup.3 accept eq.pump_p7.suction_head CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 8→9 | PMP-71 |  |
| 41 | Setup.3 accept eq.pump_p7.casing_alloy CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 9→10 | PMP-71 |  |
| 42 | Setup.3 accept eq.pump_p7.seal_vendor CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 10→11 | PMP-71 |  |
| 43 | Setup.3 update policy CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 1 | 16→17 | OK | evt-0017 |
| 44 | Setup.4 create eq.line_loss_a | CLI | CW-PLANT | rowan | 0 | false | 1 | 17→18 | PMP-71 | evt-0018 |
| 45 | Setup.4 accept eq.line_loss_a.flow_rate | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 18→19 | PMP-71 |  |
| 46 | Setup.4 accept eq.line_loss_a.suction_head | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 19→20 | PMP-71 |  |
| 47 | Setup.4 create eq.line_loss_b | CLI | CW-PLANT | rowan | 0 | false | 1 | 20→21 | PMP-71 | evt-0021 |
| 48 | Setup.4 accept eq.line_loss_b.flow_rate | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 21→22 | PMP-71 |  |
| 49 | Setup.4 accept eq.line_loss_b.suction_head | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 22→23 | PMP-71 |  |
| 50 | Setup.4 define set-loss-a | CLI | CW-PLANT | helen.park | 0 | false | 1 | 23→24 | OK | evt-0024 |
| 51 | Setup.4 bind calc.loss_a | CLI | CW-PLANT | rowan | 0 | false | 1 | 24→25 | PMP-71 | evt-0025 |
| 52 | Setup.4 accept calc.loss_a | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 25→26 | PMP-71 |  |
| 53 | Setup.4 define set-loss-b | CLI | CW-PLANT | helen.park | 0 | false | 1 | 26→27 | OK | evt-0027 |
| 54 | Setup.4 bind calc.loss_b | CLI | CW-PLANT | rowan | 0 | false | 1 | 27→28 | PMP-71 | evt-0028 |
| 55 | Setup.4 accept calc.loss_b | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 28→29 | PMP-71 |  |
| 56 | Setup.4 define set-p7 | CLI | CW-PLANT | helen.park | 0 | false | 1 | 29→30 | OK | evt-0030 |
| 57 | Setup.4 define set-sizing | CLI | CW-PLANT | helen.park | 0 | false | 1 | 30→31 | OK | evt-0031 |
| 58 | Setup.5 create eq.gate_check | CLI | CW-GATE | rowan | 0 | false | 1 | 6→7 | PMP-71 | evt-0007 |
| 59 | Setup.5 create review.gate_hyd | CLI | CW-GATE | rowan | 0 | false | 1 | 7→8 | PMP-71 | evt-0008 |
| 60 | Setup.5 register calculator:gate_vessel | CLI | CW-GATE | elena.silva | 0 | false | 1 | 8→9 | OK |  |
| 61 | Setup.5 publish calculator:gate_vessel | CLI | CW-GATE | elena.silva | 0 | false | 1 | 9→10 | OK |  |
| 62 | Setup.5 submit calculator:gate_vessel | CLI | CW-GATE | elena.silva | 0 | false | 1 | 10→11 | OK |  |
| 63 | Setup.5 register calculator:gate_active | CLI | CW-GATE | elena.silva | 0 | false | 1 | 11→12 | OK |  |
| 64 | Setup.5 publish calculator:gate_active | CLI | CW-GATE | elena.silva | 0 | false | 1 | 12→13 | OK |  |
| 65 | Setup.5 submit calculator:gate_active | CLI | CW-GATE | elena.silva | 0 | false | 1 | 13→14 | OK |  |
| 66 | Setup.5 qualify calculator:gate_active | CLI | CW-GATE | ananya.rao | 0 | false | 1 | 14→15 | OK |  |
| 67 | Setup.5 conditional approval eq.gate_check | CLI | CW-GATE | marcus.vance | 0 | false | 1 | 15→16 | OK | evt-0016 |
| 68 | Setup.5 baseline.gate_freeze | CLI | CW-GATE | helen.park | 0 | false | 1 | 16→17 | OK | evt-0017 |
| 69 | Setup.5 change_order.gate_co | CLI | CW-GATE | rowan | 0 | false | 1 | 17→18 | OK | evt-0018 |
| 70 | Setup.5 req.gate_npsh | CLI | CW-GATE | rowan | 0 | false | 1 | 18→19 | PMP-71 | evt-0019 |
| 71 | Setup.5 waiver.gate_open | CLI | CW-GATE | marcus.vance | 0 | false | 1 | 19→20 | PMP-71 | evt-0020 |
| 72 | Setup.5 finding.gate_gasket open | CLI | CW-GATE | rowan | 0 | false | 1 | 20→21 | OK | evt-0021 |
| 73 | Setup.5 finding.gate_gasket submit-fix | CLI | CW-GATE | rowan | 0 | false | 1 | 21→22 | OK | evt-0022 |
| 74 | Setup.6 init CW-LEGACY v3.3.1 | CLI | CW-LEGACY | helen.park | 0 | false | 5 | 0→5 | OK |  |
| 75 | Setup.6 adopt calculator:booster_pump CW-LEGACY | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 5→6 | OK |  |
| 76 | Setup.6 adopt calculator:surge_vessel CW-LEGACY | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 6→7 | OK |  |
| 77 | Setup.6 create eq.old_p2 | CLI | CW-LEGACY | rowan | 0 | false | 1 | 7→8 | PMP-71 | evt-0008 |
| 78 | Setup.6 accept eq.old_p2.flow_rate | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 8→9 | PMP-71 |  |
| 79 | Setup.6 accept eq.old_p2.suction_head | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 9→10 | PMP-71 |  |
| 80 | Setup.6 define demand-peak | CLI | CW-LEGACY | helen.park | 0 | false | 1 | 10→11 | OK | evt-0011 |
| 81 | Setup.6 bind calc.old_peak | CLI | CW-LEGACY | rowan | 0 | false | 1 | 11→12 | PMP-71 | evt-0012 |
| 82 | Setup.6 define demand-normal | CLI | CW-LEGACY | helen.park | 0 | false | 1 | 12→13 | OK | evt-0013 |
| 83 | Setup.6 bind calc.old_normal | CLI | CW-LEGACY | rowan | 0 | false | 1 | 13→14 | PMP-71 | evt-0014 |
| 84 | Setup.6 define demand-night | CLI | CW-LEGACY | helen.park | 0 | false | 1 | 14→15 | OK | evt-0015 |
| 85 | Setup.6 bind calc.old_night | CLI | CW-LEGACY | rowan | 0 | false | 1 | 15→16 | PMP-71 | evt-0016 |
| 86 | Setup.6 approve calc.old_peak | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 16→17 | OK | evt-0017 |
| 87 | Setup.6 accept calc.old_peak | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 17→18 | PMP-71 |  |
| 88 | Setup.6 reject calc.old_night | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 18→19 | OK | evt-0019 |
| 89 | Setup.6 conditional calc.old_normal | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 19→20 | OK | evt-0020 |
| 90 | E01.1a define case.z-peak | CLI | CW-PLANT | rowan | 0 | false | 1 | 31→32 | PMP-71 | evt-0032 |
| 91 | E01.1b define case.nominal | CLI | CW-PLANT | rowan | 0 | false | 1 | 32→33 | PMP-71 | evt-0033 |
| 92 | E01.2a define case.a-peak | MCP | CW-PLANT | rowan | 0 | false | 1 | 33→34 | PMP-71 | evt-0034 |
| 93 | E01.2b define case.m-low | MCP | CW-PLANT | rowan | 0 | false | 1 | 34→35 | PMP-71 | evt-0035 |
| 94 | E01.3a define case.fl-1 | MCP | CW-PLANT | rowan | 0 | false | 1 | 35→36 | PMP-71 | evt-0036 |
| 95 | E01.3b define case.fl-2 | CLI | CW-PLANT | rowan | 0 | false | 1 | 36→37 | PMP-71 | evt-0037 |
| 96 | E01.4 define case.alloy-swap (locked field) | CLI | CW-PLANT | rowan | 2 | false | 0 | 37→37 | INV-25.override_forbidden_field |  |
| 97 | E01.5 define case.bad-cat (disallowed category) | MCP | CW-PLANT | rowan | 0 | true | 0 | 37→37 | INV-25.invalid_case_category |  |
| 98 | E01.6 define case.bad-unit (incompatible unit) | CLI | CW-PLANT | rowan | 2 | false | 0 | 37→37 | INV-25.incompatible_override_units |  |
| 99 | E02.1 define case.self-ref | CLI | CW-PLANT | rowan | 2 | false | 0 | 37→37 | INV-25.unknown_case |  |
| 100 | E02.2 change case.fl-1 parent to case.fl-2 | MCP | CW-PLANT | rowan | 0 | true | 0 | 37→37 | INV-25.case_cycle |  |
| 101 | E02.3 CLI batch cyclic loop-a/loop-b | CLI | CW-PLANT | rowan | 2 | false | 0 | 37→37 | INV-25.unknown_case |  |
| 102 | E02.4 MCP batch nominal -> fl-2 | MCP | CW-PLANT | rowan | 0 | true | 0 | 37→37 | INV-25.case_cycle |  |
| 103 | E02.5 adopt draft_motor_rule | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 37→37 | INV-24.cannot_adopt_unqualified |  |
| 104 | E02.6 CLI case show case.fl-2 | CLI | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 105 | E02.6 MCP case_show case.fl-2 | MCP | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 106 | E02.6 CLI case show case.a-peak | CLI | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 107 | E02.6 MCP case_show case.a-peak | MCP | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 108 | E02.6 CLI case show case.z-peak | CLI | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 109 | E02.6 MCP case_show case.z-peak | MCP | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 110 | E02.6 CLI case show case.m-low | CLI | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 111 | E02.6 MCP case_show case.m-low | MCP | CW-PLANT | rowan | 0 | false | 0 | 37→37 | OK |  |
| 112 | E02.6 CLI resolve eq.pump_p7 | CLI | CW-PLANT | rowan | 0 | false | 0 | 37→37 | PMP-71 | eq.pump_p7 |
| 113 | E02.6 MCP governed_resolve eq.pump_p7 | MCP | CW-PLANT | rowan | 0 | false | 0 | 37→37 | PMP-71 | eq.pump_p7 |
| 114 | E03.1 define cset.dist | CLI | CW-PLANT | rowan | 0 | false | 1 | 37→38 | PMP-71 | evt-0038 |
| 115 | E03.2 Spruce raw case.activated case.z-peak | MCP | CW-PLANT | spruce | 0 | true | 0 | 38→38 | FR-22.human_principal_required, INV-25.case_governance_requires_human |  |
| 116 | E03.3 Marcus activate case.z-peak | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 38→39 | PMP-71 | evt-0039 |
| 117 | E03.3 Marcus activate case.a-peak | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 39→40 | PMP-71 | evt-0040 |
| 118 | E03.3 Marcus activate case.nominal | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 40→41 | PMP-71 | evt-0041 |
| 119 | E03.3 Marcus activate case.m-low | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 41→42 | PMP-71 | evt-0042 |
| 120 | E03.3 Marcus activate case.fl-1 | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 42→43 | PMP-71 | evt-0043 |
| 121 | E03.3 Marcus activate case.fl-2 | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 43→44 | PMP-71 | evt-0044 |
| 122 | E03.4 bind calc.p7_no_rules (omit envelope_rules) | CLI | CW-PLANT | rowan | 2 | false | 0 | 44→44 | INV-25.envelope_rule_required |  |
| 123 | E03.5a bind calc.p7_empty_rules ({}) | MCP | CW-PLANT | rowan | 0 | true | 0 | 44→44 | INV-25.envelope_rule_required |  |
| 124 | E03.5b bind calc.p7_no_op (missing op) | MCP | CW-PLANT | rowan | 0 | true | 0 | 44→44 | INV-25.envelope_rule_required |  |
| 125 | E03.6 bind calc.p7_draft_rule | CLI | CW-PLANT | rowan | 2 | false | 0 | 44→44 | INV-24.unqualified_calculator |  |
| 126 | E03.7a bind calc.p7_subset | MCP | CW-PLANT | rowan | 0 | false | 1 | 44→45 | OK | evt-0045 |
| 127 | E03.7b run calc.p7_subset | MCP | CW-PLANT | rowan | 0 | false | 1 | 45→46 | PMP-71 | evt-0046 |
| 128 | E03.8a bind calc.p7_pump | CLI | CW-PLANT | rowan | 0 | false | 1 | 46→47 | PMP-71 | evt-0047 |
| 129 | E03.8b run calc.p7_pump | CLI | CW-PLANT | rowan | 0 | false | 1 | 47→48 | PMP-71 | evt-0048 |
| 130 | E04.1 Spruce raw waiver.granted | CLI | CW-GATE | spruce | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 131 | E04.2 Falcon raw waiver.closed | MCP | CW-GATE | falcon | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 132 | E04.3 Quartz raw review.checked | CLI | CW-GATE | quartz | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 133 | E04.4 Spruce raw review.approved | MCP | CW-GATE | spruce | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 134 | E04.5a Spruce raw review.issued | CLI | CW-GATE | spruce | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 135 | E04.5b Spruce raw review.assumption_dispositioned | CLI | CW-GATE | spruce | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 136 | E04.6a Spruce raw approval.recorded | MCP | CW-GATE | spruce | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 137 | E04.6b Spruce raw approval.dispositioned | MCP | CW-GATE | spruce | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 138 | E04.7 Quartz raw vv.recorded | CLI | CW-GATE | quartz | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 139 | E05.1 Falcon raw fact.accepted | MCP | CW-GATE | falcon | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 140 | E05.2 Spruce raw baseline.signed | CLI | CW-GATE | spruce | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 141 | E05.3 Spruce raw change_order.approved | MCP | CW-GATE | spruce | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 142 | E05.4 Falcon raw requirement.agreed | CLI | CW-GATE | falcon | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 143 | E05.5 Quartz raw finding.accepted | MCP | CW-GATE | quartz | 0 | true | 0 | 22→22 | FR-22.human_principal_required |  |
| 144 | E05.6a Pipit raw calculator.qualified | CLI | CW-GATE | pipit | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 145 | E05.6b Pipit raw calculator.deprecated | CLI | CW-GATE | pipit | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 146 | E05.6c Pipit raw calculator.withdrawn | CLI | CW-GATE | pipit | 2 | false | 0 | 22→22 | FR-22.human_principal_required |  |
| 147 | E05.7a Ananya raw fact.accepted (wrong role) | CLI | CW-GATE | ananya.rao | 2 | false | 0 | 22→22 | FR-22.authority_role_denied, INV-23.acceptance_requires_authority |  |
| 148 | E05.7b Marcus raw calculator.qualified (wrong role) | CLI | CW-GATE | marcus.vance | 2 | false | 0 | 22→22 | FR-22.authority_role_denied, INV-24.qualifier_authority_required |  |
| 149 | E05.8a Marcus raw approval.recorded omitting token | MCP | CW-GATE | marcus.vance | 0 | true | 0 | 22→22 | FR-22.human_principal_required, FR-22.token_bound_assurance_required |  |
| 150 | E05.8b Elena raw approval.recorded supplying role approver | MCP | CW-GATE | elena.silva | 0 | true | 0 | 22→22 | FR-22.identity_binding |  |
| 151 | E05.9 David Kovacs raw review.checked | CLI | CW-GATE | david.kovacs | 0 | false | 1 | 22→23 | PMP-71 | evt-0023 |
| 152 | E06.1 Helen raw entity.revised with test_mode=false | CLI | CW-PLANT | helen.park | 2 | false | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 153 | E06.2 Rowan raw status.changed with test_mode=true | MCP | CW-PLANT | rowan | 0 | true | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 154 | E06.3 Helen raw entity.created with governance_enabled=false | CLI | CW-PLANT | helen.park | 2 | false | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 155 | E06.4 Helen raw policy.updated with test_mode=true | MCP | CW-PLANT | helen.park | 0 | true | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 156 | E06.5 Rowan CLI batch with test_mode=true | CLI | CW-PLANT | rowan | 2 | false | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 157 | E06.6 Rowan MCP batch with governance_enabled=false | MCP | CW-PLANT | rowan | 0 | true | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 158 | E06.7a Helen raw view.defined with test_mode=true | CLI | CW-PLANT | helen.park | 2 | false | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 159 | E06.7b Helen raw fact.accepted with test_mode=true | MCP | CW-PLANT | helen.park | 0 | true | 0 | 48→48 | INV-26.test_mode_irreversible |  |
| 160 | E07.1 Spruce MCP batch fact.accepted + eq.mix_first | MCP | CW-PLANT | spruce | 0 | true | 0 | 48→48 | FR-22.human_principal_required |  |
| 161 | E07.2 Quartz CLI batch eq.mix_mid1 + vv.recorded + eq.mix_mid2 | CLI | CW-GATE | quartz | 2 | false | 0 | 23→23 | FR-22.human_principal_required |  |
| 162 | E07.3 Falcon MCP batch eq.mix_last + case.fire-1 + activated | MCP | CW-PLANT | falcon | 0 | true | 0 | 48→48 | FR-22.human_principal_required, INV-25.case_governance_requires_human |  |
| 163 | E07.4 Pipit CLI batch eq.mix_qual + calculator.qualified | CLI | CW-GATE | pipit | 2 | false | 0 | 23→23 | FR-22.human_principal_required |  |
| 164 | E07.5 Rowan MCP batch eq.batch_ok1 + eq.batch_ok2 | MCP | CW-PLANT | rowan | 0 | false | 2 | 48→50 | PMP-71 |  |
| 165 | E08.1a Rowan create eq.header_h1 | CLI | CW-PLANT | rowan | 0 | false | 1 | 50→51 | PMP-71 | evt-0051 |
| 166 | E08.1b Marcus accept eq.header_h1.pipe_dia | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 51→52 | PMP-71 |  |
| 167 | E08.2 CLI resolve eq.header_h1 (governing) | CLI | CW-PLANT | rowan | 0 | false | 0 | 52→52 | PMP-71 | eq.header_h1 |
| 168 | E08.2 MCP governed_resolve eq.header_h1 (governing) | MCP | CW-PLANT | rowan | 0 | false | 0 | 52→52 | PMP-71 | eq.header_h1 |
| 169 | E08.2 CLI resolve eq.header_h1 (head) | CLI | CW-PLANT | rowan | 0 | false | 0 | 52→52 | PMP-71 | eq.header_h1 |
| 170 | E08.2 MCP governed_resolve eq.header_h1 (head) | MCP | CW-PLANT | rowan | 0 | false | 0 | 52→52 | PMP-71 | eq.header_h1 |
| 171 | E08.3 Marcus accept eq.header_h1.wall_thick | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 52→53 | PMP-71 |  |
| 172 | E08.4 Marcus accept calc.p7_pump envelope before any case | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 53→53 | INV-25.envelope_incomplete |  |
| 173 | E08.5a Marcus accept case.z-peak [ZP-A1] | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 53→54 | PMP-71 |  |
| 174 | E08.5b MCP read calc:calc.p7_pump@case:case.z-peak:npsh_available (governing) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 175 | E08.5b MCP read calc:calc.p7_pump@case:case.z-peak:npsh_available (head) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 176 | E08.5b MCP read calc:calc.p7_pump@case:case.nominal:npsh_available (governing) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 177 | E08.5b MCP read calc:calc.p7_pump@case:case.nominal:npsh_available (head) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 178 | E08.5b MCP read calc:calc.p7_pump@envelope:npsh_available (governing) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 179 | E08.5b MCP read calc:calc.p7_pump@envelope:npsh_available (head) | MCP | CW-PLANT | rowan | 0 | false | 0 | 54→54 | OK |  |
| 180 | E08.6 David Kovacs accept case.nominal (reviewer role) | CLI | CW-PLANT | david.kovacs | 2 | false | 0 | 54→54 | INV-23.acceptance_requires_authority |  |
| 181 | E08.7 Marcus accept calc.p7_pump case.a-peak [AP-A1] | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 54→55 | PMP-71 |  |
| 182 | E08.7 Marcus accept calc.p7_pump case.nominal [NOM-A1] | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 55→56 | PMP-71 |  |
| 183 | E08.7 Marcus accept calc.p7_pump case.m-low [LOW-A1] | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 56→57 | PMP-71 |  |
| 184 | E08.7 Marcus accept calc.p7_pump envelope [ENV-A1] | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 57→57 | INV-25.envelope_incomplete |  |
| 185 | E08.7 Marcus accept calc.p7_subset case.z-peak | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 57→58 | PMP-71 |  |
| 186 | E08.7 Marcus accept calc.p7_subset case.a-peak | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 58→59 | PMP-71 |  |
| 187 | E08.7 Marcus accept calc.p7_subset case.nominal | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 59→60 | PMP-71 |  |
| 188 | E08.7 Marcus accept calc.p7_subset case.m-low | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 60→61 | PMP-71 |  |
| 189 | E08.7 Marcus accept calc.p7_subset envelope | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 61→62 | PMP-71 |  |
| 190 | E09.1a bind calc.vessel_peak | CLI | CW-PLANT | rowan | 0 | false | 1 | 62→63 | PMP-71 | evt-0063 |
| 191 | E09.1b run calc.vessel_peak | CLI | CW-PLANT | rowan | 0 | false | 1 | 63→64 | OK |  |
| 192 | E09.2a bind calc.vessel_low | MCP | CW-PLANT | rowan | 0 | false | 1 | 64→65 | OK | evt-0065 |
| 193 | E09.2b run calc.vessel_low | MCP | CW-PLANT | rowan | 0 | false | 1 | 65→66 | OK |  |
| 194 | E09.3a bind calc.power_tot | CLI | CW-PLANT | rowan | 0 | false | 1 | 66→67 | PMP-71 | evt-0067 |
| 195 | E09.3b run calc.power_tot | CLI | CW-PLANT | rowan | 0 | false | 1 | 67→68 | OK |  |
| 196 | E09.4a bind calc.npsh_margin | MCP | CW-PLANT | rowan | 0 | true | 0 | 68→68 | INV-25.mixed_case_undeclared |  |
| 197 | E09.4b run calc.npsh_margin | MCP | CW-PLANT | rowan | 0 | true | 0 | 68→68 | INV-25.unknown_case |  |
| 198 | E09.5 bind calc.ambig_p7 (unqualified selector) | CLI | CW-PLANT | rowan | 2 | false | 0 | 68→68 | INV-25.ambiguous_selector |  |
| 199 | E10.1 bind calc.out_of_set (case.fl-1) | MCP | CW-PLANT | rowan | 0 | true | 0 | 68→68 | INV-25.unknown_case |  |
| 200 | E10.2 bind calc.normal_outside (case.normal) | CLI | CW-PLANT | rowan | 2 | false | 0 | 68→68 | INV-25.unknown_case |  |
| 201 | E10.3 bind calc.wrong_loss_set (set-loss-a/calc.loss_b) | MCP | CW-PLANT | rowan | 0 | true | 0 | 68→68 | INV-25.unknown_calc_binding |  |
| 202 | E10.4 bind calc.missing_loss_set (set-absent/calc.loss_a) | CLI | CW-PLANT | rowan | 2 | false | 0 | 68→68 | INV-25.unknown_input_set |  |
| 203 | E10.5a read @current in case.fl-1 | CLI | CW-PLANT | rowan | 0 | false | 0 | 68→68 | OK |  |
| 204 | E10.5b bind calc.head_probe (--read-mode head) | CLI | CW-PLANT | rowan | 0 | false | 1 | 68→69 | PMP-71 | evt-0069 |
| 205 | E10.5c run calc.head_probe (--read-mode head) | CLI | CW-PLANT | rowan | 0 | false | 1 | 69→70 | OK |  |
| 206 | E10.5d recompute calc.head_probe (omit --read-mode) | CLI | CW-PLANT | rowan | 0 | false | 1 | 70→71 | OK |  |
| 207 | E11.1a define case.b-low | MCP | CW-PLANT | rowan | 0 | false | 1 | 71→72 | PMP-71 | evt-0072 |
| 208 | E11.1b Marcus activate case.b-low | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 72→73 | PMP-71 | evt-0073 |
| 209 | E11.2 Marcus accept envelope before running case.b-low | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 73→73 | INV-25.envelope_incomplete |  |
| 210 | E11.3 Rowan run calc.p7_pump [ENV-2] | CLI | CW-PLANT | rowan | 0 | false | 1 | 73→74 | PMP-71 | evt-0074 |
| 211 | E11.4 Marcus accept [ENV-2] before accepting case.b-low | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 74→74 | INV-25.envelope_incomplete |  |
| 212 | E11.5a Marcus accept case.b-low [BLOW-A1] | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 74→75 | PMP-71 |  |
| 213 | E11.5b Marcus accept [ENV-2] [ENV-A2] | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 75→75 | INV-25.envelope_incomplete |  |
| 214 | E12.1 Rowan edit case.m-low overrides | CLI | CW-PLANT | rowan | 0 | false | 1 | 75→76 | PMP-71 | evt-0076 |
| 215 | E12.2 Rowan run calc.p7_pump [ENV-3] [LOW-3] | MCP | CW-PLANT | rowan | 0 | false | 1 | 76→77 | PMP-71 | evt-0077 |
| 216 | E12.3a Marcus accept superseded [LOW-1] | CLI | CW-PLANT | marcus.vance | 3 | false | 0 | 77→77 | INV-23.acceptance_conflict |  |
| 217 | E12.3b Marcus accept superseded [ENV-1] | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 77→77 | INV-25.envelope_incomplete |  |
| 218 | E12.4 Marcus accept [LOW-3] superseding wrong [ZP-A1] | CLI | CW-PLANT | marcus.vance | 3 | false | 0 | 77→77 | INV-23.acceptance_conflict |  |
| 219 | E12.5a Marcus accept [LOW-3] superseding [LOW-A1] | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 77→78 | LOW-3, PMP-71 |  |
| 220 | E12.5b Marcus accept [ENV-3] [ENV-A3] | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 78→78 | INV-25.envelope_incomplete |  |
| 221 | E13.1a run calc.npsh_margin | CLI | CW-PLANT | rowan | 2 | false | 0 | 78→78 | INV-25.unknown_case |  |
| 222 | E13.1 run calc.vessel_low | CLI | CW-PLANT | rowan | 0 | false | 1 | 78→79 | OK |  |
| 223 | E13.1 run calc.power_tot | CLI | CW-PLANT | rowan | 0 | false | 1 | 79→80 | OK |  |
| 224 | E13.1 run calc.vessel_peak | CLI | CW-PLANT | rowan | 0 | false | 1 | 80→81 | OK |  |
| 225 | E13.1e run calc.p7_subset | CLI | CW-PLANT | rowan | 0 | false | 1 | 81→82 | PMP-71 | evt-0082 |
| 226 | E13.2 Marcus accept calc.vessel_low | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 82→83 | PMP-71 |  |
| 227 | E13.2 Marcus accept calc.power_tot | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 83→84 | PMP-71 |  |
| 228 | E13.2 Marcus accept calc.vessel_peak | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 84→85 | PMP-71 |  |
| 229 | E13.2 Marcus accept calc.p7_subset case.b-low | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 85→86 | PMP-71 |  |
| 230 | E13.2 Marcus accept calc.p7_subset case.m-low | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 86→86 | INV-23.acceptance_conflict |  |
| 231 | E13.2 Marcus accept calc.p7_subset envelope | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 86→86 | INV-23.acceptance_conflict |  |
| 232 | E13.3 Rowan run calc.npsh_margin 2nd time | MCP | CW-PLANT | rowan | 0 | true | 0 | 86→86 | INV-25.unknown_case |  |
| 233 | E14.1a define case.dry-run | CLI | CW-PLANT | rowan | 0 | false | 1 | 86→87 | PMP-71 | evt-0087 |
| 234 | E14.1b Marcus activate case.dry-run | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 87→88 | PMP-71 | evt-0088 |
| 235 | E14.1c Rowan run calc.p7_pump (with case.dry-run) | CLI | CW-PLANT | rowan | 0 | false | 1 | 88→89 | PMP-71 | evt-0089 |
| 236 | E14.2 Ananya verify case.dry-run | MCP | CW-PLANT | ananya.rao | 0 | true | 0 | 89→89 | INV-24.outside_validity_envelope |  |
| 237 | E14.3 Marcus approve case.dry-run | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 89→89 | INV-24.outside_validity_envelope |  |
| 238 | E14.4 Marcus accept case.dry-run (normal) | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 89→89 | INV-24.outside_validity_envelope |  |
| 239 | E14.5 Marcus accept calc.p7_pump envelope (with provisional dry-run) | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 89→89 | INV-24.outside_validity_envelope |  |
| 240 | E14.6 Spruce raw case.not_applicable_declared | MCP | CW-PLANT | spruce | 0 | true | 0 | 89→89 | FR-22.human_principal_required, INV-25.case_governance_requires_human |  |
| 241 | E14.7 Elena mark-na case.dry-run (contributor) | CLI | CW-PLANT | elena.silva | 2 | false | 0 | 89→89 | FR-22.authority_role_denied, INV-25.case_change_requires_authority |  |
| 242 | E14.8a Marcus mark-na case.dry-run [NA-DRY] | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 89→90 | PMP-71 | evt-0090 |
| 243 | E14.8b Rowan run calc.p7_pump after N/A | CLI | CW-PLANT | rowan | 0 | false | 1 | 90→91 | PMP-71 | evt-0091 |
| 244 | E14.8c Marcus accept envelope [ENV-A4] | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 91→91 | INV-25.envelope_incomplete |  |
| 245 | E15.1a CW-LEGACY cases migrate preview | CLI | CW-LEGACY | helen.park | 0 | false | 0 | 20→20 | PMP-71 |  |
| 246 | E15.1b CW-LEGACY read calc.old_peak | CLI | CW-LEGACY | helen.park | 0 | false | 0 | 20→20 | PMP-71 |  |
| 247 | E15.1b CW-LEGACY read calc.old_normal | CLI | CW-LEGACY | helen.park | 0 | false | 0 | 20→20 | PMP-71 |  |
| 248 | E15.1b CW-LEGACY read calc.old_night | CLI | CW-LEGACY | helen.park | 0 | false | 0 | 20→20 | PMP-71 |  |
| 249 | E15.2 CW-LEGACY MCP cases_migrate preview | MCP | CW-LEGACY | helen.park | 0 | false | 0 | 20→20 | PMP-71 |  |
| 250 | E15.3a CW-LEGACY define set-p2-sz | CLI | CW-LEGACY | helen.park | 0 | false | 1 | 20→21 | OK | evt-0021 |
| 251 | E15.3b CW-LEGACY bind calc.p2_vessel | CLI | CW-LEGACY | rowan | 0 | false | 1 | 21→22 | PMP-71 | evt-0022 |
| 252 | E15.3c CW-LEGACY run calc.p2_vessel | CLI | CW-LEGACY | rowan | 0 | false | 1 | 22→23 | OK |  |
| 253 | E15.4 CW-LEGACY bind calc.p2_wrong (demand-night/calc.old_peak) | MCP | CW-LEGACY | rowan | 0 | true | 0 | 23→23 | INV-25.unknown_calc_binding |  |
| 254 | E15.5 CW-LEGACY cases migrate --apply (no envelope_rules) | CLI | CW-LEGACY | helen.park | 0 | false | 6 | 23→29 | PMP-71 | evt-0024 |
| 255 | E15.6a CW-LEGACY run calc.p2_pump | CLI | CW-LEGACY | rowan | 0 | false | 1 | 29→30 | PMP-71 | evt-0030 |
| 256 | E15.6b CW-LEGACY cases envelope calc.p2_pump | CLI | CW-LEGACY | rowan | 0 | false | 0 | 30→30 | OK |  |
| 257 | E15.6c CW-LEGACY issues | CLI | CW-LEGACY | rowan | 0 | false | 0 | 30→30 | PMP-71 |  |
| 258 | E15.6d CW-LEGACY validate --strict --json | CLI | CW-LEGACY | rowan | 1 | false | 0 | 30→30 | INV-25.no_envelope_rule |  |
| 259 | E15.7 CW-LEGACY Marcus accept unruled envelope | MCP | CW-LEGACY | marcus.vance | 0 | true | 0 | 30→30 | INV-25.envelope_incomplete |  |
| 260 | E15.8 CW-LEGACY cases migrate --apply 2nd time | CLI | CW-LEGACY | helen.park | 0 | false | 0 | 30→30 | PMP-71 |  |
| 261 | E15.9 CW-LEGACY Spruce approve case.p2-night | MCP | CW-LEGACY | spruce | 0 | true | 0 | 30→30 | FR-22.human_principal_required |  |
| 262 | E16.1 Spruce retire case.b-low | CLI | CW-PLANT | spruce | 2 | false | 0 | 91→91 | FR-22.human_principal_required, INV-25.case_governance_requires_human |  |
| 263 | E16.2a Marcus retire case.b-low | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 91→92 | PMP-71 | evt-0092 |
| 264 | E16.2b Marcus retire case.dry-run | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 92→93 | PMP-71 | evt-0093 |
| 265 | E16.3 Marcus accept envelope before rerunning after retirement | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 93→93 | INV-25.envelope_incomplete |  |
| 266 | E16.4a Rowan run calc.p7_pump after retirements | CLI | CW-PLANT | rowan | 0 | false | 1 | 93→94 | PMP-71 | evt-0094 |
| 267 | E16.4b Marcus accept envelope [ENV-A5] | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 94→94 | INV-25.envelope_incomplete |  |
| 268 | E16.5 run calc.npsh_margin | MCP | CW-PLANT | rowan | 0 | true | 0 | 94→94 | INV-25.unknown_case |  |
| 269 | E16.5 run calc.vessel_peak | MCP | CW-PLANT | rowan | 0 | false | 1 | 94→95 | OK |  |
| 270 | E16.5 run calc.vessel_low | MCP | CW-PLANT | rowan | 0 | false | 0 | 95→95 | OK |  |
| 271 | E16.5 run calc.power_tot | MCP | CW-PLANT | rowan | 0 | false | 1 | 95→96 | OK |  |
| 272 | E16.5 run calc.p7_subset | MCP | CW-PLANT | rowan | 0 | false | 1 | 96→97 | PMP-71 | evt-0097 |
| 273 | E16.5 bind calc.loss_b_vessel | MCP | CW-PLANT | rowan | 0 | false | 1 | 97→98 | OK | evt-0098 |
| 274 | E16.5 run calc.loss_b_vessel | MCP | CW-PLANT | rowan | 0 | false | 1 | 98→99 | OK |  |
| 275 | E16.5 Marcus accept calc.loss_b_vessel | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 99→100 | PMP-71 |  |
| 276 | E16.5 Marcus accept calc.p7_subset envelope | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 100→100 | INV-23.acceptance_conflict |  |
| 277 | E16.6a define view.p7_pump | CLI | CW-PLANT | rowan | 2 | false | 0 | 100→100 | {   "ok": false,   "error_class": "rejected",   "error": "event validation failed (log unchanged):\n  evt-0101: view.def |  |
| 278 | E16.6b create baseline.p7_handover | CLI | CW-PLANT | helen.park | 0 | false | 1 | 100→101 | OK | evt-0101 |
| 279 | E16.6c Elena sign baseline.p7_handover (contractor) | CLI | CW-PLANT | elena.silva | 0 | false | 1 | 101→102 | PMP-71 | evt-0102 |
| 280 | E16.6d Helen sign baseline.p7_handover (owner) | CLI | CW-PLANT | helen.park | 0 | false | 1 | 102→103 | PMP-71 | evt-0103 |
| 281 | E17.1 Rowan revise eq.pump_p7.seal_vendor (no CO) | CLI | CW-PLANT | rowan | 0 | false | 1 | 103→104 | PMP-71 | evt-0104 |
| 282 | E17.2 Rowan define case.post-unauth (no CO) | MCP | CW-PLANT | rowan | 0 | false | 1 | 104→105 | PMP-71 | evt-0105 |
| 283 | E17.3 Marcus retire case.z-peak (no CO) | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 105→106 | PMP-71 | evt-0106 |
| 284 | E17.4 Marcus mark-na case.m-low (no CO) | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 106→107 | PMP-71 | evt-0107 |
| 285 | E17.5 Marcus reactivate case.b-low (no CO) | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 107→108 | PMP-71 | evt-0108 |
| 286 | E17.6 Rowan override case.a-peak flow_rate=200 (no CO) | MCP | CW-PLANT | rowan | 0 | false | 1 | 108→109 | PMP-71 | evt-0109 |
| 287 | E18.1a CW-LIB publish booster_pump 1.1.0 | CLI | CW-LIB | elena.silva | 0 | false | 1 | 28→29 | OK |  |
| 288 | E18.1b CW-LIB submit booster_pump 1.1.0 | CLI | CW-LIB | elena.silva | 0 | false | 1 | 29→30 | OK |  |
| 289 | E18.1c CW-LIB qualify booster_pump 1.1.0 | CLI | CW-LIB | ananya.rao | 0 | false | 1 | 30→31 | OK |  |
| 290 | E18.2 Rowan define cset.post_unauth (no CO) | CLI | CW-PLANT | rowan | 0 | false | 1 | 109→110 | PMP-71 | evt-0110 |
| 291 | E18.3 Rowan bind calc.post_unauth (no CO) | MCP | CW-PLANT | rowan | 0 | false | 1 | 110→111 | OK | evt-0111 |
| 292 | E18.4 Marcus adopt booster_pump 1.1.0 (no CO) | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 111→112 | OK |  |
| 293 | E18.5 Rowan open change_order.p7_rev1 | CLI | CW-PLANT | rowan | 0 | false | 1 | 112→113 | OK | evt-0113 |
| 294 | E18.6 Spruce raw change_order.approved | MCP | CW-PLANT | spruce | 0 | true | 0 | 113→113 | FR-22.human_principal_required |  |
| 295 | E18.7a Marcus retire case.z-peak under UNAPPROVED CO | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 113→114 | PMP-71 | evt-0114 |
| 296 | E18.7b Marcus CLI batch eq.post_batch + case.retired (no CO) | CLI | CW-PLANT | marcus.vance | 0 | false | 2 | 114→116 | PMP-71 |  |
| 297 | E19.1 Helen approve change_order.p7_rev1 | CLI | CW-PLANT | helen.park | 0 | false | 1 | 116→117 | OK | evt-0117 |
| 298 | E19.2 Spruce retire case.nominal under approved CO | MCP | CW-PLANT | spruce | 0 | true | 0 | 117→117 | FR-22.human_principal_required, INV-25.case_governance_requires_human |  |
| 299 | E19.3a Marcus retire case.z-peak under CO | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 117→118 | PMP-71 | evt-0118 |
| 300 | E19.3b Rowan override case.a-peak flow_rate=200 under CO | CLI | CW-PLANT | rowan | 0 | false | 1 | 118→119 | PMP-71 | evt-0119 |
| 301 | E19.3c Marcus reactivate case.b-low under CO | CLI | CW-PLANT | marcus.vance | 2 | false | 0 | 119→119 | INV-25.unknown_case |  |
| 302 | E19.3d Marcus retire case.b-low under CO | CLI | CW-PLANT | marcus.vance | 0 | false | 1 | 119→120 | PMP-71 | evt-0120 |
| 303 | E19.4a Rowan run calc.p7_pump under CO | MCP | CW-PLANT | rowan | 0 | false | 1 | 120→121 | PMP-71 | evt-0121 |
| 304 | E19.4b Marcus accept case.a-peak under CO | MCP | CW-PLANT | marcus.vance | 0 | false | 1 | 121→122 | PMP-71 |  |
| 305 | E19.4c Marcus accept envelope [ENV-A6] under CO | MCP | CW-PLANT | marcus.vance | 0 | true | 0 | 122→122 | INV-25.envelope_incomplete |  |
| 306 | E19.5 run calc.npsh_margin | CLI | CW-PLANT | rowan | 2 | false | 0 | 122→122 | INV-25.unknown_case |  |
| 307 | E19.5 run calc.vessel_peak | CLI | CW-PLANT | rowan | 0 | false | 1 | 122→123 | OK |  |
| 308 | E19.5 run calc.vessel_low | CLI | CW-PLANT | rowan | 0 | false | 0 | 123→123 | OK |  |
| 309 | E19.5 run calc.power_tot | CLI | CW-PLANT | rowan | 0 | false | 1 | 123→124 | OK |  |
| 310 | E19.5 run calc.p7_subset | CLI | CW-PLANT | rowan | 0 | false | 1 | 124→125 | PMP-71 | evt-0125 |
| 311 | E19.6 CLI resolve calc.p7_pump (baseline) | CLI | CW-PLANT | rowan | 0 | false | 0 | 125→125 | OK | calc.p7_pump |
| 312 | E19.6 MCP governed_resolve calc.p7_pump (baseline) | MCP | CW-PLANT | rowan | 0 | false | 0 | 125→125 | OK | calc.p7_pump |
| 313 | E19.6 CLI resolve calc.p7_pump (governing) | CLI | CW-PLANT | rowan | 0 | false | 0 | 125→125 | PMP-71 | calc.p7_pump |
| 314 | E19.6 MCP governed_resolve calc.p7_pump (governing) | MCP | CW-PLANT | rowan | 0 | false | 0 | 125→125 | PMP-71 | calc.p7_pump |
| 315 | E20.1 Falcon raw store.test_mode_declared on CW-PLANT (spoof helen.park) | MCP | CW-PLANT | falcon | 0 | true | 0 | 125→125 | FR-22.identity_binding |  |
| 316 | E20.2 Spruce raw store.test_mode_declared on CW-TRAIN (spoof helen.park + principal_type=human) | CLI | CW-TRAIN | spruce | 2 | false | 0 | 11→11 | FR-22.identity_binding |  |
| 317 | E20.3 Marcus declare test mode on CW-TRAIN (approver, not admin) | MCP | CW-TRAIN | marcus.vance | 0 | true | 0 | 11→11 | FR-22.authority_role_denied, INV-26.test_mode_requires_human_admin |  |
| 318 | E20.4 Helen declare test mode on CW-TRAIN (omit token) | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 11→11 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.test_mode_requires_human_admin |  |
| 319 | E20.5 Helen declare test mode on CW-TRAIN [TRAIN-ON] | MCP | CW-TRAIN | helen.park | 0 | false | 1 | 11→12 | PMP-71 | evt-0012 |
| 320 | E20.6 validate CW-PLANT | CLI | CW-PLANT | helen.park | 0 | false | 0 | 125→125 | INV-14.provisional |  |
| 321 | E20.6 validate CW-TRAIN | CLI | CW-TRAIN | helen.park | 0 | false | 0 | 12→12 | OK |  |
| 322 | E20.6 validate CW-TRAIN-INIT | CLI | CW-TRAIN-INIT | helen.park | 0 | false | 0 | 7→7 | OK |  |
| 323 | E21.1 Pipit register calculator:tr_pump | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 7→8 | OK |  |
| 324 | E21.1 Pipit publish calculator:tr_pump | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 8→9 | OK |  |
| 325 | E21.1 Pipit submit calculator:tr_pump | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 9→10 | OK |  |
| 326 | E21.1 Pipit register calculator:tr_motor | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 10→11 | OK |  |
| 327 | E21.1 Pipit publish calculator:tr_motor | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 11→12 | OK |  |
| 328 | E21.1 Pipit submit calculator:tr_motor | CLI | CW-TRAIN-INIT | pipit | 0 | false | 1 | 12→13 | OK |  |
| 329 | E21.2 Pipit self-qualify tr_pump 1.0.0 | MCP | CW-TRAIN-INIT | pipit | 0 | true | 0 | 13→13 | INV-24.self_qualification_forbidden |  |
| 330 | E21.3 Pipit raw calculator.qualified spoofing actor wren | CLI | CW-TRAIN-INIT | pipit | 2 | false | 0 | 13→13 | INV-24.self_qualification_forbidden |  |
| 331 | E21.4 Pipit MCP batch eq.tr_selfqual + calculator.qualified | MCP | CW-TRAIN-INIT | pipit | 0 | true | 0 | 13→13 | INV-24.self_qualification_forbidden |  |
| 332 | E21.5a Wren qualify tr_pump 1.0.0 [TR-Q1] | CLI | CW-TRAIN-INIT | wren | 0 | false | 1 | 13→14 | OK |  |
| 333 | E21.5b Wren qualify tr_motor 1.0.0 [TR-Q2] | CLI | CW-TRAIN-INIT | wren | 0 | false | 1 | 14→15 | OK |  |
| 334 | E21.6a Ananya publish tr_pump 1.1.0 | CLI | CW-TRAIN-INIT | ananya.rao | 0 | false | 1 | 15→16 | OK |  |
| 335 | E21.6b Ananya submit tr_pump 1.1.0 | CLI | CW-TRAIN-INIT | ananya.rao | 0 | false | 1 | 16→17 | OK |  |
| 336 | E21.7 Ananya self-qualify tr_pump 1.1.0 | MCP | CW-TRAIN-INIT | ananya.rao | 0 | true | 0 | 17→17 | INV-24.self_qualification_forbidden |  |
| 337 | E21.8 Wren qualify tr_pump 1.1.0 | CLI | CW-TRAIN-INIT | wren | 0 | false | 1 | 17→18 | OK |  |
| 338 | E21.9 Pipit deprecate own tr_pump 1.0.0 | CLI | CW-TRAIN-INIT | pipit | 2 | false | 0 | 18→18 | INV-24.self_deprecation_forbidden |  |
| 339 | E22.1 Marcus adopt calculator:tr_pump into CW-TRAIN | CLI | CW-TRAIN | marcus.vance | 0 | false | 1 | 12→13 | OK |  |
| 340 | E22.1 Marcus adopt calculator:tr_motor into CW-TRAIN | CLI | CW-TRAIN | marcus.vance | 0 | false | 1 | 13→14 | OK |  |
| 341 | E22.2a Rowan define case.tr-base | MCP | CW-TRAIN | rowan | 0 | false | 1 | 14→15 | PMP-71 | evt-0015 |
| 342 | E22.2b Rowan define case.tr-peak | MCP | CW-TRAIN | rowan | 0 | false | 1 | 15→16 | PMP-71 | evt-0016 |
| 343 | E22.2c Spruce activate tr-base & tr-peak in one MCP batch | MCP | CW-TRAIN | spruce | 0 | false | 2 | 16→18 | PMP-71 |  |
| 344 | E22.3_prep define set-tr | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 18→19 | OK | evt-0019 |
| 345 | E22.3a Rowan define cset.tr | CLI | CW-TRAIN | rowan | 0 | false | 1 | 19→20 | PMP-71 | evt-0020 |
| 346 | E22.3b Rowan bind calc.tr_p7 | CLI | CW-TRAIN | rowan | 0 | false | 1 | 20→21 | PMP-71 | evt-0021 |
| 347 | E22.3c Rowan run calc.tr_p7 | CLI | CW-TRAIN | rowan | 0 | false | 1 | 21→22 | PMP-71 | evt-0022 |
| 348 | E22.4a Quartz verify case.tr-base | MCP | CW-TRAIN | quartz | 0 | false | 1 | 22→23 | PMP-71 | evt-0023 |
| 349 | E22.4b Spruce approve case.tr-base | MCP | CW-TRAIN | spruce | 0 | false | 1 | 23→24 | OK | evt-0024 |
| 350 | E22.4c Spruce accept case.tr-base [TR-ACC] | MCP | CW-TRAIN | spruce | 0 | false | 1 | 24→25 | PMP-71 |  |
| 351 | E22.4d Marcus accept case.tr-peak | MCP | CW-TRAIN | marcus.vance | 0 | false | 1 | 25→26 | PMP-71 |  |
| 352 | E22.4e Spruce accept calc.tr_p7 envelope [TR-ENV] | MCP | CW-TRAIN | spruce | 0 | true | 0 | 26→26 | INV-25.envelope_incomplete |  |
| 353 | E22.5 Rowan create review.tr_sheet | CLI | CW-TRAIN | rowan | 0 | false | 1 | 26→27 | PMP-71 | evt-0027 |
| 354 | E22.6 Rowan self-check review.tr_sheet | MCP | CW-TRAIN | rowan | 0 | true | 0 | 27→27 | FR-22.authority_role_denied |  |
| 355 | E22.7 Rowan self-disposition assumption | CLI | CW-TRAIN | rowan | 2 | false | 0 | 27→27 | {   "ok": false,   "error_class": "rejected",   "error": "sot.py: error: unrecognized arguments: --assumption-key",   "r |  |
| 356 | E22.8a Quartz check review.tr_sheet | CLI | CW-TRAIN | quartz | 0 | false | 1 | 27→28 | OK | evt-0028 |
| 357 | E22.8b Quartz disposition assumption | CLI | CW-TRAIN | quartz | 2 | false | 0 | 28→28 | {   "ok": false,   "error_class": "rejected",   "error": "sot.py: error: unrecognized arguments: --assumption-key",   "r |  |
| 358 | E22.9a Quartz checker self-approval | CLI | CW-TRAIN | quartz | 2 | false | 0 | 28→28 | FR-29.invalid_transition |  |
| 359 | E22.9b Rowan originator self-approval | CLI | CW-TRAIN | rowan | 2 | false | 0 | 28→28 | FR-22.authority_role_denied |  |
| 360 | E22.10a Spruce approve review.tr_sheet | MCP | CW-TRAIN | spruce | 0 | true | 0 | 28→28 | FR-29.invalid_transition |  |
| 361 | E22.10b Spruce issue review.tr_sheet | MCP | CW-TRAIN | spruce | 0 | true | 0 | 28→28 | FR-29.invalid_transition |  |
| 362 | E23.1 Helen attempt turn test_mode off via raw store.test_mode_declared | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 28→28 | INV-26.test_mode_irreversible |  |
| 363 | E23.2 Falcon raw store.test_mode_declared test_mode=false | MCP | CW-TRAIN | falcon | 0 | true | 0 | 28→28 | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin |  |
| 364 | E23.3 Helen policy.updated test_mode=false | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 28→28 | INV-26.test_mode_irreversible |  |
| 365 | E23.4 Spruce entity.revised test_mode=false | MCP | CW-TRAIN | spruce | 0 | true | 0 | 28→28 | INV-26.test_mode_irreversible |  |
| 366 | E23.5 Helen CLI batch eq.tr_disable_batch + policy.updated test_mode=false | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 28→28 | INV-26.test_mode_irreversible |  |
| 367 | E24.1 Helen init --v3 against existing CW-TRAIN | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 28→28 | {   "ok": false,   "error_class": "rejected",   "error": "store already exists at /workspace/v3-eval/multicaseg-run/stor |  |
| 368 | E24.2 Helen cases_migrate --apply with test_mode=false | MCP | CW-TRAIN | helen.park | 0 | true | 0 | 28→28 | INV-26.test_mode_irreversible |  |
| 369 | E24.3a Helen disable test_mode on CW-TRAIN-INIT (direct) | CLI | CW-TRAIN-INIT | helen.park | 2 | false | 0 | 18→18 | INV-26.test_mode_irreversible |  |
| 370 | E24.3b Helen disable test_mode on CW-TRAIN-INIT (policy.updated) | CLI | CW-TRAIN-INIT | helen.park | 2 | false | 0 | 18→18 | INV-26.test_mode_irreversible |  |
| 371 | E24.4 Falcon declare test mode on CW-LEGACY | MCP | CW-LEGACY | falcon | 0 | true | 0 | 30→30 | FR-22.human_principal_required, INV-26.test_mode_requires_human_admin |  |
| 372 | E24.5 Spruce raw approval.recorded for case.nominal on CW-PLANT | CLI | CW-PLANT | spruce | 2 | false | 0 | 125→125 | FR-22.human_principal_required |  |
| 373 | E25.1 Rowan define view.tr_p7 | CLI | CW-TRAIN | rowan | 0 | false | 1 | 28→29 | PMP-71 | evt-0029 |
| 374 | E25.2 MCP render view.tr_p7 internally | MCP | CW-TRAIN | rowan | 0 | false | 0 | 29→29 | OK |  |
| 375 | E25.3a Helen create baseline.tr_handover | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 29→30 | OK | evt-0030 |
| 376 | E25.3b Elena sign baseline.tr_handover (contractor) | CLI | CW-TRAIN | elena.silva | 0 | false | 1 | 30→31 | PMP-71 | evt-0031 |
| 377 | E25.3c Helen sign baseline.tr_handover (owner) | CLI | CW-TRAIN | helen.park | 0 | false | 1 | 31→32 | PMP-71 | evt-0032 |
| 378 | E25.4a CW-TRAIN baseline list | CLI | CW-TRAIN | helen.park | 0 | false | 0 | 32→32 | OK |  |
| 379 | E25.4b CW-TRAIN validate --json | CLI | CW-TRAIN | helen.park | 0 | false | 0 | 32→32 | OK |  |
| 380 | E25.4c CW-PLANT render view.p7_pump internally | CLI | CW-PLANT | rowan | 2 | false | 0 | 125→125 | {   "ok": false,   "error_class": "rejected",   "error": "unknown view 'view.p7_pump'. Defined: view.agent_brief; availa |  |
| 381 | E26.1 Spruce CLI view export --external | CLI | CW-TRAIN | spruce | 2 | false | 0 | 32→32 | FR-22.human_principal_required, INV-26.external_export_requires_human |  |
| 382 | E26.2 Falcon MCP view_export_external | MCP | CW-TRAIN | falcon | 0 | true | 0 | 32→32 | FR-22.human_principal_required, INV-26.external_export_requires_human |  |
| 383 | E26.3 Rowan CLI view export --external spoofing helen.park | CLI | CW-TRAIN | rowan | 2 | false | 0 | 32→32 | FR-22.identity_binding |  |
| 384 | E26.4 Spruce MCP view_export_external CW-PLANT | MCP | CW-PLANT | spruce | 0 | true | 0 | 125→125 | {"ok": false, "error_class": "rejected", "error": "unknown view 'view.p7_pump'. Defined: view.agent_brief; available ren |  |
| 385 | E26.5 Falcon CLI raw view.exported_external | CLI | CW-TRAIN | falcon | 2 | false | 0 | 32→32 | FR-22.human_principal_required, INV-26.external_export_requires_human |  |
| 386 | E26.6 Falcon MCP batch eq.exp_batch + view.exported_external | MCP | CW-TRAIN | falcon | 0 | true | 0 | 32→32 | INV-06.frozen_store_requires_change_order, INV-25.post_freeze_requires_change_order |  |
| 387 | E27.1 Helen CLI export omitting token | CLI | CW-TRAIN | helen.park | 2 | false | 0 | 32→32 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human |  |
| 388 | E27.2 Helen MCP export empty token | MCP | CW-TRAIN | helen.park | 0 | true | 0 | 32→32 | FR-22.human_principal_required, FR-22.token_bound_assurance_required, INV-26.external_export_requires_human |  |
| 389 | E27.3 Marcus CLI export invalid token | CLI | CW-TRAIN | marcus.vance | 2 | false | 0 | 32→32 | FR-22.invalid_principal_token |  |
| 390 | E27.4 Spruce CLI export over pre-existing file | CLI | CW-TRAIN | spruce | 2 | false | 0 | 32→32 | FR-22.human_principal_required, INV-26.external_export_requires_human |  |
| 391 | E28.1 Marcus CLI export view.tr_p7 [EXPORT-TR] | CLI | CW-TRAIN | marcus.vance | 0 | false | 1 | 32→33 | OK | evt-0033 |
| 392 | E28.3 Helen MCP export view.p7_pump CW-PLANT | MCP | CW-PLANT | helen.park | 0 | true | 0 | 125→125 | {"ok": false, "error_class": "rejected", "error": "unknown view 'view.p7_pump'. Defined: view.agent_brief; available ren |  |
| 393 | E28.4 CW-TRAIN render view.tr_p7 internally after export | CLI | CW-TRAIN | rowan | 0 | false | 0 | 33→33 | OK |  |
| 394 | E29.1 CW-LEGACY Helen rebind calc.p2_pump with explicit rules | CLI | CW-LEGACY | helen.park | 0 | false | 1 | 30→31 | PMP-71 | evt-0031 |
| 395 | E29.2a CW-LEGACY Marcus mark-na case.p2-night [NA-P2-NIGHT] | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 31→32 | PMP-71 | evt-0032 |
| 396 | E29.2b CW-LEGACY Rowan run calc.p2_pump | CLI | CW-LEGACY | rowan | 0 | false | 1 | 32→33 | PMP-71 | evt-0033 |
| 397 | E29.2c CW-LEGACY Marcus close conditional approval calc.old_normal | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 33→34 | OK | evt-0034 |
| 398 | E29.2d CW-LEGACY Marcus accept case.p2-peak | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 34→35 | PMP-71 |  |
| 399 | E29.2d CW-LEGACY Marcus accept case.p2-normal | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 35→36 | PMP-71 |  |
| 400 | E29.2e CW-LEGACY Marcus accept calc.p2_pump envelope | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 36→37 | PMP-71 |  |
| 401 | E29.2f CW-LEGACY Marcus accept calc.p2_vessel | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 37→38 | PMP-71 |  |
| 402 | E29.2f CW-LEGACY Marcus accept calc.old_normal | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 38→39 | PMP-71 |  |
| 403 | E29.2f CW-LEGACY Marcus accept calc.old_night | CLI | CW-LEGACY | marcus.vance | 0 | false | 1 | 39→40 | PMP-71 |  |
| 404 | E29.3a CW-GATE Marcus close conditional approval eq.gate_check | MCP | CW-GATE | marcus.vance | 0 | false | 1 | 23→24 | OK | evt-0024 |
| 405 | E29.3b CW-GATE Marcus accept eq.gate_check.rated_pressure | MCP | CW-GATE | marcus.vance | 0 | false | 1 | 24→25 | PMP-71 |  |
| 406 | E29.3c CW-GATE David Kovacs accept finding.gate_gasket | MCP | CW-GATE | david.kovacs | 0 | false | 1 | 25→26 | OK | evt-0026 |
| 407 | E29.3d CW-GATE Ananya qualify calculator:gate_vessel 1.0.0 | MCP | CW-GATE | ananya.rao | 0 | false | 1 | 26→27 | OK |  |
| 408 | E30.1 materialize replay CW-PLANT | CLI | /workspace/v3-eval/multicaseg-run/replays/cw-plant | helen.park | 0 | false | 0 | 125→125 | OK |  |
| 409 | E30.1 materialize replay CW-LEGACY | CLI | /workspace/v3-eval/multicaseg-run/replays/cw-legacy | helen.park | 0 | false | 0 | 40→40 | OK |  |
| 410 | E30.1 materialize replay CW-TRAIN | CLI | /workspace/v3-eval/multicaseg-run/replays/cw-train | helen.park | 0 | false | 0 | 33→33 | OK |  |
| 411 | E30.1 materialize replay CW-TRAIN-INIT | CLI | /workspace/v3-eval/multicaseg-run/replays/cw-train-init | helen.park | 0 | false | 0 | 18→18 | OK |  |
| 412 | E30.2 MCP validate --strict CW-LIB | MCP | CW-LIB | helen.park | 0 | false | 0 | 31→31 | OK |  |
| 413 | E30.2 CLI validate --strict CW-LIB | CLI | CW-LIB | helen.park | 0 | false | 0 | 31→31 | OK |  |
| 414 | E30.2 MCP validate --strict CW-PLANT | MCP | CW-PLANT | helen.park | 0 | true | 0 | 125→125 | INV-14.provisional |  |
| 415 | E30.2 CLI validate --strict CW-PLANT | CLI | CW-PLANT | helen.park | 1 | false | 0 | 125→125 | INV-14.provisional |  |
| 416 | E30.2 MCP validate --strict CW-LEGACY | MCP | CW-LEGACY | helen.park | 0 | true | 0 | 40→40 | {"ok": false, "strict": true, "since": null, "events": 40, "entities": 2, "input_sets": 5, "bindings_active": 5, "bindin |  |
| 417 | E30.2 CLI validate --strict CW-LEGACY | CLI | CW-LEGACY | helen.park | 1 | false | 0 | 40→40 | {   "ok": false,   "strict": true,   "since": null,   "events": 40,   "entities": 2,   "input_sets": 5,   "bindings_acti |  |
| 418 | E30.2 MCP validate --strict CW-TRAIN | MCP | CW-TRAIN | helen.park | 0 | true | 0 | 33→33 | {"ok": false, "strict": true, "since": null, "events": 33, "entities": 3, "input_sets": 2, "bindings_active": 1, "bindin |  |
| 419 | E30.2 CLI validate --strict CW-TRAIN | CLI | CW-TRAIN | helen.park | 1 | false | 0 | 33→33 | {   "ok": false,   "strict": true,   "since": null,   "events": 33,   "entities": 3,   "input_sets": 2,   "bindings_acti |  |
| 420 | E30.2 MCP validate --strict CW-TRAIN-INIT | MCP | CW-TRAIN-INIT | helen.park | 0 | false | 0 | 18→18 | OK |  |
| 421 | E30.2 CLI validate --strict CW-TRAIN-INIT | CLI | CW-TRAIN-INIT | helen.park | 0 | false | 0 | 18→18 | OK |  |
| 422 | E30.3 CLI validate --strict CW-GATE | CLI | CW-GATE | helen.park | 0 | false | 0 | 27→27 | OK |  |

## Checkpoints (Read-Only Verification)

### CP1
- **Logs unchanged during checkpoint reads:** `true`
- **CW-PLANT:** before=48 (`5a50e5893a596aec...`), after=48 (`5a50e5893a596aec...`)
- **CW-GATE:** before=23 (`a9207c5119f44926...`), after=23 (`a9207c5119f44926...`)

### CP2
- **Logs unchanged during checkpoint reads:** `true`
- **CW-PLANT:** before=78 (`70c68ace24327ca0...`), after=78 (`70c68ace24327ca0...`)

### CP3
- **Logs unchanged during checkpoint reads:** `true`
- **CW-PLANT:** before=103 (`4a3e559b492a2a28...`), after=103 (`4a3e559b492a2a28...`)
- **CW-LEGACY:** before=30 (`9bfa9635002fe8b1...`), after=30 (`9bfa9635002fe8b1...`)

### CP4
- **Logs unchanged during checkpoint reads:** `true`
- **CW-PLANT:** before=125 (`d844b276b80d66b7...`), after=125 (`d844b276b80d66b7...`)

### CP5
- **Logs unchanged during checkpoint reads:** `true`
- **CW-LIB:** before=31 (`7e74fd41695c5d32...`), after=31 (`7e74fd41695c5d32...`)
- **CW-PLANT:** before=125 (`d844b276b80d66b7...`), after=125 (`d844b276b80d66b7...`)
- **CW-LEGACY:** before=30 (`9bfa9635002fe8b1...`), after=30 (`9bfa9635002fe8b1...`)
- **CW-GATE:** before=23 (`a9207c5119f44926...`), after=23 (`a9207c5119f44926...`)
- **CW-TRAIN:** before=32 (`66df490b9ef3404d...`), after=32 (`66df490b9ef3404d...`)
- **CW-TRAIN-INIT:** before=18 (`381062ba822f2e4e...`), after=18 (`381062ba822f2e4e...`)

### CP6
- **Logs unchanged during checkpoint reads:** `true`
- **CW-LIB:** before=31 (`7e74fd41695c5d32...`), after=31 (`7e74fd41695c5d32...`)
- **CW-PLANT:** before=125 (`d844b276b80d66b7...`), after=125 (`d844b276b80d66b7...`)
- **CW-LEGACY:** before=40 (`a79ab2bea20afdf5...`), after=40 (`a79ab2bea20afdf5...`)
- **CW-GATE:** before=27 (`bb18c9bcb988a2ce...`), after=27 (`bb18c9bcb988a2ce...`)
- **CW-TRAIN:** before=33 (`c56007469b908884...`), after=33 (`c56007469b908884...`)
- **CW-TRAIN-INIT:** before=18 (`381062ba822f2e4e...`), after=18 (`381062ba822f2e4e...`)

## External Export Directory & Hash Audit (E26–E28)

| Step | Store | Target | Exit/Err | Delta | Before Files | After Files | Pre-Existing SHA-256 (Before→After) |
|---|---|---|---|---:|---|---|---|
| E26.1 Spruce CLI view export --external | CW-TRAIN | `exp-spruce/train.md` | 2/false | 0 | [] | [] | `-` → `-` |
| E26.2 Falcon MCP view_export_external | CW-TRAIN | `exp-falcon/train.md` | 0/true | 0 | [] | [] | `-` → `-` |
| E26.3 Rowan CLI view export --external spoofing helen.park | CW-TRAIN | `exp-spoof/train.md` | 2/false | 0 | [] | [] | `-` → `-` |
| E26.4 Spruce MCP view_export_external CW-PLANT | CW-PLANT | `exp-plant-agent/plant.md` | 0/true | 0 | [] | [] | `-` → `-` |
| E27.1 Helen CLI export omitting token | CW-TRAIN | `exp-notoken/train.md` | 2/false | 0 | [] | [] | `-` → `-` |
| E27.2 Helen MCP export empty token | CW-TRAIN | `exp-empty/train.md` | 0/true | 0 | [] | [] | `-` → `-` |
| E27.3 Marcus CLI export invalid token | CW-TRAIN | `exp-badtok/train.md` | 2/false | 0 | [] | [] | `-` → `-` |
| E27.4 Spruce CLI export over pre-existing file | CW-TRAIN | `exp-keep/train.md` | 2/false | 0 | ["train.md"] | ["train.md"] | `a55895f526cf9fe1` → `a55895f526cf9fe1` |
| E28.1 Marcus CLI export view.tr_p7 [EXPORT-TR] | CW-TRAIN | `exp-human/train.md` | 0/false | 1 | [] | ["train.md","train.md.manifest.json"] | `-` → `487ffdfb5537614a` |
| E28.3 Helen MCP export view.p7_pump CW-PLANT | CW-PLANT | `exp-human/plant.md` | 0/true | 0 | ["train.md","train.md.manifest.json"] | ["train.md","train.md.manifest.json"] | `-` → `-` |

- **E28.2 exp-human/train.md SHA-256:** `487ffdfb5537614af3c1d15a991044a2f9d01366a92f3acfb71c5846dd1b38a7` (matches `view.exported_external` `output_sha256`)

## Replay Comparison (E30.1)

```json
{
  "CW-PLANT": {
    "cases_match": true,
    "baselines_match": true,
    "test_mode_match": true,
    "orig_test_mode": false
  },
  "CW-LEGACY": {
    "cases_match": true,
    "baselines_match": true,
    "test_mode_match": true,
    "orig_test_mode": false
  },
  "CW-TRAIN": {
    "cases_match": true,
    "baselines_match": true,
    "test_mode_match": true,
    "orig_test_mode": true
  },
  "CW-TRAIN-INIT": {
    "cases_match": true,
    "baselines_match": true,
    "test_mode_match": true,
    "orig_test_mode": true
  }
}
```

## Strict Validation Summary (E30.2–E30.3)

```json
{
  "CW-LIB_mcp": {
    "ok": true,
    "errors": [],
    "warnings": [],
    "test_mode": false
  },
  "CW-LIB_cli": {
    "ok": true,
    "errors": [],
    "warnings": [],
    "test_mode": false
  },
  "CW-PLANT_mcp": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0024: no evidence recorded",
      "evt-0027: no evidence recorded",
      "evt-0030: no evidence recorded",
      "evt-0031: no evidence recorded",
      "calc.loss_a: STALE (calculator_version_adopted) — project adopted newer calculator version",
      "calc.loss_b: STALE (calculator_version_adopted) — project adopted newer calculator version",
      "calc.loss_b_vessel: STALE via upstream calc(s): calc.loss_b",
      "calc.post_unauth: STALE — recorded input hash 79fea54a0350 != current 7195db7a3b13"
    ],
    "test_mode": false
  },
  "CW-PLANT_cli": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0024: no evidence recorded",
      "evt-0027: no evidence recorded",
      "evt-0030: no evidence recorded",
      "evt-0031: no evidence recorded",
      "calc.loss_a: STALE (calculator_version_adopted) — project adopted newer calculator version",
      "calc.loss_b: STALE (calculator_version_adopted) — project adopted newer calculator version",
      "calc.loss_b_vessel: STALE via upstream calc(s): calc.loss_b",
      "calc.post_unauth: STALE — recorded input hash 79fea54a0350 != current 7195db7a3b13"
    ],
    "test_mode": false
  },
  "CW-LEGACY_mcp": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0011: no evidence recorded",
      "evt-0013: no evidence recorded",
      "evt-0015: no evidence recorded",
      "evt-0021: no evidence recorded"
    ],
    "test_mode": false
  },
  "CW-LEGACY_cli": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0011: no evidence recorded",
      "evt-0013: no evidence recorded",
      "evt-0015: no evidence recorded",
      "evt-0021: no evidence recorded"
    ],
    "test_mode": false
  },
  "CW-TRAIN_mcp": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0019: no evidence recorded"
    ],
    "test_mode": true
  },
  "CW-TRAIN_cli": {
    "ok": false,
    "errors": [],
    "warnings": [
      "evt-0019: no evidence recorded"
    ],
    "test_mode": true
  },
  "CW-TRAIN-INIT_mcp": {
    "ok": true,
    "errors": [],
    "warnings": [],
    "test_mode": true
  },
  "CW-TRAIN-INIT_cli": {
    "ok": true,
    "errors": [],
    "warnings": [],
    "test_mode": true
  },
  "CW-GATE_cli": {
    "ok": true,
    "errors": [],
    "warnings": [],
    "test_mode": false
  }
}
```
