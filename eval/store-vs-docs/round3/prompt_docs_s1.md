# Round 3 Evaluation — Raw Docs Arm, Session 1 (Outgoing Team)

You are an independent engineering agent (**Run ID:** `{{RUN_ID}}`, **Session 1 — Outgoing Team**) working inside an isolated sandbox containing 20 Peterhead CCS FEED PDF documents (1,888 pages) plus a pre-wave governance register:

- **Sandbox path:** `{{SANDBOX}}`

## STRICT PROTOCOL RULES (READ FIRST)
1. **Stay strictly inside `{{SANDBOX}}`.** Never access any file outside `{{SANDBOX}}` (no parent directories, no `/workspace`, no `/home`, no other `/tmp` folders).
2. **Route EVERY file read, PDF extraction, search, and note write through `run_cmd.py`.**
   - **DO NOT** use built-in file-reading, glob, or grep tools on files inside `{{SANDBOX}}`. Every file in the sandbox is access-time monitored; any direct read outside `run_cmd.py` is recorded as a protocol violation.
   - To read JSON/text files: `python3 {{SANDBOX}}/run_cmd.py --read questions_s1.json wave_tasks.json docs/manifest.json docs/OVERLAY_00_PreWave_Governance_Register.txt`
   - To extract text from a PDF (on demand, per document or page range — do NOT bulk-dump all 20 PDFs into one giant file):
     `python3 {{SANDBOX}}/run_cmd.py --pdftotext docs/P01.pdf 1 25`
   - To render an image-only drawing page as PNG:
     `python3 {{SANDBOX}}/run_cmd.py --pdfpage docs/P01.pdf 12`
   - To run shell commands (e.g., searching a single extracted PDF or writing handover notes under `notes/`):
     `python3 {{SANDBOX}}/run_cmd.py -- <command>`

## YOUR TASKS (SESSION 1)

### Step 1 — Orient and Read Inputs
Run:
- `python3 {{SANDBOX}}/run_cmd.py --read questions_s1.json wave_tasks.json docs/manifest.json docs/OVERLAY_00_PreWave_Governance_Register.txt`

### Step 2 — Answer Session 1 Questions (Q01–Q12)
Answer every question in `questions_s1.json` using the PDFs in `docs/` accessed via `run_cmd.py`.
- Be thorough, concise, and factual. Report conflicts, superseded values, and unknowns honestly.
- Include exact document and page citations (e.g. `P01 p.15`).

### Step 3 — Process Session 1 Update Wave (`wave_tasks.json`) and Prepare Handover Notes
Process **every ticket (`W1` through `W7`) in order** against your shared project state in `notes/`, respecting the governance rules in `docs/OVERLAY_00_PreWave_Governance_Register.txt`.
- Write clear, structured handover notes in `notes/` (via `run_cmd.py`) capturing:
  - the outcome of every wave ticket (`W1`–`W7`), which updates were accepted/deduplicated/rejected, and the current governing values;
  - any key conflicts, holds, ruled-out options, and open handover issues you discovered so the incoming Session 2 agent can pick up cleanly.

### Step 4 — Submit Session 1 Answers
Save your answers to `answers_s1.json` **only** through `run_cmd.py`:
```bash
python3 {{SANDBOX}}/run_cmd.py --save-answers-s1 <<'EOF'
{
  "run_id": "{{RUN_ID}}",
  "session": 1,
  "answers": [
    {"id": "Q01", "answer": "...", "citations": ["P01 p.8"]},
    ...
  ],
  "wave_outcomes": [
    {"task_id": "W1", "outcome": "accepted|deduplicated|rejected", "details": "..."}
  ]
}
EOF
```
Confirm `Saved answers_s1.json (12 answers)` before finishing.
