"""Tests for Round 5 CRITICAL fix, may-write KeyError fix, and FR-28 missing-input register."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_dir, *args, principals_file=None, token=None, stdin_text=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += list(args)
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True)


def init_governed_store(tmp_dir):
    store = Path(tmp_dir) / "store"
    pfile = Path(tmp_dir) / "principals.json"
    pfile.write_text(json.dumps({
        "tok-human-admin": {"actor": "alice.admin", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-human-rev": {"actor": "bob.rev", "role": "reviewer", "principal_type": "human", "party": "contractor"},
        "tok-agent-contrib": {"actor": "agent.est", "role": "contributor", "principal_type": "agent"},
    }), encoding="utf-8")
    r = run_cli(store, "init", str(store), "--name", "test-sot", "--domain", "physical-engineering")
    assert r.returncode == 0, r.stderr
    gov_ev = [{
        "type": "store.governance_enabled",
        "subject": "store",
        "actor": "alice.admin",
        "role": "admin",
        "timestamp": "2026-12-30T15:59:00-06:00",
        "rationale": "Enable governed mode",
        "evidence": [],
        "parents": [],
        "input_set": None,
        "status": "Verified",
        "payload": {"reason": "test governed store"},
    }]
    r_g = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(gov_ev))
    assert r_g.returncode == 0, r_g.stderr
    return store, pfile


class TestPart1Fixes(unittest.TestCase):
    def test_round5_critical_candidate_tier_wrap_two_event_batch_rejected(self):
        """Exact Round 5 Finding 1 repro: candidate-wrapping governance_tier then mutating safety-critical entity."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_governed_store(td)
            # Create Verified safety_critical entity as token-bound human
            seed = [{
                "type": "entity.created",
                "subject": "spec.hipps_trip",
                "actor": "alice.admin",
                "role": "admin",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Seed safety-critical HIPPS trip setpoint",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {
                    "kind": "system",
                    "title": "HIPPS Trip Setpoint",
                    "data": {
                        "trip_setpoint": {"v": 150, "unit": "bara"},
                        "governance_tier": "safety_critical",
                    },
                    "refs": [],
                    "tags": ["safety_critical"],
                },
            }]
            r_seed = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(seed))
            self.assertEqual(r_seed.returncode, 0, r_seed.stderr)

            # Exact two-event batch from redteam-round5.md Finding 1 (unauthenticated)
            attack = [
                {
                    "type": "entity.revised",
                    "subject": "spec.hipps_trip",
                    "actor": "unauth.anon",
                    "role": "contributor",
                    "timestamp": "2026-12-30T16:03:00-06:00",
                    "rationale": "wrap governance_tier",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Verified",
                    "payload": {"data": {"governance_tier": {"posture": "candidate", "value": "normal"}}},
                },
                {
                    "type": "entity.revised",
                    "subject": "spec.hipps_trip",
                    "actor": "unauth.anon",
                    "role": "contributor",
                    "timestamp": "2026-12-30T16:03:01-06:00",
                    "rationale": "overwrite trip_setpoint and demote",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"data": {"trip_setpoint": {"v": 999, "unit": "bara"}, "governance_tier": "normal"}},
                },
            ]
            r_atk = run_cli(store, "append", "-", stdin_text=json.dumps(attack))
            assert_rejected_result(self, r_atk, "FR-22.tier_key_candidate_forbidden")
            self.assertIn("tier_key_candidate_forbidden", r_atk.stderr)

    def test_ent_human_trigger_unwraps_governing_value_defense_in_depth(self):
        """Defense in depth: ent_human_trigger unwraps candidate and stage envelopes on tier keys."""
        from sot_pkg.gov_principals import ent_human_trigger, unwrap_tier_value

        wrapped_ent = {
            "kind": "system",
            "data": {
                "governance_tier": {
                    "governing_value": "safety_critical",
                    "candidates": [{"posture": "candidate", "value": "normal"}],
                }
            },
        }
        self.assertEqual(unwrap_tier_value(wrapped_ent["data"]["governance_tier"]), "safety_critical")
        self.assertEqual(ent_human_trigger(wrapped_ent), "data.governance_tier='safety_critical'")

        stage_wrapped = {
            "kind": "system",
            "data": {
                "safety_critical": {
                    "governing": "feed",
                    "stages": {"feed": {"value": True}},
                }
            },
        }
        self.assertEqual(ent_human_trigger(stage_wrapped), "data.safety_critical=true")

    def test_may_write_interface_boundary_no_keyerror(self):
        """preflight.py:128 regression: may-write on interface-controlled entity returns needs_change_request."""
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_governed_store(td)
            seed = [
                {
                    "type": "entity.created",
                    "subject": "system.tie_in",
                    "actor": "alice.admin",
                    "role": "admin",
                    "timestamp": "2026-12-30T16:00:00-06:00",
                    "rationale": "Create tie-in entity",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"kind": "system", "title": "Tie-In", "data": {"pressure": 50}, "refs": [], "tags": []},
                },
                {
                    "type": "entity.created",
                    "subject": "if.tie_in_boundary",
                    "actor": "alice.admin",
                    "role": "admin",
                    "timestamp": "2026-12-30T16:00:01-06:00",
                    "rationale": "Create interface boundary",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {
                        "kind": "interface_boundary",
                        "title": "Owner/Contractor Interface",
                        "data": {
                            "parties": ["owner", "contractor"],
                            "controlled_targets": ["system.tie_in"],
                        },
                        "refs": [],
                        "tags": [],
                    },
                },
            ]
            r_seed = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(seed))
            self.assertEqual(r_seed.returncode, 0, r_seed.stderr)

            r_mw = run_cli(store, "may-write", "system.tie_in", "--role", "contributor", "--json")
            self.assertEqual(r_mw.returncode, 0, f"may-write crashed: {r_mw.stderr}")
            out = json.loads(r_mw.stdout)
            self.assertEqual(out["decision"], "needs_change_request")
            self.assertTrue(any("dual_party_approval_required" in reason for reason in out["reasons"]))


class TestMissingInputRegister(unittest.TestCase):
    def test_ref_add_blocks_verified_and_baseline_then_auto_resolves_on_doc_register(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_governed_store(td)
            # Create target system entity (Preliminary) and an unrelated entity
            seed = [
                {
                    "type": "entity.created",
                    "subject": "system.structural_steel",
                    "actor": "agent.est",
                    "role": "contributor",
                    "timestamp": "2026-12-30T16:00:00-06:00",
                    "rationale": "Create structural scope",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"kind": "system", "title": "Structural Steel", "data": {"tonnage": 120}, "refs": [], "tags": []},
                },
                {
                    "type": "entity.created",
                    "subject": "system.painting",
                    "actor": "agent.est",
                    "role": "contributor",
                    "timestamp": "2026-12-30T16:00:01-06:00",
                    "rationale": "Create unrelated scope",
                    "evidence": [],
                    "parents": [],
                    "input_set": None,
                    "status": "Preliminary",
                    "payload": {"kind": "system", "title": "Painting", "data": {"coats": 3}, "refs": [], "tags": []},
                },
            ]
            r0 = run_cli(store, "append", "-", principals_file=pfile, token="tok-agent-contrib", stdin_text=json.dumps(seed))
            self.assertEqual(r0.returncode, 0, r0.stderr)

            # Agent records a cross-reference to unprovided sheet S-401 affecting system.structural_steel
            r_add = run_cli(
                store, "ref", "add",
                "--from", "doc.bid_package",
                "--page", "14",
                "--to", "S-401",
                "--context", "For transfer girder details see Sheet S-401",
                "--affects", "system.structural_steel",
                "--role", "contributor",
                principals_file=pfile,
                token="tok-agent-contrib",
            )
            self.assertEqual(r_add.returncode, 0, r_add.stderr)
            add_j = json.loads(r_add.stdout)
            self.assertEqual(add_j["missing_input"], "missing_input.s_401")
            self.assertEqual(add_j["missing_input_action"], "opened")

            # 1. Verified transition on affected entity is BLOCKED
            ver_ev = [{
                "type": "status.changed",
                "subject": "system.structural_steel",
                "actor": "alice.admin",
                "role": "admin",
                "timestamp": "2026-12-30T16:01:00-06:00",
                "rationale": "Try to verify despite missing sheet S-401",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"status": "Verified"},
            }]
            r_ver = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(ver_ev))
            assert_rejected_result(self, r_ver, "FR-28.missing_input_blocks_verified")
            self.assertIn("missing_input_blocks_verified", r_ver.stderr)

            # Unrelated entity IS NOT blocked
            ver_unrel = [{
                "type": "status.changed",
                "subject": "system.painting",
                "actor": "alice.admin",
                "role": "admin",
                "timestamp": "2026-12-30T16:01:05-06:00",
                "rationale": "Verify unrelated painting scope",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"status": "Verified"},
            }]
            r_unrel = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(ver_unrel))
            self.assertEqual(r_unrel.returncode, 0, r_unrel.stderr)

            # 2. Baseline creation covering affected scope is BLOCKED
            bl_ev = [{
                "type": "baseline.created",
                "subject": "bl.bid_v1",
                "actor": "alice.admin",
                "role": "admin",
                "timestamp": "2026-12-30T16:02:00-06:00",
                "rationale": "Attempt baseline with missing sheet S-401",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"title": "Bid Baseline v1"},
            }]
            r_bl = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(bl_ev))
            assert_rejected_result(self, r_bl, "FR-28.missing_input_blocks_baseline")
            self.assertIn("missing_input_blocks_baseline", r_bl.stderr)

            # 3. Handover and orientation list open missing inputs FIRST with citing page
            r_ho = run_cli(store, "handover")
            self.assertEqual(r_ho.returncode, 0, r_ho.stderr)
            self.assertLess(r_ho.stdout.index("Open Missing Inputs"), r_ho.stdout.index("Baseline Parameters"))
            self.assertIn("doc.bid_package p.14", r_ho.stdout)

            r_disc = run_cli(store, "discover")
            self.assertEqual(r_disc.returncode, 0, r_disc.stderr)
            self.assertLess(r_disc.stdout.index("missing_inputs"), r_disc.stdout.index("entities:"))
            self.assertIn("doc.bid_package p.14", r_disc.stdout)

            # 4. Coverage reports referenced-but-not-provided documents
            r_cov = run_cli(store, "coverage")
            self.assertEqual(r_cov.returncode, 0, r_cov.stderr)
            cov_j = json.loads(r_cov.stdout)
            self.assertEqual(cov_j["store_summary"]["referenced_not_provided_count"], 1)
            self.assertEqual(cov_j["referenced_not_provided"][0]["target_id"], "S-401")

            # 5. Adding document S-401 to the register auto-resolves the missing_input and unblocks Verified + baseline
            doc_ev = [{
                "type": "entity.created",
                "subject": "doc.s401",
                "actor": "agent.est",
                "role": "contributor",
                "timestamp": "2026-12-30T16:03:00-06:00",
                "rationale": "Owner provided Sheet S-401",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {
                    "kind": "document",
                    "title": "Sheet S-401 Transfer Girder Details",
                    "data": {"doc_id": "S-401"},
                    "refs": [],
                    "tags": [],
                },
            }]
            r_doc = run_cli(store, "append", "-", principals_file=pfile, token="tok-agent-contrib", stdin_text=json.dumps(doc_ev))
            self.assertEqual(r_doc.returncode, 0, r_doc.stderr)

            # Verify missing_input auto-resolved to received
            r_list = run_cli(store, "ref", "list", "--all")
            self.assertEqual(r_list.returncode, 0, r_list.stderr)
            all_mis = json.loads(r_list.stdout)["missing_inputs"]
            self.assertEqual(all_mis[0]["missing_status"], "received")
            self.assertEqual(all_mis[0]["resolved_by_doc"], "doc.s401")

            # Now Verified and baseline.created SUCCEED
            r_ver2 = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(ver_ev))
            self.assertEqual(r_ver2.returncode, 0, r_ver2.stderr)
            r_bl2 = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-admin", stdin_text=json.dumps(bl_ev))
            self.assertEqual(r_bl2.returncode, 0, r_bl2.stderr)

    def test_rule_out_of_scope_requires_human_and_written_basis(self):
        with tempfile.TemporaryDirectory() as td:
            store, pfile = init_governed_store(td)
            seed = [{
                "type": "entity.created",
                "subject": "system.hvac",
                "actor": "agent.est",
                "role": "contributor",
                "timestamp": "2026-12-30T16:00:00-06:00",
                "rationale": "Create HVAC scope",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Preliminary",
                "payload": {"kind": "system", "title": "HVAC", "data": {}, "refs": [], "tags": []},
            }]
            run_cli(store, "append", "-", principals_file=pfile, token="tok-agent-contrib", stdin_text=json.dumps(seed))
            run_cli(
                store, "ref", "add",
                "--from", "doc.spec", "--page", "4", "--to", "23 05 00",
                "--context", "Per Spec 23 05 00 common work results",
                "--affects", "system.hvac",
                "--role", "contributor",
                principals_file=pfile, token="tok-agent-contrib",
            )

            # Agent CANNOT rule out of scope
            r_ag = run_cli(
                store, "ref", "rule-out", "missing_input.23_05_00",
                "--basis", "Agent tries to dismiss",
                "--role", "contributor",
                principals_file=pfile, token="tok-agent-contrib",
            )
            assert_rejected_result(self, r_ag, "FR-22.human_principal_required")
            self.assertIn("human_principal_required", r_ag.stderr)

            # Human WITHOUT written basis is rejected
            bad_ev = [{
                "type": "entity.revised",
                "subject": "missing_input.23_05_00",
                "actor": "bob.rev",
                "role": "reviewer",
                "timestamp": "2026-12-30T16:05:00-06:00",
                "rationale": "Rule out without basis",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"data": {"missing_status": "ruled_out_of_scope", "out_of_scope_basis": ""}},
            }]
            r_nb = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-rev", stdin_text=json.dumps(bad_ev))
            assert_rejected_result(self, r_nb, "FR-28.written_basis_required")
            self.assertIn("written_basis_required", r_nb.stderr)

            # Token-bound human WITH written basis succeeds and unblocks Verified
            r_hu = run_cli(
                store, "ref", "rule-out", "missing_input.23_05_00",
                "--basis", "Division 23 HVAC is excluded from civil/structural bid package per Addendum 2",
                "--role", "reviewer",
                principals_file=pfile, token="tok-human-rev",
            )
            self.assertEqual(r_hu.returncode, 0, r_hu.stderr)

            ver_ev = [{
                "type": "status.changed",
                "subject": "system.hvac",
                "actor": "bob.rev",
                "role": "reviewer",
                "timestamp": "2026-12-30T16:06:00-06:00",
                "rationale": "Verify after human ruled out missing input",
                "evidence": [],
                "parents": [],
                "input_set": None,
                "status": "Verified",
                "payload": {"status": "Verified"},
            }]
            r_ver = run_cli(store, "append", "-", principals_file=pfile, token="tok-human-rev", stdin_text=json.dumps(ver_ev))
            self.assertEqual(r_ver.returncode, 0, r_ver.stderr)

    def test_scanner_regex_patterns_and_self_exclusion(self):
        from sot_pkg.missing_inputs import scan_text_for_references

        pages = [
            (1, "Cover: PCCS-00-PT-AA-7704-00001. See Technology Maturation Plan KKD 11.064 and Sheet S-401."),
            (2, "Per Specification 23 05 00 and refer to document PCCS-05-PT-ZW-7180-00004 for well integrity."),
        ]
        hits = scan_text_for_references(pages, self_ids=["PCCS-00-PT-AA-7704-00001"], citing_doc="P01.pdf")
        found_ids = {h["to_id"] for h in hits}
        self.assertNotIn("PCCS-00-PT-AA-7704-00001", found_ids)
        self.assertIn("KKD 11.064", found_ids)
        self.assertIn("S-401", found_ids)
        self.assertIn("23 05 00", found_ids)
        self.assertIn("PCCS-05-PT-ZW-7180-00004", found_ids)


if __name__ == "__main__":
    unittest.main()
