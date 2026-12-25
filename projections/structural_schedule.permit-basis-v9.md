<!-- live projection: view.structural_schedule | renderer=structural_schedule | input_set=permit-basis-v9 | input_set_hash=172e26e59be7 | derived, not a primary record -->

# Structural framing & foundation schedule — permit-basis-v9

- **Framing header calc**: `calc.structural_header.permit_basis_v9` (structural-header@0.1.0) — status=Calculated, freshness=fresh, input_hash=96f974f0580d
- **Foundation pier/grade-beam calc**: `calc.slab_pier.permit_basis_v9` (slab-pier@0.1.0) — status=Calculated, freshness=fresh, input_hash=c1f365526c0f, deps=calc.structural_header.permit_basis_v9

## 1. Framing header & carry-beam schedule

_Basis: 2021 IRC R602.7 / NDS 2018 ASD; roof D=15 psf, Lr=20 psf, Cd=1.25._

| member | location | span (ft) | total load (plf) | recommended section | max DCR | end reaction (lb) | min bearing (in) / jacks | status |
|---|---|---:|---:|---|---:|---:|---|---|
| `garage_door_16ft` | 2-car garage main door header (east gable/eave) | 16 | 526.5 | 2-ply 1.75x11.875 2.0E LVL | 0.993 | 4212.0 | 2.13 in / 2 jack(s) | PASS |
| `great_room_rear_slider_12ft` | North great-room multi-slide glass wall header | 12 | 594.5 | 2-ply 1.75x11.875 2.0E LVL | 0.71 | 3567.0 | 1.8 in / 2 jack(s) | PASS |
| `front_entry_porch_beam_14ft` | South covered front entry porch carry beam | 14 | 365 | 2-ply 1.75x11.875 2.0E LVL | 0.461 | 2555.0 | 1.5 in / 1 jack(s) | PASS |
| `great_room_interior_ridge_18ft` | Interior open-concept great room / kitchen carry beam | 18 | 550 | 2-ply 1.75x14 2.0E LVL | 0.902 | 4950.0 | 2.5 in / 2 jack(s) | PASS |

**Summary**: 4 members, max end reaction = **4950.0 lb**, all pass = True.

## 2. Foundation pier pad & PT grade-beam schedule

_Basis: ACI 318-19 §22.6.5.2 & §22.8.3.2 / ASCE 7-22 LRFD / PTI DC10.5; f'c=3000.0 psi, q_allow=2500.0 psf._

| member | support type | R_svc / P_u (lb) | pad / beam (in) | soil bearing | concrete bearing DCR | punching shear DCR (φVc) | gov DCR | status |
|---|---|---:|---|---|---:|---|---:|---|
| `garage_door_16ft` | perimeter_pt_grade_beam | 4212.0 / 5950.4 | 12.0×24.0 PT beam | req dist 1.91 ft @ 2200.0 plf | 0.145 | n/a (grade beam) | 0.145 | PASS |
| `great_room_rear_slider_12ft` | perimeter_pt_grade_beam | 3567.0 / 5048.4 | 12.0×24.0 PT beam | req dist 1.62 ft @ 2200.0 plf | 0.123 | n/a (grade beam) | 0.123 | PASS |
| `front_entry_porch_beam_14ft` | perimeter_pt_grade_beam | 2555.0 / 3626.0 | 12.0×24.0 PT beam | req dist 1.16 ft @ 2200.0 plf | 0.114 | n/a (grade beam) | 0.114 | PASS |
| `great_room_interior_ridge_18ft` | interior_thickened_pier_pad | 4950.0 / 7020.0 | 24.0×24.0×18.0 pad | 1462.5 psf (DCR 0.585) | 0.171 | 0.0418 (167,910 lb) | 0.585 | PASS |

**Summary**: 4 supports checked, max governing DCR = **0.585**, all pass = True.
- _Control check_: unthickened 4.0 in slab punching shear DCR = **0.9042** — confirms 24x24x18 in thickened interior pier pad is required.

## 3. Wind lateral bracing & roof uplift (2021 IRC R602.10 / R802.11)

- **Lateral/uplift calc**: `calc.wind_lateral.permit_basis_v9` (wind-lateral@0.1.0) — status=Calculated, freshness=fresh, input_hash=67fc2992dcec
_Basis: 2021 IRC R602.10 (CS-WSP) & R802.11 / ASCE 7-16 ASD; Vult=115.0 mph, Exposure B, wall height=10.0 ft (h_factor=1.1), method=CS-WSP._

| braced wall line | orient | length (ft) | perp spacing (ft) | req (ft) | provided (ft) | panels | DCR | status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `BWL-N` | N | 82.0 | 42.0 | 5.22 | 18.0 | 4 | 0.29 | PASS |
| `BWL-S` | S | 82.0 | 42.0 | 5.22 | 22.0 | 4 | 0.237 | PASS |
| `BWL-E` | E | 60.0 | 45.0 | 5.55 | 12.0 | 3 | 0.462 | PASS |
| `BWL-W` | W | 60.0 | 45.0 | 5.55 | 24.0 | 4 | 0.231 | PASS |

- **Roof uplift**: net ASD = **0.0 plf** (**0.0 lb/truss** @ 24.0 in o.c.), specified connector **Simpson H2.5A** (565.0 lb ASD, DCR=0.0, PASS).
- **Sill anchorage**: 1/2 in anchor bolts @ **6.0 ft o.c.** (max allowed 6.0 ft o.c., PASS). Overall lateral_pass = **True**.

## 4. Foundation assembly notes & provenance
- `assembly.slab.cz2a` v3 (Preliminary) — structural_engineer/se.lead @ 2026-12-24T10:55:00-06:00
  - Site-specific geotechnical report and structural post-tension design pending.
  - IECC 2021 CZ 2 does not mandate slab-edge insulation; termite inspection clearance governs any optional R-5 edge detail.
  - Concentrated roof/carry-beam point loads up to 4,950 lb (per calc.structural_header) transfer into perimeter grade beams and an interior 24x24x18 in thickened pad/grade-beam pier pending site geotech bearing report and PTI DC10.5 SE punching-shear check.
