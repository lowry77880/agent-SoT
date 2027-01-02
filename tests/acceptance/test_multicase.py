"""Acceptance test for burned scenario multicase (Lindenmere Pharmaceutical Water Utilities).

Spec deviations updated to current spec (v3.4 / 935e203):
- Event-family governance: agent contributor is allowed to define/update case_set.
- Explicit envelope rules: missing/empty envelope_rules reject with INV-25.envelope_rule_required
  and unruled legacy migrations record an open gap + validate --strict warning.
- Handover freeze default: --freeze-kind handover defaults change_control to enforce once signed.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticase(unittest.TestCase):
    def test_lindenmere_wfi_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicase",
            domain_title="Lindenmere WFI Heater",
            store_prefix="lm",
            admin_actor="maren.oakes",
            approver_actor="ivo.serrin",
            qualifier_actor="petra.venn",
            reviewer_actor="maren.oakes",
            contractor_actor="bram.holt",
            agent_contrib="lark",
            agent_approver="spruce",
            agent_reviewer="quartz",
            agent_qual_a="pipit",
            agent_qual_b="wren",
            agent_admin="falcon",
            entity_id="eq.wfi_heater",
            entity_title="WFI Heater",
            base_data={"flow": 36.0, "delta_t": 10.0, "material_class": "316L"},
            locked_field="material_class",
            calc_id="calculator:wfi_heating",
            calc_name="wfi_heating",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nflow = float(data['flow']); dt = float(data['delta_t']); duty = flow * 1.2 * dt\nprint(json.dumps({'steam_demand': round(duty * 1.6, 6), 'heat_duty': {'v': round(duty, 6), 'unit': 'kW'}, 'circulation_flow': {'v': round(flow, 6), 'unit': 'm3/h'}, 'daily_energy': {'v': round(duty * 0.024, 6), 'unit': 'MWh'}}))\n",
            calc_validity={"flow": {"min": 18.0, "max": 90.0}, "delta_t": {"min": 5.0, "max": 20.0}},
            calc_ref_case={"id": "r1", "inputs": {"flow": 30.0, "delta_t": 10.0}, "expected": {"heat_duty": 360.0}, "passed": True},
            rule_calc_id="calculator:energy_margin",
            rule_calc_name="energy_margin",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'design_daily_energy': {'v': round(max(values) * 1.1, 6), 'unit': 'MWh'}}))\n",
            rule_calc_validity={"daily_energy": {"min": 0.0, "max": 100.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [10.0, 20.0]}, "expected": {"design_daily_energy": 22.0}, "passed": True},
            rule_field="daily_energy",
            rule_unit="MWh",
            downstream_calc_name="heater_capacity",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="duty_blend",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.z-normal", "normal", {"eq.wfi_heater": {"flow": 30.0, "delta_t": 10.0}}),
                ("case.y-peak", "normal", {"eq.wfi_heater": {"flow": 60.0, "delta_t": 15.0}}),
                ("case.night", "normal", {"eq.wfi_heater": {"flow": 20.0, "delta_t": 8.0}}),
            ],
            extra_case=("case.sip", "normal", {"eq.wfi_heater": {"flow": 40.0, "delta_t": 18.0}}),
            oob_case=("case.oob", "normal", {"eq.wfi_heater": {"flow": 120.0, "delta_t": 10.0}}),
            edit_case_id="case.night",
            edit_overrides={"eq.wfi_heater": {"flow": 25.0, "delta_t": 8.0}},
            retire_case_id="case.y-peak",
            na_case_id="case.night",
            envelope_rules={
                "heat_duty": {"op": "max", "unit": "kW"},
                "circulation_flow": {"op": "range", "unit": "m3/h"},
                "daily_energy": {"op": "rule", "calculator_id": "calculator:energy_margin", "calculator_version": "1.0.0", "unit": "MWh"},
            },
            subset_field="heat_duty",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "heat_duty": (1080.0, ["case.y-peak"]),
                "circulation_flow": ((20.0, 60.0), ["case.night", "case.y-peak"]),
            },
            expected_rule_initial=28.512,
            expected_env_after_edit={"heat_duty": 1080.0},
            expected_rule_after_retire=22.8096,
            evidence_ref="note:LM-WFI-1",
            spec_deviations=[
                "case_set.defined allows agent contributor (event-family governance)",
                "missing envelope_rules rejected with INV-25.envelope_rule_required",
                "handover freeze defaults change_control to enforce",
            ],
            ambiguous_skips=[
                ("E01.multiple_named_aggs", "Ambiguity noted in key: single rule per output field"),
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
