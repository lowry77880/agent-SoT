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
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("FR-22.identity_binding", proc.stdout + proc.stderr)

        # Also test unauthenticated append forging principal_type=human / actor_assurance=token_bound
        batch_unauth = [dict(batch[0], actor_assurance="token_bound")]
        proc2 = subprocess.run(
            [sys.executable, str(SOT), "--root", str(self.store), "append", "-"],
            input=json.dumps(batch_unauth), cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertNotEqual(proc2.returncode, 0)
        self.assertIn("FR-22.identity_binding", proc2.stdout + proc2.stderr)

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
        self.assertNotEqual(r_imp.returncode, 0)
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
        self.assertNotEqual(r_imp2.returncode, 0)
        self.assertIn("FR-22.principal_revoked", r_imp2.stdout + r_imp2.stderr)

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
        self.assertNotEqual(r.returncode, 0)
        sim_out = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        self.assertFalse(sim_out.get("committed", False))
        self.assertIn("FR-22", r.stdout + r.stderr)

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
        self.assertNotEqual(r4.returncode, 0)
        self.assertIn("FR-25.hold_scope_protected", r4.stdout + r4.stderr)

        # Bypass 5: agent reviewer tries to close hold.thermal_relief
        r5 = run_cli(
            self.store, "hold", "close", "hold.thermal_relief",
            "--role", "reviewer", "--actor", "agent.reviewer",
            "--rationale", "agent closes hold",
            principals_file=self.pfile, token="tok-agent-reviewer",
        )
        self.assertNotEqual(r5.returncode, 0)
        self.assertIn("FR-22.human_principal_required", r5.stdout + r5.stderr)

    def test_bypass6_omitting_principal_token_fails_closed_on_conflict_resolution(self):
        """Red-team Bypass 6: omitting --principal-token cannot bypass conflict-resolution gate."""
        r6 = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "system.om_economics",
            "--role", "reviewer", "--actor", "fake.reviewer",
            "--data", json.dumps({"availability_15yr_annualised_pct": {"v": 85, "unit": "%"}}),
            "--conflict-resolution", json.dumps({"resolved_by": "fake.reviewer", "basis": "unauth", "source": "P16"}),
            "--rationale", "unauthenticated conflict flatten",
        )
        self.assertNotEqual(r6.returncode, 0)
        self.assertIn("FR-12.conflict_flattening_blocked", r6.stdout + r6.stderr)

    def test_hash_chained_revocation_tampering_and_direct_gate_refusal(self):
        """Revocations live in hash-chained events.jsonl; deleting them fails verify; direct log write refused."""
        ev_lines = (self.store / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines()
        rev_lines = [l for l in ev_lines if '"principal.revoked"' in l]
        self.assertEqual(len(rev_lines), 1, "Challenge setup must record revocation as a hash-chained principal.revoked event")

        # Direct call to write_sealed_events_to_log without _GATE_TOKEN is refused
        from sot_pkg.commit_gate import write_sealed_events_to_log
        from sot_pkg.core import SotError
        with self.assertRaisesRegex(SotError, "GATE.direct_write_forbidden"):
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
        self.assertNotEqual(v.returncode, 0)
        self.assertFalse(json.loads(v.stdout)["ok"])


if __name__ == "__main__":
    unittest.main()
