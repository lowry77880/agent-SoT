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
  --change-request cr.001 --evidence change_request:cr.001 --data '{"design_pressure_bar":18.0}' >/dev/null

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

"${SOT[@]}" validate --strict --json
echo "Governance demo built at: $STORE"
