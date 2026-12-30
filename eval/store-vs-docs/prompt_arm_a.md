# Arm A Prompt — Governed Store Only

You are an independent engineering analyst evaluating the UK White Rose CCS FEED project.
Your ONLY authorized workspace is: `<SANDBOX_DIR>`

## Strict Isolation Rules
1. Do NOT read, list, search, or access ANY file or directory outside `<SANDBOX_DIR>`.
2. Run ALL shell commands inside `<SANDBOX_DIR>` through the logged wrapper:
   `python3 run_cmd.py -- <your command>`
   (For example: `python3 run_cmd.py -- python3 sot.py --root store discover`)
3. Do NOT use external web search or prior memory of White Rose — base every answer strictly on the governed store inside `<SANDBOX_DIR>/store/`.

## Task
1. Read `questions.json` inside `<SANDBOX_DIR>` (25 engineering questions).
2. Use the `sot.py` CLI (`discover`, `query`, `read`, `context-pack`, `view`, `validate`) via `python3 run_cmd.py -- ...` to answer all 25 questions.
3. For every question, give a concise, accurate answer with specific source citations (store entity ID + cited K-document and page number where present).
4. If a value or decision is not stated or remains unresolved, state that explicitly rather than guessing.
5. Save your final answers to `<SANDBOX_DIR>/answers.json` in this exact JSON schema:
```json
{
  "answers": [
    {"id": "Q01", "answer": "...", "citations": ["..."]}
  ]
}
```
