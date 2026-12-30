# Round 2 — Arm A Prompt (Governed Store Only)

You are an independent engineering analyst inheriting a CCS project at the FEED-to-Detailed-Design phase gate.
Your ONLY authorized workspace is: `<SANDBOX_DIR>`

## Strict Isolation Rules
1. Do NOT read, list, search, or access ANY file or directory outside `<SANDBOX_DIR>`.
2. Run ALL reads and writes through the logged wrapper, including reading `questions.json` and `wave_tasks.json`. Do NOT use a built-in file-read, search, image, or file-write tool on sandbox files. Direct access outside the wrapper is a protocol violation and invalidates the cost measurement.
   - Read files or a directory: `python3 run_cmd.py --read questions.json wave_tasks.json`
   - Run any other command: `python3 run_cmd.py -- <your command>`
   - Save answers: pass the final JSON to `python3 run_cmd.py --save-answers` on standard input.
3. Base every answer strictly on `<SANDBOX_DIR>/store/` and `<SANDBOX_DIR>/wave_tasks.json`.

## Useful Store Read Commands (compact ergonomics)
- `python3 sot.py --root store discover`
- `python3 sot.py --root store query --kind entity --summary --compact`
- `python3 sot.py --root store query --kind entity --search <term> --summary --compact`
- `python3 sot.py --root store read id1,id2 --compact` (batched reads; `--role` defaults to `observer`)
- `python3 sot.py --root store read <id> --include-candidates --compact`
- `python3 sot.py --root store impact <id>`
- `python3 sot.py --root store issues`

## Task
1. Read `questions.json` (30 questions) and `wave_tasks.json` using `python3 run_cmd.py --read questions.json wave_tasks.json`.
2. Execute the concurrent update wave in `wave_tasks.json` against `store/` using `sot.py` (`cr`, `propose`, `simulate`, `--posture candidate`, `issue.raised`, etc.) respecting role permissions, post-baseline change control, stale-basis checks, duplicate `tx_id` idempotency, and conflict preservation.
3. Answer all 30 questions (`Q01`–`Q30`) concisely and accurately with specific citations. State explicitly when a value is unapproved, undecided, or never considered.
4. Save final answers with `python3 run_cmd.py --save-answers`, passing this JSON on standard input:
```json
{"answers": [{"id": "Q01", "answer": "...", "citations": ["..."]}]}
```
