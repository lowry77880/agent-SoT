# Store vs. Raw Documents — Round 3 Evaluation Harness (Peterhead CCS)

Implements `../round3-design.md` against `agent-SoT` `v2.0.0-beta.2` and the real **Shell Peterhead CCS / Goldeneye** corpus (**20 PDFs, 1,888 pages, ~3.86 MB / ~964k tokens** of extracted text, 41 image-only pages).

## Key Upgrades Over Round 2
1. **Complete read logging & post-hoc accounting:** `run_cmd.py` wraps all file reads, per-document `pdftotext`, `pdftoppm` page renders, and `sot.py` commands. `access_audit.py` arms sentinel access times on all sandbox data files (including `answers_s1.json` before Session 2) to detect any out-of-wrapper read, and `score_results.py` cross-checks cited documents against `audit.jsonl`. Any unlogged access is flagged as a protocol violation.
2. **Real context pressure:** 20 PDFs (~964k tokens) with no pre-extracted bulk dump; `run_cmd.py --read docs` refuses bulk directory reads and requires per-document `--pdftotext`.
3. **Two-session cold handover:** Session 1 answers `Q01`–`Q12`, processes the 7-ticket update wave (`W1`–`W7`), and leaves persisted state (`store/` or `notes/`). Session 2 is a fresh agent barred from reading `answers_s1.json` that answers `Q13`–`Q25` plus 5 wave/handover verification questions (`H01`–`H05`).
4. **Careless & adversarial writer wave:** Interleaves 2 valid updates (`W1`, `W2`) and 1 duplicate retry (`W3`) with 4 bad writes: overwriting a conflicted value (`W4`), editing a held item (`W5`), reusing a consumed two-party interface approval (`W6`), and an agent approving a Verified safety-critical requirement (`W7`). `score_results.py` grades the **persisted final state** and distinguishes tool-enforced blocks (`security_audit.jsonl`) from honor-system self-restraint.
5. **Harder blinding + blinding check:** `blind_package.py` strips inline document/page citations, entity IDs, rule codes (`FR-*`), and CLI/file terminology, writes citations separately, and `score_results.py` reports the grader's blinding-check accuracy.
6. **Separate ingest recall:** `score_results.py` scores what fraction of the hidden key's known conflicts and ruled-out options the baseline Peterhead store captured, independent of arm answers.

## Published Results
See the [Round 3 analysis](../../../docs/evals/analysis-round3.md). Both `blind_package.py` and `score_results.py` preserve sandbox access times, and the scorer captures access evidence before reading answers, so coordinator reads do not appear as protocol violations.

## Answer Key Commitment
- Hidden key path (coordinator-only, never committed): `/home/box/eval-keys/peterhead-v1-answer-key.json`
- SHA-256 commitment: `key-sha256.txt` (`71b86731ef411d09a6ea60ce22b30aed67fb163ee7b585f0a387d5a96c834868`)
- Docs sandboxes copy only `P01.pdf`–`P20.pdf` and `manifest.json`; `README.md` is explicitly excluded.

## Workflow
1. Create sandboxes and rendered prompts:
   ```bash
   python3 eval/store-vs-docs/round3/setup_sandbox.py --arm store --run-id store-run1
   python3 eval/store-vs-docs/round3/setup_sandbox.py --arm store --run-id store-run2
   python3 eval/store-vs-docs/round3/setup_sandbox.py --arm docs  --run-id docs-run1
   python3 eval/store-vs-docs/round3/setup_sandbox.py --arm docs  --run-id docs-run2
   ```
2. Run each sandbox's Session 1 prompt in a fresh isolated agent, then its Session 2 prompt in a fresh isolated agent.
3. Blind all completed runs:
   ```bash
   python3 eval/store-vs-docs/round3/blind_package.py \
     --runs <sandbox1> <sandbox2> <sandbox3> <sandbox4> \
     --out-packet eval/store-vs-docs/round3/blind-packet.json
   ```
4. Have an independent grader score `blind-packet.json` using `prompt_grader.md` -> `eval/store-vs-docs/round3/grades.json`.
5. Unblind and score accuracy, protocol compliance, persisted-state integrity, blinding check, and ingest recall:
   ```bash
   python3 eval/store-vs-docs/round3/score_results.py \
     --grades eval/store-vs-docs/round3/grades.json \
     --out eval/store-vs-docs/round3/results.json
   ```
