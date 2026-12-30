<!-- live projection: agent_brief | renderer=agent_brief | input_set=quantities-v1 | input_set_hash=f562d45dd777 | derived, not a primary record -->

# Agent brief — quantities-v1

## Entities in quantities-v1 (6)
- `assembly.transfer_pipe` — assembly v2 — Preliminary — High-Pressure Transfer Pipe
- `material.process_gas` — material v1 — Preliminary — Process Gas Sample
- `req.h2o_spec` — requirement v1 — Preliminary — Moisture Specification
- `req.maop_envelope` — requirement v1 — Preliminary — MAOP Pressure Envelope
- `req.min_bore` — requirement v1 — Preliminary — Minimum Pipe Bore
- `system.cooler_hx` — system v1 — Preliminary — Process Cooler HX-101

## Assemblies

### assembly.transfer_pipe — High-Pressure Transfer Pipe
version 2 · status **Preliminary** · admin/admin.agent @ 2026-12-29T18:09:03-06:00

- rationale: Upgrade legacy bare wall_thickness using schema default_unit (mm)

## Effective requirements (layered)

### req.h2o_spec — Moisture Specification
applies to: —
layer order (low → high precedence): regulatory → policy → owner → delivery

### req.maop_envelope — MAOP Pressure Envelope
applies to: —
layer order (low → high precedence): regulatory → policy → owner → delivery

### req.min_bore — Minimum Pipe Bore
applies to: —
layer order (low → high precedence): regulatory → policy → owner → delivery

## Calculation bindings
- `calc.heat_duty` heat_duty@1.0.0 — run_state=complete, freshness=fresh, status=Calculated, input_hash=44136fa355b3

## Open issues
- none
