# White Rose CCS Cycle 4: P&ID & HMB Ingestion (`v2.0.0-alpha.4`)

Tests whether agent-SoT's domain-neutral core can safely ingest machine-read raster P&IDs (K31) and scanned tabular Heat & Material Balances (K23) via a thin external plugin (`plugins/process_pid.py`).

## Sheets & Tables Covered

- **K31 P&IDs (6 raster sheets, poppler-verified 0 drawing tags in text layer):**
  - p.23 (Fig 5.8, `C001/15/28/99/GD110/0001`) — Camblesforth PIG Receiver
  - p.24 (Fig 5.9, `C001/15/28/99/GD110/0002`) — Camblesforth PIG Launcher
  - p.29 (Fig 5.14, `C001/15/28/99/GD150/0002`) — Barmston CO2 Fine Filters (Year 1)
  - p.47 (Fig 5.32, `C001/15/28/99/GD200/0007`) — Offshore Pipeline Risers (duplicate-tag identity fixture)
  - p.49 (Fig 5.34, `C001/15/28/99/GD200/0009`) — Offshore CO2 Fine Filters
  - p.68 (Fig 5.53, `C001/15/28/99/GD200/0029`) — Offshore Future CO2 Booster Pumps Recycle Cooler
- **K23 HMB (4 tables blind-transcribed from 150 dpi PNGs, 28 streams, 196 cells):**
  - Table 2.6 (Waste Water — `10 0000` uncertain trap)
  - Table 2.7 (Light Fuel Oil — `35 000 t/h` unit plausibility trap)
  - Table 2.12 (SCR — decimal-comma numeric locale + decimal-point composition + mass balance closure)
  - Table 2.14 (Transport & Storage — space thousands vs Note 1 dot, 99.7% vs 99.9% CO2, K31 P/T envelope)

## Headline Results (`cycle4_results.json`)

- **P&ID Scenarios:** 9/9 passed
- **Planned Conflicts Caught:** 6/6 (3.48 m vs 3.84 m; 200 vs 235 barg D-19; `03-EX33002` vs `03-EX330002`; ambiguous `35-HCV-D12`/012; `15C0` vs `1C0` relief outlets; p23↔p24 connector single-flip & double-flip)
- **K23 Cell Accuracy (blind image-only):** 185/196 (94.39%) raw first-pass; **100.0% (104/104) numeric**; 100% qualified/uncertain/missing/multiple; 100% (18/18) quantified compositions (11 diffs were schema/line-wrap formatting only).
- **Human Validation Overlay:** `docs/pid-overlay.html` on `main`.

## Post-Fix Re-Run (P4-1..P4-5 Closed)

Re-ran `run_cycle4.py` against fixed `main` with all temporary workarounds removed:

- **P4-1:** Removed `supersede`/`revise` from `transcriber` (`actions: ["assert"]` only) and removed the Scenario 8 `change_control_violation` workaround—K31 p.49's `200 barg` candidate now stages directly onto baselined `equipment.endurance_filters_fil32003` while preserving governing `235 barg` untouched.
- **P4-2:** Removed the manual `schemas/view-spec.schema.json` patch after `upgrade-schemas`; plugin renderer `process_review_queue` is preserved automatically.
- **P4-3 & P4-4:** Removed legacy `"kind": "sourced"` duplication and top-level `field_provenance` duplication from `plugins/pid_ingest.py` and `run_cycle4.py`; canonical v2 `basis`-only embedded candidate provenance passes `on_write` and `confirm-candidate` cleanly.
- **Result:** **9/9 scenarios passed**, **6/6 known conflicts caught**, **185/196 (94.39%) raw / 100.0% numeric** K23 HMB accuracy.

## Attribution

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). Adapted from the UK Government White Rose CCS FEED KKDs (K31, K23, K24, K29, K05). Only extracted structured facts are committed; no PDFs or third-party logos.
