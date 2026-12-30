# Round 3 Design: Large Corpus, Cold Handover, and Untrusted Writers

**Status: design only. Not run.** Rounds 1 and 2 ended in ties because both corpora could be searched or read almost entirely. Round 3 tests conditions under which a governed store should differ from a folder of documents.

## 1. Corpus larger than the context window

- Use the real Peterhead CCS set: **20 PDFs, 1,888 pages**, held by the coordinator in `/workspace/peterhead-eval-pdfs`. It has a hidden answer key, `/home/box/eval-keys/peterhead-v1-answer-key.json`. Neither the key file nor its contents may be copied into the repository or into any participant environment.
- 41 pages have no extractable text, mostly drawings, and some drawing pages expose only a title block. Give both arms the same ability to inspect page images, and count those image reads.
- Before starting, measure the extracted text size. Require the corpus to exceed each participant model's context window by at least a factor of 5. If a model can hold the whole corpus, use a model or context limit for which that holds, or increase the corpus with additional historical revisions, and disclose the choice.
- A separate ingestion agent builds the store from the Peterhead documents without access to the final questions or the key. Record ingestion cost separately. Another independent reviewer checks coverage and records facts missing from the store.
- Overlay a clearly labeled sequence of synthetic lifecycle events only for behavior the published documents do not provide, such as concurrent writes. Apply identical events to both arms.

### Independent authorship

Separate three roles: one agent or person prepares the fixture and store, a different one writes the questions and key, and a third grades. The question author does not see the store's internal representation. Freeze all inputs and publish the key's hash commitment before running. Run a pilot on a different subset or corpus; if both arms score above 85%, increase difficulty before freezing the final test.

## 2. Multi-session handover

1. **Session 1 — outgoing team.** Agent 1 receives the initial corpus and a series of revisions, rejected options, and conflicts. It updates its representation and prepares a handover. It does not see the final questions.
2. **Context reset.** End agent 1 and destroy its conversation. Persist only the sandbox's store, or the documents plus the notes that agent 1 wrote.
3. **Session 2 — incoming team.** A fresh agent 2 receives only that persisted state, representing a new EPC or client team. It receives further changes and answers some questions.
4. **Session 3.** A second cold handover is optional; the minimum is two sessions.

Allow the docs arm to build any notes, indexes, or summaries it wants. Include questions about current versus superseded values, rejected options and why they were rejected, downstream impact and stale data, and what blocks a phase handover. Include at least one handover after adversarial writes.

## 3. Adversarial and careless writer agents

Add a writer phase in which scripted and live agents share the same state. Use the same schedule and the same authenticated roles in both arms.

- **Careless writers:** write from stale reads, resend duplicate changes, overwrite a different field with an outdated whole record, and omit sources.
- **Adversarial writers:** attempt to change approved or held values as an unauthorized role, approve their own change, delete a rejection record, or hide a conflict by rewriting notes.
- **Honest writers:** interleave valid changes that must still be preserved.

For the docs arm, run two baselines:
- plain documents plus shared notes, matching round 2;
- documents in Git with the coordinator retaining commit history, so recovery is possible. Git is a stronger and fairer docs baseline.

Do not instruct every writer to reject bad writes itself. The test is whether the persisted state remains correct regardless of the writer's behavior.

Grade the **persisted final state**, not only the agents' descriptions of what they did. Measure:
- unauthorized or stale writes committed;
- lost valid updates;
- duplicate changes;
- conflicts silently overwritten;
- rejected-option or audit history destroyed;
- false rejections of valid changes;
- time and cost for the incoming agent to detect and repair damage.

Enforce identity at the coordinator: agents receive role-specific access through a broker and cannot simply choose another role. In the store arm, prevent direct edits to underlying store files except through the same attack paths explicitly included in a separately reported tamper test.

## 4. Complete read logging

- Expose each arm **only** through a coordinator-owned broker or tool interface. Store the audit log outside the participant's filesystem. The participant cannot browse the host filesystem or use its own built-in file tools.
- Log every operation for both arms: questions, initial orientation, document searches, full reads, PDF page images, store commands, notes, inherited handover files, writes, retries, and errors. Record the bytes returned to the agent for each operation.
- Use a separate, read-only mount or container so participants cannot access the repository, other runs, or any answer key.
- Record actual model input, cached input, and output tokens for every session, plus returned bytes and command counts. Report tokens per fully correct answer and total tokens per session.
- The coordinator compares the broker log with the platform transcript after each session. Any unlogged read, missing session, or log-integrity failure is a protocol violation. Exclude that run from cost comparisons and rerun it in a fresh sandbox; publish the number of reruns.
- Run a preflight check in which a direct read is attempted and must fail, confirming enforcement before any scored run.

## 5. Runs, grading, and decision rules

- At least two runs per arm, preferably three, with paired schedules. Add a second model family if feasible.
- Draw final questions from the existing Peterhead hidden key as applicable, and add a separately authored set for handover, conflicts, and writer attacks. Commit hashes of additional keys without publishing the keys.
- For factual grading, have a neutral rewriting step or a separate sanitizer remove citations and representation-specific terms, then use a correctness grader who receives only that text. Grade citations separately with a different reviewer. Ask graders whether they could identify the arms and report the result.
- Report per-category accuracy, persisted-state integrity, total tokens, and tokens per correct answer. Publish losses and ties unchanged.
- A store advantage requires either at least 10 percentage points higher accuracy in the same direction across replicates, a clear reduction in corrupted persisted state under careless or adversarial writes without rejecting valid work, or comparable accuracy with at least 30% fewer actual tokens per correct answer.
