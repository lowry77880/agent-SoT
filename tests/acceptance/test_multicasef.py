"""Acceptance test for burned scenario multicasef (Blackridge Pumped-Storage Station).

Spec deviations updated to current spec (v3.4 / 935e203):
- Explicit envelope rules, handover freeze enforce default, and FR-29 review stage gate order.
"""
import tempfile
import unittest

from tests.acceptance._scenario_flows import ScenarioSpec, run_burned_scenario


class TestAcceptanceMulticaseF(unittest.TestCase):
    def test_blackridge_pumped_storage_acceptance(self):
        spec = ScenarioSpec(
            scenario_id="multicasef",
            domain_title="Blackridge Pumped-Storage Hydro",
            store_prefix="br",
            admin_actor="claire.bennett",
            approver_actor="derek.holloway",
            qualifier_actor="priya.menon",
            reviewer_actor="owen.gallagher",
            contractor_actor="samira.haddad",
            agent_contrib="alder",
            agent_approver="birch",
            agent_reviewer="flint",
            agent_qual_a="heron",
            agent_qual_b="linden",
            agent_admin="osprey",
            entity_id="eq.hydro_unit",
            entity_title="Reversible Hydro Unit",
            base_data={"penstock_flow": 40.0, "net_head": 150.0, "material_class": "A516"},
            locked_field="material_class",
            calc_id="calculator:hydro_unit",
            calc_name="hydro_unit",
            calc_code="import json, sys\nreq = json.load(sys.stdin)\nd = next(iter(req['inputs'].values()))\ndata = d.get('data', d)\npf = float(data['penstock_flow']); nh = float(data['net_head']); hyd = 10.0 * pf * nh\nprint(json.dumps({'hyd_power': {'v': round(hyd, 6), 'unit': 'kW'}, 'gen_output': round(hyd * 0.9, 6), 'discharge': {'v': round(pf, 6), 'unit': 'm3/s'}, 'thrust_load': {'v': round(pf * 7.5, 6), 'unit': 'kN'}}))\n",
            calc_validity={"penstock_flow": {"min": 15.0, "max": 80.0}, "net_head": {"min": 100.0, "max": 250.0}},
            calc_ref_case={"id": "r1", "inputs": {"penstock_flow": 40.0, "net_head": 150.0}, "expected": {"hyd_power": 60000.0}, "passed": True},
            rule_calc_id="calculator:surge_rule",
            rule_calc_name="surge_rule",
            rule_calc_code="import json, sys\nsnap = json.load(sys.stdin)\nraw = snap.get('values') or []\nvalues = [float(x['v'] if isinstance(x, dict) and 'v' in x else (x['value'] if isinstance(x, dict) and 'value' in x else x)) for x in raw]\nprint(json.dumps({'bearing_rating': {'v': round(max(values) * 1.25 + 0.1 * min(values), 6), 'unit': 'kN'}}))\n",
            rule_calc_validity={"thrust_load": {"min": 0.0, "max": 2000.0}},
            rule_calc_ref_case={"id": "r1", "inputs": {"values": [100.0, 400.0]}, "expected": {"bearing_rating": 510.0}, "passed": True},
            rule_field="thrust_load",
            rule_unit="kN",
            downstream_calc_name="transformer_mva",
            downstream_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'sized': 1.0}))\n",
            mixed_calc_name="station_net",
            mixed_calc_code="import json, sys\nreq = json.load(sys.stdin)\nprint(json.dumps({'margin': 10.0}))\n",
            initial_cases=[
                ("case.norm", "normal", {"eq.hydro_unit": {"penstock_flow": 40.0, "net_head": 150.0}}),
                ("case.peak", "normal", {"eq.hydro_unit": {"penstock_flow": 70.0, "net_head": 200.0}}),
                ("case.min", "normal", {"eq.hydro_unit": {"penstock_flow": 20.0, "net_head": 120.0}}),
            ],
            extra_case=("case.flood", "normal", {"eq.hydro_unit": {"penstock_flow": 60.0, "net_head": 180.0}}),
            oob_case=("case.oob", "normal", {"eq.hydro_unit": {"penstock_flow": 110.0, "net_head": 150.0}}),
            edit_case_id="case.min",
            edit_overrides={"eq.hydro_unit": {"penstock_flow": 18.0, "net_head": 120.0}},
            retire_case_id="case.peak",
            na_case_id="case.min",
            envelope_rules={
                "hyd_power": {"op": "max", "unit": "kW"},
                "discharge": {"op": "range", "unit": "m3/s"},
                "thrust_load": {"op": "rule", "calculator_id": "calculator:surge_rule", "calculator_version": "1.0.0", "unit": "kN"},
            },
            subset_field="hyd_power",
            subset_rule={"op": "max", "unit": "kW"},
            expected_env_initial={
                "hyd_power": (140000.0, ["case.peak"]),
                "discharge": ((20.0, 70.0), ["case.min", "case.peak"]),
            },
            expected_rule_initial=671.25,
            expected_env_after_edit={"hyd_power": 140000.0},
            expected_rule_after_retire=592.5,
            evidence_ref="note:BR-HYD-6",
            spec_deviations=[
                "explicit envelope rules & handover freeze enforce default per current spec",
            ],
        )
        with tempfile.TemporaryDirectory() as td:
            run_burned_scenario(self, td, spec)


if __name__ == "__main__":
    unittest.main()
