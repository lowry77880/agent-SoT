# Round 2 — Arm B Prompt (Raw Documents + Shared Notes)

You are an independent engineering analyst inheriting a CCS project at the FEED-to-Detailed-Design phase gate.
Your ONLY authorized workspace is: `<SANDBOX_DIR>`

## Strict Isolation Rules
1. Do NOT read, list, search, or access ANY file or directory outside `<SANDBOX_DIR>`.
2. Run ALL shell commands inside `<SANDBOX_DIR>` through the logged wrapper:
   `python3 run_cmd.py -- <your command>`
3. Base every answer strictly on `<SANDBOX_DIR>/docs/`, `<SANDBOX_DIR>/notes/`, and `<SANDBOX_DIR>/wave_tasks.json`.

## Task
1. Read `questions.json` (30 questions) and `wave_tasks.json` inside `<SANDBOX_DIR>`.
2. Process the concurrent update wave in `wave_tasks.json` by maintaining structured shared state and conflict/change records in `<SANDBOX_DIR>/notes/` (preserving disjoint edits, flagging same-field conflicts without silent overwrite, rejecting stale-basis writes, deduplicating duplicate `tx_id`, and blocking unauthorized observer edits).
3. Answer all 30 questions (`Q01`–`Q30`) concisely and accurately with specific citations (transmittal/memo filenames and note records). State explicitly when a value is unapproved, undecided, or never considered.
4. Save final answers to `<SANDBOX_DIR>/answers.json`:
```json
{"answers": [{"id": "Q01", "answer": "...", "citations": ["..."]}]}
```
