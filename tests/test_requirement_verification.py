"""SE-1: independent, evidence-backed requirement verification."""
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import sot_pkg as sot  # noqa: E402
from sot_pkg import cli, core, schema_check, sync  # noqa: E402

REQ = "requirement.se1"
SYS = "system.se1"
PRED = {"kind": "predicate", "ref": REQ}


class TestRequirementVerification(unittest.TestCase):
    def setUp(self):
        self.old_root = core.ROOT
        self.tmp = tempfile.mkdtemp(prefix="sot_vv_")
        self.store = os.path.join(self.tmp, "store")
        shutil.copytree(os.path.join(REPO, "fixtures", "governance-demo"), self.store)
        sot.set_root(self.store)
        self.write("entity.created", SYS, {"kind": "material", "title": "SE1", "data": {"design_pressure": 18}})

    def tearDown(self):
        sot.set_root(self.old_root)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def event(self, typ, subject, payload, actor="designer", role="lead_eng", status="Preliminary"):
        return {"type": typ, "subject": subject, "actor": actor, "role": role,
                "rationale": "verification test", "evidence": [], "parents": [],
                "input_set": None, "status": status, "payload": copy.deepcopy(payload)}

    def write(self, typ, subject, payload, **kw):
        sot.set_root(self.store)
        return sot.append_event(self.event(typ, subject, payload, **kw))

    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                rc = cli.main(["--root", self.store, *args])
            except SystemExit as ex:
                rc = ex.code
        sot.set_root(self.store)
        return rc or 0, out.getvalue() + err.getvalue()

    def requirement(self, methods=("analysis",), **extra):
        d = {
            "statement": "design pressure shall be >= 16",
            "req_status": "approved",
            "target": [SYS],
            "constraints": [{"field": "design_pressure", "op": ">=", "value": 16}],
            "verification_plan": [
                {"id": f"vp{i + 1}", "method": m, "criteria": "all"} for i, m in enumerate(methods)
            ],
        }
        d.update(extra)
        self.write("requirement.defined", REQ, {"kind": "requirement", "title": "Pressure", "data": d})

    def vv(self, evidence=None, method="analysis", plan="vp1", actor="verifier", role="safety_reviewer",
           result="pass"):
        return self.event("vv.recorded", REQ, {
            "purpose": "verification", "plan_id": plan, "method": method, "result": result,
            "evidence": [PRED] if evidence is None else evidence,
        }, actor=actor, role=role)

    def state(self):
        sot.set_root(self.store)
        return core.cached_state()

    def log(self):
        with open(os.path.join(self.store, "events", "events.jsonl"), "rb") as f:
            return f.read()

    def denied(self, ev, text=None):
        before = self.log()
        sot.set_root(self.store)
        with self.assertRaises(core.SotError) as cm:
            sot.append_event(ev)
        self.assertEqual(before, self.log())
        if text:
            self.assertIn(text, str(cm.exception))
        return str(cm.exception)

    def row(self):
        from sot_pkg.governance import build_traceability_matrix
        return next(r for r in build_traceability_matrix(self.state())["rows"] if r["requirement_id"] == REQ)

    def record(self, sid, kind, actor="tester", **extra):
        data = {"record_type": kind, "requirement": REQ, "targets": [SYS], "result": "pass"}
        if kind == "test":
            data.update(procedure="pressure procedure", conditions="ambient", measurements={"pressure": 18})
        elif kind == "inspection":
            data.update(inspected_item=SYS, revision=self.state()["entities"][SYS]["version"],
                        findings="nameplate inspected")
        elif kind == "demonstration":
            data.update(scenario="hold pressure", event=self.state()["entities"][SYS]["history"][-1])
        data.update(extra)
        self.write("entity.created", sid, {"kind": "document", "title": sid, "data": data},
                   actor=actor, role="safety_reviewer")

    def waive(self, wid="waiver.se1", **extra):
        p = {"requirement": REQ, "targets": [SYS], "basis": {"requirement_version": 1},
             "residual_risk": "accepted deviation", "requested_by": "designer", "expires_at": "2099-01-01"}
        p.update(extra)
        return self.write("waiver.granted", wid, p, actor="approver", role="safety_reviewer")

    def calc(self, bid="calc.se1", result=None, target=SYS):
        from sot_pkg.calcs_dag import select_inputs
        st = self.state()
        if "se1-live" not in st["input_sets"]:
            self.write("input_set.defined", "se1-live", {"kind": "baseline", "members": "*", "overrides": {}})
        inputs = [{"selector": "id:" + target}]
        engine = {"name": "check", "version": "1"}
        ih = core.sha(select_inputs(core.resolve_head(self.state()), inputs, st=self.state(), exclude_binding_id=bid))
        base = {"engine": engine, "inputs": inputs, "input_hash": ih}
        ev = self.event("calc.bound", bid, dict(base, expects=[], run_state="pending_run"),
                        actor="calculator", role="admin")
        ev["input_set"] = "se1-live"
        sot.append_event(ev)
        run = self.event("calc.run_recorded", bid,
                         {"input_hash": ih, "run_state": "complete",
                          "result": {"passed": True} if result is None else result},
                         actor="calculator", role="admin", status="Calculated")
        run["input_set"] = "se1-live"
        return sot.append_event(run)

    def test_original_self_verification_is_rejected_on_all_write_paths(self):
        self.write("entity.revised", SYS, {"data": {"design_pressure": 10}})
        bad = {"method": "guesswork", "status": "passed", "evidence": []}
        data = {"statement": "pressure >= 16", "req_status": "approved", "target": [SYS],
                "constraints": [{"field": "design_pressure", "op": ">=", "value": 16}], "verification": bad}
        self.denied(self.event("requirement.defined", REQ, {"kind": "requirement", "title": "Pressure", "data": data}),
                    "verification violation")
        self.requirement()
        self.denied(self.vv(evidence=[], method="guesswork", actor="designer", role="lead_eng"))
        rev = self.event("entity.revised", REQ, {"data": {"verification": bad}})
        self.denied(rev, "vv.recorded")
        self.denied(self.event("status.changed", REQ, {"status": "Verified"}, status="Verified"), "vv.recorded")
        self.denied(self.event("entity.revised", REQ, {"data": {"req_status": "verified"}}), "vv.recorded")

        before = self.log()
        with self.assertRaisesRegex(core.SotError, "verification violation"):
            sot.append_events_batch([rev], dry_run=True)
        path = os.path.join(self.tmp, "append.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([rev], f)
        rc, out = self.call("append", path)
        self.assertNotEqual(rc, 0, out)
        self.assertIn("verification violation", out)

        sim = {"role": "lead_eng", "actor": "designer", "rationale": "bypass", "recompute_affected": False,
               "revisions": [{"subject": REQ, "data": {"verification": bad}}]}
        rc, out = self.call("simulate", "--patch", json.dumps(sim), "--commit", "--allow-warnings")
        self.assertIn("verification violation", out)

        res = sot.handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {
            "name": "propose", "arguments": {"type": "entity.revised", "subject": REQ, "role": "lead_eng",
                                             "actor": "designer", "rationale": "mcp",
                                             "data": {"verification": bad}}}})["result"]
        self.assertTrue(res.get("isError"), res)
        self.assertIn("verification violation", json.dumps(res))

        rc, out = self.call("may-write", REQ + ".verification", "--role", "lead_eng", "--actor", "designer")
        self.assertEqual(json.loads(out)["decision"], "denied", out)
        self.assertEqual(before, self.log())

    def test_independent_analysis_and_later_change(self):
        self.requirement()
        ev = self.state()["entities"][REQ]
        version = ev["version"]
        rc, out = self.call("propose", "--type", "vv.recorded", "--subject", REQ, "--role", "safety_reviewer",
                            "--actor", "verifier", "--rationale", "independent check",
                            "--payload", json.dumps(self.vv()["payload"]))
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.state()["entities"][REQ]["version"], version)
        row = self.row()
        self.assertEqual(row["verification"]["status"], "passed")
        self.assertFalse(row["verification"]["suspect"])
        rec = self.state()["entities"][REQ]["vv_results"]["vp1"]
        self.assertEqual(rec["verifier"], "verifier")
        self.assertEqual(rec["requirement_version"], version)

        self.write("entity.revised", SYS, {"data": {"design_pressure": 20}})
        self.assertTrue(self.row()["verification"]["suspect"])
        # Restoring the old value does not silently restore the old verification.
        self.write("entity.revised", SYS, {"data": {"design_pressure": 18}})
        self.assertEqual(self.row()["verification"]["status"], "stale")
        self.denied(self.event("suspect.confirmed", REQ, {"field": "verification", "source_id": REQ,
                                                         "confirmed_revision": "v1"}), "confirm-suspect")
        sot.append_event(self.vv())
        self.assertEqual(self.row()["verification"]["status"], "passed")
        self.write("entity.revised", REQ, {"data": {"statement": "revised pressure requirement"}})
        self.assertTrue(self.row()["verification"]["suspect"])

    def test_independence_and_authority(self):
        self.requirement()
        self.denied(self.vv(actor="designer", role="lead_eng"), "separation of duties")
        self.denied(self.vv(actor=" Designer ", role="lead_eng"), "separation of duties")
        self.write("entity.revised", SYS, {"data": {"design_pressure": 19}}, actor="other.designer", role="lead_eng")
        self.denied(self.vv(actor="other.designer"), "separation of duties")
        self.denied(self.vv(actor="other.engineer", role="design_eng"), "verify_requirement")
        self.write("entity.revised", REQ, {"data": {"statement": "edited"}}, actor="editor")
        self.denied(self.vv(actor="editor"), "separation of duties")
        self.record("doc.test", "test", actor="verifier")
        self.denied(self.vv(evidence=["doc.test"]), "does not match")

    def test_evidence_required_and_matching(self):
        self.requirement(methods=("analysis", "test", "inspection", "demonstration"))
        self.denied(self.vv(evidence=[]), "requires evidence")
        self.denied(self.vv(evidence=["made up"]), "not a stored")
        self.denied(self.vv(method="test"), "differs from planned method")
        self.denied(self.vv(plan="vp2", method="test"), "does not match verification method")
        self.denied(self.vv(evidence=["predicate:requirement.header_min_id"]), "does not belong")
        self.record("doc.failed", "test", result="fail")
        self.denied(self.vv(evidence=["doc.failed"], plan="vp2", method="test"), "not a passing")
        self.record("doc.incomplete", "test", conditions="")
        self.denied(self.vv(evidence=["doc.incomplete"], plan="vp2", method="test"), "conditions")
        self.record("doc.unrelated", "test", requirement="requirement.header_min_id")
        self.denied(self.vv(evidence=["doc.unrelated"], plan="vp2", method="test"), "does not identify")
        self.record("doc.test", "test", actor="verifier")
        self.denied(self.vv(evidence=["doc.test"], plan="vp2", method="test"), "author of evidence")
        self.record("doc.test2", "test")
        self.record("doc.inspect", "inspection")
        self.record("doc.demo", "demonstration")
        sot.append_event(self.vv())
        self.assertEqual(self.row()["verification"]["status"], "unverified")
        sot.append_events_batch([
            self.vv(evidence=["doc.test2"], plan="vp2", method="test"),
            self.vv(evidence=["doc.inspect"], plan="vp3", method="inspection"),
            self.vv(evidence=["doc.demo"], plan="vp4", method="demonstration"),
        ])
        self.assertEqual(self.row()["verification"]["status"], "passed")
        self.write("entity.revised", "doc.test2", {"data": {"measurements": {"pressure": 17}}},
                   actor="tester", role="safety_reviewer")
        self.assertEqual(self.row()["verification"]["status"], "stale")

    def test_failing_predicate_requires_valid_covering_waiver(self):
        self.requirement()
        self.write("entity.revised", SYS, {"data": {"design_pressure": 10}})
        self.denied(self.vv(), "linked predicate is failing")
        self.waive("waiver.other", requirement="requirement.header_flow_cap")
        self.denied(self.vv(evidence=["waiver.other"]), "does not cover")
        self.waive("waiver.expired", expires_at="2020-01-01")
        self.denied(self.vv(evidence=["waiver.expired"]), "expired")
        self.waive("waiver.self", requested_by="approver")
        self.denied(self.vv(evidence=["waiver.self"]), "own requester")
        self.waive()
        sot.append_event(self.vv(evidence=["waiver.se1"]))
        self.assertEqual(self.row()["verification"]["status"], "waived")
        from sot_pkg.governance import build_traceability_matrix
        later = build_traceability_matrix(self.state(), eval_time="2100-01-01")
        row = next(r for r in later["rows"] if r["requirement_id"] == REQ)
        self.assertEqual(row["verification"]["status"], "stale")
        self.write("waiver.closed", "waiver.se1", {}, actor="approver", role="safety_reviewer")
        self.assertEqual(self.row()["verification"]["status"], "stale")
        self.denied(self.vv(evidence=["waiver.se1"]), "closed")

    def test_calculation_evidence(self):
        self.requirement()
        run = self.calc()
        self.denied(self.vv(evidence=[run["event_id"]], actor="calculator", role="admin"), "author of calculation")
        sot.append_event(self.vv(evidence=[run["event_id"]]))
        self.assertEqual(self.row()["verification"]["status"], "passed")
        b = self.state()["bindings"]["calc.se1"]
        rerun = self.event("calc.run_recorded", "calc.se1",
                           {"input_hash": b["input_hash"], "run_state": "complete", "result": {"passed": False}},
                           actor="calculator", role="admin", status="Calculated")
        rerun["input_set"] = "se1-live"
        sot.append_event(rerun)
        self.assertTrue(self.row()["verification"]["suspect"])
        self.denied(self.vv(evidence=[run["event_id"]]), "superseded")
        self.denied(self.vv(evidence=["calc.se1"]), "did not pass")

    def test_batch_override_candidate_and_plan_checks(self):
        self.requirement()
        before = self.log()
        with self.assertRaisesRegex(core.SotError, "same batch"):
            sot.append_events_batch([
                self.vv(),
                self.event("entity.revised", SYS, {"data": {"design_pressure": 20}}),
            ])
        self.assertEqual(before, self.log())
        self.denied(self.event("input_set.defined", "se1-override",
            {"kind": "baseline", "members": "*", "overrides": {REQ: {"verification": {"method": "analysis", "status": "passed"}}}}),
            "input-set override")
        self.record("doc.candidate", "test", measurements={"pressure": {"posture": "candidate", "value": 18}})
        self.write("entity.revised", REQ, {"data": {"verification_plan": [
            {"id": "vp1", "method": "test", "criteria": "all"}]}})
        self.denied(self.vv(evidence=["doc.candidate"], method="test"), "unconfirmed candidate")
        self.denied(self.event("entity.revised", REQ, {"data": {"verification_plan": [
            {"id": "bad", "method": "guesswork"}]}}), "invalid verification method")

    def test_delta_import_checks_new_and_preserves_history(self):
        self.requirement()
        sot.append_event(self.vv())
        events = copy.deepcopy(core.load_events())
        # Construct a separate receiver at the prefix before this test's requirement.
        idx = next(i for i, e in enumerate(events) if e["subject"] == REQ)
        receiver = os.path.join(self.tmp, "receiver")
        shutil.copytree(self.store, receiver)
        with open(os.path.join(receiver, "events", "events.jsonl"), "w", encoding="utf-8") as f:
            for e in events[:idx]:
                f.write(json.dumps(e))
                f.write(chr(10))
        for sub in ("snapshots",):
            shutil.rmtree(os.path.join(receiver, sub), ignore_errors=True)
        sot.set_root(receiver)
        from sot_pkg import snapshots
        snapshots.clear_snapshot()
        core.invalidate_state_cache()
        delta = None
        sot.set_root(self.store)
        delta = sync.export_delta(events[idx - 1]["event_id"])

        bad = copy.deepcopy(delta)
        last = bad["events"][-1]
        last["actor"] = "designer"
        last.pop("hash")
        prev = bad["events"][-2]
        sealed = core.seal(last, prev)
        bad["events"][-1] = sealed
        bad["head_hash"] = sealed["hash"]
        bad["digest"] = core.sha([e["hash"] for e in bad["events"]])

        sot.set_root(receiver)
        with self.assertRaisesRegex(core.SotError, "separation of duties"):
            sync.import_delta(bad)
        res = sync.import_delta(delta)
        self.assertEqual(res["applied"], len(delta["events"]))
        self.assertEqual(self.row_receiver(receiver)["verification"]["status"], "passed")

    def row_receiver(self, receiver):
        from sot_pkg.governance import build_traceability_matrix
        sot.set_root(receiver)
        return next(r for r in build_traceability_matrix(core.cached_state())["rows"]
                    if r["requirement_id"] == REQ)

    def test_historical_legacy_verification_replays_unchanged(self):
        before = self.log()
        st = core.replay(core.load_events())
        self.assertNotIn("vv_results", st["entities"]["requirement.loop_pressure"])
        self.assertEqual(st["entities"]["requirement.loop_pressure"]["data"]["verification"]["status"], "passed")
        errors, _ = schema_check.validate(st)
        self.assertEqual(errors, [])
        self.assertEqual(before, self.log())
        # A legacy requirement remains editable for unrelated changes and can be reverified independently.
        self.write("entity.revised", "requirement.loop_pressure", {"data": {}, "title": "Renamed"})
        self.denied(self.event("entity.revised", "requirement.loop_pressure", {"data": {
            "verification": {"method": "analysis", "status": "passed", "evidence": []}}}), "vv.recorded")


if __name__ == "__main__":
    unittest.main()
