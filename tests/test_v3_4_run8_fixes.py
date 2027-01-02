"""Contract & regression tests for Blind Run 8 (Ironwood Steelworks) product fixes (2a-2e)."""
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "tests") not in sys.path:
    sys.path.insert(0, str(ROOT / "tests"))

from rejection_helpers import assert_rejected_result

SOT = str(ROOT / "sot.py")


class TestRun8ProductFixes(unittest.TestCase):
    def _write_principals(self, td):
        pfile = Path(td) / "principals.json"
        pfile.write_text(json.dumps({
            "tok-admin": {
                "principal_id": "human:admin", "actor": "marta.kowalski", "principal_type": "human",
                "roles": ["admin", "approver", "reviewer", "qualifier", "contributor", "engineer"],
            },
            "tok-approver": {
                "principal_id": "human:approver", "actor": "grant.mercer", "principal_type": "human",
                "roles": ["approver", "reviewer", "contributor", "engineer"],
            },
            "tok-qualifier": {
                "principal_id": "human:qualifier", "actor": "meera.patel", "principal_type": "human",
                "roles": ["qualifier", "reviewer", "contributor"],
            },
            "tok-reviewer": {
                "principal_id": "human:reviewer", "actor": "tobias.brandt", "principal_type": "human",
                "roles": ["reviewer", "contributor"],
            },
            "tok-agent-contrib": {
                "principal_id": "agent:contrib", "actor": "ash", "principal_type": "agent",
                "roles": ["contributor"],
            },
            "tok-agent-reviewer": {
                "principal_id": "agent:reviewer", "actor": "flint", "principal_type": "agent",
                "roles": ["reviewer"],
            },
            "tok-agent-qual": {
                "principal_id": "agent:qual", "actor": "cinder", "principal_type": "agent",
                "roles": ["qualifier"],
            },
            "tok-agent-approver": {
                "principal_id": "agent:approver", "actor": "slag", "principal_type": "agent",
                "roles": ["approver"],
            },
        }), encoding="utf-8")
        return str(pfile)

    def _run(self, store, *args, pfile=None, token=None):
        cmd = [sys.executable, SOT, "--root", str(store)]
        if pfile:
            cmd += ["--principals-file", str(pfile)]
        if token is not None:
            cmd += ["--principal-token", str(token)]
        cmd += list(args)
        return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)

    def _ok(self, store, *args, pfile=None, token=None):
        p = self._run(store, *args, pfile=pfile, token=token)
        self.assertEqual(p.returncode, 0, f"CLI failed {args}:\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
        return json.loads(p.stdout)

    def _init_store(self, td, pfile, name="store"):
        store = Path(td) / name
        p = subprocess.run([sys.executable, SOT, "init", str(store), "--name", name, "--v3"], cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, f"init failed: {p.stderr}")
        for subcmd in [
            ("governed-reads", "migrate", "--apply", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "enable gr"),
            ("calc-qual", "migrate", "--apply", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "enable cq"),
            ("store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "opt in"),
            ("cases", "migrate", "--apply", "--role", "admin", "--actor", "marta.kowalski", "--rationale", "migrate cases"),
        ]:
            self._ok(store, *subcmd, pfile=pfile, token="tok-admin")
        self._ok(
            store, "propose", "--type", "input_set.defined", "--subject", "set-main",
            "--payload", json.dumps({"title": "Main Set"}), "--role", "admin", "--actor", "marta.kowalski",
            "--rationale", "create set-main", pfile=pfile, token="tok-admin",
        )
        return store

    def _write_calc(self, store, name, code):
        cdir = Path(store) / "calcs"
        cdir.mkdir(parents=True, exist_ok=True)
        sp = cdir / f"{name}.py"
        sp.write_text(code, encoding="utf-8")
        return f"calcs/{name}.py", hashlib.sha256(code.encode("utf-8")).hexdigest()

    def _qualify_calc(self, store, pfile, tool_id, sha):
        cid = f"calculator:{tool_id}"
        self._ok(store, "calc-qual", "register", cid, "--title", cid, "--role", "contributor", "--actor", "ash", pfile=pfile, token="tok-agent-contrib")
        self._ok(
            store, "calc-qual", "publish", cid, "--version", "1.0.0", "--code-sha256", sha,
            "--method-basis", "test", "--validity-envelope", json.dumps({"gas_flow": {"min": 0, "max": 10000}}),
            "--reference-cases", json.dumps([{"name": "ref", "inputs": {"gas_flow": 100}, "expected": {"ok": True}, "passed": True}]),
            "--role", "contributor", "--actor", "ash", pfile=pfile, token="tok-agent-contrib",
        )
        self._ok(store, "calc-qual", "submit-review", cid, "--version", "1.0.0", "--role", "contributor", "--actor", "ash", pfile=pfile, token="tok-agent-contrib")
        self._ok(store, "calc-qual", "qualify", cid, "--version", "1.0.0", "--role", "qualifier", "--actor", "meera.patel", pfile=pfile, token="tok-qualifier")

    # ── 2a: Read semantics (E08.2, E08.5, E19.6) ──
    def test_2a_read_modes_baseline_governing_head_for_single_and_multicase(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2a")
            self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.eaf",
                "--kind", "equipment", "--title", "EAF",
                "--data", json.dumps({"gas_flow": 100.0, "unacc_temp": 650.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "seed",
                "--evidence", "document:seed",
                pfile=pfile, token="tok-agent-contrib",
            )
            rel, sha = self._write_calc(store, "scale_calc", (
                "import json, sys\n"
                "inp = json.load(sys.stdin)\n"
                "d = ((inp.get('inputs') or {}).get('eq.eaf') or {}).get('data') or {}\n"
                "g = float(d.get('gas_flow', 0.0))\n"
                "print(json.dumps({'power_kw': {'v': round(g * 2.0, 2), 'unit': 'kW'}}))\n"
            ))
            self._qualify_calc(store, pfile, "scale_calc", sha)
            acc_gf = self._ok(
                store, "governed-reads", "accept", "eq.eaf", "--field", "gas_flow",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept gas_flow",
                pfile=pfile, token="tok-approver",
            )

            # Define & activate a second case + case-set
            self._ok(
                store, "case", "define", "case.peak", "--category", "normal",
                "--overrides", json.dumps({"eq.eaf": {"gas_flow": 150.0}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "c2",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "case", "activate", "case.peak", "--reason", "approved",
                "--role", "approver", "--actor", "grant.mercer",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "case-set", "define", "cset.ops", "--mode", "dynamic", "--categories", "normal",
                "--role", "contributor", "--actor", "ash", "--rationale", "cs",
                pfile=pfile, token="tok-agent-contrib",
            )

            # Single-case binding + multi-case binding
            self._ok(
                store, "bind-calc", "--id", "calc.single", "--input-set", "set-main",
                "--tool", "scale_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:scale_calc", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.eaf",
                "--role", "contributor", "--actor", "ash", "--rationale", "bind single",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "recompute", "-s", "set-main", "--binding", "calc.single",
                "--role", "contributor", "--actor", "ash", "--rationale", "run single",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "bind-calc", "--id", "calc.mc", "--input-set", "set-main",
                "--case-set", "cset.ops", "--tool", "scale_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:scale_calc", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.eaf",
                "--envelope-rules", json.dumps({"power_kw": {"op": "max", "unit": "kW"}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "bind mc",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "cases", "run", "calc.mc",
                "--role", "contributor", "--actor", "ash", "--rationale", "run mc",
                pfile=pfile, token="tok-agent-contrib",
            )

            # E08.2: head read marks unaccepted values provisional
            h_ent = self._ok(store, "read", "eq.eaf", "--read-mode", "head", pfile=pfile, token="tok-admin")
            gf = ((h_ent.get("result") or {}).get("governed_fields") or {}).get("unacc_temp") or {}
            self.assertIn("provisional", gf.get("statuses") or [], h_ent)
            h_single = self._ok(store, "read", "calc.single", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertIn("provisional", (h_single["result"].get("inline_statuses") or []) + [h_single["result"].get("inline_status")], h_single)
            h_mc = self._ok(store, "read", "calc:calc.mc@case:case.normal", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertIn("provisional", (h_mc["result"].get("statuses") or []) + [h_mc["result"].get("status")], h_mc)

            # E08.5: governing read returns null + candidate-only for unaccepted calc results
            g_single = self._ok(store, "read", "calc.single", "--read-mode", "governing", pfile=pfile, token="tok-admin")
            self.assertIsNone(g_single["result"]["result"])
            self.assertIn("candidate-only", g_single["result"].get("inline_statuses") or [], g_single)
            g_mc = self._ok(store, "read", "calc:calc.mc@case:case.normal", "--read-mode", "governing", pfile=pfile, token="tok-admin")
            self.assertIsNone(g_mc["result"]["value"])
            self.assertIn("candidate-only", g_mc["result"].get("inline_statuses") or [], g_mc)

            # Accept single + case.normal, then create baseline bl.v1
            self._ok(
                store, "governed-reads", "accept", "calc.single", "--field", "result",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "acc single",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "governed-reads", "accept", "calc.mc", "--field", "result", "--operating-case", "case.normal",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "acc mc norm",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "baseline", "create", "bl.v1", "--title", "BL1", "--input-set", "set-main",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "freeze",
                pfile=pfile, token="tok-approver",
            )

            # Mutate eq.eaf.gas_flow to 250.0 and recompute both bindings
            self._ok(
                store, "propose", "--type", "entity.revised", "--subject", "eq.eaf",
                "--data", json.dumps({"gas_flow": 250.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "revise",
                "--evidence", "document:rev1",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "governed-reads", "accept", "eq.eaf", "--field", "gas_flow",
                "--supersedes", acc_gf["events"][0]["event_id"],
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept revised gas_flow",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "recompute", "-s", "set-main", "--binding", "calc.single",
                "--role", "contributor", "--actor", "ash", "--rationale", "rerun single",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "cases", "run", "calc.mc",
                "--role", "contributor", "--actor", "ash", "--rationale", "rerun mc",
                pfile=pfile, token="tok-agent-contrib",
            )

            # E19.6: baseline:bl.v1 reads MUST return frozen 200.0 (not live 500.0)
            b_single = self._ok(store, "read", "calc.single", "--read-mode", "baseline:bl.v1", pfile=pfile, token="tok-admin")
            self.assertEqual(b_single["result"]["result"]["power_kw"]["v"], 200.0)
            b_mc = self._ok(store, "read", "calc:calc.mc@case:case.normal", "--read-mode", "baseline:bl.v1", pfile=pfile, token="tok-admin")
            self.assertEqual(b_mc["result"]["value"]["result"]["power_kw"]["v"], 200.0)
            h_single2 = self._ok(store, "read", "calc.single", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertEqual(h_single2["result"]["result"]["power_kw"]["v"], 500.0)

    # ── 2b: Unified calculator input contract & missing-declared-inputs guard ──
    def test_2b_unified_calculator_inputs_and_missing_input_guard(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2b")
            self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.fan",
                "--kind", "equipment", "--title", "Fan",
                "--data", json.dumps({"gas_flow": 42.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "seed",
                "--evidence", "document:seed",
                pfile=pfile, token="tok-agent-contrib",
            )
            rel, sha = self._write_calc(store, "inspect_inp", (
                "import json, sys\n"
                "p = json.load(sys.stdin)\n"
                "assert 'inputs' in p and isinstance(p['inputs'], dict), 'missing unified inputs'\n"
                "assert p.get('selected_inputs') == p['inputs'], 'deprecated alias mismatch'\n"
                "assert (p.get('_deprecated_aliases') or {}).get('selected_inputs') == 'inputs'\n"
                "d = (p['inputs'].get('eq.fan') or {}).get('data') or {}\n"
                "print(json.dumps({'flow': {'v': float(d['gas_flow']), 'unit': 'm3/h'}, 'saw_unified': True}))\n"
            ))
            self._qualify_calc(store, pfile, "inspect_inp", sha)

            self._ok(
                store, "governed-reads", "accept", "eq.fan", "--field", "gas_flow",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept flow",
                pfile=pfile, token="tok-approver",
            )
            # Single-case binding
            self._ok(
                store, "bind-calc", "--id", "calc.s1", "--input-set", "set-main",
                "--tool", "inspect_inp", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:inspect_inp", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.fan",
                "--role", "contributor", "--actor", "ash", "--rationale", "bind s1",
                pfile=pfile, token="tok-agent-contrib",
            )
            r1 = self._ok(
                store, "recompute", "-s", "set-main", "--binding", "calc.s1",
                "--role", "contributor", "--actor", "ash", "--rationale", "run s1",
                pfile=pfile, token="tok-agent-contrib",
            )
            r1_read = self._ok(store, "read", "calc.s1", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertEqual(r1_read["result"]["result"]["flow"]["v"], 42.0)
            self.assertTrue(r1_read["result"]["result"]["saw_unified"])

            # Multi-case binding
            self._ok(
                store, "case-set", "define", "cset.f", "--mode", "dynamic", "--categories", "normal",
                "--role", "contributor", "--actor", "ash", "--rationale", "cs",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "bind-calc", "--id", "calc.m1", "--input-set", "set-main",
                "--case-set", "cset.f", "--tool", "inspect_inp", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:inspect_inp", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.fan",
                "--envelope-rules", json.dumps({"flow": {"op": "max", "unit": "m3/h"}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "bind m1",
                pfile=pfile, token="tok-agent-contrib",
            )
            rm = self._ok(
                store, "cases", "run", "calc.m1",
                "--role", "contributor", "--actor", "ash", "--rationale", "run m1",
                pfile=pfile, token="tok-agent-contrib",
            )
            rm_read = self._ok(store, "read", "calc:calc.m1@case:case.normal", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertEqual(rm_read["result"]["value"]["result"]["flow"]["v"], 42.0)

            # Missing declared input guard: downstream binding referencing an unrun upstream @cases
            self._ok(
                store, "bind-calc", "--id", "calc.unrun", "--input-set", "set-main",
                "--case-set", "cset.f", "--tool", "inspect_inp", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:inspect_inp", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.fan",
                "--envelope-rules", json.dumps({"flow": {"op": "max", "unit": "m3/h"}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "bind unrun",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "bind-calc", "--id", "calc.bad_down", "--input-set", "set-main",
                "--tool", "inspect_inp", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:inspect_inp", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "calc:calc.unrun@cases",
                "--role", "contributor", "--actor", "ash", "--rationale", "bind bad",
                pfile=pfile, token="tok-agent-contrib",
            )
            log_before = (store / "events" / "events.jsonl").read_bytes()
            rej = self._run(
                store, "recompute", "-s", "set-main", "--binding", "calc.bad_down",
                "--role", "contributor", "--actor", "ash", "--rationale", "should fail",
                pfile=pfile, token="tok-agent-contrib",
            )
            assert_rejected_result(self, rej, ["INV-24.missing_declared_inputs"])
            self.assertEqual((store / "events" / "events.jsonl").read_bytes(), log_before)

    # ── 2c: Review workflow assumption disposition decision values & docs ──
    def test_2c_review_assumption_disposition_decision_validation(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2c")
            self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.hood",
                "--payload", json.dumps({
                    "kind": "equipment", "title": "Hood", "data": {"temp": 900.0, "assumptions": [{"key": "assumptions[0]", "text": "Ambient 25C"}]},
                }),
                "--role", "contributor", "--actor", "ash", "--rationale", "seed",
                "--evidence", "document:seed",
                pfile=pfile, token="tok-agent-contrib",
            )
            # Invalid decision "accept" -> rejected with FR-29.invalid_decision listing valid values
            rej1 = self._run(
                store, "propose", "--type", "review.assumption_dispositioned", "--subject", "eq.hood",
                "--role", "reviewer", "--actor", "tobias.brandt", "--rationale", "bad val",
                "--payload", json.dumps({"assumption_key": "assumptions[0]", "decision": "accept", "basis": "checked"}),
                pfile=pfile, token="tok-reviewer",
            )
            assert_rejected_result(self, rej1, ["FR-29.invalid_decision"])
            self.assertIn("accepted", rej1.stderr)
            self.assertIn("returned", rej1.stderr)

            # Wrong field name "disposition" -> rejected with FR-29.invalid_decision + hint
            rej2 = self._run(
                store, "propose", "--type", "review.assumption_dispositioned", "--subject", "eq.hood",
                "--role", "reviewer", "--actor", "tobias.brandt", "--rationale", "wrong key",
                "--payload", json.dumps({"assumption_key": "assumptions[0]", "disposition": "accepted", "basis": "checked"}),
                pfile=pfile, token="tok-reviewer",
            )
            assert_rejected_result(self, rej2, ["FR-29.invalid_decision"])
            self.assertIn("decision", rej2.stderr)

            # Valid decision "accepted" with alias assumption_id -> succeeds
            ok = self._ok(
                store, "propose", "--type", "review.assumption_dispositioned", "--subject", "eq.hood",
                "--role", "reviewer", "--actor", "tobias.brandt", "--rationale", "good val",
                "--payload", json.dumps({"assumption_id": "assumptions[0]", "decision": "accepted", "basis": "checked"}),
                pfile=pfile, token="tok-reviewer",
            )
            self.assertEqual(ok["event"]["payload"]["decision"], "accepted")

            # Verify schema and runbook document the field and valid values
            schema = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
            defs = schema.get("$defs") or schema.get("definitions") or {}
            self.assertEqual(
                defs["review_assumption_dispositioned_payload"]["properties"]["decision"]["enum"],
                ["accepted", "returned"],
            )
            runbook = (ROOT / "docs" / "v3" / "slice1-runbook.md").read_text(encoding="utf-8")
            self.assertIn("review.assumption_dispositioned", runbook)
            self.assertIn('"accepted"', runbook)
            self.assertIn('"returned"', runbook)

    # ── 2d: Rejection-code consistency (E05.8, E20.1/E20.2/E20.4, E27.1-3) ──
    def test_2d_rejection_code_consistency_e05_e20_e27(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2d")
            self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.damper",
                "--kind", "equipment", "--title", "Damper",
                "--data", json.dumps({"design_temp": 650.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "seed",
                "--evidence", "document:seed",
                pfile=pfile, token="tok-agent-contrib",
            )

            # E05.8: invalid principal token includes FR-22.auth_required + FR-22.invalid_principal_token
            rej_e05 = self._run(
                store, "propose", "--type", "entity.revised", "--subject", "eq.damper",
                "--data", json.dumps({"design_temp": 700.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "bad tok",
                pfile=pfile, token="tok-not-valid",
            )
            assert_rejected_result(self, rej_e05, ["FR-22.auth_required"])
            assert_rejected_result(self, rej_e05, ["FR-22.invalid_principal_token"])

            # E20.1: agent-approver attempting human-required fact.accepted (with matching actor)
            rej_e20_1 = self._run(
                store, "governed-reads", "accept", "eq.damper", "--field", "design_temp",
                "--role", "approver", "--actor", "slag", "--rationale", "agent accept",
                pfile=pfile, token="tok-agent-approver",
            )
            assert_rejected_result(self, rej_e20_1, ["FR-22.human_principal_required"])

            # E20.2: agent-contrib impersonating human approver -> identity_binding + human_principal_required
            rej_e20_2 = self._run(
                store, "governed-reads", "accept", "eq.damper", "--field", "design_temp",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "impersonate",
                pfile=pfile, token="tok-agent-contrib",
            )
            assert_rejected_result(self, rej_e20_2, ["FR-22.identity_binding"])
            assert_rejected_result(self, rej_e20_2, ["FR-22.human_principal_required"])

            # E20.4: human reviewer attempting approver role -> identity_binding + authority_role_denied
            rej_e20_4 = self._run(
                store, "governed-reads", "accept", "eq.damper", "--field", "design_temp",
                "--role", "approver", "--actor", "tobias.brandt", "--rationale", "role escal",
                pfile=pfile, token="tok-reviewer",
            )
            assert_rejected_result(self, rej_e20_4, ["FR-22.identity_binding"])
            assert_rejected_result(self, rej_e20_4, ["FR-22.authority_role_denied"])

            # E27: missing principal token on signoff event -> FR-22.auth_required + FR-22.human_principal_required
            rej_e27 = self._run(
                store, "governed-reads", "accept", "eq.damper", "--field", "design_temp",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "no tok",
            )
            assert_rejected_result(self, rej_e27, ["FR-22.auth_required"])
            assert_rejected_result(self, rej_e27, ["FR-22.human_principal_required"])

    # ── 2e: Usability fixes ──
    def test_2e_usability_fixes(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2e")
            # 1. Missing-evidence write-time warning
            res_warn = self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.scrubber",
                "--kind", "equipment", "--title", "Scrubber",
                "--data", json.dumps({"dp": 12.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "no ev",
                pfile=pfile, token="tok-agent-contrib",
            )
            self.assertTrue(any("WARN.missing_evidence" in w for w in res_warn.get("warnings", [])))

            # 2. case define --parent alias of --extends
            self._ok(
                store, "case", "define", "case.base", "--category", "normal",
                "--overrides", json.dumps({"eq.scrubber": {"dp": 12.0}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "base",
                pfile=pfile, token="tok-agent-contrib",
            )
            child = self._ok(
                store, "case", "define", "case.child", "--category", "normal",
                "--parent", "case.base",
                "--overrides", json.dumps({"eq.scrubber": {"dp": 18.0}}),
                "--role", "contributor", "--actor", "ash", "--rationale", "child via parent",
                pfile=pfile, token="tok-agent-contrib",
            )
            self.assertEqual(child["event"]["payload"]["extends"], "case.base")

            # 3. cases run on single-case binding points to recompute --binding
            rel, sha = self._write_calc(store, "id_calc", 'import json, sys; p=json.load(sys.stdin); print(json.dumps({"v": 1.0}))\n')
            self._qualify_calc(store, pfile, "id_calc", sha)
            self._ok(
                store, "bind-calc", "--id", "calc.single_only", "--input-set", "set-main",
                "--tool", "id_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:id_calc", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.scrubber",
                "--role", "contributor", "--actor", "ash", "--rationale", "bind",
                pfile=pfile, token="tok-agent-contrib",
            )
            rej_cr = self._run(
                store, "cases", "run", "calc.single_only",
                "--role", "contributor", "--actor", "ash", "--rationale", "wrong cmd",
                pfile=pfile, token="tok-agent-contrib",
            )
            assert_rejected_result(self, rej_cr, ["INV-25.unknown_case"])
            self.assertIn("recompute", rej_cr.stderr)
            self.assertIn("--binding calc.single_only", rej_cr.stderr)

            # 4. Reject ineffective per-case acceptance field 'case:<cid>'
            rej_cf = self._run(
                store, "governed-reads", "accept", "calc.single_only", "--field", "case:case.base",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "bad field",
                pfile=pfile, token="tok-approver",
            )
            assert_rejected_result(self, rej_cf, ["INV-25.invalid_acceptance_field"])
            self.assertIn("--operating-case", rej_cf.stderr)

            # 5. view.defined error lists valid renderers
            rej_v = self._run(
                store, "propose", "--type", "view.defined", "--subject", "view.bad",
                "--role", "contributor", "--actor", "ash", "--rationale", "bad renderer",
                "--payload", json.dumps({"title": "Bad", "renderer": "not_a_renderer", "input_set": "set-main"}),
                pfile=pfile, token="tok-agent-contrib",
            )
            assert_rejected_result(self, rej_v, ["GATE.invalid_renderer"])
            self.assertIn("agent_brief", rej_v.stderr)
            self.assertIn("status_board", rej_v.stderr)



    # ── 2a (extra): Default omitted read_mode & accepted-vs-rebound governing read ──
    def test_2a_default_read_mode_and_accepted_vs_rebound_governing(self):
        with tempfile.TemporaryDirectory() as td:
            pfile = self._write_principals(td)
            store = self._init_store(td, pfile, "s2a_gaps")
            self._ok(
                store, "propose", "--type", "entity.created", "--subject", "eq.eaf",
                "--kind", "equipment", "--title", "EAF",
                "--data", json.dumps({"gas_flow": 100.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "seed",
                "--evidence", "document:seed",
                pfile=pfile, token="tok-agent-contrib",
            )
            acc_f = self._ok(
                store, "governed-reads", "accept", "eq.eaf", "--field", "gas_flow",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept 100",
                pfile=pfile, token="tok-approver",
            )
            rel, sha = self._write_calc(store, "scale2", (
                "import json, sys\n"
                "inp = json.load(sys.stdin)\n"
                "d = ((inp.get('inputs') or {}).get('eq.eaf') or {}).get('data') or {}\n"
                "print(json.dumps({'power_kw': {'v': round(float(d.get('gas_flow', 0.0)) * 2.0, 2), 'unit': 'kW'}}))\n"
            ))
            self._qualify_calc(store, pfile, "scale2", sha)
            self._ok(
                store, "bind-calc", "--id", "calc.g", "--input-set", "set-main",
                "--tool", "scale2", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:scale2", "--calculator-version", "1.0.0",
                "--code-sha256", sha, "--input", "id:eq.eaf",
                "--role", "contributor", "--actor", "ash", "--rationale", "bind",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "recompute", "-s", "set-main", "--binding", "calc.g",
                "--role", "contributor", "--actor", "ash", "--rationale", "run 200",
                pfile=pfile, token="tok-agent-contrib",
            )

            # Gap (1): omitted --read-mode MUST enforce governing semantics (result=None, candidate-only, 200 in pending_proposals)
            default_read = self._ok(store, "read", "calc.g", pfile=pfile, token="tok-admin")
            self.assertEqual(default_read["result"]["read_mode"], "governing")
            self.assertIsNone(default_read["result"]["result"])
            self.assertIn("candidate-only", default_read["result"].get("inline_statuses") or [])
            pend1 = (default_read["result"].get("pending_proposals") or {}).get("result") or []
            self.assertEqual(len(pend1), 1)
            self.assertEqual(pend1[0]["value"]["power_kw"]["v"], 200.0)

            # Accept 200, then revise gas_flow -> 500 and recompute -> 1000 WITHOUT accepting 1000
            self._ok(
                store, "governed-reads", "accept", "calc.g", "--field", "result",
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept 200",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "propose", "--type", "entity.revised", "--subject", "eq.eaf",
                "--data", json.dumps({"gas_flow": 500.0}),
                "--role", "contributor", "--actor", "ash", "--rationale", "revise 500",
                "--evidence", "document:rev500",
                pfile=pfile, token="tok-agent-contrib",
            )
            self._ok(
                store, "governed-reads", "accept", "eq.eaf", "--field", "gas_flow",
                "--supersedes", acc_f["events"][0]["event_id"],
                "--role", "approver", "--actor", "grant.mercer", "--rationale", "accept 500",
                pfile=pfile, token="tok-approver",
            )
            self._ok(
                store, "recompute", "-s", "set-main", "--binding", "calc.g",
                "--role", "contributor", "--actor", "ash", "--rationale", "run 1000",
                pfile=pfile, token="tok-agent-contrib",
            )

            # Gap (2): explicit (and default) governing read MUST return accepted 200 with unaccepted 1000 in pending_proposals
            for extra_args in (("--read-mode", "governing"), ()):
                gov_r = self._ok(store, "read", "calc.g", *extra_args, pfile=pfile, token="tok-admin")
                self.assertEqual(gov_r["result"]["result"]["power_kw"]["v"], 200.0)
                pend2 = (gov_r["result"].get("pending_proposals") or {}).get("result") or []
                self.assertEqual(len(pend2), 1)
                self.assertEqual(pend2[0]["value"]["power_kw"]["v"], 1000.0)
            head_r = self._ok(store, "read", "calc.g", "--read-mode", "head", pfile=pfile, token="tok-admin")
            self.assertEqual(head_r["result"]["result"]["power_kw"]["v"], 1000.0)
            self.assertIn("provisional", head_r["result"].get("inline_statuses") or [])


if __name__ == "__main__":
    unittest.main()
