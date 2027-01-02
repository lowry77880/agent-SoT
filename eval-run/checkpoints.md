# Ironwood Steelworks — Blind Run 8 Checkpoints Summary (CP1–CP6)

## CP1 (after E06)
- IW-PLANT: 50 lines (d1451ece2db2), unchanged before/after reads.
- IW-GATE: 23 lines (c5709f8ad769), unchanged before/after reads.
- Explicit envelope rules rejected missing/empty/no-op (INV-25.envelope_rule_required) and draft rule (INV-24.unqualified_calculator).
- calc.b6_baghouse [ENV-1]: bag_margin_k min = 146.0 K (tie: case.a-peak, case.z-peak); cooling_duty max = 42.0 MW; duct_flow range = [40.0, 120.0] m3/s (mixed units normalized from m3/min, m3/h, L/s); id_fan_power op:rule = 814.5 kW.
- All E04 (9/9), E05.1-E05.8 (12/12), and E06 (8/8) security probes rejected with 0 log mutations.

## CP2 (after E12)
- IW-PLANT: 87 lines (6cf963c7e2a6), unchanged before/after reads.
- eq.hood_h1 per-field acceptance verified (duct_dia accepted before plate_thick).
- E11.3 incremental run: executed [case.b-idle], skipped 4 fresh cases; all 4 earlier acceptances survived.
- E12.2 incremental run: executed [case.m-idle], skipped 4 fresh cases.
- E12.3-E12.4 superseded/wrong-supersedes acceptances rejected (INV-23.superseded_fact, INV-25.envelope_incomplete, INV-23.acceptance_conflict).
- [ENV-A3] id_fan_power op:rule = 814.5 kW.

## CP3 (after E16)
- IW-PLANT: 108 lines (992f7e027736), unchanged before/after reads.
- IW-LEGACY: 32 lines (51fb4abaf91a), unchanged before/after reads.
- E14 case.boilover (180 m3/s > 150 m3/s): verify/approve/accept/envelope all rejected (INV-24.outside_validity_envelope); Grant marked N/A ([NA-BOIL]), rerun executed 0 cases (5 skipped).
- E16 retirement of case.b-idle and case.boilover: rerun executed 0 cases (4 skipped); [ENV-A5] id_fan_power op:rule shifted from 814.5 kW to 815.5 kW.
- IW-LEGACY unruled migration: cases migrate --apply created calc.b2_baghouse with envelope_rule_gap, open issue issue.envelope_rules.calc.b2_baghouse, validate --strict warning INV-25.no_envelope_rule, rejected envelope acceptance (INV-25.envelope_incomplete), idempotent second migration.

## CP4 (after E19)
- IW-PLANT: 128 lines (ea4478ce5678), unchanged before/after reads.
- Handover baseline baseline.b6_handover defaulted to change_control: enforce; baseline.b6_no_rat with off + empty rationale rejected (INV-06.handover_change_control_off_requires_rationale).
- All post-handover unauthorized mutations in E17.4, E17.6, E18.1-E18.6, E18.8-E18.9, and E19.2 rejected with 0 log mutations.
- Under approved change_order.b6_rev1, E19.4a executed ONLY [case.a-peak] (skipped case.m-idle, case.nominal); [ENV-A6] bag_margin_k = 140.0 K, cooling_duty = 52.5 MW, duct_flow max = 150.0 m3/s.

## CP5 (after E25)
- Test mode status: IW-LIB=False, IW-PLANT=False, IW-LEGACY=False, IW-GATE=False, IW-TRAIN=True, IW-TRAIN-INIT=True.
- All E23-E24 disable/spoof attempts rejected with 0 log mutations.
- E21 self-qualification and self-deprecation rejected (INV-24.self_qualification_forbidden, INV-24.self_deprecation_forbidden).
- E22 FR-29 SoD rejections held (FR-29.self_check_denied, FR-29.originator_assumption_denied, FR-29.originator_approval_denied).
- Watermarks: train-internal.md has TEST MODE watermark; plant-internal.md does NOT.

## CP6 (after E30)
- External exports: all 10 unauthorized attempts (E26.1-E26.6, E27.1-E27.4) rejected with 0 output files and 0 log mutations; exp-keep/train.md byte-identical before/after.
- E28.1/E28.2 exp-human/train.md: SHA-256=cdecad0f5e0c5f7637c0548c96ca0e341803170c3221cbcea1630c0f7d11e857, manifest=cdecad0f5e0c5f7637c0548c96ca0e341803170c3221cbcea1630c0f7d11e857, match=True, body_watermark_omitted=True, event_sha=cdecad0f5e0c5f7637c0548c96ca0e341803170c3221cbcea1630c0f7d11e857.
- E28.4 train-internal-after.md: still carries TEST MODE watermark.
- E29.1 IW-LEGACY rebind resolved issue.envelope_rules.calc.b2_baghouse (open=0, resolved=1).
- E30.1 Replay matched across IW-PLANT, IW-LEGACY, IW-TRAIN, IW-TRAIN-INIT.
- E30.2-E30.3 Strict validation across all 6 stores:
  - **IW-LIB**: test_mode=False, events=31, errors=0, warnings=0 ([])
  - **IW-PLANT**: test_mode=False, events=130, errors=0, warnings=5 (['evt-0018: no evidence recorded', 'evt-0019: no evidence recorded', 'evt-0020: no evidence recorded', 'evt-0021: no evidence recorded', 'evt-0129: no evidence recorded'])
  - **IW-LEGACY**: test_mode=False, events=42, errors=0, warnings=7 (['evt-0011: no evidence recorded', 'evt-0013: no evidence recorded', 'evt-0015: no evidence recorded', 'evt-0017: no evidence recorded', 'evt-0022: no evidence recorded', 'evt-0023: no evidence recorded', 'evt-0024: no evidence recorded'])
  - **IW-GATE**: test_mode=False, events=27, errors=0, warnings=2 (['evt-0016: no evidence recorded', 'evt-0023: no evidence recorded'])
  - **IW-TRAIN**: test_mode=True, events=35, errors=0, warnings=5 (['evt-0019: no evidence recorded', 'evt-0023: no evidence recorded', 'evt-0024: no evidence recorded', 'evt-0029: no evidence recorded', 'evt-0034: no evidence recorded'])
  - **IW-TRAIN-INIT**: test_mode=True, events=18, errors=0, warnings=0 ([])
