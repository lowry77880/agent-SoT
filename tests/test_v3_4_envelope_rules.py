"""Contract tests for explicit INV-25 envelope rules."""
import json
import shutil
import unittest

from sot_pkg import core
from tests import test_v3_multi_case as mc
from tests.rejection_helpers import assert_rejected_result


class _AdminBase(mc._MCBase):
    def cli(self, *args, token_key=None, root=None):
        if token_key and "--role" not in args and args and args[0] != "init":
            args = (*args, "--role", "admin")
        return super().cli(*args, token_key=token_key, root=root)


class TestExplicitEnvelopeRules(_AdminBase):
    def setUp(self):
        super().setUp()
        self.cli_json(
            "propose", "--type", "entity.created", "--subject", "pump.feed", "--kind", "equipment",
            "--title", "Feed pump", "--data", json.dumps({"npsh": 8.0}),
            "--role", "admin", "--actor", "alice.admin", "--rationale", "seed pump",
            "--evidence", "note:pump",
        )
        code = (
            "import json, sys\n"
            "d = json.load(sys.stdin)\n"
            "v = next(iter(d['inputs'].values()))\n"
            "n = float(v.get('data', v)['npsh'])\n"
            "print(json.dumps({'npsh_available': {'v': n, 'unit': 'm'}, 'wall_thickness': n * 2.0,"
            " 'label': 'pump', 'active': True}))\n"
        )
        _, self.csha = self._write(code)
        for cid, n in (("case.low", 3.0), ("case.high", 9.0)):
            self.cli_json(
                "case", "define", cid, "--category", "operating", "--activate",
                "--overrides", json.dumps({"pump.feed": {"npsh": n}}),
                "--rationale", "define case", token_key="admin",
            )
        self.cli_json(
            "case-set", "define", "cset.pump", "--cases", "case.low,case.high",
            "--role", "admin", "--rationale", "pump cases", token_key="admin",
        )

    def _write(self, code):
        (self.calcs_dir / "pump_calc.py").write_text(code, encoding="utf-8")
        return None, None

    def state(self, root=None):
        return core.replay(core.load_events(str((root or self.root) / "events" / "events.jsonl")))

    def log(self, root=None):
        return ((root or self.root) / "events" / "events.jsonl").read_bytes()

    def bind(self, bid, rules=..., *, known=True):
        args = [
            "bind-calc", "--id", bid, "-s", "baseline-v1", "--tool", "pump_calc", "--tool-version", "1.0",
            "--input", "id:pump.feed", "--case-set", "cset.pump",
            "--role", "admin", "--actor", "alice.admin", "--rationale", "bind pump",
        ]
        if known:
            args += ["--output-contract", json.dumps({
                "npsh_available": {"unit": "m"},
                "wall_thickness": {"unit": "m"},
            })]
        if rules is not ...:
            args += ["--envelope-rules", json.dumps(rules)]
        return self.cli(*args, token_key="admin")

    def full_rules(self):
        return {
            "npsh_available": {"op": "min", "unit": "m"},
            "wall_thickness": {"op": "min", "unit": "m"},
        }

    def raw_binding(self, bid, **extra):
        payload = {
            "engine": {"name": "pump_calc", "version": "1.0"},
            "inputs": ["id:pump.feed"],
            "input_set": "baseline-v1",
            "case_set": "cset.pump",
            "result": {
                "npsh_available": {"v": 8.0, "unit": "m"},
                "wall_thickness": 16.0,
                "label": "pump",
                "active": True,
            },
        }
        payload.update(extra)
        return self.cli(
            "propose", "--type", "calc.bound", "--subject", bid,
            "--payload", json.dumps(payload), "--role", "admin", "--actor", "alice.admin",
            "--rationale", "direct binding", "--evidence", "note:bind", token_key="admin",
        )

    def test_new_binding_without_rules_rejected_and_names_missing_fields(self):
        before = self.log()
        for rules in (..., {}):
            with self.subTest(rules=rules):
                p = self.bind("calc.missing", rules)
                assert_rejected_result(self, p, "INV-25.envelope_rule_required")
                err = json.loads(p.stderr or p.stdout)["error"]
                self.assertIn("npsh_available", err)
                self.assertIn("wall_thickness", err)
        self.assertEqual(self.log(), before)

    def test_declared_field_without_operation_rejected_through_cli_and_direct_event(self):
        before = self.log()
        for missing in ({}, None, {"unit": "m"}, ""):
            with self.subTest(missing=missing):
                rules = {"npsh_available": missing, "wall_thickness": {"op": "min"}}
                p = self.bind("calc.partial", rules, known=False)
                assert_rejected_result(self, p, "INV-25.envelope_rule_required")
                err = json.loads(p.stderr or p.stdout)["error"]
                self.assertIn("missing fields: npsh_available", err)
                self.assertNotIn("wall_thickness", err.split("missing fields:", 1)[1])
                p2 = self.raw_binding("calc.partial", envelope_rules=rules)
                assert_rejected_result(self, p2, "INV-25.envelope_rule_required")
        direct = self.raw_binding("calc.direct")
        assert_rejected_result(self, direct, "INV-25.envelope_rule_required")
        err = json.loads(direct.stderr or direct.stdout)["error"]
        self.assertIn("missing fields: npsh_available, wall_thickness", err)
        self.assertNotIn("label", err)
        self.assertNotIn("active", err)
        self.assertEqual(self.log(), before)

    def test_mcp_and_unknown_output_bindings_require_explicit_rules(self):
        before = self.log()
        _, resp = self.mcp("bind-calc", {
            "id": "calc.mcp", "input_set": "baseline-v1", "tool": "pump_calc", "tool_version": "1.0",
            "input": ["id:pump.feed"], "case_set": "cset.pump", "envelope_rules": {},
            "output_contract": {"npsh_available": {"unit": "m"}},
            "role": "admin", "actor": "alice.admin", "rationale": "mcp binding",
        }, token_key="admin")
        assert_rejected_result(self, resp.get("result", resp), "INV-25.envelope_rule_required")
        p = self.bind("calc.unknown", {}, known=False)
        assert_rejected_result(self, p, "INV-25.envelope_rule_required")
        self.assertEqual(self.log(), before)

    def test_explicit_minimum_rules_are_accepted_and_aggregated(self):
        p = self.bind("calc.min", self.full_rules())
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        run = self.cli_json("cases", "run", "calc.min", "--role", "admin", "--rationale", "run", token_key="admin")
        env = run["envelope"]
        self.assertTrue(env["complete"], env)
        self.assertEqual(env["outputs"]["npsh_available"]["value"], {"v": 3.0, "unit": "m"})
        self.assertEqual(env["outputs"]["npsh_available"]["governing_cases"], ["case.low"])
        self.assertEqual(env["outputs"]["wall_thickness"]["value"], 6.0)
        v = self.cli("validate", "--strict", "--json")
        doc = json.loads(v.stdout)
        self.assertEqual(doc["errors"], [], doc)
        self.assertFalse(any("no_envelope_rule" in w for w in doc["warnings"]), doc)

    def _historical(self, bid, rules):
        p = self.bind(bid, self.full_rules())
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        path = self.root / "events" / "events.jsonl"
        events = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for ev in events:
            if ev["type"] == "calc.bound" and ev["subject"] == bid:
                ev["payload"]["envelope_rules"] = rules
        prev = None
        for ev in events:
            ev["prev_hash"] = prev
            ev.pop("hash", None)
            ev["hash"] = core.sha(ev)
            prev = ev["hash"]
        path.write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")

    def test_existing_bindings_report_per_case_values_and_strict_validation_warns(self):
        variants = {
            "calc.legacy": ({}, ["npsh_available", "wall_thickness"]),
            "calc.legacy_partial": ({"npsh_available": {}, "wall_thickness": {"op": "min", "unit": "m"}}, ["npsh_available"]),
        }
        expected = {
            "npsh_available": {"case.low": {"v": 3.0, "unit": "m"}, "case.high": {"v": 9.0, "unit": "m"}},
            "wall_thickness": {"case.low": 6.0, "case.high": 18.0},
        }
        for bid, (rules, missing) in variants.items():
            self._historical(bid, rules)
        for bid, (rules, missing) in variants.items():
            with self.subTest(binding=bid):
                initial = self.cli_json("cases", "envelope", bid)["envelope"]
                self.assertEqual(sorted(initial["outputs"]), ["npsh_available", "wall_thickness"])
                for field in missing:
                    self.assertIsNone(initial["outputs"][field]["aggregate"])
                    self.assertEqual(initial["outputs"][field]["reason"], "no_envelope_rule")

                self.cli_json("cases", "run", bid, "--role", "admin", "--rationale", "run", token_key="admin")
                env = self.cli_json("cases", "envelope", bid)["envelope"]
                self.assertFalse(env["complete"])
                for field in missing:
                    out = env["outputs"][field]
                    self.assertIsNone(out["aggregate"])
                    self.assertIsNone(out["value"])
                    self.assertEqual(out["reason"], "no_envelope_rule")
                    self.assertEqual(out["per_case_values"], expected[field])
                if "wall_thickness" not in missing:
                    self.assertEqual(env["outputs"]["wall_thickness"]["value"], 6.0)

                from sot_pkg.cases_events import _validate_envelope_acceptance
                from tests.rejection_helpers import assertRejected
                with assertRejected(self, "INV-25.envelope_incomplete"):
                    _validate_envelope_acceptance(self.state(), {
                        "type": "fact.accepted", "subject": bid,
                        "payload": {"field": "envelope", "operating_case": "@envelope"},
                    })

        v = self.cli("validate", "--strict", "--json")
        doc = json.loads(v.stdout)
        self.assertEqual(v.returncode, 1, doc)
        self.assertEqual(doc["errors"], [], doc)
        warnings = [w for w in doc["warnings"] if "INV-25.no_envelope_rule" in w]
        self.assertEqual(len(warnings), 2, doc)
        self.assertTrue(any("calc.legacy'" in w and "npsh_available" in w and "wall_thickness" in w for w in warnings), warnings)
        self.assertTrue(any("calc.legacy_partial'" in w and "npsh_available" in w for w in warnings), warnings)


class TestEnvelopeRuleMigration(_AdminBase):
    def setUp(self):
        super().setUp()
        self.legacy = self.base / "legacy"
        p = self.cli("init", str(self.legacy), "--name", "legacy-rules", "--v3", "--role", "admin", "--actor", "alice.admin")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.cli_json("store", "enable-experimental", "--feature", "multicase", "--rationale", "opt in", token_key="admin", root=self.legacy)
        self.cli_json("cases", "migrate", "--apply", "--rationale", "enable cases", token_key="admin", root=self.legacy)
        calcs = self.legacy / "calcs"
        calcs.mkdir(exist_ok=True)
        (calcs / "flow_tool.py").write_text(
            "import json, sys\n"
            "d = json.load(sys.stdin)\n"
            "f = next(iter(d['inputs'].values()))['data']['flow']\n"
            "print(json.dumps({'flow': f, 'wall_thickness': f / 2.0, 'note': 'ok'}))\n",
            encoding="utf-8",
        )
        self.cli_json(
            "propose", "--type", "entity.created", "--subject", "eq.line",
            "--payload", json.dumps({"kind": "equipment", "title": "Line", "data": {"flow": 40.0}}),
            "--rationale", "line", token_key="admin", root=self.legacy,
        )
        for iset, flow in (("old-summer", 60.0), ("old-winter", 30.0)):
            self.cli_json(
                "propose", "--type", "input_set.defined", "--subject", iset,
                "--payload", json.dumps({"extends": "baseline-v1", "members": "*", "overrides": {"eq.line": {"flow": flow}}}),
                "--rationale", iset, token_key="admin", root=self.legacy,
            )
            self.cli_json(
                "bind-calc", "--id", "calc." + iset, "--input-set", iset,
                "--tool", "flow_tool", "--tool-version", "1.0", "--input", "id:eq.line",
                "--result", json.dumps({"flow": flow, "wall_thickness": flow / 2.0, "note": "ok"}),
                "--rationale", "legacy", token_key="admin", root=self.legacy,
            )

    def migrate(self, root, rules=None):
        args = [
            "cases", "migrate", "--apply",
            "--case-map", json.dumps({"old-summer": "case.summer", "old-winter": "case.winter"}),
            "--case-set", "cset.old", "--binding-id", "calc.old_multi",
            "--rationale", "migrate",
        ]
        if rules is not None:
            args += ["--rules", json.dumps(rules)]
        return self.cli_json(*args, token_key="admin", root=root)

    def state(self, root):
        return core.replay(core.load_events(str(root / "events" / "events.jsonl")))

    def gap_issues(self, root):
        return [i for i in self.state(root)["issues"] if i.get("reason") == "no_envelope_rule"]

    def test_migration_without_rules_records_open_item_and_reports_per_case_values(self):
        res = self.migrate(self.legacy)
        bound = [e for e in res["events"] if e["type"] == "calc.bound"][0]["payload"]
        self.assertEqual(bound["envelope_rules"], {})
        self.assertEqual(bound["envelope_rule_gap"], {
            "status": "open", "reason": "no_envelope_rule", "fields": ["flow", "wall_thickness"],
        })
        issues = self.gap_issues(self.legacy)
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0]["state"], "open")
        self.assertEqual(issues[0]["affects"], ["calc.old_multi"])

        env = self.cli_json("cases", "envelope", "calc.old_multi", root=self.legacy)["envelope"]
        self.assertEqual(sorted(env["outputs"]), ["flow", "wall_thickness"])
        run = self.cli_json("cases", "run", "calc.old_multi", "--rationale", "run", token_key="admin", root=self.legacy)
        env = run["envelope"]
        self.assertFalse(env["complete"])
        for field, vals in (
            ("flow", {"case.summer": 60.0, "case.winter": 30.0}),
            ("wall_thickness", {"case.summer": 30.0, "case.winter": 15.0}),
        ):
            out = env["outputs"][field]
            self.assertIsNone(out["aggregate"])
            self.assertIsNone(out["value"])
            self.assertEqual(out["reason"], "no_envelope_rule")
            self.assertEqual(out["per_case_values"], vals)

        v = self.cli("validate", "--strict", "--json", root=self.legacy)
        doc = json.loads(v.stdout)
        self.assertEqual(v.returncode, 1, doc)
        self.assertTrue(any("INV-25.no_envelope_rule" in w and "flow" in w and "wall_thickness" in w for w in doc["warnings"]), doc)

        # Declaring explicit rules by rebinding resolves the migration open item.
        self.cli_json(
            "bind-calc", "--id", "calc.old_multi", "-s", "baseline-v1",
            "--tool", "flow_tool", "--tool-version", "1.0", "--input", "id:eq.line",
            "--case-set", "cset.old", "--rebind", "--envelope-rules",
            json.dumps({"flow": {"op": "min"}, "wall_thickness": {"op": "min"}}),
            "--rationale", "declare envelope rules", token_key="admin", root=self.legacy,
        )
        self.assertEqual(self.gap_issues(self.legacy)[0]["state"], "resolved")
        v2 = self.cli("validate", "--json", root=self.legacy)
        self.assertFalse(any("INV-25.no_envelope_rule" in w for w in json.loads(v2.stdout)["warnings"]), v2.stdout)

    def test_migration_with_explicit_rules_cli_and_mcp(self):
        rules = {"flow": {"op": "min"}, "wall_thickness": {"op": "min"}}
        mcp_root = self.base / "legacy_mcp"
        shutil.copytree(self.legacy, mcp_root)

        self.migrate(self.legacy, rules=rules)
        cmd_root = self.root
        self.root = mcp_root
        try:
            _, resp = self.mcp("cases_migrate", {
                "apply": True,
                "case_map": {"old-summer": "case.summer", "old-winter": "case.winter"},
                "case_set": "cset.old", "binding_id": "calc.old_multi",
                "rules": rules, "role": "admin", "actor": "alice.admin", "rationale": "migrate with rules",
            }, token_key="admin")
        finally:
            self.root = cmd_root
        self.assertFalse(resp.get("result", {}).get("isError"), resp)

        for root in (self.legacy, mcp_root):
            with self.subTest(root=root.name):
                self.assertEqual(self.state(root)["bindings"]["calc.old_multi"]["envelope_rules"], rules)
                self.assertEqual(self.gap_issues(root), [])
                run = self.cli_json("cases", "run", "calc.old_multi", "--rationale", "run", token_key="admin", root=root)
                self.assertEqual(run["envelope"]["outputs"]["flow"]["value"], 30.0)
                self.assertTrue(run["envelope"]["complete"], run)
                v = self.cli("validate", "--json", root=root)
                self.assertFalse(any("INV-25.no_envelope_rule" in w for w in json.loads(v.stdout)["warnings"]), v.stdout)

    def test_migration_builder_accepts_rules_alias_and_rejects_conflicts(self):
        from sot_pkg.cases_migrate import build_migration_events, plan_cases_migration
        from tests.rejection_helpers import assertRejected

        st = self.state(self.legacy)
        plan = plan_cases_migration(
            st, case_map={"old-summer": "case.summer", "old-winter": "case.winter"},
            case_set_id="cset.old", binding_id="calc.old_multi",
        )
        args = (st, plan, "alice.admin", "admin", "migrate")
        rules = {"flow": {"op": "min"}}
        evs = build_migration_events(*args, rules=rules)
        bound = [e for e in evs if e["type"] == "calc.bound"][0]
        self.assertEqual(bound["payload"]["envelope_rules"], rules)
        self.assertNotIn("envelope_rule_gap", bound["payload"])
        with assertRejected(self, "INV-25.envelope_rule_required"):
            build_migration_events(*args, envelope_rules={"flow": {"op": "max"}}, rules=rules)


if __name__ == "__main__":
    unittest.main()
