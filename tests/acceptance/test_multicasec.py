"""Acceptance test for burned scenario multicasec (Hawthorn Dairy).

Spec deviations updated to current spec (v3.4 / 935e203):
- Event-family governance, explicit envelope rules, and handover freeze enforce default.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseC(unittest.TestCase):
    def test_hawthorn_dairy_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicasec",
            domain_title="Hawthorn Dairy Pasteurizer",
            store_prefix="hd",
            admin_actor="lenora.pike",
            approver_actor="cassian.rowe",
            qualifier_actor="joren.vale",
            reviewer_actor="rhea.dunne",
            contractor_actor="tess.ambrel",
            agent_contrib="birch",
            agent_approver="aster",
            agent_reviewer="fern",
            agent_qual_a="cinder",
            agent_qual_b="dahlia",
            agent_admin="elm",
            entity_id="eq.pasteurizer",
            entity_title="Milk Pasteurizer",
            base_data={"milk_flow": 2.0, "temp_rise": 50.0, "material_class": "316L"},
            locked_field="material_class",
            calc_id="calculator:pasteur",
            calc_name="pasteur",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nmf = float(data['milk_flow']); tr = float(data['temp_rise']); heat = mf * 4.0 * tr\nprint(json.dumps({'heat_load': {'v': round(heat, 6), 'unit': 'kW'}, 'cooling_load': round(heat * 0.75, 6), 'throughput': {'v': round(mf, 6), 'unit': 'kg/s'}, 'pump_power': {'v': round(10.0 + mf * 5.0, 6), 'unit': 'kW'}}))\n",
            calc_validity={"milk_flow": {"min": 1.0, "max": 5.0}, "temp_rise": {"min": 30.0, "max": 70.0}},
            calc_ref_case={"id": "r1", "inputs": {"milk_flow": 2.0, "temp_rise": 50.0}, "expected": {"heat_load": 400.0}, "passed": True},
            rule_calc_id="calculator:pump_design",
            rule_calc_name="pump_design",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'installed_pump_power': {'v': round(max(values) * 1.2 - 1.0, 6), 'unit': 'kW'}}))\n",
            rule_calc_validity={"pump_power": {"min": 0.0, "max": 200.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [20.0, 30.0]}, "expected": {"installed_pump_power": 35.0}, "passed": True},
            rule_field="pump_power",
            rule_unit="kW",
            downstream_calc_name="single_load",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="thermal_sum",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.norm", "normal", {"eq.pasteurizer": {"milk_flow": 2.0, "temp_rise": 50.0}}),
                ("case.peak", "normal", {"eq.pasteurizer": {"milk_flow": 4.0, "temp_rise": 60.0}}),
                ("case.low", "normal", {"eq.pasteurizer": {"milk_flow": 1.5, "temp_rise": 40.0}}),
            ],
            extra_case=("case.cip", "normal", {"eq.pasteurizer": {"milk_flow": 3.0, "temp_rise": 65.0}}),
            oob_case=("case.oob", "normal", {"eq.pasteurizer": {"milk_flow": 8.0, "temp_rise": 50.0}}),
            edit_case_id="case.low",
            edit_overrides={"eq.pasteurizer": {"milk_flow": 1.0, "temp_rise": 40.0}},
            retire_case_id="case.peak",
            na_case_id="case.low",
            envelope_rules={
                "heat_load": {"op": "max", "unit": "kW"},
                "throughput": {"op": "range", "unit": "kg/s"},
                "pump_power": {"op": "rule", "calculator_id": "calculator:pump_design", "calculator_version": "1.0.0", "unit": "kW"},
            },
            subset_field="heat_load",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "heat_load": (960.0, ["case.peak"]),
                "throughput": ((1.5, 4.0), ["case.low", "case.peak"]),
            },
            expected_rule_initial=35.0,
            expected_env_after_edit={"heat_load": 960.0},
            expected_rule_after_retire=29.0,
            evidence_ref="note:HD-PAS-3",
            spec_deviations=[
                "event-family governance & explicit envelope rules per current spec",
                "handover freeze defaults change_control to enforce",
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
