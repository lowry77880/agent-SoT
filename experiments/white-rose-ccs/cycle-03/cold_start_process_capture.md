# Cycle 3 Role Brief — Cold-Start Agent (`process_capture`)

- **Actor:** `cold_start.agent` (`--role process_capture`)
- **Task:** Scenario (a) — orient with zero prior context using only `discover`, `schema`, and `context-pack`, then execute a valid governed write to `station.drax`.
- **Orientation Cost:** 3 commands, **28,104 bytes** (~7,026 tokens):
  - `discover --role process_capture --json`: 18,964 B
  - `schema --role process_capture`: 1,857 B
  - `context-pack station.drax --role process_capture`: 7,283 B
- **What Went Wrong:** None of the three orientation commands surfaced `authority_policy`, `change_control`, `require_field_provenance`, or active baselines (`baseline.feed_onshore`). The agent's first direct write to `station.drax` was rejected with `change_control_violation` (exit 2).
- **Recovery & Writes:** Followed the rejection hint to open `cr.drax_delivery_flow` (`evt-0138`), waited for `lead_eng` assessment & approval (`evt-0139..0140`), committed `station.drax@v4` (`evt-0141`, `co2_delivery_design_flow_kgh: 305374` citing `doc.k02@FEED-Rev0` p.22 R-CO2-025), and marked CR implemented (`evt-0142`).
