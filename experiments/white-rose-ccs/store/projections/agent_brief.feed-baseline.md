<!-- live projection: agent_brief | renderer=agent_brief | input_set=feed-baseline | input_set_hash=f82e996fded7 | derived, not a primary record -->

# Agent brief — feed-baseline

**Project**: UK White Rose CCS FEED — Agent-SoT v1.3 Testbed (Preliminary)
- ccs-feed

## Entities in feed-baseline (1)
- `project.white_rose_ccs` — project v1 — Preliminary — UK White Rose CCS FEED — Agent-SoT v1.3 Testbed

## Calculation bindings
- none

## Open issues
- `issue.wr27_venting_qra_hold`: K37 (single vent ~15d), K03 (separate systems), and K34 (no single-point venting 23.6d) conflict with no K05 decision; D-19 235 barg uprating increases offshore CO2 inventory and blowdown energy. (Preliminary, raised by hse_controls)
- `issue.wr79_wr81_hipps_d19_discrepancy`: Barmston HIPPS (10-AA34001-A/B-D150) P&ID 5.19 (K31 p.34) still specifies a 200 barg trip setpoint post-D-19 (235 barg MAOP, K05 p.30) with no valve-closure-time surge margin (WR-79), and K12 p.176 (mechanical pressure device per valve) conflicts with K29 p.36 / K02 p.45 (instrumented sensors, safety logic, actuated valves) (WR-81). Detailed-design SIL 3 verification and surge study required. (Preliminary, raised by hse_controls)
- `issue.wr33_wr99_drax_export_basis_and_permit_purity`: WR-33/WR-99 capture-to-transport interface discrepancy: EP-Info p.51 permit answers state 95 mol% typical CO2 export purity (below the >=96 mol% regulatory pipeline entry requirement in requirement.co2_entry_purity / K02 / K23 Table 2.14 Note 2), while OPP FEED confirmed 99.9 mol% (K23 p.19 Table 2.11 Stream 21-D) and T&S H&MB uses 99.7 mol% (K23 p.22). Five CO2 export flow figures also appear across K02 (306 t/h p.18; 290,832x1.05 p.21; 291 t/h p.39; 305.4 t/h p.57), K23 (305,374 kg/h T&S design vs 269,380 kg/h Kellingley coal), and EP-Info (269 t/h). Permit basis should be reconciled with confirmed 99.9 mol% GPU export and 305,374 kg/h T&S design basis. (Preliminary, raised by process_capture)
- `issue.wr80_offshore_hydrotest_d19_gap`: WR-80: K33 sets offshore pipeline hydrotest at 239.7 barg and leak test at 200.2 barg based on legacy 182 barg design pressure. Under D-19 (235 barg, K05 p.30), PD 8010-2 minimum strength test pressure (1.25 x DP) rises to 293.75 barg (exceeding 2500# flange rating 281.5 barg if tested against Barmston boundary valves). Requires detailed-design hydrotest & isolation boundary revision. (Preliminary, raised by pipeline_transport)
- `issue.wr25_offshore_filter_spec_conflict`: K30 p.19 sets Endurance fine filter 03-FIL32003-A/B/C particle limit at <=5 micron and capacity at 5.7 MTPA (matching K24 p.23 Table 2.16), whereas K37 p.36 specifies 10 micron and 2.65/5 MTPA. Reconcile cartridge element rating and vessel capacity to protect Bunter Sandstone well injectivity. (Preliminary, raised by offshore_storage)

## Resolved issues
- `issue.wr28_pump_split_hold`: K29 p.21 states 8x2.43 MTPA (=17.01 MTPA with 7 duty + 1 standby); K31 P&ID data boxes state 3x50%, 3x20%, 2x14.3%. Requires primary K31 phase-basis check. — resolved (evt-0100 via decision.wr28_barmston_pump_phasing): Resolved via decision.wr28_barmston_pump_phasing: K02 p.45 explicitly bridges K29 p.21 (8x2.43 MTPA) and K31 p.31/32/38 (3x50% Yr1, 3x20% added Yr5 -> 6x20%, 2x14.3% added Yr10 -> 8x14.3%).
