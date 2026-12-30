#!/usr/bin/env bash
# End-to-end walkthrough of agent-SoT v2.0.0-alpha.2:
#   - Pivot 2: Coexisting lifecycle stages + governed governing-stage switch + stage divergence
#   - Pivot 3: Bi-temporal facts (effective_at, --as-of, --effective-at, backdated late fact)
#   - S2: Instrument calibration validity windows + retroactive drift discovery
#   - Preflight: may-write (allowed / needs_change_request / denied)
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
STORE="${1:-$REPO/fixtures/lifecycle-demo}"
export SOT_ROOT="$STORE"

rm -rf "$STORE"
python3 "$REPO/sot.py" init "$STORE" --name lifecycle-demo --domain process >/dev/null

# 1. Create a pipe assembly with a staged wall_thickness (design 10.0 mm +-0.2 mm)
python3 "$REPO/sot.py" propose --type entity.created --subject assembly.transfer_pipe \
  --kind assembly --title "CO2 Transfer Pipe" \
  --data '{"wall_thickness":{"governing":"design","stages":{"design":{"v":10.0,"unit":"mm","tol":{"abs":0.2},"provenance":{"kind":"derived","sources":[{"document":"CALC-WALL-01"}]}}}}}' \
  --effective-at 2026-01-10 --evidence document:CALC-WALL-01 --role admin --rationale "Initial FEED wall thickness design" >/dev/null

# 2. Record purchased (9.8 mm, within tol) and as_built (9.6 mm, diverges beyond +-0.2 mm tol)
python3 "$REPO/sot.py" stage-write assembly.transfer_pipe wall_thickness \
  --stage purchased --value '{"v":9.8,"unit":"mm"}' \
  --provenance '{"kind":"sourced","sources":[{"document":"MTR-881"}]}' \
  --effective-at 2026-02-15 --role contributor --rationale "Vendor mill test report" >/dev/null

python3 "$REPO/sot.py" stage-write assembly.transfer_pipe wall_thickness \
  --stage as_built --value '{"v":9.6,"unit":"mm"}' \
  --provenance '{"kind":"sourced","sources":[{"document":"UT-FIELD-14"}]}' \
  --effective-at 2026-04-05 --role contributor --rationale "Field UT inspection" >/dev/null

# 3. Governed switch of governing stage to purchased
python3 "$REPO/sot.py" set-governing assembly.transfer_pipe wall_thickness \
  --stage purchased --effective-at 2026-02-20 \
  --role admin --rationale "Promote purchased MTR as governing stage" >/dev/null

# 4. Bi-temporal example: March reading then late-arriving backdated February reading
python3 "$REPO/sot.py" propose --type entity.created --subject system.wellhead \
  --kind system --title "Injection Wellhead" \
  --data '{"pressure_barg":150}' --effective-at 2026-01-01 --evidence statement:wellhead-log-jan \
  --role admin --rationale "Initial wellhead pressure" >/dev/null

python3 "$REPO/sot.py" propose --type entity.revised --subject system.wellhead \
  --data '{"pressure_barg":180}' --effective-at 2026-03-01 --evidence statement:wellhead-log-mar \
  --role admin --rationale "March pressure reading" >/dev/null

python3 "$REPO/sot.py" propose --type entity.revised --subject system.wellhead \
  --data '{"pressure_barg":165}' --effective-at 2026-02-01 --evidence statement:wellhead-log-feb \
  --role admin --rationale "Late-arriving February field log (backdated without rewriting history)" >/dev/null

# 5. S2 Calibration window & retroactive drift discovery (TC-04)
python3 "$REPO/sot.py" propose --type entity.created --subject inst.gcms_01 \
  --kind instrument --title "Lab GC-MS 01" \
  --data '{"calibration":{"certificate":"cal.gcms_2026","valid_from":"2026-01-01","valid_to":"2026-06-01","last_good_check":"2026-02-15","policy":"reject"}}' \
  --evidence document:cal.gcms_2026 --role admin --rationale "Register calibrated GC-MS instrument" >/dev/null

python3 "$REPO/sot.py" propose --type entity.created --subject material.smp_a \
  --kind material --title "Gas Sample A (Day 20)" \
  --data '{"h2o_ppm":12.1}' --instrument inst.gcms_01 --effective-at 2026-01-21 --evidence document:lab-run-01 \
  --role admin --rationale "Sample A measured before interim check" >/dev/null

python3 "$REPO/sot.py" propose --type entity.created --subject material.smp_b \
  --kind material --title "Gas Sample B (Day 60)" \
  --data '{"h2o_ppm":14.5}' --instrument inst.gcms_01 --effective-at 2026-03-02 --evidence document:lab-run-02 \
  --role admin --rationale "Sample B measured in drift window" >/dev/null

python3 "$REPO/sot.py" record-drift inst.gcms_01 \
  --since 2026-02-15 --detected-at 2026-03-27 --drift "+1.2%" \
  --role admin --rationale "Day 85 check failed with +1.2% drift" >/dev/null

# 6. Demonstrate queries & preflight
echo "=== 1. Stage-aware read ==="
python3 "$REPO/sot.py" read assembly.transfer_pipe --role admin --purpose walkthrough | head -n 35
echo "=== 2. Bi-temporal valid-time slice (2026-02-15 -> 165 barg) ==="
python3 "$REPO/sot.py" read system.wellhead --effective-at 2026-02-15 --role admin --purpose walkthrough | grep -E "pressure_barg|effective_at"
echo "=== 3. Suspect queue (SMP-B flagged calibration_drift, SMP-A clean) ==="
python3 "$REPO/sot.py" view suspect --format json --no-write
echo "=== 4. Preflight may-write (observer -> denied) ==="
python3 "$REPO/sot.py" may-write assembly.transfer_pipe.wall_thickness --role observer
echo "=== 5. Validate (surfaces stage_divergence on as_built) ==="
python3 "$REPO/sot.py" validate --json
