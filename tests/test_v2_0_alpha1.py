"""Regression tests for agent-SoT v2.0-alpha.1 — Typed Quantities (RFC Pivot 1 + S1)."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT_PY = os.path.join(ROOT_REPO, "sot.py")
if ROOT_REPO not in sys.path:
    sys.path.insert(0, ROOT_REPO)

import sot_pkg as sot  # noqa: E402
from sot_pkg import context as sot_ctx, mcp_server as sot_mcp, views as sot_views  # noqa: E402


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_dir, *args, check=False):
    cmd = [sys.executable, SOT_PY, "--root", store_dir, *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if check and proc.returncode != 0:
        raise AssertionError(f"CLI failed ({proc.returncode}): {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc


def init_temp_store(parent, name="qty-test", field_schemas=None, atm_ref=None):
    store = os.path.join(parent, name)
    run_cli(store, "init", store, "--name", name, "--title", "Quantities Test Store", "--role", "admin", check=True)
    if field_schemas is not None or atm_ref is not None:
        mp = os.path.join(store, "manifest.json")
        with open(mp, encoding="utf-8") as f:
            m = json.load(f)
        if field_schemas is not None:
            m["field_schemas"] = field_schemas
        if atm_ref is not None:
            m["atm_ref"] = atm_ref
        with open(mp, "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
    return store


class TestQuantitiesCore(unittest.TestCase):
    """Pure unit tests for sot_pkg.quantities (conversions, affine/delta, parsing, bands)."""

    def test_01_affine_vs_delta_temperature_conversion(self):
        # 10 degC == 50 degF (absolute with offset)
        c10 = {"v": 10, "unit": "degC"}
        f50 = sot.convert_quantity(c10, "degF")
        self.assertAlmostEqual(f50["v"], 50.0, places=6)
        self.assertEqual(f50["unit"], "degF")
        # 10 K rise (dK) == 10 ddegC == 18 ddegF (delta scales only, no offset)
        dk10 = {"v": 10, "unit": "dK"}
        dc10 = sot.convert_quantity(dk10, "ddegC")
        df18 = sot.convert_quantity(dk10, "ddegF")
        self.assertAlmostEqual(dc10["v"], 10.0, places=6)
        self.assertAlmostEqual(df18["v"], 18.0, places=6)
        # Cannot convert absolute degC to delta ddegC
        with assertRejected(self, "RULE.cannot_convert_unit_unit_absolute_readings_delta", exc_type=sot.DimensionMismatchError):
            sot.convert_quantity(c10, "ddegC")

    def test_02_affine_temperature_arithmetic(self):
        t50 = {"v": 50, "unit": "degC"}
        t10 = {"v": 10, "unit": "degC"}
        dt = sot.q_sub(t50, t10)
        self.assertEqual(dt["unit"], "ddegC")
        self.assertAlmostEqual(dt["v"], 40.0, places=6)

        t20 = sot.q_add(t10, {"v": 10, "unit": "ddegC"})
        self.assertEqual(t20["unit"], "degC")
        self.assertAlmostEqual(t20["v"], 20.0, places=6)

        # Adding two absolute temperatures is refused loudly
        with assertRejected(self, "RULE.cannot_add_two_absolute_quantities_add_delta", exc_type=sot.QuantityError):
            sot.q_add(t10, {"v": 20, "unit": "degC"})

        # Subtracting absolute from delta is refused
        with assertRejected(self, "RULE.cannot_subtract_absolute_quantity_from_delta_quantity", exc_type=sot.QuantityError):
            sot.q_sub({"v": 10, "unit": "ddegC"}, t10)

    def test_03_mul_div_forces_kelvin(self):
        k_val, k_unit, _ = sot.to_si_for_mul_div({"v": 20, "unit": "degC"})
        self.assertEqual(k_unit, "K")
        self.assertAlmostEqual(k_val, 293.15, places=6)
        k_f, _, _ = sot.to_si_for_mul_div({"v": 68, "unit": "degF"})
        self.assertAlmostEqual(k_f, 293.15, places=6)

    def test_04_barg_vs_bara_without_and_with_atm_ref(self):
        p_g = {"v": 240, "unit": "barg"}
        p_a = {"v": 241.01325, "unit": "bara"}
        # Without atm_ref -> fails loudly
        with assertRejected(self, "RULE.cannot_convert_between_gauge_absolute_pressure_without", exc_type=sot.UnitConversionError):
            sot.convert_quantity(p_g, "bara")
        res_no_ref = sot.eval_quantity_predicate(p_g, "==", p_a)
        self.assertEqual(res_no_ref["status"], "fail")
        self.assertIn("atm_ref", res_no_ref["reason"])

        # With explicit atm_ref -> converts & compares accurately
        atm = {"v": 1.01325, "unit": "bara"}
        conv = sot.convert_quantity(p_g, "bara", atm_ref=atm)
        self.assertAlmostEqual(conv["v"], 241.01325, places=5)
        res_with_ref = sot.eval_quantity_predicate(p_g, "==", p_a, atm_ref=atm)
        self.assertEqual(res_with_ref["status"], "pass")

        # Per-value atm_ref also works
        p_g_ref = {"v": 240, "unit": "barg", "atm_ref": atm}
        res_pv = sot.eval_quantity_predicate(p_g_ref, "==", p_a)
        self.assertEqual(res_pv["status"], "pass")

    def test_05_ambiguous_neutral_bar_vs_barg_rejected(self):
        res = sot.eval_quantity_predicate({"v": 140, "unit": "bar"}, "==", {"v": 140, "unit": "barg"})
        self.assertEqual(res["status"], "fail")
        self.assertIn("ambiguous pressure base", res["reason"])

    def test_06_mm_vs_in_comparison(self):
        res_eq = sot.eval_quantity_predicate({"v": 2, "unit": "in"}, ">=", {"v": 50.8, "unit": "mm"})
        self.assertEqual(res_eq["status"], "pass")
        # 11.4 in == 289.56 mm < 289.8 mm
        res_lt = sot.eval_quantity_predicate({"v": 11.4, "unit": "in"}, "<", {"v": 289.8, "unit": "mm"})
        self.assertEqual(res_lt["status"], "pass")

    def test_07_decimal_comma_trap_rejected_without_locale(self):
        # Must NEVER silently accept "1,005" as 1005
        with assertRejected(self, "RULE.ambiguous_numeric_string_contains_comma_could_decimal", exc_type=sot.QuantityError) as ctx:
            sot.parse_number("1,005")
        self.assertIn("locale", str(ctx.exception).lower())

        with assertRejected(self, "RULE.ambiguous_numeric_string_contains_comma_could_decimal", exc_type=sot.QuantityError):
            sot.parse_quantity("1,005 barg")

        with assertRejected(self, "RULE.ambiguous_numeric_string_contains_comma_could_decimal", exc_type=sot.QuantityError):
            sot.parse_quantity("1,005 bar g")

        with assertRejected(self, "RULE.ambiguous_numeric_string_contains_space_separator_pass", exc_type=sot.QuantityError):
            sot.parse_number("1 309 900")

        # With explicit locale, parses deterministically
        q_eu = sot.parse_quantity("1,005 bar g", locale="comma")
        self.assertAlmostEqual(q_eu["v"], 1.005, places=6)
        self.assertEqual(q_eu["unit"], "barg")

        q_en = sot.parse_quantity("1,005 barg", locale="dot")
        self.assertAlmostEqual(q_en["v"], 1005.0, places=6)

        self.assertAlmostEqual(sot.parse_number("1 309 900", locale="comma"), 1309900.0, places=3)

    def test_08_worst_case_tolerance_checks(self):
        # {v: 2.00, unit: "in", tol: {abs: 0.05}} -> [1.95, 2.05] vs >= 1.98 in -> FAIL (1.95 < 1.98)
        q_id = {"v": 2.00, "unit": "in", "tol": {"abs": 0.05}}
        r_fail = sot.eval_quantity_predicate(q_id, ">=", {"v": 1.98, "unit": "in"})
        self.assertEqual(r_fail["status"], "fail")
        r_pass = sot.eval_quantity_predicate(q_id, ">=", {"v": 1.95, "unit": "in"})
        self.assertEqual(r_pass["status"], "pass")

        # Relative tolerance: 100 ± 2% kPa -> [98, 102] vs <= 101 kPa -> FAIL
        q_rel = {"v": 100, "unit": "kPa", "tol": {"rel": 0.02}}
        self.assertEqual(sot.eval_quantity_predicate(q_rel, "<=", {"v": 101, "unit": "kPa"})["status"], "fail")
        self.assertEqual(sot.eval_quantity_predicate(q_rel, "<=", {"v": 102, "unit": "kPa"})["status"], "pass")

        # Asymmetric tolerance: 10 +0.5/-0.2 mm -> [9.8, 10.5]
        q_asym = {"v": 10, "unit": "mm", "tol": {"plus": 0.5, "minus": 0.2}}
        self.assertEqual(sot.eval_quantity_predicate(q_asym, ">=", {"v": 9.8, "unit": "mm"})["status"], "pass")
        self.assertEqual(sot.eval_quantity_predicate(q_asym, "<=", {"v": 10.4, "unit": "mm"})["status"], "fail")

    def test_09_uncertainty_guard_band_indeterminate(self):
        # S1: Lab result 49.2 ± 1.1 ppm (k=2) against <= 50 ppm -> indeterminate (straddles 50)
        q_indet = {"v": 49.2, "unit": "ppm", "unc": {"u_std": 0.55, "k": 2, "type": "B"}}
        res = sot.eval_quantity_predicate(q_indet, "<=", {"v": 50, "unit": "ppm"})
        self.assertEqual(res["status"], "indeterminate")
        self.assertIn("guard-band", res["reason"])

        # Clearly conforming: 48.0 ± 1.1 ppm -> max 49.1 <= 50 -> pass
        q_pass = {"v": 48.0, "unit": "ppm", "unc": {"abs": 1.1, "k": 2, "type": "A"}}
        self.assertEqual(sot.eval_quantity_predicate(q_pass, "<=", {"v": 50, "unit": "ppm"})["status"], "pass")

        # Clearly non-conforming: 51.5 ± 1.1 ppm -> min 50.4 > 50 -> fail
        q_fail = {"v": 51.5, "unit": "ppm", "unc": {"expanded": 1.1, "k": 2, "type": "combined"}}
        self.assertEqual(sot.eval_quantity_predicate(q_fail, "<=", {"v": 50, "unit": "ppm"})["status"], "fail")

    def test_10_format_quantity_compact(self):
        self.assertEqual(sot.format_quantity({"v": 235, "unit": "barg"}), "235 barg")
        self.assertEqual(sot.format_quantity({"v": 235, "unit": "barg", "tol": {"abs": 5}, "case": "max"}), "235 ± 5 barg [max]")
        self.assertIn("unc k=2", sot.format_quantity({"v": 49.2, "unit": "ppm", "unc": {"u_std": 0.55, "k": 2}}))


class TestQuantitiesStoreIntegration(unittest.TestCase):
    """End-to-end CLI, predicate, calc contract, migration, and MCP tests."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_v2a1_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_11_wrong_dimension_write_hard_rejected(self):
        store = init_temp_store(
            self.tmp,
            "dim-reject",
            field_schemas={"assembly": {"design_pressure": {"dimension": "pressure", "default_unit": "barg"}}},
        )
        # Writing mm into pressure field is hard-rejected pre-commit with actionable hint
        bad = run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.pipe_1",
            "--role", "admin", "--rationale", "test wrong dim",
            "--payload", json.dumps({"kind": "assembly", "title": "Pipe 1", "data": {"design_pressure": {"v": 300, "unit": "mm"}}}),
        )
        assert_rejected_result(self, bad, "RULE.wrong_dimension_unit_field_declared")
        combined = bad.stdout + bad.stderr
        self.assertIn("wrong dimension", combined)
        self.assertIn("pressure", combined)

        # Writing compatible unit (psi) into pressure field succeeds and preserves source fidelity
        good = run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.pipe_1",
            "--role", "admin", "--rationale", "valid pressure in psi",
            "--payload", json.dumps({"kind": "assembly", "title": "Pipe 1", "data": {"design_pressure": {"v": 3400, "unit": "psig"}}}),
            check=True,
        )
        self.assertEqual(good.returncode, 0)
        rd = run_cli(store, "read", "assembly.pipe_1", "--role", "admin", "--purpose", "verify", "--normalized", check=True)
        out = json.loads(rd.stdout)["result"]
        self.assertEqual(out["data"]["design_pressure"], {"v": 3400, "unit": "psig"})
        self.assertIn("design_pressure", out["normalized_si"])
        self.assertEqual(out["normalized_si"]["design_pressure"]["unit"], "Pag")

    def test_12_string_v_decimal_comma_rejected_on_write(self):
        store = init_temp_store(self.tmp, "str-v-reject")
        bad = run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.stream_1",
            "--role", "admin", "--rationale", "string v trap",
            "--payload", json.dumps({"kind": "assembly", "title": "Stream 1", "data": {"pressure": {"v": "1,005", "unit": "barg"}}}),
        )
        assert_rejected_result(self, bad, "RULE.quantity_v_must_json_number_got_string")
        self.assertIn("JSON number", bad.stdout + bad.stderr)

    def test_13_heat_duty_calc_refuses_absolute_temp_and_tags_output(self):
        store = init_temp_store(self.tmp, "heat-duty")
        # Write a deterministic heat-duty calc script Q = m * cp * dT
        calc_dir = os.path.join(store, "calcs")
        os.makedirs(calc_dir, exist_ok=True)
        calc_script = os.path.join(calc_dir, "heat_duty.py")
        with open(calc_script, "w", encoding="utf-8") as f:
            f.write(
                "import json, sys\n"
                "snap = json.load(sys.stdin)\n"
                "ti = snap['typed_inputs']\n"
                "q_kw = ti['m_dot']['v'] * ti['cp']['v'] * ti['dT']['v']\n"
                "print(json.dumps({'engine': {'name': 'heat_duty', 'version': '1.0.0'}, 'summary': {'heat_duty': round(q_kw, 4)}}))\n"
            )
        # Create entity with an ABSOLUTE temperature (20 degC) where delta is needed
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "system.hx_1",
            "--role", "admin", "--rationale", "hx with absolute temp trap",
            "--payload", json.dumps({
                "kind": "system", "title": "HX-1",
                "data": {
                    "mass_flow": {"v": 3600, "unit": "kg/h"},       # 1 kg/s
                    "cp": {"v": 4.186, "unit": "kJ/(kg*K)"},
                    "temp_change": {"v": 20, "unit": "degC"},       # TRAP: absolute, not delta!
                },
            }),
            check=True,
        )
        in_contracts = {
            "m_dot": {"path": "system.hx_1.mass_flow", "dimension": "mass_flow", "unit": "kg/s"},
            "cp": {"path": "system.hx_1.cp", "dimension": "specific_heat", "unit": "kJ/(kg*K)"},
            "dT": {"path": "system.hx_1.temp_change", "dimension": "temperature", "kind": "delta", "unit": "ddegC"},
        }
        out_contract = {"heat_duty": {"dimension": "power", "unit": "kW", "kind": "linear"}}
        run_cli(
            store, "propose", "--type", "input_set.defined", "--subject", "hx-run-v1",
            "--role", "admin", "--rationale", "include hx_1", "--evidence", "statement:setup",
            "--payload", json.dumps({"members": {"system.hx_1": 1}}),
            check=True,
        )
        run_cli(
            store, "bind-calc", "--id", "calc.heat_duty", "-s", "hx-run-v1",
            "--tool", "heat_duty", "--tool-version", "1.0.0",
            "--role", "admin", "--rationale", "bind heat duty",
            "--input", "system.hx_1",
            "--input-contracts", json.dumps(in_contracts),
            "--output-contract", json.dumps(out_contract),
            check=True,
        )
        # Recompute MUST refuse absolute temperature!
        fail_rc = run_cli(store, "recompute", "-s", "hx-run-v1", "--role", "admin", "--rationale", "attempt with abs temp")
        assert_rejected_result(self, fail_rc, "RULE.calc_input_expected_kind_e_g_delta")
        self.assertIn("expected kind 'delta'", fail_rc.stdout + fail_rc.stderr)

        # Fix temp_change to 18 ddegF (== 10 ddegC) -> Q = 1 * 4.186 * 10 = 41.86 kW
        run_cli(
            store, "propose", "--type", "entity.revised", "--subject", "system.hx_1",
            "--role", "admin", "--rationale", "use delta temp in ddegF",
            "--payload", json.dumps({"kind": "system", "data": {"temp_change": {"v": 18, "unit": "ddegF"}}}),
            check=True,
        )
        # Include v2 of system.hx_1 in a new input set or use @head — update input set to v2 and rebind
        run_cli(
            store, "propose", "--type", "input_set.defined", "--subject", "hx-run-v2",
            "--role", "admin", "--rationale", "include hx_1 v2", "--evidence", "statement:setup",
            "--payload", json.dumps({"members": {"system.hx_1": 2}}),
            check=True,
        )
        run_cli(
            store, "bind-calc", "--id", "calc.heat_duty", "-s", "hx-run-v2", "--rebind",
            "--tool", "heat_duty", "--tool-version", "1.0.0",
            "--role", "admin", "--rationale", "rebind heat duty to v2",
            "--input", "system.hx_1",
            "--input-contracts", json.dumps(in_contracts),
            "--output-contract", json.dumps(out_contract),
            check=True,
        )
        run_cli(store, "recompute", "-s", "hx-run-v2", "--role", "admin", "--rationale", "run with delta temp", check=True)
        rd = json.loads(run_cli(store, "read", "calc.heat_duty", "--role", "admin", "--purpose", "check output", check=True).stdout)
        hd = rd["result"]["result"]["summary"]["heat_duty"]
        self.assertEqual(hd["unit"], "kW")
        self.assertAlmostEqual(hd["v"], 41.86, places=3)

    def test_14_white_rose_240_vs_330_barg_pressure_envelope(self):
        store = init_temp_store(
            self.tmp,
            "white-rose-pressure",
            field_schemas={"assembly": {"design_pressure": {"dimension": "pressure", "default_unit": "barg"}}},
            atm_ref={"v": 1.01325, "unit": "bara"},
        )
        # Create pipe section at 235 ± 5 barg [max]
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.offshore_riser",
            "--role", "admin", "--rationale", "offshore riser initial", "--evidence", "document:K05-p30",
            "--payload", json.dumps({
                "kind": "assembly", "title": "Offshore Riser",
                "data": {"design_pressure": {"v": 235, "unit": "barg", "tol": {"abs": 5}, "case": "max"}},
            }),
            check=True,
        )
        # Floor requirement: design_pressure <= 240 barg
        run_cli(
            store, "propose", "--type", "requirement.defined", "--subject", "req.maop_envelope",
            "--role", "admin", "--rationale", "HSE pressure envelope limit", "--evidence", "document:K05-p30",
            "--payload", json.dumps({
                "kind": "requirement", "title": "MAOP Envelope <= 240 barg",
                "data": {
                    "target": "assembly.offshore_riser",
                    "layer": "regulatory",
                    "constraints": [{"field": "design_pressure", "op": "<=", "value": {"v": 240, "unit": "barg"}}],
                },
            }),
            check=True,
        )
        # 235 ± 5 barg -> max 240 <= 240 -> validate passes
        val_ok = run_cli(store, "validate", "--strict", "--json", check=True)
        self.assertTrue(json.loads(val_ok.stdout)["ok"])

        # Attempting to revise to 332 bara (~331 barg > 240 barg) is caught and blocked pre-commit!
        bad_rev = run_cli(
            store, "propose", "--type", "entity.revised", "--subject", "assembly.offshore_riser",
            "--role", "admin", "--rationale", "upset pressure >330 barg",
            "--payload", json.dumps({"kind": "assembly", "data": {"design_pressure": {"v": 332, "unit": "bara", "case": "max"}}}),
        )
        assert_rejected_result(self, bad_rev, "RULE.got_expected_worst_case_tolerance_check_failed")
        self.assertIn("requirement_violation", bad_rev.stdout + bad_rev.stderr)
        self.assertIn("332 bara [max]", bad_rev.stdout + bad_rev.stderr)

    def test_15_uncertainty_indeterminate_in_validate(self):
        store = init_temp_store(self.tmp, "unc-validate")
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "material.co2_stream",
            "--role", "admin", "--rationale", "lab H2O measurement",
            "--payload", json.dumps({
                "kind": "material", "title": "CO2 Stream",
                "data": {"h2o_content": {"v": 49.2, "unit": "ppm", "unc": {"u_std": 0.55, "k": 2, "type": "B"}}},
            }),
            check=True,
        )
        run_cli(
            store, "propose", "--type", "requirement.defined", "--subject", "req.h2o_spec",
            "--role", "admin", "--rationale", "H2O <= 50 ppm",
            "--payload", json.dumps({
                "kind": "requirement", "title": "H2O <= 50 ppm",
                "data": {
                    "target": "material.co2_stream",
                    "constraints": [{"field": "h2o_content", "op": "<=", "value": {"v": 50, "unit": "ppm"}}],
                },
            }),
            check=True,
        )
        v = json.loads(run_cli(store, "validate", "--json", check=True).stdout)
        self.assertEqual(v["errors"], [])
        self.assertTrue(any("indeterminate" in w for w in v["warnings"]), f"expected indeterminate warning, got {v['warnings']}")

    def test_16_governed_unit_table_extension(self):
        store = init_temp_store(
            self.tmp,
            "custom-unit",
            field_schemas={"assembly": {"line_load": {"dimension": "distributed_load"}}},
        )
        # Define custom unit kip/ft via governed event
        run_cli(
            store, "define-unit", "kip/ft", "--dimension", "distributed_load",
            "--scale", "14593.9029", "--si-unit", "N/m", "--aliases", "klf",
            "--role", "admin", "--rationale", "Add structural distributed load unit",
            check=True,
        )
        # Also define N/m so we can compare kip/ft against N/m
        run_cli(
            store, "define-unit", "N/m", "--dimension", "distributed_load",
            "--scale", "1.0", "--si-unit", "N/m",
            "--role", "admin", "--rationale", "Add SI distributed load unit",
            check=True,
        )
        # Write entity using alias 'klf'
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.beam_1",
            "--role", "admin", "--rationale", "beam load in klf", "--evidence", "statement:calc-sheet",
            "--payload", json.dumps({"kind": "assembly", "title": "Beam 1", "data": {"line_load": {"v": 2.0, "unit": "klf"}}}),
            check=True,
        )
        # Requirement in N/m (2 klf = 29187.8 N/m <= 30000 N/m -> passes)
        run_cli(
            store, "propose", "--type", "requirement.defined", "--subject", "req.beam_load",
            "--role", "admin", "--rationale", "beam load limit", "--evidence", "standard:ASCE7",
            "--payload", json.dumps({
                "kind": "requirement", "title": "Beam <= 30 kN/m",
                "data": {"target": "assembly.beam_1", "constraints": [{"field": "line_load", "op": "<=", "value": {"v": 30000, "unit": "N/m"}}]},
            }),
            check=True,
        )
        v = json.loads(run_cli(store, "validate", "--strict", "--json", check=True).stdout)
        self.assertTrue(v["ok"])
        disc = json.loads(run_cli(store, "discover", "--json", check=True).stdout)
        self.assertIn("units", disc)
        self.assertEqual(disc["units"]["custom"], 2)

    def test_17_legacy_unitless_warning_and_inferred_migration(self):
        store = init_temp_store(
            self.tmp,
            "legacy-migrate",
            field_schemas={"assembly": {"inner_diameter": {"dimension": "length", "default_unit": "mm"}}},
        )
        # Legacy bare number on dimensioned field
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.old_pipe",
            "--role", "admin", "--rationale", "legacy bare float", "--evidence", "document:K29-p23",
            "--payload", json.dumps({"kind": "assembly", "title": "Old Pipe", "data": {"inner_diameter": 289.8}}),
            check=True,
        )
        # validate --strict MUST still pass (v1.8.1 F-23 parity: [info:unitless] is non-blocking info)
        v_before = json.loads(run_cli(store, "validate", "--strict", "--json", check=True).stdout)
        self.assertTrue(v_before["ok"])
        self.assertTrue(any("unitless" in w for w in v_before["warnings"]))
        self.assertEqual(v_before["blocking_warnings_count"], 0)

        # Dry-run migrate-units previews without writing
        dry = json.loads(run_cli(store, "migrate-units", "--role", "admin", "--dry-run", check=True).stdout)
        self.assertEqual(dry["upgraded_count"], 1)
        self.assertTrue(dry["dry_run"])

        # Real migrate-units upgrades and records origin: "inferred"
        mig = json.loads(run_cli(store, "migrate-units", "--role", "admin", check=True).stdout)
        self.assertEqual(mig["upgraded_count"], 1)
        self.assertEqual(mig["upgraded"][0]["origin"], "inferred")
        rd = json.loads(run_cli(store, "read", "assembly.old_pipe", "--role", "admin", "--purpose", "check migrated", check=True).stdout)
        self.assertEqual(rd["result"]["data"]["inner_diameter"], {"v": 289.8, "unit": "mm"})
        self.assertEqual(rd["result"]["field_provenance"]["inner_diameter"]["origin"], "inferred")

        # After migration, unitless warning is gone
        v_after = json.loads(run_cli(store, "validate", "--strict", "--json", check=True).stdout)
        self.assertTrue(v_after["ok"])
        self.assertFalse(any("unitless" in w for w in v_after["warnings"]))

    def test_18_compact_surfacing_context_pack_view_discover_and_mcp(self):
        store = init_temp_store(
            self.tmp,
            "surface-test",
            field_schemas={"assembly": {"design_pressure": {"dimension": "pressure", "default_unit": "barg"}}},
            atm_ref={"v": 1.01325, "unit": "bara"},
        )
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.vessel_1",
            "--role", "admin", "--rationale", "vessel with typed quantity",
            "--payload", json.dumps({
                "kind": "assembly", "title": "Vessel 1",
                "data": {"design_pressure": {"v": 148.5, "unit": "barg", "tol": {"abs": 1.5}, "case": "max"}},
            }),
            check=True,
        )
        # Create a linked entity referencing vessel_1 so context-pack renders vessel_1 in compact summary form
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "system.train_1",
            "--role", "admin", "--rationale", "train referencing vessel", "--evidence", "statement:pfd",
            "--payload", json.dumps({"kind": "system", "title": "Train 1", "refs": ["assembly.vessel_1"], "data": {}}),
            check=True,
        )
        # Direct summary-form scalars rendering used by context-pack when compacting nodes
        scalars = sot_ctx._scalars({"design_pressure": {"v": 148.5, "unit": "barg", "tol": {"abs": 1.5}, "case": "max"}})
        self.assertEqual(scalars["design_pressure"], "148.5 ± 1.5 barg [max]")
        cp = json.loads(run_cli(store, "context-pack", "system.train_1", "--budget", "500", "--json", check=True).stdout)
        self.assertEqual(cp["nodes"][0]["id"], "assembly.vessel_1")

        # schema reports quantity_format & new MCP tools
        sch = json.loads(run_cli(store, "schema", "--json", check=True).stdout)
        self.assertIn("define-unit", sch["ops"])
        self.assertIn("migrate-units", sch["ops"])
        self.assertIn("unit.defined", sch["events"])
        sch_full = json.loads(run_cli(store, "schema", "--full", "--json", check=True).stdout)
        self.assertIn("quantity_format", sch_full["store_capabilities"])

        # MCP tool dispatch for define-unit and read --normalized
        prev_root = sot.core.ROOT
        try:
            sot.set_root(store)
            res_u, err_u = sot_mcp._invoke_tool("define-unit", {
                "unit": "bar_custom", "dimension": "pressure", "scale": 100000.0,
                "si_unit": "Pa", "role": "admin", "rationale": "MCP custom unit",
            })
            self.assertIsNone(err_u, err_u)
            res_r, err_r = sot_mcp._invoke_tool("read", {
                "target": "assembly.vessel_1", "role": "admin", "purpose": "mcp norm check", "normalized": True,
            })
            self.assertIsNone(err_r, err_r)
            self.assertFalse(res_r.get("isError"), res_r)
            parsed = json.loads(res_r["content"][0]["text"])
            self.assertIn("normalized_si", parsed["result"])
        finally:
            sot.set_root(prev_root)

    def test_19_v1_store_discover_zero_byte_overhead(self):
        # A v1 store without custom units, field_schemas, or atm_ref should NOT emit a 'units' key in discover
        brenham = os.path.join(ROOT_REPO, "fixtures", "brenham-house")
        disc = json.loads(run_cli(brenham, "discover", "--json", check=True).stdout)
        self.assertNotIn("units", disc)

    def test_20_wrong_kind_write_hard_rejected(self):
        store = init_temp_store(
            self.tmp,
            "kind-reject",
            field_schemas={"system": {"temp_rise": {"dimension": "temperature", "kind": "delta", "default_unit": "ddegC"}}},
        )
        bad = run_cli(
            store, "propose", "--type", "entity.created", "--subject", "system.heater_1",
            "--role", "admin", "--rationale", "abs temp in delta field",
            "--payload", json.dumps({"kind": "system", "title": "Heater 1", "data": {"temp_rise": {"v": 20, "unit": "degC"}}}),
        )
        assert_rejected_result(self, bad, "RULE.wrong_quantity_kind_unit_field_requires")
        self.assertIn("wrong quantity kind", bad.stdout + bad.stderr)

    def test_21_cross_entity_ref_op_with_mixed_units(self):
        store = init_temp_store(self.tmp, "ref-mixed")
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.flange_a",
            "--role", "admin", "--rationale", "flange in inches", "--evidence", "standard:ASME-B16.5",
            "--payload", json.dumps({"kind": "assembly", "title": "Flange A", "data": {"bore": {"v": 12, "unit": "in"}}}),
            check=True,
        )
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.pipe_b",
            "--role", "admin", "--rationale", "pipe in mm", "--evidence", "standard:ISO-4200",
            "--payload", json.dumps({"kind": "assembly", "title": "Pipe B", "data": {"bore": {"v": 304.8, "unit": "mm"}}}),
            check=True,
        )
        run_cli(
            store, "propose", "--type", "requirement.defined", "--subject", "req.bore_match",
            "--role", "admin", "--rationale", "bore must match across units", "--evidence", "statement:tie-in",
            "--payload", json.dumps({
                "kind": "requirement", "title": "Bore Match",
                "data": {"target": "assembly.pipe_b", "constraints": [{"field": "bore", "op": "eq_ref", "value": {"entity": "assembly.flange_a", "field": "bore"}}]},
            }),
            check=True,
        )
        v = json.loads(run_cli(store, "validate", "--strict", "--json", check=True).stdout)
        self.assertTrue(v["ok"])


    def test_22_mcp_migrate_units_and_view_formatting(self):
        store = init_temp_store(
            self.tmp,
            "mcp-mig",
            field_schemas={"assembly": {"wall_thickness": {"dimension": "length", "default_unit": "mm"}}},
        )
        run_cli(
            store, "propose", "--type", "entity.created", "--subject", "assembly.shell_1",
            "--role", "admin", "--rationale", "bare thickness", "--evidence", "document:DS-01",
            "--payload", json.dumps({"kind": "assembly", "title": "Shell 1", "data": {"wall_thickness": 12.5}}),
            check=True,
        )
        prev_root = sot.core.ROOT
        try:
            sot.set_root(store)
            res_m, err_m = sot_mcp._invoke_tool("migrate-units", {"role": "admin", "entity": "assembly.shell_1"})
            self.assertIsNone(err_m, err_m)
            self.assertFalse(res_m.get("isError"), res_m)
            payload = json.loads(res_m["content"][0]["text"])
            self.assertEqual(payload["upgraded_count"], 1)
            self.assertEqual(payload["upgraded"][0]["to"], {"v": 12.5, "unit": "mm"})
            self.assertEqual(payload["upgraded"][0]["origin"], "inferred")
            # View _fmt_val renders quantity compactly
            self.assertEqual(sot_views._fmt_val({"v": 12.5, "unit": "mm"}), "12.5 mm")
        finally:
            sot.set_root(prev_root)

    def test_23_ideal_gas_kelvin_conversion_in_calc(self):
        # PV = nRT: ensure 20 degC is converted to 293.15 K (never treated as 20)
        p_pa, _, _ = sot.to_si_for_mul_div({"v": 10, "unit": "bara"})
        t_k, _, _ = sot.to_si_for_mul_div({"v": 20, "unit": "degC"})
        v_m3, _, _ = sot.to_si_for_mul_div({"v": 100, "unit": "L"})
        R = 8.314462618
        n_mol = (p_pa * v_m3) / (R * t_k)
        self.assertAlmostEqual(n_mol, (1e6 * 0.1) / (R * 293.15), places=4)


if __name__ == "__main__":
    unittest.main()
