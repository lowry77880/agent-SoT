# Cycle 3 Role Brief — `offshore_storage`

- **Actor:** `offshore_storage.agent`
- **Events Written:** 1 (`evt-0194`, `conflict.wr27_offshore_venting@v4`), plus 1 governed rejection.
- **Scenarios Covered:**
  - **(c) Authority deny test:** Attempted to supersede HSE-protected `station.plat.reservoir_max_allowable_bhp_barg` (240 -> 260 barg); cleanly blocked by explicit `authority_policy` deny rule (exit 2).
  - **(g) WR-27 governance continuation:** Updated `conflict.wr27_offshore_venting@v4` linking the registered KKD documents (`doc.k03`, `doc.k05`, `doc.k12`, `doc.k24`, `doc.k33`, `doc.k34`, `doc.k37`) and recording `governance_hold_status: "conditional_hse_hold_cycle3"` under `hse_controls`'s conditional approval.
