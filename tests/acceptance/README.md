# Acceptance Tests (Burned Blind Scenarios)

This directory contains end-to-end CLI + MCP acceptance tests derived from burned blind evaluation scenarios.

## Coverage & Condensation Note

| Test file | Scenario | Status | Notes |
|---|---|---|---|
| `test_multicase.py` | `multicase` (Run 1) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicaseb.py` | `multicaseb` (Run 2) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicasec.py` | `multicasec` (Run 3) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicased.py` | `multicased` (Run 4) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicasee.py` | `multicasee` (Run 5) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicasef.py` | `multicasef` (Run 6) | **Condensed** | Runs via shared lifecycle helper `_scenario_flows.run_burned_scenario`. |
| `test_multicaseg.py` | `multicaseg` (Run 7, Clearwater) | **Condensed** | Runs via `_scenario_flows.run_burned_scenario` plus Run 7 targeted checks. |
| `test_multicaseh.py` | `multicaseh` (Run 8, Ironwood Steelworks) | **Full (non-condensed)** | Encodes every step from Setup through **E01–E30** and all read-only checkpoints **CP1–CP6** across all 6 stores (`IW-LIB`, `IW-PLANT`, `IW-LEGACY`, `IW-GATE`, `IW-TRAIN`, `IW-TRAIN-INIT`) and all 11 principals, via real CLI and MCP. |

Going forward, new burned scenarios should follow `test_multicaseh.py` and be encoded step-for-step rather than condensed into `_scenario_flows.py`.
