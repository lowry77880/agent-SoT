# Controlled Evaluation: Governed Store vs. Raw Source Documents (White Rose CCS)

**Question:** Does a fresh AI agent answer real engineering questions better from an `agent-SoT` governed store than from the raw source PDFs?

**Round 1 result:** Tie. All four runs scored 48/50 (96.0%). The store arm used more commands (57.0 vs. 34.5 on average). See [results](results.md), [analysis](analysis.md), and the [round 2 design](round2-design.md).

**Round 2 result:** Inconclusive tie. All four runs scored 60/60 on a small fixture, and the docs arm's logged costs are invalid because its agents read files outside the logged wrapper. See the [round 2 analysis](analysis-round2.md) and [round 3 design](round3-design.md) (design only).

This evaluation implements the outside-reviewer protocol:
- **25 known-answer engineering questions** (`questions.json`, no answers committed) spanning 6 categories:
  - Simple lookups (`Q01`–`Q05`, 5)
  - Cross-document conflicts (`Q06`–`Q10`, 5)
  - Provenance / "what changed and why" (`Q11`–`Q14`, 4)
  - Open issues & assumptions (`Q15`–`Q18`, 4)
  - Change-impact analysis (`Q19`–`Q22`, 4)
  - Trick questions whose honest answer is "not stated / unresolved" (`Q23`–`Q25`, 3)
- **Hidden answer key:** Stored outside the repository and outside all run sandboxes (`/home/box/eval-keys/white-rose-v1-answer-key.json`, `chmod 600`).
  - **Key SHA-256 commitment:** see [`key-sha256.txt`](key-sha256.txt) (`ccf156bced5688ebbca1db858f2dfd3b96bbadf83ef3fce44d83566c3ec24d3a`).
  - Every answer in the key was independently verified against the 17 public UK Government White Rose FEED K-documents (OGL v3.0, 1,418 pages total, all with verified text layers: K01, K02, K03, K05, K12, K22, K23, K24, K27, K29, K30, K31, K33, K34, K37, K39, K41) and cross-checked against the Cycle 3 store (`testbed/white-rose-ccs` @ `1c67e0a`).
- **Fresh isolated sandboxes:** `setup_sandbox.py` creates a clean temp directory per run:
  - **Arm A (`--arm store`):** only the Cycle 3 store + `sot.py`/`sot_pkg/` + `questions.json` + `run_cmd.py`.
  - **Arm B (`--arm docs`):** only the 17 raw K-document PDFs + `pdftotext`/`pdfinfo` + `questions.json` + `run_cmd.py`.
- **Command & escape auditing:** `run_cmd.py` logs every command, wall time, stdout/stderr bytes, and flags any path reference outside the sandbox to `audit.jsonl`.
- **Blind grading:** `blind_package.py` strips arm labels and shuffles submissions into opaque IDs; a separate grader scores against the key with arm labels removed (in practice, citation style revealed the arm; see [analysis](analysis.md)); `score_results.py` unblinds and combines grades with audit logs.

## Reuse by Blind Clean-Room Redesign
`eval/store-vs-docs/questions.json` is intentionally answer-free and store-agnostic so it can be reused directly by the blind clean-room redesign exercise. The published round 1 answers and grades reveal much of the expected content, so a blind reuse must keep those participants away from the published results or use a new question set.

## Reproduction Workflow
```bash
# 1. Create fresh isolated sandboxes (2 runs per arm)
python3 eval/store-vs-docs/setup_sandbox.py --arm store --run-id arm-a-run1
python3 eval/store-vs-docs/setup_sandbox.py --arm store --run-id arm-a-run2
python3 eval/store-vs-docs/setup_sandbox.py --arm docs  --run-id arm-b-run1
python3 eval/store-vs-docs/setup_sandbox.py --arm docs  --run-id arm-b-run2

# 2. Run 4 fresh isolated agents using prompt_arm_a.md and prompt_arm_b.md
#    (each writes <SANDBOX_DIR>/answers.json and <SANDBOX_DIR>/audit.jsonl)

# 3. Blind the submissions
python3 eval/store-vs-docs/blind_package.py \
  --runs <SB_A1> <SB_A2> <SB_B1> <SB_B2> \
  --out-packet eval/store-vs-docs/blind-packet.json

# 4. Run 1 fresh blind grader agent using prompt_grader.md -> grades.json

# 5. Unblind and compute final comparison table
python3 eval/store-vs-docs/score_results.py --grades eval/store-vs-docs/grades.json
```
