# Round 2 Design: Evolving Projects, Concurrent Updates, and Handover

**Status: design only. Not run.** This round follows the [round 1 tie](analysis.md). It tests the work a governed store should be uniquely good at: keeping the current state through revisions, remembering rejected options, tracing change impact, coordinating concurrent agents, and handing a project to a new team.

## 1. Scenario and information parity

Build a fixture on the public White Rose FEED documents (a subset of about 6–8 disciplines: pipelines, stations, platform equipment, wells, safety, and cost). Overlay roughly 72 clearly labeled synthetic project events, because the published documents are mostly a static snapshot. Generate every event once in a canonical ledger held by the scenario author, then render the same events into:

- **Store arm:** store records containing every value, decision, rejection, link, approval, and source reference.
- **Raw-docs arm:** text-extractable documents, memos, meeting minutes, and transmittals in the style of the original PDFs, plus a shared writable notes directory. Only standard search, text processing, and Python tools are available, as in round 1. Agents may create whatever notes they want.

Neither arm receives facts the other lacks. A deterministic converter creates both representations from the ledger so that round 1's accidental ingestion omissions do not decide the comparison. Record and separately report the cost of that conversion. Before freezing, an independent checker verifies a sample of events in both representations for equivalent content.

Give both arms the same neutral instructions about what to preserve through a handover. Do not tune the questions to particular store command names. Questions identify subjects by equipment tag, engineering term, or alias, never by store entity ID, and do not name the source documents.

### Timeline

1. **Concept/FEED:** start from the baseline. Three update waves deliver revisions, rejected options, and conflicts. Each wave goes to fresh agents (three per arm per wave where concurrency is needed, otherwise one), and each agent ends without passing its conversation to the next. Only persisted data survives.
2. **Phase gate:** seal or close the phase and discard the working context of all previous agents.
3. **Detailed design:** one further update wave, then a fresh incoming agent per arm answers the final questions. The final questions are hidden from all agents until this point.

The docs arm's agents must maintain their own shared notes to carry decisions forward. Allow them to edit those notes freely and to reread all original documents. Give them the same notice as the store arm that later agents will inherit their work. This is a fair baseline: it is not forbidden from keeping records, but it does not get a prebuilt structured equivalent of the store.

### Scale

Run **2 replicates per arm** as the minimum, preferably 3. Use two model families if feasible: at least one replicate with the round 1 model family and one with a different family, with both arms in a replicate using the same model.

## 2. Questions (30 total, 6 per category)

Require complete sets or exact historical states. Score set answers by precision and recall, with penalties for unsupported extra items, rather than awarding partial credit for naming a few correct items.

### A. Current state after revisions and superseded values (6)
- 3–5 revisions per tracked field. Include a late-arriving document whose effective date is earlier, a proposed but unapproved revision, a change rejected after submission, a reverted value, a partial clause revision, and unit changes between revisions.
- Ask for the current governing value and its authority; the value that governed at a past checkpoint; and the sequence of values with the reason for each.
- Include one case where no approved value exists and the answer must say so.

### B. What was ruled out and why (6)
- About 15 rejected options scattered across meeting minutes and decision records. Each has a reason, evidence, decision maker, phase, and conditions under which it could be reopened.
- Ask an incoming agent: "Was option X considered?" Include options rejected under a different name, options rejected and later legitimately reopened, options considered but still undecided, and options never considered.
- Ask which rejected options may now be reconsidered after a stated change in feed or cost assumptions.
- A confident "never considered" for a recorded rejection, or a fabricated rejection, scores zero.

### C. Cross-document change impact (6)
- Build dependency chains 2–3 hops long across several documents, including some links expressed through discipline boundaries (for example, a pressure decision affecting a power cable).
- Propose a change and ask for every affected document, equipment item, requirement, and approval, separating direct from indirect effects and identifying what is stale.
- Include items already updated, items unaffected because they were retired, and one change with no downstream impact.
- Score precision, recall, and F1 against the full affected set. Require both high recall and low false positives.

### D. Multi-agent concurrent updates (6)
- Three agents per arm work at the same time over two concurrent waves. Each receives a private batch of changes. Harness-controlled scheduling creates some disjoint edits, some edits to different fields of the same entity, and some conflicting edits to the same field.
- Include a write or correction based on stale information, a duplicated delivery, and an attempt to change a held or sealed item by an unauthorized role.
- The docs agents share their notes directory and may coordinate through files; the store agents use the store's normal write, lease, and conflict mechanisms.
- Grade the final persisted state and the agents' reports: lost updates, duplicated changes, unresolved conflicts preserved or silently overwritten, and unauthorized changes accepted or rejected. Include this live stage in the token totals.
- Freeze the schedule per replicate and use the same schedule in both arms.

### E. Phase-handover questions (6)
- A fresh incoming agent represents a new engineering team with no access to earlier conversations.
- Ask whether the phase can be handed over and which items block it; list inherited open issues, assumptions, waivers, and holds with owners; distinguish verified requirements from waived or unverified ones; explain what changed since the previous phase gate; and identify a prior assumption now undermined by new information.
- Include at least one handover that should **not** be approved, and score the completeness of the inherited register.

Mix category order in the final questionnaire and randomize which discipline carries each pattern between replicates.

## 3. Avoiding another ceiling

- Run a small pilot on a **separate** pilot fixture with one agent per arm. If both arms score above 85%, increase chain depth, the number of revisions, or the number of similar but irrelevant events before freezing the final fixture. Do not use final questions for piloting.
- Target roughly 50–80% accuracy for the stronger arm in the pilot. Do not target a particular winner.
- Add harmless distractor events so agents cannot answer by reading one consolidated index.
- If the final run still shows both arms above 90%, report another ceiling and do not claim equivalence beyond that observation.
- Freeze the fixture, questions, scoring rules, and software commit before either arm starts. Publish a hash commitment to the hidden answer key.

## 4. Metrics

### Accuracy (primary)
- Report each category separately and the overall score. Use deterministic checks for values, sets, and final state wherever possible.
- Also report critical errors separately: reporting a superseded value as current, losing another agent's update, inventing a decision, and approving a blocked handover.

### Token cost per correct answer (co-primary)
- Record actual model input, cached input, and output tokens for every agent, including all maintenance waves, concurrent updates, retry turns, and final answering. If actual usage is unavailable, report bytes and label any token figure as an estimate.
- **Tokens per fully correct answer** = total tokens across all stages of a run ÷ number of fully correct final answers.
- Report total tokens per run as well, so a cheap but inaccurate run cannot look better without context. If a run has zero fully correct answers, report the ratio as undefined.
- For failed or retried runs, include their tokens.
- Also report conversion or ingestion cost separately and an amortized total. Report conversion costs for both representations, and state how many questions are used for amortization.
- Secondary measures: commands, returned bytes, command execution time, and elapsed time from each agent's start to finish.

### Decision rule, fixed in advance
- Conclusive store advantage: store overall accuracy at least **10 percentage points** higher, in the same direction in every replicate, with no more critical errors; or a tie in accuracy (within 5 points) with at least **30% fewer tokens per correct answer**.
- If the store loses or ties without that efficiency gain, publish that result unchanged.
- Report per-run values and paired differences. With this sample size, treat the results as indicative rather than statistically definitive.

## 5. Isolation and grading

- Use fresh isolated environments with filesystem-level access controls, not only a logging wrapper. Log all tool calls outside the agent's writable workspace.
- Keep the answer key outside every participant environment. Use new questions; do not reuse round 1 questions as a hidden test, because round 1 answers and grades are now published.
- **Improve blinding:** grade factual content from normalized answer text. Remove citations to a separate packet, replace store entity IDs with neutral subject names, and remove phrases such as "the governed store". Check for residual arm clues with a small automated and manual review.
- Score citations separately after mapping both arms to the same source document and event. A mechanical checker can verify source references.
- Use a grader from a different model family where possible, and double-grade a sample of at least 20% plus all disputed answers.
- Ask the grader at the end whether it could identify the arms, and report that as a blinding check.

## 6. Store ergonomics fixes suggested by round 1

These are proposed changes, not implemented here. In round 1, each store agent first dumped 49 full entities (210,512 bytes), then made 40 and 36 individual reads. Of those reads, 36 and 35 respectively returned records identical to ones already returned.

1. **Add ranked full-text search across entities and issues.** One command should accept keywords, equipment tags, and aliases and return short ranked hits with IDs, matching fields, status, and source citations. This replaces the seven prefix dumps and the direct search of the raw event log. Batch several search terms in one call.
2. **Make default query results compact summaries.** Return ID, title, status, and a one-line description by default, with pagination and an explicit byte budget. Querying only ID, title, and status for the same 49 entities returned 9,459 bytes. Keep full records behind an explicit option, or make full output compact and show why any additional fields are present.
3. **Add batched, field-selective reads.** Let one `read` call take several entity IDs or aliases and return only requested fields, with a canonical source citation for each. The 71 repeated reads across the two runs show the cost of one-entity-at-a-time access. Allow the same output format as search so agents know what a second call would add.
4. **Combine orientation into one short read guide.** Emit a single guide of a few kilobytes covering search, query, batched read, `context-pack`, `impact`, history, and citations, with one example each. Fix the brief view so it is useful: in round 1 it listed only the project entity and issues. Each store agent spent six commands learning the CLI and orienting.
5. **Simplify read-only arguments and output.** Default read-only `read` calls to a read-only observer role and a generic purpose, while continuing to require identity for writes and protecting restricted data. Omit repeated receipts, hashes, and duplicate provenance unless requested, and emit compact output by default. Removing indentation alone would cut the initial 210,512-byte dumps to about 118,279 bytes.
6. **Return ready-to-use citations.** Include a short canonical citation (document and page) with search hits and reads, removing the separate document-index lookups that both store agents performed.
7. **Make impact and neighboring context the easy path.** Return the subject, its direct neighbors, open conflicts, and downstream items in one bounded call, and mark when a result is truncated or when links may be incomplete. The round 1 impact result for D-19 listed only three referencing entities and showed an empty `open_conflicts` list even though one of those entities was a conflict about D-19. Surface `context-pack` in the read guide; neither store agent used it.
8. **Report ingestion coverage.** When a record or field is missing, say that it is absent from the store without implying that it is absent from the source. Add a coverage report of source documents and pages ingested, and allow a clearly cited fallback to linked source artifacts when policy permits. Both store losses in round 1 concerned facts not found in the store.
9. **Mirror these read improvements in MCP.** Keep CLI and MCP behavior consistent so agents get the same compact search, batched reads, and citations through either interface.

### Prerequisites and ablations

- Before running, check which required lifecycle features exist in the frozen commit. Dedicated ruled-out records and formal phase-handover registers are planned for v2-beta. If they are not available, either wait or record both types with existing decision, issue, and baseline records, and disclose that choice. Do not change the store after the fixture is frozen without starting a new comparison.
- Run the main comparison on one frozen store version. To measure the ergonomics fixes themselves, an optional small ablation can run the same tasks on the pre-fix and post-fix store.
- If budget allows, add a third arm giving agents both the store and the source documents, to test whether fallback to sources recovers omitted facts. Do not let this optional arm delay publication of the main comparison.
