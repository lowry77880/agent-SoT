# Ironwood Steelworks — Blind Run 8 Friction Log

- **E01.3b**: Scenario CLI syntax uses --parent, but case define --help uses --extends. Retried once with --extends.
- **E02.1**: Scenario CLI syntax uses --parent, retried once with --extends.
- **E08.5/E08.7**: governed-reads accept for per-case results requires --field result --operating-case <case_id> (not --field case:<case_id>, which accepted silently without satisfying envelope completeness).
- **E09.1b**: cases run on non-case-set binding calc.quench_peak returned exit=2 rules=['INV-25.unknown_case']; retrying with recompute.
- **E17.1**: propose --type view.defined requires -s <input_set> CLI flag (payload.input_set alone failed with RULE.must_bound_named_input_set). Retried with -s set-b6.
