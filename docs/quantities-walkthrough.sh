#!/usr/bin/env bash
# agent-SoT v2.0-alpha.1 Quantities Walkthrough — Domain-Neutral End-to-End Demo
# Builds fixtures/quantities-demo exercising typed quantities, governed unit extensions,
# mixed-unit requirement checks, worst-case tolerances, affine/delta calc contracts,
# measurement uncertainty guard bands (indeterminate), and legacy migrate-units (origin: inferred).
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STORE="${1:-$REPO_ROOT/fixtures/quantities-demo}"
SOT=(python3 "$REPO_ROOT/sot.py" --root "$STORE")

rm -rf "$STORE"
"${SOT[@]}" init "$STORE" --name "quantities-demo" --title "Thermal Transfer Loop (v2.0-alpha.1 Quantities Demo)" --domain "general-engineering" --role admin >/dev/null

# Configure store-level atmospheric reference and dimension-typed field schemas in manifest.json
python3 - "$STORE/manifest.json" <<'PY'
import json, sys
mp = sys.argv[1]
with open(mp, "r", encoding="utf-8") as f:
    m = json.load(f)
m["atm_ref"] = {"v": 1.01325, "unit": "bara"}
m["field_schemas"] = {
    "assembly": {
        "design_pressure": {"dimension": "pressure", "default_unit": "barg"},
        "inner_diameter": {"dimension": "length", "default_unit": "mm"},
        "wall_thickness": {"dimension": "length", "default_unit": "mm"},
        "support_load": {"dimension": "distributed_load"}
    },
    "system": {
        "mass_flow": {"dimension": "mass_flow", "default_unit": "kg/s"},
        "inlet_temp": {"dimension": "temperature", "kind": "absolute", "default_unit": "degC"},
        "temp_change": {"dimension": "temperature", "kind": "delta", "default_unit": "ddegC"}
    },
    "material": {
        "h2o_content": {"dimension": "concentration", "default_unit": "ppm"}
    }
}
with open(mp, "w", encoding="utf-8") as f:
    json.dump(m, f, indent=2)
PY

# 1. Extend the governed unit table with a custom structural unit (kip/ft, alias klf)
"${SOT[@]}" define-unit "kip/ft" --dimension distributed_load --scale 14593.9029 --si-unit "N/m" --aliases "klf"   --role admin --rationale "Register structural distributed load unit kip/ft (klf)" >/dev/null

# 2. Create pipe assembly with typed pressure+tolerance+case, inches bore, and one legacy bare wall_thickness
"${SOT[@]}" propose --type entity.created --subject assembly.transfer_pipe --kind assembly   --role admin --rationale "Define transfer pipe with typed pressure, inch bore, and legacy bare wall thickness"   --title "High-Pressure Transfer Pipe" --evidence document:BOD-200@RevA   --data '{"design_pressure":{"v":235,"unit":"barg","tol":{"abs":5},"case":"max"},"inner_diameter":{"v":11.4,"unit":"in"},"wall_thickness":14.2,"support_load":{"v":1.5,"unit":"klf"}}' >/dev/null

# 3. Migrate legacy bare number wall_thickness -> {"v": 14.2, "unit": "mm"} with provenance origin="inferred"
"${SOT[@]}" migrate-units --entity assembly.transfer_pipe --role admin   --rationale "Upgrade legacy bare wall_thickness using schema default_unit (mm)" >/dev/null

# 4. Create heat exchanger system with absolute inlet temp + delta temp_change (18 ddegF = 10 ddegC)
"${SOT[@]}" propose --type entity.created --subject system.cooler_hx --kind system   --role admin --rationale "Define cooler heat exchanger with absolute and delta temperatures"   --title "Process Cooler HX-101" --evidence document:DS-HX101@Rev1   --payload '{"kind":"system","title":"Process Cooler HX-101","refs":["assembly.transfer_pipe"],"data":{"mass_flow":{"v":3600,"unit":"kg/h"},"cp":{"v":4.186,"unit":"kJ/(kg*K)"},"inlet_temp":{"v":50,"unit":"degC"},"temp_change":{"v":18,"unit":"ddegF"}}}' >/dev/null

# 5. Create lab gas sample with measurement uncertainty (49.2 ± 1.1 ppm, k=2 -> guard-band indeterminate vs <= 50 ppm)
"${SOT[@]}" propose --type entity.created --subject material.process_gas --kind material   --role admin --rationale "Record lab moisture measurement with GUM k=2 uncertainty"   --title "Process Gas Sample" --evidence document:LAB-2026-041   --data '{"h2o_content":{"v":49.2,"unit":"ppm","unc":{"u_std":0.55,"k":2,"type":"B"}}}' >/dev/null

# 6. Define typed requirements (pressure envelope, mixed-unit mm vs in bore, moisture guard-band)
"${SOT[@]}" propose --type requirement.defined --subject req.maop_envelope   --role admin --rationale "Enforce worst-case pressure <= 240 barg"   --title "MAOP Pressure Envelope" --evidence standard:ASME-B31.3   --data '{"target":"assembly.transfer_pipe","layer":"regulatory","constraints":[{"field":"design_pressure","op":"<=","value":{"v":240,"unit":"barg"}}]}' >/dev/null

"${SOT[@]}" propose --type requirement.defined --subject req.min_bore   --role admin --rationale "Enforce minimum internal bore >= 280 mm (checked against 11.4 in)"   --title "Minimum Pipe Bore" --evidence document:BOD-200@RevA   --data '{"target":"assembly.transfer_pipe","layer":"regulatory","constraints":[{"field":"inner_diameter","op":">=","value":{"v":280,"unit":"mm"}}]}' >/dev/null

"${SOT[@]}" propose --type requirement.defined --subject req.h2o_spec   --role admin --rationale "Moisture limit <= 50 ppm (surfaces guard-band indeterminate)"   --title "Moisture Specification" --evidence standard:ISO-27913   --data '{"target":"material.process_gas","constraints":[{"field":"h2o_content","op":"<=","value":{"v":50,"unit":"ppm"}}]}' >/dev/null

# 7. Add deterministic heat-duty calculator with typed input_contracts (temperature/delta) and output_contract (kW)
mkdir -p "$STORE/calcs"
cat > "$STORE/calcs/heat_duty.py" <<'PY'
#!/usr/bin/env python3
"""Deterministic heat duty calculator Q = m_dot * cp * dT using pre-converted typed_inputs."""
import json
import sys

snap = json.load(sys.stdin)
ti = snap["typed_inputs"]
q_kw = ti["m_dot"]["v"] * ti["cp"]["v"] * ti["dT"]["v"]
print(json.dumps({
    "engine": {"name": "heat_duty", "version": "1.0.0"},
    "summary": {"heat_duty": round(q_kw, 4)},
    "details": {"m_dot_kg_s": ti["m_dot"]["v"], "cp_kJ_kgK": ti["cp"]["v"], "dT_ddegC": ti["dT"]["v"]},
}))
PY
chmod +x "$STORE/calcs/heat_duty.py"

"${SOT[@]}" propose --type input_set.defined --subject quantities-v1   --role admin --rationale "Pin quantities demo input set" --evidence statement:demo-setup   --payload '{"members":{"assembly.transfer_pipe":2,"system.cooler_hx":1,"material.process_gas":1,"req.maop_envelope":1,"req.min_bore":1,"req.h2o_spec":1}}' >/dev/null

"${SOT[@]}" propose --type input_set.promoted --subject quantities-v1   --role admin --rationale "Promote quantities-v1 as default input set" --evidence statement:demo-setup   --payload '{"input_set":"quantities-v1"}' >/dev/null

"${SOT[@]}" bind-calc --id calc.heat_duty -s quantities-v1 --tool heat_duty --tool-version 1.0.0   --role admin --rationale "Bind heat-duty calc with delta-T input contract and kW output contract"   --input system.cooler_hx   --input-contracts '{"m_dot":{"path":"system.cooler_hx.mass_flow","dimension":"mass_flow","unit":"kg/s"},"cp":{"path":"system.cooler_hx.cp","dimension":"specific_heat","unit":"kJ/(kg*K)"},"dT":{"path":"system.cooler_hx.temp_change","dimension":"temperature","kind":"delta","unit":"ddegC"}}'   --output-contract '{"heat_duty":{"dimension":"power","unit":"kW","kind":"linear"}}' >/dev/null

"${SOT[@]}" recompute -s quantities-v1 --role admin --rationale "Compute heat duty with unit-converted inputs" >/dev/null
"${SOT[@]}" validate --json
