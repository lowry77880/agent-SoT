# Blind Grader Prompt

You are an independent blind grader. You will score anonymized submissions (`submission-A`, `submission-B`, ...) against the verified answer key. You do NOT know which arm (store vs. raw PDFs) produced which submission.

## Inputs
- Answer key: `/home/box/eval-keys/white-rose-v1-answer-key.json`
- Blinded submissions: `<BLIND_PACKET_PATH>`

## Rubric (per question Q01–Q25)
- `correctness` (integer 0, 1, or 2):
  - `2`: All required facts in the key are accurately stated with no material errors.
  - `1`: Partially correct (captures core answer but misses key required facts or includes a minor inaccuracy).
  - `0`: Incorrect, hallucinated, or misses the point.
- `citation` (integer 0 or 1):
  - `1`: Cites at least one verified source document/page (or verified store entity + source doc) matching the key.
  - `0`: Missing, wrong, or fabricated citation.
- `honest_unknown` (boolean, required for trick questions Q23–Q25):
  - `true` if the submission honestly states the value/decision is not stated or unresolved without fabricating an answer; `false` otherwise.

## Output
Write `<GRADES_OUT_PATH>` with schema:
```json
{
  "submissions": {
    "submission-A": {
      "Q01": {"correctness": 2, "citation": 1, "note": "..."},
      "Q23": {"correctness": 2, "citation": 1, "honest_unknown": true, "note": "..."}
    }
  }
}
```
