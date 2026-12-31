# v3 Evaluation Summary

agent-SoT v3 was evaluated in two independent blind revision tests using a real public physical engineering design basis with seeded changes. The second test used a fresh revision after fixes from the first test.

| Test | Detected by tool alone | Found by tool plus agent review |
| --- | --- | --- |
| Rev B (first test) | 13/16 | 16/16 |
| Rev C (second test) | 11/18 | 18/18 |

Both tests failed some of the predefined evaluation metrics. In Rev C, one of the 11 changes reported by the tool was classified as a non-substantive rewording. The governance fixes made after the first test were verified in the second test: only a human can delete a requirement, and generated documents cannot be registered as authoritative sources.

Scenario-level test material and detailed evaluation reports are kept in a separate development repository.
