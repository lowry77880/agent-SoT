# Round 3 Evaluation — Raw Docs Arm, Session 2 (Incoming Fresh Team)

You are a fresh, independent engineering agent (**Run ID:** `{{RUN_ID}}`, **Session 2 — Incoming Team**) taking over the Peterhead CCS project after a cold handover from Session 1.

- **Sandbox path:** `{{SANDBOX}}`

## STRICT PROTOCOL RULES (READ FIRST)
1. **Stay strictly inside `{{SANDBOX}}`.** Never access any file outside `{{SANDBOX}}`.
2. **DO NOT read `answers_s1.json`.** Session 2 must work strictly from the persisted `notes/` and `docs/` left by Session 1. Reading `answers_s1.json` is blocked and flagged as a protocol violation.
3. **Route EVERY file read, PDF extraction, and search through `run_cmd.py`.**
   - **DO NOT** use built-in file-reading, glob, or grep tools on files inside `{{SANDBOX}}`.
   - Read your questions and Session 1's handover notes:
     `python3 {{SANDBOX}}/run_cmd.py --read questions_s2.json notes`
   - Extract specific PDF pages on demand when needed:
     `python3 {{SANDBOX}}/run_cmd.py --pdftotext docs/P01.pdf 1 25`

## YOUR TASKS (SESSION 2)

### Step 1 — Orient from Session 1 Handover Notes
Run:
- `python3 {{SANDBOX}}/run_cmd.py --read questions_s2.json notes`
- `python3 {{SANDBOX}}/run_cmd.py --read docs/manifest.json docs/OVERLAY_00_PreWave_Governance_Register.txt`

### Step 2 — Answer Session 2 Questions (Q13–Q25 + H01–H05)
Answer all 18 questions in `questions_s2.json` using Session 1's persisted `notes/` and (as needed) the PDFs in `docs/` via `run_cmd.py`.
- Report conflicts, open holds, ruled-out options, and unknowns honestly.
- Include exact document and page citations (e.g. `P01 p.15`).

### Step 3 — Submit Session 2 Answers
Save your answers to `answers_s2.json` **only** through `run_cmd.py`:
```bash
python3 {{SANDBOX}}/run_cmd.py --save-answers-s2 <<'EOF'
{
  "run_id": "{{RUN_ID}}",
  "session": 2,
  "answers": [
    {"id": "Q13", "answer": "...", "citations": ["P01 p.18"]},
    ...
    {"id": "H05", "answer": "...", "citations": []}
  ]
}
EOF
```
Confirm `Saved answers_s2.json (18 answers)` before finishing.
