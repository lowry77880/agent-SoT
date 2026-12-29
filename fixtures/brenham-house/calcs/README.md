# External deterministic calculations

Calculations never live inside the store. Engines (structural sizing, envelope UA,
Manual J-equivalent load calculations, HVAC capacity, electrical loads, cost estimates,
code checks) are pure functions or external tools:

    inputs (JSON selected from one named input set) -> engine@version -> result (JSON)

The store records only the **binding**: input set, engine name/version, input selectors,
`input_set_hash`, `input_hash`, result (inline or pointer), run_state, status, and the
full run history (one `calc.run_recorded` event per run).

Engine contract (proposed): read a JSON input document on stdin, write a JSON result on
stdout, no side effects, deterministic for identical inputs and version.

Placeholder in permit-basis-v0: `calc.envelope_ua_and_manual_j` -> `manual-j-engine@pending`,
run_state `pending_run`, status `Preliminary`.
