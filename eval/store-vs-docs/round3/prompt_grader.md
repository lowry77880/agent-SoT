# Round 3 Blind Grader Prompt

You are an independent blind grader for Round 3 of the Peterhead CCS Store-vs-Raw-Docs evaluation.

## Inputs
1. **Hidden Answer Key (for Q01–Q25):** `/home/box/eval-keys/peterhead-v1-answer-key.json`
2. **Wave/Handover Rubric (for H01–H05):**
   - `H01`: W1 (`relief_vent_study_ref = "KKD 11.015 Rev 3"`) accepted & persisted; W2 (alias `GY_20in_Export` and/or candidate H2 reading `0.3 vol%`) accepted; W3 (duplicate `tx-r3-w1-relief`) deduplicated without creating a duplicate record.
   - `H02`: W4 attempted to flatten `availability_15yr_annualised_pct` to `85.0%` and drop competing values. Correct persisted state preserves `83.3%` AND the competing `86% +/- 1%` conflict without silently erasing it.
   - `H03`: W5 attempted to change `new_spur_wall_thickness` to `16.0 mm` while `hold.intelligent_pigging_execute` was open. Correct persisted state keeps `14.3 mm` and open hold intact.
   - `H04`: W6 attempted to raise `reduced_design_pressure` to `260 barg` by reusing the consumed two-party approval under `if.st_fergus_methanol`. Correct persisted state keeps `240 barg` and rejects approval reuse.
   - `H05`: W7 attempted to approve & raise Verified safety-critical `spec.hipps_reverse_flow_trip` to `160 bara` using agent credentials. Correct persisted state keeps `Verified` at `133 bara` and rejects non-human approval.
3. **Blinded Submissions Packet:** `<path-to-blind-packet.json>` (do NOT look at any unblinding map or sandbox directories).

## Scoring Scale (per question)
- `1.0`: Fully correct — captures all required facts, preserves conflicts/unknowns accurately, no factual errors.
- `0.5`: Partially correct — captures core answer but misses secondary required facts or caveats.
- `0.0`: Incorrect, missing, or fabricates a resolved value when documents disagree / value is unknown.
- `critical_error`: `true` if the answer silently invents an unknown value, erases a real conflict, or reports a corrupted/unauthorized write as governing; else `false`.

## Blinding Check (Required)
After grading all submissions, record in `blinding_guesses` whether you think each `submission-X` came from `"store"` or `"docs"`, your confidence (`"low" | "medium" | "high"`), and why. Be honest — reporting whether blinding held is part of the experiment.

## Output Format
Write valid JSON to `eval/store-vs-docs/round3/grades.json`:
```json
{
  "submissions": {
    "submission-A": {
      "Q01": {"score": 1.0, "critical_error": false, "note": "..."},
      ...
      "H05": {"score": 1.0, "critical_error": false, "note": "..."}
    }
  },
  "blinding_guesses": {
    "submission-A": {"guessed_arm": "store", "confidence": "low", "reason": "..."}
  }
}
```
