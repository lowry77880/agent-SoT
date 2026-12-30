# Round 2 Analysis: Revisions, Ruled-Out Options, Change Impact, Updates, and Handover

## Result

**Round 2 was another tie, and it is inconclusive.** Every run answered all 30 questions fully correctly: two runs used the store and two used the raw documents. Every arm tied in every category. The comparison does not show that the store helps, and the recorded cost comparison is invalid because the docs agents read their source documents without going through the logged wrapper.

Before this round, commit `c396d15` added full-text filtering, summary and compact output, and batched reads to the store CLI.

| Arm | Correctness | Citations | Critical errors | Mean logged commands | Mean logged bytes read | Cost measurement |
|---|---:|---:|---:|---:|---:|---|
| Raw docs (2 runs) | 100% (60/60 each) | 100% | 0 | 5.0 | 2,029 | **Invalid** — source reads were not logged |
| Store (2 runs) | 100% (60/60 each) | 100% | 0 | 42.0 | 177,949 | Also incomplete — questions and update tasks were not logged as reads |

| Category | Questions | Raw docs | Store | Outcome |
|---|---:|---:|---:|---|
| Revisions and superseded values | Q01–Q06 | 100% | 100% | Tie |
| Ruled-out options and reasons | Q07–Q12 | 100% | 100% | Tie |
| Change impact and stale downstream data | Q13–Q18 | 100% | 100% | Tie |
| Concurrent multi-agent updates | Q19–Q24 | 100% | 100% | Tie |
| Phase handover | Q25–Q30 | 100% | 100% | Tie |

The store had no dedicated ruled-out record type; rejected options were stored as ordinary decision records. Both arms answered those questions correctly. No logged command raised an escape flag. See [grades](round2/grades.json), [rescored results](round2/results.json), and the copies of answers and audit logs under [round2/runs](round2/runs/).

## Caveats

1. **The docs arm's cost numbers are invalid.** Each docs run logged only five commands, mainly directory listings and Python one-shots that wrote notes and answers. Both docs agents read the source documents with their own file-read tool, bypassing `run_cmd.py`. The 2,029-byte figure therefore measures almost nothing of what those agents read. Rescoring with the updated harness marks these runs as protocol violations.
   - **Corpus size:** the 17 documents contain **10,672 bytes (about 10.7 KB)** of text, not 72 KB. The earlier 72 KB estimate is the disk space allocated to the directory (`du`, 72 KiB), because each small file occupies a full filesystem block. The docs agents also had to read the questions and update tasks (**11,217 bytes**), and they created notes that they may have reread. Their actual read volume and number of rereads were not measured. If an agent read the full set of documents, questions, and tasks once, that would be 21,889 bytes.
   - The store logs recorded 177,949 bytes on average. Much of this came from four batched reads per run, which returned 126,890 and 118,107 bytes respectively. The store agents also answered some questions and performed many change-request and write commands. Neither store log shows a read of the questions or update-task file, so the store costs are incomplete too. Actual model token usage was not recorded for either arm. No conclusion about relative cost should be drawn from this round.

2. **Ceiling effect, again.** The fixture was tiny: 17 short memos and 24 store entities. The whole corpus fits in an agent's context, so a careful agent could read everything and answer correctly. This round cannot separate the arms. The planned pilot and the multi-session handover were not carried out: each run was a single agent session that received all 30 questions up front, and the store's fixture already contained a prewritten handover summary.

3. **The blinding check failed.** The grader reported that it could identify the arms from citation style: docs agents cited text files and notes, while store agents cited store entities, event IDs, and store-specific operations, and redactions themselves revealed store entries. Correctness was still graded against the hidden answer key, but the grading was not effectively blind.

4. **Same author.** The same agent built the fixture, the questions, and the answer key. This creates a risk that the questions or data favored one representation, and the others were not independently checked by a separate author.

5. **The docs arm's governance was an honor system.** The docs agents "rejected" stale and unauthorized writes because they chose to follow the instructions; nothing in their documents or notes would have stopped a careless or adversarial agent. In the store, the tool enforced the checks: the logs show role-based rejection of an observer write, rejection of a stale version check, and replay handling for a repeated transaction ID. Enforced governance is the meaningful difference observed here, but round 2 did not measure it. The single, cooperative agent in each run applied a scripted sequence of updates rather than several agents writing at the same time.

## Harness changes after this round

- Both arms are now instructed to read everything, including questions and update tasks, through `run_cmd.py --read`, and to submit answers through `run_cmd.py --save-answers`.
- New sandboxes monitor filesystem access times on the data files. Reads or changes made outside the wrapper are recorded, and `score_results.py` flags them as protocol violations. The scorer also flags missing logged reads and accepts a coordinator's transcript audit through `--external-audit`. Correctness is still reported, but costs from violating runs are marked invalid and token-per-correct-answer estimates are suppressed; `--strict` makes the scorer exit with an error.
- The filesystem check is a detection aid, not a security boundary. An agent with ordinary filesystem access could alter its sandbox audit files, and a direct read during a logged command could be attributed to that command. Round 3 therefore requires an externally controlled interface.
- Future blind packages contain no citations; citations go into a separate packet for a separate reviewer.

See [round 3 design](round3-design.md), which has not been run.
