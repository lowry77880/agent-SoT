"""Acceptance test for burned scenario multicaseb (Tamberly Paper Mill).

Spec deviations updated to current spec (v3.4 / 935e203):
- Event-family governance, explicit envelope rules, and handover freeze enforce default.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseB(unittest.TestCase):
    def test_tamberly_paper_mill_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicaseb",
            domain_title="Tamberly Paper Mill Dryer",
            store_prefix="tp",
            admin_actor="selma.arden",
            approver_actor="tariq.bell",
            qualifier_actor="nora.quill",
            reviewer_actor="odette.marsh",
            contractor_actor="pavel.dorr",
            agent_contrib="bramble",
            agent_approver="cobalt",
            agent_reviewer="dune",
            agent_qual_a="eider",
            agent_qual_b="flint",
            agent_admin="gale",
            entity_id="eq.dryer_hood",
            entity_title="Dryer Hood",
            base_data={"water_load": 3.0, "specific_energy": 2400.0, "material_class": "CS"},
            locked_field="material_class",
            calc_id="calculator:paper_dryer",
            calc_name="paper_dryer",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nwl = float(data['water_load']); se = float(data['specific_energy']); heat = wl * se\nprint(json.dumps({'heat_demand': {'v': round(heat, 6), 'unit': 'kW'}, 'steam_use': round(heat * 1.5, 6), 'moisture_rate': {'v': round(wl, 6), 'unit': 'kg/s'}, 'fan_power': {'v': round(wl * 30.0 + 40.0, 6), 'unit': 'kW'}}))\n",
            calc_validity={"water_load": {"min": 2.0, "max": 8.0}, "specific_energy": {"min": 2000.0, "max": 3000.0}},
            calc_ref_case={"id": "r1", "inputs": {"water_load": 3.0, "specific_energy": 2400.0}, "expected": {"heat_demand": 7200.0}, "passed": True},
            rule_calc_id="calculator:fan_design",
            rule_calc_name="fan_design",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'design_fan_power': {'v': round((min(values) + max(values)) / 2.0 + 25.0, 6), 'unit': 'kW'}}))\n",
            rule_calc_validity={"fan_power": {"min": 0.0, "max": 1000.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [100.0, 200.0]}, "expected": {"design_fan_power": 175.0}, "passed": True},
            rule_field="fan_power",
            rule_unit="kW",
            downstream_calc_name="heat_cost",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="dryer_blend",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.base", "normal", {"eq.dryer_hood": {"water_load": 3.0, "specific_energy": 2400.0}}),
                ("case.peak", "normal", {"eq.dryer_hood": {"water_load": 6.0, "specific_energy": 2600.0}}),
                ("case.turn", "normal", {"eq.dryer_hood": {"water_load": 2.0, "specific_energy": 2200.0}}),
            ],
            extra_case=("case.grade", "normal", {"eq.dryer_hood": {"water_load": 5.0, "specific_energy": 2500.0}}),
            oob_case=("case.oob", "normal", {"eq.dryer_hood": {"water_load": 12.0, "specific_energy": 2400.0}}),
            edit_case_id="case.turn",
            edit_overrides={"eq.dryer_hood": {"water_load": 2.5, "specific_energy": 2200.0}},
            retire_case_id="case.peak",
            na_case_id="case.turn",
            envelope_rules={
                "heat_demand": {"op": "max", "unit": "kW"},
                "moisture_rate": {"op": "range", "unit": "kg/s"},
                "fan_power": {"op": "rule", "calculator_id": "calculator:fan_design", "calculator_version": "1.0.0", "unit": "kW"},
            },
            subset_field="heat_demand",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "heat_demand": (15600.0, ["case.peak"]),
                "moisture_rate": ((2.0, 6.0), ["case.peak", "case.turn"]),
            },
            expected_rule_initial=185.0,
            expected_env_after_edit={"heat_demand": 15600.0},
            expected_rule_after_retire=185.0,
            evidence_ref="note:TP-DRY-2",
            spec_deviations=[
                "event-family governance & explicit envelope rules per current spec",
                "handover freeze defaults change_control to enforce",
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
