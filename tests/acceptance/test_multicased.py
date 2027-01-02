"""Acceptance test for burned scenario multicased (Alderbrook Cold Storage).

Spec deviations updated to current spec (v3.4 / 935e203):
- Explicit envelope rules, handover freeze enforce default, and FR-29 review stage gate order.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseD(unittest.TestCase):
    def test_alderbrook_cold_storage_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicased",
            domain_title="Alderbrook Ammonia Refrigeration",
            store_prefix="ac",
            admin_actor="clara.vance",
            approver_actor="devon.kerr",
            qualifier_actor="hannah.solis",
            reviewer_actor="marcus.reed",
            contractor_actor="owen.hale",
            agent_contrib="alder",
            agent_approver="bison",
            agent_reviewer="crane",
            agent_qual_a="drake",
            agent_qual_b="egret",
            agent_admin="falcon",
            entity_id="eq.condenser",
            entity_title="Ammonia Condenser",
            base_data={"nh3_flow": 2.0, "specific_rej": 1300.0, "material_class": "CS"},
            locked_field="material_class",
            calc_id="calculator:nh3_cycle",
            calc_name="nh3_cycle",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nnf = float(data['nh3_flow']); sr = float(data['specific_rej']); cd = nf * sr\nprint(json.dumps({'condenser_duty': {'v': round(cd, 6), 'unit': 'kW'}, 'evap_duty': round(cd * 0.8, 6), 'nh3_rate': {'v': round(nf, 6), 'unit': 'kg/s'}, 'comp_power': {'v': round(cd * 0.2, 6), 'unit': 'kW'}}))\n",
            calc_validity={"nh3_flow": {"min": 0.5, "max": 4.0}, "specific_rej": {"min": 1100.0, "max": 1600.0}},
            calc_ref_case={"id": "r1", "inputs": {"nh3_flow": 2.0, "specific_rej": 1300.0}, "expected": {"condenser_duty": 2600.0}, "passed": True},
            rule_calc_id="calculator:motor_rule",
            rule_calc_name="motor_rule",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'motor_rating': {'v': round(max(values) * 1.15 + 0.05 * min(values), 6), 'unit': 'kW'}}))\n",
            rule_calc_validity={"comp_power": {"min": 0.0, "max": 5000.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [200.0, 600.0]}, "expected": {"motor_rating": 700.0}, "passed": True},
            rule_field="comp_power",
            rule_unit="kW",
            downstream_calc_name="condenser_size",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="plant_blend",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.norm", "normal", {"eq.condenser": {"nh3_flow": 2.0, "specific_rej": 1300.0}}),
                ("case.summer", "normal", {"eq.condenser": {"nh3_flow": 3.5, "specific_rej": 1500.0}}),
                ("case.winter", "normal", {"eq.condenser": {"nh3_flow": 1.0, "specific_rej": 1200.0}}),
            ],
            extra_case=("case.pull", "normal", {"eq.condenser": {"nh3_flow": 3.0, "specific_rej": 1400.0}}),
            oob_case=("case.oob", "normal", {"eq.condenser": {"nh3_flow": 6.0, "specific_rej": 1300.0}}),
            edit_case_id="case.winter",
            edit_overrides={"eq.condenser": {"nh3_flow": 0.8, "specific_rej": 1200.0}},
            retire_case_id="case.summer",
            na_case_id="case.winter",
            envelope_rules={
                "condenser_duty": {"op": "max", "unit": "kW"},
                "nh3_rate": {"op": "range", "unit": "kg/s"},
                "comp_power": {"op": "rule", "calculator_id": "calculator:motor_rule", "calculator_version": "1.0.0", "unit": "kW"},
            },
            subset_field="condenser_duty",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "condenser_duty": (5250.0, ["case.summer"]),
                "nh3_rate": ((1.0, 3.5), ["case.summer", "case.winter"]),
            },
            expected_rule_initial=1219.5,
            expected_env_after_edit={"condenser_duty": 5250.0},
            expected_rule_after_retire=992.0,
            evidence_ref="note:AC-NH3-4",
            spec_deviations=[
                "explicit envelope rules & handover freeze enforce default per current spec",
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
