# Ideas backlog

Ideas from outside reading, each with a one-line verdict (adopt / test later / not relevant).

- 2026-12-30: Retrieval Layers (arXiv 2612.44477, Agrawal, Izmailov, Goldblum et al.): learned sparse-attention retrieval inside the model. Verdict: test later, only as an ingest/search front end for finding candidate readings in large corpora. Not for the governed record: a learned lookup is not auditable and is tied to one model.
- 2026-12-30: Missing-input register (from @JMureiko, an $800k scope catch where a plan sheet cited a sheet the owner never provided). Verdict: adopt after beta.4. Ingest records every cross-reference as a link; a target missing from the document register becomes an open missing-input item tied to the affected scope. It blocks baseline/Verified like a hold until the document arrives or a human signs it out of scope. Handover lists missing inputs first. Test on Peterhead.
- 2026-12-30: Agent coordination ("how do I get agents to share notes / talk to each other", a recurring X question). Verdict: test after the missing-input feature. Lite profile: same hash-chained log, provenance, candidate vs governing, holds as open questions, handover, and SSE replay, with governance off by default and switchable per record. Test: agents from different tools coordinate only through the store, unaware of each other.
