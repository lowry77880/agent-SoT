<!-- live projection: view.mep_schedule | renderer=mep_schedule | input_set=permit-basis-v9 | input_set_hash=172e26e59be7 | derived, not a primary record -->

# MEP & ventilation schedule — permit-basis-v9

- **HVAC load (Manual J-lite)**: `calc.manual_j_lite.permit_basis_v9` (manual-j-lite@0.2.0) — status=Calculated, freshness=fresh, input_hash=9097f104b3df
- **Duct & ERV (Manual D / 62.2)**: `calc.duct_vent.permit_basis_v9` (duct-vent@0.1.0) — status=Calculated, freshness=fresh, input_hash=5fb75893def6, deps=calc.manual_j_lite.permit_basis_v9
- **Electrical service (NEC 220)**: `calc.nec_load.permit_basis_v9` (nec-220-load@0.2.0) — status=Calculated, freshness=fresh, input_hash=336585e98224
- **Plumbing & DHW (IPC WSFU / HPWH)**: `calc.plumbing_dhw.permit_basis_v9` (plumbing-dhw@0.1.0) — status=Calculated, freshness=fresh, input_hash=bfd0dafe19a0

## 1. HVAC load & equipment sizing (Manual J-lite)

| metric | value |
|---|---:|
| Cooling sensible / latent / total | 22815 / 4151 / **26965 BTU/h** (SHR 0.846) |
| Heating design load | **29155 BTU/h** |
| Exact / nominal tonnage | 2.25 / **2.5 tons** (1558 sq ft/ton) |
| Design supply airflow | **1056 CFM** |

- Equipment: variable-capacity inverter air-source heat pump (ducted); backup heat=10 kW; filtration=MERV-13 media cabinet
- Dehumidifier: dedicated whole-house ducted dehumidifier (98 pints/day)

## 2. Duct sizing, static pressure & ASHRAE 62.2 ERV balance

| check | design | limit / req | status |
|---|---:|---:|---|
| Total external static pressure (TESP) | 0.47 in. w.g. (DCR 0.94) | 0.5 in. w.g. | PASS |
| Supply trunks (west / east) | 12x10 / 10x10 in | < 700 fpm | PASS |
| Central return trunk | 22x12 in | < 600 fpm | PASS |
| ASHRAE 62.2 ERV continuous airflow | **115.0 CFM** (margin +4.0 CFM) | 111.0 CFM (Qtot=142.5, Qinf=31.5) | **PASS** |

## 3. Electrical service sizing (NEC 220.82 optional)

| metric | value |
|---|---:|
| Total calculated load | **49445 VA** |
| Required service amps @ 240V | **206.0 A** (governing HVAC: heating) |
| Fits 200A without load mgmt | False |
| Recommended service panel | **320A/400A** |

- Basis: 240V 1-phase, candidate panels=200A/320A/400A; EVSE=11520 VA (48A continuous Level 2 EVSE on 60A circuit (NEC 220.57 -> 100% demand))

## 4. Plumbing, IPC WSFU & HPWH hot-water sizing (2021 IPC / IECC R403.5)

| check | design | limit / req | status |
|---|---:|---:|---|
| Total WSFU / peak demand | **32.3 WSFU** -> **24.04 GPM** | 2021 IPC Table E103.3 | — |
| Main supply velocity (1.5" PEX-A (ID 1.244")) | 6.35 fps | <= 8.0 fps | PASS |
| Residual pressure @ critical fixture | **42.34 psi** (static 65.0 psi) | >= 25.0 psi | PASS |
| HPWH First-Hour Rating (FHR) | **87.0 GPH** (margin +15.0 GPH) | 72.0 GPH peak | **PASS** |
| Demand recirc wait / standby loss | 25.2 s (29.5 kWh/yr) | IECC R403.5 (R-6.0) | PASS |
| Annual DHW energy / CZ 2A cooling credit | **1037.9 kWh/yr** (-441.7 kWh/yr HVAC) | UEF 3.75 | — |
| Electrical VA sync (system.electrical) | 4500 VA | 4500 VA | PASS |

- Water heater: 240V hybrid heat-pump water heater (HPWH) (80 gal, UEF 3.75, conditioned interior utility room (louvered door, >700 cu ft volume)); piping=Uponor PEX-A ASTM F876 SDR9 (expansion fittings, C=150)
