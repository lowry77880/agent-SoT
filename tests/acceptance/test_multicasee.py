"""Acceptance test for burned scenario multicasee (Redstone Springs Geothermal Station).

Spec deviations updated to current spec (v3.4 / 935e203):
- Explicit envelope rules, handover freeze enforce default, and FR-29 review stage gate order.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseE(unittest.TestCase):
    def test_redstone_geothermal_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicasee",
            domain_title="Redstone Springs Geothermal ORC",
            store_prefix="rs",
            admin_actor="nadia.frost",
            approver_actor="graham.cole",
            qualifier_actor="tessa.lind",
            reviewer_actor="victor.shaw",
            contractor_actor="miles.brennan",
            agent_contrib="aspen",
            agent_approver="cedar",
            agent_reviewer="garnet",
            agent_qual_a="ibis",
            agent_qual_b="jasper",
            agent_admin="kodiak",
            entity_id="eq.orc_evap",
            entity_title="ORC Evaporator",
            base_data={"brine_flow": 50.0, "brine_dt": 50.0, "material_class": "Duplex"},
            locked_field="material_class",
            calc_id="calculator:orc_cycle",
            calc_name="orc_cycle",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nbf = float(data['brine_flow']); dt = float(data['brine_dt']); th = bf * 4.0 * dt\nprint(json.dumps({'thermal_input': {'v': round(th, 6), 'unit': 'kW'}, 'gross_power': round(th * 0.15, 6), 'brine_rate': {'v': round(bf, 6), 'unit': 'kg/s'}, 'parasitic_load': {'v': round(th * 0.025, 6), 'unit': 'kW'}}))\n",
            calc_validity={"brine_flow": {"min": 20.0, "max": 100.0}, "brine_dt": {"min": 30.0, "max": 70.0}},
            calc_ref_case={"id": "r1", "inputs": {"brine_flow": 50.0, "brine_dt": 50.0}, "expected": {"thermal_input": 10000.0}, "passed": True},
            rule_calc_id="calculator:aux_bus_rule",
            rule_calc_name="aux_bus_rule",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'aux_bus_rating': {'v': round(max(values) * 1.2 + 0.1 * min(values), 6), 'unit': 'kW'}}))\n",
            rule_calc_validity={"parasitic_load": {"min": 0.0, "max": 2000.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [100.0, 500.0]}, "expected": {"aux_bus_rating": 610.0}, "passed": True},
            rule_field="parasitic_load",
            rule_unit="kW",
            downstream_calc_name="acc_fans",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="grid_export",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.norm", "normal", {"eq.orc_evap": {"brine_flow": 50.0, "brine_dt": 50.0}}),
                ("case.peak", "normal", {"eq.orc_evap": {"brine_flow": 80.0, "brine_dt": 60.0}}),
                ("case.low", "normal", {"eq.orc_evap": {"brine_flow": 30.0, "brine_dt": 40.0}}),
            ],
            extra_case=("case.winter", "normal", {"eq.orc_evap": {"brine_flow": 60.0, "brine_dt": 55.0}}),
            oob_case=("case.oob", "normal", {"eq.orc_evap": {"brine_flow": 150.0, "brine_dt": 50.0}}),
            edit_case_id="case.low",
            edit_overrides={"eq.orc_evap": {"brine_flow": 25.0, "brine_dt": 40.0}},
            retire_case_id="case.peak",
            na_case_id="case.low",
            envelope_rules={
                "thermal_input": {"op": "max", "unit": "kW"},
                "brine_rate": {"op": "range", "unit": "kg/s"},
                "parasitic_load": {"op": "rule", "calculator_id": "calculator:aux_bus_rule", "calculator_version": "1.0.0", "unit": "kW"},
            },
            subset_field="thermal_input",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "thermal_input": (19200.0, ["case.peak"]),
                "brine_rate": ((30.0, 80.0), ["case.low", "case.peak"]),
            },
            expected_rule_initial=588.0,
            expected_env_after_edit={"thermal_input": 19200.0},
            expected_rule_after_retire=421.0,
            evidence_ref="note:RS-ORC-5",
            spec_deviations=[
                "explicit envelope rules & handover freeze enforce default per current spec",
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
