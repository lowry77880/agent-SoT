# Round 2 Controlled Evaluation Harness: Evolving State, Ruled-Out Options, Concurrency & Handover

Implements the [Round 2 design](../round2-design.md) against `agent-SoT` main (`c396d15+`, including P4-1..P4-5 and CLI read ergonomics fixes).

- **30 known-answer questions** (`questions.json`, answer-free, tag/alias-based with zero entity IDs or document names) across 5 categories (6 each):
  - `revisions_superseded` (`Q01`–`Q06`): multi-revision history, late-arriving superseded docs, unapproved candidates, reverted values, unapproved items.
  - `ruled_out` (`Q07`–`Q12`): rejected options with aliases, reasons, reopen conditions, reopened option, undecided vs. never-considered. (Stored as `decision` records with `outcome` until a dedicated `ruled_out` record type lands in `v2-beta`.)
  - `change_impact` (`Q13`–`Q18`): multi-hop cascades, stale safety systems, retired equipment, isolated zero-impact change.
  - `concurrent_updates` (`Q19`–`Q24`): live update wave (`wave_tasks.json`) testing disjoint edits, same-field conflict preservation, stale-basis write rejection, `tx_id` deduplication, and unauthorized observer write blocking.
  - `phase_handover` (`Q25`–`Q30`): blocked FEED-to-Detailed-Design gate, verified vs. waived vs. unverified requirements, carryover issues, post-baseline CR, and undermined FEED assumption.
- **Deterministic information parity:** `build_fixture.py` generates both `fixtures/store` and `fixtures/docs` from the same canonical facts.
- **Hidden answer key:** `/home/box/eval-keys/round2-answer-key.json` (`chmod 600`, never committed). SHA-256 commitment in [`key-sha256.txt`](key-sha256.txt).
- **Stronger blinding:** `blind_package.py` separates citations and normalizes store entity IDs and arm-identifying phrases before grading.

## Running Round 2
```bash
# 1. Create 4 fresh isolated sandboxes (2 per arm)
python3 eval/store-vs-docs/round2/setup_sandbox.py --arm store --run-id arm-a-run1
python3 eval/store-vs-docs/round2/setup_sandbox.py --arm store --run-id arm-a-run2
python3 eval/store-vs-docs/round2/setup_sandbox.py --arm docs  --run-id arm-b-run1
python3 eval/store-vs-docs/round2/setup_sandbox.py --arm docs  --run-id arm-b-run2

# 2. Launch 4 isolated agents using prompt_arm_a.md / prompt_arm_b.md
# 3. Blind submissions:
python3 eval/store-vs-docs/round2/blind_package.py --runs <A1> <A2> <B1> <B2> --out-packet /tmp/r2-blind-packet.json
# 4. Launch 1 isolated blind grader agent using prompt_grader.md -> eval/store-vs-docs/round2/grades.json
# 5. Unblind & score:
python3 eval/store-vs-docs/round2/score_results.py --grades eval/store-vs-docs/round2/grades.json
```
