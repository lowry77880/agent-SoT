<!-- live projection: agent_brief | renderer=agent_brief | input_set=baseline-v1 | input_set_hash=cbdf86e894fb | derived, not a primary record -->

# Agent brief — baseline-v1

**Project**: White Rose CCS FEED Governance Fixture (Cited from K02/K05/K12/K33) (Preliminary)
- general

## Entities in baseline-v1 (1)
- `project.white_rose_governance` — project v1 — Preliminary — White Rose CCS FEED Governance Fixture (Cited from K02/K05/K12/K33)

## Calculation bindings
- none

## Open issues
- none

## Rejected alternatives (do not re-litigate without reopen trigger)
- `ra.direct_pipe_landfall` (FEED, serves `decision.landfall_method`): **Direct-pipe trenchless installation for Barmston landfall** — Ruled out early because direct-pipe installation is limited to pipe diameters between 800 mm and 1500 mm, whereas the White Rose offshore pipeline is 600 mm ND (24 in). | reopen if: Pipeline diameter increased to >= 800 mm ND for future cluster expansion
- `ra.downhole_choking` (FEED, serves `decision.well_sizing`): **Downhole choking to keep CO2 in dense phase within the well envelope** — All methods of accomplishing downhole choking had shortcomings and significant reliability risks. | reopen if: Field-proven high-reliability downhole CO2 choke qualified for saline aquifer service without heavy workover penalty
- `ra.fibre_optic_dts_das` (FEED, serves `decision.storage_monitoring`): **Fibre-optic DTS (Distributed Temperature Sensing) and DAS (Distributed Acoustic Sensing) in injection wells** — No proof that DTS/DAS could provide interpretable evidence of leaks or induced fracturing; reliability is unknown and failure would require a Heavy Workover with a drilling rig at significant OPEX; unbudgeted CAPEX. | reopen if: Demonstrated interpretable CO2 leak/fracture detection with qualified downhole reliability acceptable under RAM study
- `ra.offshore_booster_pumps` (FEED, serves `decision.pipeline_pressure_uprating`): **Future offshore-located CO2 booster pumps (>10 MTPA) with onshore-to-offshore electrical supply cable** — Very high retrofit CAPEX (~£125M future + ~£2.5M initial, dominated by electrical power cable from onshore grid to offshore platform) risked an insuperable economic barrier; replaced by uprating pipeline design pressure from 182 barg to 235 barg. | reopen if: Throughput beyond 235 barg hydraulic limit or availability of low-cost offshore power generation
- `ra.tubing_4_5in` (FEED, serves `decision.well_sizing`): **1 x 4-1/2 in OD tubing well + 2 x 5-1/2 in OD tubing wells** — Early FEED showed a 4-1/2 in OD well would not eliminate 2-phase CO2 behaviour, which still occurs during injection start-up, giving limited to no benefit over uniform 5-1/2 in OD tubing. | reopen if: Sustained low-rate injection regime below 0.58 MTPA where start-up transients are eliminated

## Open holds / deferred scope
- `hold.tp13_thermal_relief` [HOLD] owner=NGCL/Genesis Process Lead phase=Detailed Design blocks=spec.tp13_co2_export

## Interface boundaries (dual-party approval required)
- `if.tp13_opp_ts` @ TP-13 (Drax AGI): parties=CPL_OPP vs NGC_TS | controls=spec.tp13_co2_export

## Subsystem maturity & completed gates
- `system.offshore_wells`: maturity=feed_complete_hazop | gates=HAZID, HAZOP, Wells_RAM_study
- `system.onshore_offshore_pipeline`: maturity=feed_complete_hazop | gates=HAZID, HAZOP, PD8010_Part1, PD8010_Part2
