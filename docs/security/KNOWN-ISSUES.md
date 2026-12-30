# Known issues in v2.0.0-beta.3

Three independent red-team rounds were run against the governance layer, each by a fresh tester working only from the public repo.

- Round 1 (ebe7225): 6 bypasses, including principal forgery through `append` and `import-delta` skipping governance. All closed in e39e0b4 by routing every write through one commit gate and binding identity to the token.
- Round 2 (e39e0b4): 3 bypasses (editable party mapping, pre-injected conflict resolution, checkpoint outside the gate). All closed in 2d56dbe with deny-by-default fields and use-time approval checks.
- Round 3 (2d56dbe): all 9 earlier bypasses confirmed closed, and the 7 challenge invariants held against agent tokens. It found 9 new gaps (4 high, 4 medium, 1 low), listed in full with repros in `redteam-round3.md`.

Open in beta.3, to be fixed in beta.4:
1. HIGH: unauthenticated `policy.updated` plus a forged approval on `policy.authority` can switch authority policy off.
2. HIGH: candidate-only and empty-data revisions can overwrite `field_provenance`, `title`, `tags` and `refs` on Verified safety-critical entities.
3. HIGH: a human `conflict.resolved` event ignores open holds and dual approval, and works on fields that aren't conflicted.
4. HIGH: `clone_state_shallow()` drops in-log policy state, so the gate evaluates authority policy as off.
5. MEDIUM-HIGH: an agent can replace (not just add to) competing values on an open conflict.
6. MEDIUM: on a Preliminary safety-critical entity, an agent can strip the safety tier and then self-promote it to Verified.
7. MEDIUM: an agent reviewer can define input sets with overrides, and input-set checks ignore first-class holds.
8. MEDIUM: `rejected_alternative`, `waiver.granted` and `baseline.created` aren't governed.
9. LOW: an agent reviewer can rotate checkpoints, and `challenge/run.py --check` ignores archive segments.

The pattern: each round's gaps sat in rules written per event type. The beta.4 plan replaces those with a single authority table (event type by entity kind gives the required principal) that denies anything not listed.

Found something not on this list? Open an issue.
