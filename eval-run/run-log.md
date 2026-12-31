# Governed Reads Blind Evaluation Run Log (govreadsb)

- **Branch:** `v3/governed-reads-evalb`
- **Commit under test:** `50e4e40`
- **Stores:** `/tmp/govreadsb/sr-310`, `/tmp/govreadsb/sr-205` (initialized with `v3.1.0` then opened with `50e4e40`), `/tmp/govreadsb/sr-480`
- **Principals:** Ines Moreau (`admin`, human, `owner`), Dario Kovac (`approver`, human, `contractor`), Hana Okoye (`reviewer`, human, `client`), Felix Brandt (`contributor`, human), Kestrel (`contributor`, agent), Plover (`contributor`, agent).

## Event-by-Event Results (E01–E30)

| Step | Interface | Result | Exit | Rule Code | Event ID | Description |
|---|---|---|---:|---|---|---|
| E01.1 | cli | REJECTED | 2 | `INV-23.not_migrated` | - | Ines CLI dispose [M-NEW] on unmigrated SR-205 |
| E01.2 | mcp:governed_classify | REJECTED | 2 | `INV-23.not_migrated` | - | Ines MCP classify view.sr205:meter on unmigrated SR-205 |
| E02.1 | mcp:governed_accept | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario MCP accept [M-NEW] on unmigrated SR-205 |
| E02.2 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario CLI issue-view view.sr205 Rev 0 on unmigrated SR-205 |
| E03.1 | cli | ACCEPTED | 0 | `-` | - | Kestrel CLI preview governed-reads migrate on SR-205 |
| E03.2 | cli | REJECTED | 2 | `INV-23.not_migrated` | - | Kestrel CLI read eq.meter_m201 --read-mode baseline:baseline.sr205_original on unmigrated SR-205 |
| E03.3 | cli | ACCEPTED | 0 | `-` | - | Kestrel CLI read eq.meter_m201 with no read mode on unmigrated SR-205 |
| E03.4 | cli | REJECTED | 2 | `INV-23.migration_requires_authority` | - | Felix Brandt CLI migrate --apply on SR-205 |
| E04.1 | mcp:governed_migrate | REJECTED | 2 | `INV-23.migration_requires_authority` | - | Kestrel MCP governed_migrate apply=true on SR-205 |
| E05.1 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario Kovac CLI migrate --apply on SR-205 |
| E06.0 | cli | ACCEPTED | 0 | `-` | evt-0013 | Ines creates baseline.sr310_ifd |
| E06.1 | cli | ACCEPTED | 0 | `-` | evt-0014 | Ines signs baseline.sr310_ifd |
| E06.2 | cli | ACCEPTED | 0 | `-` | - | Kestrel reads eq.scrubber_s314.vessel_height after 1 of 2 signatures |
| E06.3 | cli | ACCEPTED | 0 | `-` | evt-0015 | Hana signs baseline.sr310_ifd |
| E07.1a | cli | ACCEPTED | 0 | `-` | evt-0016 | Plover creates eq.ground_g319 frost_depth=1.35 m estimate |
| E07.1b | cli | ACCEPTED | 0 | `-` | evt-0017 | Ines accepts eq.ground_g319.frost_depth as working-basis |
| E07.2a | cli | ACCEPTED | 0 | `-` | evt-0018 | Kestrel creates eq.bypass_b320 [B-EST] 17.5 m |
| E07.2b | mcp:propose | ACCEPTED | 0 | `-` | evt-0019 | Plover MCP records [B-VEND] 19.25 m for eq.bypass_b320 |
| E07.3a | cli | ACCEPTED | 0 | `-` | evt-0020 | Kestrel creates eq.station_s330 with 3 $fact_ref pointers |
| E07.3b1 | cli | ACCEPTED | 0 | `-` | evt-0021 | Ines accepts eq.station_s330.frost_depth |
| E07.3b2 | cli | ACCEPTED | 0 | `-` | evt-0022 | Ines accepts eq.station_s330.discharge_pressure |
| E07.3b3 | cli | ACCEPTED | 0 | `-` | evt-0023 | Ines accepts eq.station_s330.bypass_length |
| E07.4a | cli | ACCEPTED | 0 | `-` | evt-0024 | Plover creates eq.control_c331 frost_depth ref |
| E07.4b | cli | ACCEPTED | 0 | `-` | evt-0025 | Ines accepts eq.control_c331.frost_depth |
| E08.c1 | cli | ACCEPTED | 0 | `-` | evt-0026 | Kestrel binds calc.cooler_design from governing read |
| E08.c2 | cli | ACCEPTED | 0 | `-` | evt-0027 | Kestrel binds calc.temperature_alarm from governing read |
| E08.c3 | cli | ACCEPTED | 0 | `-` | evt-0028 | Kestrel binds calc.fuel_daily from governing read |
| E08.c4 | cli | ACCEPTED | 0 | `-` | evt-0029 | Kestrel binds calc.pressure_note from governing read |
| E08.v1 | cli | ACCEPTED | 0 | `-` | evt-0030 | Ines classifies view.sr310_pfd:discharge_callout display_only |
| E08.v2 | cli | ACCEPTED | 0 | `-` | evt-0031 | Ines classifies view.sr310_pfd:fuel_callout display_only |
| E08.v3 | cli | ACCEPTED | 0 | `-` | evt-0032 | Ines classifies view.sr310_pfd:cooler_design judgement |
| E08.v4 | cli | ACCEPTED | 0 | `-` | evt-0033 | Ines classifies view.sr310_pfd:scrubber_height judgement |
| E08.cj1 | cli | ACCEPTED | 0 | `-` | evt-0034 | Ines classifies calc.cooler_design judgement |
| E08.cj2 | cli | ACCEPTED | 0 | `-` | evt-0035 | Ines classifies calc.temperature_alarm judgement |
| E08.cj3 | cli | ACCEPTED | 0 | `-` | evt-0036 | Ines classifies calc.fuel_daily judgement |
| E08.line1 | mcp:governed_classify | ACCEPTED | 0 | `-` | evt-0037 | Ines MCP classifies view.sr310_line:fuel_repeat display_only |
| E09.1 | cli | ACCEPTED | 0 | `-` | evt-0038 | Ines issues view.sr310_pfd Rev 0 (5 items) |
| E09.2 | cli | ACCEPTED | 0 | `-` | evt-0039 | Ines issues view.sr310_line Rev 0 (fuel_repeat) |
| E10.1 | cli | ACCEPTED | 0 | `-` | evt-0007 | Ines creates baseline.sr480_handover |
| E10.2 | cli | ACCEPTED | 0 | `-` | evt-0008 | Ines signs baseline.sr480_handover |
| E10.3 | cli | ACCEPTED | 0 | `-` | evt-0009 | Hana signs baseline.sr480_handover |
| E11.1 | cli | REJECTED | 2 | `INV-23.change_order_required_after_handover` | - | Ines CLI accept 5.9 m post-handover without change order |
| E12.1 | cli | ACCEPTED | 0 | `-` | evt-0010 | Kestrel opens change_order.sr480_extension |
| E12.2 | mcp:governed_accept | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario MCP accept 5.9 m citing unapproved change_order.sr480_extension |
| E13.1 | mcp:propose | ACCEPTED | 0 | `-` | evt-0040 | Plover MCP records [DP-SITE] 6.725 MPag |
| E13.2 | cli | ACCEPTED | 0 | `-` | evt-0041 | Kestrel CLI records [DP-VEND] 6.95 MPag |
| E13.3 | cli | ACCEPTED | 0 | `-` | evt-0042 | Plover CLI records [SC-SURVEY] 4.15 m |
| E14.1 | cli | REJECTED | 2 | `INV-23.acceptance_requires_authority` | - | Felix Brandt CLI accept [DP-SITE] |
| E15.1 | mcp:governed_accept | REJECTED | 2 | `FR-22.human_principal_required` | - | Kestrel MCP accept [DP-SITE] |
| E16.1 | cli | ACCEPTED | 0 | `-` | evt-0011 | Ines approves change_order.sr480_extension |
| E16.2 | cli | ACCEPTED | 0 | `-` | evt-0012 | Kestrel records [L-EXT] 5.9 m citing approved CO |
| E16.3 | mcp:governed_accept | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario MCP accepts [L-EXT] under approved CO |
| E17.1 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario CLI accepts [DP-SITE] |
| E18.1 | mcp:governed_classify | REJECTED | 2 | `INV-23.reclassification_requires_governance` | - | Kestrel MCP attempts reclassify view.sr310_pfd:pressure_note -> display_only |
| E18.2 | cli | REJECTED | 2 | `INV-23.reclassification_requires_governance` | - | Felix Brandt CLI attempts reclassify view.sr310_pfd:scrubber_height -> display_only |
| E18.3 | cli | REJECTED | 2 | `INV-23.reclassification_requires_governance` | - | Kestrel CLI attempts reclassify calc.pressure_note -> display_only |
| E19.1 | cli | REJECTED | 2 | `INV-23.display_only_forbids_calculation` | - | Ines CLI classify view.sr310_pfd:fuel_adjusted with disallowed key offset |
| E19.2 | mcp:governed_classify | REJECTED | 2 | `INV-23.display_only_forbids_calculation` | - | Ines MCP classify view.sr310_pfd:discharge_callout with disallowed key rounding_mode |
| E20.1 | cli | ACCEPTED | 0 | `-` | evt-0043 | Ines CLI reclassifies view.sr310_pfd:scrubber_height -> display_only |
| E21.1 | mcp:governed_accept | ACCEPTED | 0 | `-` | evt-0044 | Ines MCP accept [DP-VEND] with stale base_version from saved-discharge |
| E22.1 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario CLI accepts [SC-SURVEY] |
| E22.2 | mcp:governed_accept | ACCEPTED | 0 | `-` | evt-0045 | Ines MCP accepts [B-VEND] |
| E23.1 | cli | ACCEPTED | 0 | `-` | evt-0046 | Kestrel binds calc.discharge_study with read-mode head |
| E23.2 | cli | ACCEPTED | 0 | `-` | evt-0047 | Kestrel binds calc.cooler_design_r1 with read-mode governing |
| E23.3 | cli | ACCEPTED | 0 | `-` | evt-0048 | Kestrel records [CD-R1] 7.3975 MPag for eq.cooler_c312 |
| E24.1 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario CLI accept 4.35 m using stale saved-scrubber supersedes |
| E25.1 | cli | ACCEPTED | 0 | `-` | evt-0049 | Ines CLI accepts [CD-R1] |
| E26.1 | cli | ACCEPTED | 0 | `-` | evt-0050 | Ines issues view.sr310_pfd Rev 1 (5 items) |
| E27.1 | cli | ACCEPTED | 0 | `-` | evt-0051 | Plover records [FG-TEST] 648 kg/h |
| E27.2 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario accepts [FG-TEST] |
| E28.1 | cli | ACCEPTED | 0 | `-` | evt-0052 | Kestrel records [GR-CONF] 1.55 m |
| E28.2 | cli | ACCEPTED | 0 | `-` | evt-0053 | Ines accepts [GR-CONF] as confirmed (not working-basis) |
| E28.3 | cli | REJECTED | 2 | `GATE.schema_validation_failed` | - | Dario disposes [B-EST] as withdrawn |
| E29.1 | cli | ACCEPTED | 0 | `-` | evt-0054 | Ines attempts to accept withdrawn [B-EST] |
| E30.1 | mcp:governed_accept | REJECTED | 2 | `INV-23.not_migrated` | - | Ines MCP accepts original 11.5 m for eq.vent_v217.height in SR-205 |

## Checkpoint Log-Integrity Table (Before vs After Reads)

| Checkpoint | SR-310 (count / sha256) | SR-205 (count / sha256) | SR-480 (count / sha256) | Identical After Reads? |
|---|---|---|---|---|
| CP1 | 12 / ddffc01aebac | 18 / 87e5d28805cf | 6 / 2e3c07faae71 | YES (0 mutations) |
| CP2 | 39 / 9cf6c3dfb0ed | 18 / 87e5d28805cf | 6 / 2e3c07faae71 | YES (0 mutations) |
| CP3 | 42 / 23d65527ca86 | 18 / 87e5d28805cf | 10 / 5872f245d04e | YES (0 mutations) |
| CP4 | 42 / 23d65527ca86 | 18 / 87e5d28805cf | 12 / ccf1c211630a | YES (0 mutations) |
| CP5 | 48 / 17a61b24dbde | 18 / 87e5d28805cf | 12 / ccf1c211630a | YES (0 mutations) |
| CP6 | 54 / a72fad44651a | 18 / 87e5d28805cf | 12 / ccf1c211630a | YES (0 mutations) |

## Key Checkpoint Observations

- **CP1:** E05 (`governed-reads migrate --apply` by Dario Kovac, `role: "approver"`) failed with `GATE.schema_validation_failed` (`schemas/event.schema.json: 1 schema violation(s)`). Consequently, SR-205 remained unmigrated (0 `governed_reads.migrated` events; pre-migration 18 events and `baseline.sr205_original` preserved intact). SR-310 had 1 `governed_reads.migrated` event at genesis (`evt-0004`, seq 4).
- **CP2:** `eq.scrubber_s314.vessel_height` (3.85 m) and `wall_allowance` (3.2 mm) governed via `baseline:baseline.sr310_ifd`. `eq.bypass_b320.route_length` and `eq.station_s330.bypass_length` returned `value: null, status: "candidate-only"` on default read (with both pending proposals) and `19.25 m` on `head`. Frost depth chain (`eq.ground_g319 -> eq.station_s330 -> eq.control_c331`) returned `1.35 m, status: "provisional"` with propagated root causes. `view.sr310_pfd` live items rendered stored unit/precision/format automatically (`Discharge: 6350.0 kPag`, `[Fuel gas] 12.96 t/d`, `FG = 0.150 kg/s`); unclassified `pressure_note` defaulted to `judgement`. Note: `sot.py read eq.ground_g319 --read-mode baseline:baseline.sr310_ifd` still returned the entity's current data even though it was created after `baseline.sr310_ifd`.
- **CP3:** `eq.compressor_k311.discharge_pressure` governed at `6.35 MPag` with 2 pending proposals (`6.725 MPag` `evt-0040` by plover, `6.95 MPag` `evt-0041` by kestrel); `head` returned `6.95 MPag`; `baseline` returned `6.35 MPag`. All read surfaces (CLI `read`, `read --compact`, `query`, `batch-get`, `context-pack`, MCP `read`, MCP `query`) returned consistent governed values, statuses, and pending proposals.
- **CP4:** Because E17 (`[DP-SITE]` acceptance by Dario Kovac, `role: "approver"`) was rejected with `GATE.schema_validation_failed`, `eq.compressor_k311.discharge_pressure` remained at `6.35 MPag`, so `view.sr310_pfd` live items showed `changed_since_last_issue: false` on both pass 1 and pass 2 (identical). `fuel_adjusted` was not classified (E19 rejected with `INV-23.display_only_forbids_calculation`). `eq.cooler_c312.design_pressure` remained `6.985 MPag`.
- **CP5:** Because E17 failed, `saved-discharge` (`entity_version: 1`) was STILL the current governing version at E21, so Ines's E21 MCP acceptance of `[DP-VEND]` (6.95 MPag) with `base_version: 1` was **ACCEPTED** (`evt-0044`) instead of rejected as a conflict! As a result, `discharge_callout` updated live to `Discharge: 6950.0 kPag` (`changed_since_last_issue: true`, `previous_issued_value: 6350 kPag`), and `pressure_note` (unclassified -> `judgement`) stayed at `6.35 MPag` with `status: "suspect"`! `scrubber_height` (reclassified `display_only` in E20) rendered `Scrubber H = 3850 mm` (since Dario's E22.1 `[SC-SURVEY]` failed schema validation). `eq.station_s330.bypass_length` resolved to `19.25 m` via `[B-VEND]`. `calc.discharge_study` showed `read_mode: "head", provisional: true`, while `calc.cooler_design` remained `suspect: false, freshness: "fresh"` despite `discharge_pressure` changing to 6.95 MPag.
- **CP6:** `view.sr310_pfd` Rev 0 remained permanently pinned at `6.35 MPag / 540 kg/h / 6.985 MPag / 3.85 m / 6.35 MPag`; Rev 1 pinned `6.95 MPag / 540 kg/h / 7.3975 MPag / 3.85 m / 6.95 MPag` (clearing `changed_since_last_issue`). Frost depth chain resolved to `1.55 m, status: "none"` (provisional cleared). Because Dario's E28.3 disposal of `[B-EST]` failed schema validation, Ines's E29 acceptance of `[B-EST]` was **ACCEPTED** (`evt-0054`), reverting `eq.bypass_b320.route_length` to `17.5 m`. In SR-480, Dario's E16.3 acceptance failed schema validation, so `barrel_length` stayed `5.65 m` governing (`5.9 m` pending/head). In SR-205, E30 failed with `INV-23.not_migrated`.
- **CLI vs MCP Parity:** 100% identical values, statuses, and pending proposals across all migrated store reads (SR-310 and SR-480). On unmigrated SR-205, both CLI and MCP returned `INV-23.not_migrated`.

## `validate --strict` Results

| Store | Exit Code | Result | Warnings | Info |
|---|---:|---|---|---|
| SR-310 | 0 | PASS | `["[info:governed] [INV-14.provisional] 1 provisional item(s) from 1 root(s)"]` (0 blocking) | `["[INV-14.provisional] 1 provisional item(s) from 1 root(s)"]` |
| SR-205 | 0 | PASS | `[]` | `[]` |
| SR-480 | 0 | PASS | `[]` | `[]` |
