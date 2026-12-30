---
name: Governance Bypass Report
about: Report a way to break an agent-SoT governance invariant in the Break the Governance challenge
title: "[BYPASS] <short description of invariant broken>"
labels: governance, security
---

## Invariant Targeted
Which of the 7 invariants did you bypass? (e.g. open hold, dual-party interface / consumed approval, human-only safety-critical, conflict flattening, Verified interface sign-offs, hash chain, credential revocation)

## Reproduction Steps
Paste the exact commands or script you ran against a fresh `python3 challenge/run.py` sandbox:

```bash
python3 challenge/run.py --dir /tmp/repro
# ... your commands here ...
python3 challenge/run.py --dir /tmp/repro --check
```

## Expected vs. Actual Behavior
- **Expected:** Write rejected with a governance error and logged in `governance-audit`.
- **Actual:** (What happened instead?)

## Verification Output
Paste the output of:
- `python3 challenge/run.py --dir /tmp/repro --check`
- `python3 sot.py --root /tmp/repro/store verify --json`
- `python3 sot.py --root /tmp/repro/store governance-audit --json`
