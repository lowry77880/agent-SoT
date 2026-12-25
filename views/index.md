# Agent index (materialized from events/events.jsonl; do not edit)

- events: 199 (head 573546367296)
- default_input_set: permit-basis-v7
- active: 13 entities, 3 input_sets (11 historical), 14 bindings (39 retired), 0 open issues (3 resolved)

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
- system.plumbing (system v2, Preliminary)

## input_sets
- builder-value-opt-v6 (scenario, Preliminary)
- high-r-envelope-v6 (scenario, Preliminary)
- permit-basis-v7 (baseline, Preliminary)

## bindings
- calc.envelope_ua.builder_value_opt_v6 -> builder-value-opt-v6 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.builder_value_opt_v6 -> builder-value-opt-v6 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.builder_value_opt_v6 -> builder-value-opt-v6 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.builder_value_opt_v6
- calc.envelope_ua.high_r_envelope_v6 -> high-r-envelope-v6 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.high_r_envelope_v6 -> high-r-envelope-v6 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.high_r_envelope_v6 -> high-r-envelope-v6 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.high_r_envelope_v6
- calc.envelope_ua.permit_basis_v7 -> permit-basis-v7 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.permit_basis_v7 -> permit-basis-v7 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.nec_load.permit_basis_v7 -> permit-basis-v7 [nec-220-load@0.2.0] complete/fresh, Calculated
- calc.structural_header.permit_basis_v7 -> permit-basis-v7 [structural-header@0.1.0] complete/fresh, Calculated
- calc.slab_pier.permit_basis_v7 -> permit-basis-v7 [slab-pier@0.1.0] complete/fresh, Calculated deps=calc.structural_header.permit_basis_v7
- calc.cost_delta.permit_basis_v7 -> permit-basis-v7 [cost-delta@0.2.0] complete/fresh, Calculated deps=calc.manual_j_lite.permit_basis_v7
- calc.duct_vent.permit_basis_v7 -> permit-basis-v7 [duct-vent@0.1.0] complete/fresh, Calculated deps=calc.manual_j_lite.permit_basis_v7
- calc.plumbing_dhw.permit_basis_v7 -> permit-basis-v7 [plumbing-dhw@0.1.0] complete/fresh, Calculated

## views
- view.agent_brief renderer=agent_brief input_set=default
- view.mep_schedule renderer=mep_schedule input_set=default
- view.structural_schedule renderer=structural_schedule input_set=default
- view.wall_assembly_spec renderer=wall_assembly_spec input_set=default

## issues
- (none)
