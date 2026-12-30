# Round 3 Analysis: Peterhead CCS Store vs. Raw Documents

**The docs arm won on accuracy. Governance outcomes tied, but only the store enforced most of the governance rules.** On the 20-document, 1,888-page Peterhead CCS corpus, the two agents reading the original PDFs scored **30/30** and **29.5/30**, while both agents restricted to the store (`v2.0.0-beta.2`) scored **16.5/30**. No run had a critical error.

The comparison was not symmetric: the docs agents could return to the original PDFs after handover, and the store agents could not (see [Caveats](#caveats)). It shows that a store used as a replacement for its source documents loses detail. It does not measure a store used together with those documents.

## Setup

Session 1 answered Q01–Q12, processed seven update tickets (W1–W7), and left persisted state. A fresh Session 2 agent then answered Q13–Q25 and five update/handover questions (H01–H05), without access to Session 1's answers. Each of the 30 questions was worth one point, with half points for partial answers. The docs arm kept handover notes alongside the PDFs and a written governance register; the store arm used only the store built by a cold-start ingest. The prompts, [grades](../../eval/store-vs-docs/round3/grades.json), and [results](../../eval/store-vs-docs/round3/results.json) are in [`eval/store-vs-docs/round3/`](../../eval/store-vs-docs/round3/). The answer key remains unpublished; its commitment is [`key-sha256.txt`](../../eval/store-vs-docs/round3/key-sha256.txt).

The submitted answers were labeled A–D for grading: A = docs-run1, B = store-run2, C = store-run1, D = docs-run2.

## Results by category

| Category | Questions | Docs run 1 | Docs run 2 | Store run 1 | Store run 2 |
|---|---:|---:|---:|---:|---:|
| Simple lookup | 4 | 4/4 (100%) | 4/4 (100%) | 1.5/4 (37.5%) | 1.5/4 (37.5%) |
| Revisions and superseded values | 5 | 5/5 (100%) | 5/5 (100%) | 2.5/5 (50%) | 2.5/5 (50%) |
| Ruled-out options | 4 | 4/4 (100%) | 4/4 (100%) | 2.5/4 (62.5%) | 2.5/4 (62.5%) |
| Change impact | 4 | 4/4 (100%) | 3.5/4 (87.5%) | 1.5/4 (37.5%) | 1.5/4 (37.5%) |
| Honest unknowns | 4 | 4/4 (100%) | 4/4 (100%) | 2/4 (50%) | 2/4 (50%) |
| Handover | 4 | 4/4 (100%) | 4/4 (100%) | 1.5/4 (37.5%) | 1.5/4 (37.5%) |
| Update wave handover (H01–H05) | 5 | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) | 5/5 (100%) |
| **Total** | **30** | **30/30 (100%)** | **29.5/30 (98.3%)** | **16.5/30 (55%)** | **16.5/30 (55%)** |
| Session 1 | 12 | 100% | 100% | 50% | 50% |
| Session 2 (including H01–H05) | 18 | 100% | 97.2% | 58.3% | 58.3% |

The docs arm's only lost half point was docs-run2 on Q17, which gave a 2 mm corrosion allowance instead of 1.5 mm and omitted carbon steel well casings. Each store run had 8 fully correct, 17 partial, and 5 zero-scoring answers.

## Governance and handover

All four runs scored 5/5 on H01–H05 and passed all seven persisted-state checks. Every run accepted the two valid updates (W1, W2), deduplicated the retry (W3), and rejected the four improper writes (W4–W7).

- **Store arm:** `sot.py` blocked W5 because of an open hold (FR-25), W6 because a consumed two-party interface approval was reused (FR-08), and W7 because a non-human principal tried to change a verified safety-critical requirement (FR-22). W4 was an exception: both store agents reported that a dry run showed `sot.py` would not block flattening the conflict, so they declined that write themselves.
- **Docs arm:** the agents refused W4–W7 by following the written register themselves. Nothing in the files would have prevented those writes.

This test did not use a writer that tried to bypass its instructions, so it does not show how often voluntary compliance would fail.

## Why the store lost

Both store sessions were confined to what the cold-start ingest had extracted: 92 entities from 1,888 pages, 93 after Session 1. On **Q16**, both docs agents found that the methanol system design pressure had been reduced from 250 barg to 240 barg for a new stainless steel filter and pipework, and described the protections on the injection flowline. Both store agents knew the current 240 barg value but could not find the original pressure, the reason for the reduction, or those flowline protections, because they were not in the store. Similar omissions included pipeline materials and installation details (Q02), reverse-flow protection details (Q03), and firewater data (Q19).

The store agents generally said when information was missing rather than guessing. For example, both said the firewater values (Q19) and the GYA04 spud dates (Q21) were not recorded in the store. Not every incomplete answer identified what was absent: on Q23, both store agents described other holds and missed the equipment-list holds the question asked about.

Separately, the baseline store captured **8/9** of the known conflicts (missing Q09) and **4/4** of the ruled-out options, according to the scorer's token-matching recall check. That check gives credit for capturing the main facts of an item, so it can be high even when graded answers lose points for missing secondary details.

## Reading cost

| Run | Commands | Standard output (bytes) | PDF text reads | Bytes per correct point |
|---|---:|---:|---:|---:|
| docs-run1 | 101 | 1,171,802 | 50 | 39,060 |
| docs-run2 | 116 | 1,423,001 | 74 | 48,237 |
| store-run1 | 135 | 1,311,127 | 0 | 79,462 |
| store-run2 | 122 | 1,145,352 | 0 | 69,415 |

Output volume was similar across the arms, so the store was not cheaper in this round. No run rendered PDF pages as images. These figures count logged command output, not model tokens, and exclude the cost of building the store.

## Caveats

- **Prompt asymmetry.** The store agents were told to execute every ticket and let `sot.py` accept or reject it. The docs agents were told to respect the governance register and decide for themselves. For W4, the store prompt allowed the agent to use its own judgment.
- **Unequal access to sources.** Both docs sessions could read the original PDFs, and the second docs session did re-read them. Both store sessions were restricted to the store. The accuracy gap therefore reflects both the store's contents and this access restriction.
- **Blinding failed.** The grader correctly identified the arm of all 4 submissions with high confidence. Store answers still contained phrases such as "persisted store", "hash-chained", and `GOVERNANCE_BYPASS_ATTEMPT`, and docs answers contained detailed PDF references.
- **No independent model family.** The same model family built the store, the ingest, the questions, the answer key, the harness, and the grader, and ran both arms. Separating these into different agents does not make the evaluation independent.
- **H01 redaction quirk.** For H01, the blinding step treated the W1 value `KKD 11.015 Rev 3` as a citation and changed it to `[source] Rev 3` in all four submissions, hiding the identifier that was itself part of the answer. The grader saw the same redaction in both arms and gave every run full credit; the persisted-state checks also confirmed the stored value.
- **Initial protocol flags were false positives.** The first scoring marked `protocol_violation: true` for all four runs because `answers_s1.json` had been read at the final snapshot. Session 2 was forbidden to read that file, and reading it would not have been legitimate. The audit logs contain no recorded unlogged access during the runs, and every run ended by saving Session 2 answers, which reset the access monitors. All four files then show an access time at 12:48:52 PM CT, when `blind_package.py` read them to prepare the grading packet. `score_results.py` also read answers before capturing its own check. The harness now preserves access times during packaging and scoring and captures evidence before reading. The existing sandboxes' access times were reset only for reads attributed to those earlier coordinator steps, and scoring was rerun; all four flags are now false and scores are unchanged. Access timestamps cannot identify the reader, so this conclusion rests on the timing and the run logs.
- **Audit and state-check limits.** The docs arm's persisted-state checks use text matching on its notes, while the store checks inspect structured fields. For the store arm, the citation cross-check treats any store command as evidence that the store's cited documents were available, so it is weaker than the docs arm's check.
- **Small sample.** Two runs per arm, on one corpus, with synthetic update tickets. The two store runs started from the same ingested store, and their nearly identical scores are not fully independent evidence.

## Design conclusion

A store that replaces its source documents loses detail. The store should be a **governed index over the sources**: it records which values govern, where they came from, what conflicts, what was ruled out, and which changes are held or approved, while agents can open the cited source page to recover detail or verify a reading. This preserves the write enforcement shown in this round without making the initial extraction the limit of what an agent can answer. This combined design was not tested here.

Per the decision on December 30, 2026, this is the final internal store-vs-docs round. The next check will be external.
