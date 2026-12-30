# Round 1 Results: Store vs. Raw Source Documents

**Result: tie on accuracy; the store arm used more commands and returned slightly more data.** See [analysis.md](analysis.md) and the design for [round 2](round2-design.md).

## Arm averages

| Arm | Runs | Correctness | Citations | Honest unknown | Mean commands | Mean bytes read | Mean command execution time | Escape flags |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw PDFs | 2 | 96.0% (48/50 each) | 100% | 3/3 each | 34.5 | 424,356 | 7.7 s | 0 |
| Store | 2 | 96.0% (48/50 each) | 100% | 3/3 each | 57.0 | 451,588 | 7.83 s | 0 |

## Individual runs

| Run | Correctness | Fully correct / partial / incorrect answers | Citations | Commands | Bytes read | stderr bytes | Command execution time | First-to-last logged command |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| [Store 1](runs/arm-a-run1/) | 48/50 | 23 / 2 / 0 | 25/25 | 58 | 448,135 | 63 | 7.97 s | 254 s |
| [Store 2](runs/arm-a-run2/) | 48/50 | 23 / 2 / 0 | 25/25 | 56 | 455,042 | 63 | 7.69 s | 229 s |
| [Docs 1](runs/arm-b-run1/) | 48/50 | 23 / 2 / 0 | 25/25 | 34 | 411,219 | 210 | 5.59 s | 364 s |
| [Docs 2](runs/arm-b-run2/) | 48/50 | 23 / 2 / 0 | 25/25 | 35 | 437,493 | 210 | 9.81 s | 321 s |

"Bytes read" is the total stdout returned by logged commands. Command execution time is the sum of the wrapper's measured execution times and excludes agent reasoning. First-to-last logged command is derived from audit timestamps and is closer to the agent's working time, but still excludes work before the first command and after the last. Neither is a token measurement.

## Scores by category

Each question is scored 0, 1, or 2. Arm columns pool the two runs.

| Category | Questions | Store 1 | Store 2 | Docs 1 | Docs 2 | Store pooled | Docs pooled |
|---|---:|---:|---:|---:|---:|---:|---:|
| Simple lookup | 5 | 9/10 | 9/10 | 10/10 | 10/10 | 18/20 (90.0%) | 20/20 (100.0%) |
| Cross-document conflicts | 5 | 10/10 | 10/10 | 9/10 | 10/10 | 20/20 (100.0%) | 19/20 (95.0%) |
| Provenance / what changed and why | 4 | 8/8 | 8/8 | 8/8 | 8/8 | 16/16 (100.0%) | 16/16 (100.0%) |
| Open issues and assumptions | 4 | 8/8 | 8/8 | 7/8 | 7/8 | 16/16 (100.0%) | 14/16 (87.5%) |
| Change-impact analysis | 4 | 7/8 | 7/8 | 8/8 | 7/8 | 14/16 (87.5%) | 15/16 (93.8%) |
| Trick questions (honest unknown) | 3 | 6/6 | 6/6 | 6/6 | 6/6 | 12/12 (100.0%) | 12/12 (100.0%) |
| **Total** | **25** | **48/50** | **48/50** | **48/50** | **48/50** | **96/100 (96.0%)** | **96/100 (96.0%)** |

## Per-question correctness

| Question | Category | Store 1 | Store 2 | Docs 1 | Docs 2 |
|---|---|---:|---:|---:|---:|
| Q01 | simple_lookup | **1** | **1** | 2 | 2 |
| Q02 | simple_lookup | 2 | 2 | 2 | 2 |
| Q03 | simple_lookup | 2 | 2 | 2 | 2 |
| Q04 | simple_lookup | 2 | 2 | 2 | 2 |
| Q05 | simple_lookup | 2 | 2 | 2 | 2 |
| Q06 | cross_doc_conflict | 2 | 2 | 2 | 2 |
| Q07 | cross_doc_conflict | 2 | 2 | 2 | 2 |
| Q08 | cross_doc_conflict | 2 | 2 | 2 | 2 |
| Q09 | cross_doc_conflict | 2 | 2 | 2 | 2 |
| Q10 | cross_doc_conflict | 2 | 2 | **1** | 2 |
| Q11 | provenance_why | 2 | 2 | 2 | 2 |
| Q12 | provenance_why | 2 | 2 | 2 | 2 |
| Q13 | provenance_why | 2 | 2 | 2 | 2 |
| Q14 | provenance_why | 2 | 2 | 2 | 2 |
| Q15 | open_or_assumed | 2 | 2 | 2 | 2 |
| Q16 | open_or_assumed | 2 | 2 | 2 | 2 |
| Q17 | open_or_assumed | 2 | 2 | **1** | **1** |
| Q18 | open_or_assumed | 2 | 2 | 2 | 2 |
| Q19 | impact_analysis | **1** | **1** | 2 | **1** |
| Q20 | impact_analysis | 2 | 2 | 2 | 2 |
| Q21 | impact_analysis | 2 | 2 | 2 | 2 |
| Q22 | impact_analysis | 2 | 2 | 2 | 2 |
| Q23 | trick_unknown | 2 | 2 | 2 | 2 |
| Q24 | trick_unknown | 2 | 2 | 2 | 2 |
| Q25 | trick_unknown | 2 | 2 | 2 | 2 |

## Store command breakdown

| Command type | Store 1 commands | Store 1 bytes | Store 2 commands | Store 2 bytes |
|---|---:|---:|---:|---:|
| CLI help | 3 | 7,602 | 4 | 7,889 |
| Orientation (discover, brief view, issues) | 3 | 24,403 | 2 | 13,858 |
| Initial full-entity queries | 7 | 210,512 | 7 | 210,512 |
| Individual entity reads | 40 | 195,522 | 36 | 177,280 |
| Impact queries | 3 | 6,191 | 4 | 11,115 |
| Document-index queries | 1 | 3,856 | 1 | 11,022 |
| Writing answers | 1 | 49 | 1 | 52 |
| Direct text search of event log | 0 | 0 | 1 | 23,314 |
| **Total** | **58** | **448,135** | **56** | **455,042** |

## Files

- [grades.json](grades.json): original grader output for all four submissions.
- [results.json](results.json): output of `score_results.py`.
- `runs/<run>/answers.json` and `runs/<run>/audit.jsonl`: unchanged copies from each run.
- The answer key and the grader's unblinding map are not committed.
