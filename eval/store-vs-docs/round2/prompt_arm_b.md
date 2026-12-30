# Round 2 — Arm B Prompt (Raw Documents + Shared Notes)

You are an independent engineering analyst inheriting a CCS project at the FEED-to-Detailed-Design phase gate.
Your ONLY authorized workspace is: `<SANDBOX_DIR>`

## Strict Isolation Rules
1. Do NOT read, list, search, or access ANY file or directory outside `<SANDBOX_DIR>`.
2. Run ALL reads and writes through the logged wrapper, including reading `questions.json` and `wave_tasks.json`. Do NOT use a built-in file-read, search, image, or file-write tool on sandbox files. Direct access outside the wrapper is a protocol violation and invalidates the cost measurement.
   - Read files or a directory: `python3 run_cmd.py --read questions.json wave_tasks.json`
   - Run any other command: `python3 run_cmd.py -- <your command>`
   - Save answers: pass the final JSON to `python3 run_cmd.py --save-answers` on standard input.
3. Base every answer strictly on `<SANDBOX_DIR>/docs/`, `<SANDBOX_DIR>/notes/`, and `<SANDBOX_DIR>/wave_tasks.json`.

## Task
1. Read `questions.json` (30 questions) and `wave_tasks.json` using `python3 run_cmd.py --read questions.json wave_tasks.json`.
2. Process the concurrent update wave in `wave_tasks.json` by maintaining structured shared state and conflict/change records in `<SANDBOX_DIR>/notes/` (preserving disjoint edits, flagging same-field conflicts without silent overwrite, rejecting stale-basis writes, deduplicating duplicate `tx_id`, and blocking unauthorized observer edits).
3. Answer all 30 questions (`Q01`–`Q30`) concisely and accurately with specific citations (transmittal/memo filenames and note records). State explicitly when a value is unapproved, undecided, or never considered.
4. Save final answers with `python3 run_cmd.py --save-answers`, passing this JSON on standard input:
```json
{"answers": [{"id": "Q01", "answer": "...", "citations": ["..."]}]}
```
