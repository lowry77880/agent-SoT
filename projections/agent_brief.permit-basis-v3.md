<!-- live projection: view.agent_brief | renderer=agent_brief | input_set=permit-basis-v3 | input_set_hash=2e5709566a77 | derived, not a primary record -->

# Agent brief — permit-basis-v3

**Project**: Washington County, TX high-performance residence (case study) (Preliminary)
- single-family house, ~3500 sq ft, 1-story
- location: City of Brenham, Washington County, Texas, USA · climate zone 2A (hot-humid)

## Entities in permit-basis-v3 (12)
- `assembly.roof.cz2a` — assembly v1 — Preliminary — Unvented conditioned attic roof assembly, CZ 2A, hybrid R-38 at roof deck
- `assembly.slab.cz2a` — assembly v1 — Preliminary — Post-tensioned slab-on-grade foundation, CZ 2A expansive clay
- `assembly.wall.ext.cz2a` — assembly v2 — Preliminary — Exterior wall assembly, CZ 2A hot-humid, 2x6 with continuous exterior insulation and rainscreen
- `decision.builder_wall_override_disposition` — decision v1 — Preliminary — Disposition of builder exterior wall override (declined on permit-basis; isolated to builder-value-opt)
- `decision.jurisdiction_brenham` — decision v3 — Verified — Parcel jurisdiction set to City of Brenham, TX
- `envelope.geometry` — space v1 — Preliminary — Canonical envelope geometry, volume, and window/door schedule (~3,500 sq ft)
- `project.house` — project v2 — Preliminary — Washington County, TX high-performance residence (case study)
- `requirement.ext_wall.thermal_vapor_air` — requirement v2 — Preliminary — Exterior wall thermal, vapor-retarder and air-barrier performance
- `site.location` — site v1 — Preliminary — City of Brenham, TX site & CZ 2A design conditions
- `structure.framing` — system v1 — Preliminary — Superstructure wood framing & primary header/beam schedule (Brenham 2021 IRC)
- `system.electrical` — system v1 — Preliminary — All-electric residential service & NEC 220 load inventory
- `system.hvac` — system v1 — Preliminary — Variable-capacity inverter heat pump + dedicated dehumidifier + ERV

## Assemblies

### assembly.roof.cz2a — Unvented conditioned attic roof assembly, CZ 2A, hybrid R-38 at roof deck
version 1 · status **Preliminary** · architect/architect.lead @ 2026-12-23T11:50:58-06:00

| # | Function (outside → inside) | Material | Thickness | Property |
|---|---|---|---|---|
| 1 | roofing | standing-seam cool metal roof (high SRI) | 24 ga | reflective solar control |
| 2 | underlayment | high-temp synthetic underlayment | membrane | secondary water barrier |
| 3 | roof deck | 5/8 in CDX plywood | 5/8 in | structural sheathing |
| 4 | air/vapor control + insulation | closed-cell spray polyurethane foam (ccSPF) | 2 in | R-13; air-impermeable, Class II vapor retarder |
| 5 | cavity insulation | blown or batt mineral wool below ccSPF | 7 in | R-25 nominal |

- **nominal_r_value**: R-38 nominal (2 in ccSPF R-13 + 7 in mineral wool R-25 at roof deck)
- **framing**: engineered roof trusses / 2x10 rafters @ 24 in o.c.
- **climate_zone**: 2A
- **assumptions**:
  - Attic space conditioned via small supply/return transfer (~50 CFM) and dehumidified air.
  - 2 in ccSPF exceeds IRC R806.5 CZ 2A minimum R-5 air-impermeable insulation requirement.
- rationale: Define high-performance CZ 2A unvented conditioned attic assembly (hybrid R-38 at roof deck: 2 in closed-cell SPF air/vapor control + 7 in mineral wool) so HVAC ducts and air handler remain inside the conditioned thermal and air boundary.

### assembly.slab.cz2a — Post-tensioned slab-on-grade foundation, CZ 2A expansive clay
version 1 · status **Preliminary** · structural_engineer/structural_engineer.lead @ 2026-12-23T11:50:58-06:00

| # | Function (outside → inside) | Material | Thickness | Property |
|---|---|---|---|---|
| 1 | subgrade | engineered select fill pad per geotech report | per geotech | expansive clay mitigation |
| 2 | vapor retarder | 15-mil Class A polyethylene (ASTM E1745) | 15 mil | <0.01 perm; taped seams, sealed penetrations |
| 3 | structure | post-tensioned concrete slab with grade beams | 4-5 in slab / beams per SE | 3,000+ psi concrete |

- **nominal_r_value**: Uninsulated slab edge (F-0.73 baseline; R-5 edge thermal break optional pending termite strip detail)
- **climate_zone**: 2A
- **assumptions**:
  - Site-specific geotechnical report and structural post-tension design pending.
  - IECC 2021 CZ 2 does not mandate slab-edge insulation; termite inspection clearance governs any optional R-5 edge detail.
- rationale: Define post-tensioned slab-on-grade assembly typical for Washington County, TX expansive clay soils with 15-mil Class A sub-slab vapor retarder.

### assembly.wall.ext.cz2a — Exterior wall assembly, CZ 2A hot-humid, 2x6 with continuous exterior insulation and rainscreen
version 2 · status **Preliminary** · architect/architect.lead @ 2026-12-23T11:50:58-06:00

| # | Function (outside → inside) | Material | Thickness | Property |
|---|---|---|---|---|
| 1 | cladding | fiber-cement lap siding (Preliminary) | 5/16 in | ventilated behind |
| 2 | rainscreen / drainage & ventilation gap | vertical furring strips | 3/4 in | drained and vented cavity |
| 3 | continuous exterior insulation | mineral wool board (vapor-open, hydrophobic) | 1-1/2 in | R-6 nominal |
| 4 | water-resistive barrier + air barrier | vapor-open mechanically attached WRB, taped | membrane | >20 perm; continuous air barrier |
| 5 | structural sheathing | plywood or OSB | 7/16 in | shear; ~1-2 perm (OSB, dry) |
| 6 | structure + cavity insulation | 2x6 framing with mineral wool or dense-pack cellulose cavity fill | 5-1/2 in | R-21 (mineral wool) / R-20+ (cellulose) |
| 7 | interior finish | 1/2 in gypsum board, latex paint | 1/2 in | Class III vapor retarder if paint rated <=10 perm |

- **nominal_r_value**: ~R-27 nominal (R-21 cavity + R-6 ci), before framing factor; whole-wall R/U to come from calc.envelope_ua_and_manual_j
- **framing**: 2x6 SPF/SYP studs @ 16 in o.c. (Preliminary)
- **climate_zone**: 2A
- **control_layers**:
  - water: cladding + rainscreen gap + WRB
  - air: taped vapor-open WRB on sheathing (primary air barrier)
  - vapor: vapor-open exterior layers; interior limited to Class III; assembly dries inward
  - thermal: R-21 cavity + R-6 continuous exterior, reduces thermal bridging
- **assumptions**:
  - Material brands and exact permeance ratings not yet selected.
  - Whole-wall U-factor not yet calculated.
- **open_questions**:
  - Confirm cladding attachment through 1-1/2 in mineral wool ci (fastener schedule).
  - Confirm air-barrier continuity details at rim, openings and top plate.
- rationale: Add structured numeric thermal_params (cavity R-21, continuous insulation R-6, 20% framing factor, layer R-values) to support deterministic parallel-path UA and dew-point calculators and clean scenario overrides.

## Effective requirements (layered)

### requirement.ext_wall.thermal_vapor_air — Exterior wall thermal, vapor-retarder and air-barrier performance
applies to: assembly.wall.ext.cz2a
layer order (low → high precedence): national_code → state_local → owner → builder

**wall_insulation_min_r** — minimum wood-frame wall insulation, prescriptive (direction=min)
- effective: **R-20 cavity minimum plus continuous exterior insulation (high-performance target)** ← won by `owner` (Preliminary)
- mandatory code floor: R-13 cavity (or R-10 continuous) (`national_code`)
  - `national_code` [baseline, Preliminary] R-13 cavity (or R-10 continuous) — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `state_local` [adopt, Preliminary] R-13 cavity or R-10 ci (Brenham 2021 IRC / TX 2015 IECC CZ 2A) — confirms national_code (no change) — source: City of Brenham, TX: 2021 IRC (Ord. O-24-019, eff. 2024-08-15); Texas statewide residential energy code floor (2015 IRC Ch. 11 / 2015 IECC)
  - `owner` [target, Preliminary] R-20 cavity minimum plus continuous exterior insulation (high-performance target) — tightens: supersedes national_code — source: homeowner high-performance brief
  - `builder` [override, Preliminary] R-19 cavity, no continuous insulation (builder standard practice) — NOT APPLIED: builder override relaxes owner without recorded owner acceptance; owner governs — source: builder standard practice (proposed)

**wall_u_max** — maximum wood-frame wall U-factor (alternate path) (direction=max)
- effective: **U-0.050 whole-wall target** ← won by `owner` (Preliminary)
- mandatory code floor: U-0.084 (`national_code`)
  - `national_code` [baseline, Preliminary] U-0.084 — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `owner` [target, Preliminary] U-0.050 whole-wall target — tightens: supersedes national_code — source: homeowner high-performance brief

**interior_vapor_retarder_allowed** — interior vapor retarder classes allowed (smaller allowed set = stricter) (direction=max)
- effective: **Class III only (Class I/II not permitted in CZ 1-2)** ← won by `national_code` (Preliminary)
- mandatory code floor: Class III only (Class I/II not permitted in CZ 1-2) (`national_code`)
  - `national_code` [baseline, Preliminary] Class III only (Class I/II not permitted in CZ 1-2) — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `state_local` [clarify, Preliminary] Class III only (Brenham 2021 IRC R702.7, CZ 1-2) — confirms national_code (no change) — source: City of Brenham, TX: 2021 IRC (Ord. O-24-019, eff. 2024-08-15); Texas statewide residential energy code floor (2015 IRC Ch. 11 / 2015 IECC)
  - `owner` [target, Preliminary] Class III only; no interior polyethylene or vinyl wallcovering — confirms national_code (no change) — source: homeowner high-performance brief

**air_barrier** — continuous air barrier: required method/assembly (nominal) (direction=nominal)
- effective: **continuous air barrier required; installation per Table R402.4.1.1** ← won by `national_code` (Preliminary)
- mandatory code floor: continuous air barrier required; installation per Table R402.4.1.1 (`national_code`)
  - `national_code` [baseline, Preliminary] continuous air barrier required; installation per Table R402.4.1.1 — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `owner` [clarify, Preliminary] continuous air barrier (as code), detailed at all penetrations — confirms national_code (no change) — source: homeowner high-performance brief
  - `builder` [override, Preliminary] taped OSB sheathing as air/water barrier (builder practice) — NOT APPLIED: builder override changes national_code without recorded owner acceptance; national_code governs — source: builder standard practice (proposed)

**envelope_air_leakage_max_ach50** — whole-house airtightness, maximum air changes per hour at 50 Pa (direction=max)
- effective: **<= 2.0 ACH50 whole-house target** ← won by `owner` (Preliminary)
- mandatory code floor: 5.0 ACH50 (IECC 2021, CZ 0-2) (`national_code`)
  - `national_code` [baseline, Preliminary] 5.0 ACH50 (IECC 2021, CZ 0-2) — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `state_local` [adopt, Preliminary] 5.0 ACH50 (Brenham 2021 IRC / IECC CZ 0-2) — confirms national_code (no change) — source: City of Brenham, TX: 2021 IRC (Ord. O-24-019, eff. 2024-08-15); Texas statewide residential energy code floor (2015 IRC Ch. 11 / 2015 IECC)
  - `owner` [target, Preliminary] <= 2.0 ACH50 whole-house target — tightens: supersedes national_code — source: homeowner high-performance brief

Conflicts / open override questions:
- wall_insulation_min_r: NOT APPLIED: builder override relaxes owner without recorded owner acceptance; owner governs
- air_barrier: NOT APPLIED: builder override changes national_code without recorded owner acceptance; national_code governs

## Calculation bindings
- `calc.structural_header.permit_basis_v3` structural-header@0.1.0 — run_state=complete, freshness=fresh, status=Verified, input_hash=58d795dac337
- `calc.envelope_ua.permit_basis_v3` envelope-ua@0.2.0 — run_state=complete, freshness=fresh, status=Calculated, input_hash=73b6b78ec2fd
- `calc.manual_j_lite.permit_basis_v3` manual-j-lite@0.2.0 — run_state=complete, freshness=fresh, status=Calculated, input_hash=901c205763da
- `calc.nec_load.permit_basis_v3` nec-220-load@0.2.0 — run_state=complete, freshness=fresh, status=Calculated, input_hash=336585e98224

## Open issues
- requirement conflict `requirement.ext_wall.thermal_vapor_air` / wall_insulation_min_r: NOT APPLIED: builder override relaxes owner without recorded owner acceptance; owner governs
- requirement conflict `requirement.ext_wall.thermal_vapor_air` / air_barrier: NOT APPLIED: builder override changes national_code without recorded owner acceptance; national_code governs

## Resolved issues
- `issue.jurisdiction_code_edition`: Determine parcel jurisdiction (Brenham city limits / ETJ / unincorporated Washington County) and the governing IRC/IECC edition; state_local requirement layer stays Preliminary until then. — resolved (evt-0015 via decision.jurisdiction_brenham (evt-0009)): City of Brenham (city limits) selected; 2021 IRC + TX 2015 IECC baseline pinned in state_local layer.
