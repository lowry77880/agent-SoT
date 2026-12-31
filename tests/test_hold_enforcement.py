"""Commit-time enforcement of entity holds and seals across write paths."""
import contextlib
import copy
import json
import io
import os
import shutil
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import sot_pkg as sot  # noqa: E402
from sot_pkg import cli, cli_lifecycle, core, preflight  # noqa: E402
from test_v2_0_alpha2 import init_test_store, run_cli  # noqa: E402

SUB = "assembly.valve"
HOLDS = {
    "hold": ({"data": {"hold": True}}, {"data": {"hold": False}}),
    "sealed": ({"data": {"sealed": True}}, {"data": {"sealed": None}}),
    "tag": ({"data": {}, "tags": ["hold"]}, {"data": {}, "tags": []}),
}


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

class TestHoldEnforcement(unittest.TestCase):
    def setUp(self):
        self.old_root = core.ROOT
        self.tmp = tempfile.mkdtemp(prefix="sot_holds_")
        self.store = init_test_store(self.tmp)
        sot.set_root(self.store)
        self.ok("propose", "--type", "entity.created", "--subject", SUB, "--kind", "assembly",
                "--title", "Valve", "--role", "contributor", "--rationale", "create",
                "--data", json.dumps({"cv": {"governing": "design", "stages": {"design": 1, "purchased": 2}}}))

    def tearDown(self):
        sot.set_root(self.old_root)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = cli.main(["--root", self.store, *args])
            except SystemExit as ex:
                rc = ex.code
        return rc or 0, out.getvalue() + err.getvalue()

    def ok(self, *args):
        rc, out = self.call(*args)
        self.assertEqual(rc, 0, f"{args}\n{out}")
        return out

    def log(self):
        with open(os.path.join(self.store, "events", "events.jsonl"), "rb") as f:
            return f.read()

    def denied(self, *args):
        before = self.log()
        rc, out = self.call(*args)
        assert_rejected_result(self, out, "RULE.hold_seal_violation_reviewer_propose_verify_permissions", returncode=rc)
        self.assertIn("hold/seal violation", out)
        self.assertEqual(before, self.log())
        return out

    def revise(self, payload, role="contributor", subject=SUB, extra=()):
        return ("propose", "--type", "entity.revised", "--subject", subject, "--role", role,
                "--rationale", "test", "--payload", json.dumps(payload), *extra)

    def place(self, kind="hold"):
        self.ok(*self.revise(HOLDS[kind][0], role="reviewer"))

    def entity(self):
        sot.set_root(self.store)
        return core.cached_state()["entities"][SUB]

    def event(self, data=None, role="contributor", subject=SUB, etype="entity.revised", status="Preliminary"):
        return {"type": etype, "subject": subject, "actor": f"{role}.agent", "role": role,
                "rationale": "direct", "evidence": [], "parents": [], "input_set": None,
                "status": status, "payload": {"data": data if data is not None else {"cv": 9}}}

    def stage(self, role="contributor", *extra):
        return ("stage-write", SUB, "cv", "--stage", "design", "--value", "5",
                "--role", role, "--rationale", "stage", *extra)

    def mcp(self, name, args):
        sot.set_root(self.store)
        return sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                       "params": {"name": name, "arguments": args}})["result"]

    def test_all_hold_kinds_block_proposal_and_stage_writes(self):
        for kind, (_, release) in HOLDS.items():
            with self.subTest(kind=kind):
                before = json.loads(self.ok("may-write", SUB, "--role", "contributor"))
                self.assertEqual(before["decision"], "allowed")
                self.place(kind)
                pre = json.loads(self.ok("may-write", SUB, "--role", "contributor"))
                self.assertEqual(pre["decision"], "denied")
                self.denied(*self.stage())
                self.denied(*self.revise({"data": {"cv": 7}}))
                self.denied(*self.revise({"data": {"cv": 7}}, role="admin"))
                self.denied(*self.revise({"data": {"cv": 7}}, extra=("--dry-run",)))
                self.denied("propose", "--type", "status.changed", "--subject", SUB,
                            "--status", "Verified", "--role", "reviewer", "--rationale", "verify")
                self.ok(*self.revise(release, role="reviewer"))
                self.ok(*self.stage())

    def test_authorized_control_only_and_no_combined_release(self):
        self.denied(*self.revise({"data": {"hold": True}}, role="contributor"))
        for kind, (_, release) in HOLDS.items():
            with self.subTest(kind=kind):
                self.place(kind)
                combined = json.loads(json.dumps(release))
                combined["data"]["cv"] = 99
                self.denied(*self.revise(combined, role="contributor"))
                self.denied(*self.revise(release, role="contributor"))
                self.denied(*self.revise(combined, role="reviewer"))
                self.denied("propose", "--type", "entity.revised", "--subject", SUB,
                            "--role", "contributor", "--rationale", "unset", "--unset", "hold",
                            "--data", '{"cv": 10}')
                self.ok(*self.revise(release, role="reviewer"))
                self.assertFalse(preflight.entity_hold_checks(SUB, self.entity()))

        self.ok("propose", "--type", "status.changed", "--subject", SUB, "--status", "Verified",
                "--role", "reviewer", "--rationale", "verify")
        self.place("sealed")
        self.assertEqual(self.entity()["status"], "Verified")
        sim = {"role": "reviewer", "rationale": "release", "recompute_affected": False,
               "revisions": [{"subject": SUB, "data": {"sealed": False}}]}
        self.ok("simulate", "--patch", json.dumps(sim), "--commit")
        self.assertEqual(self.entity()["status"], "Verified")
        self.assertFalse(preflight.entity_hold_checks(SUB, self.entity()))

    def test_locked_legacy_status(self):
        # Simulate a legacy entity state; normal event schemas only allow the standard statuses.
        st = core.clone_state_shallow(core.cached_state())
        st["entities"][SUB] = copy.deepcopy(st["entities"][SUB])
        st["entities"][SUB]["status"] = "Archived"
        ev = core.seal(self.event(), core.state_head_prev(st))
        errors = preflight.check_hold_events(st, [ev])
        self.assertTrue(errors)
        release = core.seal(self.event(role="reviewer", etype="status.changed", data={}), core.state_head_prev(st))
        self.assertEqual(preflight.check_hold_events(st, [release]), [])

    def test_change_requests_and_approvals(self):
        self.ok("cr", "create", "cr.approved", "--targets", SUB, "--role", "contributor", "--rationale", "change")
        self.ok("cr", "transition", "cr.approved", "--to", "approved", "--role", "reviewer", "--rationale", "approve")
        self.ok("cr", "create", "cr.pending", "--targets", SUB, "--role", "contributor", "--rationale", "change")
        self.place()
        self.denied("cr", "transition", "cr.pending", "--to", "approved", "--role", "reviewer", "--rationale", "approve")
        self.denied(*self.revise({"data": {"cv": 8}}, extra=("--change-request", "cr.approved")))
        self.denied(*self.stage("contributor", "--change-request", "cr.approved"))
        self.denied("approve", SUB, "--decision", "approved", "--role", "reviewer", "--rationale", "approve")
        sim = {"role": "reviewer", "rationale": "approve", "recompute_affected": False,
               "revisions": [{"subject": "cr.pending", "data": {"cr_status": "approved"}}]}
        self.denied("simulate", "--patch", json.dumps(sim), "--commit", "--allow-warnings")
        # Rejecting or recording a pending request remains possible.
        self.ok("cr", "transition", "cr.pending", "--to", "rejected", "--role", "reviewer", "--rationale", "reject")
        self.ok(*self.revise(HOLDS["hold"][1], role="reviewer"))
        self.ok(*self.revise({"data": {"cv": 8}}, extra=("--change-request", "cr.approved")))

    def test_direct_appends_and_atomic_transactions(self):
        # A hold placed earlier in the same batch applies to later events.
        batch = [self.event({"hold": True}, role="reviewer"), self.event({"cv": 9})]
        before = self.log()
        with assertRejected(self, "RULE.hold_seal_violation_reviewer_propose_verify_permissions", legacy_regex="hold/seal violation"):
            sot.append_events_batch(batch)
        self.assertEqual(before, self.log())

        sim = {"role": "reviewer", "rationale": "transaction", "recompute_affected": False,
               "revisions": [{"subject": SUB, "data": {"sealed": True}},
                             {"subject": SUB, "data": {"cv": 9}}]}
        self.denied("simulate", "--patch", json.dumps(sim), "--commit", "--allow-warnings")

        self.place()
        before = self.log()
        for dry in (False, True):
            with assertRejected(self, "RULE.hold_seal_violation_reviewer_propose_verify_permissions", legacy_regex="hold/seal violation"):
                sot.append_event(self.event(), dry_run=dry)
        path = os.path.join(self.tmp, "events.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([self.event({"cv": 3})], f)
        p = run_cli(self.store, "append", path)
        assert_rejected_result(self, p, "RULE.hold_seal_violation_reviewer_propose_verify_permissions")
        self.assertIn("hold/seal violation", p.stdout + p.stderr)
        self.assertEqual(before, self.log())

        sim = {"role": "contributor", "rationale": "transaction", "recompute_affected": False,
               "entities": [{"subject": "assembly.new", "kind": "assembly", "title": "New", "data": {}}],
               "revisions": [{"subject": SUB, "data": {"hold": False, "cv": 9}}]}
        self.denied("simulate", "--patch", json.dumps(sim), "--commit", "--allow-warnings")
        self.assertNotIn("assembly.new", core.cached_state()["entities"])

    def test_mcp_writes(self):
        self.place("sealed")
        before = self.log()
        calls = [
            ("propose", {"type": "entity.revised", "subject": SUB, "role": "contributor",
                         "rationale": "mcp", "data": {"hold": False, "cv": 3}}),
            ("stage-write", {"subject": SUB, "field": "cv", "stage": "design", "value": 4,
                             "role": "contributor", "rationale": "mcp"}),
            ("simulate", {"commit": True, "patch": {"role": "contributor", "rationale": "mcp",
                          "recompute_affected": False, "revisions": [{"subject": SUB, "data": {"cv": 3}}]}}),
        ]
        for name, args in calls:
            with self.subTest(tool=name):
                res = self.mcp(name, args)
                assert_rejected_result(self, res, "RULE.hold_seal_violation_reviewer_propose_verify_permissions")
                self.assertIn("hold/seal violation", json.dumps(res))
                self.assertEqual(before, self.log())
        res = self.mcp("propose", {"type": "entity.revised", "subject": SUB, "role": "reviewer",
                                   "rationale": "release", "data": {"sealed": False}})
        self.assertFalse(res.get("isError"), res)
        self.assertFalse(preflight.entity_hold_checks(SUB, self.entity()))

    def stage_args(self, value=40, stage="purchased"):
        return SimpleNamespace(role="contributor", subject=SUB, field="cv", value=json.dumps(value),
                               stage=stage, rationale="concurrent", actor=None, evidence=None)

    def test_hold_added_between_read_and_commit(self):
        orig = cli_lifecycle.append_event

        def interleave(ev, **kw):
            sot.append_event(self.event({"hold": True}, role="reviewer"))
            return orig(ev, **kw)

        with mock.patch.object(cli_lifecycle, "append_event", side_effect=interleave):
            with contextlib.redirect_stdout(io.StringIO()):
                with assertRejected(self, "GATE.subject_conflict"):
                    cli_lifecycle.cmd_stage_write(self.stage_args())
        self.assertTrue(self.entity()["data"]["hold"])
        self.assertEqual(self.entity()["data"]["cv"]["stages"]["purchased"], 2)

    def test_stage_write_concurrency_and_history(self):
        orig = cli_lifecycle.append_event

        def interleave(ev, **kw):
            other = self.event({"cv": {"governing": "design", "stages": {"design": 1, "purchased": 2, "as_built": 99}}})
            sot.append_event(other)
            return orig(ev, **kw)

        with mock.patch.object(cli_lifecycle, "append_event", side_effect=interleave):
            with contextlib.redirect_stdout(io.StringIO()):
                with assertRejected(self, "GATE.subject_conflict", exc_type=core.SubjectConflictError):
                    cli_lifecycle.cmd_stage_write(self.stage_args())
        self.assertEqual(self.entity()["data"]["cv"]["stages"]["as_built"], 99)

        # Sequential revisions remain allowed and retain earlier values in the log.
        self.ok(*self.stage())
        self.ok("stage-write", SUB, "cv", "--stage", "design", "--value", "6",
                "--role", "contributor", "--rationale", "revise")
        values = [e["payload"]["data"]["cv"]["stages"]["design"] for e in core.load_events()
                  if e["subject"] == SUB and isinstance((e.get("payload") or {}).get("data", {}).get("cv"), dict)]
        self.assertIn(5, values)
        self.assertIn(6, values)

    def test_historical_events_still_replay(self):
        # Build a pre-enforcement history directly; replay must not reapply new write rules.
        sot.set_root(self.store)
        path = os.path.join(self.store, "events", "events.jsonl")
        events = core.load_events()
        prev = core.state_head_prev(core.cached_state())
        with open(path, "a", encoding="utf-8") as f:
            for ev in (self.event({"hold": True}, role="contributor"), self.event({"cv": 3})):
                prev = core.seal(ev, prev)
                f.write(json.dumps(prev) + "\n")
        core.invalidate_state_cache()
        before = self.log()
        st = core.replay(core.load_events())
        self.assertEqual(sot.validate(st)[0], [])
        self.assertEqual(st["entities"][SUB]["data"]["cv"], 3)
        self.denied(*self.revise({"data": {"cv": 4}}))
        self.assertEqual(before, self.log())
        self.assertEqual(len(core.load_events()), len(events) + 2)
        # The same legacy store still accepts a write by an authorized reviewer.
        self.ok(*self.revise({"data": {"hold": False}}, role="reviewer"))


if __name__ == "__main__":
    unittest.main()
