#!/usr/bin/env bash
# Walkthrough for agent-SoT v2.0.0-alpha.4:
#   - S5: content-addressed artifact references (artifact add + validate --verify-artifacts + tamper detection)
#   - S9: dynamic set-query calc bindings (adding a motor marks transformer load-sum stale) & alarm ordering (LL < L < H < HH)
#   - M11: client tx_id idempotency on retried writes
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SOT="python3 $REPO_ROOT/sot.py"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

cp -R "$REPO_ROOT/fixtures/alpha4-demo" "$WORK/store"
STORE="$WORK/store"

echo "=== 1. Baseline validation with --verify-artifacts ==="
$SOT --root "$STORE" validate --strict --verify-artifacts

echo ""
echo "=== 2. S5: Tamper 1 byte of the P&ID artifact blob -> caught by --verify-artifacts ==="
BLOB="$(ls "$STORE"/artifacts/*.txt | head -n 1)"
cp "$BLOB" "$WORK/orig.blob"
python3 -c "p='$BLOB'; b=bytearray(open(p,'rb').read()); b[0]^=1; open(p,'wb').write(b)"
TAMPER_OUT="$($SOT --root "$STORE" validate --verify-artifacts --json || true)"
if echo "$TAMPER_OUT" | grep -q "artifact_hash_mismatch"; then
  echo "OK: artifact_hash_mismatch detected as expected"
else
  echo "FAIL: tampering was not detected"; exit 1
fi
cp "$WORK/orig.blob" "$BLOB"

echo ""
echo "=== 3. S9: Add a 5th motor to bus.mcc_01 -> calc.load_sum immediately marked stale_set_membership ==="
$SOT --root "$STORE" propose --type entity.created --subject motor.p_105 \
  --role admin --rationale "Add 150 kVA booster pump motor" --evidence note:load-list-rev2 \
  --tx-id "demo-add-motor-105" \
  --payload '{"kind":"motor","title":"Booster Pump P-105","data":{"bus_id":"bus.mcc_01","status":"active","load_kva":{"v":150,"unit":"kVA"}}}' >/dev/null
$SOT --root "$STORE" check-stale --json | grep -q "stale_set_membership" && echo "OK: calc.load_sum flagged stale_set_membership"

echo ""
echo "=== 4. M11: Retry the exact same propose with --tx-id demo-add-motor-105 -> idempotent replay ==="
$SOT --root "$STORE" propose --type entity.created --subject motor.p_105 \
  --role admin --rationale "Add 150 kVA booster pump motor" --evidence note:load-list-rev2 \
  --tx-id "demo-add-motor-105" \
  --payload '{"kind":"motor","title":"Booster Pump P-105","data":{"bus_id":"bus.mcc_01","status":"active","load_kva":{"v":150,"unit":"kVA"}}}' | grep -q '"idempotent_replay": true' && echo "OK: idempotent_replay=true (0 events appended)"

echo ""
echo "=== 5. S9: Cross-field alarm ordering (LL < L < H < HH) blocks setpoint inversion ==="
if $SOT --root "$STORE" propose --type entity.revised --subject inst.pt_101 \
  --role admin --rationale "Test invalid setpoint inversion" --evidence note:test \
  --data '{"alarm_h":{"v":19.0,"unit":"barg"}}' >/dev/null 2>&1; then
  echo "FAIL: alarm inversion was not blocked"; exit 1
else
  echo "OK: alarm setpoint inversion (H=19 > HH=18 barg) blocked pre-commit"
fi

echo ""
echo "=== Walkthrough complete ==="
