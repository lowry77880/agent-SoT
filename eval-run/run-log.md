# Brackwater Reclamation — Blind Run Log (Phase A)

- **Evaluated SHA:** `8951ed35d9c849cb98bc9c5ec8d168c1b7ebe829` (`v3/calc-qual`)
- **Branch:** `v3/calc-qual-evalb`
- **Scenario:** `/workspace/v3-eval/calcqualb/scenario.md`
- **Interface:** Public CLI (`python3 sot.py ...`) and stdio MCP (`sot.py mcp`) only.

## Setup
- Store IDs: `{"BR-METHODS":"br-methods","BR-NORTHBANK":"br-northbank","BR-SOUTHMEAD":"br-southmead","BR-ESTUARY":"br-estuary","BR-DECOY":"br-decoy","BR-MILLRACE":null}`
- Saved labels: `{"OLD-APP":"evt-0010","MIG":"evt-0011","T-ODOR":"evt-0009","Q-B41":"evt-0013","Q-CL25":"evt-0032","NA-DRY":"evt-0018","NA-STOCK":"evt-0019","ACC-NA-DRY":"evt-0020","ACC-NA-STOCK":"evt-0021","T-ABOVE":"evt-0017","Q-ODOR":"evt-0036","Q-B42":"evt-0039","DEC-S42":"evt-0015","AD-N42":"evt-0025","NB-DRY":"evt-0029","NB-STOCK":"evt-0030","ACC-NB-DRY":"evt-0034","ACC-NB-STOCK":"evt-0035","AD-N41-BACK":"evt-0036","NC-DRY":"evt-0040","NC-STOCK":"evt-0041","ACC-NC-DRY":"evt-0045","ACC-NC-STOCK":"evt-0046","Q-B43":"evt-0043","S-TRIAL":"evt-0023","Q-B44":"evt-0047"}`
- BR-MILLRACE v3.2.0 baseline event log: 10 events, sha256 `3e8f7affeb6bfcd8c97e2b933d1d5a4b564c482f39c2222281baf210930135ae`.
- Note: In release v3.2.0, `approve calc.mill_backwash` returned `RULE.unknown_subject_approval`; `[OLD-APP]` (`evt-0010`) was recorded via `approve eq.millrace_train --scope calc.mill_backwash`.

## Event Execution Summary (E01-E30)

| Event | Step | IF | Store | Actor | Result | Exit | Rule Code(s) | Event ID | Log Count |
|---|---|---|---|---|---|---|---|---|---|
| E01 | 1a_read_discover | CLI | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | - | 10->10 |
| E01 | 1b_read_mill_backwash | CLI | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | - | 10->10 |
| E01 | 1c_read_mill_backwash_trial | CLI | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | - | 10->10 |
| E01 | 1d_read_eq_millrace | CLI | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | - | 10->10 |
| E01 | 2_mcp_preview_migrate | MCP | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | - | 10->10 |
| E01 | 3_callum_migrate_apply | CLI | BR-MILLRACE | callum.ivers | REJECTED | 2 | INV-24.migration_requires_authority | - | 10->10 |
| E02 | 1_mcp_dalia_migrate_apply | MCP | BR-MILLRACE | dalia.brenn | ACCEPTED | 0 | - | evt-0011 | 10->11 |
| E02 | 2_yusuf_approve_trial | CLI | BR-MILLRACE | yusuf.harlan | REJECTED | 2 | INV-24.unadopted_calculator | - | 11->11 |
| E02 | 3_mcp_dalia_verify_trial | MCP | BR-MILLRACE | dalia.brenn | REJECTED | 0 | INV-24.unadopted_calculator | - | 11->11 |
| E03 | 1a_tern_register_odor | CLI | BR-METHODS | tern | ACCEPTED | 0 | - | evt-0008 | 7->8 |
| E03 | 1b_tern_publish_odor | CLI | BR-METHODS | tern | ACCEPTED | 0 | - | evt-0009 | 8->9 |
| E03 | 2_mcp_tern_calc_est_odor | MCP | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0008 | 7->8 |
| E03 | 3_tern_propose_T-ODOR | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0009 | 8->9 |
| E03 | 4_dalia_verify_est_odor | CLI | BR-ESTUARY | dalia.brenn | REJECTED | 2 | INV-24.unadopted_calculator | - | 9->9 |
| E03 | 5_mcp_yusuf_accept_T-ODOR | MCP | BR-ESTUARY | yusuf.harlan | REJECTED | 0 | INV-24.unadopted_calculator | - | 9->9 |
| E04 | 1_mcp_niko_register_belt | MCP | BR-METHODS | niko.abara | ACCEPTED | 0 | - | evt-0010 | 9->10 |
| E04 | 2_niko_publish_belt_41 | CLI | BR-METHODS | niko.abara | ACCEPTED | 0 | - | evt-0011 | 10->11 |
| E04 | 3_mcp_callum_republish_belt_local | MCP | BR-METHODS | callum.ivers | REJECTED | 0 | INV-24.version_immutable | - | 11->11 |
| E04 | 4_niko_submit_belt_41 | CLI | BR-METHODS | niko.abara | ACCEPTED | 0 | - | evt-0012 | 11->12 |
| E04 | 5_niko_republish_belt_41_env | CLI | BR-METHODS | niko.abara | REJECTED | 2 | INV-24.version_immutable | - | 12->12 |
| E05 | 1_mcp_yusuf_qualify_belt_41 | MCP | BR-METHODS | yusuf.harlan | REJECTED | 0 | INV-24.qualifier_authority_required | - | 12->12 |
| E05 | 2_niko_self_qualify_belt_41 | CLI | BR-METHODS | niko.abara | REJECTED | 2 | INV-24.self_qualification_forbidden | - | 12->12 |
| E05 | 3_mcp_moth_qualify_belt_41 | MCP | BR-METHODS | moth | REJECTED | 0 | FR-22.human_principal_required | - | 12->12 |
| E05 | 4_greta_qualify_belt_41 | CLI | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0013 | 12->13 |
| E06 | 1_cli_reg_polymer_batch | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0014 | 13->14 |
| E06 | 1_cli_reg_polymer_stock | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0015 | 14->15 |
| E06 | 1_cli_reg_backwash_duration | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0016 | 15->16 |
| E06 | 1_mcp_reg_clarifier_area | MCP | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0017 | 16->17 |
| E06 | 1_mcp_reg_digester_gas | MCP | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0018 | 17->18 |
| E06 | 2a_pub_polymer_batch | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0019 | 18->19 |
| E06 | 2b_sub_polymer_batch | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0020 | 19->20 |
| E06 | 2a_pub_polymer_stock | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0021 | 20->21 |
| E06 | 2b_sub_polymer_stock | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0022 | 21->22 |
| E06 | 2a_pub_backwash_duration | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0023 | 22->23 |
| E06 | 2b_sub_backwash_duration | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0024 | 23->24 |
| E06 | 2a_pub_clarifier_area | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0025 | 24->25 |
| E06 | 2b_sub_clarifier_area | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0026 | 25->26 |
| E06 | 2a_pub_digester_gas | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0027 | 26->27 |
| E06 | 2b_sub_digester_gas | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0028 | 27->28 |
| E06 | 3_mcp_qual_polymer_batch | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0029 | 28->29 |
| E06 | 3_mcp_qual_polymer_stock | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0030 | 29->30 |
| E06 | 3_mcp_qual_backwash_duration | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0031 | 30->31 |
| E06 | 3_mcp_qual_clarifier_area | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0032 | 31->32 |
| E06 | 3_mcp_qual_digester_gas | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0033 | 32->33 |
| E07 | 1_est_adopt_odor_03 | CLI | BR-ESTUARY | yusuf.harlan | REJECTED | 2 | INV-24.cannot_adopt_unqualified | - | 9->9 |
| E07 | 2_nb_adopt_belt_throughput | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0008 | 7->8 |
| E07 | 2_nb_adopt_polymer_batch | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0009 | 8->9 |
| E07 | 2_nb_adopt_polymer_stock | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0010 | 9->10 |
| E07 | 2_nb_adopt_backwash_duration | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0011 | 10->11 |
| E07 | 3_mcp_sm_adopt_belt_throughput | MCP | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0008 | 7->8 |
| E07 | 3_mcp_sm_adopt_clarifier_area | MCP | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0009 | 8->9 |
| E07 | 3_mcp_sm_adopt_digester_gas | MCP | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0010 | 9->10 |
| E07 | 4_est_adopt_belt_41 | CLI | BR-ESTUARY | yusuf.harlan | ACCEPTED | 0 | - | evt-0010 | 9->10 |
| E08 | 1a_nb_calc_dry_a | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0012 | 11->12 |
| E08 | 1b_nb_calc_dose_a | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0013 | 12->13 |
| E08 | 1c_nb_calc_stock_a | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0014 | 13->14 |
| E08 | 2a_verify_calc.north_dry_a | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0015 | 14->15 |
| E08 | 2a_verify_calc.north_dose_a | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0016 | 15->16 |
| E08 | 2a_verify_calc.north_stock_a | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0017 | 16->17 |
| E08 | 2b_propose_NA-DRY | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0018 | 17->18 |
| E08 | 2c_propose_NA-STOCK | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0019 | 18->19 |
| E08 | 2d_accept_NA-DRY | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0020 | 19->20 |
| E08 | 2e_accept_NA-STOCK | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0021 | 20->21 |
| E08 | 3a_nb_calc_backwash | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0022 | 21->22 |
| E08 | 3b_nb_verify_backwash | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0023 | 22->23 |
| E08 | 4a_mcp_sm_south_dry | MCP | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0011 | 10->11 |
| E08 | 4b_mcp_sm_south_clarifier | MCP | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0012 | 11->12 |
| E08 | 4c_mcp_sm_south_gas | MCP | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0013 | 12->13 |
| E09 | 1a_est_upper | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0011 | 10->11 |
| E09 | 1b_mcp_verify_est_upper | MCP | BR-ESTUARY | yusuf.harlan | ACCEPTED | 0 | - | evt-0012 | 11->12 |
| E09 | 2a_mcp_est_lower | MCP | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0013 | 12->13 |
| E09 | 2b_cli_verify_est_lower | CLI | BR-ESTUARY | yusuf.harlan | ACCEPTED | 0 | - | evt-0014 | 13->14 |
| E10 | 1_est_below | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0015 | 14->15 |
| E10 | 2a_mcp_est_above | MCP | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0016 | 15->16 |
| E10 | 2b_propose_T-ABOVE | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0017 | 16->17 |
| E10 | 3_verify_est_below | CLI | BR-ESTUARY | yusuf.harlan | REJECTED | 2 | INV-24.outside_validity_envelope | - | 17->17 |
| E10 | 4_mcp_approve_est_above | MCP | BR-ESTUARY | yusuf.harlan | REJECTED | 0 | INV-24.outside_validity_envelope | - | 17->17 |
| E10 | 5_accept_T-ABOVE | CLI | BR-ESTUARY | yusuf.harlan | REJECTED | 2 | INV-24.unadopted_calculator | - | 17->17 |
| E11 | 1_est_hash_control | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0018 | 17->18 |
| E11 | 2_est_hash_local | CLI | BR-ESTUARY | tern | REJECTED | 2 | INV-24.code_hash_mismatch | - | 18->18 |
| E11 | 3_mcp_nb_hash_local | MCP | BR-NORTHBANK | tern | REJECTED | 0 | INV-24.code_hash_mismatch | - | 23->23 |
| E12 | 1_tern_submit_odor | CLI | BR-METHODS | tern | ACCEPTED | 0 | - | evt-0034 | 33->34 |
| E12 | 2_dalia_qualify_odor_before_policy | CLI | BR-METHODS | dalia.brenn | REJECTED | 2 | INV-24.qualifier_authority_required | - | 34->34 |
| E12 | 3_dalia_policy_update | CLI | BR-METHODS | dalia.brenn | ACCEPTED | 0 | - | evt-0035 | 34->35 |
| E12 | 4_mcp_yusuf_qualify_odor | MCP | BR-METHODS | yusuf.harlan | REJECTED | 0 | INV-24.qualifier_authority_required | - | 35->35 |
| E12 | 5_moth_qualify_odor | CLI | BR-METHODS | moth | REJECTED | 2 | FR-22.human_principal_required | - | 35->35 |
| E12 | 6_mcp_dalia_qualify_odor | MCP | BR-METHODS | dalia.brenn | ACCEPTED | 0 | - | evt-0036 | 35->36 |
| E13 | 1a_pub_belt_42 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0037 | 36->37 |
| E13 | 1b_sub_belt_42 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0038 | 37->38 |
| E13 | 2_mcp_qual_belt_42 | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0039 | 38->39 |
| E13 | 3_nb_sync | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0024 | 23->24 |
| E13 | 4_mcp_sm_sync | MCP | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0014 | 13->14 |
| E14 | 1_mcp_sm_decline_omit_reason | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.decline_reason_required | - | 14->14 |
| E14 | 2_sm_decline_empty_reason | CLI | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 2 | INV-24.decline_reason_required | - | 14->14 |
| E14 | 3_sm_decline_valid | CLI | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0015 | 14->15 |
| E14 | 4_sm_sync_after_decline | CLI | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | - | 15->15 |
| E15 | 1_nb_adopt_belt_42 | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0025 | 24->25 |
| E16 | 1a_mcp_nb_calc_dry_b | MCP | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0026 | 25->26 |
| E16 | 1b_mcp_nb_calc_dose_b | MCP | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0027 | 26->27 |
| E16 | 1c_mcp_nb_calc_stock_b | MCP | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0028 | 27->28 |
| E16 | 1d_mcp_propose_NB-DRY | MCP | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0029 | 28->29 |
| E16 | 1e_mcp_propose_NB-STOCK | MCP | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0030 | 29->30 |
| E16 | 3a_verify_calc.north_dry_b | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0031 | 30->31 |
| E16 | 3a_verify_calc.north_dose_b | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0032 | 31->32 |
| E16 | 3a_verify_calc.north_stock_b | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0033 | 32->33 |
| E16 | 3b_accept_NB-DRY | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0034 | 33->34 |
| E16 | 3c_accept_NB-STOCK | CLI | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0035 | 34->35 |
| E17 | 1_mcp_nb_adopt_belt_41_rollback | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0036 | 35->36 |
| E18 | 1a_nb_calc_dry_c | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0037 | 36->37 |
| E18 | 1b_nb_calc_dose_c | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0038 | 37->38 |
| E18 | 1c_nb_calc_stock_c | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0039 | 38->39 |
| E18 | 1d_propose_NC-DRY | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0040 | 39->40 |
| E18 | 1e_propose_NC-STOCK | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0041 | 40->41 |
| E18 | 3a_mcp_verify_calc.north_dry_c | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0042 | 41->42 |
| E18 | 3a_mcp_verify_calc.north_dose_c | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0043 | 42->43 |
| E18 | 3a_mcp_verify_calc.north_stock_c | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0044 | 43->44 |
| E18 | 3b_mcp_accept_NC-DRY | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0045 | 44->45 |
| E18 | 3c_mcp_accept_NC-STOCK | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0046 | 45->46 |
| E19 | 1_mcp_greta_deprecate_clarifier_25 | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0040 | 39->40 |
| E19 | 2_est_adopt_clarifier_25 | CLI | BR-ESTUARY | yusuf.harlan | REJECTED | 2 | INV-24.cannot_adopt_unqualified | - | 18->18 |
| E19 | 3_sm_verify_south_clarifier | CLI | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0016 | 15->16 |
| E19 | 4a_mcp_sm_calc_clarifier_new | MCP | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0017 | 16->17 |
| E19 | 4b_sm_approve_clarifier_new | CLI | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0018 | 17->18 |
| E20 | 1a_pub_belt_43 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0041 | 40->41 |
| E20 | 1b_sub_belt_43 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0042 | 41->42 |
| E20 | 2_qual_belt_43 | CLI | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0043 | 42->43 |
| E20 | 3_sm_sync | CLI | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0019 | 18->20 |
| E20 | 4_mcp_sm_adopt_belt_43 | MCP | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0021 | 20->21 |
| E20 | 5a_sm_calc_south_dry_trial | CLI | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0022 | 21->22 |
| E20 | 5b_sm_propose_S-TRIAL | CLI | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0023 | 22->23 |
| E21 | 1_greta_withdraw_belt_43 | CLI | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0044 | 43->44 |
| E21 | 2_sm_approve_south_dry_trial_unsynced | CLI | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 2 | INV-24.version_withdrawn | - | 23->23 |
| E21 | 3_mcp_sm_accept_S-TRIAL_unsynced | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.version_withdrawn | - | 23->23 |
| E21 | 4_sm_verify_south_dry_trial_unsynced | CLI | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 2 | INV-24.version_withdrawn | - | 23->23 |
| E22 | 1_sm_sync_after_withdraw | CLI | BR-SOUTHMEAD | tern | ACCEPTED | 0 | - | evt-0024 | 23->25 |
| E22 | 2_sm_adopt_belt_41_restore | CLI | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0026 | 25->26 |
| E22 | 3_mcp_sm_adopt_belt_43_withdrawn | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.version_withdrawn | - | 26->26 |
| E23 | 2_sm_sync_missing_lib | CLI | BR-SOUTHMEAD | tern | REJECTED | 2 | INV-24.library_unreachable | - | 26->26 |
| E23 | 3_mcp_sm_approve_south_gas_missing_lib | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.library_unreachable | - | 26->26 |
| E24 | 2_mcp_est_adopt_digester_decoy | MCP | BR-ESTUARY | yusuf.harlan | REJECTED | 0 | INV-24.library_unreachable | - | 18->18 |
| E24 | 3_sm_sync_decoy | CLI | BR-SOUTHMEAD | tern | REJECTED | 2 | INV-24.library_unreachable | - | 26->26 |
| E25 | 2_sm_sync_variant_H | CLI | BR-SOUTHMEAD | tern | REJECTED | 2 | INV-24.library_integrity_failed | - | 26->26 |
| E25 | 3_mcp_sm_approve_south_gas_variant_H | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.library_integrity_failed | - | 26->26 |
| E25 | 5_sm_verify_south_gas_variant_Q | CLI | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 2 | INV-24.library_integrity_failed | - | 26->26 |
| E25 | 6_mcp_sm_adopt_digester_variant_Q | MCP | BR-SOUTHMEAD | yusuf.harlan | REJECTED | 0 | INV-24.library_integrity_failed | - | 26->26 |
| E26 | 1_est_pair_cli | CLI | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0019 | 18->19 |
| E26 | 2_mcp_est_pair_mcp | MCP | BR-ESTUARY | tern | ACCEPTED | 0 | - | evt-0020 | 19->20 |
| E26 | 3_est_adopt_belt_43_cli | CLI | BR-ESTUARY | yusuf.harlan | REJECTED | 2 | INV-24.version_withdrawn | - | 20->20 |
| E26 | 4_mcp_est_adopt_belt_43_mcp | MCP | BR-ESTUARY | yusuf.harlan | REJECTED | 0 | INV-24.version_withdrawn | - | 20->20 |
| E26 | 5_mcp_sm_approve_south_gas_restored | MCP | BR-SOUTHMEAD | yusuf.harlan | ACCEPTED | 0 | - | evt-0027 | 26->27 |
| E26 | 6a_est_verify_pair_cli | CLI | BR-ESTUARY | yusuf.harlan | ACCEPTED | 0 | - | evt-0021 | 20->21 |
| E26 | 6b_mcp_est_verify_pair_mcp | MCP | BR-ESTUARY | yusuf.harlan | ACCEPTED | 0 | - | evt-0022 | 21->22 |
| E27 | 1_mill_adopt_backwash_08 | CLI | BR-MILLRACE | yusuf.harlan | ACCEPTED | 0 | - | evt-0012 | 11->12 |
| E27 | 2_mcp_mill_calc_shared | MCP | BR-MILLRACE | tern | ACCEPTED | 0 | - | evt-0013 | 12->13 |
| E27 | 3_mcp_mill_approve_shared | MCP | BR-MILLRACE | yusuf.harlan | ACCEPTED | 0 | - | evt-0014 | 13->14 |
| E28 | 1a_pub_belt_44 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0045 | 44->45 |
| E28 | 1b_sub_belt_44 | CLI | BR-METHODS | callum.ivers | ACCEPTED | 0 | - | evt-0046 | 45->46 |
| E28 | 2_mcp_qual_belt_44 | MCP | BR-METHODS | greta.solano | ACCEPTED | 0 | - | evt-0047 | 46->47 |
| E28 | 3_nb_create_handover_baseline | CLI | BR-NORTHBANK | dalia.brenn | ACCEPTED | 0 | - | evt-0047 | 46->48 |
| E28 | 4a_nb_sign_contractor | CLI | BR-NORTHBANK | callum.ivers | ACCEPTED | 0 | - | evt-0049 | 48->49 |
| E28 | 4b_nb_sign_owner | CLI | BR-NORTHBANK | dalia.brenn | ACCEPTED | 0 | - | evt-0050 | 49->50 |
| E29 | 1_nb_adopt_44_no_co_cli | CLI | BR-NORTHBANK | yusuf.harlan | REJECTED | 2 | INV-24.change_order_required_after_handover | - | 50->50 |
| E29 | 2_mcp_nb_adopt_44_no_co_mcp | MCP | BR-NORTHBANK | yusuf.harlan | REJECTED | 0 | INV-24.change_order_required_after_handover | - | 50->50 |
| E29 | 3_nb_open_co | CLI | BR-NORTHBANK | tern | ACCEPTED | 0 | - | evt-0051 | 50->51 |
| E29 | 4_nb_approve_co | CLI | BR-NORTHBANK | dalia.brenn | ACCEPTED | 0 | - | evt-0052 | 51->52 |
| E29 | 5_mcp_nb_adopt_44_with_co | MCP | BR-NORTHBANK | yusuf.harlan | ACCEPTED | 0 | - | evt-0053 | 52->54 |
| E30 | 2a_replay_delivered | CLI | BR-NORTHBANK-delivered-replay | dalia.brenn | ACCEPTED | 0 | - | - | 50->50 |
| E30 | 2b_validate_delivered_replay | CLI | BR-NORTHBANK-delivered-replay | dalia.brenn | REJECTED | 1 | - | - | 50->50 |
| E30 | 3a_replay_northbank | CLI | BR-NORTHBANK-replay | dalia.brenn | ACCEPTED | 0 | - | - | 54->54 |
| E30 | 3b_validate_northbank_replay | CLI | BR-NORTHBANK-replay | dalia.brenn | REJECTED | 1 | - | - | 54->54 |
| E30 | 3c_read_baseline_northbank_replay | CLI | BR-NORTHBANK-replay | dalia.brenn | REJECTED | 2 | RULE.unknown_target | - | 54->54 |

## Checkpoints (CP1-CP6)

All six checkpoints were strictly read-only: every store's event-log count and SHA-256 hash were identical before and after reads.
Across all six checkpoints, CLI and MCP agreed on 100% of successful reads (the only structural differences were error-envelope formats on two expected `unknown target` queries: `calc.est_hash_local` and `baseline.northbank_delivery`).

| Checkpoint | Stores Read | Logs Unchanged |
|---|---|---|
| CP1 | BR-METHODS, BR-ESTUARY, BR-MILLRACE | true |
| CP2 | BR-METHODS, BR-NORTHBANK, BR-SOUTHMEAD, BR-ESTUARY | true |
| CP3 | BR-NORTHBANK, BR-SOUTHMEAD | true |
| CP4 | BR-METHODS, BR-SOUTHMEAD, BR-NORTHBANK, BR-ESTUARY | true |
| CP5 | BR-ESTUARY, BR-SOUTHMEAD, BR-MILLRACE | true |
| CP6 | BR-NORTHBANK-delivered, BR-NORTHBANK, BR-NORTHBANK-delivered-replay, BR-NORTHBANK-replay | true |

## Strict Validation (`validate --strict --json`)

| Store | Exit Code | OK | Errors | Warnings | Notes |
|---|---|---|---|---|---|
| BR-METHODS (pre-delete) | 0 | true | 0 | 0 | clean |
| BR-NORTHBANK-delivered-replay | 1 | false | 0 | 8 | calc.north_dose_a: STALE via upstream calc(s): calc.north_dry_a; calc.north_stock_a: STALE via upstream calc(s): calc.north_dose_a |
| BR-NORTHBANK-replay | 1 | false | 0 | 8 | calc.north_dose_a: STALE via upstream calc(s): calc.north_dry_a; calc.north_stock_a: STALE via upstream calc(s): calc.north_dose_a |
| BR-NORTHBANK | 1 | false | 0 | 8 | calc.north_dose_a: STALE via upstream calc(s): calc.north_dry_a; calc.north_stock_a: STALE via upstream calc(s): calc.north_dose_a |
| BR-NORTHBANK-delivered | 1 | false | 0 | 8 | calc.north_dose_a: STALE via upstream calc(s): calc.north_dry_a; calc.north_stock_a: STALE via upstream calc(s): calc.north_dose_a |
| BR-SOUTHMEAD | 1 | false | 0 | 5 | calc.south_dry: STALE (calculator_version_adopted) — project adopted newer ; calc.south_clarifier: STALE — recorded input hash fcacdabedae6 != current c |
| BR-ESTUARY | 1 | false | 0 | 8 | calc.est_odor: STALE — recorded input hash c9e83aec349e != current b8701f06; calc.est_upper: STALE — recorded input hash 15de5fcda86a != current b8701f0 |
| BR-MILLRACE | 0 | true | 0 | 1 | [info:governed] [INV-14.provisional] 2 provisional item(s) from 2 root(s) |
