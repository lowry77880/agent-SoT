"""Contract tests for Blind Run 5 (Redstone Geothermal) fixes."""
import argparse
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tests import test_v3_4_run4_fixes as h
from tests.test_v3_4_run4_fixes import jrun, write_calc_script
from tests.rejection_helpers import assert_rejected_result


class TestV34Run5Fixes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pf = h.write_principals(self.tmp.name)
        self.proj = Path(self.tmp.name) / "proj"
        h.init_v3_store(self, self.proj, self.pf, with_cases=True)

    def args(self, *args, token="tok-admin"):
        return ("--root", str(self.proj), "--principals-file", self.pf, "--principal-token", token, *args)

    def admin(self, *args):
        return h.jrun(self, *self.args(*args), "--role", "admin", "--actor", "claire.admin")

    def state(self):
        from sot_pkg import core
        old = core.ROOT
        try:
            core.set_root(str(self.proj))
            core.invalidate_state_cache()
            return copy.deepcopy(core.cached_state())
        finally:
            core.set_root(old)

    def seed(self):
        pf = self.pf
        calc_code = (
            "import json, sys\n"
            "inp = json.load(sys.stdin)\n"
            "v = list(inp['inputs'].values())[0]['data']['rate']\n"
            "print(json.dumps({'nh3_rate': {'value': float(v), 'unit': 'kg/h'}}))\n"
        )
        _, csha = write_calc_script(self.proj, "nh3_rate", calc_code)

        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-alder",
             "calc-qual", "register", "calculator:nh3_rate", "--title", "NH3 Rate", "--role", "contributor", "--actor", "alder")
        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-alder",
             "calc-qual", "publish", "calculator:nh3_rate", "--version", "1.0.0", "--code-sha256", csha,
             "--method-basis", "mass balance",
             "--validity-envelope", json.dumps({"rate": {"min": 0.0, "max": 100.0}}),
             "--reference-cases", json.dumps([{"id": "r1", "inputs": {"rate": 5.0}, "expected": {"nh3_rate": 5.0}, "passed": True}]),
             "--role", "contributor", "--actor", "alder")
        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-admin",
             "calc-qual", "qualify", "calculator:nh3_rate", "--version", "1.0.0",
             "--role", "qualifier", "--actor", "claire.admin")

        # Seed entity + input_set + 2 active cases in dynamic case_set
        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-alder",
             "propose", "--type", "entity.created", "--subject", "stream.feed", "--kind", "equipment",
             "--role", "contributor", "--actor", "alder", "--rationale", "seed feed",
             "--data", json.dumps({"rate": 5.0}))
        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-admin",
             "propose", "--type", "input_set.defined", "--subject", "set-v1",
             "--role", "admin", "--actor", "claire.admin", "--rationale", "define set",
             "--payload", json.dumps({"members": {"stream.feed": 1}}))
        for cid, rate in (("case.a", 10.0), ("case.b", 20.0)):
            jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "define", cid, "--category", "operating",
                 "--overrides", json.dumps({"stream.feed": {"rate": rate}}),
                 "--role", "admin", "--actor", "claire.admin", "--rationale", f"define {cid}")
            jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-admin",
                 "case", "activate", cid, "--reason", "active",
                 "--role", "admin", "--actor", "claire.admin")
        jrun(self, "--root", str(self.proj), "--principals-file", pf, "--principal-token", "tok-admin",
             "case-set", "define", "cset.ops", "--mode", "dynamic", "--categories", "operating",
             "--role", "admin", "--actor", "claire.admin", "--rationale", "dynamic ops set")

        return csha

    def bind_args(self, csha, bid="calc.env_sec"):
        return {
            "id": bid, "input_set": "set-v1", "case_set": "cset.ops",
            "tool": "nh3_rate", "tool_version": "1.0.0",
            "calculator_id": "calculator:nh3_rate", "calculator_version": "1.0.0",
            "code_sha256": csha, "input": ["id:stream.feed"],
            "envelope_rules": {"nh3_rate": {"op": "max"}},
            "role": "contributor", "actor": "alder", "rationale": "bind multi-case",
        }

    def bind_cli(self, csha):
        a = self.bind_args(csha)
        cmd = ["bind-calc"]
        for k, v in a.items():
            if isinstance(v, list):
                for item in v:
                    cmd += ["--" + k.replace("_", "-"), item]
            else:
                cmd += ["--" + k.replace("_", "-"), json.dumps(v) if isinstance(v, dict) else str(v)]
        return h.jrun(self, *self.args(*cmd, token="tok-alder"))

    def run_cases(self):
        return h.jrun(self, *self.args("cases", "run", "calc.env_sec", "--role", "contributor",
                                      "--actor", "alder", "--rationale", "run cases", token="tok-alder"))

    def accept(self, cid=None, **kw):
        args = ["governed-reads", "accept", "calc.env_sec"]
        if cid:
            args += ["--field", "result", "--operating-case", cid]
        else:
            args += ["--field", "envelope:nh3_rate"]
        if kw.get("supersedes"):
            args += ["--supersedes", kw["supersedes"]]
        args += ["--role", "approver", "--actor", "claire.admin", "--rationale", "accept result"]
        return h.run_sot(*self.args(*args))

    @staticmethod
    def eid(result):
        return (result.get("event") or (result.get("events") or [{}])[0])["event_id"]

    def ok(self, p):
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return json.loads(p.stdout)

    def binding(self, bid="calc.env_sec"):
        return self.state()["bindings"][bid]

    def envelope(self):
        return h.jrun(self, "--root", str(self.proj), "cases", "envelope", "calc.env_sec")["envelope"]

    def test_1_membership_changes_preserve_per_case_runs_and_acceptances(self):
        self.bind_cli(self.seed())
        first = self.run_cases()
        self.assertEqual(sorted(first["executed"]), ["case.a", "case.b"])
        for cid in ("case.a", "case.b"):
            self.ok(self.accept(cid))
        before = self.binding()["case_results"]
        for r in before.values():
            self.assertNotIn("membership_hash", r)

        self.admin("case", "define", "case.c", "--category", "operating", "--activate",
                   "--overrides", json.dumps({"stream.feed": {"rate": 30.0}}), "--rationale", "add case")
        env = self.envelope()
        self.assertTrue(env["membership_stale"])
        self.assertEqual(env["status"], "stale")
        assert_rejected_result(self, self.accept(), "INV-25.envelope_incomplete")
        self.assertEqual(self.binding()["case_results"], before)

        added = self.run_cases()
        self.assertEqual(added["executed"], ["case.c"])
        self.assertEqual(sorted(added["skipped_fresh"]), ["case.a", "case.b"])
        after = self.binding()["case_results"]
        self.assertEqual(after["case.a"], before["case.a"])
        self.assertEqual(after["case.b"], before["case.b"])
        self.ok(self.accept("case.c"))
        env_acc = self.eid(self.ok(self.accept()))

        self.admin("case", "retire", "case.c", "--reason", "remove case")
        self.assertTrue(self.envelope()["membership_stale"])
        assert_rejected_result(self, self.accept(supersedes=env_acc), "INV-25.envelope_incomplete")
        removed = self.run_cases()
        self.assertEqual(removed["executed"], [])
        self.assertEqual(removed["event"]["payload"]["runs"], [])
        self.assertIn("membership_hash", removed["event"]["payload"])
        env = self.envelope()
        self.assertFalse(env["membership_stale"])
        self.assertEqual(env["status"], "complete")
        self.assertEqual(self.binding()["case_results"]["case.a"], before["case.a"])
        self.assertEqual(self.binding()["case_results"]["case.b"], before["case.b"])
        self.ok(self.accept(supersedes=env_acc))
        self.assertEqual(self.run_cases()["executed"], [])

        # Individual freshness still responds to inputs, the pinned calculator, and read mode.
        from sot_pkg import core
        from sot_pkg.cases_dag import multicase_binding_state
        self.admin("case", "override", "case.b", "--overrides",
                   json.dumps({"stream.feed": {"rate": 25.0}}), "--rationale", "change input")
        self.assertEqual(self.run_cases()["executed"], ["case.b"])
        st = self.state()
        old = core.ROOT
        try:
            core.set_root(str(self.proj))
            for field, value, key in (
                ("calculator_version_hash", "0" * 64, "case.a"),
                ("read_mode", "head", "case.a"),
            ):
                b = copy.deepcopy(st["bindings"]["calc.env_sec"])
                b["case_results"][key][field] = value
                detail = multicase_binding_state(st, b)["cases"]
                self.assertEqual(detail["case.a"]["freshness"], "stale")
                self.assertEqual(detail["case.b"]["freshness"], "fresh")
        finally:
            core.set_root(old)
        val = h.run_sot("--root", str(self.proj), "validate")
        self.assertEqual(val.returncode, 0, val.stdout + val.stderr)

    def test_2_common_builtin_flow_pressure_energy_and_power_units(self):
        from sot_pkg.quantities import BUILTIN_UNITS, resolve_unit, to_si
        expected = {
            "mass_flow": {
                "kg/min": 1 / 60, "g/s": 0.001, "lb/h": 0.45359237 / 3600,
                "kg/s": 1, "kg/h": 1 / 3600, "t/h": 1000 / 3600, "lb/min": 0.45359237 / 60,
            },
            "volumetric_flow": {
                "m3/h": 1 / 3600, "L/min": 0.001 / 60, "gpm": 0.003785411784 / 60,
                "m3/s": 1, "m3/min": 1 / 60, "L/s": 0.001, "cfm": 0.028316846592 / 60,
                "bbl/d": 0.158987294928 / 86400,
            },
            "standard_volumetric_flow": {
                "scfm": 0.028316846592 / 60, "scfh": 0.028316846592 / 3600,
                "MMSCFD": 1e6 * 0.028316846592 / 86400, "slpm": 0.001 / 60,
            },
            "molar_flow": {"mol/s": 1, "kmol/h": 1000 / 3600},
            "pressure": {
                "Pa": 1, "kPa": 1000, "MPa": 1e6, "bar": 100000, "mbar": 100,
                "hPa": 100, "psi": 6894.757293168, "ksi": 6894757.293168,
                "atm": 101325, "mmHg": 133.322387415, "inH2O": 249.08891,
            },
            "energy": {
                "J": 1, "kJ": 1000, "MJ": 1e6, "GJ": 1e9, "kWh": 3.6e6,
                "MWh": 3.6e9, "BTU": 1055.05585262, "MMBTU": 1055055852.62, "kcal": 4184,
            },
            "power": {
                "W": 1, "kW": 1000, "MW": 1e6, "GW": 1e9, "mW": 0.001,
                "hp": 745.69987158227, "BTU/h": 1055.05585262 / 3600,
                "MMBTU/h": 1055055852.62 / 3600, "kJ/h": 1000 / 3600,
            },
        }
        for dimension, units in expected.items():
            for unit, scale in units.items():
                with self.subTest(unit=unit):
                    value, _, definition = to_si({"v": 1, "unit": unit}, unit_table=BUILTIN_UNITS)
                    self.assertEqual(definition["dimension"], dimension)
                    self.assertAlmostEqual(value, scale, delta=max(abs(scale) * 1e-9, 1e-12))
        self.assertNotEqual(resolve_unit("scfm")["dimension"], resolve_unit("m3/h")["dimension"])

        self.admin("propose", "--type", "entity.created", "--subject", "stream.units",
                   "--kind", "equipment", "--rationale", "define quantity",
                   "--data", json.dumps({"flow": {"value": 4800, "unit": "kg/min"}}))
        self.admin("case", "define", "case.units", "--category", "operating",
                   "--overrides", json.dumps({"stream.units": {"flow": {"value": 60, "unit": "kg/s"}}}),
                   "--rationale", "equivalent flow")
        self.assertEqual(resolve_unit("kg/min")["dimension"], "mass_flow")

    def test_3_specific_agent_denials_precede_non_actor_identity_errors(self):
        self.seed()
        log = self.proj / "events" / "events.jsonl"
        before = log.read_bytes()

        def reject(cmd, code, token):
            p = h.run_sot(*self.args(*cmd, token=token))
            assert_rejected_result(self, p, code)
            combined = p.stdout + p.stderr
            self.assertIn(code, combined)
            if code != "FR-22.identity_binding":
                obj = None
                for text in (p.stderr, p.stdout):
                    try:
                        obj = json.loads(text)
                        break
                    except ValueError:
                        continue
                if isinstance(obj, dict) and obj.get("rule_code"):
                    self.assertEqual(obj["rule_code"], code, combined)
            self.assertEqual(log.read_bytes(), before)

        def proposed(kind, subject, payload, actor):
            return ["propose", "--type", kind, "--subject", subject,
                    "--role", "contributor", "--actor", actor, "--rationale", "agent attempt",
                    "--payload", json.dumps(payload)]

        reject(proposed("baseline.signed", "baseline.ho", {"party": "owner"}, "alder"),
               "FR-22.human_principal_required", "tok-alder")
        err, result = h.mcp_call(self.proj, "propose", {
            "type": "baseline.signed", "subject": "baseline.ho", "payload": {"party": "owner"},
            "role": "contributor", "actor": "alder", "rationale": "agent attempt",
        }, pfile=self.pf, token="tok-alder")
        assert_rejected_result(self, result, "FR-22.human_principal_required")

        principals = json.loads(Path(self.pf).read_text())
        principals["tok-alder"]["role"] = "qualifier"
        principals["tok-alder"]["roles"] = ["qualifier", "contributor"]
        Path(self.pf).write_text(json.dumps(principals))

        def qualifier_cmd(actor):
            cmd = proposed("calculator.qualified", "calculator:nh3_rate",
                           {"calculator_id": "calculator:nh3_rate", "version": "1.0.0"}, actor)
            cmd[cmd.index("--role") + 1] = "qualifier"
            return cmd

        reject(qualifier_cmd("alder"), "FR-22.human_principal_required", "tok-alder")
        reject(qualifier_cmd("claire.admin"), "INV-24.self_qualification_forbidden", "tok-alder")
        reject(["calc-qual", "qualify", "calculator:nh3_rate", "--version", "1.0.0",
                "--role", "qualifier", "--actor", "alder"],
               "FR-22.human_principal_required", "tok-alder")

        # Actual actor/token mismatches remain identity-binding errors.
        reject(proposed("baseline.signed", "baseline.ho", {"party": "owner"}, "claire.admin"),
               "FR-22.identity_binding", "tok-alder")
        reject(["propose", "--type", "entity.created", "--subject", "eq.spoof", "--kind", "equipment",
                "--role", "admin", "--actor", "alder", "--rationale", "spoof",
                "--data", json.dumps({"tag": "X"})],
               "FR-22.identity_binding", "tok-admin")
        reject(proposed("calculator.qualified", "calculator:nh3_rate", {"version": "1.0.0"}, "claire.admin"),
               "FR-22.identity_binding", "tok-crane")
        self.assertEqual(log.read_bytes(), before)

    def test_4_mcp_bind_calc_multicase_and_generated_write_parameter_parity(self):
        csha = self.seed()
        self.bind_cli(csha)
        args = self.bind_args(csha, "calc.mcp")
        args["read_mode"] = "head"
        err, result = h.mcp_call(self.proj, "bind-calc", args, pfile=self.pf, token="tok-alder")
        self.assertFalse(err, result)
        st = self.state()
        cli_b, mcp_b = st["bindings"]["calc.env_sec"], st["bindings"]["calc.mcp"]
        self.assertEqual(mcp_b["case_set"], cli_b["case_set"])
        self.assertEqual(mcp_b["envelope_rules"], cli_b["envelope_rules"])
        self.assertEqual(mcp_b["read_mode"], "head")

        from sot_pkg import core, mcp_parity as mp
        from sot_pkg.contract import build_mcp_tools
        from sot_pkg.mcp_server import _tool_args_to_argv

        old = core.ROOT
        missing, unforwarded, unresolved = [], [], []
        checked = set()
        try:
            core.set_root(str(self.proj))
            from sot_pkg import gov_principals
            previous_principal = gov_principals.get_principal_context()
            previous_assurance = core.get_actor_assurance()
            try:
                gov_principals.set_principal_context(principal_type="human", assurance="token_bound",
                                                     actor="claire.admin", role="admin")
                expected_principal = gov_principals.get_principal_context()
                mp._PARSER_CACHE.pop((str(core.ROOT), next(
                    (k[1] for k in mp._PARSER_CACHE if k[0] == str(core.ROOT)), None)), None)
                tools = build_mcp_tools()
                self.assertEqual(gov_principals.get_principal_context(), expected_principal)
                self.assertEqual(core.get_actor_assurance(), "token_bound")
            finally:
                gov_principals.clear_principal_context()
                if previous_principal:
                    restored = dict(previous_principal)
                    if "actor_assurance" in restored:
                        restored["assurance"] = restored.pop("actor_assurance")
                    gov_principals.set_principal_context(**restored)
                core.set_actor_assurance(previous_assurance)
            with mp.capture_session():
                for tool in tools:
                    name = tool["name"]
                    props = (tool.get("inputSchema") or {}).get("properties") or {}
                    if name == "bind-calc":
                        for key in ("case_set", "envelope_rules", "read_mode"):
                            self.assertIn(key, props)
                    for base in mp._variants(tool):
                        try:
                            argv = _tool_args_to_argv(name, base)
                        except Exception as exc:
                            unresolved.append((name, repr(exc)))
                            continue
                        self.assertTrue(argv, name)
                        parser, path = mp.cli_parser(argv)
                        self.assertIsNotNone(parser, (name, argv))
                        if not mp.write_command(tool, parser):
                            continue
                        checked.add(name)
                        for action in parser._actions:
                            if mp.excluded(action) or not action.option_strings:
                                continue
                            if (name, action.dest) in mp.FIXED:
                                self.assertTrue(any(o in argv for o in action.option_strings), (name, action.dest))
                                continue
                            key = mp.mapped_name(tool, action)
                            if key is None:
                                missing.append((name, " ".join(path), action.dest))
                                continue
                            spec = props[key]
                            value = mp.sample(spec)
                            if isinstance(action, (argparse._StoreTrueAction, argparse._StoreFalseAction)):
                                value = isinstance(action, argparse._StoreTrueAction)
                            elif isinstance(value, str) and not spec.get("enum"):
                                value = "parity_value"
                            elif isinstance(value, list):
                                item_spec = spec.get("items") or {}
                                item = mp.sample(item_spec)
                                if isinstance(item, str) and not item_spec.get("enum"):
                                    item = "parity_value"
                                value = [item]
                            elif isinstance(value, dict):
                                value = {"parity": 1}
                            if key in ("action", "subcommand", "operation"):
                                continue
                            trial = dict(base)
                            trial[key] = value
                            try:
                                translated = _tool_args_to_argv(name, trial)
                            except Exception as exc:
                                unforwarded.append((name, " ".join(path), key, repr(exc)))
                                continue
                            flags = action.option_strings
                            present = any(
                                str(x) == flag or str(x).startswith(flag + "=")
                                for x in translated or [] for flag in flags
                            )
                            if not present:
                                unforwarded.append((name, " ".join(path), key, "CLI flag absent"))
        finally:
            core.set_root(old)
        self.assertEqual(unresolved, [])
        self.assertEqual(missing, [])
        self.assertEqual(unforwarded, [])
        self.assertGreater(len(checked), 60)
        self.assertIn("bind-calc", checked)
        self.assertIn("cases_run", checked)


if __name__ == "__main__":
    unittest.main()
