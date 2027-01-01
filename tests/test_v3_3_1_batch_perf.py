"""Contract tests for atomic proposal batches and write performance."""
import copy
import json
import subprocess
import sys
import time
import unittest

from tests import test_v3_3_1 as contract
from tests.rejection_helpers import assert_rejected_result


def create(subject, count=1):
    return {
        "type": "entity.created", "subject": subject, "kind": "equipment",
        "title": subject, "data": {"count": count},
        "rationale": "synthetic batch event", "evidence": ["basis"],
    }


class TestV331Batch(unittest.TestCase):
    setUp = contract.TestV331Contract.setUp
    run_args = contract.TestV331Contract.run_args
    cli = contract.TestV331Contract.cli
    mcp = contract.TestV331Contract.mcp
    events = contract.TestV331Contract.events

    def batch_args(self, items, tx=None, *extra):
        path = self.base / "batch.jsonl"
        path.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf-8")
        args = ["propose", "--batch", "@" + str(path), "--role", "admin"]
        if tx is not None:
            args += ["--tx-id", tx]
        return args + list(extra)

    def log_bytes(self):
        return (self.root / "events" / "events.jsonl").read_bytes()

    def store_files(self):
        out = {}
        for sub in ("events", "entities", "input-sets", "bindings", "views"):
            directory = self.root / sub
            if directory.is_dir():
                for path in directory.rglob("*"):
                    if path.is_file() and path.name != ".events.lock":
                        out[str(path.relative_to(self.root))] = path.read_bytes()
        return out

    def mcp_raw(self, arguments):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
             "params": {"name": "propose", "arguments": arguments}},
        ]
        p = self.run_args("mcp", stdin="\n".join(json.dumps(r) for r in reqs) + "\n")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return next(json.loads(line)["result"] for line in p.stdout.splitlines()
                    if line.strip() and json.loads(line).get("id") == 2)

    def test_batch_writes_dependent_events_atomically_cli_and_mcp(self):
        before = self.events()
        items = [
            create("eq.a"),
            {"type": "entity.revised", "subject": "eq.a", "data": {"count": 2}, "rationale": "revise earlier item"},
            {"type": "entity.created", "subject": "eq.b", "kind": "equipment",
             "payload": {"kind": "equipment", "title": "B", "data": {"count": 3}, "refs": ["eq.a"]},
             "rationale": "reference earlier item"},
        ]
        unchanged = self.log_bytes()
        dry = self.cli(*self.batch_args(items, "dry-batch", "--dry-run"))
        self.assertFalse(dry["appended"])
        self.assertEqual(self.log_bytes(), unchanged)

        out = self.cli(*self.batch_args(items, "cli-batch"))
        self.assertTrue(out["appended"])
        added = self.events()[len(before):]
        self.assertEqual([e["subject"] for e in added], ["eq.a", "eq.a", "eq.b"])
        self.assertEqual([e["tx_id"] for e in added], ["cli-batch:1", "cli-batch:2", "cli-batch:3"])
        self.assertEqual(added[0]["prev_hash"], before[-1]["hash"])
        self.assertEqual(added[1]["prev_hash"], added[0]["hash"])

        mcp_items = [
            create("eq.mcp"),
            {"type": "entity.revised", "subject": "eq.mcp", "data": {"count": 4}, "rationale": "MCP revision"},
        ]
        mcp_out = self.mcp("propose", {"role": "admin", "batch": mcp_items, "tx_id": "mcp-batch"})
        self.assertEqual([e["tx_id"] for e in mcp_out["events"]], ["mcp-batch:1", "mcp-batch:2"])
        self.assertEqual(len(self.events()), len(before) + 5)
        valid = self.cli("validate", "--json")
        self.assertTrue(valid["ok"], valid)
        self.assertTrue(valid["hash_chain_intact"])
        entity = json.loads((self.root / "entities" / "eq.mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(entity["data"]["count"], 4)

    def test_batch_rejected_middle_event_writes_nothing_cli_and_mcp(self):
        self.cli(*self.batch_args([create("eq.seed")], "seed"))
        before = self.store_files()
        bad = [
            create("eq.first"),
            {"type": "entity.created", "subject": "eq.middle", "kind": "equipment",
             "payload": {"kind": "equipment", "title": "Middle", "data": {}, "refs": ["eq.missing"]},
             "rationale": "dangling reference must fail the gate"},
            create("eq.last"),
        ]
        rejected = self.run_args(*self.batch_args(bad, "retry-after-rejection"))
        self.assertEqual(self.store_files(), before)
        assert_rejected_result(self, rejected, "RULE.ref_does_not_exist")
        self.assertIn("batch item 2", rejected.stdout + rejected.stderr)
        mcp_rejected = self.mcp_raw({"role": "admin", "batch": bad, "tx_id": "retry-after-rejection"})
        assert_rejected_result(self, mcp_rejected, "RULE.ref_does_not_exist")
        self.assertEqual(self.store_files(), before)

        unknown = [create("eq.first"),
                   {"type": "entity.revised", "subject": "eq.unknown", "data": {"count": 2}, "rationale": "unknown"},
                   create("eq.last")]
        assert_rejected_result(self, self.run_args(*self.batch_args(unknown, "unknown")), "RULE.cannot_revise_unknown_entity")
        assert_rejected_result(self, self.mcp_raw({"role": "admin", "batch": unknown, "tx_id": "unknown"}),
                               "RULE.cannot_revise_unknown_entity")
        self.assertEqual(self.store_files(), before)

        corrected = [create("eq.first"), create("eq.middle"), create("eq.last")]
        out = self.cli(*self.batch_args(corrected, "retry-after-rejection"))
        self.assertEqual(out["count"], 3)

    def test_batch_retry_is_idempotent_cli_and_mcp(self):
        items = [create("eq.one"), create("eq.two")]
        head = self.events()[-1]["hash"]
        first = self.cli(*self.batch_args(items, "repeat", "--expected-head", head))
        written = self.log_bytes()
        retry = self.cli(*self.batch_args(items, "repeat", "--expected-head", head))
        self.assertTrue(retry["idempotent_replay"])
        self.assertFalse(retry["appended"])
        self.assertEqual(retry["events"], first["events"])
        mcp_retry = self.mcp("propose", {"role": "admin", "batch": items, "tx_id": "repeat"})
        self.assertTrue(mcp_retry["idempotent_replay"])
        self.assertEqual(mcp_retry["events"], first["events"])
        self.assertEqual(self.log_bytes(), written)

        changed = copy.deepcopy(items)
        changed[0]["data"]["count"] = 99
        assert_rejected_result(self, self.run_args(*self.batch_args(changed, "repeat")), "GATE.idempotency_conflict")
        self.assertEqual(self.log_bytes(), written)

        other = [create("eq.auto")]
        auto = self.mcp("propose", {"role": "admin", "batch": other})
        auto_retry = self.mcp("propose", {"role": "admin", "batch": other})
        self.assertTrue(auto_retry["idempotent_replay"])
        self.assertEqual(auto["events"], auto_retry["events"])
        self.assertEqual(len([e for e in self.events() if e["subject"] == "eq.auto"]), 1)


class TestV331Performance(unittest.TestCase):
    setUp = contract.TestV331Contract.setUp
    run_args = contract.TestV331Contract.run_args
    cli = contract.TestV331Contract.cli
    mcp = contract.TestV331Contract.mcp
    events = contract.TestV331Contract.events

    def test_performance_on_1000_event_store(self):
        from sot_pkg import core
        from sot_pkg.perf_cache import replay_cached

        seed = self.cli("propose", "--type", "entity.created", "--subject", "eq.seed",
                        "--kind", "equipment", "--data", '{"count": 10}',
                        "--role", "admin", "--rationale", "seed", "--evidence", "basis")["event"]
        events = self.events()
        template = {k: v for k, v in seed.items() if k not in ("seq", "event_id", "prev_hash", "hash")}
        generated = []
        prev = events[-1]
        while len(events) + len(generated) < 999:
            ev = copy.deepcopy(template)
            index = len(generated)
            ev["subject"] = f"eq.item_{index}"
            if index % 12 == 11:
                ev["subject"] = f"options.set_{index}"
                ev["payload"] = {"kind": "option_set", "title": f"Options {index}",
                                 "data": {"state": "open", "options": ["a", "b"]}}
            prev = core.seal(ev, prev)
            generated.append(prev)
        iset = copy.deepcopy(template)
        iset.update(type="input_set.defined", subject="set-v1",
                    payload={"title": "Set", "members": {"eq.seed": 1}})
        generated.append(core.seal(iset, prev))
        with open(self.root / "events" / "events.jsonl", "a", encoding="utf-8") as f:
            for ev in generated:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        (self.root / "calcs" / "echo_value.py").write_text(
            "import json, sys\n"
            "s = json.load(sys.stdin)\n"
            "print(json.dumps({'observed': s['entities']['eq.seed']['data']['count']}))\n",
            encoding="utf-8",
        )
        self.assertEqual(len(self.events()), 1000)

        w = ["--role", "admin", "--rationale", "performance regression test"]
        commands = [
            ("propose", ["propose", "--type", "entity.created", "--subject", "eq.bench",
                         "--kind", "equipment", "--data", '{"count": 11}', "--evidence", "basis"] + w, 8.0),
            ("option-set create", ["option-set", "create", "options.bench", "--options", '["a","b"]'] + w, 8.0),
            ("bind-calc", ["bind-calc", "--id", "calc.bench", "--input-set", "set-v1",
                           "--tool", "echo-value", "--tool-version", "1.0", "--input", "id:eq.seed"] + w, 12.0),
            ("recompute", ["recompute", "--input-set", "set-v1", "--force"] + w, 12.0),
            ("validate", ["validate", "--json"], 12.0),
        ]
        for name, args, ceiling in commands:
            with self.subTest(command=name):
                start = time.perf_counter()
                try:
                    p = subprocess.run(
                        [sys.executable, str(contract.ROOT / "sot.py"), "--root", str(self.root)] + args,
                        capture_output=True, text=True, cwd=str(self.base), env=self.env, timeout=ceiling,
                    )
                except subprocess.TimeoutExpired:
                    self.fail(f"{name} exceeded the {ceiling:g}s performance ceiling on a 1000-event store")
                elapsed = time.perf_counter() - start
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertLess(elapsed, ceiling, f"{name} took {elapsed:.2f}s")

        # Cached replay must observe appended events and return isolated state.
        all_events = self.events()
        first = replay_cached(all_events[:-1])
        original = copy.deepcopy(first["entities"]["eq.seed"])
        first["entities"]["eq.seed"]["data"]["count"] = -1
        current = replay_cached(all_events)
        self.assertEqual(current, core.replay(all_events))
        self.assertEqual(current["entities"]["eq.seed"], original)
