"""Contract test for early calculation input selector validation."""
import argparse
import json
import time
import unittest
from unittest import mock

from tests import test_v3_3_1 as contract
from tests.rejection_helpers import assert_rejected_result


class TestV331Selectors(unittest.TestCase):
    setUp = contract.TestV331Contract.setUp
    run_args = contract.TestV331Contract.run_args
    cli = contract.TestV331Contract.cli
    mcp = contract.TestV331Contract.mcp
    events = contract.TestV331Contract.events
    write = contract.TestV331Contract.write
    propose = contract.TestV331Contract.propose

    def test_bind_calc_rejects_bad_selector_before_replay_cli_and_mcp(self):
        self.propose("entity.created", "eq.sample", "--kind", "equipment")
        self.propose("input_set.defined", "set-v1", "--payload", {"title": "Set", "members": {"eq.sample": 1}})
        log = self.root / "events" / "events.jsonl"
        before = log.read_bytes()
        common = {"id": "calc.sample", "input_set": "set-v1", "tool": "manual",
                  "tool_version": "1.0", "role": "admin", "rationale": "selector test"}

        def args(selector):
            return ["bind-calc", "--id", "calc.sample", "--input-set", "set-v1",
                    "--tool", "manual", "--tool-version", "1.0", "--input", selector,
                    "--role", "admin", "--rationale", "selector test", "--dry-run"]

        for selector in ("entity:eq.sample", "id:", '[', '[{"selector": "entity:eq.sample"}]'):
            with self.subTest(selector=selector):
                start = time.perf_counter()
                p = self.run_args(*args(selector))
                elapsed = time.perf_counter() - start
                assert_rejected_result(self, p, "RULE.bad_selector")
                self.assertIn("id:<entity_id>", p.stderr + p.stdout)
                self.assertIn("calc:<binding_id>", p.stderr + p.stdout)
                self.assertLess(elapsed, 2.0)

        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "bind-calc", "arguments": dict(common, input=["entity:eq.sample"], dry_run=True)}},
        ]
        p = self.run_args("mcp", stdin="".join(json.dumps(r) + "\n" for r in requests))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        result = next(json.loads(line)["result"] for line in p.stdout.splitlines()
                      if line.strip() and json.loads(line).get("id") == 2)
        assert_rejected_result(self, result, "RULE.bad_selector")

        from sot_pkg import cli_write
        namespace = argparse.Namespace(role="admin", inputs=["entity:eq.sample"])
        with mock.patch.object(cli_write, "check_role"), mock.patch.object(cli_write, "load_events", side_effect=AssertionError("log was read")) as loaded:
            with mock.patch.object(cli_write, "replay_cached", side_effect=AssertionError("log was replayed")) as replayed:
                from tests.rejection_helpers import assertRejected
                with assertRejected(self, "RULE.bad_selector"):
                    cli_write.cmd_bind_calc(namespace)
                loaded.assert_not_called()
                replayed.assert_not_called()

        for selector in ("id:eq.sample", "kind:equipment", "eq.sample", '[{"set_query": {"kind": "equipment"}}]'):
            out = self.cli(*args(selector))
            self.assertTrue(out.get("dry_run"), out)
        self.assertEqual(log.read_bytes(), before)
