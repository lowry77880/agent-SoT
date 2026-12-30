# agent-SoT Cold-Start Friction Log — Peterhead CCS Testbed

- **Tool version:** `agent-SoT` `v2.0.0-beta.1` (commit `60592fa`)
- **Project ingested:** Shell Peterhead CCS / Goldeneye (20 PDFs, 1,888 pages)
- **Store path:** `experiments/peterhead-ccs/store/`
- **Date:** 2026-12-30

---

## F-01 (High / Bug): `sot.py handover` crashes with `AttributeError` when open issues exist

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store handover --json
  ```
- **Exact error:**
  ```text
  Traceback (most recent call last):
    ...
    File "/workspace/agent-sot-wt-peterhead/sot_pkg/gov_cli.py", line 296, in cmd_handover
      brief = build_handover_brief(st, scope=getattr(a, "scope", None), phase=getattr(a, "phase", None))
    File "/workspace/agent-sot-wt-peterhead/sot_pkg/handover.py", line 174, in build_handover_brief
      for iss in (st.get("issues") or {}).values():
                 ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  AttributeError: 'list' object has no attribute 'values'
  ```
- **Impact:** Any store containing at least one `issue.raised` event (such as cross-document conflicts) cannot generate a phase handover brief via `sot.py handover`.
- **Workaround:** None without modifying core code (out of scope for ingestion).

---

## F-02 (High / Contradictory Docs & Silent Flag Loss): `field_provenance` `kind` vs `basis` breaks `status_flags: ["conflicted"]`

- **What happened:**
  1. Both `python3 sot.py propose --help` and `schemas/entity.schema.json` document `field_provenance` using `"kind": "sourced" | "conflicted" | "assumed" | "derived"`.
  2. Following those docs produces `[info:legacy-provenance]` warnings on every field in `sot.py validate`:
     ```text
     [info:legacy-provenance] spec.co2_export: field_provenance.o2_max: deprecated provenance kind='conflicted' mapped to canonical basis='cited'; prefer 'basis': 'cited'
     ```
  3. Following `validate`'s own advice and writing `{"basis": "cited", "competing": [...]}` causes `sot.py propose` to silently inject `"kind": "sourced"`, which **drops `"conflicted"` from `status_flags` and drops `active_conflict` from `coverage_warnings` on `sot.py read`**!
- **Exact reproduction:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store propose --type entity.revised --subject spec.co2_export \
    --role admin --actor ingest.lead --rationale "Test canonical basis=cited with competing" \
    --evidence document:P01.pdf#p47 --data '{"o2_max":{"v":5,"unit":"ppmv"}}' \
    --field-provenance '{"o2_max":{"basis":"cited","sources":[{"document":"P01","page":47}],"competing":[{"value":"1 ppmv","source":{"document":"P12","page":17}},{"value":"5 ppmv","source":{"document":"P01","page":47}}]}}' --json
  ```
  Result on `sot.py read spec.co2_export`: `"status_flags": []`, `"coverage_warnings": []`.
- **Workaround:** Used canonical `"basis": "cited"` on all non-conflicted fields (0 warnings), and retained `"kind": "conflicted"` + `competing: [...]` on the 7 conflicted fields so `sot.py read` preserves inline `status_flags: ["conflicted"]` and `coverage_warnings: [active_conflict]` (accepting 7 non-blocking `[info:legacy-provenance]` notices in `validate`). Also raised all 7 conflicts as explicit `issue.raised` events.

---

## F-03 (High / Strict Validation Blocked): `maturity set`, `interface add`, and `hold add` lack `--evidence`, breaking `validate --strict`

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store validate --strict --json
  ```
- **Exact output:**
  ```json
  {
    "ok": false,
    "strict": true,
    "errors": [],
    "warnings": [
      "evt-0111: no evidence recorded",
      "... (27 total: 10 maturity set + 6 interface add + 11 hold add)"
    ],
    "blocking_warnings_count": 27
  }
  ```
- **Root cause:** Unlike `propose` (`--evidence`) and `rejected-alt add` (`--evidence-ref`), the v2 governance CLI commands `maturity set`, `interface add`, and `hold add` do not accept any `--evidence` flag and always append events with `evidence: []`.
- **Impact:** Using the tool's own first-class governance commands makes it impossible for a store to pass `sot.py validate --strict`.
- **Workaround:** Embedded exact document/page citations inside `--rationale` / `--reason`; `sot.py validate` (non-strict) and `sot.py verify` both pass with `ok: true` and 0 errors.

---

## F-04 (Medium / Undocumented Ordering Constraint): `interface_boundary` (FR-08) and `hold_item` (FR-25) block metadata-only commands (`maturity set`, `alias add`)

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store maturity set system.power_plant \
    --level feed_complete_hazop --gate HAZID --role reviewer --actor ingest.reviewer \
    --rationale "Record end-of-FEED maturity level"
  ```
- **Exact error:**
  ```text
  error: governance rule violation (log unchanged):
    [FR-08.dual_party_approval_required] interface_boundary 'if.pps_cccc_flue_gas_steam' controls 'system.power_plant'; approved parties=[], missing required approvals from ['SSE_Generation', 'Shell_UK_CCCC']
  ```
- **Impact:** During cold-start ingestion, registering an `interface_boundary` (or `hold_item`) immediately locks the target entity against *all* subsequent writes, including metadata-only operations (`maturity set`, `alias add`) that do not alter interface parameters. Neither `interface add --help` nor `maturity set --help` warns about this.
- **Workaround:** Reordered ingestion strictly as: `propose` -> `context-write` -> `maturity set` -> `alias add` -> `interface add` -> `hold add`.

---

## F-05 (Medium / Surprise Policy Trigger): Tag `"regulatory"` triggers FR-22 human-principal block even when `authority_policy` is `"off"`

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store propose --type entity.created \
    --subject system.metering_allocation --role admin --actor ingest.lead --status Verified \
    --rationale "Ingest custody transfer, EU ETS, and CfD metering design basis" \
    --payload '{"kind":"system","title":"...","tags":["metering","regulatory"],"data":{...}}'
  ```
- **Exact error:**
  ```text
  error: governance rule violation (log unchanged):
    [FR-22.human_principal_required] status transition to 'Verified' for 'system.metering_allocation' requires principal_type='human', got 'agent'
    [FR-22.token_bound_assurance_required] status transition to 'Verified' for 'system.metering_allocation' requires token_bound assurance, got 'self_asserted'
  ```
- **Confusion:** `sot.py discover --json` reported `"governance": {"authority_policy": "off"}`, and 29 prior `--status Verified` writes succeeded with the exact same `self_asserted` agent actor; only the `"regulatory"` tag triggered FR-22.
- **Workaround:** Changed all agent-authored `propose` writes to `--status Preliminary` (more accurate epistemically for cold-start AI ingestion pending human verification).

---

## F-06 (Medium / Missing Built-in Units): `Mt` (mass), `um`/`micron` (length), and currency (`GBP`) absent from `units_builtin.py`

- **Observation:** `sot_pkg/units_builtin.py` includes `Mt/yr` (`mass_flow`) and `t` (`mass`), but omits `Mt` (megatonne, `mass`) needed for cumulative CO2 storage (15 Mt / >30 Mt) and omits `um`/`micron` (`length`) needed for particulate limits (`<5 microns`), plus currency units (`GBP`).
- **Workaround:** Registered `um` (aliases `micron,microns`) and `Mt` (aliases `Mt_CO2,megatonne`) via `sot.py define-unit`. Stored CAPEX values as bare integers with `_gbp_k` field names.

---

## F-07 (Low / CLI Inconsistency): `artifact-coverage show` rejects `--json`

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store artifact-coverage show doc.p06 --json
  ```
- **Exact error:**
  ```text
  sot.py: error: unrecognized arguments: --json
  ```
- **Impact:** Minor CLI surprise since `validate`, `verify`, `discover`, `read`, `handover`, and `resolve` all accept `--json`, whereas `artifact-coverage show` always emits JSON and rejects `--json`.

---

## F-08 (Low / Schema & CLI Asymmetry): `issue.raised` payload fields vs `entity.created`

- **Exact command:**
  ```bash
  python3 sot.py --root experiments/peterhead-ccs/store propose --type issue.raised \
    --subject issue.conflict_o2_spec_1_vs_5ppmv --role admin --actor ingest.lead \
    --data '{"severity":"high","affected_entities":["spec.co2_export"],...}'
  ```
- **Exact error:**
  ```json
  {
    "error": "schema_validation_failed",
    "schema": "schemas/event.schema.json",
    "violations": [
      {"path": "$.payload.affects", "expected": "required field", "got": "missing", "hint": "Add required field 'affects' at $.payload (type: array)"},
      {"path": "$.payload.severity", "expected": "one of ['info', 'warning', 'error', 'blocker']", "got": "'high'", "hint": "Use one of: info, warning, error, blocker"}
    ]
  }
  ```
- **Note:** The structured violation hints made fixing this fast (`sot.py schema --event issue.raised`), though `--data` behaving differently on `issue.raised` vs `entity.created` is a small surprise.

---

## F-09 (Low / Stale Bundled Schema Enums): House-domain roles and requirement layers remain in `schemas/*.schema.json`

- **Observation:** `schemas/entity.schema.json` still enumerates house-specific `provenance.role` values (`architect`, `structural_engineer`, `homeowner`, ...) and `schemas/requirement.schema.json` still enumerates `national_code`/`state_local`/`builder`, whereas `sot.py init` scaffolds domain-neutral `manifest.json` roles (`admin`, `contributor`, `reviewer`, `observer`) and layers (`regulatory`, `policy`, `owner`, `delivery`). Runtime validation follows `manifest.json`, so writes succeeded, but reading the bundled schemas cold is misleading.

---

## Items That Could Not Be Represented Natively

1. **41 image-only scanned PDF pages** (P03 p.35; P04 pp.130, 132, 149–150, 219, 221; P05 pp.6–7, 10–11, 14–17; P06 pp.3–25, 28; P13 p.81; P18 p.45): Honestly recorded as `unparsed_image_only` in `artifact-coverage` so `discover` and `read` emit `coverage_warnings`.
2. **Currency/cost quantities (`GBP`, `£k`, `£/yr`)** as typed dimensional quantities: Stored as bare integers with explicit unit suffixes (`_gbp_k`).
3. **Qualitative engineering requirements** (e.g., `13Cr/S13Cr` CRA metallurgy, "no noxious/corrosive contaminants") as machine-evaluated `requirement.defined` constraints: Captured in requirement rationale/entity text alongside numeric constraints.
4. **Generated phase handover brief (`sot.py handover`)**: Blocked by F-01 (`AttributeError` on open issues).
