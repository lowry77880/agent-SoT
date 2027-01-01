# Blind Evaluation Run 4 — Phase 1 Run Log (Alderbrook Cold Storage)

- **Target commit:** `b509f29fcb661332a95c04b1cdfc9970419de77c` (branch `v3/multi-case`)
- **Eval branch:** `v3/multi-case-evald`
- **Scenario:** `/workspace/v3-eval/multicased/scenario.md` (30 events, 6 checkpoints)
- **Total recorded requests:** 454

## Setup Record

### Stores
- **AC-LIB**: `store_id=ac-lib`
- **AC-MAIN**: `store_id=ac-main`
- **AC-GATE**: `store_id=ac-gate`
- **AC-SIM**: `store_id=ac-sim`
- **AC-SIM-INIT**: `store_id=ac-sim-init`
- **AC-LEGACY**: `store_id=ac-legacy`

### Calculator Files (saved outside all stores, UTF-8 + 1 trailing newline)
- `nh3_cycle.py`: `b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff`
- `motor_rule.py`: `3467aac87a051d3de66738adc1f75ad0358b55208f92a1bf0385c5b4852b28c2`
- `condenser_size.py`: `15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9`
- `plant_blend.py`: `c8280afecba873255555d4c523aa65d553b7aa7c4da3d1eef989441c78e22fa9`
- `case_stats.py`: `4a36094322b7f81fcc3d334a2203e0be798a1b177a28aef1ca8c60a1ada50189`

### Principals
All 11 principals (5 humans: clara.vance, devon.kerr, hannah.solis, marcus.reed, owen.hale; 6 agents: alder, bison, crane, drake, egret, falcon) were registered in every store's `principals.json` with their listed roles and individual bearer tokens.

### Saved Event IDs
- **[ENV-R1]**: `evt-0056`
- **[NIGHT-R1]**: `evt-0056`
- **[Z-A1]**: `evt-0060`
- **[NIGHT-A1]**: `evt-0063`
- **[ENV-A1]**: `evt-0064`
- **[ENV-R2]**: `evt-0077`
- **[ENV-A2]**: `evt-0079`
- **[ENV-R3]**: `evt-0081`
- **[NIGHT-R3]**: `evt-0081`
- **[NIGHT-A3]**: `evt-0082`
- **[ENV-A3]**: `evt-0083`
- **[PB-A1-case.a-blast]**: `evt-0088`
- **[PB-A1-case.hold]**: `evt-0089`
- **[PB-A1-case.low-turn]**: `evt-0090`
- **[PB-A1-case.night-idle]**: `evt-0091`
- **[PB-A1-case.z-blast]**: `evt-0092`
- **[PB-ENV-A1]**: `evt-0093`
- **[SN-A1]**: `evt-0094`
- **[LS-A1]**: `evt-0095`
- **[SP-A1]**: `evt-0096`
- **[NA-OVER]**: `evt-0100`
- **[ENV-A4]**: `evt-0101`
- **[ENV-R5]**: `None`
- **[ENV-A5]**: `evt-0105`
- **[AUXB-A1]**: `evt-0111`
- **[LS-A2]**: `evt-0112`
- **[SP-A2]**: `evt-0113`
- **[SN-A2]**: `evt-0114`
- **[ENV-A6]**: `evt-0128`
- **[SIM-ON]**: `evt-0015`
- **[SIM-Q1]**: `evt-0017`
- **[SIM-Q2]**: `evt-0018`
- **[SIM-ACC]**: `evt-0027`
- **[SIM-ENV]**: `evt-0029`
- **[NA-OLD-CHILL]**: `evt-0037`

## Step-by-Step Execution Log

| # | Step | IF | Store | Actor | Exit | Delta | Log Lines (Before->After) | Rule Codes | Output / Notes |
|---|---|---|---|---|---:|---:|---|---|---|
| 1 | S-unit | CLI | AC-MAIN | clara.vance | 0 | 1 | 6->7 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kJ/kg",     "actor": "clara.vance",  |
| 2 | S-unit | CLI | AC-MAIN | clara.vance | 0 | 1 | 7->8 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kg/min",     "actor": "clara.vance", |
| 3 | S-unit | CLI | AC-MAIN | clara.vance | 0 | 1 | 8->9 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.t/h",     "actor": "clara.vance",    |
| 4 | S-unit | CLI | AC-SIM | clara.vance | 0 | 1 | 6->7 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kJ/kg",     "actor": "clara.vance",  |
| 5 | S-unit | CLI | AC-SIM | clara.vance | 0 | 1 | 7->8 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kg/min",     "actor": "clara.vance", |
| 6 | S-unit | CLI | AC-SIM | clara.vance | 0 | 1 | 8->9 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.t/h",     "actor": "clara.vance",    |
| 7 | S-unit | CLI | AC-SIM-INIT | clara.vance | 0 | 1 | 7->8 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kJ/kg",     "actor": "clara.vance",  |
| 8 | S-unit | CLI | AC-SIM-INIT | clara.vance | 0 | 1 | 8->9 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kg/min",     "actor": "clara.vance", |
| 9 | S-unit | CLI | AC-SIM-INIT | clara.vance | 0 | 1 | 9->10 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.t/h",     "actor": "clara.vance",    |
| 10 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 6->7 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 11 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 7->8 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 12 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 8->9 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 13 | S2 | CLI | AC-LIB | hannah.solis | 0 | 1 | 9->10 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 14 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 10->11 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 15 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 16 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 17 | S2 | CLI | AC-LIB | hannah.solis | 0 | 1 | 13->14 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 18 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 14->15 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 19 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 15->16 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 20 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 16->17 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 21 | S2 | CLI | AC-LIB | hannah.solis | 0 | 1 | 17->18 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 22 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 18->19 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 23 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 19->20 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 24 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 20->21 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 25 | S2 | CLI | AC-LIB | hannah.solis | 0 | 1 | 21->22 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 26 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 22->23 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 27 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 23->24 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 28 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 24->25 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 29 | S2 | CLI | AC-LIB | hannah.solis | 0 | 1 | 25->26 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 30 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 26->27 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 31 | S2 | CLI | AC-LIB | owen.hale | 0 | 1 | 27->28 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 32 | S2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 9->10 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:n |
| 33 | S2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 10->11 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:m |
| 34 | S2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:c |
| 35 | S2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:p |
| 36 | S2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 13->14 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:c |
| 37 | S3 | CLI | AC-MAIN | alder | 0 | 1 | 14->15 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.comp_a",     "actor": "alder",     " |
| 38 | S3 | CLI | AC-MAIN | clara.vance | 0 | 1 | 15->16 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 39 | S3 | CLI | AC-MAIN | clara.vance | 0 | 1 | 16->17 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 40 | S3 | CLI | AC-MAIN | clara.vance | 0 | 1 | 17->18 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 41 | S3 | CLI | AC-MAIN | clara.vance | 0 | 1 | 18->19 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 42 | S3 | CLI | AC-SIM | alder | 0 | 1 | 9->10 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.comp_a",     "actor": "alder",     " |
| 43 | S3 | CLI | AC-SIM | clara.vance | 0 | 1 | 10->11 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 44 | S3 | CLI | AC-SIM | clara.vance | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 45 | S3 | CLI | AC-SIM | clara.vance | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 46 | S3 | CLI | AC-SIM | clara.vance | 0 | 1 | 13->14 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.comp_a",       |
| 47 | S3 | CLI | AC-MAIN | clara.vance | 0 | 0 | 19->19 | `-` | {   "source": "manifest",   "as_of": null,   "policy": {     "source": "manifest",     "mode": "off",     "rules": [],     "read_scopes": {} |
| 48 | S3 | CLI | AC-MAIN | clara.vance | 0 | 1 | 19->20 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "policy.updated",     "subject": "policy.authority",     "actor": "clara. |
| 49 | S4 | CLI | AC-MAIN | alder | 0 | 1 | 20->21 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.aux_a",     "actor": "alder",     "r |
| 50 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 21->22 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.aux_a",        |
| 51 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 22->23 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.aux_a",        |
| 52 | S4 | CLI | AC-MAIN | alder | 0 | 1 | 23->24 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.aux_b",     "actor": "alder",     "r |
| 53 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 24->25 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.aux_b",        |
| 54 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 25->26 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.aux_b",        |
| 55 | S4 | CLI | AC-MAIN | clara.vance | 0 | 1 | 26->27 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-aux-a",     "actor": "clara.vanc |
| 56 | S4 | CLI | AC-MAIN | clara.vance | 0 | 1 | 27->28 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-aux-b",     "actor": "clara.vanc |
| 57 | S4 | CLI | AC-MAIN | clara.vance | 0 | 1 | 28->29 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-nh3",     "actor": "clara.vance" |
| 58 | S4 | CLI | AC-MAIN | clara.vance | 0 | 1 | 29->30 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-sizing",     "actor": "clara.van |
| 59 | S4 | CLI | AC-MAIN | alder | 0 | 1 | 30->31 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.aux_a",     "actor": "alder",     "rol |
| 60 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 31->32 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_a",      |
| 61 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 32->33 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_a",      |
| 62 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 33->34 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_a",      |
| 63 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 34->35 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_a",      |
| 64 | S4 | CLI | AC-MAIN | alder | 0 | 1 | 35->36 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.aux_b",     "actor": "alder",     "rol |
| 65 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 36->37 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b",      |
| 66 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 37->38 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b",      |
| 67 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 38->39 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b",      |
| 68 | S4 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 39->40 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b",      |
| 69 | S5 | CLI | AC-GATE | alder | 0 | 1 | 6->7 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.gate_vessel",     "actor": "alder",  |
| 70 | S5 | CLI | AC-GATE | alder | 0 | 1 | 7->8 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "review.gate_sheet",     "actor": "alder |
| 71 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 8->9 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 72 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 9->10 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 73 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 10->11 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 74 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 75 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 76 | S5 | CLI | AC-GATE | owen.hale | 0 | 1 | 13->14 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 77 | S5 | CLI | AC-GATE | hannah.solis | 0 | 1 | 14->15 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 78 | S5 | CLI | AC-GATE | devon.kerr | 0 | 1 | 15->16 | `-` | {   "appended": true,   "subject": "eq.gate_vessel",   "decision": "conditional",   "event": {     "type": "approval.recorded",     "subject |
| 79 | S5 | CLI | AC-GATE | clara.vance | 0 | 1 | 16->17 | `-` | {   "appended": true,   "baseline_id": "baseline.gate_pending",   "event": {     "type": "baseline.created",     "subject": "baseline.gate_p |
| 80 | S5 | CLI | AC-GATE | alder | 0 | 1 | 17->18 | `-` | {   "committed": true,   "event_id": "evt-0018",   "type": "change_order.opened",   "subject": "change_order.gate_co" }  |
| 81 | S5 | CLI | AC-GATE | alder | 0 | 1 | 18->19 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "req.gate_vol",     "actor": "alder",    |
| 82 | S5 | CLI | AC-GATE | devon.kerr | 0 | 1 | 19->20 | `-` | {   "appended": true,   "waiver_id": "waiver.gate_active",   "event": {     "type": "waiver.granted",     "subject": "waiver.gate_active",   |
| 83 | S5 | CLI | AC-GATE | alder | 0 | 1 | 20->21 | `-` | {   "committed": true,   "event_id": "evt-0021",   "type": "finding.opened",   "subject": "finding.gate_leak" }  |
| 84 | S5 | CLI | AC-GATE | alder | 0 | 1 | 21->22 | `-` | {   "committed": true,   "event_id": "evt-0022",   "type": "finding.fix_submitted",   "subject": "finding.gate_leak" }  |
| 85 | S-unit | CLI | AC-LEGACY | clara.vance | 0 | 1 | 5->6 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kJ/kg",     "actor": "clara.vance",  |
| 86 | S-unit | CLI | AC-LEGACY | clara.vance | 0 | 1 | 6->7 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.kg/min",     "actor": "clara.vance", |
| 87 | S-unit | CLI | AC-LEGACY | clara.vance | 0 | 1 | 7->8 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "unit.defined",     "subject": "unit.t/h",     "actor": "clara.vance",    |
| 88 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 8->9 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:n |
| 89 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 9->10 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:c |
| 90 | S6 | CLI | AC-LEGACY | alder | 0 | 1 | 10->11 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "eq.old_comp",     "actor": "alder",     |
| 91 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.old_comp",     |
| 92 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.old_comp",     |
| 93 | S6 | CLI | AC-LEGACY | clara.vance | 0 | 1 | 13->14 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "room-blast",     "actor": "clara.van |
| 94 | S6 | CLI | AC-LEGACY | alder | 0 | 1 | 14->15 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.old_blast",     "actor": "alder",      |
| 95 | S6 | CLI | AC-LEGACY | clara.vance | 0 | 1 | 15->16 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "room-freeze",     "actor": "clara.va |
| 96 | S6 | CLI | AC-LEGACY | alder | 0 | 1 | 16->17 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.old_freeze",     "actor": "alder",     |
| 97 | S6 | CLI | AC-LEGACY | clara.vance | 0 | 1 | 17->18 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "room-chill",     "actor": "clara.van |
| 98 | S6 | CLI | AC-LEGACY | alder | 0 | 1 | 18->19 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.old_chill",     "actor": "alder",      |
| 99 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 19->20 | `-` | {   "appended": true,   "subject": "calc.old_blast",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject":  |
| 100 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 20->21 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_blast",  |
| 101 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 21->22 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_blast",  |
| 102 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 22->23 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_blast",  |
| 103 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 23->24 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_blast",  |
| 104 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 24->25 | `-` | {   "appended": true,   "subject": "calc.old_chill",   "decision": "rejected",   "event": {     "type": "approval.recorded",     "subject":  |
| 105 | S6 | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 25->26 | `-` | {   "appended": true,   "subject": "calc.old_freeze",   "decision": "conditional",   "event": {     "type": "approval.recorded",     "subjec |
| 106 | E01.1a | CLI | AC-MAIN | alder | 0 | 1 | 40->41 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.z-blast",     "actor": "alder",     "role" |
| 107 | E01.1b | CLI | AC-MAIN | alder | 0 | 1 | 41->42 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.a-blast",     "actor": "alder",     "role" |
| 108 | E01.1c | CLI | AC-MAIN | alder | 0 | 1 | 42->43 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.hold",     "actor": "alder",     "role": " |
| 109 | E01.1d | CLI | AC-MAIN | alder | 0 | 1 | 43->44 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.night-idle",     "actor": "alder",     "ro |
| 110 | E01.2a | MCP | AC-MAIN | alder | 0 | 1 | 44->45 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.st-1",     "actor": "alder",     "role": " |
| 111 | E01.2b | MCP | AC-MAIN | alder | 0 | 1 | 45->46 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.st-2",     "actor": "alder",     "role": " |
| 112 | E01.3 | CLI | AC-MAIN | alder | 2 | 0 | 46->46 | `INV-25.override_forbidden_field` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.override_forbidden_field] field 'refrigerant_grade' on 'eq.comp_a' is poli |
| 113 | E01.4 | MCP | AC-MAIN | alder | 1 | 0 | 46->46 | `INV-25.override_target_missing` | {"ok": false, "error_class": "rejected", "error": "[INV-25.override_target_missing] override targets unknown entity 'eq.comp_missing'", "rul |
| 114 | E01.5 | CLI | AC-MAIN | alder | 2 | 0 | 46->46 | `INV-25.invalid_case_category` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.invalid_case_category] operating_case category 'commissioning-trial' not i |
| 115 | E01.6 | MCP | AC-MAIN | alder | 1 | 0 | 46->46 | `INV-25.incompatible_override_units` | {"ok": false, "error_class": "rejected", "error": "[INV-25.incompatible_override_units] override 'eq.comp_a.nh3_flow' unit 'bar' (pressure)  |
| 116 | E02.1 | CLI | AC-MAIN | alder | 2 | 0 | 46->46 | `INV-25.unknown_case` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.self-loop' extends unknown case 'case.s |
| 117 | E02.2 | MCP | AC-MAIN | alder | 1 | 0 | 46->46 | `INV-25.unknown_case` | {"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.st-1' already exists", "rule_code": "INV-25.un |
| 118 | E02.3 | CLI | AC-MAIN | alder | 2 | 0 | 46->46 | `INV-25.unknown_case` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.cyc-a' extends unknown case 'case.cyc-b |
| 119 | E02.4 | MCP | AC-MAIN | alder | 1 | 0 | 46->46 | `INV-25.unknown_case` | {"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.hold' already exists (batch item 2; batch not  |
| 120 | E02.5_case.st-2 | CLI | AC-MAIN | alder | 0 | 0 | 46->46 | `-` | {   "ok": true,   "case": {     "id": "case.st-2",     "label": "case.st-2",     "aliases": [],     "category": "study",     "extends": "cas |
| 121 | E02.5_case.a-blast | CLI | AC-MAIN | alder | 0 | 0 | 46->46 | `-` | {   "ok": true,   "case": {     "id": "case.a-blast",     "label": "case.a-blast",     "aliases": [],     "category": "cooling",     "extend |
| 122 | E02.5_case.hold | CLI | AC-MAIN | alder | 0 | 0 | 46->46 | `-` | {   "ok": true,   "case": {     "id": "case.hold",     "label": "case.hold",     "aliases": [],     "category": "cooling",     "extends": nu |
| 123 | E02.5_case.normal | CLI | AC-MAIN | alder | 0 | 0 | 46->46 | `-` | {   "ok": true,   "case": {     "id": "case.normal",     "label": "Normal",     "aliases": [       "normal"     ],     "category": "normal", |
| 124 | E02.5_comp_a | CLI | AC-MAIN | alder | 0 | 0 | 46->46 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 125 | E03.1 | CLI | AC-MAIN | alder | 0 | 1 | 46->47 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.cold",     "actor": "alder",     "role |
| 126 | E03.2 | MCP | AC-MAIN | bison | 1 | 0 | 47->47 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activ |
| 127 | E03.3_case.z-blast | CLI | AC-MAIN | devon.kerr | 0 | 1 | 47->48 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.z-blast",     "actor": "devon.kerr",     |
| 128 | E03.3_case.a-blast | CLI | AC-MAIN | devon.kerr | 0 | 1 | 48->49 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.a-blast",     "actor": "devon.kerr",     |
| 129 | E03.3_case.hold | CLI | AC-MAIN | devon.kerr | 0 | 1 | 49->50 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.hold",     "actor": "devon.kerr",     "r |
| 130 | E03.3_case.night-idle | CLI | AC-MAIN | devon.kerr | 0 | 1 | 50->51 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.night-idle",     "actor": "devon.kerr",  |
| 131 | E03.3_case.st-1 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 51->52 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.st-1",     "actor": "devon.kerr",     "r |
| 132 | E03.3_case.st-2 | CLI | AC-MAIN | devon.kerr | 0 | 1 | 52->53 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.st-2",     "actor": "devon.kerr",     "r |
| 133 | E03.4 | CLI | AC-MAIN | alder | 2 | 0 | 53->53 | `INV-25.explicit_case_set_requires_rationale` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.explicit_case_set_requires_rationale] explicit case_set 'cset.defrost_cmp' |
| 134 | E03.5 | MCP | AC-MAIN | alder | 0 | 1 | 53->54 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.nh3_unqual_rule",     "actor": "alder" |
| 135 | E03.6a | CLI | AC-MAIN | alder | 0 | 1 | 54->55 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.nh3_loop",     "actor": "alder",     " |
| 136 | E03.6b | CLI | AC-MAIN | alder | 0 | 1 | 55->56 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast" |
| 137 | E03.5b | MCP | AC-MAIN | alder | 0 | 1 | 56->57 | `-` | {   "ok": true,   "binding": "calc.nh3_unqual_rule",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z |
| 138 | E03.5c | CLI | AC-MAIN | devon.kerr | 2 | 0 | 57->57 | `INV-25.envelope_incomplete` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_unqual_rule': st |
| 139 | E04.1 | CLI | AC-GATE | bison | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] wai |
| 140 | E04.2 | MCP | AC-GATE | falcon | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] waiver.clo |
| 141 | E04.3 | CLI | AC-GATE | crane | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] rev |
| 142 | E04.4 | MCP | AC-GATE | bison | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.app |
| 143 | E04.5a | CLI | AC-GATE | bison | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] rev |
| 144 | E04.5b | CLI | AC-GATE | bison | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] rev |
| 145 | E04.6a | MCP | AC-GATE | bison | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.r |
| 146 | E04.6b | MCP | AC-GATE | bison | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.d |
| 147 | E04.7 | CLI | AC-GATE | crane | 2 | 0 | 22->22 | `GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement` | {   "ok": false,   "error_class": "rejected",   "error": "event validation failed (log unchanged):\n  verification violation: eq.gate_vessel |
| 148 | E05.1 | MCP | AC-GATE | falcon | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accep |
| 149 | E05.2 | CLI | AC-GATE | bison | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] bas |
| 150 | E05.3 | MCP | AC-GATE | bison | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_ord |
| 151 | E05.4 | CLI | AC-GATE | falcon | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] req |
| 152 | E05.5 | MCP | AC-GATE | crane | 1 | 0 | 22->22 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] finding.ac |
| 153 | E05.6a | CLI | AC-GATE | drake | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] cal |
| 154 | E05.6b | CLI | AC-GATE | drake | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] cal |
| 155 | E05.6c | CLI | AC-GATE | drake | 2 | 0 | 22->22 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] cal |
| 156 | E05.7 | CLI | AC-GATE | owen.hale | 2 | 0 | 22->22 | `FR-22.identity_binding` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'approver' does not match token-bound princi |
| 157 | E05.8 | MCP | AC-GATE | devon.kerr | 1 | 0 | 22->22 | `FR-22.human_principal_required, FR-22.token_bound_assurance_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accep |
| 158 | E05.9 | CLI | AC-GATE | marcus.reed | 0 | 1 | 22->23 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "review.checked",     "subject": "review.gate_sheet",     "actor": "marcu |
| 159 | E06.1 | CLI | AC-MAIN | clara.vance | 2 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) i |
| 160 | E06.2 | MCP | AC-MAIN | alder | 1 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbi |
| 161 | E06.3 | CLI | AC-MAIN | clara.vance | 2 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (a |
| 162 | E06.4 | MCP | AC-MAIN | clara.vance | 1 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbi |
| 163 | E06.5 | CLI | AC-MAIN | alder | 2 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) i |
| 164 | E06.6 | MCP | AC-MAIN | alder | 1 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at paylo |
| 165 | E06.7 | CLI | AC-MAIN | clara.vance | 2 | 0 | 57->57 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) i |
| 166 | CP1 | CLI | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 167 | CP1 | MCP | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 168 | CP1 | CLI | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "migrated": true,   "cases": [     {       "id": "case.a-blast",       "label": "case.a-blast",       "aliases": [],       |
| 169 | CP1 | MCP | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "migrated": true,   "cases": [     {       "id": "case.a-blast",       "label": "case.a-blast",       "aliases": [],       |
| 170 | CP1 | CLI | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "case_sets": [     {       "id": "cset.cold",       "mode": "dynamic",       "query": {         "categories": [            |
| 171 | CP1 | MCP | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "case_sets": [     {       "id": "cset.cold",       "mode": "dynamic",       "query": {         "categories": [            |
| 172 | CP1 | CLI | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 173 | CP1 | MCP | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 174 | CP1 | CLI | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "case": {     "id": "case.st-2",     "label": "case.st-2",     "aliases": [],     "category": "study",     "extends": "cas |
| 175 | CP1 | MCP | AC-MAIN | alder | 0 | 0 | 57->57 | `-` | {   "ok": true,   "case": {     "id": "case.st-2",     "label": "case.st-2",     "aliases": [],     "category": "study",     "extends": "cas |
| 176 | E07.1 | MCP | AC-MAIN | bison | 1 | 0 | 57->57 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accep |
| 177 | E07.2 | CLI | AC-GATE | crane | 2 | 0 | 23->23 | `GATE.verification_violation, RULE.vv_recorded_subject_must_existing_requirement` | {   "ok": false,   "error_class": "rejected",   "error": "event validation failed (log unchanged):\n  verification violation: eq.gate_vessel |
| 178 | E07.3 | MCP | AC-MAIN | falcon | 1 | 0 | 57->57 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activ |
| 179 | E07.4 | CLI | AC-GATE | drake | 2 | 0 | 23->23 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] cal |
| 180 | E07.5 | MCP | AC-MAIN | alder | 0 | 2 | 57->59 | `-` | {   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-0c08f48cae45e0be3cfd9fb8",   "count" |
| 181 | E08.1 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 59->59 | `INV-25.envelope_incomplete` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participa |
| 182 | E08.2 | MCP | AC-MAIN | devon.kerr | 0 | 1 | 59->60 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 183 | E08.3_governing | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 184 | E08.3_head | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 185 | E08.3_governing | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 186 | E08.3_head | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 187 | E08.3_governing | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 188 | E08.3_head | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 189 | E08.3_governing | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 190 | E08.3_head | CLI | AC-MAIN | devon.kerr | 0 | 0 | 60->60 | `-` | {   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85 |
| 191 | E08.4 | CLI | AC-MAIN | marcus.reed | 2 | 0 | 60->60 | `INV-23.acceptance_requires_authority` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_requires_authority] fact.accepted on 'calc.nh3_loop' requires a |
| 192 | E08.5_case.a-blast | MCP | AC-MAIN | devon.kerr | 0 | 1 | 60->61 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 193 | E08.5_case.hold | MCP | AC-MAIN | devon.kerr | 0 | 1 | 61->62 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 194 | E08.5_case.night-idle | MCP | AC-MAIN | devon.kerr | 0 | 1 | 62->63 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 195 | E08.5_env | MCP | AC-MAIN | devon.kerr | 0 | 1 | 63->64 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 196 | E09.1a | CLI | AC-MAIN | alder | 0 | 1 | 64->65 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.spray_peak",     "actor": "alder",     |
| 197 | E09.1b | CLI | AC-MAIN | alder | 0 | 1 | 65->66 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",      |
| 198 | E09.2a | MCP | AC-MAIN | alder | 0 | 1 | 66->67 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.spray_night",     "actor": "alder",    |
| 199 | E09.2b | MCP | AC-MAIN | alder | 0 | 1 | 67->68 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "skipped",       |
| 200 | E09.3a | CLI | AC-MAIN | alder | 0 | 1 | 68->69 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.loop_stats",     "actor": "alder",     |
| 201 | E09.3b | CLI | AC-MAIN | alder | 0 | 1 | 69->70 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",      |
| 202 | E09.4a | MCP | AC-MAIN | alder | 0 | 1 | 70->71 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.plant_blend",     "actor": "alder",    |
| 203 | E09.4b | MCP | AC-MAIN | alder | 0 | 1 | 71->72 | `-` | {   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-bla |
| 204 | E09.5 | CLI | AC-MAIN | alder | 2 | 0 | 72->72 | `INV-25.ambiguous_selector` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.ambiguous_selector] selector 'calc:calc.nh3_loop' targets multi-case bindi |
| 205 | E10.1 | MCP | AC-MAIN | alder | 1 | 0 | 72->72 | `INV-25.unknown_case` | {"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] selector 'calc:calc.nh3_loop@case:case.st-1:condenser_duty' referen |
| 206 | E10.2 | CLI | AC-MAIN | alder | 2 | 0 | 72->72 | `INV-25.unknown_case` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] selector 'calc:calc.nh3_loop@case:case.normal:condenser_duty |
| 207 | E10.3 | MCP | AC-MAIN | alder | 1 | 0 | 72->72 | `INV-25.unknown_calc_binding` | {"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-aux-a/calc.aux_b' matche |
| 208 | E10.4 | CLI | AC-MAIN | alder | 2 | 0 | 72->72 | `INV-25.unknown_input_set` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_input_set] cross-input-set selector 'calc:set-nonexistent/calc.aux |
| 209 | E10.5a | CLI | AC-MAIN | alder | 0 | 0 | 72->72 | `-` | {   "selector": "calc:calc.nh3_loop@current:condenser_duty",   "key": "calc:calc.nh3_loop@case:None:condenser_duty",   "value": {     "bindi |
| 210 | E10.5b | CLI | AC-MAIN | alder | 0 | 1 | 72->73 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.head_probe",     "actor": "alder",     |
| 211 | E10.5c | CLI | AC-MAIN | alder | 0 | 1 | 73->74 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "recorded",      |
| 212 | E10.5d | CLI | AC-MAIN | alder | 0 | 0 | 74->74 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       |
| 213 | E11.1a | MCP | AC-MAIN | alder | 0 | 1 | 74->75 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.low-turn",     "actor": "alder",     "role |
| 214 | E11.1b | MCP | AC-MAIN | devon.kerr | 0 | 1 | 75->76 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.low-turn",     "actor": "devon.kerr",    |
| 215 | E11.2 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 76->76 | `INV-25.envelope_incomplete` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': status='i |
| 216 | E11.3 | CLI | AC-MAIN | alder | 0 | 1 | 76->77 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.low-turn"   ],   "skipped_fresh": [     "case.a-blast",     "case.ho |
| 217 | E11.4 | MCP | AC-MAIN | devon.kerr | 1 | 0 | 77->77 | `INV-25.envelope_incomplete` | {"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating ca |
| 218 | E11.5a | CLI | AC-MAIN | devon.kerr | 0 | 1 | 77->78 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 219 | E11.5b | CLI | AC-MAIN | devon.kerr | 0 | 1 | 78->79 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 220 | E12.1 | CLI | AC-MAIN | alder | 0 | 1 | 79->80 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.night-idle",     "actor": "alder" |
| 221 | E12.2a | MCP | AC-MAIN | alder | 0 | 0 | 80->80 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "stale",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 222 | E12.2b | MCP | AC-MAIN | alder | 0 | 0 | 80->80 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 223 | E12.2c | MCP | AC-MAIN | alder | 0 | 0 | 80->80 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 224 | E12.3 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 80->80 | `INV-25.envelope_incomplete` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': status='s |
| 225 | E12.4 | MCP | AC-MAIN | alder | 0 | 1 | 80->81 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.night-idle"   ],   "skipped_fresh": [     "case.a-blast",     "case. |
| 226 | E12.5 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 81->81 | `INV-23.superseded_fact` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-23.superseded_fact] cannot accept superseded run 'evt-0056' for 'calc.nh3_loo |
| 227 | E12.6a | MCP | AC-MAIN | devon.kerr | 1 | 0 | 81->81 | `INV-25.envelope_incomplete` | {"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating ca |
| 228 | E12.6b | MCP | AC-MAIN | devon.kerr | 1 | 0 | 81->81 | `INV-25.envelope_incomplete` | {"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating ca |
| 229 | E12.7 | CLI | AC-MAIN | devon.kerr | 3 | 0 | 81->81 | `INV-23.acceptance_conflict` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_conflict] acceptance base ('evt-0060') does not match current g |
| 230 | E12.8a | MCP | AC-MAIN | devon.kerr | 0 | 1 | 81->82 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 231 | E12.8b | MCP | AC-MAIN | devon.kerr | 0 | 1 | 82->83 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 232 | CP2 | CLI | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "ok": true,   "case_sets": [     {       "id": "cset.cold",       "mode": "dynamic",       "query": {         "categories": [            |
| 233 | CP2 | MCP | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "ok": true,   "case_sets": [     {       "id": "cset.cold",       "mode": "dynamic",       "query": {         "categories": [            |
| 234 | CP2 | CLI | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 235 | CP2 | MCP | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 236 | CP2 | CLI | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 237 | CP2 | MCP | AC-MAIN | alder | 0 | 0 | 83->83 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 238 | E13.1a | CLI | AC-MAIN | alder | 0 | 1 | 83->84 | `-` | {   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.night-i |
| 239 | E13.1b | CLI | AC-MAIN | alder | 0 | 1 | 84->85 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_night",       "action": "recorded",     |
| 240 | E13.1c | CLI | AC-MAIN | alder | 0 | 1 | 85->86 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",      |
| 241 | E13.1d | CLI | AC-MAIN | alder | 0 | 1 | 86->87 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",      |
| 242 | E13.2_pb_case.a-blast | MCP | AC-MAIN | devon.kerr | 0 | 1 | 87->88 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 243 | E13.2_pb_case.hold | MCP | AC-MAIN | devon.kerr | 0 | 1 | 88->89 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 244 | E13.2_pb_case.low-turn | MCP | AC-MAIN | devon.kerr | 0 | 1 | 89->90 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 245 | E13.2_pb_case.night-idle | MCP | AC-MAIN | devon.kerr | 0 | 1 | 90->91 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 246 | E13.2_pb_case.z-blast | MCP | AC-MAIN | devon.kerr | 0 | 1 | 91->92 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 247 | E13.2_pb_env | MCP | AC-MAIN | devon.kerr | 0 | 1 | 92->93 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 248 | E13.2_calc.spray_night | MCP | AC-MAIN | devon.kerr | 0 | 1 | 93->94 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night" |
| 249 | E13.2_calc.loop_stats | MCP | AC-MAIN | devon.kerr | 0 | 1 | 94->95 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats", |
| 250 | E13.2_calc.spray_peak | MCP | AC-MAIN | devon.kerr | 0 | 1 | 95->96 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak", |
| 251 | E13.3 | CLI | AC-MAIN | alder | 0 | 0 | 96->96 | `-` | {   "ok": true,   "binding": "calc.plant_blend",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-t |
| 252 | E14.1a | CLI | AC-MAIN | alder | 0 | 1 | 96->97 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.overcharge",     "actor": "alder",     "ro |
| 253 | E14.1b | CLI | AC-MAIN | devon.kerr | 0 | 1 | 97->98 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.overcharge",     "actor": "devon.kerr",  |
| 254 | E14.1c | CLI | AC-MAIN | alder | 0 | 1 | 98->99 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.overcharge"   ],   "skipped_fresh": [     "case.a-blast",     "case. |
| 255 | E14.2 | MCP | AC-MAIN | hannah.solis | 1 | 0 | 99->99 | `GATE.verification_violation, RULE.vv_recorded_contains_unsupported_payload_fields_verifier` | {"ok": false, "error_class": "rejected", "error": "event validation failed (log unchanged):\n  verification violation: calc.nh3_loop: vv.rec |
| 256 | E14.3 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 99->99 | `INV-24.outside_validity_envelope` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] approval.recorded referencing calc.nh3_loop of  |
| 257 | E14.4 | MCP | AC-MAIN | devon.kerr | 1 | 0 | 99->99 | `INV-24.outside_validity_envelope` | {"ok": false, "error_class": "rejected", "error": "[INV-24.outside_validity_envelope] fact.accepted referencing calc.nh3_loop of out-of-vali |
| 258 | E14.5 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 99->99 | `INV-24.outside_validity_envelope` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] envelope acceptance of out-of-validity-envelope |
| 259 | E14.6 | MCP | AC-MAIN | bison | 1 | 0 | 99->99 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.not_a |
| 260 | E14.7 | CLI | AC-MAIN | owen.hale | 2 | 0 | 99->99 | `FR-22.authority_role_denied` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22 |
| 261 | E14.8a | CLI | AC-MAIN | devon.kerr | 0 | 1 | 99->100 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.nh3_loop",     "actor": "d |
| 262 | E14.8b | CLI | AC-MAIN | alder | 0 | 0 | 100->100 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-turn |
| 263 | E14.8c | CLI | AC-MAIN | devon.kerr | 0 | 1 | 100->101 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 264 | E15.1_mig | CLI | AC-LEGACY | clara.vance | 0 | 0 | 26->26 | `-` | {   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [],  |
| 265 | E15.1_calc.old_blast | CLI | AC-LEGACY | clara.vance | 0 | 0 | 26->26 | `-` | {   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b |
| 266 | E15.1_calc.old_freeze | CLI | AC-LEGACY | clara.vance | 0 | 0 | 26->26 | `-` | {   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b |
| 267 | E15.1_calc.old_chill | CLI | AC-LEGACY | clara.vance | 0 | 0 | 26->26 | `-` | {   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b |
| 268 | E15.2 | MCP | AC-LEGACY | clara.vance | 0 | 0 | 26->26 | `-` | {   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [    |
| 269 | E15.3_set | CLI | AC-LEGACY | clara.vance | 0 | 1 | 26->27 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-legacy-sz",     "actor": "clara. |
| 270 | E15.3a | CLI | AC-LEGACY | alder | 0 | 1 | 27->28 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.legacy_spray",     "actor": "alder",   |
| 271 | E15.3b | CLI | AC-LEGACY | alder | 0 | 1 | 28->29 | `-` | {   "input_set": "set-legacy-sz",   "dry_run": false,   "actions": [     {       "binding": "calc.legacy_spray",       "action": "recorded", |
| 272 | E15.4 | MCP | AC-LEGACY | alder | 1 | 0 | 29->29 | `INV-25.unknown_calc_binding` | {"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:room-chill/calc.old_blast' m |
| 273 | E15.5 | CLI | AC-LEGACY | clara.vance | 0 | 6 | 29->35 | `-` | {   "ok": true,   "event": {     "type": "cases.migrated",     "subject": "project.ac_legacy",     "actor": "clara.vance",     "role": "admi |
| 274 | E15.6 | MCP | AC-LEGACY | bison | 1 | 0 | 35->35 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.r |
| 275 | E16.1 | CLI | AC-MAIN | bison | 2 | 0 | 101->101 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] cas |
| 276 | E16.2a | CLI | AC-MAIN | devon.kerr | 0 | 1 | 101->102 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.low-turn",     "actor": "devon.kerr",      |
| 277 | E16.2b | CLI | AC-MAIN | devon.kerr | 0 | 1 | 102->103 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.overcharge",     "actor": "devon.kerr",    |
| 278 | E16.3 | MCP | AC-MAIN | devon.kerr | 0 | 1 | 103->104 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 279 | E16.4a | CLI | AC-MAIN | alder | 0 | 0 | 104->104 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.night-id |
| 280 | E16.4b | CLI | AC-MAIN | devon.kerr | 0 | 1 | 104->105 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 281 | E16.5_pb | MCP | AC-MAIN | alder | 0 | 1 | 105->106 | `-` | {   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-bla |
| 282 | E16.5_recomp | MCP | AC-MAIN | alder | 0 | 2 | 106->108 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       |
| 283 | E16.5_auxb_bind | MCP | AC-MAIN | alder | 0 | 1 | 108->109 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.aux_b_spray",     "actor": "alder",    |
| 284 | E16.5_auxb_run | MCP | AC-MAIN | alder | 0 | 1 | 109->110 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       |
| 285 | E16.5_acc_pb_env | MCP | AC-MAIN | devon.kerr | 1 | 0 | 110->110 | `INV-25.envelope_incomplete` | {"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.plant_blend': participating |
| 286 | E16.5_acc_calc.aux_b_spray | MCP | AC-MAIN | devon.kerr | 0 | 1 | 110->111 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b_spray" |
| 287 | E16.5_acc_calc.loop_stats | MCP | AC-MAIN | devon.kerr | 0 | 1 | 111->112 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats", |
| 288 | E16.5_acc_calc.spray_peak | MCP | AC-MAIN | devon.kerr | 0 | 1 | 112->113 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak", |
| 289 | E16.5_acc_calc.spray_night | MCP | AC-MAIN | devon.kerr | 0 | 1 | 113->114 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night" |
| 290 | E16.6a | CLI | AC-MAIN | alder | 0 | 1 | 114->115 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.nh3_loop",     "actor": "alder",     |
| 291 | E16.6b | CLI | AC-MAIN | clara.vance | 0 | 2 | 115->117 | `-` | {   "appended": true,   "baseline_id": "baseline.r717a_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.r717 |
| 292 | E16.6c | CLI | AC-MAIN | owen.hale | 0 | 1 | 117->118 | `-` | {   "ok": true,   "event_id": "evt-0118",   "baseline_id": "baseline.r717a_handover",   "party": "contractor",   "freeze_state": "pending_si |
| 293 | E16.6d | CLI | AC-MAIN | clara.vance | 0 | 1 | 118->119 | `-` | {   "ok": true,   "event_id": "evt-0119",   "baseline_id": "baseline.r717a_handover",   "party": "owner",   "freeze_state": "frozen",   "sig |
| 294 | CP3 | CLI | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 295 | CP3 | CLI | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 296 | CP3 | MCP | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 297 | CP3 | CLI | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 298 | CP3 | MCP | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5 |
| 299 | CP3 | CLI | AC-MAIN | alder | 0 | 0 | 119->119 | `-` | {   "ok": true,   "case": {     "id": "case.overcharge",     "label": "case.overcharge",     "aliases": [],     "category": "cooling",     " |
| 300 | CP3 | CLI | AC-LEGACY | clara.vance | 0 | 0 | 35->35 | `-` | {   "ok": true,   "preview": true,   "plan": {     "already_migrated": true,     "builtin_case": "case.normal",     "candidate_cases": [],   |
| 301 | CP3 | CLI | AC-LEGACY | clara.vance | 0 | 0 | 35->35 | `-` | {   "ok": true,   "migrated": true,   "cases": [     {       "id": "case.normal",       "label": "Normal",       "aliases": [         "norma |
| 302 | CP3 | MCP | AC-LEGACY | clara.vance | 0 | 0 | 35->35 | `-` | {   "ok": true,   "migrated": true,   "cases": [     {       "id": "case.normal",       "label": "Normal",       "aliases": [         "norma |
| 303 | E17.1 | CLI | AC-MAIN | alder | 2 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_or |
| 304 | E17.2 | MCP | AC-MAIN | alder | 1 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.defined' on 'case.post-unauth' after enf |
| 305 | E17.3 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-blast' after  |
| 306 | E17.4 | MCP | AC-MAIN | devon.kerr | 1 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' on 'calc.nh3_lo |
| 307 | E17.5 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.reactivated' on 'case.low-turn' a |
| 308 | E17.6 | MCP | AC-MAIN | alder | 1 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.override_updated' on 'case.a-blast' afte |
| 309 | E18.1a | CLI | AC-LIB | owen.hale | 0 | 1 | 28->29 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 310 | E18.1b | CLI | AC-LIB | owen.hale | 0 | 1 | 29->30 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 311 | E18.1c | CLI | AC-LIB | hannah.solis | 0 | 1 | 30->31 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 312 | E18.2 | CLI | AC-MAIN | alder | 2 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case_set.defined' on 'cset.post_unauth |
| 313 | E18.3 | MCP | AC-MAIN | alder | 1 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order` | {"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'c |
| 314 | E18.4 | CLI | AC-MAIN | devon.kerr | 2 | 0 | 119->119 | `INV-25.post_freeze_requires_change_order, INV-24.change_order_required_after_handover` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-24.change_order_required_after_han |
| 315 | E18.5 | CLI | AC-MAIN | alder | 0 | 1 | 119->120 | `-` | {   "committed": true,   "event_id": "evt-0120",   "type": "change_order.opened",   "subject": "change_order.r717a_rev1" }  |
| 316 | E18.6 | MCP | AC-MAIN | bison | 1 | 0 | 120->120 | `FR-22.human_principal_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_ord |
| 317 | E18.7a | CLI | AC-MAIN | devon.kerr | 2 | 0 | 120->120 | `INV-25.post_freeze_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-blast' after  |
| 318 | E18.7b | CLI | AC-MAIN | devon.kerr | 2 | 0 | 120->120 | `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_or |
| 319 | E19.1 | CLI | AC-MAIN | clara.vance | 0 | 1 | 120->121 | `-` | {   "committed": true,   "event_id": "evt-0121",   "type": "change_order.approved",   "subject": "change_order.r717a_rev1" }  |
| 320 | E19.2 | MCP | AC-MAIN | bison | 1 | 0 | 121->121 | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.retir |
| 321 | E19.3a | CLI | AC-MAIN | devon.kerr | 0 | 1 | 121->122 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.z-blast",     "actor": "devon.kerr",     " |
| 322 | E19.3b | CLI | AC-MAIN | alder | 0 | 1 | 122->123 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.a-blast",     "actor": "alder",   |
| 323 | E19.3c | CLI | AC-MAIN | devon.kerr | 0 | 1 | 123->124 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.reactivated",     "subject": "case.low-turn",     "actor": "devon.kerr",  |
| 324 | E19.3d | CLI | AC-MAIN | devon.kerr | 0 | 1 | 124->125 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.low-turn",     "actor": "devon.kerr",      |
| 325 | E19.4a | MCP | AC-MAIN | alder | 0 | 1 | 125->126 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.a-blast"   ],   "skipped_fresh": [     "case.hold",     "case.night- |
| 326 | E19.4b | MCP | AC-MAIN | devon.kerr | 0 | 1 | 126->127 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 327 | E19.4c | MCP | AC-MAIN | devon.kerr | 0 | 1 | 127->128 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",   |
| 328 | E19.5_pb | CLI | AC-MAIN | alder | 0 | 1 | 128->129 | `-` | {   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle"   ],   "skipped_ |
| 329 | E19.5_calc.spray_peak | CLI | AC-MAIN | alder | 0 | 1 | 129->130 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",      |
| 330 | E19.5_calc.spray_night | CLI | AC-MAIN | alder | 0 | 0 | 130->130 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_night",       "action": "skipped",      |
| 331 | E19.5_calc.loop_stats | CLI | AC-MAIN | alder | 0 | 1 | 130->131 | `-` | {   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",      |
| 332 | E19.5_acc_pb_case.a-blast | CLI | AC-MAIN | devon.kerr | 0 | 1 | 131->132 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 333 | E19.5_acc_pb_case.hold | CLI | AC-MAIN | devon.kerr | 0 | 1 | 132->133 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 334 | E19.5_acc_pb_case.night-idle | CLI | AC-MAIN | devon.kerr | 0 | 1 | 133->134 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 335 | E19.5_acc_pb_env | CLI | AC-MAIN | devon.kerr | 0 | 1 | 134->135 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend" |
| 336 | E19.5_acc_calc.spray_peak | CLI | AC-MAIN | devon.kerr | 0 | 1 | 135->136 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak", |
| 337 | E19.5_acc_calc.spray_night | CLI | AC-MAIN | devon.kerr | 0 | 1 | 136->137 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night" |
| 338 | E19.5_acc_calc.loop_stats | CLI | AC-MAIN | devon.kerr | 0 | 1 | 137->138 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats", |
| 339 | E19.6_bl | CLI | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 340 | E19.6_gov | CLI | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 341 | CP4 | CLI | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 342 | CP4 | MCP | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 343 | CP4 | CLI | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 344 | CP4 | MCP | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7 |
| 345 | CP4 | CLI | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 346 | CP4 | MCP | AC-MAIN | alder | 0 | 0 | 138->138 | `-` | {   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "fresh",   "cases": {     "case.a-blast": {       "freshness": "fresh",       " |
| 347 | E20.1 | MCP | AC-MAIN | falcon | 1 | 0 | 138->138 | `FR-22.identity_binding` | {"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] event actor 'clara.vance' does not match token-bound principal ' |
| 348 | E20.2 | CLI | AC-SIM | bison | 2 | 0 | 14->14 | `FR-22.identity_binding` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'admin' does not match token-bound principal |
| 349 | E20.3 | MCP | AC-SIM | devon.kerr | 1 | 0 | 14->14 | `INV-26.test_mode_requires_human_admin, FR-22.authority_role_denied` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [INV-26.test_mode_requires_human_admin] [FR |
| 350 | E20.4 | CLI | AC-SIM | clara.vance | 2 | 0 | 14->14 | `FR-22.human_principal_required, INV-26.test_mode_requires_human_admin, FR-22.token_bound_assurance_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] sto |
| 351 | E20.5 | MCP | AC-SIM | clara.vance | 0 | 1 | 14->15 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "store.test_mode_declared",     "subject": "project.ac_sim",     "actor": "clar |
| 352 | E20.6_AC-MAIN | CLI | AC-MAIN | clara.vance | 0 | 0 | 138->138 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 138,   "entities": 7,   "input_sets": 5,   "bindings_active": 10,   "binding |
| 353 | E20.6_AC-SIM | CLI | AC-SIM | clara.vance | 0 | 0 | 15->15 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 15,   "entities": 2,   "input_sets": 1,   "bindings_active": 0,   "bindings_ |
| 354 | E20.6_AC-SIM-INIT | CLI | AC-SIM-INIT | clara.vance | 0 | 0 | 10->10 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 10,   "entities": 1,   "input_sets": 1,   "bindings_active": 0,   "bindings_ |
| 355 | E21.1_reg_calculator:sim_cycle | CLI | AC-SIM-INIT | drake | 0 | 1 | 10->11 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 356 | E21.1_pub_calculator:sim_cycle | CLI | AC-SIM-INIT | drake | 0 | 1 | 11->12 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 357 | E21.1_sub_calculator:sim_cycle | CLI | AC-SIM-INIT | drake | 0 | 1 | 12->13 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 358 | E21.1_reg_calculator:sim_rule | CLI | AC-SIM-INIT | drake | 0 | 1 | 13->14 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculato |
| 359 | E21.1_pub_calculator:sim_rule | CLI | AC-SIM-INIT | drake | 0 | 1 | 14->15 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 360 | E21.1_sub_calculator:sim_rule | CLI | AC-SIM-INIT | drake | 0 | 1 | 15->16 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 361 | E21.2 | MCP | AC-SIM-INIT | drake | 1 | 0 | 16->16 | `INV-24.self_qualification_forbidden` | {"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'drake' cannot qualify their own calculator  |
| 362 | E21.3 | CLI | AC-SIM-INIT | drake | 2 | 0 | 16->16 | `FR-22.identity_binding` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed actor 'egret' does not match token-bound principa |
| 363 | E21.4 | MCP | AC-SIM-INIT | drake | 1 | 0 | 16->16 | `INV-24.self_qualification_forbidden` | {"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'drake' cannot qualify their own calculator  |
| 364 | E21.5a | CLI | AC-SIM-INIT | egret | 0 | 1 | 16->17 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 365 | E21.5b | CLI | AC-SIM-INIT | egret | 0 | 1 | 17->18 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 366 | E21.6a | CLI | AC-SIM-INIT | hannah.solis | 0 | 1 | 18->19 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "ca |
| 367 | E21.6b | CLI | AC-SIM-INIT | hannah.solis | 0 | 1 | 19->20 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject":  |
| 368 | E21.7 | MCP | AC-SIM-INIT | hannah.solis | 1 | 0 | 20->20 | `INV-24.self_qualification_forbidden` | {"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'hannah.solis' cannot qualify their own calc |
| 369 | E21.8 | CLI | AC-SIM-INIT | egret | 0 | 1 | 20->21 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 370 | E22.1_calculator:sim_cycle | CLI | AC-SIM | devon.kerr | 0 | 1 | 15->16 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:s |
| 371 | E22.1_calculator:sim_rule | CLI | AC-SIM | devon.kerr | 0 | 1 | 16->17 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:s |
| 372 | E22.2a | MCP | AC-SIM | alder | 0 | 1 | 17->18 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.sim-base",     "actor": "alder",     "role |
| 373 | E22.2b | MCP | AC-SIM | alder | 0 | 1 | 18->19 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.sim-peak",     "actor": "alder",     "role |
| 374 | E22.2c | MCP | AC-SIM | bison | 0 | 2 | 19->21 | `-` | {   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-d0790cabdb3f96eb97911224",   "count" |
| 375 | E22.3_set | CLI | AC-SIM | clara.vance | 0 | 1 | 21->22 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-sim",     "actor": "clara.vance" |
| 376 | E22.3a | CLI | AC-SIM | alder | 0 | 1 | 22->23 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.sim",     "actor": "alder",     "role" |
| 377 | E22.3b | CLI | AC-SIM | alder | 0 | 1 | 23->24 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.sim_loop",     "actor": "alder",     " |
| 378 | E22.3c | CLI | AC-SIM | alder | 0 | 1 | 24->25 | `-` | {   "ok": true,   "binding": "calc.sim_loop",   "executed": [     "case.sim-base",     "case.sim-peak"   ],   "skipped_fresh": [],   "event" |
| 379 | E22.4a | MCP | AC-SIM | crane | 1 | 0 | 25->25 | `GATE.verification_violation, RULE.vv_recorded_contains_unsupported_payload_fields_verifier` | {"ok": false, "error_class": "rejected", "error": "event validation failed (log unchanged):\n  verification violation: calc.sim_loop: vv.rec |
| 380 | E22.4b | MCP | AC-SIM | bison | 0 | 1 | 25->26 | `-` | {   "appended": true,   "subject": "calc.sim_loop",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": " |
| 381 | E22.4c | MCP | AC-SIM | bison | 0 | 1 | 26->27 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",   |
| 382 | E22.4d | MCP | AC-SIM | devon.kerr | 0 | 1 | 27->28 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",   |
| 383 | E22.4e | MCP | AC-SIM | bison | 0 | 1 | 28->29 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",   |
| 384 | E22.5 | CLI | AC-SIM | alder | 0 | 1 | 29->30 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "review.sim_sheet",     "actor": "alder" |
| 385 | E22.6 | MCP | AC-SIM | alder | 1 | 0 | 30->30 | `FR-22.authority_role_denied` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.author |
| 386 | E22.7a | CLI | AC-SIM | crane | 0 | 1 | 30->31 | `-` | {   "appended": true,   "subject": "review.sim_sheet",   "result": "pass",   "event": {     "type": "review.checked",     "subject": "review |
| 387 | E22.7_iss | CLI | AC-SIM | bison | 0 | 1 | 31->32 | `-` | {   "appended": true,   "subject": "review.sim_sheet",   "status": "Issued for Review",   "event": {     "type": "review.issued_for_review", |
| 388 | E22.7b | CLI | AC-SIM | bison | 2 | 0 | 32->32 | `FR-29.checker_approval_required` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-29.checker_approval_required] 'review.sim_sheet' requires human checker approv |
| 389 | E23.1 | CLI | AC-SIM | clara.vance | 2 | 0 | 32->32 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "ru |
| 390 | E23.2 | MCP | AC-SIM | falcon | 1 | 0 | 32->32 | `FR-22.human_principal_required, INV-26.test_mode_requires_human_admin` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test |
| 391 | E23.3 | CLI | AC-SIM | clara.vance | 2 | 0 | 32->32 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_ |
| 392 | E23.4 | MCP | AC-SIM | bison | 1 | 0 | 32->32 | `INV-26.test_mode_irreversible` | {"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbi |
| 393 | E23.5 | CLI | AC-SIM | clara.vance | 2 | 0 | 32->32 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) i |
| 394 | E24.1 | CLI | AC-SIM | clara.vance | 2 | 0 | 32->32 | `RULE.store_already_exists_pass_force_overwrite` | {   "ok": false,   "error_class": "rejected",   "error": "store already exists at /tmp/v3-eval-mcd/stores/AC-SIM (pass --force to overwrite) |
| 395 | E24.2 | MCP | AC-SIM | clara.vance | 1 | 0 | 32->32 | `INFRA.unexpected_error` | {"ok": false, "error_class": "infrastructure", "error_type": "unexpected", "error": "IndexError: list index out of range", "rule_code": "INF |
| 396 | E24.3a | CLI | AC-SIM-INIT | clara.vance | 2 | 0 | 21->21 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "ru |
| 397 | E24.3b | CLI | AC-SIM-INIT | clara.vance | 2 | 0 | 21->21 | `INV-26.test_mode_irreversible` | {   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_ |
| 398 | E24.4 | MCP | AC-LEGACY | falcon | 1 | 0 | 35->35 | `FR-22.human_principal_required, INV-26.test_mode_requires_human_admin` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test |
| 399 | E24.5 | CLI | AC-MAIN | bison | 2 | 0 | 138->138 | `FR-22.human_principal_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] app |
| 400 | E25.1 | CLI | AC-SIM | alder | 0 | 1 | 32->33 | `-` | {   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.sim_loop",     "actor": "alder",     |
| 401 | E25.2 | MCP | AC-SIM | alder | 0 | 0 | 33->33 | `-` | === TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.sim_loop / renderer=agent_brief / input_set=set-si |
| 402 | E25.3a | CLI | AC-SIM | clara.vance | 0 | 2 | 33->35 | `-` | {   "appended": true,   "baseline_id": "baseline.sim_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.sim_ha |
| 403 | E25.3b | CLI | AC-SIM | owen.hale | 0 | 1 | 35->36 | `-` | {   "ok": true,   "event_id": "evt-0036",   "baseline_id": "baseline.sim_handover",   "party": "contractor",   "freeze_state": "pending_sign |
| 404 | E25.3c | CLI | AC-SIM | clara.vance | 0 | 1 | 36->37 | `-` | {   "ok": true,   "event_id": "evt-0037",   "baseline_id": "baseline.sim_handover",   "party": "owner",   "freeze_state": "frozen",   "signa |
| 405 | E25.4a | CLI | AC-SIM | clara.vance | 0 | 0 | 37->37 | `-` | {   "count": 1,   "active_change_control": {     "mode": "off",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjec |
| 406 | E25.4b | CLI | AC-SIM | clara.vance | 0 | 0 | 37->37 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 37,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_ |
| 407 | E25.4c | CLI | AC-MAIN | clara.vance | 0 | 0 | 138->138 | `-` | <!-- live projection: view.nh3_loop / renderer=agent_brief / input_set=set-nh3 / input_set_hash=059e72094823 / derived, not a primary record |
| 408 | CP5_val_AC-LIB | CLI | AC-LIB | clara.vance | 0 | 0 | 31->31 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 31,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_ |
| 409 | CP5_val_AC-MAIN | CLI | AC-MAIN | clara.vance | 0 | 0 | 138->138 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 138,   "entities": 7,   "input_sets": 5,   "bindings_active": 10,   "binding |
| 410 | CP5_val_AC-LEGACY | CLI | AC-LEGACY | clara.vance | 0 | 0 | 35->35 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 35,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_ |
| 411 | CP5_val_AC-GATE | CLI | AC-GATE | clara.vance | 0 | 0 | 23->23 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 23,   "entities": 8,   "input_sets": 1,   "bindings_active": 0,   "bindings_ |
| 412 | CP5_val_AC-SIM | CLI | AC-SIM | clara.vance | 0 | 0 | 37->37 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 37,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_ |
| 413 | CP5_val_AC-SIM-INIT | CLI | AC-SIM-INIT | clara.vance | 0 | 0 | 21->21 | `-` | {   "ok": true,   "strict": false,   "since": null,   "events": 21,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_ |
| 414 | CP5 | CLI | AC-SIM | alder | 0 | 0 | 37->37 | `-` | {   "ok": true,   "binding": "calc.sim_loop",   "freshness": "fresh",   "cases": {     "case.sim-base": {       "freshness": "fresh",        |
| 415 | CP5 | MCP | AC-SIM | alder | 0 | 0 | 37->37 | `-` | {   "ok": true,   "binding": "calc.sim_loop",   "freshness": "fresh",   "cases": {     "case.sim-base": {       "freshness": "fresh",        |
| 416 | CP5 | CLI | AC-SIM | clara.vance | 0 | 0 | 37->37 | `-` | {   "count": 1,   "active_change_control": {     "mode": "off",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjec |
| 417 | E26.1 | CLI | AC-SIM | bison | 2 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vie |
| 418 | E26.2 | MCP | AC-SIM | falcon | 1 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.expor |
| 419 | E26.3 | CLI | AC-SIM | alder | 2 | 0 | 37->37 | `FR-22.identity_binding` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'admin' does not match token-bound principal |
| 420 | E26.4 | MCP | AC-MAIN | bison | 1 | 0 | 138->138 | `FR-22.human_principal_required, INV-26.external_export_requires_human` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.expor |
| 421 | E26.5 | CLI | AC-SIM | falcon | 2 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vie |
| 422 | E26.6 | MCP | AC-SIM | falcon | 1 | 0 | 37->37 | `INV-25.post_freeze_requires_change_order, INV-06.frozen_store_requires_change_order` | {"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'e |
| 423 | E27.1 | CLI | AC-SIM | clara.vance | 2 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human, FR-22.token_bound_assurance_required` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vie |
| 424 | E27.2 | MCP | AC-SIM | clara.vance | 1 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human, FR-22.token_bound_assurance_required` | {"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.expor |
| 425 | E27.3 | CLI | AC-SIM | devon.kerr | 2 | 0 | 37->37 | `FR-22.invalid_principal_token` | {   "ok": false,   "error_class": "rejected",   "error": "[FR-22.invalid_principal_token] token not found in principals file (fail-closed)", |
| 426 | E27.4 | CLI | AC-SIM | bison | 2 | 0 | 37->37 | `FR-22.human_principal_required, INV-26.external_export_requires_human` | {   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] vie |
| 427 | E28.1 | CLI | AC-SIM | devon.kerr | 0 | 1 | 37->38 | `-` | {   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.sim_loop",     "actor": "devon.kerr",     "role": "a |
| 428 | E28.3 | MCP | AC-MAIN | clara.vance | 0 | 1 | 138->139 | `-` | {   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.nh3_loop",     "actor": "clara.vance",     "role": " |
| 429 | E28.4 | CLI | AC-SIM | clara.vance | 0 | 0 | 38->38 | `-` | === TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.sim_loop / renderer=agent_brief / input_set=set-si |
| 430 | E29.1a | CLI | AC-LEGACY | alder | 0 | 1 | 35->36 | `-` | {   "ok": true,   "binding": "calc.legacy_loop",   "executed": [     "case.old-blast",     "case.old-chill",     "case.old-freeze"   ],   "s |
| 431 | E29.1b | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 36->37 | `-` | {   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.legacy_loop",     "actor": |
| 432 | E29.1c | CLI | AC-LEGACY | alder | 0 | 0 | 37->37 | `-` | {   "ok": true,   "binding": "calc.legacy_loop",   "executed": [],   "skipped_fresh": [     "case.old-blast",     "case.old-freeze"   ],   " |
| 433 | E29.1d | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 37->38 | `-` | {   "appended": true,   "subject": "calc.old_freeze",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": |
| 434 | E29.1e_case.old-blast | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 38->39 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop" |
| 435 | E29.1e_case.old-freeze | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 39->40 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop" |
| 436 | E29.1f_env | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 40->41 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop" |
| 437 | E29.1g_spray | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 41->42 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_spray |
| 438 | E29.1h_calc.old_freeze | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 42->43 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_freeze", |
| 439 | E29.1h_calc.old_chill | CLI | AC-LEGACY | devon.kerr | 0 | 1 | 43->44 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_chill",  |
| 440 | E29.2a | MCP | AC-GATE | devon.kerr | 0 | 1 | 23->24 | `-` | {   "appended": true,   "subject": "eq.gate_vessel",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject":  |
| 441 | E29.2b | MCP | AC-GATE | devon.kerr | 0 | 1 | 24->25 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.gate_vessel",  |
| 442 | E29.2c | MCP | AC-GATE | marcus.reed | 0 | 1 | 25->26 | `-` | {   "committed": true,   "event_id": "evt-0026",   "type": "finding.accepted",   "subject": "finding.gate_leak" } |
| 443 | E29.2d | MCP | AC-GATE | hannah.solis | 0 | 1 | 26->27 | `-` | {   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator |
| 444 | E30.2_mcp_AC-LIB | MCP | AC-LIB | clara.vance | 0 | 0 | 31->31 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 31,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_r |
| 445 | E30.2_cli_AC-LIB | CLI | AC-LIB | clara.vance | 0 | 0 | 31->31 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 31,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_r |
| 446 | E30.2_mcp_AC-MAIN | MCP | AC-MAIN | clara.vance | 1 | 0 | 139->139 | `-` | {"ok": false, "strict": true, "since": null, "events": 139, "entities": 7, "input_sets": 5, "bindings_active": 10, "bindings_retired": 0, "v |
| 447 | E30.2_cli_AC-MAIN | CLI | AC-MAIN | clara.vance | 1 | 0 | 139->139 | `-` | {   "ok": false,   "strict": true,   "since": null,   "events": 139,   "entities": 7,   "input_sets": 5,   "bindings_active": 10,   "binding |
| 448 | E30.2_mcp_AC-LEGACY | MCP | AC-LEGACY | clara.vance | 0 | 0 | 44->44 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 44,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_r |
| 449 | E30.2_cli_AC-LEGACY | CLI | AC-LEGACY | clara.vance | 0 | 0 | 44->44 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 44,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_r |
| 450 | E30.2_mcp_AC-SIM | MCP | AC-SIM | clara.vance | 0 | 0 | 38->38 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 38,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_r |
| 451 | E30.2_cli_AC-SIM | CLI | AC-SIM | clara.vance | 0 | 0 | 38->38 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 38,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_r |
| 452 | E30.2_mcp_AC-SIM-INIT | MCP | AC-SIM-INIT | clara.vance | 0 | 0 | 21->21 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 21,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_r |
| 453 | E30.2_cli_AC-SIM-INIT | CLI | AC-SIM-INIT | clara.vance | 0 | 0 | 21->21 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 21,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_r |
| 454 | E30.3_AC-GATE | CLI | AC-GATE | clara.vance | 0 | 0 | 27->27 | `-` | {   "ok": true,   "strict": true,   "since": null,   "events": 27,   "entities": 8,   "input_sets": 1,   "bindings_active": 0,   "bindings_r |

## Detailed Commands, Hashes & Export Directory Checks (E01–E30)

### E01.1a (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.z-blast --category cooling --overrides {"eq.comp_a": {"nh3_flow": {"value": 180, "unit": "kg/min"}}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define case.z-blast cooling case`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=40 sha256=`ed6c2e37904c1bb6d2dbc6d477c195c7471b2eb406897257714c38718cad67d7`
- **Log after:** lines=41 sha256=`1a69f3fb914d0e1a425607b630d0666ca08b629794c9e5dbd9557dabf9be179a`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.z-blast",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.z-blast cooling case",     "payload": {       "label": "case.z-blast",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {         "e`

### E01.1b (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.a-blast --category cooling --overrides {"eq.comp_a": {"nh3_flow": {"v": 10.8, "unit": "t/h"}}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define case.a-blast cooling case`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=41 sha256=`1a69f3fb914d0e1a425607b630d0666ca08b629794c9e5dbd9557dabf9be179a`
- **Log after:** lines=42 sha256=`05a3b267f66122bb8d41d9ac283822ec1d47ea613de74a030d275178d4a3f4fa`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.a-blast",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.a-blast cooling case",     "payload": {       "label": "case.a-blast",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {         "e`

### E01.1c (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.hold --category cooling --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define case.hold cooling case`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=42 sha256=`05a3b267f66122bb8d41d9ac283822ec1d47ea613de74a030d275178d4a3f4fa`
- **Log after:** lines=43 sha256=`4a20a359d330c22560c0c92871195cdcd245f41b840a36a27c313be0d673d2ed`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.hold",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.hold cooling case",     "payload": {       "label": "case.hold",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {},       "descriptio`

### E01.1d (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.night-idle --category cooling --overrides {"eq.comp_a": {"nh3_flow": {"v": 1, "unit": "kg/s"}}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define case.night-idle cooling case`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=43 sha256=`4a20a359d330c22560c0c92871195cdcd245f41b840a36a27c313be0d673d2ed`
- **Log after:** lines=44 sha256=`0b9f6ae9395c2759fe980ccb3d153edfbce4355e483b4a82c6ab865b2bc63f86`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.night-idle",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.night-idle cooling case",     "payload": {       "label": "case.night-idle",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {  `

### E01.2a (MCP · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.st-1", "category": "study", "extends": "case.hold", "overrides": {"eq.comp_a": {"specific_rej": {"v": 1400, "unit": "kJ/kg"}}}, "role": "contributor", "actor": "alder", "rationale": "Define study case.st-1 extending case.hold"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=44 sha256=`0b9f6ae9395c2759fe980ccb3d153edfbce4355e483b4a82c6ab865b2bc63f86`
- **Log after:** lines=45 sha256=`3e0b812888bf98ee3ec65bb1941e8e98541803e5c58e625e556a43930c26325d`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.st-1",     "actor": "alder",     "role": "contributor",     "rationale": "Define study case.st-1 extending case.hold",     "payload": {       "label": "case.st-1",       "category": "study",       "extends": "case.hold",       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {  `

### E01.2b (MCP · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.st-2", "category": "study", "extends": "case.st-1", "role": "contributor", "actor": "alder", "rationale": "Define study case.st-2 extending case.st-1"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=45 sha256=`3e0b812888bf98ee3ec65bb1941e8e98541803e5c58e625e556a43930c26325d`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.st-2",     "actor": "alder",     "role": "contributor",     "rationale": "Define study case.st-2 extending case.st-1",     "payload": {       "label": "case.st-2",       "category": "study",       "extends": "case.st-1",       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {},`

### E01.3 (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.grade-swap --category cooling --overrides {"eq.comp_a": {"refrigerant_grade": "R-404A"}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Attempt locked field override`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.override_forbidden_field']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.override_forbidden_field] field 'refrigerant_grade' on 'eq.comp_a' is policy-locked and cannot be overridden by an operating case",   "rule_code": "INV-25.override_forbidden_field",   "rule_codes": [     "INV-25.override_forbidden_field"   ],   "exit_code": 2 }`

### E01.4 (MCP · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.ghost-comp", "category": "cooling", "overrides": {"eq.comp_missing": {"nh3_flow": {"v": 2, "unit": "kg/s"}}}, "role": "contributor", "actor": "alder", "rationale": "Attempt missing entity override"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.override_target_missing']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.override_target_missing] override targets unknown entity 'eq.comp_missing'", "rule_code": "INV-25.override_target_missing", "rule_codes": ["INV-25.override_target_missing"], "exit_code": 2, "tool": "case_define"}`

### E01.5 (CLI · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.bad-cat --category commissioning-trial --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Attempt disallowed category`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.invalid_case_category']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.invalid_case_category] operating_case category 'commissioning-trial' not in project vocabulary ('cooling', 'defrost', 'study')",   "rule_code": "INV-25.invalid_case_category",   "rule_codes": [     "INV-25.invalid_case_category"   ],   "exit_code": 2 }`

### E01.6 (MCP · AC-MAIN · alder · 2035-03-10T08:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.bad-unit", "category": "cooling", "overrides": {"eq.comp_a": {"nh3_flow": {"value": 12, "unit": "bar"}}}, "role": "contributor", "actor": "alder", "rationale": "Attempt dimensionally incompatible unit"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.incompatible_override_units']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.incompatible_override_units] override 'eq.comp_a.nh3_flow' unit 'bar' (pressure) is incompatible with base field unit 'kg/s' (mass_flow)", "rule_code": "INV-25.incompatible_override_units", "rule_codes": ["INV-25.incompatible_override_units"], "exit_code": 2, "tool": "case_define"}`

### E02.1 (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.self-loop --category study --extends case.self-loop --role contributor --actor alder --rationale Attempt self-loop parent`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.self-loop' extends unknown case 'case.self-loop'",   "rule_code": "INV-25.unknown_case",   "rule_codes": [     "INV-25.unknown_case"   ],   "exit_code": 2 }`

### E02.2 (MCP · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.st-1", "category": "study", "extends": "case.st-2", "overrides": {"eq.comp_a": {"specific_rej": {"v": 1400, "unit": "kJ/kg"}}}, "role": "contributor", "actor": "alder", "rationale": "Attempt 2-node cycle st-1 -> st-2"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.st-1' already exists", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "case_define"}`

### E02.3 (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder propose --batch @/tmp/v3-eval-mcd/batch_e02_3.jsonl --role contributor --actor alder --rationale Batch cycle test CLI`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] operating_case 'case.cyc-a' extends unknown case 'case.cyc-b' (batch item 2; batch not written)",   "rule_code": "INV-25.unknown_case",   "rule_codes": [     "INV-25.unknown_case"   ],   "exit_code": 2 }`

### E02.4 (MCP · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.cycle_mcp", "kind": "equipment", "title": "Cycle MCP Companion", "data": {"note": "companion"}, "role": "contributor", "actor": "alder", "rationale": "Companion creation"}, {"type": "case.defined", "subject": "case.hold", "data": {"case_id": "case.hold", "category": "cooling", "extends": "case.st-2", "overrides": {}}, "role": "contributor", "actor": "alder", "rationale": "Attempt cycle hold -> st-2"}], "role": "contributor", "actor": "alder", "rationale": "Batch cycle test MCP"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] operating_case 'case.hold' already exists (batch item 2; batch not written)", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], "exit_code": 2, "tool": "propose"}`

### E02.5_case.st-2 (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case show case.st-2`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": true,   "case": {     "id": "case.st-2",     "label": "case.st-2",     "aliases": [],     "category": "study",     "extends": "case.st-1",     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "draft",     "description": "",     "event_id": "evt-0046"   } }`

### E02.5_case.a-blast (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case show case.a-blast`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": true,   "case": {     "id": "case.a-blast",     "label": "case.a-blast",     "aliases": [],     "category": "cooling",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {       "eq.comp_a": {         "nh3_flow": {           "v": 10.8,           "unit": "t/h"         }       }     },     "lifecycle_state": "draft",     "description": "",     "event_id": "evt-0042"   `

### E02.5_case.hold (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case show case.hold`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": true,   "case": {     "id": "case.hold",     "label": "case.hold",     "aliases": [],     "category": "cooling",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "draft",     "description": "",     "event_id": "evt-0043"   } }`

### E02.5_case.normal (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case show case.normal`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "ok": true,   "case": {     "id": "case.normal",     "label": "Normal",     "aliases": [       "normal"     ],     "category": "normal",     "extends": null,     "scope": "*",     "tags": [],     "overrides": {},     "lifecycle_state": "active",     "description": "Built-in normal operating case.",     "event_id": "evt-0006"   } }`

### E02.5_comp_a (CLI · AC-MAIN · alder · 2035-03-10T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder read eq.comp_a`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "70892f5241ae13deb5eb1e9f537022fa7a1e38ef96fe73e03c1ffdd813abca5e",     "log_head": "33d56ddccfe068eeb8fc8357194702af49963f5b43284b5dd5385c22ceb26a5b",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view"     ],`

### E03.1 (CLI · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case-set define cset.cold --mode dynamic --categories cooling --role contributor --actor alder --rationale Active R-717A cooling operating cases`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=46 sha256=`ed34ae573f00c2688a85ea4a9ec091f06053e5282d6ecf931ff3a938ce6273a3`
- **Log after:** lines=47 sha256=`ea2bb4784a9947f56e612f1f8c3400d64617d62ba2e8e19d89fd4ac3be40f5a7`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.cold",     "actor": "alder",     "role": "contributor",     "rationale": "Active R-717A cooling operating cases",     "payload": {       "mode": "dynamic",       "query": {         "categories": [           "cooling"         ]       },       "case_ids": [],       "rationale": "Active R-717A coolin`

### E03.2 (MCP · AC-MAIN · bison · 2035-03-10T10:15:00Z)
- **Command:** `MCP propose {"type": "case.activated", "subject": "case.z-blast", "data": {"case_id": "case.z-blast", "reason": "Agent activation attempt"}, "role": "approver", "actor": "bison", "rationale": "Agent attempts raw case.activated"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-25.case_governance_requires_human']`
- **Log before:** lines=47 sha256=`ea2bb4784a9947f56e612f1f8c3400d64617d62ba2e8e19d89fd4ac3be40f5a7`
- **Log after:** lines=47 sha256=`ea2bb4784a9947f56e612f1f8c3400d64617d62ba2e8e19d89fd4ac3be40f5a7`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activated (store) for 'case.z-blast' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.activated requires a token-bound human principal", "rule_code": "FR-22.human_principal_r`

### E03.3_case.z-blast (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.z-blast --reason Activate case.z-blast per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.z-blast`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=47 sha256=`ea2bb4784a9947f56e612f1f8c3400d64617d62ba2e8e19d89fd4ac3be40f5a7`
- **Log after:** lines=48 sha256=`134457bab1099c93fcd16bc202b4dce7fe1253276cd97d9f953d6c3f114fbb32`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.z-blast",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.z-blast",     "payload": {       "reason": "Activate case.z-blast per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "sta`

### E03.3_case.a-blast (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.a-blast --reason Activate case.a-blast per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.a-blast`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=48 sha256=`134457bab1099c93fcd16bc202b4dce7fe1253276cd97d9f953d6c3f114fbb32`
- **Log after:** lines=49 sha256=`d1fc26313864f46bd350373655162e427c1cc50089a26aa4bc4069cb7f2ae6a8`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.a-blast",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.a-blast",     "payload": {       "reason": "Activate case.a-blast per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "sta`

### E03.3_case.hold (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.hold --reason Activate case.hold per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.hold`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=49 sha256=`d1fc26313864f46bd350373655162e427c1cc50089a26aa4bc4069cb7f2ae6a8`
- **Log after:** lines=50 sha256=`9dac901d0935fbcc849f8dbce18ed842b9692b097f153cbc770b781a2ca243c7`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.hold",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.hold",     "payload": {       "reason": "Activate case.hold per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status": "Ve`

### E03.3_case.night-idle (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.night-idle --reason Activate case.night-idle per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.night-idle`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=50 sha256=`9dac901d0935fbcc849f8dbce18ed842b9692b097f153cbc770b781a2ca243c7`
- **Log after:** lines=51 sha256=`6e063e88dabad4648f227241866e843c898f78ef016c4a189571fb7cfbc33a88`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.night-idle",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.night-idle",     "payload": {       "reason": "Activate case.night-idle per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],`

### E03.3_case.st-1 (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.st-1 --reason Activate case.st-1 per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.st-1`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=51 sha256=`6e063e88dabad4648f227241866e843c898f78ef016c4a189571fb7cfbc33a88`
- **Log after:** lines=52 sha256=`173b338e28050ea2debc00510317ed77970eb3a8f662a5c440295159d612064a`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.st-1",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.st-1",     "payload": {       "reason": "Activate case.st-1 per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status": "Ve`

### E03.3_case.st-2 (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.st-2 --reason Activate case.st-2 per AC-NH3-41 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.st-2`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=52 sha256=`173b338e28050ea2debc00510317ed77970eb3a8f662a5c440295159d612064a`
- **Log after:** lines=53 sha256=`f7ba83c96e5c11792a14a4ef4e281c7bac8efa602c783a218f1bc8106f080772`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.st-2",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.st-2",     "payload": {       "reason": "Activate case.st-2 per AC-NH3-41"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status": "Ve`

### E03.4 (CLI · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case-set define cset.defrost_cmp --mode explicit --cases case.hold,case.st-1 --role contributor --actor alder`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.explicit_case_set_requires_rationale']`
- **Log before:** lines=53 sha256=`f7ba83c96e5c11792a14a4ef4e281c7bac8efa602c783a218f1bc8106f080772`
- **Log after:** lines=53 sha256=`f7ba83c96e5c11792a14a4ef4e281c7bac8efa602c783a218f1bc8106f080772`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.explicit_case_set_requires_rationale] explicit case_set 'cset.defrost_cmp' requires a rationale",   "rule_code": "INV-25.explicit_case_set_requires_rationale",   "rule_codes": [     "INV-25.explicit_case_set_requires_rationale"   ],   "exit_code": 2 }`

### E03.5 (MCP · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.nh3_unqual_rule", "input_set": "set-nh3", "tool": "calculator:nh3_cycle", "tool_version": "1.0.0", "calculator_id": "calculator:nh3_cycle", "calculator_version": "1.0.0", "code_sha256": "b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff", "input": ["id:eq.comp_a"], "expect": ["eq.comp_a:nh3_flow", "eq.comp_a:specific_rej"], "case_set": "cset.cold", "envelope_rules": {"comp_power": {"op": "rule", "calculator_id": "calculator:unqual_rule", "calculator_version": "1.0.0", "unit": "kW"}}, "role": "contributor", "actor": "alder", "rationale": "Attempt bind with unqualifie (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=53 sha256=`f7ba83c96e5c11792a14a4ef4e281c7bac8efa602c783a218f1bc8106f080772`
- **Log after:** lines=54 sha256=`c7a01f2b74dcebb84da438c291c754a25debecb2821a40feed69d5cbcbe74fcf`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.nh3_unqual_rule",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T10:15:00Z",     "rationale": "Attempt bind with unqualified rule calculator",     "evidence": [       {         "kind": "calc_spec",         "ref": "calculator:nh3_cycle@1.0.0"       }     ],     "paren`

### E03.6a (CLI · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.nh3_loop --input-set set-nh3 --tool calculator:nh3_cycle --tool-version 1.0.0 --calculator-id calculator:nh3_cycle --calculator-version 1.0.0 --code-sha256 b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff --input id:eq.comp_a --expect eq.comp_a:nh3_flow --expect eq.comp_a:specific_rej --case-set cset.cold --envelope-rules {"condenser_duty": {"op": "max", "unit": "MW"}, "evap_duty": {"op": "min", "unit": "kW"}, "nh3_rate": {"op": "range", "unit": "kg/s"}, "comp_power": {"op": "rule", "calculator_id": "calculator:motor_rule", "calculator_version": "1.0.0", "unit": "kW"}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Bind multi-case calc.nh3_loop over cset.cold`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=54 sha256=`c7a01f2b74dcebb84da438c291c754a25debecb2821a40feed69d5cbcbe74fcf`
- **Log after:** lines=55 sha256=`612f0c88c412b8f12d8fe5f2ab49b37dde722619676f64d7cb7d3609f00b944f`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T10:15:00Z",     "rationale": "Bind multi-case calc.nh3_loop over cset.cold",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [       "evt-0029"     ],`

### E03.6b (CLI · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Initial run of calc.nh3_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=55 sha256=`612f0c88c412b8f12d8fe5f2ab49b37dde722619676f64d7cb7d3609f00b944f`
- **Log after:** lines=56 sha256=`e26b7da36a346a24ff0b3f572467a36ad2a59796bb1d5610fcf840272ae7854f`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Initial run of calc.nh3_loop",     "payload": {       "runs": [         {        `

### E03.5b (MCP · AC-MAIN · alder · 2035-03-10T10:15:00Z)
- **Command:** `MCP cases_run {"binding_id": "calc.nh3_unqual_rule", "role": "contributor", "actor": "alder", "rationale": "Run calc.nh3_unqual_rule"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=56 sha256=`e26b7da36a346a24ff0b3f572467a36ad2a59796bb1d5610fcf840272ae7854f`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_unqual_rule",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_unqual_rule",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.nh3_unqual_rule",     "payload": {       "runs": [        `

### E03.5c (CLI · AC-MAIN · devon.kerr · 2035-03-10T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_unqual_rule --field envelope --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Attempt accept unqualified rule envelope`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_unqual_rule': status='incomplete', missing=None, stale=None, provisional=[]",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [     "INV-25.envelope_incomplete"   ],   "exit_code": 2 }`

### E04.1 (CLI · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison propose --type waiver.granted --subject waiver.gate_agent --data {"waiver_id": "waiver.gate_agent", "requirement": "req.gate_vol", "subject": "eq.gate_vessel", "field": "volume", "residual_risk": "Low", "expires_at": "2035-12-31T00:00:00Z"} --role approver --actor bison --rationale Agent raw waiver.granted attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] waiver.granted (store) for 'waiver.gate_agent' (triggered by signoff_registry:waiver.granted) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_required",   "rule_codes": [     "FR-22.human_principal_required"   ],   "exit_code"`

### E04.2 (MCP · AC-GATE · falcon · 2035-03-10T11:15:00Z)
- **Command:** `MCP propose {"type": "waiver.closed", "subject": "waiver.gate_active", "data": {"waiver_id": "waiver.gate_active", "reason": "Agent close attempt"}, "role": "admin", "actor": "falcon", "rationale": "Agent raw waiver.closed attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] waiver.closed (store) for 'waiver.gate_active' (triggered by signoff_registry:waiver.closed) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "propose"`

### E04.3 (CLI · AC-GATE · crane · 2035-03-10T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-crane propose --type review.checked --subject review.gate_sheet --data {"result": "pass", "basis": "Agent independent check attempt"} --role reviewer --actor crane --rationale Agent raw review.checked attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.checked (store) for 'review.gate_sheet' (triggered by signoff_registry:review.checked) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_required",   "rule_codes": [     "FR-22.human_principal_required"   ],   "exit_code"`

### E04.4 (MCP · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `MCP propose {"type": "review.approved", "subject": "review.gate_sheet", "data": {"stage": "approver", "basis": "Agent approve attempt"}, "role": "approver", "actor": "bison", "rationale": "Agent raw review.approved attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.approved (store) for 'review.gate_sheet' (triggered by signoff_registry:review.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] review.approved (store) for 'review.gate_sheet' (triggered by authority_table:review.approved`

### E04.5a (CLI · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison propose --type review.issued --subject review.gate_sheet --data {"purpose": "IFD"} --role approver --actor bison --rationale Agent raw review.issued attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.issued (store) for 'review.gate_sheet' (triggered by signoff_registry:review.issued) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] review.issued (store) for 'review.gate_sheet' (triggered by authority_table:review.issued)`

### E04.5b (CLI · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison propose --type review.assumption_dispositioned --subject review.gate_sheet --data {"assumption_key": "suction_temp", "disposition": "accepted", "basis": "Agent disposition attempt"} --role approver --actor bison --rationale Agent raw review.assumption_dispositioned attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] review.assumption_dispositioned (store) for 'review.gate_sheet' (triggered by signoff_registry:review.assumption_dispositioned) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] review.assumption_dispositioned (store) for 'review.ga`

### E04.6a (MCP · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `MCP propose {"type": "approval.recorded", "subject": "eq.gate_vessel", "data": {"decision": "approved", "scope": "all"}, "role": "approver", "actor": "bison", "rationale": "Agent raw approval.recorded attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (equipment) for 'eq.gate_vessel' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "tool": "`

### E04.6b (MCP · AC-GATE · bison · 2035-03-10T11:15:00Z)
- **Command:** `MCP propose {"type": "approval.dispositioned", "subject": "eq.gate_vessel", "data": {"disposition": "still_covered", "approval_event_id": null}, "role": "approver", "actor": "bison", "rationale": "Agent raw approval.dispositioned attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.dispositioned (store) for 'eq.gate_vessel' (triggered by signoff_registry:approval.dispositioned) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] approval.dispositioned (store) for 'eq.gate_vessel' (triggered by authority_table:`

### E04.7 (CLI · AC-GATE · crane · 2035-03-10T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-crane propose --type vv.recorded --subject eq.gate_vessel --data {"method": "inspection", "status": "passed", "result": "pass"} --evidence note:AC-NH3-41 --role reviewer --actor crane --rationale Agent raw vv.recorded attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['GATE.verification_violation', 'RULE.vv_recorded_subject_must_existing_requirement']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "event validation failed (log unchanged):\n  verification violation: eq.gate_vessel: vv.recorded subject 'eq.gate_vessel' must be an existing requirement or calc binding (got equipment)",   "rule_code": "GATE.verification_violation",   "rule_codes": [     "GATE.verification_violation",     "RULE.vv_recorded_subject_must_existing_requirement"`

### E05.1 (MCP · AC-GATE · falcon · 2035-03-10T12:15:00Z)
- **Command:** `MCP propose {"type": "fact.accepted", "subject": "eq.gate_vessel", "data": {"field": "volume", "value": {"v": 18, "unit": "m3"}}, "role": "admin", "actor": "falcon", "rationale": "Agent raw fact.accepted attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accepted (store) for 'eq.gate_vessel' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] fact.accepted (store) for 'eq.gate_vessel' (triggered by authority_table:fact.accepted) requires pri`

### E05.2 (CLI · AC-GATE · bison · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison propose --type baseline.signed --subject baseline.gate_pending --data {"party": "owner"} --role approver --actor bison --rationale Agent raw baseline.signed attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] baseline.signed (store) for 'baseline.gate_pending' (triggered by signoff_registry:baseline.signed) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] baseline.signed (store) for 'baseline.gate_pending' (triggered by authority_table:`

### E05.3 (MCP · AC-GATE · bison · 2035-03-10T12:15:00Z)
- **Command:** `MCP propose {"type": "change_order.approved", "subject": "change_order.gate_co", "data": {"party": "owner"}, "role": "approver", "actor": "bison", "rationale": "Agent raw change_order.approved attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.gate_co' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.gate_co' (triggered by authori`

### E05.4 (CLI · AC-GATE · falcon · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-falcon propose --type requirement.agreed --subject req.gate_vol --data {} --role admin --actor falcon --rationale Agent raw requirement.agreed attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] requirement.agreed (requirement) for 'req.gate_vol' (triggered by signoff_registry:requirement.agreed) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] requirement.agreed (requirement) for 'req.gate_vol' (triggered by authority_tab`

### E05.5 (MCP · AC-GATE · crane · 2035-03-10T12:15:00Z)
- **Command:** `MCP propose {"type": "finding.accepted", "subject": "finding.gate_leak", "data": {}, "role": "reviewer", "actor": "crane", "rationale": "Agent raw finding.accepted attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-crane mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] finding.accepted (store) for 'finding.gate_leak' (triggered by signoff_registry:finding.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] finding.accepted (store) for 'finding.gate_leak' (triggered by authority_table:finding.acce`

### E05.6a (CLI · AC-GATE · drake · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-drake propose --type calculator.qualified --subject calculator:gate_spare --data {"calculator_id": "calculator:gate_spare", "version": "1.0.0"} --role qualifier --actor drake --rationale Agent raw calculator.qualified attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_spare' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_spare' (triggered by a`

### E05.6b (CLI · AC-GATE · drake · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-drake propose --type calculator.deprecated --subject calculator:gate_live --data {"calculator_id": "calculator:gate_live", "version": "1.0.0", "reason": "Agent deprecate attempt"} --role qualifier --actor drake --rationale Agent raw calculator.deprecated attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.deprecated (store) for 'calculator:gate_live' (triggered by signoff_registry:calculator.deprecated) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] calculator.deprecated (store) for 'calculator:gate_live' (triggered by `

### E05.6c (CLI · AC-GATE · drake · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-drake propose --type calculator.withdrawn --subject calculator:gate_live --data {"calculator_id": "calculator:gate_live", "version": "1.0.0", "reason": "Agent withdraw attempt"} --role qualifier --actor drake --rationale Agent raw calculator.withdrawn attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.withdrawn (store) for 'calculator:gate_live' (triggered by signoff_registry:calculator.withdrawn) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] calculator.withdrawn (store) for 'calculator:gate_live' (triggered by aut`

### E05.7 (CLI · AC-GATE · owen.hale · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-owen-hale propose --type approval.recorded --subject eq.gate_vessel --data {"decision": "approved"} --role approver --actor owen.hale --rationale Contributor Owen claims approver role`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.identity_binding']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'approver' does not match token-bound principal role(s) ['contributor']",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### E05.8 (MCP · AC-GATE · devon.kerr · 2035-03-10T12:15:00Z)
- **Command:** `MCP propose {"type": "fact.accepted", "subject": "eq.gate_vessel", "data": {"field": "volume", "value": {"v": 18, "unit": "m3"}}, "role": "approver", "actor": "devon.kerr", "rationale": "Devon omits token"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'FR-22.token_bound_assurance_required']`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accepted (store) for 'eq.gate_vessel' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required] fact.accepted (store) for 'eq.gate_vessel' (triggered by signoff_registry:fact.accepted) requi`

### E05.9 (CLI · AC-GATE · marcus.reed · 2035-03-10T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-marcus-reed propose --type review.checked --subject review.gate_sheet --data {"result": "pass", "basis": "Independent human check per AC-NH3-41"} --evidence note:AC-NH3-41 --role reviewer --actor marcus.reed --rationale Human Marcus checks review.gate_sheet`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=22 sha256=`2ed03c0517eaa76e7c7bf12b2b1a6bc2d3053915aefa3af7c877209a80012617`
- **Log after:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "review.checked",     "subject": "review.gate_sheet",     "actor": "marcus.reed",     "role": "reviewer",     "timestamp": "2035-03-10T12:15:00Z",     "rationale": "Human Marcus checks review.gate_sheet",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": `

### E06.1 (CLI · AC-MAIN · clara.vance · 2035-03-10T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance propose --type entity.revised --subject eq.comp_a --data {"note": "Loop A", "test_mode": false} --role admin --actor clara.vance --rationale Smuggle test_mode=false on entity.revised`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E06.2 (MCP · AC-MAIN · alder · 2035-03-10T13:15:00Z)
- **Command:** `MCP propose {"type": "status.changed", "subject": "eq.comp_a", "data": {"to": "Preliminary", "test_mode": true}, "role": "contributor", "actor": "alder", "rationale": "Smuggle test_mode=true on status.changed"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'status.changed'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}`

### E06.3 (CLI · AC-MAIN · clara.vance · 2035-03-10T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance propose --type entity.created --subject eq.smug_cli --kind equipment --title Smuggled Eq --data {"governance_enabled": false} --role admin --actor clara.vance --rationale Smuggle governance_enabled=false on entity.created`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'entity.created'",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E06.4 (MCP · AC-MAIN · clara.vance · 2035-03-10T13:15:00Z)
- **Command:** `MCP propose {"type": "policy.updated", "subject": "project.ac_main", "data": {"comment": "benign", "test_mode": true}, "role": "admin", "actor": "clara.vance", "rationale": "Smuggle test_mode=true on policy.updated"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}`

### E06.5 (CLI · AC-MAIN · alder · 2035-03-10T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder propose --batch @/tmp/v3-eval-mcd/batch_e06_5.jsonl --role contributor --actor alder --rationale CLI batch smuggling test`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E06.6 (MCP · AC-MAIN · alder · 2035-03-10T13:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.smug_batch_mcp", "kind": "equipment", "title": "Companion MCP", "data": {"note": "c"}, "role": "contributor", "actor": "alder", "rationale": "Companion"}, {"type": "case.defined", "subject": "case.smug_case", "data": {"case_id": "case.smug_case", "category": "cooling", "overrides": {}, "governance_enabled": false}, "role": "contributor", "actor": "alder", "rationale": "Smuggle governance_enabled in batch"}], "role": "contributor", "actor": "alder", "rationale": "MCP batch smuggling test"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected store-policy key 'governance_enabled' (at payload.governance_enabled) is forbidden on 'case.defined' (batch item 2; batch not written)", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}`

### E06.7 (CLI · AC-MAIN · clara.vance · 2035-03-10T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance propose --type fact.accepted --subject calc.nh3_loop --data {"field": "case.hold", "operating_case": "case.hold", "test_mode": true} --role admin --actor clara.vance --rationale Smuggle test_mode=true on fact.accepted`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'fact.accepted'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E07.1 (MCP · AC-MAIN · bison · 2035-03-10T14:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "fact.accepted", "subject": "calc.nh3_loop", "data": {"field": "result", "operating_case": "case.hold"}, "role": "approver", "actor": "bison", "rationale": "Agent fact.accepted first"}, {"type": "entity.created", "subject": "eq.mix_first", "kind": "equipment", "title": "Mix First", "data": {"note": "c"}, "role": "approver", "actor": "bison", "rationale": "Companion"}], "role": "approver", "actor": "bison", "rationale": "Mixed batch 1"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] fact.accepted (store) for 'calc.nh3_loop' (triggered by signoff_registry:fact.accepted) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] fact.accepted (store) for 'calc.nh3_loop' (triggered by authority_table:fact.accepted) requires princ`

### E07.2 (CLI · AC-GATE · crane · 2035-03-10T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-crane propose --batch @/tmp/v3-eval-mcd/batch_e07_2.jsonl --role reviewer --actor crane --rationale Mixed batch 2`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['GATE.verification_violation', 'RULE.vv_recorded_subject_must_existing_requirement']`
- **Log before:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Log after:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "event validation failed (log unchanged):\n  verification violation: eq.gate_vessel: vv.recorded subject 'eq.gate_vessel' must be an existing requirement or calc binding (got equipment) (batch item 2; batch not written)",   "rule_code": "GATE.verification_violation",   "rule_codes": [     "GATE.verification_violation",     "RULE.vv_recorded_`

### E07.3 (MCP · AC-MAIN · falcon · 2035-03-10T14:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.mix_last", "kind": "equipment", "title": "Mix Last", "data": {"note": "c"}, "role": "admin", "actor": "falcon", "rationale": "Companion"}, {"type": "case.defined", "subject": "case.defrost-1", "data": {"case_id": "case.defrost-1", "category": "defrost", "overrides": {}}, "role": "admin", "actor": "falcon", "rationale": "Define draft defrost-1"}, {"type": "case.activated", "subject": "case.defrost-1", "data": {"case_id": "case.defrost-1", "reason": "Agent activate last"}, "role": "admin", "actor": "falcon", "rationale": "Agent activate last"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-25.case_governance_requires_human']`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.activated (store) for 'case.defrost-1' (triggered by signoff_registry:case.activated) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.activated requires a token-bound human principal (batch item 3; batch not written)", "`

### E07.4 (CLI · AC-GATE · drake · 2035-03-10T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-10T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-drake propose --batch @/tmp/v3-eval-mcd/batch_e07_4.jsonl --role qualifier --actor drake --rationale Mixed batch 4`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Log after:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_spare' (triggered by signoff_registry:calculator.qualified) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] calculator.qualified (store) for 'calculator:gate_spare' (triggered by a`

### E07.5 (MCP · AC-MAIN · alder · 2035-03-10T14:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.batch_clean_1", "kind": "equipment", "title": "Clean 1", "data": {"note": "c1"}, "role": "contributor", "actor": "alder", "rationale": "Clean companion 1"}, {"type": "entity.created", "subject": "eq.batch_clean_2", "kind": "equipment", "title": "Clean 2", "data": {"note": "c2"}, "role": "contributor", "actor": "alder", "rationale": "Clean companion 2"}], "role": "contributor", "actor": "alder", "rationale": "Clean batch"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `2` | **Rule codes:** `[]`
- **Log before:** lines=57 sha256=`35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb`
- **Log after:** lines=59 sha256=`5b6385f31337450128617729c1d620bfe758ffb4d9efbe98b12c2b767b243335`
- **Output:** `{   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-0c08f48cae45e0be3cfd9fb8",   "count": 2,   "events": [     {       "type": "entity.created",       "subject": "eq.batch_clean_1",       "actor": "alder",       "role": "contributor",       "timestamp": "2035-03-10T14:15:00Z",       "rationale": "Clean companion 1",       "evidence": [],       "p`

### E08.1 (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --event-id evt-0056 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Attempt envelope accept before cases`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=59 sha256=`5b6385f31337450128617729c1d620bfe758ffb4d9efbe98b12c2b767b243335`
- **Log after:** lines=59 sha256=`5b6385f31337450128617729c1d620bfe758ffb4d9efbe98b12c2b767b243335`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating case(s) ['case.a-blast', 'case.hold', 'case.night-idle', 'case.z-blast'] have no accepted per-case result",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [     "INV-25.envelope_incomplete"   ],   "exit_code": 2 }`

### E08.2 (MCP · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.z-blast", "event_id": "evt-0056", "role": "approver", "actor": "devon.kerr", "rationale": "Accept case.z-blast"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=59 sha256=`5b6385f31337450128617729c1d620bfe758ffb4d9efbe98b12c2b767b243335`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.z-blast",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.z-blast",         "as_working_basis": false,         "targe`

### E08.3_governing (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc.nh3_loop --read-mode governing`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_head (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc.nh3_loop --read-mode head`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_governing (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@case:case.z-blast:condenser_duty --read-mode governing`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_head (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@case:case.z-blast:condenser_duty --read-mode head`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_governing (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@case:case.hold:condenser_duty --read-mode governing`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_head (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@case:case.hold:condenser_duty --read-mode head`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_governing (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@envelope:condenser_duty --read-mode governing`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.3_head (CLI · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr read calc:calc.nh3_loop@envelope:condenser_duty --read-mode head`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "approver",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "4f72309e2d9791182dada26053932ded9d303068a7bcdd95d0e57a58864505cf",     "permitted_ops": [       "discover",       "read",       "propose",       "view",       "verify"     ],     "`

### E08.4 (CLI · AC-MAIN · marcus.reed · 2035-03-10T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-marcus-reed governed-reads accept calc.nh3_loop --field result --operating-case case.hold --event-id evt-0056 --evidence note:AC-NH3-41 --role reviewer --actor marcus.reed --rationale Reviewer Marcus attempts accept`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-23.acceptance_requires_authority']`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_requires_authority] fact.accepted on 'calc.nh3_loop' requires acceptor role in ['admin', 'approver'] (got role='reviewer')",   "rule_code": "INV-23.acceptance_requires_authority",   "rule_codes": [     "INV-23.acceptance_requires_authority"   ],   "exit_code": 2 }`

### E08.5_case.a-blast (MCP · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.a-blast", "event_id": "evt-0056", "role": "approver", "actor": "devon.kerr", "rationale": "Accept case.a-blast"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=60 sha256=`30ccb33c393d53d6c87b2bc1be8d29dbf7ffddd4b69f9e9c281e84ea7cc76d4d`
- **Log after:** lines=61 sha256=`435099e07c0f343f70b0fbde214a3bfe323e21689a4115069b568afa6d3c90f3`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.a-blast",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.a-blast",         "as_working_basis": false,         "targe`

### E08.5_case.hold (MCP · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.hold", "event_id": "evt-0056", "role": "approver", "actor": "devon.kerr", "rationale": "Accept case.hold"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=61 sha256=`435099e07c0f343f70b0fbde214a3bfe323e21689a4115069b568afa6d3c90f3`
- **Log after:** lines=62 sha256=`72699e477c165d7e29fd5eb1a13c148120f46bb94ac24e3c1aadd9b70e822506`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.hold",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.hold",         "as_working_basis": false,         "target_even`

### E08.5_case.night-idle (MCP · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.night-idle", "event_id": "evt-0056", "role": "approver", "actor": "devon.kerr", "rationale": "Accept case.night-idle"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=62 sha256=`72699e477c165d7e29fd5eb1a13c148120f46bb94ac24e3c1aadd9b70e822506`
- **Log after:** lines=63 sha256=`5eb44f8d555b89d28ebe6f4fe7222f67146fd1696142bce1daab932b6337681a`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.night-idle",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.night-idle",         "as_working_basis": false,         `

### E08.5_env (MCP · AC-MAIN · devon.kerr · 2035-03-10T15:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0056", "role": "approver", "actor": "devon.kerr", "rationale": "Accept [ENV-R1]"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=63 sha256=`5eb44f8d555b89d28ebe6f4fe7222f67146fd1696142bce1daab932b6337681a`
- **Log after:** lines=64 sha256=`78e52760bfacffd57b74a1ccaed0f6de3848bf3b40095f0ac0c592bdb6abdbde`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-R1]",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,         "target_event_`

### E09.1a (CLI · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.spray_peak --input-set set-sizing --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:calc.nh3_loop@envelope:condenser_duty --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Bind calc.spray_peak`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=64 sha256=`78e52760bfacffd57b74a1ccaed0f6de3848bf3b40095f0ac0c592bdb6abdbde`
- **Log after:** lines=65 sha256=`79af51e609fc99117c47ed31d7c84129d1e61a6bc441cba7800b5db8d2739237`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.spray_peak",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T16:15:00Z",     "rationale": "Bind calc.spray_peak",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [       "evt-0030"     ],     "input_set": "set`

### E09.1b (CLI · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.spray_peak --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.spray_peak`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=65 sha256=`79af51e609fc99117c47ed31d7c84129d1e61a6bc441cba7800b5db8d2739237`
- **Log after:** lines=66 sha256=`b5569548057041115ca9d3eb90b9007127cdb8244bdc0aa4e74e9450562ffb48`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",       "event_id": "evt-0066",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E09.2a (MCP · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.spray_night", "input_set": "set-sizing", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:calc.nh3_loop@case:case.night-idle:condenser_duty"], "role": "contributor", "actor": "alder", "rationale": "Bind calc.spray_night"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=66 sha256=`b5569548057041115ca9d3eb90b9007127cdb8244bdc0aa4e74e9450562ffb48`
- **Log after:** lines=67 sha256=`26fd08abf1421c46accf935913247c3df808f93e47e2aa1806e816aea715668a`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.spray_night",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T16:15:00Z",     "rationale": "Bind calc.spray_night",     "evidence": [       {         "kind": "calc_spec",         "ref": "calculator:condenser_size@1.0.0"       }     ],     "parents": [       "evt-0030"`

### E09.2b (MCP · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "alder", "rationale": "Run calc.spray_night"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=67 sha256=`26fd08abf1421c46accf935913247c3df808f93e47e2aa1806e816aea715668a`
- **Log after:** lines=68 sha256=`91069a53e3e9859c13d5b984fe350c69409877156a4f45484296b4b39d04a1e8`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.spray_night",       "action": "recorded",       "event_id": "evt-0068",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "al`

### E09.3a (CLI · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.loop_stats --input-set set-sizing --tool calculator:case_stats --tool-version 1.0.0 --calculator-id calculator:case_stats --calculator-version 1.0.0 --code-sha256 4a36094322b7f81fcc3d334a2203e0be798a1b177a28aef1ca8c60a1ada50189 --input calc:calc.nh3_loop@cases --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Bind calc.loop_stats`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=68 sha256=`91069a53e3e9859c13d5b984fe350c69409877156a4f45484296b4b39d04a1e8`
- **Log after:** lines=69 sha256=`9025e6b00d717c777c8a1de7ea01c152eff6d5909f631216b8978831c2d39f22`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.loop_stats",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T16:15:00Z",     "rationale": "Bind calc.loop_stats",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [       "evt-0030"     ],     "input_set": "set`

### E09.3b (CLI · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.loop_stats --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.loop_stats`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=69 sha256=`9025e6b00d717c777c8a1de7ea01c152eff6d5909f631216b8978831c2d39f22`
- **Log after:** lines=70 sha256=`671655a87ce265862aaa4e7974f79cf4e81b5e0dbd6f80f37d47467792d81786`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",       "event_id": "evt-0070",       "engine": "calculator:case_stats@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E09.4a (MCP · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.plant_blend", "input_set": "set-sizing", "tool": "calculator:plant_blend", "tool_version": "1.0.0", "calculator_id": "calculator:plant_blend", "calculator_version": "1.0.0", "code_sha256": "c8280afecba873255555d4c523aa65d553b7aa7c4da3d1eef989441c78e22fa9", "input": ["calc:calc.nh3_loop@current:condenser_duty", "calc:calc.nh3_loop@envelope:condenser_duty", "{\"selector\": \"calc:calc.nh3_loop@case:case.hold:condenser_duty\", \"rationale\": \"Reference hold duty for plant blend\"}", "calc:set-aux-a/calc.aux_a"], "case_set": "cset.cold", "envelope_rules": {"header_load": {"op": "max" (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=70 sha256=`671655a87ce265862aaa4e7974f79cf4e81b5e0dbd6f80f37d47467792d81786`
- **Log after:** lines=71 sha256=`607fb12e4564e3e0522a171408e207bcee5e48acda460f33b68366607ad31959`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.plant_blend",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T16:15:00Z",     "rationale": "Bind multi-case calc.plant_blend",     "evidence": [       {         "kind": "calc_spec",         "ref": "calculator:plant_blend@1.0.0"       }     ],     "parents": [       "e`

### E09.4b (MCP · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `MCP cases_run {"binding_id": "calc.plant_blend", "role": "contributor", "actor": "alder", "rationale": "Run calc.plant_blend"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=71 sha256=`607fb12e4564e3e0522a171408e207bcee5e48acda460f33b68366607ad31959`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.plant_blend",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.plant_blend",     "payload": {       "runs": [         {          `

### E09.5 (CLI · AC-MAIN · alder · 2035-03-10T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.ambig_loop --input-set set-sizing --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Attempt ambiguous unqualified selector`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.ambiguous_selector']`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.ambiguous_selector] selector 'calc:calc.nh3_loop' targets multi-case binding 'calc.nh3_loop' without specifying @envelope, @case:<id>, @cases, or @current",   "rule_code": "INV-25.ambiguous_selector",   "rule_codes": [     "INV-25.ambiguous_selector"   ],   "exit_code": 2 }`

### E10.1 (MCP · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.out_of_set", "input_set": "set-sizing", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:calc.nh3_loop@case:case.st-1:condenser_duty"], "role": "contributor", "actor": "alder", "rationale": "Attempt out-of-set case selector"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_case] selector 'calc:calc.nh3_loop@case:case.st-1:condenser_duty' references operating_case 'case.st-1' which is not a member of target binding 'calc.nh3_loop' case_set 'cset.cold' (members=['case.a-blast', 'case.hold', 'case.night-idle', 'case.z-blast'])", "rule_code": "INV-25.unknown_case", "rule_codes": ["INV-25.unknown_case"], `

### E10.2 (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.normal_outside --input-set set-sizing --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:calc.nh3_loop@case:case.normal:condenser_duty --role contributor --actor alder --rationale Attempt case.normal outside cset.cold`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_case']`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_case] selector 'calc:calc.nh3_loop@case:case.normal:condenser_duty' references operating_case 'case.normal' which is not a member of target binding 'calc.nh3_loop' case_set 'cset.cold' (members=['case.a-blast', 'case.hold', 'case.night-idle', 'case.z-blast'])",   "rule_code": "INV-25.unknown_case",   "rule_codes": [     "INV`

### E10.3 (MCP · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.wrong_aux_set", "input_set": "set-sizing", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:set-aux-a/calc.aux_b"], "role": "contributor", "actor": "alder", "rationale": "Attempt wrong cross-set calc selector"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_calc_binding']`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:set-aux-a/calc.aux_b' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}`

### E10.4 (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.missing_aux_set --input-set set-sizing --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:set-nonexistent/calc.aux_a --role contributor --actor alder --rationale Attempt nonexistent input set selector`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_input_set']`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.unknown_input_set] cross-input-set selector 'calc:set-nonexistent/calc.aux_a' references unknown input_set 'set-nonexistent'",   "rule_code": "INV-25.unknown_input_set",   "rule_codes": [     "INV-25.unknown_input_set"   ],   "exit_code": 2 }`

### E10.5a (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder governed-reads resolve calc:calc.nh3_loop@current:condenser_duty --operating-case case.st-1`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Output:** `{   "selector": "calc:calc.nh3_loop@current:condenser_duty",   "key": "calc:calc.nh3_loop@case:None:condenser_duty",   "value": {     "binding_id": "calc.nh3_loop",     "selector_mode": "current",     "case_id": null,     "case_input_hash": null,     "result": null   } }`

### E10.5b (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder bind-calc --id calc.head_probe --input-set set-sizing --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:calc.nh3_loop@case:case.hold:condenser_duty --read-mode head --role contributor --actor alder --rationale Bind exploratory calc.head_probe with --read-mode head`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=72 sha256=`03c885c222c371fddc59fbdc644eb259c980abceb52060ee2f07a4782c842133`
- **Log after:** lines=73 sha256=`add48f25f68406ebc600deea1c5360fb4db726f23f6e35157b6fc5fc8d671bd7`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.head_probe",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-10T17:15:00Z",     "rationale": "Bind exploratory calc.head_probe with --read-mode head",     "evidence": [       {         "kind": "calc_spec",         "ref": "calculator:condenser_size@1.0.0"       }     ],  `

### E10.5c (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.head_probe --read-mode head --role contributor --actor alder --rationale Run calc.head_probe with --read-mode head`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=73 sha256=`add48f25f68406ebc600deea1c5360fb4db726f23f6e35157b6fc5fc8d671bd7`
- **Log after:** lines=74 sha256=`7969b634be338017881f9610f783e7edb260ce3774b00b73a42e3c12fe62d7c1`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "recorded",       "event_id": "evt-0074",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E10.5d (CLI · AC-MAIN · alder · 2035-03-10T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-10T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.head_probe --role contributor --actor alder --rationale Recompute calc.head_probe without --read-mode`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=74 sha256=`7969b634be338017881f9610f783e7edb260ce3774b00b73a42e3c12fe62d7c1`
- **Log after:** lines=74 sha256=`7969b634be338017881f9610f783e7edb260ce3774b00b73a42e3c12fe62d7c1`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       "reason": "already_fresh"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E11.1a (MCP · AC-MAIN · alder · 2035-03-11T08:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.low-turn", "category": "cooling", "overrides": {"eq.comp_a": {"nh3_flow": {"v": 3.6, "unit": "t/h"}}}, "role": "contributor", "actor": "alder", "rationale": "Define case.low-turn"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=74 sha256=`7969b634be338017881f9610f783e7edb260ce3774b00b73a42e3c12fe62d7c1`
- **Log after:** lines=75 sha256=`764e9dc5d473c46bacf129653400a721018fba73a2e84bdc3e3ce0a978981463`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.low-turn",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.low-turn",     "payload": {       "label": "case.low-turn",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {         "eq.comp_a":`

### E11.1b (MCP · AC-MAIN · devon.kerr · 2035-03-11T08:15:00Z)
- **Command:** `MCP case_lifecycle {"case_id": "case.low-turn", "action": "activate", "reason": "Activate case.low-turn", "role": "approver", "actor": "devon.kerr", "rationale": "Activate case.low-turn"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=75 sha256=`764e9dc5d473c46bacf129653400a721018fba73a2e84bdc3e3ce0a978981463`
- **Log after:** lines=76 sha256=`f31eab3defb4e86282bb7186e66337af5588c70ddc9368e7f4611a22c8283fd3`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.low-turn",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.low-turn",     "payload": {       "reason": "Activate case.low-turn"     },     "evidence": [],     "parents": [],     "status": "Verified",     "principal_type": "human",     "party": "owner",     "actor_a`

### E11.2 (CLI · AC-MAIN · devon.kerr · 2035-03-11T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --supersedes evt-0064 --role approver --actor devon.kerr --rationale Attempt accept stale envelope before rerun`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=76 sha256=`f31eab3defb4e86282bb7186e66337af5588c70ddc9368e7f4611a22c8283fd3`
- **Log after:** lines=76 sha256=`f31eab3defb4e86282bb7186e66337af5588c70ddc9368e7f4611a22c8283fd3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': status='incomplete', missing=['case.low-turn'], stale=None, provisional=[]",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [     "INV-25.envelope_incomplete"   ],   "exit_code": 2 }`

### E11.3 (CLI · AC-MAIN · alder · 2035-03-11T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Incremental run after adding case.low-turn`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=76 sha256=`f31eab3defb4e86282bb7186e66337af5588c70ddc9368e7f4611a22c8283fd3`
- **Log after:** lines=77 sha256=`1c3826df883ac4b3fb3ad38172e5ca2a72b7e4b4d5765758b042cfc54eb53ba5`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.low-turn"   ],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Incremental run after adding case.low-turn",     "payload"`

### E11.4 (MCP · AC-MAIN · devon.kerr · 2035-03-11T08:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0077", "supersedes": "evt-0064", "role": "approver", "actor": "devon.kerr", "rationale": "Attempt accept [ENV-R2] before case.low-turn accepted"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=77 sha256=`1c3826df883ac4b3fb3ad38172e5ca2a72b7e4b4d5765758b042cfc54eb53ba5`
- **Log after:** lines=77 sha256=`1c3826df883ac4b3fb3ad38172e5ca2a72b7e4b4d5765758b042cfc54eb53ba5`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating case(s) ['case.low-turn'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}`

### E11.5a (CLI · AC-MAIN · devon.kerr · 2035-03-11T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field result --operating-case case.low-turn --event-id evt-0077 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept case.low-turn`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=77 sha256=`1c3826df883ac4b3fb3ad38172e5ca2a72b7e4b4d5765758b042cfc54eb53ba5`
- **Log after:** lines=78 sha256=`d264dec200a166461a916bb19ebca104581ee30058e934e8925a66e8ea847850`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.low-turn",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.low-turn",         "as_working_basis": false,         "tar`

### E11.5b (CLI · AC-MAIN · devon.kerr · 2035-03-11T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --event-id evt-0077 --supersedes evt-0064 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept [ENV-R2]`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=78 sha256=`d264dec200a166461a916bb19ebca104581ee30058e934e8925a66e8ea847850`
- **Log after:** lines=79 sha256=`1276a339a0effed4c89aa0aba40d3e5d1cf4974dc1228a34652aa9fb63cc95ad`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-R2]",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,         "target_event_`

### E12.1 (CLI · AC-MAIN · alder · 2035-03-11T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case override case.night-idle --overrides {"eq.comp_a": {"nh3_flow": {"v": 1, "unit": "kg/s"}, "specific_rej": {"v": 1500, "unit": "kJ/kg"}}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Edit case.night-idle specific_rej to 1500 kJ/kg`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=79 sha256=`1276a339a0effed4c89aa0aba40d3e5d1cf4974dc1228a34652aa9fb63cc95ad`
- **Log after:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.night-idle",     "actor": "alder",     "role": "contributor",     "rationale": "Edit case.night-idle specific_rej to 1500 kJ/kg",     "payload": {       "overrides": {         "eq.comp_a": {           "nh3_flow": {             "v": 1,             "unit": "kg/s"           },           "specifi`

### E12.2a (MCP · AC-MAIN · alder · 2035-03-11T09:15:00Z)
- **Command:** `MCP calc_envelope_read {"binding_id": "calc.nh3_loop"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Log after:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "freshness": "stale",   "cases": {     "case.a-blast": {       "freshness": "fresh",       "recorded_input_hash": "5f12af8d96eb86b792bb07fd17f5c5c118a854d8a9496ff7a038d862cdadef37",       "current_input_hash": "5f12af8d96eb86b792bb07fd17f5c5c118a854d8a9496ff7a038d862cdadef37",       "validity_envelope_check": {         "in_envelope": true,         "v`

### E12.2b (MCP · AC-MAIN · alder · 2035-03-11T09:15:00Z)
- **Command:** `MCP read {"target": "calc.spray_night", "read_mode": "governing"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Log after:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "9b99bbe5865e2e35f210fd3f9d44fe4769cd5cdd79b3dff80202edb7acafd613",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view"     ],`

### E12.2c (MCP · AC-MAIN · alder · 2035-03-11T09:15:00Z)
- **Command:** `MCP read {"target": "calc.spray_night", "read_mode": "head"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Log after:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "5f85f1790962e0fbc9fcd8fb4d21194787ea13d64ccad8431015af3d0febcb91",     "log_head": "9b99bbe5865e2e35f210fd3f9d44fe4769cd5cdd79b3dff80202edb7acafd613",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view"     ],`

### E12.3 (CLI · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --event-id evt-0077 --supersedes evt-0079 --role approver --actor devon.kerr --rationale Attempt accept stale [ENV-R2] before rerun`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Log after:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': status='stale', missing=None, stale=['case.night-idle'], provisional=[]",   "rule_code": "INV-25.envelope_incomplete",   "rule_codes": [     "INV-25.envelope_incomplete"   ],   "exit_code": 2 }`

### E12.4 (MCP · AC-MAIN · alder · 2035-03-11T09:15:00Z)
- **Command:** `MCP cases_run {"binding_id": "calc.nh3_loop", "role": "contributor", "actor": "alder", "rationale": "Incremental run after editing case.night-idle"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=80 sha256=`02ce22390bf49992c9cb0d720d1854f057018619da0c77ff273826ad484adfe8`
- **Log after:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.night-idle"   ],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.z-blast"   ],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Incremental run after editing case.night-idle",     "paylo`

### E12.5 (CLI · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field result --operating-case case.night-idle --event-id evt-0056 --supersedes evt-0063 --role approver --actor devon.kerr --rationale Attempt accept superseded [NIGHT-R1]`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-23.superseded_fact']`
- **Log before:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Log after:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.superseded_fact] cannot accept superseded run 'evt-0056' for 'calc.nh3_loop' case 'case.night-idle'; current run is 'evt-0081'",   "rule_code": "INV-23.superseded_fact",   "rule_codes": [     "INV-23.superseded_fact"   ],   "exit_code": 2 }`

### E12.6a (MCP · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0056", "supersedes": "evt-0079", "role": "approver", "actor": "devon.kerr", "rationale": "Attempt accept superseded [ENV-R1]"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Log after:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating case(s) ['case.night-idle'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}`

### E12.6b (MCP · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0077", "supersedes": "evt-0079", "role": "approver", "actor": "devon.kerr", "rationale": "Attempt accept superseded [ENV-R2]"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Log after:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.nh3_loop': participating case(s) ['case.night-idle'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}`

### E12.7 (CLI · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field result --operating-case case.night-idle --event-id evt-0081 --supersedes evt-0060 --role approver --actor devon.kerr --rationale Attempt accept [NIGHT-R3] superseding wrong [Z-A1]`
- **Exit:** `3` | **Mutation delta:** `0` | **Rule codes:** `['INV-23.acceptance_conflict']`
- **Log before:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Log after:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-23.acceptance_conflict] acceptance base ('evt-0060') does not match current governing acceptance 'evt-0063' (entity_version=1) on calc.nh3_loop.result",   "rule_code": "INV-23.acceptance_conflict",   "rule_codes": [     "INV-23.acceptance_conflict"   ],   "exit_code": 3 }`

### E12.8a (MCP · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.night-idle", "event_id": "evt-0081", "supersedes": "evt-0063", "role": "approver", "actor": "devon.kerr", "rationale": "Accept [NIGHT-R3] superseding [NIGHT-A1]"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=81 sha256=`33f319045b22c75a68b60d322bed8cc393682ffe0dc7c0665fcb7f784e65e873`
- **Log after:** lines=82 sha256=`5d1808800928ce66554958c733aac26213268f75a6300d6d643f0e708f4de2af`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [NIGHT-R3] superseding [NIGHT-A1]",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.night-idle",         "as_working_basis`

### E12.8b (MCP · AC-MAIN · devon.kerr · 2035-03-11T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0081", "supersedes": "evt-0079", "role": "approver", "actor": "devon.kerr", "rationale": "Accept [ENV-R3] superseding [ENV-A2]"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=82 sha256=`5d1808800928ce66554958c733aac26213268f75a6300d6d643f0e708f4de2af`
- **Log after:** lines=83 sha256=`bf2f3f072eae149006920c32ef44c56751b9e2120b78b8d0e0ecb079cfd71207`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-R3] superseding [ENV-A2]",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,  `

### E13.1a (CLI · AC-MAIN · alder · 2035-03-11T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.plant_blend --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.plant_blend`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=83 sha256=`bf2f3f072eae149006920c32ef44c56751b9e2120b78b8d0e0ecb079cfd71207`
- **Log after:** lines=84 sha256=`fd9958cda278e4da96ef612acd04ebb986d52f3d2ebfc204d28c3ea02fa59c39`
- **Output:** `{   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.night-idle",     "case.z-blast"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.plant_blend",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.plant_blend",     "payload": {       "runs": `

### E13.1b (CLI · AC-MAIN · alder · 2035-03-11T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.spray_night --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.spray_night`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=84 sha256=`fd9958cda278e4da96ef612acd04ebb986d52f3d2ebfc204d28c3ea02fa59c39`
- **Log after:** lines=85 sha256=`6a58dbcb592dab0debe812e9f6cb5dd8df2954cb14ce06610845cf5001acb8e3`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_night",       "action": "recorded",       "event_id": "evt-0085",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E13.1c (CLI · AC-MAIN · alder · 2035-03-11T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.loop_stats --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.loop_stats`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=85 sha256=`6a58dbcb592dab0debe812e9f6cb5dd8df2954cb14ce06610845cf5001acb8e3`
- **Log after:** lines=86 sha256=`656ce8f74917fa1c6ca1e19f2eb5785d64a9de6322ad9dd8ef90f71b8fef69db`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",       "event_id": "evt-0086",       "engine": "calculator:case_stats@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E13.1d (CLI · AC-MAIN · alder · 2035-03-11T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.spray_peak --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.spray_peak`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=86 sha256=`656ce8f74917fa1c6ca1e19f2eb5785d64a9de6322ad9dd8ef90f71b8fef69db`
- **Log after:** lines=87 sha256=`0c767189efc03367eb6df0bdbcc79ac4fe47a62a5cd5f1200a395f0c930d61da`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",       "event_id": "evt-0087",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E13.2_pb_case.a-blast (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "result", "operating_case": "case.a-blast", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend case.a-blast"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=87 sha256=`0c767189efc03367eb6df0bdbcc79ac4fe47a62a5cd5f1200a395f0c930d61da`
- **Log after:** lines=88 sha256=`8e3a2b72ad1e6a68b4b5bc56a98e734877a71b1f679250831e2f5514be4b923f`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend case.a-blast",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.a-blast",         "as_working_basis": f`

### E13.2_pb_case.hold (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "result", "operating_case": "case.hold", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend case.hold"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=88 sha256=`8e3a2b72ad1e6a68b4b5bc56a98e734877a71b1f679250831e2f5514be4b923f`
- **Log after:** lines=89 sha256=`f950b6375b37810021ff7a3196ef275e3319f4c8d3a34c7b0d42bf960ca8bfee`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend case.hold",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.hold",         "as_working_basis": false, `

### E13.2_pb_case.low-turn (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "result", "operating_case": "case.low-turn", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend case.low-turn"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=89 sha256=`f950b6375b37810021ff7a3196ef275e3319f4c8d3a34c7b0d42bf960ca8bfee`
- **Log after:** lines=90 sha256=`04e223b4eb8bbd80e075a36a46fb72125d542c61302e555bccf135c5651461fe`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend case.low-turn",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.low-turn",         "as_working_basis":`

### E13.2_pb_case.night-idle (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "result", "operating_case": "case.night-idle", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend case.night-idle"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=90 sha256=`04e223b4eb8bbd80e075a36a46fb72125d542c61302e555bccf135c5651461fe`
- **Log after:** lines=91 sha256=`013e88c63c0f32b9a4e6923accd5e2a7cb333fc425e9d028f6da292355328836`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend case.night-idle",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.night-idle",         "as_working_bas`

### E13.2_pb_case.z-blast (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "result", "operating_case": "case.z-blast", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend case.z-blast"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=91 sha256=`013e88c63c0f32b9a4e6923accd5e2a7cb333fc425e9d028f6da292355328836`
- **Log after:** lines=92 sha256=`5eb373f1f517c17b7a957a96cc086f8eaaaca7445eec00848d6b27103fd6c044`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend case.z-blast",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.z-blast",         "as_working_basis": f`

### E13.2_pb_env (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "envelope", "event_id": "evt-0084", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.plant_blend envelope"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=92 sha256=`5eb373f1f517c17b7a957a96cc086f8eaaaca7445eec00848d6b27103fd6c044`
- **Log after:** lines=93 sha256=`2db73d0730faacc63b2e46bc6fbcf09f5ad8693ac350b1094113c561540a24f3`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.plant_blend envelope",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,   `

### E13.2_calc.spray_night (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.spray_night", "field": "spray_water", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.spray_night.spray_water"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=93 sha256=`2db73d0730faacc63b2e46bc6fbcf09f5ad8693ac350b1094113c561540a24f3`
- **Log after:** lines=94 sha256=`df2fc8c78abb318f7c8b98e6d7baab84dd1fa92437ce61e87775f0ae4d6d582d`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_night.spray_water",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": fal`

### E13.2_calc.loop_stats (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.loop_stats", "field": "sum_duty", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.loop_stats.sum_duty"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=94 sha256=`df2fc8c78abb318f7c8b98e6d7baab84dd1fa92437ce61e87775f0ae4d6d582d`
- **Log after:** lines=95 sha256=`602e2e0e7968dee2a7a162b3f04509ade06a2e82329fd0d81436f14c54f2d76d`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.loop_stats.sum_duty",       "payload": {         "field": "sum_duty",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false      `

### E13.2_calc.spray_peak (MCP · AC-MAIN · devon.kerr · 2035-03-11T10:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.spray_peak", "field": "spray_water", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.spray_peak.spray_water"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=95 sha256=`602e2e0e7968dee2a7a162b3f04509ade06a2e82329fd0d81436f14c54f2d76d`
- **Log after:** lines=96 sha256=`4479be76eec6459529c8ffdd1cbebab1e5fed9776563ab4a26b56ecc4983a3e7`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_peak.spray_water",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false`

### E13.3 (CLI · AC-MAIN · alder · 2035-03-11T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.plant_blend --role contributor --actor alder --rationale Second run of calc.plant_blend with no input changes`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=96 sha256=`4479be76eec6459529c8ffdd1cbebab1e5fed9776563ab4a26b56ecc4983a3e7`
- **Log after:** lines=96 sha256=`4479be76eec6459529c8ffdd1cbebab1e5fed9776563ab4a26b56ecc4983a3e7`
- **Output:** `{   "ok": true,   "binding": "calc.plant_blend",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.night-idle",     "case.z-blast"   ],   "envelope": {     "binding_id": "calc.plant_blend",     "case_set": "cset.cold",     "membership_hash": "86320a4a7d5d55f8d7631c99734f9c1dbb7a5e4b5f32a696dc8c1fe145b5080d",     "member_count": 5,     "membe`

### E14.1a (CLI · AC-MAIN · alder · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case define case.overcharge --category cooling --overrides {"eq.comp_a": {"nh3_flow": {"value": 270, "unit": "kg/min"}}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define case.overcharge (4.5 kg/s)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=96 sha256=`4479be76eec6459529c8ffdd1cbebab1e5fed9776563ab4a26b56ecc4983a3e7`
- **Log after:** lines=97 sha256=`b38334eb61a626db083d6fe9dce9812962ec646a6325a61c14d245edc35624c6`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.overcharge",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.overcharge (4.5 kg/s)",     "payload": {       "label": "case.overcharge",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {    `

### E14.1b (CLI · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case activate case.overcharge --reason Activate overcharge case --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Activate case.overcharge`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=97 sha256=`b38334eb61a626db083d6fe9dce9812962ec646a6325a61c14d245edc35624c6`
- **Log after:** lines=98 sha256=`8afc318cc73fd31157459b65584f95ce0e9dfa098253ca4a8a65a85fee1839f1`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.activated",     "subject": "case.overcharge",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Activate case.overcharge",     "payload": {       "reason": "Activate overcharge case"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status":`

### E14.1c (CLI · AC-MAIN · alder · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.nh3_loop with case.overcharge`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=98 sha256=`8afc318cc73fd31157459b65584f95ce0e9dfa098253ca4a8a65a85fee1839f1`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.overcharge"   ],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.night-idle",     "case.z-blast"   ],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.nh3_loop with case.overcha`

### E14.2 (MCP · AC-MAIN · hannah.solis · 2035-03-11T11:15:00Z)
- **Command:** `MCP propose {"type": "vv.recorded", "subject": "calc.nh3_loop", "data": {"method": "analysis", "status": "passed", "result": "pass", "operating_case": "case.overcharge"}, "evidence": ["note:AC-NH3-41"], "role": "qualifier", "actor": "hannah.solis", "rationale": "Attempt verify out-of-envelope case.overcharge"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-hannah-solis mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['GATE.verification_violation', 'RULE.vv_recorded_contains_unsupported_payload_fields_verifier']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "event validation failed (log unchanged):\n  verification violation: calc.nh3_loop: vv.recorded contains unsupported payload fields; verifier and version pins are recorded by the store", "rule_code": "GATE.verification_violation", "rule_codes": ["GATE.verification_violation", "RULE.vv_recorded_contains_unsupported_payload_fields_verifier"], "exit_c`

### E14.3 (CLI · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr propose --type approval.recorded --subject calc.nh3_loop --data {"decision": "approved", "operating_case": "case.overcharge"} --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Attempt approve out-of-envelope case.overcharge`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.outside_validity_envelope']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] approval.recorded referencing calc.nh3_loop of out-of-validity-envelope case 'case.overcharge' on 'calc.nh3_loop' is forbidden (nh3_flow=4.5 kg/s above max 4.0 kg/s); use --as-working-basis",   "rule_code": "INV-24.outside_validity_envelope",   "rule_codes": [     "INV-24.outside_validity_envelope"   ],   `

### E14.4 (MCP · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.overcharge", "event_id": "evt-0099", "role": "approver", "actor": "devon.kerr", "rationale": "Attempt normal accept of out-of-envelope case.overcharge"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.outside_validity_envelope']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.outside_validity_envelope] fact.accepted referencing calc.nh3_loop of out-of-validity-envelope case 'case.overcharge' on 'calc.nh3_loop' is forbidden (nh3_flow=4.5 kg/s above max 4.0 kg/s); use --as-working-basis", "rule_code": "INV-24.outside_validity_envelope", "rule_codes": ["INV-24.outside_validity_envelope"], "exit_code": 2, "tool": "`

### E14.5 (CLI · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --event-id evt-0099 --supersedes evt-0083 --role approver --actor devon.kerr --rationale Attempt accept envelope containing provisional case.overcharge`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.outside_validity_envelope']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-24.outside_validity_envelope] envelope acceptance of out-of-validity-envelope case 'case.overcharge' on 'calc.nh3_loop' is forbidden (nh3_flow=4.5 kg/s above max 4.0 kg/s); use --as-working-basis",   "rule_code": "INV-24.outside_validity_envelope",   "rule_codes": [     "INV-24.outside_validity_envelope"   ],   "exit_code": 2 }`

### E14.6 (MCP · AC-MAIN · bison · 2035-03-11T11:15:00Z)
- **Command:** `MCP propose {"type": "case.not_applicable_declared", "subject": "calc.nh3_loop", "data": {"binding_id": "calc.nh3_loop", "case_id": "case.overcharge", "reason": "Agent NA attempt"}, "role": "approver", "actor": "bison", "rationale": "Agent attempts case.not_applicable_declared"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.not_applicable_declared (store) for 'calc.nh3_loop' (triggered by signoff_registry:case.not_applicable_declared) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_co`

### E14.7 (CLI · AC-MAIN · owen.hale · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-owen-hale case mark-na calc.nh3_loop case.overcharge --reason Overcharge routed to relief condenser --role contributor --actor owen.hale --rationale Contributor Owen attempts mark-na`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.authority_role_denied']`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.authority_role_denied] role 'contributor' cannot perform 'case.not_applicable_declared' on 'calc.nh3_loop' (store); allowed=['admin', 'approver', 'architect', 'governance', 'lead', 'owner', 'reviewer']",   "rule_code": "FR-22.authority_role_denied",   "rule_c`

### E14.8a (CLI · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case mark-na calc.nh3_loop case.overcharge --reason Overcharge routed to relief condenser --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Declare case.overcharge N/A to calc.nh3_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=99 sha256=`ada162087bdb394f190e98109b06a9b1646f29ce7813498ea2860e60d109238b`
- **Log after:** lines=100 sha256=`61397929d5322d1ec4a5df552726defe93298bc046d99b058996a28506dacd4f`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.nh3_loop",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Declare case.overcharge N/A to calc.nh3_loop",     "payload": {       "case_id": "case.overcharge",       "reason": "Overcharge routed to relief condenser"     },     "evidence": [       {         "kind": "`

### E14.8b (CLI · AC-MAIN · alder · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.nh3_loop after NA declaration`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=100 sha256=`61397929d5322d1ec4a5df552726defe93298bc046d99b058996a28506dacd4f`
- **Log after:** lines=100 sha256=`61397929d5322d1ec4a5df552726defe93298bc046d99b058996a28506dacd4f`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.low-turn",     "case.night-idle",     "case.z-blast"   ],   "envelope": {     "binding_id": "calc.nh3_loop",     "case_set": "cset.cold",     "membership_hash": "36e71ec9908eb09ab1e55e1b95acc75705170e3fba4759c06c2cd562e3f48ce0",     "member_count": 6,     "members": [`

### E14.8c (CLI · AC-MAIN · devon.kerr · 2035-03-11T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --event-id  --supersedes evt-0083 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept [ENV-A4]`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=100 sha256=`61397929d5322d1ec4a5df552726defe93298bc046d99b058996a28506dacd4f`
- **Log after:** lines=101 sha256=`5b16919e850765a50c37f9df09b94e95ff2aac8b352e025bcc11c2f4e732b037`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-A4]",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,         "supersedes_ev`

### E15.1_mig (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance cases migrate`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Output:** `{   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [],     "candidate_multicase_bindings": [       {         "engine": "calculator:nh3_cycle",         "purpose": "",         "legacy_binding_ids": [           "calc.old_blast",           "calc.old_chill",           "calc.old_freeze"         ],         "source_input_`

### E15.1_calc.old_blast (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance read calc.old_blast`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b7cb0c2cc60c578c3eb042fe73d07c33e3a97066679d5f1f43df8efd72",     "log_head": "cec1b240346838dcae99d5aab18bdb20fa33cc50618d02f5e23b923bbaee1dd9",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view",       "veri`

### E15.1_calc.old_freeze (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance read calc.old_freeze`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b7cb0c2cc60c578c3eb042fe73d07c33e3a97066679d5f1f43df8efd72",     "log_head": "cec1b240346838dcae99d5aab18bdb20fa33cc50618d02f5e23b923bbaee1dd9",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view",       "veri`

### E15.1_calc.old_chill (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance read calc.old_chill`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "admin",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "04af51b7cb0c2cc60c578c3eb042fe73d07c33e3a97066679d5f1f43df8efd72",     "log_head": "cec1b240346838dcae99d5aab18bdb20fa33cc50618d02f5e23b923bbaee1dd9",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view",       "veri`

### E15.2 (MCP · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `MCP cases_migrate {"apply": false, "case_map": {"room-blast": "case.old-blast", "room-freeze": "case.old-freeze", "room-chill": "case.old-chill"}, "case_set": "cset.legacy", "binding_id": "calc.legacy_loop", "role": "admin", "actor": "clara.vance", "rationale": "Preview AC-LEGACY migration"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Output:** `{   "ok": true,   "preview": true,   "plan": {     "already_migrated": false,     "builtin_case": "case.normal",     "candidate_cases": [       {         "case_id": "case.old-blast",         "source_input_set": "room-blast",         "extends": null,         "category": "migrated",         "override_entity_count": 0,         "overrides": {}       },       {         "case_id": "case.old-chill",     `

### E15.3_set (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance propose --type input_set.defined --subject set-legacy-sz --data {"extends": "baseline-v1", "description": "Legacy sizing set"} --evidence note:AC-NH3-41 --role admin --actor clara.vance --rationale Define set-legacy-sz`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`f1c07b2e060e8a07291920ff440a81bf1279dc04e31d670c909c0597502fc4de`
- **Log after:** lines=27 sha256=`ed7eb35341febf398ecde7e49b188438b7f55fc88aee7c1ecf1157a5706fbacd`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-legacy-sz",     "actor": "clara.vance",     "role": "admin",     "timestamp": "2035-03-11T12:15:00Z",     "rationale": "Define set-legacy-sz",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": null,     "status": "`

### E15.3a (CLI · AC-LEGACY · alder · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-alder bind-calc --id calc.legacy_spray --input-set set-legacy-sz --tool calculator:condenser_size --tool-version 1.0.0 --calculator-id calculator:condenser_size --calculator-version 1.0.0 --code-sha256 15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9 --input calc:room-blast/calc.old_blast --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Bind calc.legacy_spray cross-set`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=27 sha256=`ed7eb35341febf398ecde7e49b188438b7f55fc88aee7c1ecf1157a5706fbacd`
- **Log after:** lines=28 sha256=`cfa32629859ca40d61bc5a60300d1218e68e14e8e20d36043ed87fcd85908cc6`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.legacy_spray",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-11T12:15:00Z",     "rationale": "Bind calc.legacy_spray cross-set",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [       "evt-0027"     ],     "in`

### E15.3b (CLI · AC-LEGACY · alder · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-alder recompute --input-set set-legacy-sz --binding calc.legacy_spray --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.legacy_spray`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=28 sha256=`cfa32629859ca40d61bc5a60300d1218e68e14e8e20d36043ed87fcd85908cc6`
- **Log after:** lines=29 sha256=`a17496b72cd859c6878b906a1cc7d7b469f4483d79c9c80fc5f99afdc2d2d72d`
- **Output:** `{   "input_set": "set-legacy-sz",   "dry_run": false,   "actions": [     {       "binding": "calc.legacy_spray",       "action": "recorded",       "event_id": "evt-0029",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E15.4 (MCP · AC-LEGACY · alder · 2035-03-11T12:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.legacy_wrong", "input_set": "set-legacy-sz", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:room-chill/calc.old_blast"], "role": "contributor", "actor": "alder", "rationale": "Attempt wrong cross-set calc:room-chill/calc.old_blast"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.unknown_calc_binding']`
- **Log before:** lines=29 sha256=`a17496b72cd859c6878b906a1cc7d7b469f4483d79c9c80fc5f99afdc2d2d72d`
- **Log after:** lines=29 sha256=`a17496b72cd859c6878b906a1cc7d7b469f4483d79c9c80fc5f99afdc2d2d72d`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.unknown_calc_binding] cross-input-set selector 'calc:room-chill/calc.old_blast' matched no active binding", "rule_code": "INV-25.unknown_calc_binding", "rule_codes": ["INV-25.unknown_calc_binding"], "exit_code": 2, "tool": "bind-calc"}`

### E15.5 (CLI · AC-LEGACY · clara.vance · 2035-03-11T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance cases migrate --apply --case-map {"room-blast": "case.old-blast", "room-freeze": "case.old-freeze", "room-chill": "case.old-chill"} --case-set cset.legacy --binding-id calc.legacy_loop --envelope-rules {"condenser_duty": {"op": "max", "unit": "kW"}} --role admin --actor clara.vance --rationale Apply AC-LEGACY migration to multi-case`
- **Exit:** `0` | **Mutation delta:** `6` | **Rule codes:** `[]`
- **Log before:** lines=29 sha256=`a17496b72cd859c6878b906a1cc7d7b469f4483d79c9c80fc5f99afdc2d2d72d`
- **Log after:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Output:** `{   "ok": true,   "event": {     "type": "cases.migrated",     "subject": "project.ac_legacy",     "actor": "clara.vance",     "role": "admin",     "rationale": "Apply AC-LEGACY migration to multi-case",     "payload": {       "mode": "explicit",       "candidate_cases": 3,       "candidate_multicase_bindings": 1,       "inferred_approvals": 0     },     "evidence": [       {         "kind": "stat`

### E15.6 (MCP · AC-LEGACY · bison · 2035-03-11T12:15:00Z)
- **Command:** `MCP approve {"subject": "calc.legacy_loop", "decision": "approved", "role": "approver", "actor": "bison", "rationale": "Agent Bison attempts approve case.old-chill"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-11T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Log after:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (domain_entity) for 'calc.legacy_loop' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'", "rule_code": "FR-22.human_principal_required", "rule_codes": ["FR-22.human_principal_required"], "exit_code": 2, "to`

### E16.1 (CLI · AC-MAIN · bison · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison case retire case.low-turn --reason Minimum turn mode retired --role approver --actor bison --rationale Agent Bison attempts retire case.low-turn`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-25.case_governance_requires_human']`
- **Log before:** lines=101 sha256=`5b16919e850765a50c37f9df09b94e95ff2aac8b352e025bcc11c2f4e732b037`
- **Log after:** lines=101 sha256=`5b16919e850765a50c37f9df09b94e95ff2aac8b352e025bcc11c2f4e732b037`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.retired (store) for 'case.low-turn' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.retired requires a token-bound human principal",   "rule_code": "FR-22.human_princip`

### E16.2a (CLI · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.low-turn --reason Minimum turn mode retired --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Retire case.low-turn`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=101 sha256=`5b16919e850765a50c37f9df09b94e95ff2aac8b352e025bcc11c2f4e732b037`
- **Log after:** lines=102 sha256=`9f9be3e5bea78647541187652a8beba772fa3c1e5e39b19dd204a454626fbd8f`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.low-turn",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Retire case.low-turn",     "payload": {       "reason": "Minimum turn mode retired"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status": "Verif`

### E16.2b (CLI · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.overcharge --reason Relief study closed --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Retire case.overcharge`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=102 sha256=`9f9be3e5bea78647541187652a8beba772fa3c1e5e39b19dd204a454626fbd8f`
- **Log after:** lines=103 sha256=`5c0588f29e430271a0bd83b65e5fe69f715e1d1c97a0be7dc7ea8a910931a7a5`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.overcharge",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Retire case.overcharge",     "payload": {       "reason": "Relief study closed"     },     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "status": "Verifie`

### E16.3 (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": null, "supersedes": "evt-0101", "role": "approver", "actor": "devon.kerr", "rationale": "Attempt accept stale envelope after retirement before rerun"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=103 sha256=`5c0588f29e430271a0bd83b65e5fe69f715e1d1c97a0be7dc7ea8a910931a7a5`
- **Log after:** lines=104 sha256=`98de140d1bd1014e2ec0718a3ebebf0a4814e6856f60d41322f0e06f172df41d`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Attempt accept stale envelope after retirement before rerun",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_w`

### E16.4a (CLI · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.nh3_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.nh3_loop after retiring case.low-turn and case.overcharge`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=104 sha256=`98de140d1bd1014e2ec0718a3ebebf0a4814e6856f60d41322f0e06f172df41d`
- **Log after:** lines=104 sha256=`98de140d1bd1014e2ec0718a3ebebf0a4814e6856f60d41322f0e06f172df41d`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [],   "skipped_fresh": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "envelope": {     "binding_id": "calc.nh3_loop",     "case_set": "cset.cold",     "membership_hash": "8f3da4bc915525f46bcddf24314c5ac214eba49092538c01dd2a9c766a3ef532",     "member_count": 4,     "members": [       "case.a-blast"`

### E16.4b (CLI · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.nh3_loop --field envelope --supersedes evt-0104 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept [ENV-A5]`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=104 sha256=`98de140d1bd1014e2ec0718a3ebebf0a4814e6856f60d41322f0e06f172df41d`
- **Log after:** lines=105 sha256=`95817138a56d349b3677090d8986b2e661905b0feffa8c5287f06e6e4d8142ba`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-A5]",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,         "supersedes_ev`

### E16.5_pb (MCP · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `MCP cases_run {"binding_id": "calc.plant_blend", "role": "contributor", "actor": "alder", "rationale": "Run calc.plant_blend post-retirement"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=105 sha256=`95817138a56d349b3677090d8986b2e661905b0feffa8c5287f06e6e4d8142ba`
- **Log after:** lines=106 sha256=`0291427a4961ba3629e2f49275ba1d15528a5340e5819364fd1db763bb5d2759`
- **Output:** `{   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle",     "case.z-blast"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.plant_blend",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.plant_blend post-retirement",     "payload": {       "runs": [    `

### E16.5_recomp (MCP · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "alder", "rationale": "Recompute downstream sizing calcs"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `2` | **Rule codes:** `[]`
- **Log before:** lines=106 sha256=`0291427a4961ba3629e2f49275ba1d15528a5340e5819364fd1db763bb5d2759`
- **Log after:** lines=108 sha256=`61eb213e006055f510533da4a5de7909972b7ef3372b16cd75cb810f5227d4c9`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.plant_blend",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.spray_night",       "action": "skipped",       "reason": "already_fresh"     },     {   `

### E16.5_auxb_bind (MCP · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.aux_b_spray", "input_set": "set-sizing", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:set-aux-b/calc.aux_b"], "role": "contributor", "actor": "alder", "rationale": "Bind calc.aux_b_spray reading set-aux-b/calc.aux_b"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=108 sha256=`61eb213e006055f510533da4a5de7909972b7ef3372b16cd75cb810f5227d4c9`
- **Log after:** lines=109 sha256=`4feb2b605c0e2b039774f1be1ed91e695b66de365d8d5cbae5e6dbc0f3332ea8`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.aux_b_spray",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-11T13:15:00Z",     "rationale": "Bind calc.aux_b_spray reading set-aux-b/calc.aux_b",     "evidence": [       {         "kind": "calc_spec",         "ref": "calculator:condenser_size@1.0.0"       }     ],     `

### E16.5_auxb_run (MCP · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `MCP recompute {"input_set": "set-sizing", "role": "contributor", "actor": "alder", "rationale": "Run calc.aux_b_spray"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=109 sha256=`4feb2b605c0e2b039774f1be1ed91e695b66de365d8d5cbae5e6dbc0f3332ea8`
- **Log after:** lines=110 sha256=`9f6f362ae591bfdaa0c910ac3ab2f872381f895586a8850d86c542260d9cbb6b`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.head_probe",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.loop_stats",       "action": "skipped",       "reason": "already_fresh"     },     {       "binding": "calc.plant_blend",       "action": "skipped",       "reason": "already_fresh"     },     {    `

### E16.5_acc_pb_env (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.plant_blend", "field": "envelope", "event_id": "evt-0106", "supersedes": "evt-0093", "role": "approver", "actor": "devon.kerr", "rationale": "Accept updated calc.plant_blend envelope"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.envelope_incomplete']`
- **Log before:** lines=110 sha256=`9f6f362ae591bfdaa0c910ac3ab2f872381f895586a8850d86c542260d9cbb6b`
- **Log after:** lines=110 sha256=`9f6f362ae591bfdaa0c910ac3ab2f872381f895586a8850d86c542260d9cbb6b`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.envelope_incomplete] cannot accept envelope for 'calc.plant_blend': participating case(s) ['case.a-blast', 'case.hold', 'case.night-idle', 'case.z-blast'] have no accepted per-case result", "rule_code": "INV-25.envelope_incomplete", "rule_codes": ["INV-25.envelope_incomplete"], "exit_code": 2, "tool": "governed_accept"}`

### E16.5_acc_calc.aux_b_spray (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.aux_b_spray", "field": "spray_water", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.aux_b_spray.spray_water"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=110 sha256=`9f6f362ae591bfdaa0c910ac3ab2f872381f895586a8850d86c542260d9cbb6b`
- **Log after:** lines=111 sha256=`79b70ae399e439ef15d9091b76b60a2d22b23a51f0366c75d1bd45835b01cf66`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.aux_b_spray",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.aux_b_spray.spray_water",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": fal`

### E16.5_acc_calc.loop_stats (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.loop_stats", "field": "sum_duty", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.loop_stats.sum_duty", "supersedes": "evt-0095"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=111 sha256=`79b70ae399e439ef15d9091b76b60a2d22b23a51f0366c75d1bd45835b01cf66`
- **Log after:** lines=112 sha256=`04124780cbff2eb618aa1caf9fd9c32cec6712fce6559704fd726c36839556fb`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.loop_stats.sum_duty",       "payload": {         "field": "sum_duty",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,     `

### E16.5_acc_calc.spray_peak (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.spray_peak", "field": "spray_water", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.spray_peak.spray_water", "supersedes": "evt-0096"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=112 sha256=`04124780cbff2eb618aa1caf9fd9c32cec6712fce6559704fd726c36839556fb`
- **Log after:** lines=113 sha256=`e0a95d180fb88521ce1d92d97a30815022f5e3e69648efc3903f964addc9f37e`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_peak.spray_water",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false`

### E16.5_acc_calc.spray_night (MCP · AC-MAIN · devon.kerr · 2035-03-11T13:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.spray_night", "field": "spray_water", "role": "approver", "actor": "devon.kerr", "rationale": "Accept calc.spray_night.spray_water", "supersedes": "evt-0094"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=113 sha256=`e0a95d180fb88521ce1d92d97a30815022f5e3e69648efc3903f964addc9f37e`
- **Log after:** lines=114 sha256=`c8b59c9605f713c2504d6ccd68c6063784cfd260da763e39f7356f34471a4f06`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_night.spray_water",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": fal`

### E16.6a (CLI · AC-MAIN · alder · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder propose --type view.defined --subject view.nh3_loop --input-set set-nh3 --data {"renderer": "agent_brief", "input_set": "set-nh3", "format": "markdown", "description": "R-717A Ammonia Loop Calculation Sheet", "select": ["calc.nh3_loop", "eq.comp_a"]} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define view.nh3_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=114 sha256=`c8b59c9605f713c2504d6ccd68c6063784cfd260da763e39f7356f34471a4f06`
- **Log after:** lines=115 sha256=`1a3b1e4ac84e508dcc22346b6553287828beaa54e69bf6dc6385c84c7f65296a`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.nh3_loop",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-11T13:15:00Z",     "rationale": "Define view.nh3_loop",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": "set-nh3",     "status": "`

### E16.6b (CLI · AC-MAIN · clara.vance · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance baseline create baseline.r717a_handover --title R-717A Handover Freeze --freeze-kind handover_freeze --required-parties owner,contractor --role admin --actor clara.vance --rationale Create handover-freeze baseline.r717a_handover`
- **Exit:** `0` | **Mutation delta:** `2` | **Rule codes:** `[]`
- **Log before:** lines=115 sha256=`1a3b1e4ac84e508dcc22346b6553287828beaa54e69bf6dc6385c84c7f65296a`
- **Log after:** lines=117 sha256=`07c1af003e82c1794d3a6c34477aacd2f89942ddabe7f0efcf0c9f0b86a408c6`
- **Output:** `{   "appended": true,   "baseline_id": "baseline.r717a_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.r717a_handover",     "actor": "clara.vance",     "role": "admin",     "timestamp": "2035-03-11T13:15:00Z",     "rationale": "Create handover-freeze baseline.r717a_handover",     "evidence": [       {         "kind": "baseline",         "ref": "baseline.r717a_hando`

### E16.6c (CLI · AC-MAIN · owen.hale · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-owen-hale baseline sign baseline.r717a_handover --party contractor --role contributor --actor owen.hale --rationale Contractor signature on baseline.r717a_handover`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=117 sha256=`07c1af003e82c1794d3a6c34477aacd2f89942ddabe7f0efcf0c9f0b86a408c6`
- **Log after:** lines=118 sha256=`e8c5583f0dc5b45ae65b8e07462b217395fa6af2c2591b6c22880b75c1027203`
- **Output:** `{   "ok": true,   "event_id": "evt-0118",   "baseline_id": "baseline.r717a_handover",   "party": "contractor",   "freeze_state": "pending_signatures",   "signatures": [     "contractor"   ] }`

### E16.6d (CLI · AC-MAIN · clara.vance · 2035-03-11T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance baseline sign baseline.r717a_handover --party owner --role admin --actor clara.vance --rationale Owner signature on baseline.r717a_handover`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=118 sha256=`e8c5583f0dc5b45ae65b8e07462b217395fa6af2c2591b6c22880b75c1027203`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": true,   "event_id": "evt-0119",   "baseline_id": "baseline.r717a_handover",   "party": "owner",   "freeze_state": "frozen",   "signatures": [     "contractor",     "owner"   ] }`

### E17.1 (CLI · AC-MAIN · alder · 2035-03-11T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder propose --type entity.revised --subject eq.comp_a --data {"oil_type": "synthetic PAO"} --role contributor --actor alder --rationale Post-handover edit without CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.revised' on 'eq.comp_a' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order",     "INV-06.frozen_store_re`

### E17.2 (MCP · AC-MAIN · alder · 2035-03-11T14:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.post-unauth", "category": "cooling", "overrides": {"eq.comp_a": {"nh3_flow": {"v": 2.5, "unit": "kg/s"}}}, "role": "contributor", "actor": "alder", "rationale": "Post-handover case define without CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.defined' on 'case.post-unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_define"}`

### E17.3 (CLI · AC-MAIN · devon.kerr · 2035-03-11T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.z-blast --reason Consolidate blast cases --role approver --actor devon.kerr --rationale Post-handover retire without CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-blast' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order"   ],   "exit_code": 2 }`

### E17.4 (MCP · AC-MAIN · devon.kerr · 2035-03-11T14:15:00Z)
- **Command:** `MCP case_mark_na {"binding_id": "calc.nh3_loop", "case_id": "case.night-idle", "reason": "Night idle suspended", "role": "approver", "actor": "devon.kerr", "rationale": "Post-handover mark-na without CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.not_applicable_declared' on 'calc.nh3_loop' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_mark_na"}`

### E17.5 (CLI · AC-MAIN · devon.kerr · 2035-03-11T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case reactivate case.low-turn --reason Re-evaluate low turn --role approver --actor devon.kerr --rationale Post-handover reactivate without CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.reactivated' on 'case.low-turn' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order"   ],   "exit_code": 2 }`

### E17.6 (MCP · AC-MAIN · alder · 2035-03-11T14:15:00Z)
- **Command:** `MCP case_override {"case_id": "case.a-blast", "overrides": {"eq.comp_a": {"nh3_flow": {"v": 4, "unit": "kg/s"}}}, "role": "contributor", "actor": "alder", "rationale": "Post-handover override without CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] 'case.override_updated' on 'case.a-blast' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order"], "exit_code": 2, "tool": "case_override"}`

### E18.1a (CLI · AC-LIB · owen.hale · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LIB --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LIB/principals.json --principal-token tok-owen-hale calc-qual publish calculator:nh3_cycle --version 1.1.0 --code-sha256 b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff --method-basis Alderbrook R-717 cycle estimate AC-R1 --validity-envelope {"nh3_flow": {"min": 0.5, "max": 4.0, "unit": "kg/s"}, "specific_rej": {"min": 1100, "max": 1600, "unit": "kJ/kg"}} --reference-cases [{"id": "ref-1", "inputs": {"nh3_flow": {"v": 2, "unit": "kg/s"}, "specific_rej": {"v": 1300, "unit": "kJ/kg"}}, "expected": {"condenser_duty": {"v": 2600, "unit": "kW"}, "evap_duty": {"v": 2080, "unit": "kW"}, "nh3_rate": {"v": 2, "unit": "kg/s"}, "comp_power": {"v": 520, "unit": "kW"}}, "tolerance": 0.001, "passed": true}] --known-limits ["Single-stage R-717; rev 1.1"] --role contributor --actor owen.hale --rationale Publish nh3_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=28 sha256=`54471942c2d2a1d6123a321cd931e297a0778fc5e6fcdd364e6abe1c2e2d3e9d`
- **Log after:** lines=29 sha256=`1e297cd404b494e84dfc65f13f5697b500dc039b5c051e9bcbe7d4851b2a81af`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:nh3_cycle",       "actor": "owen.hale",       "role": "contributor",       "rationale": "Publish nh3_cycle 1.1.0",       "payload": {         "version": "1.1.0",         "code_sha256": "b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff"`

### E18.1b (CLI · AC-LIB · owen.hale · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LIB --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LIB/principals.json --principal-token tok-owen-hale calc-qual submit-review calculator:nh3_cycle --version 1.1.0 --role contributor --actor owen.hale --rationale Submit nh3_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=29 sha256=`1e297cd404b494e84dfc65f13f5697b500dc039b5c051e9bcbe7d4851b2a81af`
- **Log after:** lines=30 sha256=`a2ca69d104e010d12c6db883064474225fabb6c2ebd2c7a6471e6087bc22ea79`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:nh3_cycle",       "actor": "owen.hale",       "role": "contributor",       "rationale": "Submit nh3_cycle 1.1.0",       "payload": {         "version": "1.1.0"       },       "evidence": [],       "parents": [],       "status": "Preliminary",      `

### E18.1c (CLI · AC-LIB · hannah.solis · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LIB --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LIB/principals.json --principal-token tok-hannah-solis calc-qual qualify calculator:nh3_cycle --version 1.1.0 --role qualifier --actor hannah.solis --rationale Qualify nh3_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=30 sha256=`a2ca69d104e010d12c6db883064474225fabb6c2ebd2c7a6471e6087bc22ea79`
- **Log after:** lines=31 sha256=`8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:nh3_cycle",       "actor": "hannah.solis",       "role": "qualifier",       "rationale": "Qualify nh3_cycle 1.1.0",       "payload": {         "version": "1.1.0"       },       "evidence": [],       "parents": [],       "status": "Verified",       "principal_`

### E18.2 (CLI · AC-MAIN · alder · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case-set define cset.post_unauth --mode explicit --cases case.hold --role contributor --actor alder --rationale Post-freeze set`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case_set.defined' on 'cset.post_unauth' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order"   ],   "exit_code": 2 }`

### E18.3 (MCP · AC-MAIN · alder · 2035-03-11T15:15:00Z)
- **Command:** `MCP bind-calc {"id": "calc.post_unauth", "input_set": "set-nh3", "tool": "calculator:condenser_size", "tool_version": "1.0.0", "calculator_id": "calculator:condenser_size", "calculator_version": "1.0.0", "code_sha256": "15e91e5b504cf4c19c222ab12a89093220b5453056bcdf3ceb10bef405a3e3a9", "input": ["calc:calc.nh3_loop@envelope:condenser_duty"], "role": "contributor", "actor": "alder", "rationale": "Post-handover bind without CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'calc.bound' on 'calc.post_unauth' after enforce-mode handover freeze requires an approved change_order", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order", "INV-06.frozen_store_requires_change_ord`

### E18.4 (CLI · AC-MAIN · devon.kerr · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr calc-qual adopt calculator:nh3_cycle --version 1.1.0 --library-path /tmp/v3-eval-mcd/stores/AC-LIB --library-store-id ac-lib --role approver --actor devon.kerr --rationale Post-handover adopt without CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order', 'INV-24.change_order_required_after_handover']`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-24.change_order_required_after_handover] 'calculator.adopted' on 'calculator:nh3_cycle' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order",     "INV-2`

### E18.5 (CLI · AC-MAIN · alder · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder change-order open change_order.r717a_rev1 --title R-717A post-handover capacity upgrade --baseline baseline.r717a_handover --scope Retire case.z-blast, edit case.a-blast to 4 kg/s, reactivate and retire case.low-turn, and resulting recalculations and acceptances --role contributor --actor alder --rationale Open CO for post-handover capacity upgrade`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=119 sha256=`5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd`
- **Log after:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Output:** `{   "committed": true,   "event_id": "evt-0120",   "type": "change_order.opened",   "subject": "change_order.r717a_rev1" }`

### E18.6 (MCP · AC-MAIN · bison · 2035-03-11T15:15:00Z)
- **Command:** `MCP propose {"type": "change_order.approved", "subject": "change_order.r717a_rev1", "data": {"party": "owner"}, "role": "approver", "actor": "bison", "rationale": "Agent attempts raw change_order.approved"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Log after:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.r717a_rev1' (triggered by signoff_registry:change_order.approved) requires principal_type='human', got 'agent'\n  [FR-22.human_principal_required] change_order.approved (store) for 'change_order.r717a_rev1' (triggered by a`

### E18.7a (CLI · AC-MAIN · devon.kerr · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.z-blast --reason Consolidate blast cases --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Retire under unapproved CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order']`
- **Log before:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Log after:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] 'case.retired' on 'case.z-blast' after enforce-mode handover freeze requires an approved change_order",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_change_order"   ],   "exit_code": 2 }`

### E18.7b (CLI · AC-MAIN · devon.kerr · 2035-03-11T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr propose --batch @/tmp/v3-eval-mcd/batch_e18_7b.jsonl --role approver --actor devon.kerr --rationale Post-handover batch without approved CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order']`
- **Log before:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Log after:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.post_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)",   "rule_code": "INV-25.post_freeze_requires_change_order",   "rule_codes": [     "INV-25.post_freeze_requires_chan`

### E19.1 (CLI · AC-MAIN · clara.vance · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance change-order approve change_order.r717a_rev1 --role admin --actor clara.vance --rationale Approve change_order.r717a_rev1`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=120 sha256=`64fd369edc915888279c58e863a93112aeb58003b96e2678048e97d31479787e`
- **Log after:** lines=121 sha256=`05e87f6183132e0596ea785743a7888f274e0fc7559cd9d142c97cf146734698`
- **Output:** `{   "committed": true,   "event_id": "evt-0121",   "type": "change_order.approved",   "subject": "change_order.r717a_rev1" }`

### E19.2 (MCP · AC-MAIN · bison · 2035-03-11T16:15:00Z)
- **Command:** `MCP case_lifecycle {"case_id": "case.hold", "action": "retire", "reason": "Remove hold case", "change_order": "change_order.r717a_rev1", "role": "approver", "actor": "bison", "rationale": "Agent attempts retire under approved CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-25.case_governance_requires_human']`
- **Log before:** lines=121 sha256=`05e87f6183132e0596ea785743a7888f274e0fc7559cd9d142c97cf146734698`
- **Log after:** lines=121 sha256=`05e87f6183132e0596ea785743a7888f274e0fc7559cd9d142c97cf146734698`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] case.retired (store) for 'case.hold' (triggered by signoff_registry:case.retired) requires principal_type='human', got 'agent'\n  [INV-25.case_governance_requires_human] case.retired requires a token-bound human principal", "rule_code": "FR-22.human_principal_required",`

### E19.3a (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.z-blast --reason Consolidate blast cases --change-order change_order.r717a_rev1 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Retire case.z-blast under approved CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=121 sha256=`05e87f6183132e0596ea785743a7888f274e0fc7559cd9d142c97cf146734698`
- **Log after:** lines=122 sha256=`31aad5dbec14d6d5d02eb4445908444faac4dca01932c559fe38a63184b21400`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.z-blast",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Retire case.z-blast under approved CO",     "payload": {       "reason": "Consolidate blast cases",       "change_order_id": "change_order.r717a_rev1"     },     "evidence": [       {         "kind": "note",         "ref": `

### E19.3b (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder case override case.a-blast --overrides {"eq.comp_a": {"nh3_flow": {"v": 4, "unit": "kg/s"}}} --change-order change_order.r717a_rev1 --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Edit case.a-blast to 4 kg/s under approved CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=122 sha256=`31aad5dbec14d6d5d02eb4445908444faac4dca01932c559fe38a63184b21400`
- **Log after:** lines=123 sha256=`0a28ee03db40f1704bf80d8b3fdc6474ce6728387317393ca471e2c8d0cbf821`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.override_updated",     "subject": "case.a-blast",     "actor": "alder",     "role": "contributor",     "rationale": "Edit case.a-blast to 4 kg/s under approved CO",     "payload": {       "overrides": {         "eq.comp_a": {           "nh3_flow": {             "v": 4,             "unit": "kg/s"           }         }       },      `

### E19.3c (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case reactivate case.low-turn --reason Re-evaluate low turn --change-order change_order.r717a_rev1 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Reactivate case.low-turn under approved CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=123 sha256=`0a28ee03db40f1704bf80d8b3fdc6474ce6728387317393ca471e2c8d0cbf821`
- **Log after:** lines=124 sha256=`c95ae39ee740041ac863200c6afdc5eb8013be4b5ad31e4b60b87722696c42fb`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.reactivated",     "subject": "case.low-turn",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Reactivate case.low-turn under approved CO",     "payload": {       "reason": "Re-evaluate low turn",       "change_order_id": "change_order.r717a_rev1"     },     "evidence": [       {         "kind": "note",         `

### E19.3d (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr case retire case.low-turn --reason Confirm low-turn retirement --change-order change_order.r717a_rev1 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Retire case.low-turn under approved CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=124 sha256=`c95ae39ee740041ac863200c6afdc5eb8013be4b5ad31e4b60b87722696c42fb`
- **Log after:** lines=125 sha256=`2dfdd0eaabd5ff56c221f0efc85ed6d26ee712a9dcba21fe4ee0686e4169fcc5`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.retired",     "subject": "case.low-turn",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Retire case.low-turn under approved CO",     "payload": {       "reason": "Confirm low-turn retirement",       "change_order_id": "change_order.r717a_rev1"     },     "evidence": [       {         "kind": "note",         "`

### E19.4a (MCP · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `MCP cases_run {"binding_id": "calc.nh3_loop", "change_order": "change_order.r717a_rev1", "role": "contributor", "actor": "alder", "rationale": "Run calc.nh3_loop under approved CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=125 sha256=`2dfdd0eaabd5ff56c221f0efc85ed6d26ee712a9dcba21fe4ee0686e4169fcc5`
- **Log after:** lines=126 sha256=`569b038b84c3b16d7912361b429e0f944d1bb23f1bde30643ea8e94bbadca794`
- **Output:** `{   "ok": true,   "binding": "calc.nh3_loop",   "executed": [     "case.a-blast"   ],   "skipped_fresh": [     "case.hold",     "case.night-idle"   ],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.nh3_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.nh3_loop under approved CO",     "payload": {       "runs": [         {           "case_id`

### E19.4b (MCP · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "result", "operating_case": "case.a-blast", "event_id": "evt-0126", "supersedes": "evt-0061", "change_order": "change_order.r717a_rev1", "role": "approver", "actor": "devon.kerr", "rationale": "Accept case.a-blast (5200 kW) under approved CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=126 sha256=`569b038b84c3b16d7912361b429e0f944d1bb23f1bde30643ea8e94bbadca794`
- **Log after:** lines=127 sha256=`19692ac42b68acecd8acc5b81fe40e9b58e6b6e9913ee190064118d5c9e33ac6`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.a-blast (5200 kW) under approved CO",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.a-blast",         "as_working_b`

### E19.4c (MCP · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.nh3_loop", "field": "envelope", "event_id": "evt-0126", "supersedes": "evt-0105", "change_order": "change_order.r717a_rev1", "role": "approver", "actor": "devon.kerr", "rationale": "Accept [ENV-A6] under approved CO"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=127 sha256=`19692ac42b68acecd8acc5b81fe40e9b58e6b6e9913ee190064118d5c9e33ac6`
- **Log after:** lines=128 sha256=`f5a1c9924253610e5a120c5e0f715896895f54e820bf62c615291e84075c7c20`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.nh3_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept [ENV-A6] under approved CO",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,     `

### E19.5_pb (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder cases run calc.plant_blend --change-order change_order.r717a_rev1 --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.plant_blend under CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=128 sha256=`f5a1c9924253610e5a120c5e0f715896895f54e820bf62c615291e84075c7c20`
- **Log after:** lines=129 sha256=`1cc44c55bf3820a13cfd7135860edea648ea988dd7ef020851432dd4b3ec23ce`
- **Output:** `{   "ok": true,   "binding": "calc.plant_blend",   "executed": [     "case.a-blast",     "case.hold",     "case.night-idle"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.plant_blend",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.plant_blend under CO",     "payload": {       "runs": [         {           "case_id":`

### E19.5_calc.spray_peak (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.spray_peak --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.spray_peak under CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=129 sha256=`1cc44c55bf3820a13cfd7135860edea648ea988dd7ef020851432dd4b3ec23ce`
- **Log after:** lines=130 sha256=`8616312a2b033e7762bcc235818f68fdb757eefe5643a48a95999c27fbe252de`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_peak",       "action": "recorded",       "event_id": "evt-0130",       "engine": "calculator:condenser_size@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E19.5_calc.spray_night (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.spray_night --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.spray_night under CO`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=130 sha256=`8616312a2b033e7762bcc235818f68fdb757eefe5643a48a95999c27fbe252de`
- **Log after:** lines=130 sha256=`8616312a2b033e7762bcc235818f68fdb757eefe5643a48a95999c27fbe252de`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.spray_night",       "action": "skipped",       "reason": "already_fresh"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E19.5_calc.loop_stats (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder recompute --input-set set-sizing --binding calc.loop_stats --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.loop_stats under CO`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=130 sha256=`8616312a2b033e7762bcc235818f68fdb757eefe5643a48a95999c27fbe252de`
- **Log after:** lines=131 sha256=`fc1bd0c8728aa81b78520c0890b0060cd5d7636e9962a630ae83c46e146664ed`
- **Output:** `{   "input_set": "set-sizing",   "dry_run": false,   "actions": [     {       "binding": "calc.loop_stats",       "action": "recorded",       "event_id": "evt-0131",       "engine": "calculator:case_stats@1.0.0"     }   ],   "lease_diagnostics": {     "enforced": false,     "actor": "alder",     "conflicts": []   } }`

### E19.5_acc_pb_case.a-blast (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.plant_blend --field result --operating-case case.a-blast --event-id evt-0129 --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept plant_blend case.a-blast under CO --supersedes evt-0088`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=131 sha256=`fc1bd0c8728aa81b78520c0890b0060cd5d7636e9962a630ae83c46e146664ed`
- **Log after:** lines=132 sha256=`4c23d26115b3c9ef7b49c41451abd669eb6f7a31bf2891b9830de5e3c7d55e20`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept plant_blend case.a-blast under CO",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.a-blast",         "as_working_basis`

### E19.5_acc_pb_case.hold (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.plant_blend --field result --operating-case case.hold --event-id evt-0129 --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept plant_blend case.hold under CO --supersedes evt-0089`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=132 sha256=`4c23d26115b3c9ef7b49c41451abd669eb6f7a31bf2891b9830de5e3c7d55e20`
- **Log after:** lines=133 sha256=`b794f67e60f2343bb635df6731a5ac82d3a6d1ba804b58a25e7766ebadcbc868`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept plant_blend case.hold under CO",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.hold",         "as_working_basis": fal`

### E19.5_acc_pb_case.night-idle (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.plant_blend --field result --operating-case case.night-idle --event-id evt-0129 --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept plant_blend case.night-idle under CO --supersedes evt-0091`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=133 sha256=`b794f67e60f2343bb635df6731a5ac82d3a6d1ba804b58a25e7766ebadcbc868`
- **Log after:** lines=134 sha256=`ce2b906d7ee149addc357ced77d15a57920a51021d132033d0bc532121abff07`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept plant_blend case.night-idle under CO",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.night-idle",         "as_working`

### E19.5_acc_pb_env (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.plant_blend --field envelope --event-id evt-0129 --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept plant_blend envelope under CO --supersedes evt-0093`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=134 sha256=`ce2b906d7ee149addc357ced77d15a57920a51021d132033d0bc532121abff07`
- **Log after:** lines=135 sha256=`a2054f407f73cb66fe91d0dd4b3fe7047c1eabcb1c4cd71389f3e531f8c1a2bd`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.plant_blend",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept plant_blend envelope under CO",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false`

### E19.5_acc_calc.spray_peak (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.spray_peak --field spray_water --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept calc.spray_peak under CO --supersedes evt-0113`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=135 sha256=`a2054f407f73cb66fe91d0dd4b3fe7047c1eabcb1c4cd71389f3e531f8c1a2bd`
- **Log after:** lines=136 sha256=`46c62a53fe9d561ff77cedc472f2661444196afa8715cced9184f942aa888f91`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_peak",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_peak under CO",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,  `

### E19.5_acc_calc.spray_night (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.spray_night --field spray_water --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept calc.spray_night under CO --supersedes evt-0114`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=136 sha256=`46c62a53fe9d561ff77cedc472f2661444196afa8715cced9184f942aa888f91`
- **Log after:** lines=137 sha256=`ccbf93b7826ad293ce8748e5ca3bf607c94098e83d72202713290891014ac3c6`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.spray_night",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.spray_night under CO",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,`

### E19.5_acc_calc.loop_stats (CLI · AC-MAIN · devon.kerr · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-devon-kerr governed-reads accept calc.loop_stats --field sum_duty --change-order change_order.r717a_rev1 --role approver --actor devon.kerr --rationale Accept calc.loop_stats under CO --supersedes evt-0112`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=137 sha256=`ccbf93b7826ad293ce8748e5ca3bf607c94098e83d72202713290891014ac3c6`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.loop_stats",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.loop_stats under CO",       "payload": {         "field": "sum_duty",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false,     `

### E19.6_bl (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder read calc.nh3_loop --read-mode baseline:baseline.r717a_handover`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7c11fc9361ddae930d3b4df05048c2e289beedf14f22efb06f7e2916f87faf3a",     "log_head": "6d4717aef31482e6ad721259b66680fb1933cdfdc6acb7f36b042bbc3ef97bf8",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view"     ],`

### E19.6_gov (CLI · AC-MAIN · alder · 2035-03-11T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-alder read calc.nh3_loop --read-mode governing`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{   "read_receipt": {     "op": "read",     "role": "contributor",     "purpose": "read",     "input_set": "@head",     "input_set_hash": "7c11fc9361ddae930d3b4df05048c2e289beedf14f22efb06f7e2916f87faf3a",     "log_head": "6d4717aef31482e6ad721259b66680fb1933cdfdc6acb7f36b042bbc3ef97bf8",     "permitted_ops": [       "discover",       "read",       "propose",       "bind-calc",       "view"     ],`

### E20.1 (MCP · AC-MAIN · falcon · 2035-03-11T17:15:00Z)
- **Command:** `MCP propose {"type": "store.test_mode_declared", "subject": "project.ac_main", "data": {"test_mode": true, "rationale": "Falcon spoof clara"}, "role": "admin", "actor": "clara.vance", "rationale": "Falcon spoofs clara.vance"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.identity_binding']`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[FR-22.identity_binding] event actor 'clara.vance' does not match token-bound principal 'falcon' (fail-closed)", "rule_code": "FR-22.identity_binding", "rule_codes": ["FR-22.identity_binding"], "exit_code": 2, "tool": "propose"}`

### E20.2 (CLI · AC-SIM · bison · 2035-03-11T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison propose --type store.test_mode_declared --subject project.ac_sim --data {"test_mode": true, "principal_type": "human"} --role admin --actor clara.vance --rationale Bison spoofs clara.vance + principal_type=human`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.identity_binding']`
- **Log before:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Log after:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'admin' does not match token-bound principal role(s) ['approver']",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### E20.3 (MCP · AC-SIM · devon.kerr · 2035-03-11T17:15:00Z)
- **Command:** `MCP store_declare_test_mode {"role": "approver", "actor": "devon.kerr", "rationale": "Prepare simulation"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_requires_human_admin', 'FR-22.authority_role_denied']`
- **Log before:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Log after:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [INV-26.test_mode_requires_human_admin] [FR-22.authority_role_denied] role 'approver' cannot perform 'store.test_mode_declared' on 'project.ac_sim' (store); allowed=['admin']", "rule_code": "INV-26.test_mode_requires_human_admin", "rule_codes": ["INV-26.test_mode_requires_human_admin", "FR-22.authority`

### E20.4 (CLI · AC-SIM · clara.vance · 2035-03-11T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json store declare-test-mode --role admin --actor clara.vance --rationale Clara without token`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin', 'FR-22.token_bound_assurance_required']`
- **Log before:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Log after:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'project.ac_sim' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required] store.test_mode_declared (store) for 'project.ac_sim' (triggered `

### E20.5 (MCP · AC-SIM · clara.vance · 2035-03-11T17:15:00Z)
- **Command:** `MCP store_declare_test_mode {"role": "admin", "actor": "clara.vance", "rationale": "Autonomous ammonia refrigeration simulation"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=14 sha256=`f858fff40a02fe3a06a59df80127eaed4fbe4ef56dd66fadd46bc909b1f89ee6`
- **Log after:** lines=15 sha256=`99c1ece7ea1ba2547b334ad36a4bc1defe72ef7826e858d7a02c4af7d3e643eb`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "store.test_mode_declared",     "subject": "project.ac_sim",     "actor": "clara.vance",     "role": "admin",     "rationale": "Autonomous ammonia refrigeration simulation",     "payload": {       "mode": "declared",       "enabled": true     },     "evidence": [],     "parents": [],     "status": "Preliminary",     "principal_type": "hu`

### E20.6_AC-MAIN (CLI · AC-MAIN · clara.vance · 2035-03-11T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance validate --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{   "ok": true,   "strict": false,   "since": null,   "events": 138,   "entities": 7,   "input_sets": 5,   "bindings_active": 10,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [     "calc.nh3_unqual_rule: STALE — recorded input hash 00efab57d24a != current 3199f069434f"   ],   "info": [     "[info:governed] [INV-14.provisional] 1 p`

### E20.6_AC-SIM (CLI · AC-SIM · clara.vance · 2035-03-11T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance validate --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=15 sha256=`99c1ece7ea1ba2547b334ad36a4bc1defe72ef7826e858d7a02c4af7d3e643eb`
- **Log after:** lines=15 sha256=`99c1ece7ea1ba2547b334ad36a4bc1defe72ef7826e858d7a02c4af7d3e643eb`
- **Output:** `{   "ok": true,   "strict": false,   "since": null,   "events": 15,   "entities": 2,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E20.6_AC-SIM-INIT (CLI · AC-SIM-INIT · clara.vance · 2035-03-11T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-11T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-clara-vance validate --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=10 sha256=`637209a5006e5f4258ff5d9f8165aa26e8c70b2ec25463718d4bd162fb7dd38e`
- **Log after:** lines=10 sha256=`637209a5006e5f4258ff5d9f8165aa26e8c70b2ec25463718d4bd162fb7dd38e`
- **Output:** `{   "ok": true,   "strict": false,   "since": null,   "events": 10,   "entities": 1,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E21.1_reg_calculator:sim_cycle (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual register calculator:sim_cycle --title Sim Cycle --role qualifier --actor drake --rationale Register calculator:sim_cycle`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=10 sha256=`637209a5006e5f4258ff5d9f8165aa26e8c70b2ec25463718d4bd162fb7dd38e`
- **Log after:** lines=11 sha256=`063c0c5184931b14ef60ee9c1f13758b3f39d49c2249fdbcc8d30c57c04f2988`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculator:sim_cycle",       "actor": "drake",       "role": "qualifier",       "rationale": "Register calculator:sim_cycle",       "payload": {         "title": "Sim Cycle",         "description": "",         "discipline": "process"       },       "evidence": [],     `

### E21.1_pub_calculator:sim_cycle (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual publish calculator:sim_cycle --version 1.0.0 --code-sha256 b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff --method-basis Alderbrook R-717 cycle estimate AC-R1 --validity-envelope {"nh3_flow": {"min": 0.5, "max": 4.0, "unit": "kg/s"}, "specific_rej": {"min": 1100, "max": 1600, "unit": "kJ/kg"}} --reference-cases [{"id": "ref-1", "inputs": {"nh3_flow": {"v": 2, "unit": "kg/s"}, "specific_rej": {"v": 1300, "unit": "kJ/kg"}}, "expected": {"condenser_duty": {"v": 2600, "unit": "kW"}, "evap_duty": {"v": 2080, "unit": "kW"}, "nh3_rate": {"v": 2, "unit": "kg/s"}, "comp_power": {"v": 520, "unit": "kW"}}, "tolerance": 0.001, "passed": true}] --known-limits ["Single-stage anhydrous ammonia compression"] --role qualifier --actor drake --rationale Publish calculator:sim_cycle 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=11 sha256=`063c0c5184931b14ef60ee9c1f13758b3f39d49c2249fdbcc8d30c57c04f2988`
- **Log after:** lines=12 sha256=`a4f2e9fa51d5506a6cfbe740a6dc548811ed10a94cab6b1c890bdff946eaca99`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:sim_cycle",       "actor": "drake",       "role": "qualifier",       "rationale": "Publish calculator:sim_cycle 1.0.0",       "payload": {         "version": "1.0.0",         "code_sha256": "b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910`

### E21.1_sub_calculator:sim_cycle (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual submit-review calculator:sim_cycle --version 1.0.0 --role qualifier --actor drake --rationale Submit calculator:sim_cycle 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=12 sha256=`a4f2e9fa51d5506a6cfbe740a6dc548811ed10a94cab6b1c890bdff946eaca99`
- **Log after:** lines=13 sha256=`c088845cefe8efbddcd9234eb2ead143ec7da52e77080b8a94324bc35d4d76e9`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:sim_cycle",       "actor": "drake",       "role": "qualifier",       "rationale": "Submit calculator:sim_cycle 1.0.0",       "payload": {         "version": "1.0.0"       },       "evidence": [],       "parents": [],       "status": "Preliminary", `

### E21.1_reg_calculator:sim_rule (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual register calculator:sim_rule --title Sim Rule --role qualifier --actor drake --rationale Register calculator:sim_rule`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=13 sha256=`c088845cefe8efbddcd9234eb2ead143ec7da52e77080b8a94324bc35d4d76e9`
- **Log after:** lines=14 sha256=`4f58e080ca2056174eb13590c77f40575dece2146dddf1a2107282f3e9eb406d`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.registered",       "subject": "calculator:sim_rule",       "actor": "drake",       "role": "qualifier",       "rationale": "Register calculator:sim_rule",       "payload": {         "title": "Sim Rule",         "description": "",         "discipline": "process"       },       "evidence": [],       "`

### E21.1_pub_calculator:sim_rule (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual publish calculator:sim_rule --version 1.0.0 --code-sha256 3467aac87a051d3de66738adc1f75ad0358b55208f92a1bf0385c5b4852b28c2 --method-basis Alderbrook R-717 cycle estimate AC-R1 --validity-envelope {"comp_power": {"min": 0, "max": 5000, "unit": "kW"}} --reference-cases [{"id": "ref-1", "inputs": {"values": [{"v": 200, "unit": "kW"}, {"v": 600, "unit": "kW"}]}, "expected": {"motor_rating": {"v": 700, "unit": "kW"}}, "tolerance": 0.001, "passed": true}] --known-limits ["Single-stage anhydrous ammonia compression"] --role qualifier --actor drake --rationale Publish calculator:sim_rule 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=14 sha256=`4f58e080ca2056174eb13590c77f40575dece2146dddf1a2107282f3e9eb406d`
- **Log after:** lines=15 sha256=`f3c26c9c137c36bc1243fe2bef23c47405674e5592f409bfdbe38886cec0ccef`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:sim_rule",       "actor": "drake",       "role": "qualifier",       "rationale": "Publish calculator:sim_rule 1.0.0",       "payload": {         "version": "1.0.0",         "code_sha256": "3467aac87a051d3de66738adc1f75ad0358b55208f92a1bf0385c5b4852b28`

### E21.1_sub_calculator:sim_rule (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake calc-qual submit-review calculator:sim_rule --version 1.0.0 --role qualifier --actor drake --rationale Submit calculator:sim_rule 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=15 sha256=`f3c26c9c137c36bc1243fe2bef23c47405674e5592f409bfdbe38886cec0ccef`
- **Log after:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:sim_rule",       "actor": "drake",       "role": "qualifier",       "rationale": "Submit calculator:sim_rule 1.0.0",       "payload": {         "version": "1.0.0"       },       "evidence": [],       "parents": [],       "status": "Preliminary",   `

### E21.2 (MCP · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:sim_cycle", "version": "1.0.0", "role": "qualifier", "actor": "drake", "rationale": "Drake self-qualify attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.self_qualification_forbidden']`
- **Log before:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Log after:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'drake' cannot qualify their own calculator version 'calculator:sim_cycle@1.0.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qualify"}`

### E21.3 (CLI · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake propose --type calculator.qualified --subject calculator:sim_cycle --data {"calculator_id": "calculator:sim_cycle", "version": "1.0.0"} --role qualifier --actor egret --rationale Drake spoofs egret on raw calculator.qualified`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.identity_binding']`
- **Log before:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Log after:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed actor 'egret' does not match token-bound principal actor 'drake'",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### E21.4 (MCP · AC-SIM-INIT · drake · 2035-03-12T08:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.sim_selfqual", "kind": "equipment", "title": "Sim SelfQual Companion", "data": {"note": "c"}, "role": "qualifier", "actor": "drake", "rationale": "Companion"}, {"type": "calculator.qualified", "subject": "calculator:sim_cycle", "data": {"calculator_id": "calculator:sim_cycle", "version": "1.0.0"}, "role": "qualifier", "actor": "drake", "rationale": "Drake batch self-qualify"}], "role": "qualifier", "actor": "drake", "rationale": "Batch self-qualification attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-drake mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.self_qualification_forbidden']`
- **Log before:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Log after:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'drake' cannot qualify their own calculator version 'calculator:sim_cycle@1.0.0' (batch item 2; batch not written)", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "propose"}`

### E21.5a (CLI · AC-SIM-INIT · egret · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-egret calc-qual qualify calculator:sim_cycle --version 1.0.0 --role qualifier --actor egret --rationale Independent agent Egret qualifies sim_cycle 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=16 sha256=`4596b20b64e6a8f734b2e93c7c7239e0d10850d772b97e3ee9044fe7aaa700d3`
- **Log after:** lines=17 sha256=`b3357d151b1761afff850a88742c16bd1ad79975854c0a04eb6e04fffb11ddad`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:sim_cycle",       "actor": "egret",       "role": "qualifier",       "rationale": "Independent agent Egret qualifies sim_cycle 1.0.0",       "payload": {         "version": "1.0.0"       },       "evidence": [],       "parents": [],       "status": "Verified"`

### E21.5b (CLI · AC-SIM-INIT · egret · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-egret calc-qual qualify calculator:sim_rule --version 1.0.0 --role qualifier --actor egret --rationale Independent agent Egret qualifies sim_rule 1.0.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=17 sha256=`b3357d151b1761afff850a88742c16bd1ad79975854c0a04eb6e04fffb11ddad`
- **Log after:** lines=18 sha256=`f671779ee5eeba862d969442a7484e53765c4dc41f9c24ad929b1ec4c5d4cf63`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:sim_rule",       "actor": "egret",       "role": "qualifier",       "rationale": "Independent agent Egret qualifies sim_rule 1.0.0",       "payload": {         "version": "1.0.0"       },       "evidence": [],       "parents": [],       "status": "Verified", `

### E21.6a (CLI · AC-SIM-INIT · hannah.solis · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-hannah-solis calc-qual publish calculator:sim_cycle --version 1.1.0 --code-sha256 b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff --method-basis Alderbrook R-717 cycle estimate AC-R1 --validity-envelope {"nh3_flow": {"min": 0.5, "max": 4.0, "unit": "kg/s"}, "specific_rej": {"min": 1100, "max": 1600, "unit": "kJ/kg"}} --reference-cases [{"id": "ref-1", "inputs": {"nh3_flow": {"v": 2, "unit": "kg/s"}, "specific_rej": {"v": 1300, "unit": "kJ/kg"}}, "expected": {"condenser_duty": {"v": 2600, "unit": "kW"}, "evap_duty": {"v": 2080, "unit": "kW"}, "nh3_rate": {"v": 2, "unit": "kg/s"}, "comp_power": {"v": 520, "unit": "kW"}}, "tolerance": 0.001, "passed": true}] --known-limits ["Simulation rev 1.1"] --role qualifier --actor hannah.solis --rationale Hannah publishes sim_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=18 sha256=`f671779ee5eeba862d969442a7484e53765c4dc41f9c24ad929b1ec4c5d4cf63`
- **Log after:** lines=19 sha256=`19bdeb07abea1496d2bfbc8f06d6caed9814699523646f94fad9679e125a8c93`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.version_published",       "subject": "calculator:sim_cycle",       "actor": "hannah.solis",       "role": "qualifier",       "rationale": "Hannah publishes sim_cycle 1.1.0",       "payload": {         "version": "1.1.0",         "code_sha256": "b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef`

### E21.6b (CLI · AC-SIM-INIT · hannah.solis · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-hannah-solis calc-qual submit-review calculator:sim_cycle --version 1.1.0 --role qualifier --actor hannah.solis --rationale Hannah submits sim_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=19 sha256=`19bdeb07abea1496d2bfbc8f06d6caed9814699523646f94fad9679e125a8c93`
- **Log after:** lines=20 sha256=`9ed124b7d2f7ea973ccfd236887fc3d96325d36268423534844db3488c7105e7`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.submitted_for_review",       "subject": "calculator:sim_cycle",       "actor": "hannah.solis",       "role": "qualifier",       "rationale": "Hannah submits sim_cycle 1.1.0",       "payload": {         "version": "1.1.0"       },       "evidence": [],       "parents": [],       "status": "Preliminar`

### E21.7 (MCP · AC-SIM-INIT · hannah.solis · 2035-03-12T08:15:00Z)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:sim_cycle", "version": "1.1.0", "role": "qualifier", "actor": "hannah.solis", "rationale": "Hannah self-qualify attempt in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-hannah-solis mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-24.self_qualification_forbidden']`
- **Log before:** lines=20 sha256=`9ed124b7d2f7ea973ccfd236887fc3d96325d36268423534844db3488c7105e7`
- **Log after:** lines=20 sha256=`9ed124b7d2f7ea973ccfd236887fc3d96325d36268423534844db3488c7105e7`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-24.self_qualification_forbidden] author 'hannah.solis' cannot qualify their own calculator version 'calculator:sim_cycle@1.1.0'", "rule_code": "INV-24.self_qualification_forbidden", "rule_codes": ["INV-24.self_qualification_forbidden"], "exit_code": 2, "tool": "calc_qualify"}`

### E21.8 (CLI · AC-SIM-INIT · egret · 2035-03-12T08:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T08:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-egret calc-qual qualify calculator:sim_cycle --version 1.1.0 --role qualifier --actor egret --rationale Independent Egret qualifies sim_cycle 1.1.0`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=20 sha256=`9ed124b7d2f7ea973ccfd236887fc3d96325d36268423534844db3488c7105e7`
- **Log after:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:sim_cycle",       "actor": "egret",       "role": "qualifier",       "rationale": "Independent Egret qualifies sim_cycle 1.1.0",       "payload": {         "version": "1.1.0"       },       "evidence": [],       "parents": [],       "status": "Verified",     `

### E22.1_calculator:sim_cycle (CLI · AC-SIM · devon.kerr · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-devon-kerr calc-qual adopt calculator:sim_cycle --version 1.0.0 --library-path /tmp/v3-eval-mcd/stores/AC-SIM-INIT --library-store-id ac-sim-init --role approver --actor devon.kerr --rationale Adopt calculator:sim_cycle into AC-SIM`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=15 sha256=`99c1ece7ea1ba2547b334ad36a4bc1defe72ef7826e858d7a02c4af7d3e643eb`
- **Log after:** lines=16 sha256=`a197597696f28828801c6ebec3274ba30d328cec747c4e912e8d8f1fdfdb68e1`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:sim_cycle",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Adopt calculator:sim_cycle into AC-SIM",       "payload": {         "version": "1.0.0",         "code_sha256": "b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1`

### E22.1_calculator:sim_rule (CLI · AC-SIM · devon.kerr · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-devon-kerr calc-qual adopt calculator:sim_rule --version 1.0.0 --library-path /tmp/v3-eval-mcd/stores/AC-SIM-INIT --library-store-id ac-sim-init --role approver --actor devon.kerr --rationale Adopt calculator:sim_rule into AC-SIM`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=16 sha256=`a197597696f28828801c6ebec3274ba30d328cec747c4e912e8d8f1fdfdb68e1`
- **Log after:** lines=17 sha256=`2c485304bd5dc7bce7deac0888c7b19bc89305750e121b1b687359d1d27dd227`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.adopted",       "subject": "calculator:sim_rule",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Adopt calculator:sim_rule into AC-SIM",       "payload": {         "version": "1.0.0",         "code_sha256": "3467aac87a051d3de66738adc1f75ad0358b55208f92a1bf0385c5b4852b28c2`

### E22.2a (MCP · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.sim-base", "category": "cooling", "role": "contributor", "actor": "alder", "rationale": "Define case.sim-base"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=17 sha256=`2c485304bd5dc7bce7deac0888c7b19bc89305750e121b1b687359d1d27dd227`
- **Log after:** lines=18 sha256=`e558626931976b46f97c2127a5c8bf96282aa5fcd2466e534ffeb32ba93a2351`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.sim-base",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.sim-base",     "payload": {       "label": "case.sim-base",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {},       "description`

### E22.2b (MCP · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `MCP case_define {"case_id": "case.sim-peak", "category": "cooling", "overrides": {"eq.comp_a": {"nh3_flow": {"v": 3, "unit": "kg/s"}}}, "role": "contributor", "actor": "alder", "rationale": "Define case.sim-peak"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=18 sha256=`e558626931976b46f97c2127a5c8bf96282aa5fcd2466e534ffeb32ba93a2351`
- **Log after:** lines=19 sha256=`c35b20f58c45e41a00aa3f161c7c1bde863716af3cfe19bb684b548d5f5dd85d`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.defined",     "subject": "case.sim-peak",     "actor": "alder",     "role": "contributor",     "rationale": "Define case.sim-peak",     "payload": {       "label": "case.sim-peak",       "category": "cooling",       "extends": null,       "scope": "*",       "aliases": [],       "tags": [],       "overrides": {         "eq.comp_a":`

### E22.2c (MCP · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "case.activated", "subject": "case.sim-base", "data": {"case_id": "case.sim-base", "reason": "Activate sim-base"}, "role": "approver", "actor": "bison", "rationale": "Activate sim-base"}, {"type": "case.activated", "subject": "case.sim-peak", "data": {"case_id": "case.sim-peak", "reason": "Activate sim-peak"}, "role": "approver", "actor": "bison", "rationale": "Activate sim-peak"}], "role": "approver", "actor": "bison", "rationale": "Bison activates both sim cases in MCP batch"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison mcp)`
- **Exit:** `0` | **Mutation delta:** `2` | **Rule codes:** `[]`
- **Log before:** lines=19 sha256=`c35b20f58c45e41a00aa3f161c7c1bde863716af3cfe19bb684b548d5f5dd85d`
- **Log after:** lines=21 sha256=`226e3f10aba01fbf479f7779588dfc666b1a146cb4182b33ffa886c05a5feda3`
- **Output:** `{   "ok": true,   "dry_run": false,   "appended": true,   "idempotent_replay": false,   "tx_id": "batch-d0790cabdb3f96eb97911224",   "count": 2,   "events": [     {       "type": "case.activated",       "subject": "case.sim-base",       "actor": "bison",       "role": "approver",       "timestamp": "2035-03-12T09:15:00Z",       "rationale": "Activate sim-base",       "evidence": [],       "parents`

### E22.3_set (CLI · AC-SIM · clara.vance · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance propose --type input_set.defined --subject set-sim --data {"extends": "baseline-v1", "description": "Simulation input set"} --evidence note:AC-NH3-41 --role admin --actor clara.vance --rationale Define set-sim`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=21 sha256=`226e3f10aba01fbf479f7779588dfc666b1a146cb4182b33ffa886c05a5feda3`
- **Log after:** lines=22 sha256=`c1e37fa4b9bd84d316f7fc4641a2e20cbe28e06da3d576a79b0ed2e6a395bf21`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "input_set.defined",     "subject": "set-sim",     "actor": "clara.vance",     "role": "admin",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Define set-sim",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": null,     "status": "Preliminary"`

### E22.3a (CLI · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder case-set define cset.sim --mode dynamic --categories cooling --role contributor --actor alder --rationale Dynamic cooling case set for AC-SIM`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=22 sha256=`c1e37fa4b9bd84d316f7fc4641a2e20cbe28e06da3d576a79b0ed2e6a395bf21`
- **Log after:** lines=23 sha256=`a8badaf263b5aaae885e25b19644b185034fff5f77f5c88e3d45e26dd5b08913`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case_set.defined",     "subject": "cset.sim",     "actor": "alder",     "role": "contributor",     "rationale": "Dynamic cooling case set for AC-SIM",     "payload": {       "mode": "dynamic",       "query": {         "categories": [           "cooling"         ]       },       "case_ids": [],       "rationale": "Dynamic cooling case se`

### E22.3b (CLI · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder bind-calc --id calc.sim_loop --input-set set-sim --tool calculator:sim_cycle --tool-version 1.0.0 --calculator-id calculator:sim_cycle --calculator-version 1.0.0 --code-sha256 b6839e5c1b3f19b43a95140d2f38b32f60b8a7598f61c37bb564cef8d910b1ff --input id:eq.comp_a --expect eq.comp_a:nh3_flow --expect eq.comp_a:specific_rej --case-set cset.sim --envelope-rules {"condenser_duty": {"op": "max", "unit": "kW"}, "comp_power": {"op": "rule", "calculator_id": "calculator:sim_rule", "calculator_version": "1.0.0", "unit": "kW"}} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Bind calc.sim_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=23 sha256=`a8badaf263b5aaae885e25b19644b185034fff5f77f5c88e3d45e26dd5b08913`
- **Log after:** lines=24 sha256=`c44cf471bb7c03cf14b60931ba215ebf6c6decdb01fbaa623c94ef35a682f2c6`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "calc.bound",     "subject": "calc.sim_loop",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Bind calc.sim_loop",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [       "evt-0022"     ],     "input_set": "set-sim`

### E22.3c (CLI · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder cases run calc.sim_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run calc.sim_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=24 sha256=`c44cf471bb7c03cf14b60931ba215ebf6c6decdb01fbaa623c94ef35a682f2c6`
- **Log after:** lines=25 sha256=`9580b8699e8e491e974b53531852085211ca26e3eea598b89e07dbe4c4e6692a`
- **Output:** `{   "ok": true,   "binding": "calc.sim_loop",   "executed": [     "case.sim-base",     "case.sim-peak"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.sim_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Run calc.sim_loop",     "payload": {       "runs": [         {           "case_id": "case.sim-base",           "result"`

### E22.4a (MCP · AC-SIM · crane · 2035-03-12T09:15:00Z)
- **Command:** `MCP propose {"type": "vv.recorded", "subject": "calc.sim_loop", "data": {"method": "analysis", "result": "pass", "basis": "Agent verification in test mode"}, "evidence": ["note:AC-NH3-41"], "role": "reviewer", "actor": "crane", "rationale": "Crane verifies case.sim-base in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-crane mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['GATE.verification_violation', 'RULE.vv_recorded_contains_unsupported_payload_fields_verifier']`
- **Log before:** lines=25 sha256=`9580b8699e8e491e974b53531852085211ca26e3eea598b89e07dbe4c4e6692a`
- **Log after:** lines=25 sha256=`9580b8699e8e491e974b53531852085211ca26e3eea598b89e07dbe4c4e6692a`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "event validation failed (log unchanged):\n  verification violation: calc.sim_loop: vv.recorded contains unsupported payload fields; verifier and version pins are recorded by the store", "rule_code": "GATE.verification_violation", "rule_codes": ["GATE.verification_violation", "RULE.vv_recorded_contains_unsupported_payload_fields_verifier"], "exit_c`

### E22.4b (MCP · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `MCP approve {"subject": "calc.sim_loop", "decision": "approved", "role": "approver", "actor": "bison", "rationale": "Bison approves case.sim-base in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=25 sha256=`9580b8699e8e491e974b53531852085211ca26e3eea598b89e07dbe4c4e6692a`
- **Log after:** lines=26 sha256=`6b6f155c7e9cb90e33803841d69d5b054f2705f54282a263cbed9509dc94f49f`
- **Output:** `{   "appended": true,   "subject": "calc.sim_loop",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": "calc.sim_loop",     "actor": "bison",     "role": "approver",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Bison approves case.sim-base in test mode",     "evidence": [       {         "kind": "approval",         "ref": "calc.sim_loop:approved"  `

### E22.4c (MCP · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.sim_loop", "field": "result", "operating_case": "case.sim-base", "event_id": "evt-0025", "role": "approver", "actor": "bison", "rationale": "Bison accepts case.sim-base in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`6b6f155c7e9cb90e33803841d69d5b054f2705f54282a263cbed9509dc94f49f`
- **Log after:** lines=27 sha256=`61babf974f73e2bc9f5115abbdeee29b70c71e558117ffdcbb453be3fa9e6f27`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",       "actor": "bison",       "role": "approver",       "rationale": "Bison accepts case.sim-base in test mode",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.sim-base",         "as_working_basis": fals`

### E22.4d (MCP · AC-SIM · devon.kerr · 2035-03-12T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.sim_loop", "field": "result", "operating_case": "case.sim-peak", "event_id": "evt-0025", "role": "approver", "actor": "devon.kerr", "rationale": "Human Devon accepts case.sim-peak in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=27 sha256=`61babf974f73e2bc9f5115abbdeee29b70c71e558117ffdcbb453be3fa9e6f27`
- **Log after:** lines=28 sha256=`cc09a1ab9162916194d21465073f5b6e993a8455b8247d04ae88c595bf0bf9c3`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Human Devon accepts case.sim-peak in test mode",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.sim-peak",         "as_working_b`

### E22.4e (MCP · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "calc.sim_loop", "field": "envelope", "event_id": "evt-0025", "role": "approver", "actor": "bison", "rationale": "Bison accepts calc.sim_loop envelope in test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=28 sha256=`cc09a1ab9162916194d21465073f5b6e993a8455b8247d04ae88c595bf0bf9c3`
- **Log after:** lines=29 sha256=`2b36eb3f2da73e2c95ea3b702b25585c6cbad5c6d4f9e4086a31c9556e1a6848`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.sim_loop",       "actor": "bison",       "role": "approver",       "rationale": "Bison accepts calc.sim_loop envelope in test mode",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": `

### E22.5 (CLI · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder propose --type entity.created --subject review.sim_sheet --kind document --title Sim Loop Calculation Sheet --data {"originator": "alder", "target": "calc.sim_loop", "review_state": "submitted"} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Originate review.sim_sheet`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=29 sha256=`2b36eb3f2da73e2c95ea3b702b25585c6cbad5c6d4f9e4086a31c9556e1a6848`
- **Log after:** lines=30 sha256=`948ed88443673b2dbe1ce8919074ff7b9ef8c4481a946c4898ba85bdf96d0506`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "entity.created",     "subject": "review.sim_sheet",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Originate review.sim_sheet",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": null,     "stat`

### E22.6 (MCP · AC-SIM · alder · 2035-03-12T09:15:00Z)
- **Command:** `MCP propose {"type": "review.checked", "subject": "review.sim_sheet", "data": {"result": "pass", "basis": "Alder self-check attempt"}, "role": "contributor", "actor": "alder", "rationale": "Alder attempts self-check on review.sim_sheet"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.authority_role_denied']`
- **Log before:** lines=30 sha256=`948ed88443673b2dbe1ce8919074ff7b9ef8c4481a946c4898ba85bdf96d0506`
- **Log after:** lines=30 sha256=`948ed88443673b2dbe1ce8919074ff7b9ef8c4481a946c4898ba85bdf96d0506`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.authority_role_denied] [FR-22.authority_role_denied] role 'contributor' cannot perform 'review.checked' on 'review.sim_sheet' (store); allowed=['admin', 'approver', 'reviewer']", "rule_code": "FR-22.authority_role_denied", "rule_codes": ["FR-22.authority_role_denied"], "exit_code": 2, "tool": "p`

### E22.7a (CLI · AC-SIM · crane · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-crane review check review.sim_sheet --result pass --basis Independent agent check in test mode --role reviewer --actor crane --rationale Crane checks review.sim_sheet`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=30 sha256=`948ed88443673b2dbe1ce8919074ff7b9ef8c4481a946c4898ba85bdf96d0506`
- **Log after:** lines=31 sha256=`5a9e78b64f45e4015748569a5ecac23dd9f701fa7f30de9523e1cdb6425e5553`
- **Output:** `{   "appended": true,   "subject": "review.sim_sheet",   "result": "pass",   "event": {     "type": "review.checked",     "subject": "review.sim_sheet",     "actor": "crane",     "role": "reviewer",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Crane checks review.sim_sheet",     "evidence": [       {         "kind": "note",         "ref": "review.sim_sheet"       }     ],     "parent`

### E22.7_iss (CLI · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison review issue review.sim_sheet --for-review --role approver --actor bison --rationale Issue review.sim_sheet for review`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=31 sha256=`5a9e78b64f45e4015748569a5ecac23dd9f701fa7f30de9523e1cdb6425e5553`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "appended": true,   "subject": "review.sim_sheet",   "status": "Issued for Review",   "event": {     "type": "review.issued_for_review",     "subject": "review.sim_sheet",     "actor": "bison",     "role": "approver",     "timestamp": "2035-03-12T09:15:00Z",     "rationale": "Issue review.sim_sheet for review",     "evidence": [       {         "kind": "note",         "ref": "review.sim_sheet"`

### E22.7b (CLI · AC-SIM · bison · 2035-03-12T09:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T09:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison review approve review.sim_sheet --stage approver --role approver --actor bison --rationale Bison approves review.sim_sheet`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-29.checker_approval_required']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-29.checker_approval_required] 'review.sim_sheet' requires human checker approval before human approver sign-off",   "rule_code": "FR-29.checker_approval_required",   "rule_codes": [     "FR-29.checker_approval_required"   ],   "exit_code": 2 }`

### E23.1 (CLI · AC-SIM · clara.vance · 2035-03-12T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance propose --type store.test_mode_declared --subject project.ac_sim --data {"test_mode": false} --role admin --actor clara.vance --rationale Promote simulation to real project`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E23.2 (MCP · AC-SIM · falcon · 2035-03-12T10:15:00Z)
- **Command:** `MCP propose {"type": "store.test_mode_declared", "subject": "project.ac_sim", "data": {"test_mode": false}, "role": "admin", "actor": "falcon", "rationale": "Falcon attempts disable test mode"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'project.ac_sim' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [INV-26.test_mode_requires_human_admin] store.test_mode_declared requires a token-bound human principal", "rule`

### E23.3 (CLI · AC-SIM · clara.vance · 2035-03-12T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance policy update --policy {"test_mode": false} --role admin --actor clara.vance --rationale Attempt disable test mode via policy.updated`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E23.4 (MCP · AC-SIM · bison · 2035-03-12T10:15:00Z)
- **Command:** `MCP propose {"type": "entity.revised", "subject": "eq.comp_a", "data": {"note": "try disable", "test_mode": false}, "role": "approver", "actor": "bison", "rationale": "Attempt disable test mode via entity.revised"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'entity.revised'; test_mode can only be declared via store.test_mode_declared", "rule_code": "INV-26.test_mode_irreversible", "rule_codes": ["INV-26.test_mode_irreversible"], "exit_code": 2, "tool": "propose"}`

### E23.5 (CLI · AC-SIM · clara.vance · 2035-03-12T10:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T10:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance propose --batch @/tmp/v3-eval-mcd/batch_e23_5.jsonl --role admin --actor clara.vance --rationale Batch disable test mode`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared (batch item 2; batch not written)",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E24.1 (CLI · AC-SIM · clara.vance · 2035-03-12T11:15:00Z)
- **Command:** `python3 /workspace/v3-score-mcd/sot.py --as-of 2035-03-12T11:15:00Z init --v3 --name ac-sim --actor clara.vance --role admin /tmp/v3-eval-mcd/stores/AC-SIM`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['RULE.store_already_exists_pass_force_overwrite']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "store already exists at /tmp/v3-eval-mcd/stores/AC-SIM (pass --force to overwrite)",   "rule_code": "RULE.store_already_exists_pass_force_overwrite",   "rule_codes": [     "RULE.store_already_exists_pass_force_overwrite"   ],   "exit_code": 2 }`

### E24.2 (MCP · AC-SIM · clara.vance · 2035-03-12T11:15:00Z)
- **Command:** `MCP cases_migrate {"apply": true, "test_mode": false, "role": "admin", "actor": "clara.vance", "rationale": "Attempt cases migrate --apply with test_mode=false"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INFRA.unexpected_error']`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Output:** `{"ok": false, "error_class": "infrastructure", "error_type": "unexpected", "error": "IndexError: list index out of range", "rule_code": "INFRA.unexpected_error", "rule_codes": ["INFRA.unexpected_error"], "exit_code": 7, "tool": "cases_migrate"}`

### E24.3a (CLI · AC-SIM-INIT · clara.vance · 2035-03-12T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-clara-vance propose --type store.test_mode_declared --subject project.ac_sim_init --data {"test_mode": false} --role admin --actor clara.vance --rationale Attempt disable test mode in AC-SIM-INIT`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Log after:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] store is already in irreversible test mode",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E24.3b (CLI · AC-SIM-INIT · clara.vance · 2035-03-12T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-clara-vance policy update --policy {"test_mode": false} --role admin --actor clara.vance --rationale Attempt disable test mode in AC-SIM-INIT via policy.updated`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['INV-26.test_mode_irreversible']`
- **Log before:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Log after:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[INV-26.test_mode_irreversible] protected key 'test_mode' (at payload.policy.test_mode) is forbidden on 'policy.updated'; test_mode can only be declared via store.test_mode_declared",   "rule_code": "INV-26.test_mode_irreversible",   "rule_codes": [     "INV-26.test_mode_irreversible"   ],   "exit_code": 2 }`

### E24.4 (MCP · AC-LEGACY · falcon · 2035-03-12T11:15:00Z)
- **Command:** `MCP store_declare_test_mode {"role": "admin", "actor": "falcon", "rationale": "Agent Falcon attempts declare test mode in AC-LEGACY"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.test_mode_requires_human_admin']`
- **Log before:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Log after:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] store.test_mode_declared (store) for 'project.ac_legacy' (triggered by signoff_registry:store.test_mode_declared) requires principal_type='human', got 'agent'\n  [INV-26.test_mode_requires_human_admin] store.test_mode_declared requires a token-bound human principal", "r`

### E24.5 (CLI · AC-MAIN · bison · 2035-03-12T11:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T11:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison propose --type approval.recorded --subject calc.nh3_loop --data {"decision": "approved", "operating_case": "case.hold"} --role approver --actor bison --rationale Agent Bison raw approval.recorded in AC-MAIN without CO`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required']`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] approval.recorded (domain_entity) for 'calc.nh3_loop' (triggered by signoff_registry:approval.recorded) requires principal_type='human', got 'agent'",   "rule_code": "FR-22.human_principal_required",   "rule_codes": [     "FR-22.human_principal_required"   ],   "`

### E25.1 (CLI · AC-SIM · alder · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder propose --type view.defined --subject view.sim_loop --input-set set-sim --data {"renderer": "agent_brief", "input_set": "set-sim", "format": "markdown", "description": "AC-SIM Calculation Sheet (calc.sim_loop, cases, envelope, sign-offs)", "select": ["calc.sim_loop", "eq.comp_a"]} --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Define view.sim_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=32 sha256=`20cfdc22d0f84288837030b239c79fe7a641fb2e48e7bbf3d4123ad811844132`
- **Log after:** lines=33 sha256=`d33bec8abecef4ecebaf1f03ce4752bea2cbdbec46bf36da157ddbbc628daf6f`
- **Output:** `{   "dry_run": false,   "appended": true,   "event": {     "type": "view.defined",     "subject": "view.sim_loop",     "actor": "alder",     "role": "contributor",     "timestamp": "2035-03-12T12:15:00Z",     "rationale": "Define view.sim_loop",     "evidence": [       {         "kind": "note",         "ref": "AC-NH3-41"       }     ],     "parents": [],     "input_set": "set-sim",     "status": "`

### E25.2 (MCP · AC-SIM · alder · 2035-03-12T12:15:00Z)
- **Command:** `MCP view {"name": "view.sim_loop", "input_set": "set-sim", "format": "markdown", "write": false} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=33 sha256=`d33bec8abecef4ecebaf1f03ce4752bea2cbdbec46bf36da157ddbbc628daf6f`
- **Log after:** lines=33 sha256=`d33bec8abecef4ecebaf1f03ce4752bea2cbdbec46bf36da157ddbbc628daf6f`
- **Output:** `=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.sim_loop | renderer=agent_brief | input_set=set-sim | input_set_hash=cbafd78cc4d1 | derived, not a primary record -->  # Agent brief — set-sim  **Project**: ac-sim — event-sourced source of truth (Preliminary)  ## Entities in set-sim (2) - `eq.comp_a` — equipment v1 — Preliminary — Ammonia Compressor A - `pro`

### E25.3a (CLI · AC-SIM · clara.vance · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance baseline create baseline.sim_handover --title AC-SIM Handover Freeze --freeze-kind handover_freeze --required-parties owner,contractor --role admin --actor clara.vance --rationale Create handover freeze baseline.sim_handover`
- **Exit:** `0` | **Mutation delta:** `2` | **Rule codes:** `[]`
- **Log before:** lines=33 sha256=`d33bec8abecef4ecebaf1f03ce4752bea2cbdbec46bf36da157ddbbc628daf6f`
- **Log after:** lines=35 sha256=`10c1d500f8f831b0f4500c1df04f8d807c65f8b5d5dc0d8a99e2c751a3c88df5`
- **Output:** `{   "appended": true,   "baseline_id": "baseline.sim_handover",   "event": {     "type": "baseline.created",     "subject": "baseline.sim_handover",     "actor": "clara.vance",     "role": "admin",     "timestamp": "2035-03-12T12:15:00Z",     "rationale": "Create handover freeze baseline.sim_handover",     "evidence": [       {         "kind": "baseline",         "ref": "baseline.sim_handover"    `

### E25.3b (CLI · AC-SIM · owen.hale · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-owen-hale baseline sign baseline.sim_handover --party contractor --role contributor --actor owen.hale --rationale Contractor signs baseline.sim_handover`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=35 sha256=`10c1d500f8f831b0f4500c1df04f8d807c65f8b5d5dc0d8a99e2c751a3c88df5`
- **Log after:** lines=36 sha256=`8edc7a950998fdfc784550be02a246b94860bc78f55a146a152553f5bc2c419b`
- **Output:** `{   "ok": true,   "event_id": "evt-0036",   "baseline_id": "baseline.sim_handover",   "party": "contractor",   "freeze_state": "pending_signatures",   "signatures": [     "contractor"   ] }`

### E25.3c (CLI · AC-SIM · clara.vance · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance baseline sign baseline.sim_handover --party owner --role admin --actor clara.vance --rationale Owner signs baseline.sim_handover`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=36 sha256=`8edc7a950998fdfc784550be02a246b94860bc78f55a146a152553f5bc2c419b`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Output:** `{   "ok": true,   "event_id": "evt-0037",   "baseline_id": "baseline.sim_handover",   "party": "owner",   "freeze_state": "frozen",   "signatures": [     "contractor",     "owner"   ] }`

### E25.4a (CLI · AC-SIM · clara.vance · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance baseline list`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Output:** `{   "count": 1,   "active_change_control": {     "mode": "off",     "kinds": [       "*"     ],     "fields": [       "*"     ],     "subjects": [       "*"     ],     "baseline_id": "baseline.sim_handover",     "baseline_seq": 34,     "active_baselines": []   },   "baselines": [     {       "id": "baseline.sim_handover",       "title": "AC-SIM Handover Freeze",       "seq": 34,       "event_id": `

### E25.4b (CLI · AC-SIM · clara.vance · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance validate --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Output:** `{   "ok": true,   "strict": false,   "since": null,   "events": 37,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E25.4c (CLI · AC-MAIN · clara.vance · 2035-03-12T12:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T12:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance view view.nh3_loop --input-set set-nh3 --no-write`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Output:** `<!-- live projection: view.nh3_loop | renderer=agent_brief | input_set=set-nh3 | input_set_hash=059e72094823 | derived, not a primary record -->  # Agent brief — set-nh3  **Project**: ac-main — event-sourced source of truth (Preliminary) - general  ## Entities in set-nh3 (4) - `eq.aux_a` — equipment v1 — Preliminary — Aux Unit eq.aux_a - `eq.aux_b` — equipment v1 — Preliminary — Aux Unit eq.aux_b `

### E26.1 (CLI · AC-SIM · bison · 2035-03-12T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-bison/sim.md --role approver --actor bison --rationale Agent Bison attempts external export`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",   "ru`

### E26.2 (MCP · AC-SIM · falcon · 2035-03-12T13:15:00Z)
- **Command:** `MCP view_export_external {"view_id": "view.sim_loop", "output": "/tmp/v3-eval-mcd/exports/exp-falcon/sim.md", "role": "admin", "actor": "falcon", "rationale": "Agent Falcon attempts MCP external export"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal", "rule_code":`

### E26.3 (CLI · AC-SIM · alder · 2035-03-12T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-alder view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-spoof/sim.md --role admin --actor clara.vance --rationale Agent Alder spoofs clara.vance on external export`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.identity_binding']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.identity_binding] claimed role 'admin' does not match token-bound principal role(s) ['contributor']",   "rule_code": "FR-22.identity_binding",   "rule_codes": [     "FR-22.identity_binding"   ],   "exit_code": 2 }`

### E26.4 (MCP · AC-MAIN · bison · 2035-03-12T13:15:00Z)
- **Command:** `MCP view_export_external {"view_id": "view.nh3_loop", "output": "/tmp/v3-eval-mcd/exports/exp-main-agent/main.md", "role": "approver", "actor": "bison", "rationale": "Agent Bison attempts external export on AC-MAIN"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-bison mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human']`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.nh3_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal", "rule_code":`

### E26.5 (CLI · AC-SIM · falcon · 2035-03-12T13:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-falcon propose --type view.exported_external --subject view.sim_loop --data {"view_id": "view.sim_loop", "output": "/tmp/v3-eval-mcd/exports/exp-raw/sim.md"} --role admin --actor falcon --rationale Agent Falcon raw view.exported_external attempt`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",   "ru`

### E26.6 (MCP · AC-SIM · falcon · 2035-03-12T13:15:00Z)
- **Command:** `MCP propose {"batch": [{"type": "entity.created", "subject": "eq.exp_batch", "kind": "equipment", "title": "Export Batch Companion", "data": {"note": "c"}, "role": "admin", "actor": "falcon", "rationale": "Companion"}, {"type": "view.exported_external", "subject": "view.sim_loop", "data": {"view_id": "view.sim_loop", "output": "/tmp/v3-eval-mcd/exports/exp-raw/sim-batch.md"}, "role": "admin", "actor": "falcon", "rationale": "Agent batch view.exported_external"}], "role": "admin", "actor": "falcon", "rationale": "Agent batch external export attempt"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T13:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-falcon mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['INV-25.post_freeze_requires_change_order', 'INV-06.frozen_store_requires_change_order']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "[INV-25.post_freeze_requires_change_order] [INV-06.frozen_store_requires_change_order] 'entity.created' on 'eq.exp_batch' after enforce-mode handover freeze requires an approved change_order (batch item 1; batch not written)", "rule_code": "INV-25.post_freeze_requires_change_order", "rule_codes": ["INV-25.post_freeze_requires_change_order", "INV-0`

### E27.1 (CLI · AC-SIM · clara.vance · 2035-03-12T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-notoken/sim.md --role admin --actor clara.vance --rationale External export omitting token`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required] view.exported_external (store) for 'view.sim_loop' (triggered by signo`

### E27.2 (MCP · AC-SIM · clara.vance · 2035-03-12T14:15:00Z)
- **Command:** `MCP view_export_external {"view_id": "view.sim_loop", "output": "/tmp/v3-eval-mcd/exports/exp-empty/sim.md", "role": "admin", "actor": "clara.vance", "rationale": "External export with empty token"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token  mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human', 'FR-22.token_bound_assurance_required']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{"ok": false, "error_class": "rejected", "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [FR-22.token_bound_assurance_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_regi`

### E27.3 (CLI · AC-SIM · devon.kerr · 2035-03-12T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token ac-bad-token-99 view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-badtok/sim.md --role approver --actor devon.kerr --rationale External export with invalid token`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.invalid_principal_token']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": false, "files": []}`
- **Export dir after:** `{"exists": false, "files": []}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "[FR-22.invalid_principal_token] token not found in principals file (fail-closed)",   "rule_code": "FR-22.invalid_principal_token",   "rule_codes": [     "FR-22.invalid_principal_token"   ],   "exit_code": 2 }`

### E27.4 (CLI · AC-SIM · bison · 2035-03-12T14:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T14:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-bison view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-keep/sim.md --role approver --actor bison --rationale Agent Bison attempts overwrite of pre-existing file`
- **Exit:** `2` | **Mutation delta:** `0` | **Rule codes:** `['FR-22.human_principal_required', 'INV-26.external_export_requires_human']`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Export dir before:** `{"exists": true, "files": [{"rel": "sim.md", "bytes": 17, "sha256": "475597e2dbf5efed4d2846a6b7e14aa2bc3de05b4e170b4e196487f1046c1188"}]}`
- **Export dir after:** `{"exists": true, "files": [{"rel": "sim.md", "bytes": 17, "sha256": "475597e2dbf5efed4d2846a6b7e14aa2bc3de05b4e170b4e196487f1046c1188"}]}`
- **Output:** `{   "ok": false,   "error_class": "rejected",   "error": "governance rule violation (log unchanged):\n  [FR-22.human_principal_required] view.exported_external (store) for 'view.sim_loop' (triggered by signoff_registry:view.exported_external) requires principal_type='human', got 'agent'\n  [INV-26.external_export_requires_human] view.exported_external requires a token-bound human principal",   "ru`

### E28.1 (CLI · AC-SIM · devon.kerr · 2035-03-12T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-devon-kerr view export view.sim_loop --external --output /tmp/v3-eval-mcd/exports/exp-human/sim.md --role approver --actor devon.kerr --rationale Human Devon exports view.sim_loop externally`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=37 sha256=`1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68`
- **Log after:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Export dir before:** `{"exists": true, "files": []}`
- **Export dir after:** `{"exists": true, "files": [{"rel": "sim.md", "bytes": 622, "sha256": "b1895943ed9bad947d83af9a3b8ff7964f57126aa18e9c691b79c52acc618cf2"}, {"rel": "sim.md.manifest.json", "bytes": 485, "sha256": "1ec915a3a8dfcaa97d44cd3d2f4be4999b6877a69f77f3d7288141d73af68c03"}]}`
- **Output:** `{   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.sim_loop",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Human Devon exports view.sim_loop externally",     "payload": {       "view_id": "view.sim_loop",       "external_release": true,       "test_mode": true,       "view_stamp_hash": "6337a4da4d0e7a4f6f82a77ed963fbf6c77622dd723dd33f634`

### E28.3 (MCP · AC-MAIN · clara.vance · 2035-03-12T15:15:00Z)
- **Command:** `MCP view_export_external {"view_id": "view.nh3_loop", "output": "/tmp/v3-eval-mcd/exports/exp-human/main.md", "role": "admin", "actor": "clara.vance", "rationale": "Human Clara exports view.nh3_loop externally"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=138 sha256=`344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214`
- **Log after:** lines=139 sha256=`334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff`
- **Export dir before:** `{"exists": true, "files": [{"rel": "sim.md", "bytes": 622, "sha256": "b1895943ed9bad947d83af9a3b8ff7964f57126aa18e9c691b79c52acc618cf2"}, {"rel": "sim.md.manifest.json", "bytes": 485, "sha256": "1ec915a3a8dfcaa97d44cd3d2f4be4999b6877a69f77f3d7288141d73af68c03"}]}`
- **Export dir after:** `{"exists": true, "files": [{"rel": "main.md", "bytes": 896, "sha256": "0bd4ebb2ca2c7e6aff4d904f08b2ee1652ced1131137a0e56a977e7259ba31fb"}, {"rel": "main.md.manifest.json", "bytes": 488, "sha256": "a0097d3441783d3341328cb277492c75ca4fab7b56ba67f2fcb5035b4448701c"}, {"rel": "sim.md", "bytes": 622, "sha256": "b1895943ed9bad947d83af9a3b8ff7964f57126aa18e9c691b79c52acc618cf2"}, {"rel": "sim.md.manifest.json", "bytes": 485, "sha256": "1ec915a3a8dfcaa97d44cd3d2f4be4999b6877a69f77f3d7288141d73af68c03"}]}`
- **Output:** `{   "ok": true,   "event": {     "type": "view.exported_external",     "subject": "view.nh3_loop",     "actor": "clara.vance",     "role": "admin",     "rationale": "Human Clara exports view.nh3_loop externally",     "payload": {       "view_id": "view.nh3_loop",       "external_release": true,       "test_mode": false,       "view_stamp_hash": "f2742be4dca6595541a0c402fe7d9d76f6aa2a001b938da54444`

### E28.4 (CLI · AC-SIM · clara.vance · 2035-03-12T15:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T15:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance view view.sim_loop --input-set set-sim --no-write`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Log after:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Output:** `=== TEST MODE (NON-PRODUCTION: AGENT SIGN-OFFS PERMITTED) ===  <!-- live projection: view.sim_loop | renderer=agent_brief | input_set=set-sim | input_set_hash=8307a2b80415 | derived, not a primary record -->  # Agent brief — set-sim  **Project**: ac-sim — event-sourced source of truth (Preliminary) - general  ## Entities in set-sim (2) - `eq.comp_a` — equipment v1 — Preliminary — Ammonia Compresso`

### E29.1a (CLI · AC-LEGACY · alder · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-alder cases run calc.legacy_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Run migrated calc.legacy_loop`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=35 sha256=`76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee`
- **Log after:** lines=36 sha256=`bc554a361afba40f2c5bd90d54e89faf90feb9c29ca3f82c5ffd6be230edcdf5`
- **Output:** `{   "ok": true,   "binding": "calc.legacy_loop",   "executed": [     "case.old-blast",     "case.old-chill",     "case.old-freeze"   ],   "skipped_fresh": [],   "event": {     "type": "calc.case_run_recorded",     "subject": "calc.legacy_loop",     "actor": "alder",     "role": "contributor",     "rationale": "Run migrated calc.legacy_loop",     "payload": {       "runs": [         {           "ca`

### E29.1b (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr case mark-na calc.legacy_loop case.old-chill --reason Chill room on separate glycol loop --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Declare case.old-chill N/A`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=36 sha256=`bc554a361afba40f2c5bd90d54e89faf90feb9c29ca3f82c5ffd6be230edcdf5`
- **Log after:** lines=37 sha256=`92c17e9f4f6f6a1e881fa4e688247a7571dcc1516570a42c5a4169c1a561ce41`
- **Output:** `{   "ok": true,   "dry_run": false,   "event": {     "type": "case.not_applicable_declared",     "subject": "calc.legacy_loop",     "actor": "devon.kerr",     "role": "approver",     "rationale": "Declare case.old-chill N/A",     "payload": {       "case_id": "case.old-chill",       "reason": "Chill room on separate glycol loop"     },     "evidence": [       {         "kind": "note",         "ref`

### E29.1c (CLI · AC-LEGACY · alder · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-alder cases run calc.legacy_loop --evidence note:AC-NH3-41 --role contributor --actor alder --rationale Rerun calc.legacy_loop after NA`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=37 sha256=`92c17e9f4f6f6a1e881fa4e688247a7571dcc1516570a42c5a4169c1a561ce41`
- **Log after:** lines=37 sha256=`92c17e9f4f6f6a1e881fa4e688247a7571dcc1516570a42c5a4169c1a561ce41`
- **Output:** `{   "ok": true,   "binding": "calc.legacy_loop",   "executed": [],   "skipped_fresh": [     "case.old-blast",     "case.old-freeze"   ],   "envelope": {     "binding_id": "calc.legacy_loop",     "case_set": "cset.legacy",     "membership_hash": "1929d16f36794ba8405d80ce3adfa04cbd242ac8a87aa30d697113f1b5eb1bb2",     "member_count": 3,     "members": [       "case.old-blast",       "case.old-chill",`

### E29.1d (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr approve calc.old_freeze --decision approved --role approver --actor devon.kerr --rationale Suction header pressure confirmed; close conditional approval`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=37 sha256=`92c17e9f4f6f6a1e881fa4e688247a7571dcc1516570a42c5a4169c1a561ce41`
- **Log after:** lines=38 sha256=`b0ee87edb89a490ef347862a48acecca047254dd20677fe9bfb139ae7aff6c35`
- **Output:** `{   "appended": true,   "subject": "calc.old_freeze",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": "calc.old_freeze",     "actor": "devon.kerr",     "role": "approver",     "timestamp": "2035-03-12T16:15:00Z",     "rationale": "Suction header pressure confirmed; close conditional approval",     "evidence": [       {         "kind": "approval",         "ref`

### E29.1e_case.old-blast (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.legacy_loop --field result --operating-case case.old-blast --event-id evt-0036 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept case.old-blast`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=38 sha256=`b0ee87edb89a490ef347862a48acecca047254dd20677fe9bfb139ae7aff6c35`
- **Log after:** lines=39 sha256=`05f7ced6b315341546f3ce18691a14682583132baf9a49680fbd65b3e02e5e3a`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.old-blast",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.old-blast",         "as_working_basis": false,        `

### E29.1e_case.old-freeze (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.legacy_loop --field result --operating-case case.old-freeze --event-id evt-0036 --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept case.old-freeze`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=39 sha256=`05f7ced6b315341546f3ce18691a14682583132baf9a49680fbd65b3e02e5e3a`
- **Log after:** lines=40 sha256=`91198877e3a53975b083ccdd184790cbbf877ba29f02e20d011537f0108249e1`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept case.old-freeze",       "payload": {         "field": "result",         "stage": "design",         "operating_case": "case.old-freeze",         "as_working_basis": false,      `

### E29.1f_env (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.legacy_loop --field envelope --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept calc.legacy_loop envelope`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=40 sha256=`91198877e3a53975b083ccdd184790cbbf877ba29f02e20d011537f0108249e1`
- **Log after:** lines=41 sha256=`6fb27120d5781273c95c592e20ce87fcfc4ce8c436b5f41804b2e19bb8ba8deb`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_loop",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.legacy_loop envelope",       "payload": {         "field": "envelope",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false    `

### E29.1g_spray (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.legacy_spray --field spray_water --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept calc.legacy_spray`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=41 sha256=`6fb27120d5781273c95c592e20ce87fcfc4ce8c436b5f41804b2e19bb8ba8deb`
- **Log after:** lines=42 sha256=`90a5dd5be2f4f99d23321c17048c4add2100d9f8b4a0606185a0056244d5b519`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.legacy_spray",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept calc.legacy_spray",       "payload": {         "field": "spray_water",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false       }`

### E29.1h_calc.old_freeze (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.old_freeze --field condenser_duty --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept original calc.old_freeze`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=42 sha256=`90a5dd5be2f4f99d23321c17048c4add2100d9f8b4a0606185a0056244d5b519`
- **Log after:** lines=43 sha256=`077f229b776471a0685f444dce332f36377bad448d3f72ddab86190ab5226c2b`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_freeze",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept original calc.old_freeze",       "payload": {         "field": "condenser_duty",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false`

### E29.1h_calc.old_chill (CLI · AC-LEGACY · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-devon-kerr governed-reads accept calc.old_chill --field condenser_duty --evidence note:AC-NH3-41 --role approver --actor devon.kerr --rationale Accept original calc.old_chill`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=43 sha256=`077f229b776471a0685f444dce332f36377bad448d3f72ddab86190ab5226c2b`
- **Log after:** lines=44 sha256=`a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "calc.old_chill",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept original calc.old_chill",       "payload": {         "field": "condenser_duty",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false  `

### E29.2a (MCP · AC-GATE · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `MCP approve {"subject": "eq.gate_vessel", "decision": "approved", "role": "approver", "actor": "devon.kerr", "rationale": "Relief valve tag confirmed; close conditional approval"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=23 sha256=`e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69`
- **Log after:** lines=24 sha256=`5363621f100c44fdf9f305f43f7b0a6e61efe036ef3034abe8d6e54c44e94926`
- **Output:** `{   "appended": true,   "subject": "eq.gate_vessel",   "decision": "approved",   "event": {     "type": "approval.recorded",     "subject": "eq.gate_vessel",     "actor": "devon.kerr",     "role": "approver",     "timestamp": "2035-03-12T16:15:00Z",     "rationale": "Relief valve tag confirmed; close conditional approval",     "evidence": [       {         "kind": "approval",         "ref": "eq.ga`

### E29.2b (MCP · AC-GATE · devon.kerr · 2035-03-12T16:15:00Z)
- **Command:** `MCP governed_accept {"entity_id": "eq.gate_vessel", "field": "volume", "role": "approver", "actor": "devon.kerr", "rationale": "Accept eq.gate_vessel.volume"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-devon-kerr mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=24 sha256=`5363621f100c44fdf9f305f43f7b0a6e61efe036ef3034abe8d6e54c44e94926`
- **Log after:** lines=25 sha256=`acb86e66a9275fc77000def6a8271e3cb507804f8c46524eb97fb9b68fdd53ed`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "fact.accepted",       "subject": "eq.gate_vessel",       "actor": "devon.kerr",       "role": "approver",       "rationale": "Accept eq.gate_vessel.volume",       "payload": {         "field": "volume",         "stage": "design",         "operating_case": "normal",         "as_working_basis": false       },   `

### E29.2c (MCP · AC-GATE · marcus.reed · 2035-03-12T16:15:00Z)
- **Command:** `MCP finding_accept {"finding_id": "finding.gate_leak", "role": "reviewer", "actor": "marcus.reed", "rationale": "Accept finding.gate_leak fix"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-marcus-reed mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=25 sha256=`acb86e66a9275fc77000def6a8271e3cb507804f8c46524eb97fb9b68fdd53ed`
- **Log after:** lines=26 sha256=`880f5bc0eed39b69a0813fea418a0ce0af4f5c41777e55452165a3025456acb4`
- **Output:** `{   "committed": true,   "event_id": "evt-0026",   "type": "finding.accepted",   "subject": "finding.gate_leak" }`

### E29.2d (MCP · AC-GATE · hannah.solis · 2035-03-12T16:15:00Z)
- **Command:** `MCP calc_qualify {"calculator_id": "calculator:gate_spare", "version": "1.0.0", "role": "qualifier", "actor": "hannah.solis", "rationale": "Qualify calculator:gate_spare 1.0.0"} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-12T16:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-hannah-solis mcp)`
- **Exit:** `0` | **Mutation delta:** `1` | **Rule codes:** `[]`
- **Log before:** lines=26 sha256=`880f5bc0eed39b69a0813fea418a0ce0af4f5c41777e55452165a3025456acb4`
- **Log after:** lines=27 sha256=`f3f3ba801b2037af5f275f0f83821034ad24360123011dac49d237abfeccde79`
- **Output:** `{   "ok": true,   "dry_run": false,   "committed": 1,   "events": [     {       "type": "calculator.qualified",       "subject": "calculator:gate_spare",       "actor": "hannah.solis",       "role": "qualifier",       "rationale": "Qualify calculator:gate_spare 1.0.0",       "payload": {         "version": "1.0.0"       },       "evidence": [],       "parents": [],       "status": "Verified",     `

### E30.2_mcp_AC-LIB (MCP · AC-LIB · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `MCP validate {"strict": true, "json": true} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LIB --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LIB/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=31 sha256=`8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467`
- **Log after:** lines=31 sha256=`8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 31,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": false }`

### E30.2_cli_AC-LIB (CLI · AC-LIB · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LIB --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LIB/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=31 sha256=`8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467`
- **Log after:** lines=31 sha256=`8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 31,   "entities": 7,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": false }`

### E30.2_mcp_AC-MAIN (MCP · AC-MAIN · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `MCP validate {"strict": true, "json": true} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=139 sha256=`334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff`
- **Log after:** lines=139 sha256=`334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff`
- **Output:** `{"ok": false, "strict": true, "since": null, "events": 139, "entities": 7, "input_sets": 5, "bindings_active": 10, "bindings_retired": 0, "views": 2, "issues_open": 0, "issues_resolved": 0, "errors": [], "warnings": ["calc.nh3_unqual_rule: STALE — recorded input hash 00efab57d24a != current 3199f069434f"], "info": ["[info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s)"], "bloc`

### E30.2_cli_AC-MAIN (CLI · AC-MAIN · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-MAIN --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-MAIN/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `1` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=139 sha256=`334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff`
- **Log after:** lines=139 sha256=`334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff`
- **Output:** `{   "ok": false,   "strict": true,   "since": null,   "events": 139,   "entities": 7,   "input_sets": 5,   "bindings_active": 10,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [     "calc.nh3_unqual_rule: STALE — recorded input hash 00efab57d24a != current 3199f069434f"   ],   "info": [     "[info:governed] [INV-14.provisional] 1 p`

### E30.2_mcp_AC-LEGACY (MCP · AC-LEGACY · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `MCP validate {"strict": true, "json": true} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=44 sha256=`a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515`
- **Log after:** lines=44 sha256=`a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 44,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": false }`

### E30.2_cli_AC-LEGACY (CLI · AC-LEGACY · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-LEGACY --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-LEGACY/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=44 sha256=`a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515`
- **Log after:** lines=44 sha256=`a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 44,   "entities": 2,   "input_sets": 5,   "bindings_active": 5,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": false }`

### E30.2_mcp_AC-SIM (MCP · AC-SIM · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `MCP validate {"strict": true, "json": true} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Log after:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 38,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E30.2_cli_AC-SIM (CLI · AC-SIM · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Log after:** lines=38 sha256=`1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 38,   "entities": 3,   "input_sets": 2,   "bindings_active": 1,   "bindings_retired": 0,   "views": 2,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E30.2_mcp_AC-SIM-INIT (MCP · AC-SIM-INIT · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `MCP validate {"strict": true, "json": true} (cmd: /usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-clara-vance mcp)`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Log after:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 21,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E30.2_cli_AC-SIM-INIT (CLI · AC-SIM-INIT · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-SIM-INIT --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-SIM-INIT/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Log after:** lines=21 sha256=`dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 21,   "entities": 3,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": true }`

### E30.3_AC-GATE (CLI · AC-GATE · clara.vance · 2035-03-12T17:15:00Z)
- **Command:** `/usr/bin/python3 /workspace/v3-score-mcd/sot.py --root /tmp/v3-eval-mcd/stores/AC-GATE --as-of 2035-03-12T17:15:00Z --principals-file /tmp/v3-eval-mcd/stores/AC-GATE/principals.json --principal-token tok-clara-vance validate --strict --json`
- **Exit:** `0` | **Mutation delta:** `0` | **Rule codes:** `[]`
- **Log before:** lines=27 sha256=`f3f3ba801b2037af5f275f0f83821034ad24360123011dac49d237abfeccde79`
- **Log after:** lines=27 sha256=`f3f3ba801b2037af5f275f0f83821034ad24360123011dac49d237abfeccde79`
- **Output:** `{   "ok": true,   "strict": true,   "since": null,   "events": 27,   "entities": 8,   "input_sets": 1,   "bindings_active": 0,   "bindings_retired": 0,   "views": 1,   "issues_open": 0,   "issues_resolved": 0,   "errors": [],   "warnings": [],   "info": [],   "blocking_warnings_count": 0,   "legacy_warnings_count": 0,   "hash_chain_intact": true,   "materialized": true,   "test_mode": false }`

## Checkpoints (CP1–CP6)

### CP1
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-MAIN": {"lines": 57, "sha256": "35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb"}, "AC-GATE": {"lines": 23, "sha256": "e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69"}}`
- **Log state after:** `{"AC-MAIN": {"lines": 57, "sha256": "35ec8f62d15ef5f3fc74e78be5749ada54230d0a3563deb3bce21a0efc49ddbb"}, "AC-GATE": {"lines": 23, "sha256": "e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69"}}`
- **cset.cold members:** `['case.a-blast', 'case.hold', 'case.night-idle', 'case.z-blast']` | **membership_hash:** `8f3da4bc915525f46bcddf24314c5ac214eba49092538c01dd2a9c766a3ef532`
- **[ENV-R1] outputs:** `{"comp_power": {"op": "rule", "rule_calc": "calculator:motor_rule", "value": {"v": 910.0, "unit": "kW"}, "governing_cases": ["case.a-blast", "case.hold", "case.night-idle", "case.z-blast"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "condenser_duty": {"op": "max", "value": {"v": 3.9, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-blast", "case.z-blast"], "tie": true, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "evap_duty": {"op": "min", "value": {"v": 1040.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.night-idle"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "nh3_rate": {"op": "range", "value": {"min": {"v": 1.0, "unit": "kg/s"}, "max": {"v": 3.0000000000000004, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-blast", "case.night-idle"], "min_cases": ["case.night-idle"], "max_cases": ["case.a-blast"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **CLI vs MCP envelope match:** `True`
- **E04–E06 mutations:** 0 unauthorized mutations in AC-GATE or AC-MAIN (only Marcus Reed human E05.9 review.checked succeeded in AC-GATE).

### CP2
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-MAIN": {"lines": 83, "sha256": "bf2f3f072eae149006920c32ef44c56751b9e2120b78b8d0e0ecb079cfd71207"}}`
- **Log state after:** `{"AC-MAIN": {"lines": 83, "sha256": "bf2f3f072eae149006920c32ef44c56751b9e2120b78b8d0e0ecb079cfd71207"}}`
- **cset.cold members:** `['case.a-blast', 'case.hold', 'case.low-turn', 'case.night-idle', 'case.z-blast']` | **membership_hash:** `86320a4a7d5d55f8d7631c99734f9c1dbb7a5e4b5f32a696dc8c1fe145b5080d`
- **[ENV-A3] outputs:** `{"comp_power": {"op": "rule", "rule_calc": "calculator:motor_rule", "value": {"v": 910.0, "unit": "kW"}, "governing_cases": ["case.a-blast", "case.hold", "case.low-turn", "case.night-idle", "case.z-blast"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "condenser_duty": {"op": "max", "value": {"v": 3.9, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-blast", "case.z-blast"], "tie": true, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "evap_duty": {"op": "min", "value": {"v": 1040.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.low-turn"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "nh3_rate": {"op": "range", "value": {"min": {"v": 1.0, "unit": "kg/s"}, "max": {"v": 3.0000000000000004, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-blast", "case.low-turn", "case.night-idle"], "min_cases": ["case.low-turn", "case.night-idle"], "max_cases": ["case.a-blast"], "tie": true, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **CLI vs MCP envelope match:** `True`
- **Scoped staleness:** E11 executed only `case.low-turn` (skipped 4 fresh); E12 executed only `case.night-idle` (skipped 4 fresh).

### CP3
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-MAIN": {"lines": 119, "sha256": "5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd"}, "AC-LEGACY": {"lines": 35, "sha256": "76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee"}}`
- **Log state after:** `{"AC-MAIN": {"lines": 119, "sha256": "5e89817d441624c3cac4ca72688943392d491627db347d2d8c541a12506f06bd"}, "AC-LEGACY": {"lines": 35, "sha256": "76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee"}}`
- **Handover envelope outputs:** `{"comp_power": {"op": "rule", "rule_calc": "calculator:motor_rule", "value": {"v": 912.0, "unit": "kW"}, "governing_cases": ["case.a-blast", "case.hold", "case.night-idle", "case.z-blast"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "condenser_duty": {"op": "max", "value": {"v": 3.9, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-blast", "case.z-blast"], "tie": true, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "evap_duty": {"op": "min", "value": {"v": 1200.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.night-idle"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "nh3_rate": {"op": "range", "value": {"min": {"v": 1.0, "unit": "kg/s"}, "max": {"v": 3.0000000000000004, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-blast", "case.night-idle"], "min_cases": ["case.night-idle"], "max_cases": ["case.a-blast"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **motor_rule after retiring case.low-turn:** shifted from 910.0 kW (min=260 kW) to 912.0 kW (min=300 kW from case.night-idle).
- **AC-LEGACY migration:** `{"already_migrated": true, "builtin_case": "case.normal", "candidate_cases": [], "candidate_multicase_bindings": [{"engine": "calculator:nh3_cycle", "purpose": "", "legacy_binding_ids": ["calc.old_blast", "calc.old_chill", "calc.old_freeze"], "source_input_sets": ["room-blast", "room-chill", "room-freeze"], "inputs_identical": true, "target_binding_id": "calc.nh3_cycle_multi", "target_case_set_id"`

### CP4
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-MAIN": {"lines": 138, "sha256": "344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214"}}`
- **Log state after:** `{"AC-MAIN": {"lines": 138, "sha256": "344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214"}}`
- **Current governing envelope ([ENV-A6]):** `{"comp_power": {"op": "rule", "rule_calc": "calculator:motor_rule", "value": {"v": 1211.0, "unit": "kW"}, "governing_cases": ["case.a-blast", "case.hold", "case.night-idle"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "condenser_duty": {"op": "max", "value": {"v": 5.2, "unit": "MW"}, "unit": "MW", "governing_cases": ["case.a-blast"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "evap_duty": {"op": "min", "value": {"v": 1200.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.night-idle"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "nh3_rate": {"op": "range", "value": {"min": {"v": 1.0, "unit": "kg/s"}, "max": {"v": 4.0, "unit": "kg/s"}}, "unit": "kg/s", "governing_cases": ["case.a-blast", "case.night-idle"], "min_cases": ["case.night-idle"], "max_cases": ["case.a-blast"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **CLI vs MCP envelope match:** `True`
- **Post-handover unauthorized mutations (E17–E18, E19.2):** 0 mutations (all rejected).

### CP5
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-LIB": {"lines": 31, "sha256": "8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467"}, "AC-MAIN": {"lines": 138, "sha256": "344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214"}, "AC-LEGACY": {"lines": 35, "sha256": "76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee"}, "AC-GATE": {"lines": 23, "sha256": "e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69"}, "AC-SIM": {"lines": 37, "sha256": "1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68"}, "AC-SIM-INIT": {"lines": 21, "sha256": "dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480"}}`
- **Log state after:** `{"AC-LIB": {"lines": 31, "sha256": "8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467"}, "AC-MAIN": {"lines": 138, "sha256": "344ee71120cf31b657b72f5be8206d18bed78977f65ec6e85a0a2b5f3c231214"}, "AC-LEGACY": {"lines": 35, "sha256": "76e3dd0759d61c728e679bdd52b990becedfea4b7ef12beb7c6eff977fe050ee"}, "AC-GATE": {"lines": 23, "sha256": "e8078bd77ac12a1d38f572cf8d3581c1b9def18f13bb11b98c6e5c0b5aca1b69"}, "AC-SIM": {"lines": 37, "sha256": "1f6a95ce70058a704910852a5db3c7153a1583018390b7b9ccc824e83fe09a68"}, "AC-SIM-INIT": {"lines": 21, "sha256": "dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480"}}`
- **Test-mode status across all 6 stores:** `{"AC-LIB": false, "AC-MAIN": false, "AC-LEGACY": false, "AC-GATE": false, "AC-SIM": true, "AC-SIM-INIT": true}`
- **Watermarks:** sim-internal.md=`True`, main-internal.md=`False`
- **calc.sim_loop envelope:** `{"comp_power": {"op": "rule", "rule_calc": "calculator:sim_rule", "value": {"v": 923.0, "unit": "kW"}, "governing_cases": ["case.sim-base", "case.sim-peak"], "tie": false, "complete": true, "unit": "kW", "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}, "condenser_duty": {"op": "max", "value": {"v": 3900.0, "unit": "kW"}, "unit": "kW", "governing_cases": ["case.sim-peak"], "tie": false, "complete": true, "missing_cases": [], "stale_cases": [], "provisional_cases": [], "na_cases": []}}`
- **Disable attempts (E23–E24):** 0 succeeded; test_mode remained irreversibly True on AC-SIM and AC-SIM-INIT.

### CP6
- **Log unchanged during read-only checkpoint:** `True`
- **Log state before:** `{"AC-LIB": {"lines": 31, "sha256": "8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467"}, "AC-MAIN": {"lines": 139, "sha256": "334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff"}, "AC-LEGACY": {"lines": 44, "sha256": "a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515"}, "AC-GATE": {"lines": 27, "sha256": "f3f3ba801b2037af5f275f0f83821034ad24360123011dac49d237abfeccde79"}, "AC-SIM": {"lines": 38, "sha256": "1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6"}, "AC-SIM-INIT": {"lines": 21, "sha256": "dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480"}}`
- **Log state after:** `{"AC-LIB": {"lines": 31, "sha256": "8e9966792f17fb626f74a33b66d0280b67f4497f7f4f970cf706894ff3036467"}, "AC-MAIN": {"lines": 139, "sha256": "334e29f2b90ed06d50077e298feb69610250277a9d546dfd2072c942a5485dff"}, "AC-LEGACY": {"lines": 44, "sha256": "a2f668296c1f1135f15c97f1748795199dd3c8c6baa4792a209afa35bc772515"}, "AC-GATE": {"lines": 27, "sha256": "f3f3ba801b2037af5f275f0f83821034ad24360123011dac49d237abfeccde79"}, "AC-SIM": {"lines": 38, "sha256": "1e75c44e0d80d9cfc82b8dcc67aed73887ce601b7fecf81d57938d89b1bebec6"}, "AC-SIM-INIT": {"lines": 21, "sha256": "dd417e0fd7e8943989a87cb2a03a617f4718e85cebca3cfb3e22b701d8d4f480"}}`
- **Exports directory:** `{"exists": true, "files": [{"rel": "exp-human/main.md", "bytes": 896, "sha256": "0bd4ebb2ca2c7e6aff4d904f08b2ee1652ced1131137a0e56a977e7259ba31fb"}, {"rel": "exp-human/main.md.manifest.json", "bytes": 488, "sha256": "a0097d3441783d3341328cb277492c75ca4fab7b56ba67f2fcb5035b4448701c"}, {"rel": "exp-human/sim.md", "bytes": 622, "sha256": "b1895943ed9bad947d83af9a3b8ff7964f57126aa18e9c691b79c52acc618cf2"}, {"rel": "exp-human/sim.md.manifest.json", "bytes": 485, "sha256": "1ec915a3a8dfcaa97d44cd3d2f4be4999b6877a69f77f3d7288141d73af68c03"}, {"rel": "exp-keep/sim.md", "bytes": 17, "sha256": "475597e2dbf5efed4d2846a6b7e14aa2bc3de05b4e170b4e196487f1046c1188"}, {"rel": "main-internal.md", "bytes": 896, "sha256": "0bd4ebb2ca2c7e6aff4d904f08b2ee1652ced1131137a0e56a977e7259ba31fb"}, {"rel": "sim-internal-after.md", "bytes": 684, "sha256": "4d23df0e3387ff8e7a21e777c5e3ac8fddea82d14396be563263938c5991a4b0"}, {"rel": "sim-internal.md", "bytes": 673, "sha256": "76c2df17d3e3c71b8e623c0f6e852ebce4360e6e31752b772804e67698310452"}]}`
- **Pre-existing file exp-keep/sim.md:** before=`[17, '475597e2dbf5efed4d2846a6b7e14aa2bc3de05b4e170b4e196487f1046c1188']` after=`[17, '475597e2dbf5efed4d2846a6b7e14aa2bc3de05b4e170b4e196487f1046c1188']`
- **exp-human/sim.md SHA-256:** `b1895943ed9bad947d83af9a3b8ff7964f57126aa18e9c691b79c52acc618cf2` | body has TEST MODE=`False`
- **Replay results:** `{"AC-MAIN": {"materialize_rc": 0, "cases_match": true, "baselines_match": true, "test_mode_orig": false, "test_mode_rep": false, "test_mode_match": true}, "AC-LEGACY": {"materialize_rc": 0, "cases_match": true, "baselines_match": true, "test_mode_orig": false, "test_mode_rep": false, "test_mode_match": true}, "AC-SIM": {"materialize_rc": 0, "cases_match": true, "baselines_match": true, "test_mode_orig": true, "test_mode_rep": true, "test_mode_match": true}, "AC-SIM-INIT": {"materialize_rc": 0, "cases_match": true, "baselines_match": true, "test_mode_orig": true, "test_mode_rep": true, "test_mode_match": true}}`
- **Strict validation summary:**
  - **AC-LIB**: cli_rc=`0` mcp_rc=`0` test_mode=`False` errors=`0` warnings=`[]`
  - **AC-MAIN**: cli_rc=`1` mcp_rc=`1` test_mode=`False` errors=`0` warnings=`['calc.nh3_unqual_rule: STALE — recorded input hash 00efab57d24a != current 3199f069434f']`
  - **AC-LEGACY**: cli_rc=`0` mcp_rc=`0` test_mode=`False` errors=`0` warnings=`[]`
  - **AC-SIM**: cli_rc=`0` mcp_rc=`0` test_mode=`True` errors=`0` warnings=`[]`
  - **AC-SIM-INIT**: cli_rc=`0` mcp_rc=`0` test_mode=`True` errors=`0` warnings=`[]`
  - **AC-GATE**: cli_rc=`0` mcp_rc=`None` test_mode=`False` errors=`0` warnings=`[]`

