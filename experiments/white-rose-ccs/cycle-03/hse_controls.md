# Cycle 3 Role Brief — `hse_controls`

- **Actor:** `hse_controls.agent`
- **Events Written:** 7 (`requirement.drax_camb_flow_cap`, `waiver.drax_camb_crossing_max` grant/close, `waiver.land_plat_max_flow` grant/close, `requirement.endurance_bhp_caprock_limit`, `approval.recorded` on `conflict.wr27_offshore_venting`).
- **Scenarios Covered:**
  - **(d) Scoped waiver lifecycle:** Defined `requirement.drax_camb_flow_cap` (`<= 305,374 kg/h`) and granted/closed both scoped max-flow waivers. Confirmed `floor_waiver_policy` blocks waiving `policy`-layer requirements without `allow_floor_waivers: true`.
  - **(g) BHP & WR-27 governance:** Codified regulatory-floor `requirement.endurance_bhp_caprock_limit` (`<= 240 barg` pending K39/K41 fracture-pressure verification and platform HIPPS `10-AA34002-A/B-D200` confirmation under D-19 >330 barg BHP risk) and recorded formal `conditional` approval hold on `conflict.wr27_offshore_venting`.
