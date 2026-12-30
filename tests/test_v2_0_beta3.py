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
        self.assertNotEqual(r_w4.returncode, 0)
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
        self.assertNotEqual(r_agent_res.returncode, 0)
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

        # Authorized human reviewer with complete conflict_resolution succeeds
        r_human_res = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "reviewer", "--actor", "alice.cpl",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 83.3, "unit": "%"}}),
            "--field-provenance", json.dumps({
                "availability_15yr_annualised_pct": {
                    "kind": "sourced",
                    "basis": "decided",
                    "sources": [{"document": "P16", "page": 29}],
                    "conflict_resolution": {
                        "resolved_by": "alice.cpl",
                        "basis": "304/365 days = 83.3% reconciles with 61 days/yr losses in Table 5-2; 86% was a header typo.",
                        "source": {"document": "P16", "page": 29, "table": "Table 5-2"},
                    },
                }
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
        self.assertNotEqual(r_bad_create.returncode, 0)
        self.assertIn("FR-08.verified_interface_requires_signoffs", r_bad_create.stdout + r_bad_create.stderr)

        # Promoting to Verified with 0 sign-offs is rejected
        r_prom0 = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "if.tp13",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--rationale", "Try promoting without sign-offs",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertNotEqual(r_prom0.returncode, 0)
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
        self.assertNotEqual(r_prom1.returncode, 0)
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
        self.assertNotEqual(r_unauth.returncode, 0)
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
        self.assertNotEqual(r_blocked.returncode, 0)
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


if __name__ == "__main__":
    unittest.main()
