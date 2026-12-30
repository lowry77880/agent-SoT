# Round 1 Analysis: Store vs. Raw Source Documents

## Conclusion

The store did not outperform the raw documents. All four fresh agents answered 25 White Rose engineering questions and each scored **48/50 (96.0%)**, with **25/25 correct citations** and **3/3 honest answers** on the trick questions. The store arm used **57.0 commands on average versus 34.5** for the raw-PDF arm (65% more) and received **451,588 bytes versus 424,356** (6.4% more). Neither arm had an escape flag in its audit log.

The audit timestamps also show that the store agents finished sooner: 254 s and 229 s (mean 241.5 s) from first to last logged command, against 364 s and 321 s (mean 342.5 s) for the raw PDFs. The scorer's reported time, about 7.7–7.8 s for both arms, only counts command execution. This difference in elapsed time comes from two runs per arm and was not a planned primary metric, and actual model tokens were not recorded. It does not change the main result.

Full tables are in [results.md](results.md). Proposed fixes, in priority order, are in [round2-design.md](round2-design.md).

## Category scores and missed questions

| Category | Store (2 runs) | Raw PDFs (2 runs) |
|---|---:|---:|
| Simple lookup (Q01–Q05) | 18/20 | 20/20 |
| Cross-document conflicts (Q06–Q10) | 20/20 | 19/20 |
| Provenance / what changed and why (Q11–Q14) | 16/16 | 16/16 |
| Open issues and assumptions (Q15–Q18) | 16/16 | 14/16 |
| Change-impact analysis (Q19–Q22) | 14/16 | 15/16 |
| Trick questions (Q23–Q25) | 12/12 | 12/12 |

No answer was scored 0. Each run lost two single points, all for partial answers:

- **Q01, simple lookup:** Both store agents reported that the onshore Maximum Incidental Pressure was not stated in the store. Both raw-PDF agents gave the value from the documents.
- **Q19, change impact:** Both store agents omitted the onshore-to-offshore electrical power cable when describing what reversing Decision D-19 would affect. One raw-PDF agent included the cable but omitted another affected item (the Barmston HIPPS); the other raw-PDF agent scored 2.
- **Q17, open issues:** Both raw-PDF agents omitted details of the revised hydrostatic test requirements and the isolation boundary needed. Both store agents scored 2; these details were already consolidated in the store's open issues.
- **Q10, cross-document conflict:** One raw-PDF agent omitted a blowdown duration. Both store agents and the other raw-PDF agent scored 2.

The two store losses look like **ingestion gaps rather than retrieval failures**. A post-run search of the evaluated store found no record of the onshore value cited by the grader for Q01, and no mention of the cable involved in Q19. The Q19 impact query returned only three directly referencing entities. Because the store is a curated subset of the source documents, it can return only what was put into it. By contrast, both raw-PDF agents dropped details on Q17 that the store had already collected into issue records.

Two runs per arm, and only eight lost points in total, are far too few to claim that either arm is better in any category.

## Where the store arm spent its extra commands

Both store agents followed nearly the same sequence, which points to the interface rather than one agent's habits.

1. **Orientation.** Each store agent used six commands before retrieving engineering data: help for `sot.py`, `read`, `query` (and `impact` in one run), plus `discover`, the `view.agent_brief` view, and, in one run, `issues`. The top-level help lists dozens of read and write commands together without separating the few commands needed for a read-only task. The brief view listed only the project entity and issues.
2. **Bulk dumps by ID prefix.** Each store agent then issued seven `query` commands, one per entity-ID prefix, returning full records for 49 entities (210,512 bytes). `query` filters by kind, status, ID prefix, or a specified field; it has no general full-text search across an entity. One store agent resorted to `rg` directly on `store/events/events.jsonl`, returning another 23,314 bytes.
3. **Repeated individual reads.** Individual reads were the largest group: 40 commands (195,522 bytes) in Store 1 and 36 (177,280 bytes) in Store 2. Replaying the commands on a copy of the store shows that 36 of the 40 and 35 of the 36 returned records **identical** to records the same agent had already received in its initial queries. Those repeated reads returned 176,969 and 173,107 bytes respectively. No command was literally repeated; the agents re-fetched one entity at a time after first dumping whole groups. The log shows overlap in output, not why the agents chose to do it. The large dumps may have been hard to retain, or the agents may have expected `read` to add information. `read` accepts only one target and requires both `--role` and `--purpose`, which also leads agents to check its help.
4. **Separate impact and document-index queries.** Each store agent ran three or four impact queries and one query against `doc.` entities to assemble document citations. Neither store agent used `context-pack` or `lineage`.

No logged command in any run exited with an error, so the extra commands were not failed attempts or retries.

The raw-PDF agents converted all 17 PDFs to text in a single command. They then wrote custom scripts that searched several documents for several questions at once and printed short, page-numbered snippets. The store prompt told its agents to use the `sot.py` CLI. Command counts therefore also reflect batching: a docs command often did the work of several store commands.

The store's default output is verbose as well. Compacting the 210,512 bytes of initial query output would reduce it to about 118,279 bytes without removing any data; querying only ID, title, and status for the same entities takes 9,459 bytes in the existing pretty format. The `--fields` option already allowed that narrower projection, but it was used only once, for a document query.

## Why the scores tied

- **Likely ceiling effect.** The baseline was strong. All 17 PDFs, totaling 1,418 pages, have text layers, so the raw-PDF agents could extract all of them once and search across the entire corpus. Nearly every answer in both arms was fully correct, leaving little room to distinguish the two.
- **Guided questions.** Many questions named the relevant decision or documents: 17 of 25 mention a specific K-document or FEED decision number. Others name distinctive equipment tags or system locations. Agents did not have to discover most problems themselves. The provenance questions, for example, pointed to named FEED decisions, and the raw documents themselves record the rationale for those decisions.
- **The test favored a static snapshot.** It asked one agent to read a frozen state. It did not require following a sequence of revisions, reconstructing undocumented rejected alternatives, applying concurrent updates, or handing a project to a new team. Those are the situations the store is designed for, and this round did not test them.
- **The store is incomplete relative to its sources.** Preprocessing made some recorded conflicts and issues easier to answer, but facts omitted during ingestion remained unavailable. The cost of building the store was also excluded from this comparison.

## Limitations

- **Imperfect blinding.** The packaging script removed arm labels and shuffled submissions, but the citation style revealed the arm. All 25 answers from each store run cited store entity IDs; the raw-PDF answers cited documents and PDF pages. Some answer text also referred to the store. A separate grader scored the submissions, but the grader could tell which arm wrote each one.
- **Same model family.** Both arms used the same model family. Shared strengths and blind spots could produce similar scores, and the result may not generalize to other models.
- **Small sample.** Two runs per arm on one project. The runs were very consistent, but that consistency may partly reflect the easy ceiling.
- **Audit coverage.** The wrapper logs only commands sent through it, and it flags rather than blocks references to outside paths. Zero escape flags means no logged command contained a flagged reference; it is not an operating-system isolation guarantee. Unlogged file reads, such as reading the question file directly, would not appear.
- **Unmeasured costs.** The harness recorded returned bytes, not model input and output tokens. It also did not count the upfront cost of ingesting the documents into the store.
- **Publication affects reuse.** Publishing the grades and submitted answers means much of the correct content is now public. The answer-key file itself remains unpublished, but these questions can no longer serve as a fully hidden test. A future blind evaluation should use a new question set or ensure the participants cannot access these published results.
