# Agent index (materialized from events/events.jsonl; do not edit)

- events: 125
- head: 7c1349e7a864d70c79f496f363f9886a10bf72acd2ccc087e91479add92079cc

## entities
- assembly.roof.cz2a (assembly v1, Preliminary)
- assembly.slab.cz2a (assembly v3, Preliminary)
- assembly.wall.ext.cz2a (assembly v3, Preliminary)
- decision.builder_wall_override_disposition (decision v1, Preliminary)
- decision.jurisdiction_brenham (decision v3, Verified)
- envelope.geometry (space v1, Preliminary)
- project.house (project v2, Preliminary)
- requirement.ext_wall.thermal_vapor_air (requirement v3, Preliminary)
- site.location (site v1, Preliminary)
- structure.framing (system v1, Preliminary)
- system.electrical (system v1, Preliminary)
- system.hvac (system v2, Preliminary)

## input_sets
- builder-value-opt (scenario, Preliminary)
- builder-value-opt-v4 (scenario, Preliminary)
- high-r-envelope (scenario, Preliminary)
- high-r-envelope-v4 (scenario, Preliminary)
- permit-basis-v0 (permit_basis, Preliminary)
- permit-basis-v1 (permit_basis, Preliminary)
- permit-basis-v2 (permit_basis, Preliminary)
- permit-basis-v3 (permit_basis, Preliminary)
- permit-basis-v4 (baseline, Preliminary)
- permit-basis-v5 (baseline, Preliminary)

## bindings
- calc.envelope_ua.builder_value_opt_v4 -> builder-value-opt-v4 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.builder_value_opt_v4 -> builder-value-opt-v4 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.builder_value_opt_v4 -> builder-value-opt-v4 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.builder_value_opt_v4
- calc.envelope_ua.high_r_envelope_v4 -> high-r-envelope-v4 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.high_r_envelope_v4 -> high-r-envelope-v4 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.high_r_envelope_v4 -> high-r-envelope-v4 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.high_r_envelope_v4
- calc.envelope_ua.permit_basis_v5 -> permit-basis-v5 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.permit_basis_v5 -> permit-basis-v5 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.nec_load.permit_basis_v5 -> permit-basis-v5 [nec-220-load@0.2.0] complete/fresh, Calculated
- calc.structural_header.permit_basis_v5 -> permit-basis-v5 [structural-header@0.1.0] complete/fresh, Calculated
- calc.cost_delta.permit_basis_v5 -> permit-basis-v5 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.permit_basis_v5
- calc.slab_pier.permit_basis_v5 -> permit-basis-v5 [slab-pier@0.1.0] complete/fresh, Calculated deps=calc.structural_header.permit_basis_v5
- calc.duct_vent.permit_basis_v5 -> permit-basis-v5 [duct-vent@0.1.0] complete/fresh, Calculated deps=calc.manual_j_lite.permit_basis_v5

## views
- view.agent_brief renderer=agent_brief input_set=default
- view.mep_schedule renderer=mep_schedule input_set=default
- view.structural_schedule renderer=structural_schedule input_set=default
- view.wall_assembly_spec renderer=wall_assembly_spec input_set=default

## issues
- (none)

## resolved_issues
- issue.jurisdiction_code_edition: Determine parcel jurisdiction (Brenham city limits / ETJ / unincorporated Washington County) and the governing IRC/IECC edition; state_local requirement layer stays Preliminary until then. -> resolved (evt-0015)
- issue.erv_ashrae_62_2_shortfall: Specified 75 cfm ERV in system.hvac is 36 cfm short of ASHRAE 62.2-2019 continuous ventilation requirement (111.0 cfm required at 2.0 ACH50); upsize to >=115 cfm and re-run Manual J. -> resolved (evt-0117)
