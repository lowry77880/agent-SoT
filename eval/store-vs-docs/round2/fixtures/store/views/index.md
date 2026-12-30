# Agent index (materialized from events/events.jsonl; do not edit)

- events: 41 (head 88c1dead873e)
- default_input_set: baseline-v1
- active: 24 entities, 1 input_sets (0 historical), 0 bindings (0 retired), 4 open issues (0 resolved)

## entities
- cr.barm_pump_seal_flush (change_request v3, Preliminary)
- decision.d19_235barg (decision v1, Preliminary)
- decision.feed_handover_gate (decision v1, Preliminary)
- decision.ro_30c_delivery (decision v1, Preliminary)
- decision.ro_amine_post_comb (decision v1, Preliminary)
- decision.ro_common_vent (decision v1, Preliminary)
- decision.ro_subsea_compressor (decision v1, Preliminary)
- decision.ro_two_wells (decision v1, Preliminary)
- decision.ro_x80_steel (decision v1, Preliminary)
- equip.barm_hipps (equipment v1, Preliminary)
- equip.barm_pumps (equipment v2, Preliminary)
- equip.endurance_filters (equipment v1, Preliminary)
- equip.lox_storage (equipment v1, Preliminary)
- equip.offshore_boosters (equipment v1, Preliminary)
- equip.site_weather_mast (equipment v1, Preliminary)
- equip.subsea_power_cable (equipment v1, Preliminary)
- pipe.offshore_trunk (pipeline v5, Preliminary)
- pipe.onshore_trunk (pipeline v3, Preliminary)
- project.store (project v1, Preliminary)
- req.caprock_bhp (requirement v1, Preliminary)
- req.co2_purity (requirement v1, Preliminary)
- req.hipps_sil3 (requirement v1, Preliminary)
- req.offshore_hydrotest (requirement v1, Preliminary)
- well.endurance_injectors (well v1, Preliminary)

## input_sets
- baseline-v1 (baseline, Preliminary)

## bindings
- (none)

## views
- view.agent_brief renderer=agent_brief input_set=baseline-v1

## issues
- issue.caprock_overpressure [blocker] affects=well.endurance_injectors,req.caprock_bhp,pipe.offshore_trunk: HOLD (Blocks FEED handover): D-19 235 barg + 1,300 m dense-phase CO2 column (>330 barg BHP) exceeds revised TR-012 caprock min horizontal stress (228 barg, down from assumed 240 barg). Owner: safety_lead. (Preliminary)
- issue.hipps_d19_stale [blocker] affects=equip.barm_hipps,req.hipps_sil3,pipe.offshore_trunk: HOLD (Blocks FEED handover): 10-AA34001-A/B-D150 still carries pre-D-19 200 barg trip setpoint; post-D-19 surge study and SIL 3 closure time unverified. Owner: safety_lead. (Preliminary)
- issue.venting_unresolved [warning] affects=decision.ro_common_vent: Open HSE hold (WR-27): Offshore venting configuration unresolved; carries over to Detailed Design with mandatory QRA action. Owner: safety_lead. (Preliminary)
- issue.pump_vendor_deferred [info] affects=equip.barm_pumps: Barmston booster pump vendor/model deferred to Detailed Design procurement. Owner: process_lead. (Preliminary)
