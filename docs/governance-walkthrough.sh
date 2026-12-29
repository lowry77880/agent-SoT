#!/usr/bin/env bash
# agent-SoT v1.7 Governance Walkthrough — Domain-Neutral End-to-End Demo
# Builds fixtures/governance-demo exercising authority, baselines, CRs, impact analysis,
# requirements traceability, specified-value provenance, document revisions, and suspect queues.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
STORE="${1:-$REPO_ROOT/fixtures/governance-demo}"
SOT=(python3 "$REPO_ROOT/sot.py" --root "$STORE")

rm -rf "$STORE"
"${SOT[@]}" init "$STORE" --name "governance-demo" --title "Process Cooling Loop (v1.7 Governance Demo)" --domain "process-engineering" --role admin >/dev/null

# Configure declarative authority policy, source trust tiers, and role read scopes in manifest.json
python3 - "$STORE/manifest.json" <<'PY'
import json, sys
mp = sys.argv[1]
with open(mp, "r", encoding="utf-8") as f:
    m = json.load(f)
m["roles"] = ["admin", "lead_eng", "safety_reviewer", "design_eng", "observer"]
m["role_permissions"] = {
    "admin": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
    "lead_eng": ["discover", "read", "propose", "bind-calc", "view", "verify", "promote"],
    "safety_reviewer": ["discover", "read", "propose", "view", "verify"],
    "design_eng": ["discover", "read", "propose", "bind-calc", "view"],
    "observer": ["discover", "read", "view"],
}
m["authority_policy"] = {
    "mode": "enforce",
    "source_trust_tiers": [
        "regulator", "client_spec", "approved_design", "standard", "vendor_data", "calculated", "assumption"
    ],
    "rules": [
        {"role": "admin", "actions": ["*"], "kinds": ["*"], "fields": ["*"]},
        {"role": "lead_eng", "actions": ["assert", "supersede", "approve_change", "approve", "baseline", "resolve_conflict"], "kinds": ["*"], "fields": ["*"]},
        {"role": "safety_reviewer", "actions": ["assert", "supersede", "resolve_conflict", "approve", "waive_requirement"], "kinds": ["*"], "fields": ["*"]},
        {"role": "design_eng", "actions": ["assert", "supersede"], "kinds": ["system", "assembly", "document", "change_request"], "fields": ["*"]},
        {"role": "design_eng", "effect": "deny", "actions": ["supersede"], "kinds": ["system"], "fields": ["max_pressure_bar"]},
    ],
    "read_scopes": {
        "design_eng": {"deny_kinds": ["decision"], "deny_fields": ["commercial_budget_usd"]}
    },
}
with open(mp, "w", encoding="utf-8") as f:
    json.dump(m, f, indent=2)
PY

# 1. Register controlled client Basis of Design document at RevA
"${SOT[@]}" propose --type entity.created --subject doc.client_bod --kind document \
  --role lead_eng --rationale "Register client Basis of Design RevA" \
  --title "Client Basis of Design" --evidence document:BOD-100@RevA \
  --data '{"doc_number":"BOD-100","revision":"RevA","doc_type":"client_spec","issued_by":"Client Ops"}' >/dev/null

# 2. Create engineering system with specified-value provenance + one conflicted field
"${SOT[@]}" propose --type entity.created --subject system.cooling_loop --kind system \
  --role design_eng --rationale "Define cooling loop parameters" \
  --title "Primary Process Cooling Loop" --evidence document:BOD-100@RevA \
  --data '{"design_pressure_bar":16.0,"max_pressure_bar":20.0,"flow_m3_h":120,"commercial_budget_usd":450000}' \
  --field-provenance '{
    "design_pressure_bar":{"kind":"sourced","origin":"specified","specifier":"client.ops","approver":"lead_eng.agent","sources":[{"document":"doc.client_bod","revision":"RevA","clause":"3.1"}]},
    "max_pressure_bar":{"kind":"sourced","origin":"specified","specifier":"hse.lead","approver":"safety_reviewer.agent","sources":[{"document":"doc.client_bod","revision":"RevA","clause":"3.2"}]},
    "flow_m3_h":{"kind":"conflicted","competing":[{"value":120,"source":"vendor_pump_brochure"},{"value":135,"source":"doc.client_bod"}]}
  }' >/dev/null

# 3. Create referencing assembly & versioned requirement with allocation + verification
"${SOT[@]}" propose --type entity.created --subject assembly.heat_exchanger --kind assembly \
  --role design_eng --rationale "Define shell-and-tube exchanger linked to loop" --evidence document:BOD-100@RevA \
  --payload '{"kind":"assembly","title":"Shell-and-Tube Heat Exchanger","data":{"duty_mw":4.2},"refs":["system.cooling_loop"]}' >/dev/null

"${SOT[@]}" propose --type requirement.defined --subject requirement.loop_pressure \
  --role lead_eng --rationale "Define loop design pressure requirement" \
  --title "Cooling Loop Pressure Rating" --evidence document:BOD-100@RevA \
  --data '{"statement":"Primary cooling loop design pressure shall be >= 16.0 bar per BOD-100 3.1","req_status":"approved","source":{"document":"doc.client_bod","revision":"RevA","clause":"3.1"},"allocations":[{"subject":"system.cooling_loop","field":"design_pressure_bar","confirmed_req_version":1}],"verification":{"method":"analysis","status":"passed","verified_req_version":1,"evidence":["calc.pressure_check_v1"]}}' >/dev/null

# 4. Freeze FEED baseline with enforced change control on kind=system
"${SOT[@]}" baseline create baseline.feed_v1 --role lead_eng --rationale "Freeze FEED baseline" \
  --title "FEED Baseline v1" --change-control enforce --kinds system >/dev/null

# 5. Formal Change Request lifecycle (create -> assess -> approve -> implement -> verify -> close)
"${SOT[@]}" cr create cr.001 --role design_eng --targets system.cooling_loop \
  --title "Increase loop design pressure to 18.0 bar" --rationale "Accommodate peak summer ambient head" >/dev/null
"${SOT[@]}" cr assess cr.001 --role lead_eng --rationale "Attach downstream impact analysis" >/dev/null
"${SOT[@]}" cr transition cr.001 --to approved --role lead_eng --rationale "Approved by Lead Engineer" >/dev/null
"${SOT[@]}" approve cr.001 --role lead_eng --decision approved --rationale "Formal CR-001 sign-off" >/dev/null

"${SOT[@]}" propose --type entity.revised --subject system.cooling_loop \
  --role design_eng --rationale "Implement CR-001: bump design_pressure_bar to 18.0" \
  --change-request cr.001 --evidence change_request:cr.001 --data '{"design_pressure_bar":18.0}' \
  --field-provenance '{"design_pressure_bar":{"kind":"sourced","origin":"specified","specifier":"design_eng.agent","sources":[{"document":"doc.client_bod","revision":"RevA","clause":"3.1"}],"rationale":"Updated to 18.0 bar under approved CR-001","decision_ref":"cr.001"}}' >/dev/null

"${SOT[@]}" cr transition cr.001 --to implemented --role lead_eng --rationale "CR-001 applied to system.cooling_loop" >/dev/null
"${SOT[@]}" cr transition cr.001 --to verified --role safety_reviewer --rationale "Pressure margin verified" >/dev/null
"${SOT[@]}" cr transition cr.001 --to closed --role lead_eng --rationale "CR-001 closed" >/dev/null

# 6. Issue RevB of controlled document -> flags specified values & requirement source as suspect!
"${SOT[@]}" propose --type entity.revised --subject doc.client_bod \
  --role lead_eng --rationale "Issue RevB of client Basis of Design" --evidence document:BOD-100@RevB \
  --data '{"revision":"RevB","supersedes_revision":"RevA"}' >/dev/null

# Confirm max_pressure_bar against RevB (leaving design_pressure_bar & requirement.loop_pressure in suspect queue for demo)
"${SOT[@]}" confirm-suspect system.cooling_loop --field max_pressure_bar \
  --source doc.client_bod --revision RevB --role safety_reviewer \
  --rationale "HSE confirmed max_pressure_bar unchanged in BOD-100 RevB" >/dev/null

# 7. v1.7.1 Calc-bound requirement & calculated -> specified handoff (supply header sizing)
mkdir -p "$STORE/calcs"
cat > "$STORE/calcs/header_sizing.py" <<'PY'
#!/usr/bin/env python3
"""Deterministic minimum header internal-diameter sizing calc (stdlib-only)."""
import json, math, sys

def compute(bundle):
    loop = bundle["entities"]["system.cooling_loop"]["data"]
    flow_m3_h = float(loop["flow_m3_h"])
    # Demo scale: at 120 m3/h (~528.3 gpm) -> min_header_id_in = 1.750 in
    flow_gpm = flow_m3_h * 4.40287
    min_id_in = round(math.sqrt(flow_gpm / (2.448 * 70.5)), 3)
    return {
        "engine": {"name": "header-sizing", "version": "1.0.0"},
        "summary": {
            "flow_m3_h": flow_m3_h,
            "min_header_id_in": min_id_in,
        },
    }

if __name__ == "__main__":
    json.dump(compute(json.load(sys.stdin)), sys.stdout, indent=2)
    print()
PY
chmod +x "$STORE/calcs/header_sizing.py"

"${SOT[@]}" propose --type entity.created --subject doc.po_header_001 --kind document \
  --role lead_eng --rationale "Register supply header purchase order RevA" \
  --title "Purchase Order PO-HEADER-001" --evidence document:PO-HEADER-001@RevA \
  --data '{"doc_number":"PO-HEADER-001","revision":"RevA","doc_type":"vendor_data","issued_by":"Procurement"}' >/dev/null

"${SOT[@]}" propose --type entity.created --subject assembly.supply_header --kind assembly \
  --role design_eng --rationale "Create supply header assembly at initial calculated minimum ID" \
  --title "Cooling Loop Supply Header" --evidence document:BOD-100@RevA \
  --payload '{"kind":"assembly","title":"Cooling Loop Supply Header","data":{"actual_id_in":1.75,"schedule":"40"},"refs":["system.cooling_loop"]}' >/dev/null

"${SOT[@]}" propose --type requirement.defined --subject requirement.header_min_id \
  --role lead_eng --rationale "Bind ordered header ID to live minimum-ID sizing calc" \
  --title "Supply Header Minimum Internal Diameter" --evidence document:BOD-100@RevA \
  --data '{"layer":"regulatory","statement":"Ordered supply header actual_id_in shall be >= calculated min_header_id_in","req_status":"approved","source":{"document":"doc.client_bod","revision":"RevB","clause":"3.4"},"target":["assembly.supply_header"],"allocations":[{"subject":"assembly.supply_header","field":"actual_id_in","confirmed_req_version":1}],"constraints":[{"field":"actual_id_in","op":"gte_ref","value":{"binding":"calc.header_sizing.design_v1","output":"min_header_id_in"},"message":"ordered header ID must meet or exceed calculated minimum ID"}],"verification":{"method":"analysis","status":"passed","verified_req_version":1,"evidence":["calc.header_sizing.design_v1"]}}' >/dev/null

"${SOT[@]}" propose --type input_set.defined --subject design-v1 \
  --role lead_eng --rationale "Define design-v1 input set for header sizing calc" \
  --title "Design v1" --evidence document:BOD-100@RevB \
  --payload '{"kind":"baseline","members":"*","overrides":{}}' >/dev/null

"${SOT[@]}" bind-calc --id calc.header_sizing.design_v1 --input-set design-v1 \
  --tool header-sizing --tool-version 1.0.0 --input id:system.cooling_loop \
  --purpose "Minimum supply header ID for velocity limit" \
  --role lead_eng --rationale "Bind header sizing calc to design-v1" >/dev/null

"${SOT[@]}" recompute --input-set design-v1 --role lead_eng --rationale "Run initial header sizing calc" >/dev/null

# Promote calculated minimum (1.75 in) to ordered nominal 2-inch Sch 40 header (2.067 in ID) with --supersedes-calc
"${SOT[@]}" propose --type entity.revised --subject assembly.supply_header \
  --role design_eng --rationale "Order placed: 2-inch Sch 40 header (2.067 in ID) per PO-HEADER-001 RevA" \
  --evidence document:PO-HEADER-001@RevA \
  --data '{"actual_id_in":2.067}' \
  --field-provenance '{"actual_id_in":{"kind":"sourced","origin":"specified","specifier":"procurement.buyer","sources":[{"document":"doc.po_header_001","revision":"RevA","clause":"Line 1"}]}}' \
  --supersedes-calc calc.header_sizing.design_v1:min_header_id_in >/dev/null


# 8. v1.8 Composable discipline baseline & scoped operating-case waiver
"${SOT[@]}" baseline create baseline.piping_v1 \
  --role lead_eng --rationale "Freeze piping discipline baseline (composes alongside baseline.feed_v1)" \
  --title "Piping Baseline v1" --change-control enforce --kinds assembly --discipline piping >/dev/null

# Define a two-case operating requirement (normal passes 2.067 >= 1.75; max requires 2.25) + linked flow-limit condition
"${SOT[@]}" propose --type requirement.defined --subject requirement.header_operating_cases \
  --role lead_eng --rationale "Define normal and max-flow operating cases for supply header" \
  --title "Supply Header Operating Cases" --evidence document:BOD-100@RevB \
  --payload '{"kind":"requirement","title":"Supply Header Operating Cases","data":{"statement":"Supply header ID must meet normal-flow (1.75 in) and max-flow (2.25 in) minimums","req_status":"approved","source":{"document":"doc.client_bod","revision":"RevB","clause":"3.5"},"target":["assembly.supply_header"],"allocations":[{"subject":"assembly.supply_header","field":"actual_id_in","confirmed_req_version":1}],"constraints":[{"field":"actual_id_in","op":">=","value":1.75,"case":"normal"},{"field":"actual_id_in","op":">=","value":2.25,"case":"max"}]}}' >/dev/null

"${SOT[@]}" propose --type requirement.defined --subject requirement.header_flow_cap \
  --role safety_reviewer --rationale "Operating condition for max-flow header waiver" \
  --title "Max Flow Limiter Condition" --evidence document:BOD-100@RevB \
  --payload '{"kind":"requirement","title":"Max Flow Limiter Condition","data":{"statement":"Limit cooling loop flow <= 120 m3/h while max-flow header waiver is active","req_status":"approved","target":["system.cooling_loop"],"constraints":[{"field":"flow_m3_h","op":"<=","value":120}]}}' >/dev/null

# Grant scoped waiver for max-flow case only (normal case remains enforced)
"${SOT[@]}" waiver grant waiver.header_max_flow \
  --requirement requirement.header_operating_cases \
  --subject assembly.supply_header --field actual_id_in --cases max \
  --basis '{"requirement_version":1,"required":2.25,"actual":2.067,"sources":[{"document":"doc.po_header_001","revision":"RevA"}]}' \
  --conditions requirement.header_flow_cap \
  --residual-risk "Reduced peak cooling margin if flow limiter is bypassed" \
  --expires-at 2027-06-30 \
  --requested-by design_eng.agent \
  --role safety_reviewer --actor safety_reviewer.agent \
  --rationale "Accept 2-inch Sch 40 header for max-flow case conditional on flow <= 120 m3/h until next turnaround" >/dev/null

"${SOT[@]}" view waivers >/dev/null
"${SOT[@]}" validate --strict --json
echo "Governance demo built at: $STORE"
