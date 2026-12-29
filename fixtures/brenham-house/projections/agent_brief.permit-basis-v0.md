<!-- live projection: view.agent_brief | renderer=agent_brief | input_set=permit-basis-v0 | input_set_hash=9cef243bddcb | derived, not a primary record -->

# Agent brief — permit-basis-v0

**Project**: Washington County, TX high-performance residence (case study) (Preliminary)
- single-family house, ~3500 sq ft, 1-story
- location: Washington County, Texas, USA · climate zone 2A (hot-humid)

## Entities in permit-basis-v0 (3)
- `assembly.wall.ext.cz2a` — assembly v1 — Preliminary — Exterior wall assembly, CZ 2A hot-humid, 2x6 with continuous exterior insulation and rainscreen
- `project.house` — project v1 — Preliminary — Washington County, TX high-performance residence (case study)
- `requirement.ext_wall.thermal_vapor_air` — requirement v1 — Preliminary — Exterior wall thermal, vapor-retarder and air-barrier performance

## Assemblies

### assembly.wall.ext.cz2a — Exterior wall assembly, CZ 2A hot-humid, 2x6 with continuous exterior insulation and rainscreen
version 1 · status **Preliminary** · architect/architect.lead @ 2026-12-23T08:35:00-06:00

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
- rationale: Propose a hot-humid (CZ 2A) exterior wall that keeps the condensing surface warm with continuous exterior insulation, lets the wall dry inward (vapor-open WRB, no interior poly), and drains bulk water through a ventilated rainscreen.

## Effective requirements (layered)

### requirement.ext_wall.thermal_vapor_air — Exterior wall thermal, vapor-retarder and air-barrier performance
applies to: assembly.wall.ext.cz2a
layer order (low → high precedence): national_code → state_local → owner → builder

**wall_insulation_min_r** — minimum wood-frame wall insulation, prescriptive (direction=min)
- effective: **R-20 cavity minimum plus continuous exterior insulation (high-performance target)** ← won by `owner` (Preliminary)
- mandatory code floor: R-13 cavity (or R-10 continuous) (`national_code`)
  - `national_code` [baseline, Preliminary] R-13 cavity (or R-10 continuous) — sets baseline — source: IECC 2021 Table R402.1.2/R402.1.3 (CZ 2); IRC 2021 R702.7; IECC 2021 R402.4
  - `state_local` [adopt, Preliminary] R-13 (Texas-adopted 2015 IECC CZ2; Brenham 2021 IRC CZ2 also R-13) — confirms national_code (no change) — source: Texas statewide energy code: 2015 IRC Ch. 11 (= 2015 IECC), eff. Sept 2016; Tex. Loc. Gov't Code 233.153; City of Brenham (county seat) 2021 IRC, Ord. O-24-019 (2024-08-15)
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
  - `state_local` [clarify, Preliminary] Class III only where 2021 IRC applies; 2015 IRC vapor rules differ — confirm edition — confirms national_code (no change) — source: Texas statewide energy code: 2015 IRC Ch. 11 (= 2015 IECC), eff. Sept 2016; Tex. Loc. Gov't Code 233.153; City of Brenham (county seat) 2021 IRC, Ord. O-24-019 (2024-08-15)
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
  - `state_local` [adopt, Preliminary] 5.0 ACH50 (Texas-adopted 2015 IECC CZ2; confirm against governing edition) — confirms national_code (no change) — source: Texas statewide energy code: 2015 IRC Ch. 11 (= 2015 IECC), eff. Sept 2016; Tex. Loc. Gov't Code 233.153; City of Brenham (county seat) 2021 IRC, Ord. O-24-019 (2024-08-15)
  - `owner` [target, Preliminary] <= 2.0 ACH50 whole-house target — tightens: supersedes national_code — source: homeowner high-performance brief

Conflicts / open override questions:
- wall_insulation_min_r: NOT APPLIED: builder override relaxes owner without recorded owner acceptance; owner governs
- air_barrier: NOT APPLIED: builder override changes national_code without recorded owner acceptance; national_code governs

## Calculation bindings
- `calc.envelope_ua_and_manual_j` manual-j-engine@pending — run_state=pending_run, freshness=unrun, status=Preliminary, input_hash=517846808456
  - missing expected inputs: project.house:orientation, project.house:window_schedule, site.location:design_conditions

## Open issues
- `issue.jurisdiction_code_edition`: Determine parcel jurisdiction (Brenham city limits / ETJ / unincorporated Washington County) and the governing IRC/IECC edition; state_local requirement layer stays Preliminary until then. (Preliminary, raised by architect)
- requirement conflict `requirement.ext_wall.thermal_vapor_air` / wall_insulation_min_r: NOT APPLIED: builder override relaxes owner without recorded owner acceptance; owner governs
- requirement conflict `requirement.ext_wall.thermal_vapor_air` / air_barrier: NOT APPLIED: builder override changes national_code without recorded owner acceptance; national_code governs
