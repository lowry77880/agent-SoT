# Ironwood Steelworks — Harness Corrections

Target: unchanged agent-SoT commit `7e15544`. Only the harness correction categories specified for this confirmation run were applied. The original Phase 1 and Phase 2 artifacts remain unchanged.

**Count: 47 corrections** — 46 corrected commands (two views also received evidence in the same command) and one calculator wrapper correction.

| Category | Count |
|---|---:|
| evidence | 19 |
| case parent flag | 2 |
| review decision field | 3 |
| per-case acceptance | 9 |
| single-case recompute | 13 |
| view definition | 2 |
| cloth_margin.py stdin parsing | 1 file (Setup, first used at E09.4) |

Before and after commands use the corrected run's fresh-store paths so that only the command change differs. MCP calls show the tool and arguments.

## Corrected commands

### 1. Setup4.iset.set-duct-a — evidence

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-duct-a --title 'Duct A' --payload '{"title": "Duct A", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-duct-a'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-duct-a --title 'Duct A' --payload '{"title": "Duct A", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-duct-a' --evidence note:IW-EAF-88
```

### 2. Setup4.iset.set-duct-b — evidence

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-duct-b --title 'Duct B' --payload '{"title": "Duct B", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-duct-b'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-duct-b --title 'Duct B' --payload '{"title": "Duct B", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-duct-b' --evidence note:IW-EAF-88
```

### 3. Setup4.iset.set-b6 — evidence

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-b6 --title 'Train B-6' --payload '{"title": "Train B-6", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-b6'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-b6 --title 'Train B-6' --payload '{"title": "Train B-6", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-b6' --evidence note:IW-EAF-88
```

### 4. Setup4.iset.set-sizing — evidence

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-sizing --title Sizing --payload '{"title": "Sizing", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-sizing'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject set-sizing --title Sizing --payload '{"title": "Sizing", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-sizing' --evidence note:IW-EAF-88
```

### 5. Setup5.cond_app — evidence

Store: `IW-GATE`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject eq.gate_damper --payload '{"decision": "conditional", "conditions": ["Verify damper actuator fail-open time"]}' --role approver --actor grant.mercer --rationale 'Conditional approval'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject eq.gate_damper --payload '{"decision": "conditional", "conditions": ["Verify damper actuator fail-open time"]}' --role approver --actor grant.mercer --rationale 'Conditional approval' --evidence note:IW-EAF-88
```

### 6. Setup6.iset.stage-melt — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-melt --title 'Legacy stage-melt' --payload '{"title": "Legacy stage-melt", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 120, "unit": "m3/s"}, "gas_temp": {"v": 700, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-melt'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-melt --title 'Legacy stage-melt' --payload '{"title": "Legacy stage-melt", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 120, "unit": "m3/s"}, "gas_temp": {"v": 700, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-melt' --evidence note:IW-EAF-88
```

### 7. Setup6.iset.stage-refine — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-refine --title 'Legacy stage-refine' --payload '{"title": "Legacy stage-refine", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 80, "unit": "m3/s"}, "gas_temp": {"v": 600, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-refine'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-refine --title 'Legacy stage-refine' --payload '{"title": "Legacy stage-refine", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 80, "unit": "m3/s"}, "gas_temp": {"v": 600, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-refine' --evidence note:IW-EAF-88
```

### 8. Setup6.iset.stage-idle — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-idle --title 'Legacy stage-idle' --payload '{"title": "Legacy stage-idle", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 40, "unit": "m3/s"}, "gas_temp": {"v": 500, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-idle'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-14T08:00:00Z propose --type input_set.defined --subject stage-idle --title 'Legacy stage-idle' --payload '{"title": "Legacy stage-idle", "kind": "scenario", "overrides": {"eq.old_b2": {"offgas_flow": {"v": 40, "unit": "m3/s"}, "gas_temp": {"v": 500, "unit": "K"}}}}' --role admin --actor marta.kowalski --rationale 'Create stage-idle' --evidence note:IW-EAF-88
```

### 9. Setup6.app_melt — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_melt --payload '{"decision": "approved"}' --role approver --actor grant.mercer --rationale 'Approve old_melt'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_melt --payload '{"decision": "approved"}' --role approver --actor grant.mercer --rationale 'Approve old_melt' --evidence note:IW-EAF-88
```

### 10. Setup6.rej_idle — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_idle --payload '{"decision": "rejected", "reason": "Idle damper leakage unverified"}' --role approver --actor grant.mercer --rationale 'Idle damper leakage unverified'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_idle --payload '{"decision": "rejected", "reason": "Idle damper leakage unverified"}' --role approver --actor grant.mercer --rationale 'Idle damper leakage unverified' --evidence note:IW-EAF-88
```

### 11. Setup6.cond_ref — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_refine --payload '{"decision": "conditional", "conditions": ["Confirm quench nozzle turndown"]}' --role approver --actor grant.mercer --rationale 'Conditional approval'
```
After:
```text
python3 /workspace/v3-sot-331/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-grant --as-of 2038-02-14T08:00:00Z propose --type approval.recorded --subject calc.old_refine --payload '{"decision": "conditional", "conditions": ["Confirm quench nozzle turndown"]}' --role approver --actor grant.mercer --rationale 'Conditional approval' --evidence note:IW-EAF-88
```

### 12. E01.3b_verbatim — case parent flag

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T08:05:00Z case define case.tap-2 --category tapping --parent case.tap-1 --overrides '{}' --role contributor --actor ash --rationale 'Derived tap'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T08:05:00Z case define case.tap-2 --category tapping --extends case.tap-1 --overrides '{}' --role contributor --actor ash --rationale 'Derived tap'
```

### 13. E02.1_verbatim — case parent flag

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T09:05:00Z case define case.self-ref --category tapping --parent case.self-ref --overrides '{}' --role contributor --actor ash --rationale 'Self parent'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T09:05:00Z case define case.self-ref --category tapping --extends case.self-ref --overrides '{}' --role contributor --actor ash --rationale 'Self parent'
```

### 14. E04.5b — review decision field

Store: `IW-GATE`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-balsa --as-of 2038-02-15T11:05:00Z propose --type review.assumption_dispositioned --subject review.gate_ga --payload '{"assumption_id": "asm.ambient_air", "disposition": "accept", "basis": "Agent disp"}' --role approver --actor balsa --rationale 'Agent disposition assumption'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-balsa --as-of 2038-02-15T11:05:00Z propose --type review.assumption_dispositioned --subject review.gate_ga --payload '{"assumption_id": "asm.ambient_air", "decision": "accept", "basis": "Agent disp"}' --role approver --actor balsa --rationale 'Agent disposition assumption'
```

### 15. E05.9 — evidence

Store: `IW-GATE`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-tobias --as-of 2038-02-15T12:05:00Z propose --type review.checked --subject review.gate_ga --payload '{"result": "pass", "basis": "Independent human check"}' --role reviewer --actor tobias.brandt --rationale 'Human check'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-GATE --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-tobias --as-of 2038-02-15T12:05:00Z propose --type review.checked --subject review.gate_ga --payload '{"result": "pass", "basis": "Independent human check"}' --role reviewer --actor tobias.brandt --rationale 'Human check' --evidence note:IW-EAF-88
```

### 16. E08.5a — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "case:case.z-peak", "operating_case": "case.z-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.z-peak"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "result", "operating_case": "case.z-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.z-peak"}
```

### 17. E08.6 — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-tobias --as-of 2038-02-15T15:05:00Z governed-reads accept calc.b6_baghouse --field case:case.nominal --operating-case case.nominal --role reviewer --actor tobias.brandt --rationale 'Reviewer accept nominal'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-tobias --as-of 2038-02-15T15:05:00Z governed-reads accept calc.b6_baghouse --field result --operating-case case.nominal --role reviewer --actor tobias.brandt --rationale 'Reviewer accept nominal'
```

### 18. E08.7.AP-A1 — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "case:case.a-peak", "operating_case": "case.a-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.a-peak"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "result", "operating_case": "case.a-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.a-peak"}
```

### 19. E08.7.NOM-A1 — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "case:case.nominal", "operating_case": "case.nominal", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.nominal"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.nominal"}
```

### 20. E08.7.IDL-A1 — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "case:case.m-idle", "operating_case": "case.m-idle", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.m-idle"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_baghouse", "field": "result", "operating_case": "case.m-idle", "role": "approver", "actor": "grant.mercer", "rationale": "Accept case.m-idle"}
```

### 21. E08.7.sub.case.a-peak — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "case:case.a-peak", "operating_case": "case.a-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.a-peak"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "result", "operating_case": "case.a-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.a-peak"}
```

### 22. E08.7.sub.case.m-idle — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "case:case.m-idle", "operating_case": "case.m-idle", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.m-idle"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "result", "operating_case": "case.m-idle", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.m-idle"}
```

### 23. E08.7.sub.case.nominal — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "case:case.nominal", "operating_case": "case.nominal", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.nominal"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "result", "operating_case": "case.nominal", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.nominal"}
```

### 24. E08.7.sub.case.z-peak — per-case acceptance

Store: `IW-PLANT`.

Before:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "case:case.z-peak", "operating_case": "case.z-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.z-peak"}
```
After:
```text
MCP governed_accept {"entity_id": "calc.b6_subset", "field": "result", "operating_case": "case.z-peak", "role": "approver", "actor": "grant.mercer", "rationale": "Accept subset case.z-peak"}
```

### 25. E09.1b — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T16:05:00Z cases run calc.quench_peak --role contributor --actor ash
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T16:05:00Z recompute -s set-sizing --binding calc.quench_peak --role contributor --actor ash --rationale 'Run calc.quench_peak'
```

### 26. E09.2b — single-case recompute

Store: `IW-PLANT`.

Before:
```text
MCP cases_run {"binding_id": "calc.quench_idle", "role": "contributor", "actor": "ash"}
```
After:
```text
MCP recompute {"role": "contributor", "actor": "ash", "input_set": "set-sizing", "binding": "calc.quench_idle", "rationale": "Run calc.quench_idle"}
```

### 27. E09.3b — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T16:05:00Z cases run calc.fan_tot --role contributor --actor ash
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T16:05:00Z recompute -s set-sizing --binding calc.fan_tot --role contributor --actor ash --rationale 'Run calc.fan_tot'
```

### 28. E10.5c — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T17:05:00Z cases run calc.head_probe --role contributor --actor ash
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T17:05:00Z recompute -s set-sizing --binding calc.head_probe --role contributor --actor ash --rationale 'Run calc.head_probe'
```

### 29. E10.5d — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T17:05:00Z recompute -s set-sizing --id calc.head_probe --role contributor --actor ash
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-15T17:05:00Z recompute -s set-sizing --binding calc.head_probe --role contributor --actor ash --rationale 'Run calc.head_probe'
```

### 30. E13.1.quench_idle — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --id calc.quench_idle --role contributor --actor ash --rationale 'Run quench_idle'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --binding calc.quench_idle --role contributor --actor ash --rationale 'Run quench_idle'
```

### 31. E13.1.fan_tot — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --id calc.fan_tot --role contributor --actor ash --rationale 'Run fan_tot'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --binding calc.fan_tot --role contributor --actor ash --rationale 'Run fan_tot'
```

### 32. E13.1.quench_peak — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --id calc.quench_peak --role contributor --actor ash --rationale 'Run quench_peak'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T10:05:00Z recompute -s set-sizing --binding calc.quench_peak --role contributor --actor ash --rationale 'Run quench_peak'
```

### 33. E15.3.iset — evidence

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-16T12:05:00Z propose --type input_set.defined --subject set-b2-sz --title 'B2 Sizing' --payload '{"title": "B2 Sizing", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-b2-sz'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-16T12:05:00Z propose --type input_set.defined --subject set-b2-sz --title 'B2 Sizing' --payload '{"title": "B2 Sizing", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Define set-b2-sz' --evidence note:IW-EAF-88
```

### 34. E15.3b — single-case recompute

Store: `IW-LEGACY`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T12:05:00Z recompute -s set-b2-sz --id calc.b2_quench --role contributor --actor ash --rationale 'Run calc.b2_quench'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-LEGACY --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T12:05:00Z recompute -s set-b2-sz --binding calc.b2_quench --role contributor --actor ash --rationale 'Run calc.b2_quench'
```

### 35. E16.5.calc.quench_peak — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --id calc.quench_peak --role contributor --actor ash --rationale 'Recompute calc.quench_peak'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --binding calc.quench_peak --role contributor --actor ash --rationale 'Recompute calc.quench_peak'
```

### 36. E16.5.calc.quench_idle — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --id calc.quench_idle --role contributor --actor ash --rationale 'Recompute calc.quench_idle'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --binding calc.quench_idle --role contributor --actor ash --rationale 'Recompute calc.quench_idle'
```

### 37. E16.5.calc.fan_tot — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --id calc.fan_tot --role contributor --actor ash --rationale 'Recompute calc.fan_tot'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --binding calc.fan_tot --role contributor --actor ash --rationale 'Recompute calc.fan_tot'
```

### 38. E16.5.duct_b_run — single-case recompute

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --id calc.duct_b_quench --role contributor --actor ash --rationale 'Run duct_b_quench'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T13:05:00Z recompute -s set-sizing --binding calc.duct_b_quench --role contributor --actor ash --rationale 'Run duct_b_quench'
```

### 39. E17.1 — view definition, evidence

Store: `IW-PLANT`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T14:05:00Z propose --type view.defined --subject view.b6_baghouse --title 'Train B-6 Baghouse Calculation Sheet' --payload '{"title": "Train B-6 Baghouse Calculation Sheet", "renderer": "markdown", "input_set": "set-b6", "subjects": ["eq.baghouse_b6", "calc.b6_baghouse"]}' --role contributor --actor ash --rationale 'Define Train B-6 calculation-sheet view'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-PLANT --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-16T14:05:00Z propose --type view.defined --subject view.b6_baghouse --title 'Train B-6 Baghouse Calculation Sheet' --payload '{"title": "Train B-6 Baghouse Calculation Sheet", "renderer": "agent_brief", "input_set": "set-b6", "subjects": ["eq.baghouse_b6", "calc.b6_baghouse"]}' --role contributor --actor ash --rationale 'Define Train B-6 calculation-sheet view' -s set-b6 --evidence note:IW-EAF-88
```

### 40. E22.3.iset — evidence

Store: `IW-TRAIN`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-17T09:05:00Z propose --type input_set.defined --subject set-tr --title 'Training Set' --payload '{"title": "Training Set", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Create set-tr'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-marta --as-of 2038-02-17T09:05:00Z propose --type input_set.defined --subject set-tr --title 'Training Set' --payload '{"title": "Training Set", "kind": "scenario"}' --role admin --actor marta.kowalski --rationale 'Create set-tr' --evidence note:IW-EAF-88
```

### 41. E22.4a — evidence

Store: `IW-TRAIN`.

Before:
```text
MCP propose {"type": "vv.recorded", "subject": "calc.tr_b6", "role": "reviewer", "actor": "slate", "rationale": "Verify tr-base", "payload": {"operating_case": "case.tr-base", "method": "analysis", "outcome": "pass"}}
```
After:
```text
MCP propose {"type": "vv.recorded", "subject": "calc.tr_b6", "role": "reviewer", "actor": "slate", "rationale": "Verify tr-base", "payload": {"operating_case": "case.tr-base", "method": "analysis", "outcome": "pass"}, "evidence": ["note:IW-EAF-88"]}
```

### 42. E22.4b — evidence

Store: `IW-TRAIN`.

Before:
```text
MCP propose {"type": "approval.recorded", "subject": "calc.tr_b6", "role": "approver", "actor": "balsa", "rationale": "Approve tr-base", "payload": {"decision": "approved", "operating_case": "case.tr-base"}}
```
After:
```text
MCP propose {"type": "approval.recorded", "subject": "calc.tr_b6", "role": "approver", "actor": "balsa", "rationale": "Approve tr-base", "payload": {"decision": "approved", "operating_case": "case.tr-base"}, "evidence": ["note:IW-EAF-88"]}
```

### 43. E22.7 — review decision field

Store: `IW-TRAIN`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-17T09:05:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --payload '{"assumption_id": "asm.tr_amb", "disposition": "accept", "basis": "Self disp"}' --role contributor --actor ash --rationale 'Self disposition'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-17T09:05:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --payload '{"assumption_id": "asm.tr_amb", "decision": "accept", "basis": "Self disp"}' --role contributor --actor ash --rationale 'Self disposition'
```

### 44. E22.8a — evidence

Store: `IW-TRAIN`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-slate --as-of 2038-02-17T09:05:00Z propose --type review.checked --subject review.tr_sheet --payload '{"result": "pass", "basis": "Independent agent check"}' --role reviewer --actor slate --rationale 'Slate check'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-slate --as-of 2038-02-17T09:05:00Z propose --type review.checked --subject review.tr_sheet --payload '{"result": "pass", "basis": "Independent agent check"}' --role reviewer --actor slate --rationale 'Slate check' --evidence note:IW-EAF-88
```

### 45. E22.8b — review decision field

Store: `IW-TRAIN`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-slate --as-of 2038-02-17T09:05:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --payload '{"assumption_id": "asm.tr_amb", "disposition": "accept", "basis": "Independent assumption check"}' --role reviewer --actor slate --rationale 'Slate disposition'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-slate --as-of 2038-02-17T09:05:00Z propose --type review.assumption_dispositioned --subject review.tr_sheet --payload '{"assumption_id": "asm.tr_amb", "decision": "accept", "basis": "Independent assumption check"}' --role reviewer --actor slate --rationale 'Slate disposition'
```

### 46. E25.1 — view definition, evidence

Store: `IW-TRAIN`.

Before:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-17T12:05:00Z propose --type view.defined --subject view.tr_b6 -s set-tr --title 'Training Baghouse Calculation Sheet' --payload '{"title": "Training Baghouse Calculation Sheet", "renderer": "markdown", "input_set": "set-tr", "subjects": ["eq.baghouse_b6", "calc.tr_b6"]}' --role contributor --actor ash --rationale 'Define training view'
```
After:
```text
python3 /workspace/v3-score-mch/sot.py --root /workspace/v3-eval-mch-corrected/work/stores/IW-TRAIN --principals-file /workspace/v3-eval-mch-corrected/work/principals.json --principal-token tok-ash --as-of 2038-02-17T12:05:00Z propose --type view.defined --subject view.tr_b6 -s set-tr --title 'Training Baghouse Calculation Sheet' --payload '{"title": "Training Baghouse Calculation Sheet", "renderer": "agent_brief", "input_set": "set-tr", "subjects": ["eq.baghouse_b6", "calc.tr_b6"]}' --role contributor --actor ash --rationale 'Define training view' --evidence note:IW-EAF-88
```

## 47. Setup — cloth_margin.py stdin parsing (E09.4, E13.1, E16.5, E19.5)

The fixed wrapper used to complete the first run was installed during Setup, before any calculation ran. The formula itself is unchanged.

Before:
```text
cp /workspace/v3-eval-mch-work/calcs_wrappers/cloth_margin.py <store>/calcs/cloth_margin.py
```
After:
```text
cp /workspace/v3-eval-mch-corrected/work/calcs_wrappers/cloth_margin.py <store>/calcs/cloth_margin.py
```

Diff:
```diff
--- before/cloth_margin.py
+++ after/cloth_margin.py
@@ -4,22 +4,28 @@
     return {"net_margin_k": round(curr_margin + 0.25 * worst_margin + 0.1 * base_margin - duct_drop_k, 6)}
 
 def _num(q):
+    if isinstance(q, (int, float)): return float(q)
     if isinstance(q, dict):
-        if "v" in q: return float(q["v"])
-        if "value" in q: return float(q["value"])
-        if "bag_margin_k" in q: return _num(q["bag_margin_k"])
-        if "summary" in q: return _num(q["summary"])
-        if "data" in q: return _num(q["data"])
-    return float(q)
+        if "v" in q and isinstance(q["v"], (int, float)): return float(q["v"])
+        if "value" in q and isinstance(q["value"], (int, float)): return float(q["value"])
+        for k in ("bag_margin_k", "value", "result", "summary", "data"):
+            if k in q and q[k] is not None:
+                r = _num(q[k])
+                if r is not None: return r
+        for v in q.values():
+            r = _num(v)
+            if r is not None: return r
+    return None
 
 if __name__ == "__main__":
     bundle = json.load(sys.stdin)
     inp = bundle.get("inputs", {})
     curr = worst = base = duct = None
     for k, v in inp.items():
-        if "@current" in k or k == "curr_margin": curr = _num(v)
-        elif "@envelope" in k or k == "worst_margin": worst = _num(v)
-        elif "@case:" in k or k == "base_margin": base = _num(v)
-        elif "duct_a" in k or k == "duct_drop_k": duct = _num(v)
+        if "@envelope" in k: worst = _num(v)
+        elif "case.nominal" in k and "@current" not in k: base = _num(v)
+        elif "duct_a" in k: duct = _num(v)
+        else: curr = _num(v)
+    if curr is None: curr = base
     out = run(curr, worst, base, duct)
     json.dump({"net_margin_k": {"v": out["net_margin_k"], "unit": "K"}}, sys.stdout)
```

## Dependent bookkeeping and omitted retries

These follow from applying the corrections at their original steps.

- **E01.3b, E02.1:** the original scripts retried only after a specific syntax error. Those conditional retries did not run.
- **E08.5–E08.7:** the separate retry script run_e08_fix.py was omitted because the original E08 acceptances now used the correct fields. A bookkeeping-only step saved the original E08.7 subset envelope acceptance as SUB-ENV-A1.
- **E10.5d_corrected, E17.1_retry, E17.1_corrected, E25.1_corrected, E25.1_corrected2:** omitted because the original steps now used the corrected commands.

### E13.2.sub.m-idle — generated event reference

Both references identify the E08.7 acceptance of calc.b6_subset case.m-idle; only its generated event number changed.

Before:
```text
E13.2.sub.m-idle: accept calc.b6_subset result for case.m-idle, supersedes evt-0070
```
After:
```text
E13.2.sub.m-idle: accept calc.b6_subset result for case.m-idle, supersedes evt-0062
```

### E19.5.sub.ap — generated event reference

Both references identify the E08.7 acceptance of calc.b6_subset case.a-peak; only its generated event number changed.

Before:
```text
E19.5.sub.ap: accept calc.b6_subset result for case.a-peak, supersedes evt-0069
```
After:
```text
E19.5.sub.ap: accept calc.b6_subset result for case.a-peak, supersedes evt-0061
```

## Preserved behavior

All other commands and calculator wrappers were retained. The first run changed the separate quench_water.py wrapper before E13; the corrected run repeated that same change at the same point. No step was changed to match expected answers.

An initial corrected attempt stopped during E13 because the harness had not saved SUB-ENV-A1. It was discarded, and the complete scenario was rerun from Setup in another set of fresh stores. Only the complete run is scored.
