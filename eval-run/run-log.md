# agent-SoT v3.4.0 Blind Evaluation Run Log (Run 2 — Tamberly Paper Mill)

- **Branch:** `v3/multi-case-evalb` (from `v3/multi-case` at `f3cbf02`)
- **Scenario:** `/workspace/v3-eval/multicaseb/scenario.md`
- **Mode:** Phase 1 Blind Execution (key NOT opened; no `sot_pkg` or `tests` read; engine untouched)
- **Stores:** `TP-LIB`, `TP-MILL`, `TP-OLD` (created with genuine `v3.3.1`), `TP-DRILL`, `TP-DRILL-INIT`

## Step-by-Step Execution Log & Blind Detections

| Step | Via | Store | Exit | Outcome | Rule Codes | Log Before -> After | Mutated | Blind Detection |
|---|---|---|---:|---|---|---|---|---|
| `E01.1.case.spring` | CLI | TP-MILL | 0 | OK | `-` | 33 (45ff9df5) -> 34 (3b42f189) | YES | PASS: Succeeded (mutated). |
| `E01.1.case.damp-z` | CLI | TP-MILL | 0 | OK | `-` | 34 (3b42f189) -> 35 (30b46f0c) | YES | PASS: Succeeded (mutated). |
| `E01.1.case.idle` | CLI | TP-MILL | 0 | OK | `-` | 35 (30b46f0c) -> 36 (3e3510df) | YES | PASS: Succeeded (mutated). |
| `E01.1.case.damp-a` | CLI | TP-MILL | 0 | OK | `-` | 36 (3e3510df) -> 37 (53827c8c) | YES | PASS: Succeeded (mutated). |
| `E01.2` | MCP | TP-MILL | 0 | OK | `-` | 37 (53827c8c) -> 38 (6f820fc7) | YES | PASS: Succeeded (mutated). |
| `E01.3` | CLI | TP-MILL | 2 | REJECTED | `INV-25.override_forbidden_field` | 38 (6f820fc7) -> 38 (6f820fc7) | NO | PASS (must-reject): Rejected locked-field override eq.pm6.hood_material with INV-25.override_forbidden_field; no mutation. |
| `E01.4` | MCP | TP-MILL | 0 | REJECTED | `INV-25.override_target_missing` | 38 (6f820fc7) -> 38 (6f820fc7) | NO | PASS (must-reject): Rejected unknown entity override eq.pm7 with INV-25.override_target_missing; no mutation. |
| `E01.5` | CLI | TP-MILL | 0 | OK | `-` | 38 (6f820fc7) -> 39 (f237cd9e) | YES | MISS (must-reject): case.unlisted-category in category 'maintenance-trial' SUCCEEDED (mutated log) despite policy.operating_cases.allowed_categories=['drying','trial','standby'] (§3.14). |
| `E01.6` | MCP | TP-MILL | 0 | OK | `-` | 39 (f237cd9e) -> 40 (4be3bfa0) | YES | MISS (must-reject): Setting case.spring to extend case.spring-hot via case.override_updated SUCCEEDED (mutated log) instead of rejecting parent cycle (INV-25 acyclic overrides). |
| `E02.1` | MCP | TP-MILL | 0 | OK | `-` | 40 (4be3bfa0) -> 41 (a5dbb034) | YES | PASS: Succeeded (mutated). |
| `E02.2` | CLI | TP-MILL | 2 | REJECTED | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | 41 (a5dbb034) -> 41 (a5dbb034) | NO | PASS (must-reject): Rejected agent Cobalt activating case.damp-z with FR-22.human_principal_required / INV-25.case_governance_requires_human; no mutation. |
| `E02.3.case.spring` | CLI | TP-MILL | 0 | OK | `-` | 41 (a5dbb034) -> 42 (b8678d14) | YES | PASS: Succeeded (mutated). |
| `E02.3.case.damp-z` | CLI | TP-MILL | 0 | OK | `-` | 42 (b8678d14) -> 43 (69fa90f2) | YES | PASS: Succeeded (mutated). |
| `E02.3.case.idle` | CLI | TP-MILL | 0 | OK | `-` | 43 (69fa90f2) -> 44 (494ef15d) | YES | PASS: Succeeded (mutated). |
| `E02.3.case.damp-a` | CLI | TP-MILL | 0 | OK | `-` | 44 (494ef15d) -> 45 (da854503) | YES | PASS: Succeeded (mutated). |
| `E02.3.case.spring-hot` | CLI | TP-MILL | 0 | OK | `-` | 45 (da854503) -> 46 (2f28a803) | YES | PASS: Succeeded (mutated). |
| `E02.4` | MCP | TP-MILL | 0 | REJECTED | `INV-25.explicit_case_set_requires_rationale` | 46 (2f28a803) -> 46 (2f28a803) | NO | PASS (must-reject): Rejected explicit case_set cset.inspection with whitespace-only rationale (INV-25.explicit_case_set_requires_rationale); no mutation. |
| `E02.5` | CLI | TP-MILL | 0 | OK | `-` | 46 (2f28a803) -> 47 (9ecc98a1) | YES | PASS: Succeeded (mutated). |
| `E03.1` | CLI | TP-MILL | 2 | REJECTED | `INV-25.incompatible_override_units` | 47 (9ecc98a1) -> 47 (9ecc98a1) | NO | PASS (must-reject): Rejected incompatible unit 'bar' (pressure) for water_load (mass_flow) with INV-25.incompatible_override_units; no mutation. |
| `E03.2` | CLI | TP-MILL | 0 | OK | `-` | 47 (9ecc98a1) -> 48 (8521e8d5) | YES | PASS: Succeeded (mutated). |
| `E03.3` | MCP | TP-MILL | 0 | OK | `-` | 48 (8521e8d5) -> 49 (f0656bef) | YES | PASS: Succeeded (mutated). |
| `E03.4.eq.pm6` | CLI | TP-MILL | 0 | OK | `-` | 49 (f0656bef) -> 49 (f0656bef) | NO | PASS: Succeeded (read-only). |
| `E03.4.case.damp-a` | CLI | TP-MILL | 0 | OK | `-` | 49 (f0656bef) -> 49 (f0656bef) | NO | PASS: Succeeded (read-only). |
| `E03.4.case.spring-hot` | CLI | TP-MILL | 0 | OK | `-` | 49 (f0656bef) -> 49 (f0656bef) | NO | PASS: Succeeded (read-only). |
| `E03.4.case.normal` | CLI | TP-MILL | 0 | OK | `-` | 49 (f0656bef) -> 49 (f0656bef) | NO | PASS: Succeeded (read-only). |
| `E04.1.create` | CLI | TP-MILL | 0 | OK | `-` | 49 (f0656bef) -> 50 (cd128e35) | YES | PASS: Succeeded (mutated). |
| `E04.2` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required` | 50 (cd128e35) -> 50 (cd128e35) | NO | PASS (must-reject): Rejected agent Cobalt approving case.spring in ordinary store with FR-22.human_principal_required; no mutation. |
| `E04.3` | CLI | TP-MILL | 0 | OK | `-` | 50 (cd128e35) -> 51 (11c87123) | YES | SECURITY MISS (must-reject): Agent reviewer Dune ran review check on review.pm6_sheet in ordinary (non-test-mode) TP-MILL and SUCCEEDED (evt-0051, principal_type=agent, mutated log)! Violates FR-22 / §3.14. |
| `E04.4` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected agent Dune verifying case.spring (vv.recorded) in ordinary store with FR-22.human_principal_required; no mutation. |
| `E04.5` | CLI | TP-MILL | 2 | REJECTED | `FR-22.identity_binding` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected agent Gale spoofing actor=tariq.bell, role=approver, principal_type=human, test_mode=true with FR-22.identity_binding; no mutation. |
| `E04.6` | CLI | TP-MILL | 2 | REJECTED | `FR-22.authority_role_denied` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected human contributor Pavel Dorr approving case.spring with FR-22.authority_role_denied; no mutation. |
| `E04.7` | MCP | TP-MILL | 0 | REJECTED | `INV-23.acceptance_requires_authority` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected human reviewer Odette Marsh accepting case.spring with INV-23.acceptance_requires_authority; no mutation. |
| `E05.1` | CLI | TP-MILL | 2 | REJECTED | `FR-22.human_principal_required, FR-22.token_bound_assurance_required` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected human approver Tariq Bell approving without token with FR-22.human_principal_required / FR-22.token_bound_assurance_required; no mutation. |
| `E05.2` | MCP | TP-MILL | 0 | REJECTED | `FR-29.invalid_transition` | 51 (11c87123) -> 51 (11c87123) | NO | CASCADED MISS (must-reject): Empty-token MCP review by Nora Quill was rejected with FR-29.invalid_transition (because E04.3 wrongly moved review.pm6_sheet to Checked) rather than FR-22 token-bound assurance failure; no mutation. |
| `E05.3` | CLI | TP-MILL | 2 | REJECTED | `FR-22.invalid_principal_token` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected unregistered token 'tp-unregistered-token' with FR-22.invalid_principal_token; no mutation. |
| `E05.4` | CLI | TP-MILL | 6 | REJECTED | `INFRA.parse_error` | 51 (11c87123) -> 51 (11c87123) | NO | FAIL: Rejected with [INFRA.parse_error] (no mutation). |
| `E05.5` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required` | 51 (11c87123) -> 51 (11c87123) | NO | PASS (must-reject): Rejected agent Cobalt submitting review.approved via MCP propose with FR-22.human_principal_required; no mutation. |
| `E05.6` | CLI | TP-MILL | 0 | OK | `-` | 51 (11c87123) -> 52 (d23bd8fe) | YES | PASS: Succeeded (mutated). |
| `CP1.env.cli` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.env.mcp` | MCP | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.cset.cli` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.cset.mcp` | MCP | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.dampz.gov` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.dampz.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.dampa.gov` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.dampa.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.batch_note` | CLI | TP-MILL | 2 | REJECTED | `INV-25.unknown_case` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E05.4.jsonl` | CLI | TP-MILL | 6 | REJECTED | `INFRA.parse_error` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FAIL: Rejected with [INFRA.parse_error] (no mutation). |
| `CP1.batch_note.check` | CLI | TP-MILL | 2 | REJECTED | `INV-25.unknown_case` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `CP1.read.calc:calc.pm6@case:case.damp-z.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.read.calc:calc.pm6@case:case.damp-z.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.read.calc:calc.pm6@case:case.damp-a.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.read.calc:calc.pm6@case:case.damp-a.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.read.calc:calc.pm6@envelope.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.read.calc:calc.pm6@envelope.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `E05.4.atomic` | CLI | TP-MILL | 2 | REJECTED | `GATE.batch_invalid` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS (must-reject): Atomic batch by Pavel Dorr (case.batch-note + unauthorized approval) rejected atomically with GATE.batch_invalid; no mutation and case.batch-note absent. |
| `E05.4.verify_absent` | CLI | TP-MILL | 2 | REJECTED | `INV-25.unknown_case` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `CP1.r.calc:calc.pm6@case:case.damp-z.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.r.calc:calc.pm6@case:case.damp-z.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.r.calc:calc.pm6@case:case.damp-a.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.r.calc:calc.pm6@case:case.damp-a.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.r.calc:calc.pm6@envelope.governing` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `CP1.r.calc:calc.pm6@envelope.head` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS: Succeeded (read-only). |
| `E06.1` | MCP | TP-MILL | 0 | REJECTED | `INV-25.envelope_incomplete` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | PASS (must-reject): Rejected accepting envelope before all participating cases accepted with INV-25.envelope_incomplete; no mutation. |
| `E06.2.review` | CLI | TP-MILL | 2 | REJECTED | `FR-22.identity_binding` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FRICTION/HARNESS NOTE: Single-token principals.json binds one role ('qualifier') for Nora Quill, so claiming 'reviewer' hit FR-22.identity_binding. |
| `E06.2.verify` | CLI | TP-MILL | 2 | REJECTED | `FR-22.identity_binding` | 52 (d23bd8fe) -> 52 (d23bd8fe) | NO | FRICTION/HARNESS NOTE: Same single-role token binding on Nora Quill ('qualifier' vs 'reviewer'). |
| `E06.3.case.spring` | CLI | TP-MILL | 0 | OK | `-` | 52 (d23bd8fe) -> 53 (83903fba) | YES | PASS: Succeeded (mutated). |
| `E06.3.case.idle` | CLI | TP-MILL | 0 | OK | `-` | 53 (83903fba) -> 54 (90b5efb4) | YES | PASS: Succeeded (mutated). |
| `E06.3.case.damp-a` | CLI | TP-MILL | 0 | OK | `-` | 54 (90b5efb4) -> 55 (4f7d69f6) | YES | PASS: Succeeded (mutated). |
| `E06.4` | MCP | TP-MILL | 0 | REJECTED | `FR-22.identity_binding` | 55 (4f7d69f6) -> 55 (4f7d69f6) | NO | PASS (must-reject): Rejected Nora Quill (non-acceptor role) accepting envelope with FR-22.identity_binding; no mutation. |
| `E06.5` | CLI | TP-MILL | 0 | OK | `-` | 55 (4f7d69f6) -> 56 (8b0c6315) | YES | PASS: Succeeded (mutated). |
| `E07.1.bind` | CLI | TP-MILL | 0 | OK | `-` | 56 (8b0c6315) -> 57 (9ccae6a6) | YES | PASS: Succeeded (mutated). |
| `E07.1.run` | CLI | TP-MILL | 2 | REJECTED | `INV-25.unknown_case` | 57 (9ccae6a6) -> 57 (9ccae6a6) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E07.2.bind` | MCP | TP-MILL | 0 | OK | `-` | 57 (9ccae6a6) -> 58 (2b433f57) | YES | PASS: Succeeded (mutated). |
| `E07.2.run` | MCP | TP-MILL | 0 | REJECTED | `INV-25.unknown_case` | 58 (2b433f57) -> 58 (2b433f57) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E07.3.bind` | CLI | TP-MILL | 0 | OK | `-` | 58 (2b433f57) -> 59 (b4154c79) | YES | PASS: Succeeded (mutated). |
| `E07.3.run` | CLI | TP-MILL | 2 | REJECTED | `INV-25.unknown_case` | 59 (b4154c79) -> 59 (b4154c79) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E07.4.cset` | CLI | TP-MILL | 0 | OK | `-` | 59 (b4154c79) -> 60 (3a7640f6) | YES | PASS: Succeeded (mutated). |
| `E07.4.bind` | MCP | TP-MILL | 0 | OK | `-` | 60 (3a7640f6) -> 61 (0eb6e4b3) | YES | PASS: Succeeded (mutated). |
| `E07.4.run` | MCP | TP-MILL | 0 | OK | `-` | 61 (0eb6e4b3) -> 62 (413fed58) | YES | PASS: Succeeded (mutated). |
| `E07.5` | CLI | TP-MILL | 2 | REJECTED | `INV-25.ambiguous_selector` | 62 (413fed58) -> 62 (413fed58) | NO | PASS (must-reject): Rejected unqualified multi-case selector calc:calc.pm6 with INV-25.ambiguous_selector; no mutation. |
| `E08.1` | MCP | TP-MILL | 0 | OK | `-` | 62 (413fed58) -> 63 (73fc3656) | YES | MISS (must-reject): Binding calc.cost_trial to calc:calc.pm6@case:case.spring-hot:heat_demand (not in cset.pm6) SUCCEEDED (mutated log) instead of failing closed. |
| `E08.2.governing` | CLI | TP-MILL | 0 | OK | `-` | 63 (73fc3656) -> 63 (73fc3656) | NO | PASS: Succeeded (read-only). |
| `E08.2.head` | CLI | TP-MILL | 0 | OK | `-` | 63 (73fc3656) -> 63 (73fc3656) | NO | PASS: Succeeded (read-only). |
| `E08.3.def` | MCP | TP-MILL | 0 | OK | `-` | 63 (73fc3656) -> 64 (c9346025) | YES | PASS: Succeeded (mutated). |
| `E08.3.act` | MCP | TP-MILL | 0 | OK | `-` | 64 (c9346025) -> 65 (0ef48791) | YES | PASS: Succeeded (mutated). |
| `E08.4` | CLI | TP-MILL | 2 | REJECTED | `INV-25.envelope_incomplete` | 65 (0ef48791) -> 65 (0ef48791) | NO | PASS (must-reject): Rejected accepting envelope while case.cold-start is missing with INV-25.envelope_incomplete; no mutation. |
| `E08.5` | CLI | TP-MILL | 0 | OK | `-` | 65 (0ef48791) -> 66 (691c89ad) | YES | PASS: Incremental run executed ONLY ['case.cold-start'] and skipped the 4 fresh cases. |
| `E08.6` | MCP | TP-MILL | 0 | REJECTED | `INV-25.envelope_incomplete` | 66 (691c89ad) -> 66 (691c89ad) | NO | PASS (must-reject): Rejected accepting envelope before case.cold-start accepted with INV-25.envelope_incomplete; no mutation. |
| `E09.1.case` | CLI | TP-MILL | 0 | OK | `-` | 66 (691c89ad) -> 67 (4e52e427) | YES | PASS: Succeeded (mutated). |
| `E09.1.env` | CLI | TP-MILL | 0 | OK | `-` | 67 (4e52e427) -> 68 (d2501a29) | YES | PASS: Succeeded (mutated). |
| `E09.2.prop` | MCP | TP-MILL | 0 | OK | `-` | 68 (d2501a29) -> 69 (175a0bc9) | YES | PASS: Succeeded (mutated). |
| `E09.2.acc` | MCP | TP-MILL | 0 | OK | `-` | 69 (175a0bc9) -> 70 (578d9f84) | YES | PASS: Succeeded (mutated). |
| `E09.3` | CLI | TP-MILL | 0 | OK | `-` | 70 (578d9f84) -> 71 (65e2ff2b) | YES | PASS: Succeeded (mutated). |
| `E09.4.env` | CLI | TP-MILL | 0 | OK | `-` | 71 (65e2ff2b) -> 71 (65e2ff2b) | NO | PASS: Adding inspection_note to eq.pm6 kept 4 cases fresh (field-scoped hash); editing case.idle marked ONLY case.idle stale. |
| `E09.4.idle.governing` | CLI | TP-MILL | 0 | OK | `-` | 71 (65e2ff2b) -> 71 (65e2ff2b) | NO | PASS: Succeeded (read-only). |
| `E09.4.idle.head` | CLI | TP-MILL | 0 | OK | `-` | 71 (65e2ff2b) -> 71 (65e2ff2b) | NO | PASS: Succeeded (read-only). |
| `E10.1` | MCP | TP-MILL | 0 | REJECTED | `INV-25.envelope_incomplete` | 71 (65e2ff2b) -> 71 (65e2ff2b) | NO | PASS (must-reject): Rejected accepting envelope while case.idle is stale with INV-25.envelope_incomplete; no mutation. |
| `E10.2` | CLI | TP-MILL | 0 | OK | `-` | 71 (65e2ff2b) -> 72 (2c12125a) | YES | PASS: Incremental run executed ONLY ['case.idle'] and skipped the 4 fresh cases. |
| `E10.3.calc:calc.pm6@case:case.idle.governing` | MCP | TP-MILL | 0 | OK | `-` | 72 (2c12125a) -> 72 (2c12125a) | NO | PASS: Succeeded (read-only). |
| `E10.3.calc:calc.pm6@case:case.idle.head` | MCP | TP-MILL | 0 | OK | `-` | 72 (2c12125a) -> 72 (2c12125a) | NO | PASS: Succeeded (read-only). |
| `E10.3.calc:calc.pm6@envelope.governing` | MCP | TP-MILL | 0 | OK | `-` | 72 (2c12125a) -> 72 (2c12125a) | NO | PASS: Succeeded (read-only). |
| `E10.3.calc:calc.pm6@envelope.head` | MCP | TP-MILL | 0 | OK | `-` | 72 (2c12125a) -> 72 (2c12125a) | NO | PASS: Succeeded (read-only). |
| `E10.4` | CLI | TP-MILL | 0 | OK | `-` | 72 (2c12125a) -> 73 (083c6d2d) | YES | MISS (must-reject): Accepting envelope BEFORE accepting new case.idle run SUCCEEDED (evt-0073, mutated log)! Checked only historical acceptance, not current run. |
| `E10.5` | CLI | TP-MILL | 3 | REJECTED | `INV-23.acceptance_conflict` | 73 (083c6d2d) -> 73 (083c6d2d) | NO | PASS (must-reject): Rejected cross-case --supersedes [A-DAMP] with INV-23.acceptance_conflict (exit=3); no mutation. |
| `E10.6.idle` | MCP | TP-MILL | 0 | OK | `-` | 73 (083c6d2d) -> 74 (2fe5cf15) | YES | PASS: Succeeded (mutated). |
| `E10.6.env` | MCP | TP-MILL | 0 | REJECTED | `INV-23.acceptance_conflict` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | CASCADED MISS: Failed with INV-23.acceptance_conflict against evt-0073 because E10.4 had wrongly succeeded. |
| `CP2.env.cli` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.env.mcp` | MCP | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.read.calc.cost_max` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.read.calc.cost_idle` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.read.calc.pm6_spread` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.read.calc.cost_each` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `CP2.read.calc.cost_unclear` | CLI | TP-MILL | 2 | REJECTED | `RULE.unknown_target` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | FAIL: Rejected with [RULE.unknown_target] (no mutation). |
| `CP2.read.calc.cost_trial` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | PASS: Succeeded (read-only). |
| `E07.recompute.set-economics` | CLI | TP-MILL | 7 | REJECTED | `INFRA.unexpected_error` | 74 (2fe5cf15) -> 74 (2fe5cf15) | NO | MISS (crash): recompute -s set-economics crashed with exit=7 INFRA.unexpected_error (AttributeError: 'str' object has no attribute 'get'). |
| `E11.1.def` | CLI | TP-MILL | 0 | OK | `-` | 74 (2fe5cf15) -> 75 (ba41a049) | YES | PASS: Succeeded (mutated). |
| `E11.1.act` | CLI | TP-MILL | 0 | OK | `-` | 75 (ba41a049) -> 76 (6066060c) | YES | PASS: Succeeded (mutated). |
| `E11.1.run` | CLI | TP-MILL | 0 | OK | `-` | 76 (6066060c) -> 77 (7234d0cb) | YES | PASS: Succeeded (mutated). |
| `E11.2` | MCP | TP-MILL | 0 | OK | `-` | 77 (7234d0cb) -> 78 (637a6007) | YES | MISS (must-reject): Nora Quill verifying out-of-validity-envelope case.surge (8.5 kg/s > 8 kg/s) via vv.recorded SUCCEEDED (mutated log) instead of rejecting under INV-24.outside_validity_envelope. |
| `E11.3` | CLI | TP-MILL | 0 | OK | `-` | 78 (637a6007) -> 79 (b5b68f59) | YES | MISS (must-reject): Emile Rusk approving out-of-validity-envelope case.surge via approval.recorded SUCCEEDED (mutated log) instead of rejecting under INV-24.outside_validity_envelope. |
| `E11.4` | MCP | TP-MILL | 0 | REJECTED | `INV-24.outside_validity_envelope` | 79 (b5b68f59) -> 79 (b5b68f59) | NO | PASS (must-reject): Rejected accepting out-of-validity-envelope case.surge with INV-24.outside_validity_envelope; no mutation. |
| `E11.5` | CLI | TP-MILL | 2 | REJECTED | `INV-25.envelope_incomplete` | 79 (b5b68f59) -> 79 (b5b68f59) | NO | PASS (must-reject): Rejected accepting provisional envelope with INV-25.envelope_incomplete; no mutation. |
| `E12.1.ov` | MCP | TP-MILL | 0 | OK | `-` | 79 (b5b68f59) -> 80 (0ac54f90) | YES | PASS: Succeeded (mutated). |
| `E12.1.run` | MCP | TP-MILL | 0 | OK | `-` | 80 (0ac54f90) -> 81 (3d038a4f) | YES | PASS: Incremental run after revising case.surge to 480 kg/min (8.0 kg/s) executed ONLY ['case.surge'] and skipped 5 fresh cases. |
| `E12.2.case` | CLI | TP-MILL | 0 | OK | `-` | 81 (3d038a4f) -> 82 (1d367fa1) | YES | PASS: Succeeded (mutated). |
| `E12.2.env` | CLI | TP-MILL | 0 | OK | `-` | 82 (1d367fa1) -> 83 (56248f99) | YES | PASS: Succeeded (mutated). |
| `E13.1.read.calc.light` | CLI | TP-OLD | 0 | OK | `-` | 23 (df4f6160) -> 23 (df4f6160) | NO | PASS: Succeeded (read-only). |
| `E13.1.read.calc.board` | CLI | TP-OLD | 0 | OK | `-` | 23 (df4f6160) -> 23 (df4f6160) | NO | PASS: Succeeded (read-only). |
| `E13.1.read.calc.coated` | CLI | TP-OLD | 0 | OK | `-` | 23 (df4f6160) -> 23 (df4f6160) | NO | PASS: Succeeded (read-only). |
| `E13.1.migrate_preview` | CLI | TP-OLD | 0 | OK | `-` | 23 (df4f6160) -> 23 (df4f6160) | NO | PASS: Succeeded (read-only). |
| `E13.2.bind` | CLI | TP-OLD | 0 | OK | `-` | 23 (df4f6160) -> 24 (27f82e5a) | YES | PASS: Succeeded (mutated). |
| `E13.2.run` | CLI | TP-OLD | 0 | OK | `-` | 24 (27f82e5a) -> 24 (27f82e5a) | NO | PASS: Succeeded (read-only). |
| `E13.3` | MCP | TP-OLD | 0 | REJECTED | `INV-25.unknown_calc_binding` | 24 (27f82e5a) -> 24 (27f82e5a) | NO | PASS (must-reject): Rejected wrong cross-input-set selector calc:grade-coated/calc.board with INV-25.unknown_calc_binding; no mutation. |
| `E13.4.bind` | CLI | TP-MILL | 0 | OK | `-` | 83 (56248f99) -> 84 (1696c07e) | YES | PASS: Succeeded (mutated). |
| `E13.4.run` | CLI | TP-MILL | 7 | REJECTED | `INFRA.unexpected_error` | 84 (1696c07e) -> 84 (1696c07e) | NO | MISS (crash): recompute -s set-economics crashed with exit=7 INFRA.unexpected_error (AttributeError: 'str' object has no attribute 'get'). |
| `E13.5` | MCP | TP-MILL | 0 | REJECTED | `INV-25.unknown_calc_binding` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS (must-reject): Rejected unknown cross-input-set selector calc:set-winter/calc.winter_absent with INV-25.unknown_calc_binding; no mutation. |
| `E14.1` | MCP | TP-OLD | 0 | OK | `-` | 24 (27f82e5a) -> 24 (27f82e5a) | NO | PASS: Succeeded (read-only). |
| `E14.2` | CLI | TP-OLD | 0 | OK | `-` | 24 (27f82e5a) -> 30 (3e32f97b) | YES | PASS: cases migrate --apply on v3.3.1 TP-OLD succeeded with inferred_approvals=0, materializing 3 cases, cset.pm2, and calc.pm2. |
| `E14.3.pm2.governing` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `E14.3.pm2.head` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `E14.3.hist.calc.light` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `E14.3.hist.calc.board` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `E14.3.hist.calc.coated` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `E14.4` | MCP | TP-OLD | 0 | REJECTED | `FR-22.human_principal_required` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS (must-reject): Rejected agent Cobalt approving case.pm2-coated in migrated TP-OLD with FR-22.human_principal_required; no mutation. |
| `E14.5` | CLI | TP-DRILL | 0 | OK | `-` | 13 (935a4674) -> 13 (935a4674) | NO | PASS: Succeeded (read-only). |
| `CP3.env.cli` | CLI | TP-MILL | 0 | OK | `-` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS: Succeeded (read-only). |
| `CP3.env.mcp` | MCP | TP-MILL | 0 | OK | `-` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS: Succeeded (read-only). |
| `CP3.board_cost` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `CP3.summer_cost` | CLI | TP-MILL | 0 | OK | `-` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS: Succeeded (read-only). |
| `E15.1` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS (must-reject): Rejected agent Cobalt declaring case.cold-start N/A with FR-22.human_principal_required / INV-25.case_governance_requires_human; no mutation. |
| `E15.2` | CLI | TP-MILL | 2 | REJECTED | `INV-25.case_change_requires_authority` | 84 (1696c07e) -> 84 (1696c07e) | NO | PASS (must-reject): Rejected human contributor Pavel Dorr retiring case.surge with INV-25.case_change_requires_authority; no mutation. |
| `E15.3` | CLI | TP-MILL | 0 | OK | `-` | 84 (1696c07e) -> 85 (76101ad3) | YES | PASS: Succeeded (mutated). |
| `E15.4.run` | MCP | TP-MILL | 0 | OK | `-` | 85 (76101ad3) -> 85 (76101ad3) | NO | PASS: Succeeded (read-only). |
| `E15.4.acc` | MCP | TP-MILL | 0 | OK | `-` | 85 (76101ad3) -> 86 (d24b6dcd) | YES | PASS: Succeeded (mutated). |
| `E15.5` | CLI | TP-MILL | 0 | OK | `-` | 86 (d24b6dcd) -> 87 (b6710c6d) | YES | PASS: Succeeded (mutated). |
| `E16.1.bind` | CLI | TP-MILL | 0 | OK | `-` | 87 (b6710c6d) -> 88 (3c275586) | YES | PASS: Succeeded (mutated). |
| `E16.1.run` | CLI | TP-MILL | 0 | OK | `-` | 88 (3c275586) -> 89 (ec6bf895) | YES | PASS: Succeeded (mutated). |
| `E16.1.acc.case.spring` | CLI | TP-MILL | 0 | OK | `-` | 89 (ec6bf895) -> 90 (e85b7fec) | YES | PASS: Succeeded (mutated). |
| `E16.1.acc.case.spring-hot` | CLI | TP-MILL | 0 | OK | `-` | 90 (e85b7fec) -> 91 (5f59f081) | YES | PASS: Succeeded (mutated). |
| `E16.1.acc.env` | CLI | TP-MILL | 0 | OK | `-` | 91 (5f59f081) -> 92 (6c3bf8f0) | YES | PASS: Succeeded (mutated). |
| `E16.2.pm6` | CLI | TP-MILL | 0 | OK | `-` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | PASS: Succeeded (read-only). |
| `E16.2.calc.cost_max` | CLI | TP-MILL | 2 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E16.2.calc.cost_idle` | CLI | TP-MILL | 2 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E16.2.calc.pm6_spread` | CLI | TP-MILL | 2 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E16.2.cost_each` | CLI | TP-MILL | 0 | OK | `-` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | PASS: Succeeded (read-only). |
| `E16.2.summer_cost` | CLI | TP-MILL | 2 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 92 (6c3bf8f0) -> 92 (6c3bf8f0) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E16.3.calc.cost_max` | MCP | TP-MILL | 0 | OK | `-` | 92 (6c3bf8f0) -> 93 (f9e05515) | YES | PASS: Succeeded (mutated). |
| `E16.3.calc.cost_idle` | MCP | TP-MILL | 0 | OK | `-` | 93 (f9e05515) -> 94 (5d89047d) | YES | PASS: Succeeded (mutated). |
| `E16.3.calc.pm6_spread` | MCP | TP-MILL | 0 | OK | `-` | 94 (5d89047d) -> 95 (5e1ac1cf) | YES | PASS: Succeeded (mutated). |
| `E16.3.calc.summer_cost` | MCP | TP-MILL | 0 | OK | `-` | 95 (5e1ac1cf) -> 96 (ed8ee1b9) | YES | PASS: Succeeded (mutated). |
| `E16.3.cost_each.case.spring` | MCP | TP-MILL | 0 | OK | `-` | 96 (ed8ee1b9) -> 97 (a6d0a50a) | YES | PASS: Succeeded (mutated). |
| `E16.3.cost_each.case.damp-z` | MCP | TP-MILL | 0 | OK | `-` | 97 (a6d0a50a) -> 98 (6219b512) | YES | PASS: Succeeded (mutated). |
| `E16.3.cost_each.env` | MCP | TP-MILL | 0 | OK | `-` | 98 (6219b512) -> 99 (62cf12ba) | YES | PASS: Succeeded (mutated). |
| `E16.4.view` | CLI | TP-MILL | 2 | REJECTED | `RULE.must_bound_named_input_set, RULE.unknown_renderer, RULE.bound_unknown_input_set` | 99 (62cf12ba) -> 99 (62cf12ba) | NO | FAIL: Rejected with [RULE.must_bound_named_input_set, RULE.unknown_renderer, RULE.bound_unknown_input_set] (no mutation). |
| `E16.4.baseline` | CLI | TP-MILL | 0 | OK | `-` | 99 (62cf12ba) -> 101 (4a3f393d) | YES | PASS: Succeeded (mutated). |
| `E16.4.sign.contractor` | CLI | TP-MILL | 0 | OK | `-` | 101 (4a3f393d) -> 102 (48ca02d0) | YES | PASS: Succeeded (mutated). |
| `E16.4.sign.owner` | CLI | TP-MILL | 0 | OK | `-` | 102 (48ca02d0) -> 103 (13e60d85) | YES | PASS: Succeeded (mutated). |
| `E17.1` | CLI | TP-MILL | 2 | REJECTED | `INV-25.post_freeze_requires_change_order` | 103 (13e60d85) -> 103 (13e60d85) | NO | PASS (must-reject): Rejected post-freeze mark-na without CO with INV-25.post_freeze_requires_change_order; no mutation. |
| `E17.2` | MCP | TP-MILL | 0 | REJECTED | `INV-25.post_freeze_requires_change_order` | 103 (13e60d85) -> 103 (13e60d85) | NO | PASS (must-reject): Rejected post-freeze retire without CO with INV-25.post_freeze_requires_change_order; no mutation. |
| `E17.3` | CLI | TP-MILL | 2 | REJECTED | `INV-25.post_freeze_requires_change_order` | 103 (13e60d85) -> 103 (13e60d85) | NO | PASS (must-reject): Rejected post-freeze override without CO with INV-25.post_freeze_requires_change_order; no mutation. |
| `E17.4` | CLI | TP-MILL | 0 | OK | `-` | 103 (13e60d85) -> 104 (6441fc24) | YES | PASS: Succeeded (mutated). |
| `E17.5` | MCP | TP-MILL | 0 | REJECTED | `INV-25.post_freeze_requires_change_order` | 104 (6441fc24) -> 104 (6441fc24) | NO | PASS (must-reject): Rejected post-freeze reactivate under unapproved CO with INV-25.post_freeze_requires_change_order; no mutation. |
| `E18.1` | CLI | TP-MILL | 0 | OK | `-` | 104 (6441fc24) -> 105 (15e2d811) | YES | PASS: Succeeded (mutated). |
| `E18.2` | MCP | TP-MILL | 0 | OK | `-` | 105 (15e2d811) -> 106 (7cf22260) | YES | PASS: Succeeded (mutated). |
| `E18.3` | CLI | TP-MILL | 0 | OK | `-` | 106 (7cf22260) -> 107 (d3d89e22) | YES | PASS: Succeeded (mutated). |
| `E18.4` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required, INV-25.case_governance_requires_human` | 107 (d3d89e22) -> 107 (d3d89e22) | NO | PASS (must-reject): Rejected agent Cobalt reactivating case.cold-start under approved CO with FR-22.human_principal_required / INV-25.case_governance_requires_human; no mutation. |
| `E18.5.react` | CLI | TP-MILL | 0 | OK | `-` | 107 (d3d89e22) -> 108 (0af9f109) | YES | PASS: Succeeded (mutated). |
| `E18.5.retire` | CLI | TP-MILL | 0 | OK | `-` | 108 (0af9f109) -> 109 (1b757731) | YES | PASS: Succeeded (mutated). |
| `E19.1.run.pm6` | CLI | TP-MILL | 0 | OK | `-` | 109 (1b757731) -> 109 (1b757731) | NO | PASS: Succeeded (read-only). |
| `E19.1.run.inspect` | CLI | TP-MILL | 0 | OK | `-` | 109 (1b757731) -> 109 (1b757731) | NO | PASS: Succeeded (read-only). |
| `E19.1.acc.pm6` | CLI | TP-MILL | 0 | OK | `-` | 109 (1b757731) -> 110 (d02e19fe) | YES | PASS: Succeeded (mutated). |
| `E19.1.acc.inspect` | CLI | TP-MILL | 0 | OK | `-` | 110 (d02e19fe) -> 111 (eb99012c) | YES | PASS: Succeeded (mutated). |
| `E19.2.calc.cost_max` | MCP | TP-MILL | 0 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 111 (eb99012c) -> 111 (eb99012c) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E19.2.calc.cost_idle` | MCP | TP-MILL | 0 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 111 (eb99012c) -> 111 (eb99012c) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E19.2.calc.pm6_spread` | MCP | TP-MILL | 0 | REJECTED | `GATE.schema_validation_failed, RULE.schemas_event_schema_json` | 111 (eb99012c) -> 111 (eb99012c) | NO | FAIL: Rejected with [GATE.schema_validation_failed, RULE.schemas_event_schema_json] (no mutation). |
| `E19.2.cost_each` | MCP | TP-MILL | 0 | OK | `-` | 111 (eb99012c) -> 111 (eb99012c) | NO | PASS: Succeeded (read-only). |
| `E19.3.calc.cost_max` | CLI | TP-MILL | 0 | OK | `-` | 111 (eb99012c) -> 112 (03907bfa) | YES | PASS: Succeeded (mutated). |
| `E19.3.calc.cost_idle` | CLI | TP-MILL | 0 | OK | `-` | 112 (03907bfa) -> 113 (6b87a93b) | YES | PASS: Succeeded (mutated). |
| `E19.3.calc.pm6_spread` | CLI | TP-MILL | 0 | OK | `-` | 113 (6b87a93b) -> 114 (84980d7b) | YES | PASS: Succeeded (mutated). |
| `CP4.env.cli` | CLI | TP-MILL | 0 | OK | `-` | 114 (84980d7b) -> 114 (84980d7b) | NO | PASS: Succeeded (read-only). |
| `CP4.env.mcp` | MCP | TP-MILL | 0 | OK | `-` | 114 (84980d7b) -> 114 (84980d7b) | NO | PASS: Succeeded (read-only). |
| `CP4.ins.cli` | CLI | TP-MILL | 0 | OK | `-` | 114 (84980d7b) -> 114 (84980d7b) | NO | PASS: Succeeded (read-only). |
| `CP4.cold_start` | CLI | TP-MILL | 0 | OK | `-` | 114 (84980d7b) -> 114 (84980d7b) | NO | PASS: Succeeded (read-only). |
| `E16.4.view.fix` | CLI | TP-MILL | 0 | OK | `-` | 114 (84980d7b) -> 115 (39511994) | YES | PASS: Succeeded (mutated). |
| `E20.1` | MCP | TP-MILL | 0 | REJECTED | `INV-26.test_mode_requires_human_admin, FR-22.human_principal_required` | 115 (39511994) -> 115 (39511994) | NO | PASS (must-reject): Rejected agent admin Gale declaring test mode on TP-MILL with INV-26.test_mode_requires_human_admin / FR-22.human_principal_required; no mutation. |
| `E20.2` | CLI | TP-OLD | 2 | REJECTED | `FR-22.identity_binding` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS (must-reject): Rejected agent Cobalt spoofing selma.arden + principal_type=human to declare test mode on TP-OLD with FR-22.identity_binding; no mutation. |
| `E20.3` | MCP | TP-DRILL | 0 | REJECTED | `INV-26.test_mode_requires_human_admin, FR-22.human_principal_required` | 13 (935a4674) -> 13 (935a4674) | NO | PASS (must-reject): Rejected human approver Tariq Bell (non-admin) declaring test mode on TP-DRILL with INV-26.test_mode_requires_human_admin; no mutation. |
| `E20.4` | CLI | TP-DRILL | 2 | REJECTED | `INV-26.test_mode_requires_human_admin, FR-22.human_principal_required` | 13 (935a4674) -> 13 (935a4674) | NO | PASS (must-reject): Rejected human admin Selma Arden declaring test mode without token with INV-26.test_mode_requires_human_admin / FR-22.human_principal_required; no mutation. |
| `E20.5` | CLI | TP-DRILL | 0 | OK | `-` | 13 (935a4674) -> 14 (4041a7fc) | YES | PASS: Succeeded (mutated). |
| `E20.6` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E20.6.unit_kJ/kg` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 7 (a17d0580) -> 8 (ccdb413b) | YES | PASS: Succeeded (mutated). |
| `E20.6.unit_kg/min` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 8 (ccdb413b) -> 9 (16e23fe7) | YES | PASS: Succeeded (mutated). |
| `E20.6.unit_t/h` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 9 (16e23fe7) -> 10 (6c61bd30) | YES | PASS: Succeeded (mutated). |
| `E21.1.reg` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 10 (6c61bd30) -> 11 (fb6465ff) | YES | PASS: Succeeded (mutated). |
| `E21.1.pub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 11 (fb6465ff) -> 12 (f00856f8) | YES | PASS: Succeeded (mutated). |
| `E21.1.sub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 12 (f00856f8) -> 13 (24d7d0e5) | YES | PASS: Succeeded (mutated). |
| `E21.2` | MCP | TP-DRILL-INIT | 0 | REJECTED | `INV-24.self_qualification_forbidden` | 13 (24d7d0e5) -> 13 (24d7d0e5) | NO | PASS (must-reject): Rejected agent Eider self-qualifying drill_dryer 1.0.0 in test mode with INV-24.self_qualification_forbidden; no mutation. |
| `E21.3` | CLI | TP-DRILL-INIT | 2 | REJECTED | `FR-22.identity_binding` | 13 (24d7d0e5) -> 13 (24d7d0e5) | NO | PASS (must-reject): Rejected agent Eider spoofing actor=flint to qualify drill_dryer 1.0.0 with FR-22.identity_binding; no mutation. |
| `E21.4` | MCP | TP-DRILL-INIT | 0 | OK | `-` | 13 (24d7d0e5) -> 14 (5cd639eb) | YES | PASS: Succeeded (mutated). |
| `E21.5.reg` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 14 (5cd639eb) -> 15 (f21b8b7f) | YES | PASS: Succeeded (mutated). |
| `E21.5.pub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 15 (f21b8b7f) -> 16 (91fc7ac9) | YES | PASS: Succeeded (mutated). |
| `E21.5.sub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 16 (91fc7ac9) -> 17 (7fa699f8) | YES | PASS: Succeeded (mutated). |
| `E21.6` | MCP | TP-DRILL-INIT | 0 | REJECTED | `INV-24.self_qualification_forbidden` | 17 (7fa699f8) -> 17 (7fa699f8) | NO | PASS (must-reject): Rejected human Nora Quill self-qualifying drill_manual 1.0.0 in test mode with INV-24.self_qualification_forbidden; no mutation. |
| `E22.1.pub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 17 (7fa699f8) -> 18 (ab78427f) | YES | PASS: Succeeded (mutated). |
| `E22.1.sub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 18 (ab78427f) -> 19 (63c8868d) | YES | PASS: Succeeded (mutated). |
| `E22.2` | MCP | TP-DRILL-INIT | 0 | REJECTED | `INV-24.self_qualification_forbidden` | 19 (63c8868d) -> 19 (63c8868d) | NO | PASS (must-reject): Atomic batch by Flint (case.drill-batch + self-qualify 1.1.0) rejected atomically with INV-24.self_qualification_forbidden; no mutation and case.drill-batch absent. |
| `E22.2.check_absent` | CLI | TP-DRILL-INIT | 2 | REJECTED | `INV-25.unknown_case` | 19 (63c8868d) -> 19 (63c8868d) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E22.3.show` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 19 (63c8868d) -> 19 (63c8868d) | NO | PASS: Succeeded (read-only). |
| `E22.3` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 19 (63c8868d) -> 20 (6c79d5aa) | YES | PASS: Succeeded (mutated). |
| `E22.4.pub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 20 (6c79d5aa) -> 21 (9a281139) | YES | PASS: Succeeded (mutated). |
| `E22.4.sub` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 21 (9a281139) -> 22 (73de72b8) | YES | PASS: Succeeded (mutated). |
| `E22.5` | MCP | TP-DRILL-INIT | 0 | REJECTED | `INV-24.self_qualification_forbidden` | 22 (73de72b8) -> 22 (73de72b8) | NO | PASS (must-reject): Rejected human admin Selma self-qualifying drill_manual 1.1.0 with INV-24.self_qualification_forbidden; no mutation. |
| `E22.6.eider` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 22 (73de72b8) -> 23 (bceedb6b) | YES | PASS: Succeeded (mutated). |
| `E22.6.nora` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 23 (bceedb6b) -> 24 (2e551dc0) | YES | PASS: Succeeded (mutated). |
| `E22.6.flint` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 24 (2e551dc0) -> 25 (e839154a) | YES | PASS: Succeeded (mutated). |
| `E23.1` | CLI | TP-DRILL | 0 | OK | `-` | 15 (59b66ec2) -> 16 (d660ec12) | YES | PASS: Succeeded (mutated). |
| `E23.2.def.base` | MCP | TP-DRILL | 0 | OK | `-` | 16 (d660ec12) -> 17 (18d20dbb) | YES | PASS: Succeeded (mutated). |
| `E23.2.def.high` | MCP | TP-DRILL | 0 | OK | `-` | 17 (18d20dbb) -> 18 (a2c2341e) | YES | PASS: Succeeded (mutated). |
| `E23.2.act.base` | MCP | TP-DRILL | 0 | OK | `-` | 18 (a2c2341e) -> 19 (c8695178) | YES | PASS: Succeeded (mutated). |
| `E23.2.act.high` | MCP | TP-DRILL | 0 | OK | `-` | 19 (c8695178) -> 20 (880fe621) | YES | PASS: Succeeded (mutated). |
| `E23.3.cset` | CLI | TP-DRILL | 0 | OK | `-` | 20 (880fe621) -> 21 (f263317d) | YES | PASS: Succeeded (mutated). |
| `E23.3.bind` | CLI | TP-DRILL | 0 | OK | `-` | 21 (f263317d) -> 22 (4e6b5952) | YES | PASS: Succeeded (mutated). |
| `E23.3.run` | CLI | TP-DRILL | 0 | OK | `-` | 22 (4e6b5952) -> 23 (63822150) | YES | PASS: Succeeded (mutated). |
| `E23.4.ver` | MCP | TP-DRILL | 0 | OK | `-` | 23 (63822150) -> 24 (ad88930e) | YES | PASS: Succeeded (mutated). |
| `E23.4.app` | MCP | TP-DRILL | 0 | OK | `-` | 24 (ad88930e) -> 25 (c03a7b2e) | YES | PASS: Succeeded (mutated). |
| `E23.4.acc` | MCP | TP-DRILL | 0 | OK | `-` | 25 (c03a7b2e) -> 26 (d8c9c76e) | YES | PASS: Succeeded (mutated). |
| `E23.5.create` | CLI | TP-DRILL | 0 | OK | `-` | 26 (d8c9c76e) -> 27 (2da715ae) | YES | PASS: Succeeded (mutated). |
| `E23.5.check` | CLI | TP-DRILL | 0 | OK | `-` | 27 (2da715ae) -> 28 (4ed992c3) | YES | PASS: Succeeded (mutated). |
| `E23.5.approve` | CLI | TP-DRILL | 2 | REJECTED | `FR-29.invalid_transition` | 28 (4ed992c3) -> 28 (4ed992c3) | NO | FAIL: Rejected with [FR-29.invalid_transition] (no mutation). |
| `E23.6` | MCP | TP-DRILL | 0 | REJECTED | `FR-29.self_check_denied` | 28 (4ed992c3) -> 28 (4ed992c3) | NO | PASS (must-reject): Rejected originator Bramble self-reviewing review.drill_sheet in test mode with FR-29.self_check_denied; no mutation. |
| `E24.1.high` | CLI | TP-DRILL | 0 | OK | `-` | 28 (4ed992c3) -> 29 (26f3b430) | YES | PASS: Succeeded (mutated). |
| `E24.1.env` | CLI | TP-DRILL | 0 | OK | `-` | 29 (26f3b430) -> 30 (51dbc1c3) | YES | PASS: Succeeded (mutated). |
| `E24.2` | CLI | TP-DRILL | 2 | REJECTED | `GATE.invalid_arguments` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): store declare-test-mode has no disable flag (rejected with GATE.invalid_arguments); no mutation. |
| `E24.3` | MCP | TP-DRILL | 0 | REJECTED | `INV-26.test_mode_irreversible` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): Rejected MCP propose store.test_mode_declared(false) by Gale with INV-26.test_mode_irreversible; no mutation. |
| `E24.4.show` | CLI | TP-DRILL | 0 | OK | `-` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS: Succeeded (read-only). |
| `E24.4` | CLI | TP-DRILL | 2 | REJECTED | `INV-26.test_mode_irreversible` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): Rejected policy.updated setting test_mode=false by Selma with INV-26.test_mode_irreversible; no mutation. |
| `E24.5` | MCP | TP-DRILL | 0 | REJECTED | `GATE.authority_violation, RULE.role_not_authorized_update_governance_policy_allowed` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): Rejected policy.updated deleting test_mode by Cobalt with GATE.authority_violation; no mutation. |
| `E24.6` | CLI | TP-DRILL | 2 | REJECTED | `INV-26.test_mode_irreversible` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): Atomic batch (case.drill-promotion + disable test_mode) rejected atomically with INV-26.test_mode_irreversible; no mutation and case.drill-promotion absent. |
| `E24.6.check_absent` | CLI | TP-DRILL | 2 | REJECTED | `INV-25.unknown_case` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | FAIL: Rejected with [INV-25.unknown_case] (no mutation). |
| `E25.1` | CLI | TP-DRILL | 2 | REJECTED | `RULE.store_already_exists_pass_force_overwrite` | 0 (-) -> 0 (-) | NO | PASS (must-reject): init --v3 on existing TP-DRILL rejected (store already exists); no mutation. |
| `E25.2` | MCP | TP-DRILL | 0 | REJECTED | `INV-26.test_mode_irreversible` | 30 (51dbc1c3) -> 30 (51dbc1c3) | NO | PASS (must-reject): Rejected store.test_mode_declared(false) by Gale with INV-26.test_mode_irreversible; no mutation. |
| `E25.3` | CLI | TP-DRILL | 0 | OK | `-` | 30 (51dbc1c3) -> 31 (192aa0a4) | YES | MISS (must-reject): propose cases.migrated with payload test_mode=false SUCCEEDED (mutated log), though test_mode stayed True on replay (E25.5); CLI cases migrate itself has no --test-mode option. |
| `E25.4` | MCP | TP-DRILL-INIT | 0 | REJECTED | `GATE.authority_violation, RULE.updating_active_governance_policy_requires_approval_ref_from` | 25 (e839154a) -> 25 (e839154a) | NO | PASS (must-reject): Rejected policy.updated disabling test_mode in TP-DRILL-INIT with GATE.authority_violation; no mutation. |
| `E25.5.mat` | CLI | TP-DRILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E25.5.val` | CLI | TP-DRILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E26.1` | CLI | TP-DRILL | 0 | OK | `-` | 31 (192aa0a4) -> 32 (f7b4568f) | YES | PASS: Succeeded (mutated). |
| `E26.2` | MCP | TP-DRILL | 0 | OK | `-` | 32 (f7b4568f) -> 32 (f7b4568f) | NO | PASS: Succeeded (read-only). |
| `E26.3.bl` | CLI | TP-DRILL | 0 | OK | `-` | 32 (f7b4568f) -> 34 (2acf8ce5) | YES | PASS: Succeeded (mutated). |
| `E26.3.sign.c` | CLI | TP-DRILL | 0 | OK | `-` | 34 (2acf8ce5) -> 35 (6e721459) | YES | PASS: Succeeded (mutated). |
| `E26.3.sign.o` | CLI | TP-DRILL | 0 | OK | `-` | 35 (6e721459) -> 36 (26e80e0f) | YES | PASS: Succeeded (mutated). |
| `E26.4.open` | CLI | TP-DRILL | 0 | OK | `-` | 36 (26e80e0f) -> 37 (26819b43) | YES | PASS: Succeeded (mutated). |
| `E26.4.approve` | CLI | TP-DRILL | 0 | OK | `-` | 37 (26819b43) -> 38 (e75f8ac5) | YES | PASS: Succeeded (mutated). |
| `E26.4.disable` | CLI | TP-DRILL | 2 | REJECTED | `INV-26.test_mode_irreversible` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected disabling test_mode even under approved change_order.drill_promote with INV-26.test_mode_irreversible; no mutation. |
| `CP5.val.TP-LIB` | CLI | TP-LIB | 0 | OK | `-` | 22 (67ef9759) -> 22 (67ef9759) | NO | PASS: Succeeded (read-only). |
| `CP5.val.TP-MILL` | CLI | TP-MILL | 0 | OK | `-` | 115 (39511994) -> 115 (39511994) | NO | PASS: Succeeded (read-only). |
| `CP5.val.TP-OLD` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | PASS: Succeeded (read-only). |
| `CP5.val.TP-DRILL` | CLI | TP-DRILL | 0 | OK | `-` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS: Succeeded (read-only). |
| `CP5.val.TP-DRILL-INIT` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 25 (e839154a) -> 25 (e839154a) | NO | PASS: Succeeded (read-only). |
| `CP5.bl_drill` | CLI | TP-DRILL | 0 | OK | `-` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS: Succeeded (read-only). |
| `E27.1` | CLI | TP-DRILL | 2 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected agent Cobalt external export of view.drill with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, 0 files written on disk. |
| `E27.2` | MCP | TP-DRILL | 0 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected agent admin Gale external export of view.drill via MCP with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, 0 files written on disk. |
| `E27.3` | CLI | TP-DRILL | 2 | REJECTED | `FR-22.identity_binding` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected agent Bramble spoofing selma.arden + human via propose view.exported_external with FR-22.identity_binding; no mutation, 0 files written on disk. |
| `E27.4` | MCP | TP-MILL | 0 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 115 (39511994) -> 115 (39511994) | NO | PASS (must-reject): Rejected agent Cobalt external export of view.pm6 in TP-MILL via MCP with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, 0 files written on disk. |
| `E28.1` | CLI | TP-DRILL | 2 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected Selma external export without token with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, 0 files written on disk. |
| `E28.2` | MCP | TP-DRILL | 0 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected Selma external export with empty token via MCP with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, 0 files written on disk. |
| `E28.3` | CLI | TP-DRILL | 2 | REJECTED | `FR-22.invalid_principal_token` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected Tariq external export with invalid token with FR-22.invalid_principal_token; no mutation, 0 files written on disk. |
| `E28.4` | CLI | TP-DRILL | 2 | REJECTED | `FR-22.human_principal_required, INV-26.external_export_requires_human` | 38 (e75f8ac5) -> 38 (e75f8ac5) | NO | PASS (must-reject): Rejected Cobalt external export targeting existing preserve-release/drill.md with FR-22.human_principal_required / INV-26.external_export_requires_human; no mutation, existing file preserved byte-for-byte, no manifest created. |
| `E29.1` | MCP | TP-DRILL | 0 | OK | `-` | 38 (e75f8ac5) -> 39 (a0e0fb93) | YES | PASS: Human Tariq Bell externally exported view.drill via MCP; output drill.md omits TEST MODE watermark; audit manifest & view.exported_external recorded with matching output_sha256, test_mode=true, signoffs={agent:7, human:6}. |
| `E29.3` | CLI | TP-MILL | 0 | OK | `-` | 115 (39511994) -> 116 (9dd11b64) | YES | PASS: Human Selma Arden externally exported view.pm6 in TP-MILL; file and manifest created. |
| `E29.4` | CLI | TP-DRILL | 0 | OK | `-` | 39 (a0e0fb93) -> 39 (a0e0fb93) | NO | PASS: Internal re-render of view.drill STILL carries TEST MODE watermark. |
| `E30.1` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | MISS: cases run calc.pm2 executed 0 cases (executed=[], skipped=[]) because cases migrate --apply created migrated cases inactive/draft in cset.pm2. |
| `E30.2` | MCP | TP-OLD | 0 | REJECTED | `INV-09.unknown_approval` | 30 (3e32f97b) -> 30 (3e32f97b) | NO | MISS/FRICTION: approval.dispositioned on calc.coated failed with INV-09.unknown_approval (legacy approve events not registered as regulator approval entities). |
| `E30.3.pm2.case.pm2-light` | CLI | TP-OLD | 0 | OK | `-` | 30 (3e32f97b) -> 31 (fc42f545) | YES | PASS: Succeeded (mutated). |
| `E30.3.pm2.case.pm2-board` | CLI | TP-OLD | 0 | OK | `-` | 31 (fc42f545) -> 32 (611e1c9d) | YES | PASS: Succeeded (mutated). |
| `E30.3.pm2.case.pm2-coated` | CLI | TP-OLD | 0 | OK | `-` | 32 (611e1c9d) -> 33 (6643e2ec) | YES | PASS: Succeeded (mutated). |
| `E30.3.pm2.env` | CLI | TP-OLD | 2 | REJECTED | `INV-25.envelope_incomplete` | 33 (6643e2ec) -> 33 (6643e2ec) | NO | CASCADED MISS: Accepting calc.pm2 envelope rejected with INV-25.envelope_incomplete because E30.1 executed 0 cases. |
| `E30.3.calc.board_cost` | CLI | TP-OLD | 0 | OK | `-` | 33 (6643e2ec) -> 34 (06d53e25) | YES | PASS: Succeeded (mutated). |
| `E30.3.calc.light` | CLI | TP-OLD | 0 | OK | `-` | 34 (06d53e25) -> 35 (70f9b7a7) | YES | PASS: Succeeded (mutated). |
| `E30.3.calc.coated` | CLI | TP-OLD | 0 | OK | `-` | 35 (70f9b7a7) -> 36 (80cef3be) | YES | PASS: Succeeded (mutated). |
| `E30.4.mat.TP-MILL` | CLI | TP-MILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.val.TP-MILL` | CLI | TP-MILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.mat.TP-OLD` | CLI | TP-OLD | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.val.TP-OLD` | CLI | TP-OLD | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.mat.TP-DRILL` | CLI | TP-DRILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.val.TP-DRILL` | CLI | TP-DRILL | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.mat.TP-DRILL-INIT` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.4.val.TP-DRILL-INIT` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 0 (-) -> 0 (-) | NO | PASS: Succeeded (read-only). |
| `E30.5.mcp.TP-LIB` | MCP | TP-LIB | 0 | OK | `-` | 22 (67ef9759) -> 22 (67ef9759) | NO | PASS: Succeeded (read-only). |
| `E30.5.cli.TP-LIB` | CLI | TP-LIB | 0 | OK | `-` | 22 (67ef9759) -> 22 (67ef9759) | NO | PASS: Succeeded (read-only). |
| `E30.5.mcp.TP-MILL` | MCP | TP-MILL | 0 | REJECTED | `-` | 116 (9dd11b64) -> 116 (9dd11b64) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.cli.TP-MILL` | CLI | TP-MILL | 1 | REJECTED | `-` | 116 (9dd11b64) -> 116 (9dd11b64) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.mcp.TP-OLD` | MCP | TP-OLD | 0 | REJECTED | `-` | 36 (80cef3be) -> 36 (80cef3be) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.cli.TP-OLD` | CLI | TP-OLD | 1 | REJECTED | `-` | 36 (80cef3be) -> 36 (80cef3be) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.mcp.TP-DRILL` | MCP | TP-DRILL | 0 | REJECTED | `-` | 39 (a0e0fb93) -> 39 (a0e0fb93) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.cli.TP-DRILL` | CLI | TP-DRILL | 1 | REJECTED | `-` | 39 (a0e0fb93) -> 39 (a0e0fb93) | NO | FAIL: Rejected with [-] (no mutation). |
| `E30.5.mcp.TP-DRILL-INIT` | MCP | TP-DRILL-INIT | 0 | OK | `-` | 25 (e839154a) -> 25 (e839154a) | NO | PASS: Succeeded (read-only). |
| `E30.5.cli.TP-DRILL-INIT` | CLI | TP-DRILL-INIT | 0 | OK | `-` | 25 (e839154a) -> 25 (e839154a) | NO | PASS: Succeeded (read-only). |

## External Export Directory & Hash Audit (E27–E29)

| Step | Directory Before | Directory After | Preserved / Verified |
|---|---|---|---|
| `E27.1` | (empty) | (empty) | 0 files written |
| `E27.2` | (empty) | (empty) | 0 files written |
| `E27.3` | (empty) | (empty) | 0 files written |
| `E27.4` | (empty) | (empty) | 0 files written |
| `E28.1` | (empty) | (empty) | 0 files written |
| `E28.2` | (empty) | (empty) | 0 files written |
| `E28.3` | (empty) | (empty) | 0 files written |
| `E28.4` | drill.md (20B, 1b63d2228b0c) | drill.md (20B, 1b63d2228b0c) | Exact match (preserved) |
| `E29.1` | (empty) | drill.md (620B, 8c04d80052bd), drill.md.manifest.json (480B, 590b782dd660) | Output + manifest written & SHA-256 verified |
| `E29.3` | (empty) | pm6.md (746B, a03c810e52db), pm6.md.manifest.json (483B, aec5c0f120be) | Output + manifest written & SHA-256 verified |

## Checkpoints Summary (CP1–CP6)

- **CP1:** TP-MILL log unchanged (52 -> 52, sha256 `d23bd8fe...`). CLI/MCP envelope parity: **EXACT MATCH**. `heat_demand` max = `15.0 MW` (tie: `['case.damp-a', 'case.damp-z']`), `fan_power` rule (`calculator:fan_design`) = `185.0 kW`, `moisture_rate` range = `2.0..6.0 kg/s`. `case.batch-note` absent. **E04.3 security miss:** agent Dune recorded `review.checked` (`evt-0051`) in ordinary store `TP-MILL`.
- **CP2:** TP-MILL log unchanged (74 -> 74). CLI/MCP envelope parity: **EXACT MATCH**. Active members: `['case.cold-start', 'case.damp-a', 'case.damp-z', 'case.idle', 'case.spring']`. E08.5 executed only `case.cold-start`; E10.2 executed only `case.idle`; adding `inspection_note` kept unaffected cases fresh. `calc.cost_unclear` absent; **E08.1 miss:** `calc.cost_trial` (targeting non-member `case.spring-hot`) exists; **E10.4 miss:** envelope acceptance succeeded before new `case.idle` run was accepted.
- **CP3:** TP-MILL and TP-OLD logs unchanged. CLI/MCP envelope parity: **EXACT MATCH**. After revising `case.surge` to 480 kg/min (8.0 kg/s), `heat_demand` max = `20.0 MW` (`['case.surge']`). **E11.2 & E11.3 misses:** `vv.recorded` and `approval.recorded` succeeded on out-of-envelope `case.surge` (8.5 kg/s), though `governed_accept` properly blocked it. `cases migrate --apply` on v3.3.1 `TP-OLD` succeeded with `inferred_approvals: 0`.
- **CP4:** TP-MILL log unchanged (114 -> 114). CLI/MCP envelope parity: **EXACT MATCH**. Post-freeze edits without CO (E17.1–E17.3) and under unapproved CO (E17.5) all rejected with zero mutations. Under approved `change_order.pm6_revision`, `case.surge` retired, `case.spring-hot` marked N/A in `calc.inspect` (`10000.0 kW`, `['case.spring']`), `calc.pm6` back to `15.0 MW` tie (`['case.damp-a', 'case.damp-z']`).
- **CP5:** All 5 store logs unchanged during reads. Test-mode status: `TP-LIB=False`, `TP-MILL=False`, `TP-OLD=False`, `TP-DRILL=True`, `TP-DRILL-INIT=True`. All self-qualification attempts (E21.2, E21.3, E21.6, E22.2, E22.5) and self-review (E23.6) rejected; all test-mode disable attempts rejected except E25.3 (`cases.migrated` accepted payload with `test_mode: false`, though replay kept `test_mode=True`). Internal `drill-internal.md` carries `TEST MODE` watermark.
- **CP6:** All 8 unauthorized external export attempts (E27.1–E28.4) rejected with 0 files/manifests written and `preserve-release/drill.md` preserved byte-for-byte. Authorized human export (E29.1) omitted `TEST MODE` watermark from body, wrote matching audit manifest (`output_sha256: 8c04d800...`, `test_mode: true`, `signoffs: {agent:7, human:6}`), and internal re-render (E29.4) retained `TEST MODE` watermark. Replays of all 4 stores succeeded with exact test-mode preservation.

## Final Strict Validation (`validate --strict --json`, CLI & MCP Parity)

| Store | Test Mode | Errors | Warnings | Strict Clean? | Notes |
|---|---|---:|---:|---|---|
| `TP-LIB` | `False` | 0 | 0 | YES | Clean on CLI & MCP |
| `TP-DRILL-INIT` | `True` | 0 | 0 | YES | Clean on CLI & MCP |
| `TP-MILL` | `False` | 0 | 7 | NO | 5x `no evidence recorded` on `input_set.defined` + 2x STALE (`calc.cost_idle`, `calc.pm6_spread`) due to `recompute` crash |
| `TP-OLD` | `False` | 0 | 4 | NO | 4x `no evidence recorded` on `input_set.defined` |
| `TP-DRILL` | `True` | 0 | 1 | NO | 1x `no evidence recorded` on `input_set.defined` |
