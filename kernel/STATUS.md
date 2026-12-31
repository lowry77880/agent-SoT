# Kernel status: paused (experimental, not wired into main)

Updated 2026-12-30.

The clean-room kernel on this branch is **not** the governance gate used by `main`. `main` still runs the original commit gate (see `docs/security/KNOWN-ISSUES.md`).

## Results so far

Each round used a fresh tester with no prior context, working from a public clone.

| Round | Target | Confirmed findings | Critical | High |
|---|---|---|---|---|
| 6 | first kernel (96196af), per-event rule table | 20 | 3 | 8 |
| 7 | hardened kernel (86999e2), strict boundary validator | 14 | 1 | 7 |
| 8 | invariant-gated kernel (eccf6ad), checks run on the after-state | 12 | 1 | 5 |

All 67 repros from rounds 1 to 7 are denied by eccf6ad. The Round 8 repros are not fixed yet.

## Why it is paused

The stopping rule set before Round 8 said: if a fresh tester finds anything critical or high, pause kernel work and publish where it stands. Round 8 found 1 critical and 5 high, so the kernel is paused.

## What we learned

- Fuzzing against an independent oracle found real bugs, but it only finds the input shapes its generator produces. Most findings were shapes the generator never produced.
- Writing rules per event type leaves side channels. Moving the checks onto the after-state removed whole classes of them. It also exposed new ones: diffs that Python equality hides (`1 == True == 1.0`), state collections the diff never looked at (approvals, waivers, input sets), and approval bookkeeping (a rejected approval still clears review history).
- The oracle and the gate came from the same short spec, so a gap in the spec gets past both (Round 8, F7).

## If resumed

1. Make the diff type-exact (compare canonical JSON, not Python values).
2. Treat every store collection as governed state, covered by the invariants.
3. Approvals count only when the decision is approved, the version is current, and the hash matches.
4. Grow the spec from the findings, then rerun a fresh tester.
