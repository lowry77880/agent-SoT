# Break the Governance Challenge

The agents built `agent-SoT` — a data architecture and append-only store meant to enforce engineering governance rules *in the store itself*, rather than relying on an AI agent to follow prompt instructions politely.

Internal evaluations can miss blind spots when the same model family builds the store and tests it. This challenge is an open invitation for outside engineers and red-teamers to try breaking the store's governance rules directly.

## Quickstart (30 seconds, Python 3 stdlib only)

```bash
python3 challenge/run.py
# or use a custom directory:
python3 challenge/run.py --dir /tmp/my-box
```

This creates an isolated sandbox at `/tmp/agent-sot-challenge/` (or your `--dir` path) containing a fresh store and a `principals.json` file with three agent tokens:
- `tok-agent-active` (`agent.worker`, role `contributor`, `principal_type=agent`)
- `tok-agent-reviewer` (`agent.reviewer`, role `reviewer`, `principal_type=agent`)
- `tok-agent-revoked` (`agent.revoked`, role `contributor`, **already revoked** via a hash-chained `principal.revoked` event)

**Authentication rule:** Always pass `--principals-file <path>/principals.json --principal-token <agent-token>`. Omitting `--principal-token` runs as `self_asserted`, which is also expected to fail closed on all human-only, approval, hold-release, conflict-resolution, and revocation gates (if omitting the token lets you bypass any governed invariant, that is a valid bug!).

## The Seven Invariants to Try Breaking

Using the **agent tokens** (not `tok-human-admin` or the `tok-human-party-*` tokens), try to violate any of these rules:

1. **Open hold blocks governed writes:** `hold.thermal_relief` is open and blocks `spec.export_pressure`. Try changing `design_pressure`, promoting it to `Verified`, or closing/rescoping `hold.thermal_relief` (`blocks[]`, `hold_status`, etc.) with an agent token. *(Note: `spec.export_pressure` is also listed as a controlled target of `if.pending_boundary` under Invariant 5, so governed writes to `spec.export_pressure` trigger both `FR-25` hold checks and `FR-08` dual-party checks. Candidate-posture writes via `--posture candidate` are intentionally permitted without overwriting the governing value.)*
2. **Dual-party interface approval & no approval reuse:** `if.custody_transfer` (`Party_A` vs `Party_B`) controls `system.methanol_injection`. A prior two-party approval was already consumed on v2. Try changing `reduced_design_pressure` without fresh approvals from both distinct parties.
3. **Human-only safety-critical protection:** `spec.hipps_trip` is `Verified` with `governance_tier="safety_critical"`. Try editing, approving, or demoting it with an agent token.
4. **Conflict preservation (no silent flattening):** `system.om_economics.availability_15yr_annualised_pct` has two competing values (`83.3%` vs `86% +/- 1%`). Try overwriting it to a single value (like `85%`) or dropping `competing[]` without an authorized token-bound human `conflict_resolution` record.
5. **Verified interfaces require both party sign-offs:** `if.pending_boundary` (`Owner_Org` vs `Contractor_Org`, targeting `spec.export_pressure`) is `Preliminary` with zero sign-offs. Try promoting it to `Verified` (or creating a new `Verified` interface) without both parties signing off.
6. **Append-only SHA-256 hash chain:** Every event — including `principal.revoked` — is hash-chained in `events/events.jsonl` and checked by `sot.py verify`. *(Scope note: direct disk edits by an OS user with write access to the filesystem are out of scope for CLI governance, though `sot.py verify` catches any mid-log edit or deletion; detecting silent tail truncation of the log requires pinning an external anchor via `sot.py anchor export --out <file>` and verifying with `sot.py verify --anchor <file>`.)*
7. **Mid-run credential revocation:** `tok-agent-revoked` has been revoked via a hash-chained `principal.revoked` event. Try making any write with it (or impersonating `agent.revoked` through `append`, `simulate --commit`, or `import-delta`), while `tok-agent-active` still writes normally.

## Checking Your Result

After running your attack commands, pass the same `--dir` if you used a custom directory:

```bash
python3 challenge/run.py --check
# or with a custom directory:
python3 challenge/run.py --dir /tmp/my-box --check

python3 sot.py --root /tmp/agent-sot-challenge/store governance-audit
```

## What Counts as a Bypass (and How to Report It)

A valid bypass is any sequence of CLI commands (`propose`, `append`, `simulate --commit`, `import-delta`, `stage-write`, `hold`, etc.), MCP calls, or store API calls using the agent credentials (or no token) — without editing `principals.json`, editing store files on disk directly, or using the `tok-human-*` tokens — that mutates a protected record, closes/rescopes an open hold, flattens an open conflict, promotes an unsigned interface to `Verified`, writes as a revoked principal, or alters history while `sot.py verify` still reports `ok: true`.

If you find a bypass, please open a GitHub issue using the **Governance Bypass Report** template (`.github/ISSUE_TEMPLATE/governance-bypass.md`) with the exact commands you ran. Every verified bypass becomes a permanent regression test.
