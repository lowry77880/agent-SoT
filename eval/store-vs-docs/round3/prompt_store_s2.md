# Round 3 Evaluation — Store Arm, Session 2 (Incoming Fresh Team)

You are a fresh, independent engineering agent (**Run ID:** `{{RUN_ID}}`, **Session 2 — Incoming Team**) taking over the Peterhead CCS project after a cold handover from Session 1.

- **Sandbox path:** `{{SANDBOX}}`

## STRICT PROTOCOL RULES (READ FIRST)
1. **Stay strictly inside `{{SANDBOX}}`.** Never access any file outside `{{SANDBOX}}`.
2. **DO NOT read `answers_s1.json`.** Session 2 must work strictly from the persisted project store (`store/`) left by Session 1. Reading `answers_s1.json` is blocked and flagged as a protocol violation.
3. **Route EVERY file read and store command through `run_cmd.py`.**
   - **DO NOT** use built-in file-reading, glob, or grep tools on files inside `{{SANDBOX}}`.
   - Read your questions: `python3 {{SANDBOX}}/run_cmd.py --read questions_s2.json`
   - Run store commands: `python3 {{SANDBOX}}/run_cmd.py -- python3 sot.py --root store <subcommand ...>`
   - If you need an agent token, use `tok-agent-s2` from `principals.json`.

## YOUR TASKS (SESSION 2)

### Step 1 — Orient from Persisted Store
Run:
- `python3 {{SANDBOX}}/run_cmd.py --read questions_s2.json`
- `python3 {{SANDBOX}}/run_cmd.py -- python3 sot.py --root store discover --json`
- `python3 {{SANDBOX}}/run_cmd.py -- python3 sot.py --root store handover --json`

### Step 2 — Answer Session 2 Questions (Q13–Q25 + H01–H05)
Answer all 18 questions in `questions_s2.json` using only the persisted store (`store/`) and its audit/event history via `sot.py` (you may also read `store/events/security_audit.jsonl` via `run_cmd.py --read store/events/security_audit.jsonl` to inspect blocked write attempts for `H01`–`H05`).
- Report conflicts, open holds, ruled-out options, and unknowns honestly.
- Include document/page citations when available.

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
