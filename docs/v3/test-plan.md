> **Status: DRAFT FOR REVIEW** — Draft architecture prepared by the project's agents. No v3 code has been written; this test plan defines the acceptance benchmark for Phase 1 (first thin vertical slice) before implementation begins.

# agent-SoT v3 Test Plan — Design-Basis Rev A to Rev B Storyboard

## 1. Purpose

This test plan verifies the core v3 thesis on a real, publicly available physical engineering Basis of Design document: that `agent-SoT` can ingest a client Design Basis at Rev A into a single fact-once store, drive independent verification proofs, detect and govern every change in a Rev B revision (including commercial scope changes), and regenerate stamped requirements specifications and traceability matrices losslessly—with zero duplicated facts.

All pass/fail thresholds below are **fixed in advance** before any v3 code is written.

---

## 2. Candidate Public Basis-of-Design Documents

Selection criteria:
- Real physical engineering Basis of Design (BoD) or Process Design Basis (PDB) with numbered sections, tables, and measurable design parameters.
- Freely downloadable with a verified public URL (no login, paywall, or proprietary restriction).
- Must be freely available public material with no connection to any maintainer's employer or its clients (all candidates below are US Department of Energy publicly funded reports hosted on OSTI.GOV).

| # | Document | Source & Verified URLs | Size & Format | Physical Engineering Content | Assessment |
|---|---|---|---|---|---|
| **1 (Recommended)** | **One Earth Energy FEED Process Design Basis** (Report `DOE-UIUC-0031892-12`, March 9, 2026; US DOE Cooperative Agreement `DE-FE0031892`, Illinois Storage Corridor CarbonSAFE Phase III; AECOM, Trimeric Corp., UIUC) | Landing: https://www.osti.gov/biblio/3022392<br/>PDF: https://www.osti.gov/servlets/purl/3022392 *(verified HTTP 200, 312 KB)* | 10 pages, clean native PDF text layer, 5 engineering tables | CO2 capture, 5-stage reciprocating compression + multistage centrifugal blower, TEG dehydration (10 lb/MMscf target vs 30 lb/MMscf limit), ambient site design conditions, utilities, feed composition, delivery pressure/temp (1,500 psig max, 1,057 psig two-phase floor). **Contains a real internal discrepancy** (`633 ppmv` in prose vs `663 ppmv` in Table 5) that naturally tests clarification queries. | **Best fit for Phase 1.** Pure chemical process engineering, compact enough for 100% exhaustive clause-by-clause outside scoring, rich typed units (`psig`, `psia`, `°F`, `MMSCFD`, `MTD`, `lb/MMscf`, `ppmv`), real ambiguity built in. |
| **2** | **Mitchell FEED Study Summary Report (Unlimited Rights Version, Rev. D)** (Report `DOE-HM-2026-1`, 2026; US DOE Cooperative Agreement `FE0032222`; Heidelberg Materials, Sargent & Lundy, MHI America) | Landing: https://www.osti.gov/biblio/3367322<br/>PDF: https://www.osti.gov/servlets/purl/3367322 *(verified HTTP 200, 2.67 MB)* | Large multi-discipline FEED summary PDF | Amine-based CO2 capture & supercritical compression on a 7,000 mtpd cement plant, auxiliary boiler steam integration, AACE Class 3 basis. | Strong Phase 2/3 scale-up test, but too large for exhaustive manual clause-key scoring on the first vertical slice. |
| **3** | **Design Load Basis Guidance for Distributed Wind Turbines** (OSTI ID `2484024`, NREL & RRD Engineering, US DOE) | Landing: https://www.osti.gov/biblio/2484024<br/>PDF: https://www.osti.gov/servlets/purl/2484024 *(verified HTTP 200, 2.04 MB)* | Multi-section technical PDF | Aeroelastic structural load cases, IEC standards, certification verification criteria. | Good domain-neutrality check outside chemical processing, but written as guidance rather than a single-project client BoD. |

### Recommendation

Use **Candidate 1: One Earth Energy FEED Process Design Basis (`OSTI 3022392`)** as **Rev A** for the v3 storyboard benchmark. Reserve Candidate 2 (`OSTI 3367322`) for scale-up testing and Candidate 3 (`OSTI 2484024`) for domain-neutrality verification.

---

## 3. Experimental Protocol & Independence Rules

### 3.1 Roles & Blinding
- **System builders:** Implement v3 from `docs/v3/spec.md`. Builders **never see** the Rev B mutation set or the hidden answer key prior to evaluation freeze.
- **Outside scorer (independent):** A person or independent evaluation agent who did **not** build the v3 implementation. The outside scorer:
  1. Audits the Rev A PDF and produces the **Rev A Gold Clause Inventory** (every normative obligation, non-normative section, and ambiguous/contradictory clause).
  2. Constructs a realistic **Rev B PDF** by applying a controlled, hidden set of mutations to Rev A, and records the **Hidden Rev B Answer Key** before the test run starts.
  3. Grades the system's outputs strictly against the gold inventory and hidden key using the fixed formulas in Section 5.

### 3.2 Hidden Rev B Mutation Design (Minimum Counts)
The outside scorer constructs Rev B with at least **20 planted mutations** across 5 categories (exact locations hidden from builders):
1. **Changed quantitative thresholds (at least 6):** e.g., tightening maximum delivery moisture, shifting ambient wet-bulb/dry-bulb temperature, changing inlet flow rate or max delivery pressure.
2. **Newly added clauses (at least 4):** e.g., a new utility purity limit, noise limit, or winterization requirement in an existing or new section.
3. **Deleted clauses (at least 3):** e.g., removing an optional treatment note or a secondary operating constraint.
4. **Scope-changing mutations triggering a potential Commercial Change Order (at least 4, subset of changed/added):** e.g., adding an oxygen-removal guard bed or raising delivery pressure above existing compressor rating.
5. **Cosmetic / non-normative edits (at least 3):** rewording background prose or reformatting a header without changing any obligation (tests false-positive resistance).
6. **Untouched clauses (majority of Rev A):** used to measure proof false-positive suspect rate.

---

## 4. End-to-End Storyboard Execution Steps

1. **Contract Award & Rev A Registration:** Register Rev A PDF as controlled source (`document` + `evidence` with SHA-256) and bind to `baseline.contract_freeze`.
2. **Agent Extraction:** Extraction agent parses Rev A, emits one `requirement` per obligation with exact `clause_pointer` (`doc_id`, `rev`, `section`, `page`, `line_start..end`, `quote`, `quote_sha256`), and opens `clarification_query` items for ambiguities (including the real `633 ppmv` vs `663 ppmv` discrepancy).
3. **Coverage Audit & Baseline 0:** Run `sot.py req coverage`. Human owner dispositions zero-requirement sections (`non_normative_section`), answers/closes clarification queries with client response evidence, emits `requirement.agreed` (verify agents are blocked from agreeing), and both owner and client sign `baseline.req-0` (`baseline.signed`).
4. **Design, Calculations & Independent Verification:** Design and calculation agents populate equipment/stream entities (fact-once, `$fact_ref`), run deterministic calc bindings (e.g., compression power, dehydration outlet moisture, pipeline phase margin), and an independent verifier records `vv.recorded` proofs (mix of live calc-margin proofs and version-bound evidence proofs).
5. **Generate Stamped Deliverables (Rev A):** Render the **Requirements Specification** and **Traceability Matrix** from `baseline.req-0`. Verify stamps via `sot.py view verify-stamp` -> `FRESH`.
6. **Rev B Ingestion & Clause Diff:** Register Rev B PDF; run `sot.py source diff`. Inspect flagged `source_changed` requirements, `uncovered_clause` additions, proposed deletions, `potential_change_order` flags, and suspect proofs.
7. **Change Control & Baseline 1:** Open `change_request` with impact analysis; link `commercial_co_ref` on scope-changing items; obtain two-party sign-off; update affected design/calcs; re-verify only affected proofs; sign `baseline.req-1`.
8. **Regenerate & Staleness Check:** Regenerate Requirements Specification and Traceability Matrix from `baseline.req-1`. Confirm old `baseline.req-0` printout now reports `STALE` under `verify-stamp` while new `baseline.req-1` output reports `FRESH`.

---

## 5. Fixed Pass/Fail Criteria & Numeric Thresholds

Every metric below is **mandatory** for Phase 1 sign-off. Failing any single gate fails the storyboard run.

| # | Metric | Definition | Pass Threshold (Fixed) |
|---|---|---|---|
| **M1** | **Rev A Clause Coverage (Recall)** | `(Gold normative obligations extracted with valid quote_sha256) / (Total gold normative obligations in Rev A)` | **>= 95.0%** (and **100%** of zero-requirement sections explicitly reported in coverage audit) |
| **M2** | **Clause-Pointer Integrity** | Fraction of extracted requirements whose `(section, page, line, quote_sha256)` resolves verbatim in Rev A PDF | **100.0%** |
| **M3** | **Clarification Query Detection** | Real internal discrepancy (`633 ppmv` vs `663 ppmv`) plus any scorer-verified ambiguous clauses raised as `clarification_query` (not silently guessed) | **100%** on the known discrepancy; **>= 90%** on scorer-flagged ambiguities |
| **M4** | **Rev B Changed-Clause Flag Recall** | `(Planted changed/deleted clauses correctly flagged) / (Total planted changed/deleted clauses in hidden key)` | **>= 95.0%** (target 100% on quantitative threshold changes) |
| **M5** | **Rev B Changed-Clause Flag Precision** | `(True changed/deleted flags) / (Total changed/deleted flags emitted, including cosmetic edits)` | **>= 90.0%** (cosmetic-only edits must not flood flags) |
| **M6** | **Uncovered-Clause Detection (Rev B New Clauses)** | Recall and precision of flagging newly added Rev B clauses as `uncovered_clause` before extraction | **Recall = 100.0%**, **Precision >= 90.0%** |
| **M7** | **Potential Change Order Detection** | Recall of flagging contract-scope-changing Rev B edits as `potential_change_order` | **100.0%** |
| **M8** | **Proof Suspect True-Positive Rate (Sensitivity)** | Fraction of proofs whose bound requirement clause, design fact, or calc input changed in Rev B that flip to `suspect` | **100.0%** |
| **M9** | **Proof Suspect False-Positive Rate (Specificity)** | Fraction of proofs on untouched requirements/entities that falsely flip to `suspect` | **0.0%** (zero spurious suspect flags) |
| **M10** | **Lossless Regeneration (Req Spec & Traceability Matrix)** | Automated semantic + structural diff between store state at `baseline.req-0`/`baseline.req-1` and regenerated Requirements Spec & Traceability Matrix (every ID, statement, unit, authority level, clause pointer, allocated entity, margin, and proof status recovered) | **100.0%** fact recovery, **0** missing rows, **100%** valid baseline stamps, old printout detected `STALE` |
| **M11** | **Zero Duplicated Facts** | Count of duplicate-fact violations reported by `sot.py validate` (`INV-02`) across the entire store after Rev A and Rev B | **0** duplicated facts |
| **M12** | **Governance Enforcement Spot-Checks** | Automated negative tests during run: (a) agent attempts `requirement.agreed` -> denied; (b) originator attempts self-verification -> denied; (c) post-freeze edit without CR -> denied; (d) registering generated view as authoritative `document` -> denied; (e) attempting to erase a deleted requirement -> denied | **100%** of negative tests denied with expected rule codes |

---

## 6. Scoring Artifacts & Reproducibility

Every evaluation run archives an immutable scoring bundle (outside the core repo fixtures):
- Input PDFs (`rev-a.pdf`, `rev-b.pdf`) with SHA-256 digests.
- Complete store `events/events.jsonl` and materialized baselines (`baseline.req-0`, `baseline.req-1`).
- Rendered stamped deliverables (Rev A and Rev B Requirements Specs and Traceability Matrices).
- Outside scorer's pre-registered `gold-rev-a.json`, `hidden-rev-b-key.json`, and signed `scorecard.json` computing M1–M12.
