"""Acceptance test for burned scenario multicaseg (Clearwater Ridge Waterworks — Run 7).

Covers all four Run 7 regression points directly:
- op:"rule" envelope evaluation (shaft_power via qualified calculator:motor_rule -> 232.1 kW / 231.9 kW)
- mixed-case multi-case binding with non-empty rationale accepted via MCP
- handover freeze baseline defaulting change_control to enforce once fully signed
- FR-29 review-stage separation-of-duties ordering before FR-22.authority_role_denied / invalid_transition
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseG(unittest.TestCase):
    def test_clearwater_ridge_waterworks_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicaseg",
            domain_title="Clearwater Ridge Booster Pump P-7",
            store_prefix="cw",
            admin_actor="helen.park",
            approver_actor="marcus.vance",
            qualifier_actor="ananya.rao",
            reviewer_actor="david.kovacs",
            contractor_actor="elena.silva",
            agent_contrib="rowan",
            agent_approver="spruce",
            agent_reviewer="quartz",
            agent_qual_a="pipit",
            agent_qual_b="wren",
            agent_admin="falcon",
            entity_id="eq.pump_p7",
            entity_title="Booster Pump Train P-7",
            base_data={"flow_rate": 100.0, "suction_head": 12.0, "material_class": "316L"},
            locked_field="material_class",
            calc_id="calculator:booster_pump",
            calc_name="booster_pump",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\nfr = float(data['flow_rate']); sh = float(data['suction_head'])\nprint(json.dumps({'npsh_available': {'v': round(sh - 0.02 * fr, 6), 'unit': 'm'}, 'discharge_head': {'v': round(80.0 + 0.1 * fr, 6), 'unit': 'm'}, 'flow_out': {'v': round(fr, 6), 'unit': 'L/s'}, 'shaft_power': {'v': round(fr * 1.2 + sh * 0.5, 6), 'unit': 'kW'}}))\n",
            calc_validity={"flow_rate": {"min": 40.0, "max": 200.0}, "suction_head": {"min": 4.0, "max": 20.0}},
            calc_ref_case={"id": "r1", "inputs": {"flow_rate": 100.0, "suction_head": 12.0}, "expected": {"npsh_available": 10.0, "shaft_power": 126.0}, "passed": True},
            rule_calc_id="calculator:motor_rule",
            rule_calc_name="motor_rule",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'motor_frame_kw': {'v': round(max(values) * 1.15 + 0.1 * min(values), 6), 'unit': 'kW'}}))\n",
            rule_calc_validity={"shaft_power": {"min": 0.0, "max": 1000.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [100.0, 200.0]}, "expected": {"motor_frame_kw": 240.0}, "passed": True},
            rule_field="shaft_power",
            rule_unit="kW",
            downstream_calc_name="surge_vessel",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="station_head",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.nominal", "normal", {"eq.pump_p7": {"flow_rate": 100.0, "suction_head": 12.0}}),
                ("case.a-peak", "normal", {"eq.pump_p7": {"flow_rate": 160.0, "suction_head": 8.0}}),
                ("case.z-peak", "normal", {"eq.pump_p7": {"flow_rate": 160.0, "suction_head": 8.0}}),
                ("case.m-low", "normal", {"eq.pump_p7": {"flow_rate": 50.0, "suction_head": 14.0}}),
            ],
            extra_case=("case.b-low", "normal", {"eq.pump_p7": {"flow_rate": 50.0, "suction_head": 10.0}}),
            oob_case=("case.dry-run", "normal", {"eq.pump_p7": {"flow_rate": 250.0, "suction_head": 8.0}}),
            edit_case_id="case.m-low",
            edit_overrides={"eq.pump_p7": {"flow_rate": 50.0, "suction_head": 10.0}},
            retire_case_id="case.z-peak",
            na_case_id="case.m-low",
            envelope_rules={
                "npsh_available": {"op": "min", "unit": "m"},
                "discharge_head": {"op": "max", "unit": "m"},
                "flow_out": {"op": "range", "unit": "L/s"},
                "shaft_power": {"op": "rule", "calculator_id": "calculator:motor_rule", "calculator_version": "1.0.0", "unit": "kW"},
            },
            subset_field="npsh_available",
            subset_rule={"op": "min", "unit": "m"},
            expected_env_initial={
                "npsh_available": (4.8, ["case.a-peak", "case.z-peak"]),
                "discharge_head": (96.0, ["case.a-peak", "case.z-peak"]),
                "flow_out": ((50.0, 160.0), ["case.a-peak", "case.m-low", "case.z-peak"]),
            },
            expected_rule_initial=232.1,
            expected_env_after_edit={"npsh_available": 4.8},
            expected_rule_after_retire=231.9,
            evidence_ref="note:CW-PMP-71",
            ambiguous_skips=[
                ("E24.2", "CLI cases migrate has no --test-mode=false flag; irreversibility verified via raw event + MCP"),
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
