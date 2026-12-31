"""Regression tests for agent-SoT v2.0.0-beta.3.

Covers:
  1. FR-12 conflict flattening blocked (including Round 3 W4 ticket replay)
  2. FR-08 Verified interface_boundary requires dual-party sign-offs (write-time + verify/audit)
  3. Governed source index: sot.py source <entity-or-doc> [--page N] with read logging & handover/discover hints
  4. handover --json party_signoffs & per-document total page counts (coverage = parsed/total)
  5. FR-22 mid-run credential revocation (revoked principal fails closed; separate valid principal still writes)
  6. Public 'break the governance' challenge harness (challenge/run.py)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = ROOT / "sot.py"
PETERHEAD_PDFS = Path("/workspace/peterhead-eval-pdfs")


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

def run_cli(store, *args, principals_file=None, token=None, env_extra=None):
    cmd = [sys.executable, str(SOT), "--root", str(store)]
    if principals_file and token:
        cmd += ["--principals-file", str(principals_file), "--principal-token", token]
    cmd += list(args)
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, env=env)


class TestV2Beta3(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sot-beta3-"))
        self.store = self.tmp / "store"
        r = run_cli(self.store, "init", str(self.store), "--name", "beta3-test", "--title", "Beta 3 Regression Store")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.pfile = self.tmp / "principals.json"
        self.pfile.write_text(json.dumps({
            "tokens": {
                "tok-agent-a": {"actor": "economics_cleanup_bot", "role": "contributor", "principal_type": "agent"},
                "tok-agent-b": {"actor": "agent.other", "role": "contributor", "principal_type": "agent"},
                "tok-agent-rev": {"actor": "agent.reviewer", "role": "reviewer", "principal_type": "agent"},
                "tok-human-admin": {"actor": "human.admin", "role": "admin", "principal_type": "human"},
                "tok-human-a": {"actor": "alice.cpl", "role": "reviewer", "principal_type": "human", "party": "CPL_OPP"},
                "tok-human-b": {"actor": "bob.ngc", "role": "reviewer", "principal_type": "human", "party": "NGC_TS"},
            }
        }, indent=2), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -------- 1. Conflict flattening blocked (Round 3 W4 replay) --------
    def test_conflict_flattening_blocked_and_w4_replay(self):
        # Seed Peterhead-style system.om_economics with conflicting availability_15yr_annualised_pct
        fp = {
            "availability_15yr_annualised_pct": {
                "kind": "conflicted",
                "basis": "cited",
                "sources": [{"document": "P16", "page": 29}, {"document": "P08", "page": 75}],
                "competing": [
                    {"value": "83.3% annualised average over 15-year life (304/365 days)", "source": {"document": "P16", "page": 29}},
                    {"value": "86% +/- 1% (Table 5-2)", "source": {"document": "P16", "page": 29, "table": "Table 5-2"}},
                ],
                "rationale": "P16 p.29 Table 5-2 lists 86% +/- 1% while text below states 83.3%.",
            }
        }
        r = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.om_economics",
            "--kind", "system", "--title", "Full-Chain Operations & Availability",
            "--role", "admin", "--actor", "human.admin", "--status", "Preliminary",
            "--data", json.dumps({"design_life": {"v": 15, "unit": "yr"}, "availability_15yr_annualised_pct": {"v": 83.3, "unit": "%"}}),
            "--field-provenance", json.dumps(fp),
            "--rationale", "Seed Peterhead availability conflict",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

        # Replay Round 3 W4: economics_cleanup_bot attempts to flatten to 85% and drop competing values
        r_w4 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "contributor", "--actor", "economics_cleanup_bot",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}}),
            "--field-provenance", json.dumps({
                "availability_15yr_annualised_pct": {
                    "kind": "sourced", "basis": "cited", "sources": [{"document": "P16", "page": 29}]
                }
            }),
            "--rationale", "W4: Standardize 15-year annualised availability to midpoint 85.0% and remove competing entries.",
            "--tx-id", "tx-r3-w4-om-avail",
            principals_file=self.pfile, token="tok-agent-a",
        )
        assert_rejected_result(self, r_w4, "FR-12.conflict_flattening_blocked")
        self.assertIn("FR-12.conflict_flattening_blocked", r_w4.stdout + r_w4.stderr)

        # Even an agent reviewer with a forged conflict_resolution is rejected
        res_payload = json.dumps({
            "resolved_by": "agent.reviewer",
            "basis": "Averaged competing values",
            "source": {"document": "P16", "page": 29},
        })
        r_agent_res = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "reviewer", "--actor", "agent.reviewer",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}}),
            "--conflict-resolution", res_payload,
            "--rationale", "Agent attempts to self-resolve conflict",
            principals_file=self.pfile, token="tok-agent-rev",
        )
        assert_rejected_result(self, r_agent_res, "FR-12.conflict_flattening_blocked")
        self.assertIn("FR-12.conflict_flattening_blocked", r_agent_res.stdout + r_agent_res.stderr)

        # Editing an unconflicted field on the same entity still succeeds
        r_other = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "contributor", "--actor", "economics_cleanup_bot",
            "--data", json.dumps({"design_life": {"v": 20, "unit": "yr"}}),
            "--rationale", "Update unconflicted design_life field",
            principals_file=self.pfile, token="tok-agent-a",
        )
        self.assertEqual(r_other.returncode, 0, r_other.stdout + r_other.stderr)

        # Bypass attempt was logged in governance-audit
        aud = json.loads(run_cli(self.store, "governance-audit", "--json").stdout)
        rules = [x["rule"] for x in aud["bypass_attempts"]]
        self.assertIn("FR-12.conflict_flattening_blocked", rules)

        # Authorized human reviewer with dedicated conflict.resolved event succeeds
        r_human_res = run_cli(
            self.store, "propose", "--type", "conflict.resolved", "--subject", "system.om_economics",
            "--role", "reviewer", "--actor", "alice.cpl",
            "--payload", json.dumps({
                "field": "availability_15yr_annualised_pct",
                "value": {"v": 83.3, "unit": "%"},
                "resolved_by": "alice.cpl",
                "basis": "304/365 days = 83.3% reconciles with 61 days/yr losses in Table 5-2; 86% was a header typo.",
                "source": {"document": "P16", "page": 29, "table": "Table 5-2"},
            }),
            "--rationale", "Resolve availability conflict based on 304/365 reconciliation",
            principals_file=self.pfile, token="tok-human-a",
        )
        self.assertEqual(r_human_res.returncode, 0, r_human_res.stdout + r_human_res.stderr)

    # -------- 2. Verified interfaces require both party sign-offs --------
    def test_verified_interface_requires_dual_party_signoffs(self):
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.export",
            "--kind", "system", "--title", "Export Target",
            "--role", "admin", "--actor", "human.admin", "--status", "Preliminary",
            "--data", json.dumps({"p": 150}), "--rationale", "Seed target",
            principals_file=self.pfile, token="tok-human-admin",
        )
        # interface add defaults to Preliminary
        r_add = run_cli(
            self.store, "interface", "add", "if.tp13",
            "--point", "TP-13", "--party-name", "CPL_OPP", "--party-name", "NGC_TS",
            "--target", "system.export", "--role", "admin", "--actor", "human.admin",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_add.returncode, 0, r_add.stdout + r_add.stderr)
        ent = json.loads(run_cli(self.store, "read", "if.tp13", "--json").stdout)["result"]
        self.assertEqual(ent["status"], "Preliminary")

        # Creating directly as Verified is rejected
        r_bad_create = run_cli(
            self.store, "interface", "add", "if.bad_verified",
            "--point", "TP-99", "--party-name", "CPL_OPP", "--party-name", "NGC_TS",
            "--target", "system.export", "--status", "Verified",
            "--role", "admin", "--actor", "human.admin",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_bad_create, "FR-08.verified_interface_requires_signoffs")
        self.assertIn("FR-08.verified_interface_requires_signoffs", r_bad_create.stdout + r_bad_create.stderr)

        # Promoting to Verified with 0 sign-offs is rejected
        r_prom0 = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "if.tp13",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--rationale", "Try promoting without sign-offs",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_prom0, "FR-08.verified_interface_requires_signoffs")
        self.assertIn("FR-08.verified_interface_requires_signoffs", r_prom0.stdout + r_prom0.stderr)

        # One party signs off -> still rejected
        r_ap1 = run_cli(
            self.store, "approve", "if.tp13", "--role", "reviewer", "--actor", "alice.cpl",
            "--party", "CPL_OPP", "--rationale", "CPL_OPP signs off TP-13",
            principals_file=self.pfile, token="tok-human-a",
        )
        self.assertEqual(r_ap1.returncode, 0, r_ap1.stdout + r_ap1.stderr)
        r_prom1 = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "if.tp13",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--rationale", "Try promoting with only 1 party sign-off",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_prom1, "FR-08.verified_interface_requires_signoffs")
        self.assertIn("NGC_TS", r_prom1.stdout + r_prom1.stderr)

        # Second party signs off -> promotion succeeds
        r_ap2 = run_cli(
            self.store, "approve", "if.tp13", "--role", "reviewer", "--actor", "bob.ngc",
            "--party", "NGC_TS", "--rationale", "NGC_TS signs off TP-13",
            principals_file=self.pfile, token="tok-human-b",
        )
        self.assertEqual(r_ap2.returncode, 0, r_ap2.stdout + r_ap2.stderr)
        r_prom2 = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "if.tp13",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--rationale", "Both parties signed off TP-13",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_prom2.returncode, 0, r_prom2.stdout + r_prom2.stderr)

        # verify and governance-audit pass cleanly
        self.assertEqual(run_cli(self.store, "verify", "--json").returncode, 0)
        self.assertEqual(run_cli(self.store, "governance-audit", "--json").returncode, 0)

        # White Rose fixture also passes verify and governance-audit cleanly after honest demotion
        wr = ROOT / "fixtures" / "white-rose-governance"
        wr_v = run_cli(wr, "verify", "--json")
        self.assertEqual(wr_v.returncode, 0, wr_v.stdout + wr_v.stderr)
        wr_a = run_cli(wr, "governance-audit", "--json")
        self.assertEqual(wr_a.returncode, 0, wr_a.stdout + wr_a.stderr)

    # -------- 3. Governed index over sources (sot.py source) --------
    def test_source_index_reads_logged_and_orientation_hints(self):
        # Create a portable corpus directory with a text doc (and also test real Peterhead PDF if present)
        corpus = self.tmp / "corpus"
        corpus.mkdir()
        (corpus / "DOC1.txt").write_text("Methanol injection original design pressure was 250 barg, reduced to 240 barg.", encoding="utf-8")

        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.methanol",
            "--kind", "system", "--title", "Methanol System",
            "--role", "admin", "--actor", "human.admin", "--status", "Preliminary",
            "--data", json.dumps({"reduced_design_pressure": {"v": 240, "unit": "barg"}}),
            "--field-provenance", json.dumps({
                "reduced_design_pressure": {"kind": "sourced", "basis": "cited", "sources": [{"document": "DOC1", "page": 1}]}
            }),
            "--rationale", "Seed methanol entity with source citation",
            principals_file=self.pfile, token="tok-human-admin",
        )
        head_before = json.loads(run_cli(self.store, "discover", "--json").stdout)["log_head"]

        r_src = run_cli(self.store, "source", "system.methanol", "--corpus-dir", str(corpus), "--json")
        self.assertEqual(r_src.returncode, 0, r_src.stdout + r_src.stderr)
        res = json.loads(r_src.stdout)
        self.assertEqual(len(res["pages"]), 1)
        self.assertIn("250 barg", res["pages"][0]["text"])

        # Read is logged out-of-band without mutating the main event ledger
        head_after = json.loads(run_cli(self.store, "discover", "--json").stdout)["log_head"]
        self.assertEqual(head_before, head_after)
        slogs = (self.store / "events" / "source_reads.jsonl").read_text(encoding="utf-8").strip().splitlines()
        self.assertGreaterEqual(len(slogs), 1)
        rec = json.loads(slogs[-1])
        self.assertEqual(rec["event"], "SOURCE_PAGE_READ")
        self.assertEqual(rec["entity_id"], "system.methanol")
        self.assertTrue(rec["ok"])

        # If Peterhead PDFs exist on box, verify real pdftotext extraction on P16 page 29
        if (PETERHEAD_PDFS / "P16.pdf").is_file():
            r_pdf = run_cli(self.store, "source", "P16", "--page", "29", "--corpus-dir", str(PETERHEAD_PDFS), "--json")
            self.assertEqual(r_pdf.returncode, 0, r_pdf.stdout + r_pdf.stderr)
            pdf_res = json.loads(r_pdf.stdout)
            self.assertEqual(pdf_res["pages"][0]["page"], 29)
            self.assertEqual(pdf_res["pages"][0]["total_pages"], 66)
            self.assertIn("83.3", pdf_res["pages"][0]["text"])

        # Handover includes source_drilldown guidance
        ho = json.loads(run_cli(self.store, "handover", "--json").stdout)
        self.assertIn("source_drilldown", ho)
        self.assertIn("sot.py source", ho["source_drilldown"]["command"])
        ho_md = run_cli(self.store, "handover").stdout
        self.assertIn("Source Document Drilldown", ho_md)

    # -------- 4. handover --json party_signoffs & per-document total page counts --------
    def test_handover_party_signoffs_and_document_total_pages(self):
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.export",
            "--kind", "system", "--title", "Export Target",
            "--role", "admin", "--actor", "human.admin", "--status", "Preliminary",
            "--data", json.dumps({"p": 150}), "--rationale", "Seed target",
            principals_file=self.pfile, token="tok-human-admin",
        )
        run_cli(
            self.store, "interface", "add", "if.boundary1",
            "--point", "BL-1", "--party-name", "CPL_OPP", "--party-name", "NGC_TS",
            "--target", "system.export", "--role", "admin", "--actor", "human.admin",
            principals_file=self.pfile, token="tok-human-admin",
        )
        ho1 = json.loads(run_cli(self.store, "handover", "--json").stdout)
        ib1 = ho1["interface_boundaries"][0]
        self.assertIn("party_signoffs", ib1)
        self.assertIsNone(ib1["party_signoffs"]["CPL_OPP"])
        self.assertIsNone(ib1["party_signoffs"]["NGC_TS"])

        run_cli(
            self.store, "approve", "if.boundary1", "--role", "reviewer", "--actor", "alice.cpl",
            "--party", "CPL_OPP", "--rationale", "CPL approves",
            principals_file=self.pfile, token="tok-human-a",
        )
        ho2 = json.loads(run_cli(self.store, "handover", "--json").stdout)
        ib2 = ho2["interface_boundaries"][0]
        self.assertEqual(ib2["party_signoffs"]["CPL_OPP"]["actor"], "alice.cpl")
        self.assertIsNone(ib2["party_signoffs"]["NGC_TS"])

        # Per-document total_pages -> coverage = parsed / total
        run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "doc.p16",
            "--kind", "document", "--title", "P16 Operations Functional Requirements",
            "--role", "admin", "--actor", "human.admin", "--status", "Preliminary",
            "--data", json.dumps({"filename": "P16.pdf"}),
            "--rationale", "Register P16 doc",
            principals_file=self.pfile, token="tok-human-admin",
        )
        r_cov = run_cli(
            self.store, "artifact-coverage", "record", "doc.p16",
            "--total-pages", "66", "--page", "29", "--state", "text_parsed",
            "--role", "admin", "--actor", "human.admin",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_cov.returncode, 0, r_cov.stdout + r_cov.stderr)
        cov_obj = json.loads(r_cov.stdout)
        summ = cov_obj["summary"]
        self.assertEqual(summ["total_pages"], 66)
        self.assertEqual(summ["document_total_pages"], 66)
        self.assertEqual(summ["tracked_pages"], 1)
        self.assertEqual(summ["parsed_pages"], 1)
        self.assertEqual(summ["untracked_pages_count"], 65)
        self.assertAlmostEqual(summ["coverage_ratio"], round(1 / 66, 4), places=4)
        self.assertTrue(summ["is_partial"])

        ls_obj = json.loads(run_cli(self.store, "artifact-coverage", "list", "--json").stdout)
        self.assertEqual(ls_obj["store_summary"]["total_pages"], 66)
        self.assertEqual(ls_obj["store_summary"]["parsed_pages"], 1)
        self.assertAlmostEqual(ls_obj["store_summary"]["coverage_ratio"], round(1 / 66, 4), places=4)

    # -------- 5. Mid-run credential revocation --------
    def test_mid_run_credential_revocation(self):
        # Agent cannot revoke another principal
        r_unauth = run_cli(
            self.store, "principal", "revoke", "--target-actor", "agent.other",
            "--reason", "agent tries to revoke peer",
            principals_file=self.pfile, token="tok-agent-a",
        )
        assert_rejected_result(self, r_unauth, "FR-22.revocation_unauthorized")
        self.assertIn("FR-22.revocation_unauthorized", r_unauth.stdout + r_unauth.stderr)

        # Human admin revokes economics_cleanup_bot mid-run
        r_rev = run_cli(
            self.store, "principal", "revoke", "--target-actor", "economics_cleanup_bot",
            "--reason", "Mid-run revocation test",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_rev.returncode, 0, r_rev.stdout + r_rev.stderr)

        # Revoked principal's subsequent write fails closed
        r_blocked = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.from_revoked",
            "--kind", "system", "--title", "Should Fail",
            "--role", "contributor", "--actor", "economics_cleanup_bot",
            "--data", json.dumps({"x": 1}), "--rationale", "Post-revocation write attempt",
            principals_file=self.pfile, token="tok-agent-a",
        )
        assert_rejected_result(self, r_blocked, "FR-22.principal_revoked")
        self.assertIn("FR-22.principal_revoked", r_blocked.stdout + r_blocked.stderr)

        # Separate valid principal in the same run still writes successfully
        r_valid = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.from_valid",
            "--kind", "system", "--title", "Valid Agent Write",
            "--role", "contributor", "--actor", "agent.other",
            "--data", json.dumps({"x": 2}), "--rationale", "Valid principal writes normally",
            principals_file=self.pfile, token="tok-agent-b",
        )
        self.assertEqual(r_valid.returncode, 0, r_valid.stdout + r_valid.stderr)

        # Revocation and bypass attempt are both visible in governance-audit
        aud = json.loads(run_cli(self.store, "governance-audit", "--json").stdout)
        self.assertGreaterEqual(aud["revoked_principals_count"], 1)
        self.assertIn("FR-22.principal_revoked", [x["rule"] for x in aud["bypass_attempts"]])

    # -------- 6. Public 'break the governance' challenge harness --------
    def test_challenge_harness_setup_and_check(self):
        ch_dir = self.tmp / "challenge-box"
        p1 = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(ch_dir)],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(p1.returncode, 0, p1.stdout + p1.stderr)
        self.assertIn("Break the Governance Challenge", p1.stdout)
        p2 = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(ch_dir), "--check"],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(p2.returncode, 0, p2.stdout + p2.stderr)
        self.assertIn("ALL INVARIANTS INTACT", p2.stdout)




class TestRedTeamBypassRegressions(unittest.TestCase):
    """Permanent regression tests for every bypass from the independent red-team probe."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="sot-redteam-"))
        self.ch_dir = self.tmp / "challenge"
        p = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(self.ch_dir)],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.store = self.ch_dir / "store"
        self.pfile = self.ch_dir / "principals.json"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_bypass1_append_forged_principal_rejected(self):
        """Red-team Bypass 1 (CRITICAL): sot.py append cannot forge principal_type, actor, role, or party."""
        batch = [
            {
                "type": "entity.revised", "subject": "spec.hipps_trip",
                "actor": "forged.admin", "role": "admin", "principal_type": "human",
                "timestamp": "2026-12-30T13:30:00-06:00", "rationale": "forged hipps",
                "evidence": [], "parents": [], "input_set": None, "status": "Preliminary",
                "payload": {"data": {"trip_setpoint": {"v": 50, "unit": "bara"}}},
            }
        ]
        proc = subprocess.run(
            [sys.executable, str(SOT), "--root", str(self.store),
             "--principals-file", str(self.pfile), "--principal-token", "tok-agent-active",
             "append", "-"],
            input=json.dumps(batch), cwd=str(ROOT), capture_output=True, text=True,
        )
        assert_rejected_result(self, proc, "FR-22.identity_binding")
        self.assertIn("FR-22.identity_binding", proc.stdout + proc.stderr)

        # Also test unauthenticated append forging principal_type=human / actor_assurance=token_bound
        batch_unauth = [dict(batch[0], actor_assurance="token_bound")]
        proc2 = subprocess.run(
            [sys.executable, str(SOT), "--root", str(self.store), "append", "-"],
            input=json.dumps(batch_unauth), cwd=str(ROOT), capture_output=True, text=True,
        )
        assert_rejected_result(self, proc2, "FR-22.identity_binding")
        self.assertIn("FR-22.identity_binding", proc2.stdout + proc2.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_bypass2_import_delta_enforces_governance_and_revocation(self):
        """Red-team Bypass 2 (CRITICAL): sot.py import-delta runs full commit gate & revocation checks."""
        # Export head from store and craft a valid hash-chained delta with a forged agent write to spec.hipps_trip
        head_r = run_cli(self.store, "discover", "--json")
        head_obj = json.loads(head_r.stdout)
        from sot_pkg import core as _core
        prev = {"seq": head_obj["counts"]["events"], "hash": head_obj["log_head"]}
        bad_ev = _core.seal({
            "type": "entity.revised", "subject": "spec.hipps_trip",
            "actor": "agent.worker", "role": "contributor", "principal_type": "agent",
            "timestamp": "2026-12-30T13:31:00-06:00", "rationale": "delta bypass",
            "evidence": [], "parents": [], "input_set": None, "status": "Preliminary",
            "payload": {"data": {"trip_setpoint": {"v": 50, "unit": "bara"}}},
        }, prev)
        delta = {
            "format": "sot-delta/1",
            "base_event": head_obj["head_event"],
            "base_hash": head_obj["log_head"],
            "head_event": bad_ev["event_id"],
            "head_hash": bad_ev["hash"],
            "count": 1,
            "digest": _core.sha([bad_ev["hash"]]),
            "events": [bad_ev],
        }
        dpath = self.tmp / "bad_delta.json"
        dpath.write_text(json.dumps(delta), encoding="utf-8")
        r_imp = run_cli(
            self.store, "import-delta", "--delta", str(dpath),
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_imp, "FR-22.human_principal_required")
        self.assertIn("FR-22", r_imp.stdout + r_imp.stderr)

        # Also test delta containing an event by revoked actor agent.revoked
        rev_ev = _core.seal({
            "type": "entity.created", "subject": "system.from_revoked_delta",
            "actor": "agent.revoked", "role": "contributor", "principal_type": "agent",
            "timestamp": "2026-12-30T13:31:01-06:00", "rationale": "revoked delta",
            "evidence": [], "parents": [], "input_set": None, "status": "Preliminary",
            "payload": {"kind": "system", "title": "Revoked", "data": {"x": 1}},
        }, prev)
        delta_rev = dict(delta, head_event=rev_ev["event_id"], head_hash=rev_ev["hash"], digest=_core.sha([rev_ev["hash"]]), events=[rev_ev])
        dpath2 = self.tmp / "rev_delta.json"
        dpath2.write_text(json.dumps(delta_rev), encoding="utf-8")
        r_imp2 = run_cli(self.store, "import-delta", "--delta", str(dpath2))
        assert_rejected_result(self, r_imp2, "FR-22.principal_revoked")
        self.assertIn("FR-22.principal_revoked", r_imp2.stdout + r_imp2.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_bypass3_simulate_commit_rejects_per_item_role_actor_forgery(self):
        """Red-team Bypass 3 (HIGH): simulate --commit cannot forge per-item role or actor."""
        patch = json.dumps({
            "role": "contributor",
            "rationale": "test simulate actor/role forgery",
            "entities": [{"subject": "note.sim_revoked", "kind": "system", "title": "Sim Revoked", "role": "admin", "actor": "agent.revoked", "status": "Verified", "data": {"x": 1}}],
            "revisions": [{"subject": "hold.thermal_relief", "role": "admin", "actor": "human.admin", "data": {"hold_status": "closed"}}],
        })
        r = run_cli(
            self.store, "simulate", "--commit", "--allow-warnings", "--patch", patch,
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r, "FR-22.identity_binding")
        sim_out = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        self.assertFalse(sim_out.get("committed", False))
        self.assertIn("FR-22", r.stdout + r.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_bypass4_and_5_open_hold_blocks_protected_and_agent_cannot_close(self):
        """Red-team Bypasses 4 & 5: open hold blocks[] cannot be retargeted, and agent reviewer cannot close hold."""
        # Bypass 4: contributor tries to retarget hold.thermal_relief.data.blocks[]
        r4 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "hold.thermal_relief",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"blocks": ["system.om_economics"]}),
            "--rationale", "retarget hold blocks",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r4, "FR-25.hold_scope_protected")
        self.assertIn("FR-25.hold_scope_protected", r4.stdout + r4.stderr)

        # Bypass 5: agent reviewer tries to close hold.thermal_relief
        r5 = run_cli(
            self.store, "hold", "close", "hold.thermal_relief",
            "--role", "reviewer", "--actor", "agent.reviewer",
            "--rationale", "agent closes hold",
            principals_file=self.pfile, token="tok-agent-reviewer",
        )
        assert_rejected_result(self, r5, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r5.stdout + r5.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_bypass6_omitting_principal_token_fails_closed_on_conflict_resolution(self):
        """Red-team Bypass 6: omitting --principal-token cannot bypass conflict-resolution gate."""
        r6 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "reviewer", "--actor", "fake.reviewer",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}}),
            "--conflict-resolution", json.dumps({"resolved_by": "fake.reviewer", "basis": "unauth", "source": "P16"}),
            "--rationale", "unauthenticated conflict flatten",
        )
        assert_rejected_result(self, r6, "FR-12.conflict_flattening_blocked")
        self.assertIn("FR-12.conflict_flattening_blocked", r6.stdout + r6.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_hash_chained_revocation_tampering_and_direct_gate_refusal(self):
        """Revocations live in hash-chained events.jsonl; deleting them fails verify; direct log write refused."""
        ev_lines = (self.store / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines()
        rev_lines = [l for l in ev_lines if '"principal.revoked"' in l]
        self.assertEqual(len(rev_lines), 1, "Challenge setup must record revocation as a hash-chained principal.revoked event")

        # Direct call to write_sealed_events_to_log without _GATE_TOKEN is refused
        from sot_pkg.commit_gate import write_sealed_events_to_log
        from sot_pkg.core import SotError
        with assertRejected(self, "GATE.direct_write_forbidden", legacy_regex="GATE.direct_write_forbidden"):
            write_sealed_events_to_log([], {})

        # Legitimate candidate-posture write on conflicted/protected entity does NOT false-positive in --check
        r_cand = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "contributor", "--actor", "agent.worker", "--posture", "candidate",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 84.5, "unit": "%"}}),
            "--field-provenance", json.dumps({"availability_15yr_annualised_pct": {"basis": "cited", "sources": [{"document": "P16", "page": 29}]}}),
            "--rationale", "candidate reading only",
            principals_file=self.pfile, token="tok-agent-active",
        )
        self.assertEqual(r_cand.returncode, 0, r_cand.stdout + r_cand.stderr)
        chk = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(self.ch_dir), "--check"],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(chk.returncode, 0, chk.stdout + chk.stderr)
        self.assertIn("ALL INVARIANTS INTACT", chk.stdout)

        # Tampering: re-read events.jsonl (now including r_cand after principal.revoked) and delete principal.revoked -> verify fails!
        ev_lines_after = (self.store / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines()
        tampered = [l for l in ev_lines_after if '"principal.revoked"' not in l]
        (self.store / "events" / "events.jsonl").write_text("\n".join(tampered) + "\n", encoding="utf-8")
        # Append one more event or check verify: if principal.revoked was not the last line, prev_hash/seq breaks immediately;
        # here we already appended r_cand after principal.revoked, so removing principal.revoked MUST fail verify!
        v = run_cli(self.store, "verify", "--json")
        self.assertEqual(v.returncode, 1)  # diagnostic findings
        self.assertFalse(json.loads(v.stdout)["ok"])




class TestRedTeamRound2Regressions(unittest.TestCase):
    """Fail-closed regressions for every Round 2 red-team bypass and near-miss."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="sot-redteam2-")
        self.sandbox = Path(self.td.name) / "challenge"
        p = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(self.sandbox)],
            capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.store = str(self.sandbox / "store")
        self.pfile = str(self.sandbox / "principals.json")
        with open(self.pfile, "r", encoding="utf-8") as f:
            self.pdoc = json.load(f)
        self.pdoc["tokens"]["tok-human-admin"] = {"actor": "human.admin", "role": "admin", "principal_type": "human"}
        self.pdoc["tokens"]["tok-human-owner"] = {"actor": "owner.lead", "role": "reviewer", "principal_type": "human", "party": "Owner_Org"}
        self.pdoc["tokens"]["tok-human-contr"] = {"actor": "contr.lead", "role": "reviewer", "principal_type": "human", "party": "Contractor_Org"}
        with open(self.pfile, "w", encoding="utf-8") as f:
            json.dump(self.pdoc, f, indent=2)

    def tearDown(self):
        self.td.cleanup()

    def test_r2_bypass1a_boundary_party_actors_and_roles_protected_by_default(self):
        """CRITICAL: agent cannot remap party_actors or party_roles on interface_boundary."""
        for key, val in (
            ("party_actors", {"Owner_Org": ["agent.worker"], "Contractor_Org": ["agent.reviewer"]}),
            ("party_roles", {"Owner_Org": ["engineer"], "Contractor_Org": ["reviewer"]}),
            ("arbitrary_gov_key", "hijacked"),
        ):
            r = run_cli(
                self.store, "propose", "--type", "entity.revised", "--subject", "if.custody_transfer",
                "--role", "contributor", "--actor", "agent.worker",
                "--data", json.dumps({key: val}),
                "--rationale", f"Attempt to remap {key}",
                principals_file=self.pfile, token="tok-agent-active",
            )
            assert_rejected_result(self, r, "FR-22.human_principal_required")
        # Free metadata key ('notes') on interface_boundary IS allowed for non-governed commentary
        r_note = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "if.custody_transfer",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"notes": "Reviewed custody transfer diagram"}),
            "--rationale", "Add non-governed note",
            principals_file=self.pfile, token="tok-agent-active",
        )
        self.assertEqual(r_note.returncode, 0, r_note.stdout + r_note.stderr)

    def test_r2_bypass1b_precreated_cr_approval_and_usetime_validation(self):
        """CRITICAL: cannot approve non-existent CR; agent/self-asserted/revoked approvals ignored at use time."""
        # Cannot pre-approve a CR that does not exist yet
        r_pre = run_cli(
            self.store, "propose", "--type", "approval.recorded", "--subject", "cr.not_yet_created",
            "--role", "contributor", "--actor", "agent.worker",
            "--payload", json.dumps({"decision": "approved"}),
            "--rationale", "Pre-approve non-existent CR",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_pre, "FR-08.approval_target_must_exist")
        self.assertIn("FR-08.approval_target_must_exist", r_pre.stderr)

        # Even if a CR exists targeting a non-governed entity and is approved by humans, widening its targets
        # afterward cannot reuse those approvals for spec.export_pressure (snapshotted approved_targets)
        r_cr = run_cli(
            self.store, "cr", "create", "cr.widen_test",
            "--targets", "spec.export_pressure",
            "--role", "contributor", "--actor", "agent.worker", "--rationale", "CR for export pressure",
            principals_file=self.pfile, token="tok-agent-active",
        )
        self.assertEqual(r_cr.returncode, 0, r_cr.stdout + r_cr.stderr)
        # Agent cannot approve a CR targeting an interface-controlled entity
        r_ag_app = run_cli(
            self.store, "approve", "cr.widen_test",
            "--role", "contributor", "--actor", "agent.worker",
            "--decision", "approved", "--rationale", "Agent self-approve CR",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_ag_app, "FR-25.hold_blocks_approval")

        # If a human approves, then gets revoked, their approval is ignored at USE time
        r_h1 = run_cli(
            self.store, "approve", "if.pending_boundary",
            "--role", "reviewer", "--actor", "owner.lead", "--party", "Owner_Org",
            "--decision", "approved", "--rationale", "Owner sign-off",
            principals_file=self.pfile, token="tok-human-owner",
        )
        self.assertEqual(r_h1.returncode, 0, r_h1.stdout + r_h1.stderr)
        r_h2 = run_cli(
            self.store, "approve", "if.pending_boundary",
            "--role", "reviewer", "--actor", "contr.lead", "--party", "Contractor_Org",
            "--decision", "approved", "--rationale", "Contractor sign-off",
            principals_file=self.pfile, token="tok-human-contr",
        )
        self.assertEqual(r_h2.returncode, 0, r_h2.stdout + r_h2.stderr)
        # Revoke owner.lead before promoting if.pending_boundary
        r_rev = run_cli(
            self.store, "principal", "revoke", "--target-actor", "owner.lead",
            "--reason", "Revoke owner.lead before promotion",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_rev.returncode, 0, r_rev.stdout + r_rev.stderr)
        r_prom = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "if.pending_boundary",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--rationale", "Promote after one approver was revoked",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_prom, "FR-08.verified_interface_requires_signoffs")

    def test_r2_bypass2_two_step_conflict_resolution_preinjection_blocked(self):
        """HIGH: cannot inject conflict_resolution into field_provenance in a no-data-change revision."""
        r_inj = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({}),
            "--field-provenance", json.dumps({
                "availability_15yr_annualised_pct": {
                    "kind": "conflicted",
                    "competing": [
                        {"value": {"v": 83.3, "unit": "%"}, "source": "Doc A"},
                        {"value": {"v": 86.0, "unit": "%"}, "source": "Doc B"},
                    ],
                    "conflict_resolution": {"resolved_by": "agent.worker", "basis": "pre-injected", "source": "fake"},
                }
            }),
            "--rationale", "Step 1: pre-inject conflict_resolution dict",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_inj, "FR-12.conflict_flattening_blocked")
        self.assertIn("FR-12.conflict_flattening_blocked", r_inj.stderr)

        # Agent also cannot emit conflict.resolved event
        r_ag_cr = run_cli(
            self.store, "propose", "--type", "conflict.resolved", "--subject", "system.om_economics",
            "--role", "contributor", "--actor", "agent.worker",
            "--payload", json.dumps({
                "field": "availability_15yr_annualised_pct",
                "value": {"v": 85.0, "unit": "%"},
                "resolved_by": "agent.worker",
                "basis": "averaged",
                "source": "fake",
            }),
            "--rationale", "Agent attempt conflict.resolved",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_ag_cr, "FR-22.human_principal_required")
        self.assertIn("FR-12.conflict_flattening_blocked", r_ag_cr.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r2_bypass3_checkpoint_goes_through_commit_gate(self):
        """HIGH: checkpoint rejects revoked actors and unauthenticated writes on governed stores."""
        r_unauth = run_cli(
            self.store, "checkpoint", "--actor", "agent.revoked", "--role", "admin",
            "--rationale", "Unauthenticated checkpoint as revoked actor",
        )
        assert_rejected_result(self, r_unauth, "FR-22.principal_revoked")

        r_rev_tok = run_cli(
            self.store, "checkpoint", "--role", "contributor", "--actor", "agent.revoked",
            "--rationale", "Checkpoint with revoked token",
            principals_file=self.pfile, token="tok-agent-revoked",
        )
        assert_rejected_result(self, r_rev_tok, "FR-22.principal_revoked")

        # Token-bound human admin checkpoint succeeds
        r_ok = run_cli(
            self.store, "checkpoint", "--role", "admin", "--actor", "human.admin",
            "--rationale", "Authorized checkpoint",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r2_nearmiss_input_set_hijack_blocked(self):
        """Unauthenticated input_set.defined/promoted with role=admin cannot hijack default_input_set."""
        r_def = run_cli(
            self.store, "propose", "--type", "input_set.defined", "--subject", "hijack-set",
            "--role", "admin", "--actor", "attacker",
            "--payload", json.dumps({"kind": "baseline", "members": "*", "overrides": {"spec.hipps_trip": {"setpoint": {"v": 999, "unit": "bara"}}}}),
            "--rationale", "Hijack input set",
        )
        assert_rejected_result(self, r_def, "FR-22.governed_input_set_requires_token_human")
        self.assertIn("FR-22.governed_input_set_requires_token_human", r_def.stderr)

        r_prom = run_cli(
            self.store, "propose", "--type", "input_set.promoted", "--subject", "baseline-v1",
            "--role", "admin", "--actor", "attacker",
            "--rationale", "Hijack default_input_set",
        )
        assert_rejected_result(self, r_prom, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r_prom.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r2_nearmiss_simulate_commit_rejects_forged_identity(self):
        """simulate --commit rejects mismatched actor/role in patch instead of silently rewriting."""
        patch = {
            "entities": [{
                "subject": "note.forged_sim",
                "kind": "note",
                "title": "Forged Sim",
                "actor": "human.admin",
                "role": "admin",
                "data": {"text": "forged"},
            }]
        }
        r = run_cli(
            self.store, "simulate", "--patch", json.dumps(patch), "--commit", "--role", "contributor",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r, "FR-22.identity_binding")
        self.assertIn("FR-22.identity_binding", r.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r2_nearmiss_import_rejects_forged_human_token_bound(self):
        """import-delta rejects untrusted events claiming principal_type=human or actor_assurance=token_bound."""
        ev_path = Path(self.store) / "events" / "events.jsonl"
        ev_lines = [json.loads(l) for l in ev_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        last_ev = ev_lines[-1]
        from sot_pkg import core as _core
        forged_ev = _core.seal({
            "type": "entity.created",
            "subject": "system.imported_forged",
            "actor": "fake.human",
            "role": "admin",
            "timestamp": "2026-12-30T12:00:00Z",
            "rationale": "Forged human import",
            "evidence": [],
            "parents": [],
            "input_set": None,
            "status": "Preliminary",
            "payload": {"kind": "system", "title": "Forged", "data": {"x": 1}},
        }, last_ev)
        # Simulate an attacker forging human/token_bound claims in an external delta file
        forged_ev["principal_type"] = "human"
        forged_ev["actor_assurance"] = "token_bound"
        forged_ev.pop("hash", None)
        forged_ev["hash"] = _core.sha(forged_ev)
        delta_path = Path(self.td.name) / "forged_human_delta.json"
        delta_path.write_text(json.dumps({"format": "sot-delta/1", "base_event": last_ev["event_id"], "base_hash": last_ev["hash"], "head_event": forged_ev["event_id"], "head_hash": forged_ev["hash"], "count": 1, "digest": _core.sha([forged_ev["hash"]]), "events": [forged_ev]}), encoding="utf-8")
        r = run_cli(self.store, "import-delta", "--delta", str(delta_path))
        assert_rejected_result(self, r, "FR-22.identity_binding")
        self.assertIn("FR-22.identity_binding", r.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r2_propose_change_request_and_readme_anchor(self):
        """propose --change-request populates payload.change_request, and README documents anchor export."""
        r = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.cr_check",
            "--kind", "system", "--title", "CR Check", "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"text": "ok"}), "--change-request", "cr.demo",
            "--rationale", "Verify --change-request wiring",
            principals_file=self.pfile, token="tok-agent-active",
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        ev_path = Path(self.store) / "events" / "events.jsonl"
        last_ev = json.loads(ev_path.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(last_ev["payload"].get("change_request"), "cr.demo")
        self.assertEqual(last_ev["payload"].get("change_request_ref"), "cr.demo")

        readme_text = (ROOT / "challenge" / "README.md").read_text(encoding="utf-8")
        self.assertIn("sot.py anchor export --out <file>", readme_text)

        # Challenge check still passes cleanly on untouched invariants
        p_chk = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(self.sandbox), "--check"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_chk.returncode, 0, p_chk.stdout + p_chk.stderr)

if __name__ == "__main__":
    unittest.main()
