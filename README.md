# house-sot (v0)

Agent-optimized, event-sourced source of truth for house design and construction. Start with `ARCHITECTURE.md` and `manifest.json`.

```bash
python3 sot.py discover --role energy_modeler
python3 sot.py read --input-set permit-basis-v0 --role energy_modeler --purpose "manual-j-load-prep"
python3 sot.py view view.agent_brief --role energy_modeler
python3 sot.py validate
python3 sot.py check-stale
python3 sot.py resolve permit-basis-v0
```

The primary record is `events/events.jsonl`. Everything in `entities/`, `input-sets/`, `bindings/`, `views/` and `projections/` is derived from it.
