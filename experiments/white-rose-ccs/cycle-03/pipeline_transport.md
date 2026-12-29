# Cycle 3 Role Brief — `pipeline_transport`

- **Actor:** `pipeline_transport.agent` (and `pipeline_transport_stale.agent` for Scenario b)
- **Events Written:** 17 (`cr.camb_barm_docref`, `camb_barm@v4`, `drax_camb` crossing ID & upsize CRs, `land_plat` D-19 ID & X70 upsize CRs, `cr.overlap_roughness_a`, `cr.barm_partial_reject`, 3 `suspect.confirmed` events).
- **Scenarios Covered:**
  - **(b) Stale-read write:** Rejected cleanly with `subject_conflict` (exit 3) when attempting `--expected-subject-version 3` on `pipeline_section.camb_barm@v4`.
  - **(c) Authority & SoD:** Blocked from self-approving `cr.self_approve_test` (`authority_policy` + `separation_of_duties`) and blocked from granting a waiver on `requirement.onshore_maop` (`authority_policy` + `floor_waiver_policy`).
  - **(d) Pipeline sizing waiver:** Recorded real K29 Table 4.11 crossing ID (`289.8 mm`) on `pipeline_section.drax_camb` and illustrative post-D-19 ID (`552.0 mm`) on `pipeline_section.land_plat`; executed corrective upsize CRs (`305.0 mm` and `566.0 mm`) closing both waivers.
  - **(e) Overlapping & partial-rejected CRs:** Opened `cr.overlap_roughness_a` (overlapping `cr.overlap_roughness_b`) and partially implemented `cr.barm_partial_reject` (`station.barm.ambient_design_min_c = -10`, `evt-0174`) prior to rejection.
  - **(f) Suspect confirmation:** Cleared 3 `doc.k29@FEED-Rev1` / `requirement.land_plat_sizing@v3` suspect items via `confirm-suspect`.
- **Key Friction:** Implemented CRs remain in `approved` state unless explicitly transitioned to `closed`, generating false-positive overlap entries in `view suspect` when a follow-up CR touches the same field.
