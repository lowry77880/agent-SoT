# Agent index (materialized from events/events.jsonl; do not edit)

- events: 81
- head: 706992d5fd32af7c5cdef3fe8c238fde5f157e437618750784dc08ba7390c70f

## entities
- assembly.roof.cz2a (assembly v1, Preliminary)
- assembly.slab.cz2a (assembly v2, Preliminary)
- assembly.wall.ext.cz2a (assembly v3, Preliminary)
- decision.builder_wall_override_disposition (decision v1, Preliminary)
- decision.jurisdiction_brenham (decision v3, Verified)
- envelope.geometry (space v1, Preliminary)
- project.house (project v2, Preliminary)
- requirement.ext_wall.thermal_vapor_air (requirement v3, Preliminary)
- site.location (site v1, Preliminary)
- structure.framing (system v1, Preliminary)
- system.electrical (system v1, Preliminary)
- system.hvac (system v1, Preliminary)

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

## bindings
- calc.manual_j_lite.permit_basis_v2 -> permit-basis-v2 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.nec_load.permit_basis_v2 -> permit-basis-v2 [nec-220-load@0.2.0] complete/fresh, Calculated
- calc.envelope_ua.high_r_envelope -> high-r-envelope [envelope-ua@0.2.0] complete/fresh, Calculated
- calc.manual_j_lite.high_r_envelope -> high-r-envelope [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.envelope_ua.builder_value_opt -> builder-value-opt [envelope-ua@0.2.0] complete/fresh, Calculated
- calc.manual_j_lite.builder_value_opt -> builder-value-opt [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.structural_header.permit_basis_v3 -> permit-basis-v3 [structural-header@0.1.0] complete/fresh, Verified
- calc.envelope_ua.permit_basis_v3 -> permit-basis-v3 [envelope-ua@0.2.0] complete/fresh, Calculated
- calc.manual_j_lite.permit_basis_v3 -> permit-basis-v3 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.nec_load.permit_basis_v3 -> permit-basis-v3 [nec-220-load@0.2.0] complete/fresh, Calculated
- calc.envelope_ua.permit_basis_v4 -> permit-basis-v4 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.permit_basis_v4 -> permit-basis-v4 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.nec_load.permit_basis_v4 -> permit-basis-v4 [nec-220-load@0.2.0] complete/fresh, Calculated
- calc.structural_header.permit_basis_v4 -> permit-basis-v4 [structural-header@0.1.0] complete/fresh, Verified
- calc.cost_delta.permit_basis_v4 -> permit-basis-v4 [cost-delta@0.2.0] complete/fresh, Calculated
- calc.envelope_ua.builder_value_opt_v4 -> builder-value-opt-v4 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.builder_value_opt_v4 -> builder-value-opt-v4 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.builder_value_opt_v4 -> builder-value-opt-v4 [cost-delta@0.2.0] complete/fresh, Calculated
- calc.envelope_ua.high_r_envelope_v4 -> high-r-envelope-v4 [envelope-ua@0.3.0] complete/fresh, Calculated
- calc.manual_j_lite.high_r_envelope_v4 -> high-r-envelope-v4 [manual-j-lite@0.2.0] complete/fresh, Calculated
- calc.cost_delta.high_r_envelope_v4 -> high-r-envelope-v4 [cost-delta@0.2.0] complete/fresh, Calculated
- calc.slab_pier.permit_basis_v4 -> permit-basis-v4 [slab-pier@0.1.0] complete/fresh, Calculated
- calc.envelope_ua_and_manual_j -> permit-basis-v2 [envelope-ua@0.2.0] complete/retired -> calc.envelope_ua.permit_basis_v3, Calculated

## views
- view.agent_brief renderer=agent_brief input_set=default
- view.wall_assembly_spec renderer=wall_assembly_spec input_set=default

## issues
- (none)

## resolved_issues
- issue.jurisdiction_code_edition: Determine parcel jurisdiction (Brenham city limits / ETJ / unincorporated Washington County) and the governing IRC/IECC edition; state_local requirement layer stays Preliminary until then. -> resolved (evt-0015)
