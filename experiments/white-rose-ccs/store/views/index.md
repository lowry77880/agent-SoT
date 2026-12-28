# Agent index (materialized from events/events.jsonl; do not edit)

- events: 66 (head 98449f72e49a)
- default_input_set: feed-baseline
- active: 46 entities, 1 input_sets (0 historical), 0 bindings (0 retired), 2 open issues (0 resolved)

## entities
- conflict.wr02_wr50_trunk_length (conflict v2, Preliminary)
- conflict.wr17_maop (conflict v2, Preliminary)
- conflict.wr27_offshore_venting (conflict v1, Preliminary)
- conflict.wr28_barmston_pump_split (conflict v1, Preliminary)
- conflict.wr38_d19_propagation (conflict v2, Preliminary)
- conflict.wr51_well_count (conflict v2, Preliminary)
- conflict.wr54_comah_tier (conflict v2, Preliminary)
- decision.d01_lox_reduction (decision v1, Preliminary)
- decision.d11_co2_delivery_temp (decision v1, Preliminary)
- decision.d18_colder_flanges (decision v1, Preliminary)
- decision.d19_235barg_uprating (decision v1, Preliminary)
- decision.d22_eu_ets_metering (decision v1, Preliminary)
- decision.d23_three_wells (decision v1, Preliminary)
- decision.wr02_wr50_trunk_length (decision v1, Preliminary)
- decision.wr17_maop_resolution (decision v1, Preliminary)
- equipment.barm_hipps_aa34001 (equipment v2, Preliminary)
- equipment.barm_metering_aa31001 (equipment v1, Preliminary)
- equipment.barm_pumps_pu33001 (equipment v2, Preliminary)
- equipment.endurance_filters_fil32003 (equipment v2, Preliminary)
- equipment.endurance_future_boosters_ex33002 (equipment v2, Preliminary)
- equipment.endurance_wellheads (equipment v2, Preliminary)
- equipment.opp_lox_storage (equipment v2, Preliminary)
- kpi.white_rose_feed (kpi v2, Preliminary)
- pipeline_section.barm_land (pipeline_section v2, Preliminary)
- pipeline_section.camb_barm (pipeline_section v2, Preliminary)
- pipeline_section.drax_camb (pipeline_section v1, Preliminary)
- pipeline_section.land_plat (pipeline_section v2, Preliminary)
- project.white_rose_ccs (project v1, Preliminary)
- requirement.assumed_provenance_policy (requirement v1, Preliminary)
- requirement.co2_entry_purity (requirement v1, Preliminary)
- requirement.offshore_pressure_regime (requirement v1, Preliminary)
- requirement.onshore_maop (requirement v1, Preliminary)
- requirement.ts_design_flow (requirement v1, Preliminary)
- station.barm (station v1, Preliminary)
- station.camb (station v1, Preliminary)
- station.dalt (station v1, Preliminary)
- station.drax (station v1, Preliminary)
- station.land (station v1, Preliminary)
- station.plat (station v2, Preliminary)
- station.sker (station v1, Preliminary)
- station.toll (station v1, Preliminary)
- stream.s01_drax_out (stream v1, Preliminary)
- stream.s03_camb_combined (stream v1, Preliminary)
- stream.s11_barm_suction (stream v1, Preliminary)
- stream.s12_barm_discharge (stream v1, Preliminary)
- stream.s14_endurance_rx (stream v1, Preliminary)

## input_sets
- feed-baseline (baseline, Preliminary)

## bindings
- (none)

## views
- view.agent_brief renderer=agent_brief input_set=feed-baseline

## issues
- issue.wr27_venting_qra_hold [warning] affects=station.plat,conflict.wr27_offshore_venting,pipeline_section.land_plat: K37 (single vent ~15d), K03 (separate systems), and K34 (no single-point venting 23.6d) conflict with no K05 decision; D-19 235 barg uprating increases offshore CO2 inventory and blowdown energy. (Preliminary)
- issue.wr28_pump_split_hold [warning] affects=equipment.barm_pumps_pu33001,conflict.wr28_barmston_pump_split: K29 p.21 states 8x2.43 MTPA (=17.01 MTPA with 7 duty + 1 standby); K31 P&ID data boxes state 3x50%, 3x20%, 2x14.3%. Requires primary K31 phase-basis check. (Preliminary)
