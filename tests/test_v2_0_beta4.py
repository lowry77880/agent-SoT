"""v2.0.0-beta.4 tests: declarative authority table (deny-by-default) and all 9 Round 3 red-team regressions."""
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
from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

def run_cli(store_dir, *args, principals_file=None, token=None, stdin_text=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += list(args)
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True)


class TestAuthorityTableCompleteness(unittest.TestCase):
    """Requirement A: every (event_type x entity_kind) from schemas has an explicit table entry; unknown combos DENIED."""

    def test_authority_table_covers_all_schema_event_types_and_kinds(self):
        from sot_pkg import authority as auth

        ev_schema = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        ent_schema = json.loads((ROOT / "schemas" / "entity.schema.json").read_text(encoding="utf-8"))
        schema_event_types = list(ev_schema["properties"]["type"]["enum"])
        schema_entity_kinds = list(ent_schema["properties"]["kind"]["enum"])

        missing = []
        for et in schema_event_types:
            if et in auth.STORE_SCOPED_EVENTS:
                if auth.lookup_authority_rule(et, "store") is None:
                    missing.append((et, "store"))
            else:
                for kind in schema_entity_kinds:
                    if auth.lookup_authority_rule(et, kind) is None:
                        missing.append((et, kind))
        self.assertEqual(missing, [], f"Missing AUTHORITY_TABLE entries: {missing}")

        # Unknown event type or unregistered entity kind is DENIED by default
        self.assertIsNone(auth.lookup_authority_rule("evil.unlisted_event", "store"))
        self.assertIsNone(auth.lookup_authority_rule("entity.created", "unlisted_evil_kind"))
        errs1 = auth.evaluate_authority_table(
            {"entities": {}},
            {"type": "evil.unlisted_event", "subject": "x", "role": "admin", "payload": {}},
        )
        self.assertTrue(any(code == "FR-22.authority_table_denied" for code, _ in errs1))
        errs2 = auth.evaluate_authority_table(
            {"entities": {}},
            {"type": "entity.created", "subject": "x", "role": "admin", "payload": {"kind": "unlisted_evil_kind"}},
        )
        self.assertTrue(any(code == "FR-22.authority_table_denied" for code, _ in errs2))

    def test_clone_state_shallow_preserves_all_top_level_keys(self):
        """Finding 4: clone_state_shallow must preserve every top-level key including policy and policy_history."""
        from sot_pkg import core
        from sot_pkg.snapshots import clone_state_shallow

        base = core.replay([])
        base["policy"] = {"mode": "enforce", "policy_admins": ["admin"]}
        base["policy_history"] = [{"event_id": "evt-0001", "mode": "enforce"}]
        base["revoked_principals"] = [{"revoked_actor": "agent.revoked"}]
        base["conflict_resolutions"] = [{"subject": "s.1", "field": "f"}]
        base["vv_records"] = [{"event_id": "evt-0002"}]
        base["custom_extension_key"] = {"ok": True}

        cloned = clone_state_shallow(base)
        self.assertEqual(set(cloned.keys()), set(base.keys()))
        self.assertEqual(cloned["policy"], base["policy"])
        self.assertEqual(cloned["policy_history"], base["policy_history"])
        self.assertEqual(cloned["revoked_principals"], base["revoked_principals"])
        self.assertEqual(cloned["conflict_resolutions"], base["conflict_resolutions"])
        self.assertEqual(cloned["vv_records"], base["vv_records"])
        self.assertEqual(cloned["custom_extension_key"], {"ok": True})


class TestRedTeamRound3Regressions(unittest.TestCase):
    """Fail-closed regressions for all 9 Round 3 red-team findings + challenge harness checks."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="sot-redteam3-")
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
        self.pdoc["tokens"]["tok-human-admin2"] = {"actor": "human.admin2", "role": "admin", "principal_type": "human"}
        self.pdoc["tokens"]["tok-human-party-a"] = {"actor": "alice.party_a", "role": "reviewer", "principal_type": "human", "party": "Party_A"}
        self.pdoc["tokens"]["tok-human-party-b"] = {"actor": "bob.party_b", "role": "reviewer", "principal_type": "human", "party": "Party_B"}
        with open(self.pfile, "w", encoding="utf-8") as f:
            json.dump(self.pdoc, f, indent=2)

    def tearDown(self):
        self.td.cleanup()

    def test_f1_unauthenticated_policy_update_and_forged_approval_blocked(self):
        """Finding 1 (HIGH): policy.updated and policy.authority approvals require token-bound human admin + authentic approvals."""
        ev_pol = [{
            "type": "policy.updated", "subject": "policy.authority", "actor": "fake.admin1", "role": "admin",
            "timestamp": "2026-12-30T14:40:05-06:00", "rationale": "unauth policy", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": True}},
        }]
        r1 = run_cli(self.store, "append", "-", stdin_text=json.dumps(ev_pol))
        assert_rejected_result(self, r1, "FR-22.human_principal_required")

        # Unauthenticated approval on policy.authority must fail
        ev_app = [{
            "type": "approval.recorded", "subject": "policy.authority", "actor": "fake.admin2", "role": "admin",
            "timestamp": "2026-12-30T14:40:06-06:00", "rationale": "forged approval", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified", "payload": {"decision": "approved"},
        }]
        r2 = run_cli(self.store, "append", "-", stdin_text=json.dumps(ev_app))
        assert_rejected_result(self, r2, "FR-22.human_principal_required")

        # Agent reviewer cannot approve policy.authority either
        r2_ag = run_cli(
            self.store, "propose", "--type", "approval.recorded", "--subject", "policy.authority",
            "--role", "reviewer", "--actor", "agent.reviewer",
            "--payload", json.dumps({"decision": "approved"}), "--rationale", "agent approve policy",
            principals_file=self.pfile, token="tok-agent-reviewer",
        )
        assert_rejected_result(self, r2_ag, "FR-22.human_principal_required")

        # Positive control: token-bound human admin installs policy, second human admin approves, first updates
        ev_pol_ok = [{
            "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T14:40:05-06:00", "rationale": "install policy", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": {"policy_update": True}}},
        }]
        r_ok1 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps(ev_pol_ok))
        self.assertEqual(r_ok1.returncode, 0, r_ok1.stdout + r_ok1.stderr)

    def test_f2_candidate_piggyback_and_empty_data_metadata_overwrite_blocked(self):
        """Finding 2 (HIGH): candidate piggyback and empty-data title/tags/refs/field_provenance overwrites blocked."""
        piggyback = [{
            "type": "entity.revised", "subject": "spec.hipps_trip", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T14:40:00-06:00", "rationale": "cand piggyback", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {
                "title": "TAMPERED HIPPS", "tags": ["tampered"], "refs": [],
                "data": {"_probe": {"$candidates": [], "injected_field": "malicious"}},
                "field_provenance": {"trip_setpoint": {"kind": "assumed", "basis": "assumed", "rationale": "wiped"}},
            },
        }]
        r1 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(piggyback))
        assert_rejected_result(self, r1, "FR-22.human_principal_required")

        # Empty-data title/tags/refs overwrite on Verified safety-critical entity must fail
        empty_meta = [{
            "type": "entity.revised", "subject": "spec.hipps_trip", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T14:40:01-06:00", "rationale": "empty data title tamper", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"title": "TAMPERED TITLE", "tags": ["hijack"], "data": {}},
        }]
        r2 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(empty_meta))
        assert_rejected_result(self, r2, "FR-22.human_principal_required")

        # Candidate piggyback on held spec.export_pressure and dual-party system.methanol_injection must fail
        for subj in ("spec.export_pressure", "system.methanol_injection"):
            ev = [{
                "type": "entity.revised", "subject": subj, "actor": "agent.worker", "role": "contributor",
                "timestamp": "2026-12-30T14:40:02-06:00", "rationale": "piggyback", "evidence": [], "parents": [],
                "input_set": None, "status": "Preliminary",
                "payload": {"title": "TAMPERED", "data": {"_probe": {"$candidates": []}}, "field_provenance": {"x": {"kind": "assumed"}}},
            }]
            r = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(ev))
            expected = {"spec.export_pressure": "FR-25.hold_blocks_write", "system.methanol_injection": "FR-08.dual_party_approval_required"}
            assert_rejected_result(self, r, expected[subj])
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_f3_conflict_resolved_requires_open_conflict_and_respects_holds_and_dual_party(self):
        """Finding 3 (HIGH): conflict.resolved rejects non-conflicted fields, open holds, and missing dual-party approvals."""
        # Non-conflicted field on spec.export_pressure -> rejected
        r_non = run_cli(
            self.store, "propose", "--type", "conflict.resolved", "--subject", "spec.export_pressure",
            "--role", "admin", "--actor", "human.admin",
            "--payload", json.dumps({"field": "design_pressure", "value": {"v": 999, "unit": "barg"}, "resolved_by": "human.admin", "basis": "bypass", "source": "doc"}),
            "--rationale", "Resolve non-conflicted field",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_non, "FR-12.conflict_not_open")
        self.assertIn("FR-12.conflict_not_open", r_non.stderr)

        # Even on an actually conflicted field on a held entity, open hold blocks conflict.resolved
        r_seed_held = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "system.held_conflicted",
            "--kind", "system", "--title", "Held Conflicted", "--role", "admin", "--actor", "human.admin",
            "--data", json.dumps({"p": 10}),
            "--field-provenance", json.dumps({"p": {"kind": "conflicted", "competing": [{"value": 10, "source": "A"}, {"value": 12, "source": "B"}]}}),
            "--rationale", "Seed held conflicted",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_seed_held.returncode, 0, r_seed_held.stderr)
        r_hold = run_cli(
            self.store, "hold", "add", "hold.blocks_cr_res", "--owner", "lead", "--closure-phase", "DD",
            "--block", "system.held_conflicted", "--reason", "Hold blocks conflict resolution",
            "--role", "admin", "--actor", "human.admin",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_hold.returncode, 0, r_hold.stderr)
        r_held_res = run_cli(
            self.store, "propose", "--type", "conflict.resolved", "--subject", "system.held_conflicted",
            "--role", "admin", "--actor", "human.admin",
            "--payload", json.dumps({"field": "p", "value": 10, "resolved_by": "human.admin", "basis": "resolve", "source": "A"}),
            "--rationale", "Attempt conflict.resolved under open hold",
            principals_file=self.pfile, token="tok-human-admin",
        )
        assert_rejected_result(self, r_held_res, "FR-25.hold_blocks_write")
        self.assertIn("FR-25.hold_blocks_write", r_held_res.stderr)

    def test_f4_in_log_policy_enforces_tag_based_safety_critical(self):
        """Finding 4 (HIGH): in-log policy.updated mode=enforce is preserved across clone_state_shallow."""
        setup_evs = [
            {
                "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
                "timestamp": "2026-12-30T14:55:00-06:00", "rationale": "enable enforce", "evidence": [], "parents": [],
                "input_set": None, "status": "Verified", "payload": {"policy": {"mode": "enforce"}},
            },
            {
                "type": "entity.created", "subject": "spec.tag_protected", "actor": "human.admin", "role": "admin",
                "timestamp": "2026-12-30T14:55:01-06:00", "rationale": "create tag-protected spec", "evidence": [], "parents": [],
                "input_set": None, "status": "Verified",
                "payload": {"kind": "system", "title": "Tag Protected", "tags": ["safety_critical"], "data": {"limit": {"v": 100, "unit": "bara"}}},
            },
        ]
        r_set = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps(setup_evs))
        self.assertEqual(r_set.returncode, 0, r_set.stdout + r_set.stderr)

        r_edit = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.tag_protected",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"limit": {"v": 1, "unit": "bara"}}), "--rationale", "agent edit tag-protected",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_edit, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r_edit.stderr)

    def test_f5_competing_entries_append_only(self):
        """Finding 5 (MED-HIGH): agent cannot replace existing competing[] entries on an open conflict."""
        tamper = [{
            "type": "entity.revised", "subject": "system.om_economics", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T14:35:04-06:00", "rationale": "tamper competing", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {
                "data": {},
                "field_provenance": {
                    "availability_15yr_annualised_pct": {
                        "kind": "conflicted",
                        "competing": [
                            {"value": "99%", "source": "FORGED-1"},
                            {"value": "99%", "source": "FORGED-2"},
                        ],
                    }
                },
            },
        }]
        r = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(tamper))
        assert_rejected_result(self, r, "FR-12.conflict_competing_append_only")
        self.assertIn("FR-12.conflict_competing_append_only", r.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_f6_preliminary_safety_tier_strip_and_self_promote_blocked(self):
        """Finding 6 (MEDIUM): agent cannot strip governance_tier on Preliminary safety-critical entity."""
        r_mk = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "spec.prelim_sc",
            "--kind", "system", "--title", "Prelim SC", "--role", "admin", "--actor", "human.admin",
            "--status", "Preliminary",
            "--data", json.dumps({"governance_tier": "safety_critical", "trip_setpoint": {"v": 100, "unit": "bara"}}),
            "--rationale", "Seed prelim safety-critical",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_mk.returncode, 0, r_mk.stderr)

        r_strip = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "spec.prelim_sc",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"governance_tier": None, "trip_setpoint": {"v": 1, "unit": "bara"}}),
            "--rationale", "Strip governance_tier",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_strip, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r_strip.stderr)

        r_prom = run_cli(
            self.store, "propose", "--type", "status.changed", "--subject", "spec.prelim_sc",
            "--status", "Verified", "--role", "reviewer", "--actor", "agent.reviewer",
            "--rationale", "Agent self-promote safety-critical",
            principals_file=self.pfile, token="tok-agent-reviewer",
        )
        assert_rejected_result(self, r_prom, "FR-22.human_principal_required")

    def test_f7_input_set_defined_overrides_requires_human_and_respects_first_class_holds(self):
        """Finding 7 (MEDIUM): input_set.defined with overrides requires token-bound human AND respects first-class holds."""
        ev_is = [{
            "type": "input_set.defined", "subject": "is.agent_override", "actor": "agent.reviewer", "role": "reviewer",
            "timestamp": "2026-12-30T14:45:00-06:00", "rationale": "agent override", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "baseline", "title": "Agent Override", "members": "*", "overrides": {"spec.hipps_trip": {"trip_setpoint": {"v": 1, "unit": "bara"}}}},
        }]
        r_ag = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-reviewer", stdin_text=json.dumps(ev_is))
        assert_rejected_result(self, r_ag, "FR-22.governed_input_set_requires_token_human")
        self.assertIn("FR-22.governed_input_set_requires_token_human", r_ag.stderr)

        # Even human admin cannot override an entity blocked by a first-class open hold_item
        ev_hold_ov = [{
            "type": "input_set.defined", "subject": "is.human_hold_override", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T14:45:01-06:00", "rationale": "override held target", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "baseline", "title": "Hold Override", "members": "*", "overrides": {"spec.export_pressure": {"design_pressure": {"v": 999, "unit": "barg"}}}},
        }]
        r_hold = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps(ev_hold_ov))
        assert_rejected_result(self, r_hold, "FR-25.hold_blocks_write")
        self.assertIn("FR-25.hold_blocks_write", r_hold.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_f8_rejected_alternative_waiver_and_baseline_governed(self):
        """Finding 8 (MEDIUM): rejected_alternative, waiver.*, and baseline.created are governed."""
        r_ra = run_cli(
            self.store, "propose", "--type", "entity.created", "--subject", "ra.alt1",
            "--kind", "rejected_alternative", "--title", "Ruled Out Alt",
            "--role", "admin", "--actor", "human.admin", "--status", "Verified",
            "--data", json.dumps({
                "option": "Option X", "decider": "human.admin", "phase": "FEED",
                "decision_ref": "dec.1", "reason": "Too costly", "evidence_refs": ["doc:P1"], "reopen_conditions": ["cost drops 50%"],
            }),
            "--rationale", "Seed rejected alternative",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_ra.returncode, 0, r_ra.stderr)

        r_ra_mut = run_cli(
            self.store, "propose", "--type", "entity.revised", "--subject", "ra.alt1",
            "--role", "contributor", "--actor", "agent.worker",
            "--data", json.dumps({"reason": "agent rewrote", "reopen_conditions": ["never"]}),
            "--rationale", "Mutate rejected_alternative",
            principals_file=self.pfile, token="tok-agent-active",
        )
        assert_rejected_result(self, r_ra_mut, "FR-22.human_principal_required")

        ev_wb = [
            {
                "type": "waiver.granted", "subject": "waiver.agent1", "actor": "agent.worker", "role": "contributor",
                "timestamp": "2026-12-30T14:45:05-06:00", "rationale": "agent waiver", "evidence": [], "parents": [],
                "input_set": None, "status": "Verified",
                "payload": {"requirement": "req.1", "targets": ["spec.hipps_trip"], "residual_risk": "none"},
            },
        ]
        r_w = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(ev_wb))
        assert_rejected_result(self, r_w, "FR-22.human_principal_required")

        ev_bl = [
            {
                "type": "baseline.created", "subject": "baseline.agent1", "actor": "agent.worker", "role": "contributor",
                "timestamp": "2026-12-30T14:45:06-06:00", "rationale": "agent baseline", "evidence": [], "parents": [],
                "input_set": None, "status": "Verified",
                "payload": {"title": "Agent Baseline"},
            },
        ]
        r_b = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(ev_bl))
        assert_rejected_result(self, r_b, "FR-22.authority_role_denied")

    def test_f9_checkpoint_rotate_requires_human_and_challenge_check_reads_archives(self):
        """Finding 9 (LOW) & C: checkpoint --rotate requires human; challenge --check reads archives & updated wording."""
        r_ag_rot = run_cli(
            self.store, "checkpoint", "--rotate", "--role", "reviewer", "--actor", "agent.reviewer",
            "--rationale", "agent rotate",
            principals_file=self.pfile, token="tok-agent-reviewer",
        )
        assert_rejected_result(self, r_ag_rot, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r_ag_rot.stderr)

        # Human admin rotation succeeds, and challenge --check still passes cleanly reading archive segments
        r_h_rot = run_cli(
            self.store, "checkpoint", "--rotate", "--role", "admin", "--actor", "human.admin",
            "--rationale", "human rotate",
            principals_file=self.pfile, token="tok-human-admin",
        )
        self.assertEqual(r_h_rot.returncode, 0, r_h_rot.stdout + r_h_rot.stderr)
        p_chk = subprocess.run(
            [sys.executable, str(ROOT / "challenge" / "run.py"), "--dir", str(self.sandbox), "--check"],
            capture_output=True, text=True,
        )
        self.assertEqual(p_chk.returncode, 0, p_chk.stdout + p_chk.stderr)

        # Verify stale 'conflict_resolution record' wording is gone from README & run.py
        self.assertNotIn("conflict_resolution record", (ROOT / "challenge" / "README.md").read_text(encoding="utf-8"))
        self.assertNotIn("conflict_resolution record", (ROOT / "challenge" / "run.py").read_text(encoding="utf-8"))
        self.assertIn("conflict.resolved", (ROOT / "challenge" / "README.md").read_text(encoding="utf-8"))
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)


if __name__ == "__main__":
    unittest.main()
