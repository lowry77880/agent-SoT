# Cycle 3 Role Brief — `lead_eng`

- **Actor:** `lead_eng.agent`
- **Events Written:** 42 (13 KKD document registrations, 2 discipline baselines, CR assessments/approvals/rejections/closures, 2 sizing requirements + revisions, `doc.k29` revision to `FEED-Rev1`, 3 `suspect.confirmed` events).
- **Scenarios Covered:**
  - **Upgrade & baselines:** Registered 13 KKDs at `FEED-Rev0` and froze `baseline.feed_onshore` + `baseline.feed_offshore` (`--change-control enforce`).
  - **(c) Pure SoD test:** Blocked from approving its own `cr.lead_sod_test` by `separation_of_duties` even though `lead_eng` holds `approve_change` permission.
  - **(d) Requirement worsening:** Hit `field_provenance.kind` vs `origin` schema error when passing `kind: "calculated"`; succeeded with `kind: "derived", origin: "calculated"`, triggering `waiver.land_plat_max_flow` -> `needs_reapproval`.
  - **(e) Overlapping & partial-rejected CRs:** Approved both overlapping roughness CRs without CLI warning; rejected `cr.barm_partial_reject` after `evt-0174` without CLI warning.
  - **(f) Document revision:** Revised `doc.k29` to `FEED-Rev1` and confirmed 3 requirement-level suspect items.
