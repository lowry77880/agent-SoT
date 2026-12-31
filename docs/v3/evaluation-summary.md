# v3 Evaluation Summary

agent-SoT v3 Slice 1 (controlled-source registration, requirement extraction, and source-revision diff) was evaluated in three independent blind revision tests using a real public physical engineering design basis with seeded changes. Each test used a fresh revision written by a separate agent with a hidden answer key; detections were recorded before the key was opened.

| Test | Code | Surfaced by tool alone | Silent (never surfaced) | Found by tool plus agent review |
| --- | --- | --- | --- | --- |
| Rev B | first build | 13/16 | 3 | 16/16 |
| Rev C | after first fix round | 11/18 | 7 | 18/18 |
| Rev D | after whole-document diff rework | 20/20 | 0 | 20/20 |

The first two tests showed a design flaw: the diff only watched text that a stored requirement already quoted, so edits elsewhere, including deleted obligations, went silent. The rework registers every clause of a controlled source and compares all of them, so any text change surfaces; changes that touch no requirement must be dispositioned by an agent before a requirements baseline can be set.

Rev D still failed three strict metrics (changed-flag recall 91.7% vs 95% target, precision 84.6% vs 90%, one false proof-suspect flag). The tool classified 17 of 20 changes exactly. Known limits from Rev D:

- Multi-line PDF table rows can be split during parsing, so an equivalent unit conversion in such a row appears as a deletion plus a new clause instead of a unit change on the same requirement.
- Footnotes under tables are parsed as table rows, which disables reword detection for them.
- Removing hedge wording (for example "it is likely that") is surfaced on the right clarification query but classified as a reword rather than a substantive change.

All governance checks passed in Rev D: only a human can agree, delete, or close a clarification query; tombstoned requirements are immutable; generated documents cannot be registered as sources; and the requirements baseline is blocked while uncovered changes remain open.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
