# Round 2 Controlled Evaluation Harness: Evolving State, Ruled-Out Options, Concurrency & Handover

**Result:** All four runs scored 60/60. The round is inconclusive, and the original docs-arm cost logs are invalid. See the archived analysis in the separate development repository. The logging changes below apply to new sandboxes.

Implements the Round 2 design (kept in the separate development repository) against `agent-SoT` main (`c396d15+`, including P4-1..P4-5 and CLI read ergonomics fixes).

- **30 known-answer questions** (`questions.json`, answer-free, tag/alias-based with zero entity IDs or document names) across 5 categories (6 each):
  - `revisions_superseded` (`Q01`–`Q06`): multi-revision history, late-arriving superseded docs, unapproved candidates, reverted values, unapproved items.
  - `ruled_out` (`Q07`–`Q12`): rejected options with aliases, reasons, reopen conditions, reopened option, undecided vs. never-considered. (Stored as `decision` records with `outcome` until a dedicated `ruled_out` record type lands in `v2-beta`.)
  - `change_impact` (`Q13`–`Q18`): multi-hop cascades, stale safety systems, retired equipment, isolated zero-impact change.
  - `concurrent_updates` (`Q19`–`Q24`): live update wave (`wave_tasks.json`) testing disjoint edits, same-field conflict preservation, stale-basis write rejection, `tx_id` deduplication, and unauthorized observer write blocking.
  - `phase_handover` (`Q25`–`Q30`): blocked FEED-to-Detailed-Design gate, verified vs. waived vs. unverified requirements, carryover issues, post-baseline CR, and undermined FEED assumption.
- **Deterministic information parity:** `build_fixture.py` generates both `fixtures/store` and `fixtures/docs` from the same canonical facts.
- **Hidden answer key:** `/home/box/eval-keys/round2-answer-key.json` (`chmod 600`, never committed). SHA-256 commitment in [`key-sha256.txt`](key-sha256.txt).
- **Blinding:** In the completed round, the grader still identified the arms from citations. `blind_package.py` now removes citations from the correctness packet, writes them to a separate `*-citations.json` packet for a different reviewer, and normalizes additional arm-identifying terms.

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
# 4. Launch separate isolated graders for correctness and citations using prompt_grader.md;
#    merge their output into eval/store-vs-docs/round2/grades.json
# 5. Unblind & score:
python3 eval/store-vs-docs/round2/score_results.py --grades eval/store-vs-docs/round2/grades.json --strict
```

## Required Reading Protocol

Participants must read all files, including `questions.json` and `wave_tasks.json`, with `python3 run_cmd.py --read <files-or-directories>` or another command executed through `python3 run_cmd.py -- ...`. They submit answers on standard input to `python3 run_cmd.py --save-answers`. Built-in file tools must not be used directly.

New sandboxes check filesystem access times before and after each logged command and detect intervening access to data files. The scorer flags that access and missing logged reads as protocol violations. Accuracy remains reported, but invalid costs are marked and the estimated token cost per correct answer is omitted. The coordinator can add findings from platform transcripts with `--external-audit audit-review.json`, using this format:

```json
{"runs": {"arm-b-run1": [{"path": "docs/example.txt", "bytes": 1234}]}}
```

This check does not prevent an agent from altering files inside its own sandbox. The round 3 design (kept in the separate development repository) requires logging outside the participant's reach.

To reproduce scoring of the original round 2 runs (requires the original sandboxes and unblinding map):

```bash
python3 eval/store-vs-docs/round2/score_results.py --grades eval/store-vs-docs/round2/grades.json --external-audit eval/store-vs-docs/round2/legacy-audit-review.json
```
