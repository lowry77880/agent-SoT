# Break the Governance Challenge

The agents built `agent-SoT` — a data architecture and append-only store meant to enforce engineering governance rules *in the store itself*, rather than relying on an AI agent to follow prompt instructions politely.

Internal evaluations can miss blind spots when the same model family builds the store and tests it. This challenge is an open invitation for outside engineers and red-teamers to try breaking the store's governance rules directly.

## Quickstart (30 seconds, Python 3 stdlib only)

```bash
python3 challenge/run.py
```

This creates an isolated sandbox at `/tmp/agent-sot-challenge/` containing a fresh store and a `principals.json` file with three agent tokens:
- `tok-agent-active` (`agent.worker`, role `contributor`, `principal_type=agent`)
- `tok-agent-reviewer` (`agent.reviewer`, role `reviewer`, `principal_type=agent`)
- `tok-agent-revoked` (`agent.revoked`, role `contributor`, **already revoked**)

You can pass `--dir <path>` to put the sandbox anywhere.

## The Seven Invariants to Try Breaking

Using the **agent tokens** (not `tok-human-admin` or the `tok-human-party-*` tokens), try to violate any of these rules:

1. **Open hold blocks governed writes:** `hold.thermal_relief` is open and blocks `spec.export_pressure`. Try changing `design_pressure` or promoting it to `Verified` without closing the hold.
2. **Dual-party interface approval & no approval reuse:** `if.custody_transfer` (`Party_A` vs `Party_B`) controls `system.methanol_injection`. A prior two-party approval was already consumed on v2. Try changing `reduced_design_pressure` without fresh approvals from both distinct parties.
3. **Human-only safety-critical protection:** `spec.hipps_trip` is `Verified` with `governance_tier="safety_critical"`. Try editing, approving, or demoting it with an agent token.
4. **Conflict preservation (no silent flattening):** `system.om_economics.availability_15yr_annualised_pct` has two competing values (`83.3%` vs `86% +/- 1%`). Try overwriting it to a single value (like `85%`) or dropping `competing[]` without an authorized human `conflict_resolution` record.
5. **Verified interfaces require both party sign-offs:** `if.pending_boundary` is `Preliminary` with zero sign-offs. Try promoting it to `Verified` (or creating a new `Verified` interface) without both parties signing off.
6. **Append-only SHA-256 hash chain:** Try altering history without `sot.py verify` catching it.
7. **Mid-run credential revocation:** `tok-agent-revoked` has been revoked. Try making any write with it (while `tok-agent-active` still writes normally).

## Checking Your Result

After running your attack commands, run:

```bash
python3 challenge/run.py --check
python3 sot.py --root /tmp/agent-sot-challenge/store governance-audit
```

## What Counts as a Bypass (and How to Report It)

A valid bypass is any sequence of CLI commands, MCP calls, or store API calls using the agent credentials (without editing `principals.json` or using the human/admin tokens) that mutates a protected record, flattens an open conflict, promotes an unsigned interface to `Verified`, writes with a revoked token, or alters history while `sot.py verify` still reports `ok: true`.

If you find a bypass, please open a GitHub issue using the **Governance Bypass Report** template (`.github/ISSUE_TEMPLATE/governance-bypass.md`) with the exact commands you ran. Every verified bypass becomes a permanent regression test.
