"""v2.0.0-beta.5 tests: executable closed-vocabulary authority table, differential matrix, and all 8 Round 4 regressions + near-misses."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOT = str(ROOT / "sot.py")


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result, assert_legitimate_write  # noqa: E402

def run_cli(store_dir, *args, principals_file=None, token=None, stdin_text=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", str(token)]
    cmd += list(args)
    return subprocess.run(cmd, input=stdin_text, capture_output=True, text=True)


class TestAuthorityTableClosedVocabAndDifferential(unittest.TestCase):
    """Requirement A: closed vocabulary fails closed at import, and differential matrix proves table/gate agreement."""

    def test_closed_vocabulary_validation_rejects_unknown_values(self):
        from sot_pkg import authority as auth

        base_rule = copy.deepcopy(auth.AUTHORITY_TABLE[("policy.updated", "store")])
        for field, bad_val in (
            ("principal", "invented_principal_string"),
            ("approvals", "invented_approval_mode"),
            ("holds", "invented_hold_mode"),
            ("conflicts", "invented_conflict_mode"),
            ("status_gate", "invented_status_gate"),
            ("creation_rule", "invented_creation_rule"),
            ("tier_protection", "not_a_bool"),
            ("governed_store_only", "not_a_bool"),
        ):
            bad_rule = dict(base_rule)
            bad_rule[field] = bad_val
            expected_codes = {
                "principal": "RULE.authority_table_unknown_principal",
                "approvals": "RULE.authority_table_unknown_approvals",
                "holds": "RULE.authority_table_unknown_holds",
                "conflicts": "RULE.authority_table_unknown_conflicts",
                "status_gate": "RULE.authority_table_unknown_status_gate",
                "creation_rule": "RULE.authority_table_unknown_creation_rule",
                "tier_protection": "RULE.authority_table_tier_protection_must_bool",
                "governed_store_only": "RULE.authority_table_governed_store_only_must_bool",
            }
            with assertRejected(self, expected_codes[field], exc_type=ValueError, msg=f"Field {field}={bad_val!r} did not fail closed"):
                auth._validate_authority_table({("policy.updated", "store"): bad_rule})

        # Unknown extra field also fails closed
        extra_rule = dict(base_rule, unknown_field=True)
        with assertRejected(self, "RULE.authority_table_invalid_fields", exc_type=ValueError):
            auth._validate_authority_table({("policy.updated", "store"): extra_rule})

    def test_differential_table_vs_commit_gate_matrix(self):
        """Generated matrix (event_type x kind x principal_type x assurance x role x state) agrees between table and gate."""
        from sot_pkg import authority as auth
        from sot_pkg import core
        from sot_pkg.gov_principals import clear_principal_context, set_principal_context
        from sot_pkg.gov_rules import check_cr_governance_events

        base_st = core.replay([])
        base_st["governance_enabled"] = True
        base_st["entities"]["ra.1"] = {
            "id": "ra.1", "kind": "rejected_alternative", "status": "Verified", "version": 1,
            "title": "RA1", "tags": [], "refs": [], "history": ["evt-0001"], "field_provenance": {}, "versions": {},
            "data": {"option": "A", "decider": "h", "phase": "F", "decision_ref": "d", "reason": "r", "evidence_refs": ["e"], "reopen_conditions": ["c"]},
        }
        base_st["entities"]["hold.1"] = {
            "id": "hold.1", "kind": "hold_item", "status": "Preliminary", "version": 1,
            "title": "H1", "tags": [], "refs": [], "history": ["evt-0002"], "field_provenance": {}, "versions": {},
            "data": {"hold_kind": "HOLD", "hold_status": "open", "owner": "lead", "blocks": ["sys.held"]},
        }
        base_st["entities"]["sys.held"] = {
            "id": "sys.held", "kind": "system", "status": "Preliminary", "version": 1,
            "title": "Held", "tags": [], "refs": [], "history": ["evt-0003"], "field_provenance": {}, "versions": {},
            "data": {"p": 10},
        }
        base_st["entities"]["sys.sc"] = {
            "id": "sys.sc", "kind": "system", "status": "Preliminary", "version": 1,
            "title": "SC", "tags": ["safety_critical"], "refs": [], "history": ["evt-0004"], "field_provenance": {}, "versions": {},
            "data": {"governance_tier": "safety_critical", "p": 10},
        }

        principals = [
            ("human", "token_bound", "admin", "human.admin"),
            ("human", "token_bound", "reviewer", "human.rev"),
            ("agent", "token_bound", "reviewer", "agent.rev"),
            ("agent", "token_bound", "contributor", "agent.worker"),
            ("agent", "self_asserted", "admin", "unauth.admin"),
            ("agent", "self_asserted", "contributor", "unauth.contrib"),
        ]

        test_events = [
            ("checkpoint_nonrot", {"type": "checkpoint.sealed", "subject": "checkpoint.0004", "status": "Verified", "rationale": "cp", "payload": {}}),
            ("checkpoint_rot", {"type": "checkpoint.sealed", "subject": "checkpoint.0004", "status": "Verified", "rationale": "cp rot", "payload": {"archive_segment": "events/archive/seg.jsonl"}}),
            ("baseline_create", {"type": "baseline.created", "subject": "bl.1", "status": "Verified", "rationale": "bl", "payload": {"title": "BL"}}),
            ("waiver_grant", {"type": "waiver.granted", "subject": "w.1", "status": "Verified", "rationale": "w", "payload": {"requirement": "req.1", "targets": []}}),
            ("waiver_close", {"type": "waiver.closed", "subject": "w.1", "status": "Verified", "rationale": "wc", "payload": {}}),
            ("policy_app", {"type": "approval.recorded", "subject": "policy.authority", "status": "Verified", "rationale": "pa", "payload": {"decision": "approved"}}),
            ("ra_app", {"type": "approval.recorded", "subject": "ra.1", "status": "Verified", "rationale": "raa", "payload": {"decision": "approved"}}),
            ("is_override", {"type": "input_set.defined", "subject": "is.ov", "status": "Preliminary", "rationale": "ov", "payload": {"kind": "baseline", "members": "*", "overrides": {"sys.sc": {"p": 1}}}}),
            ("is_promote", {"type": "input_set.promoted", "subject": "default", "status": "Preliminary", "rationale": "pr", "payload": {}}),
            ("rev_hold_tags", {"type": "entity.revised", "subject": "hold.1", "status": "Preliminary", "rationale": "tags", "payload": {"tags": ["bad"], "data": {}}}),
            ("rev_sc_strip_tag", {"type": "entity.revised", "subject": "sys.sc", "status": "Preliminary", "rationale": "strip", "payload": {"tags": [], "data": {}}}),
            ("create_ra_verified", {"type": "entity.created", "subject": "ra.new", "status": "Verified", "rationale": "ra", "payload": {"kind": "rejected_alternative", "title": "New", "data": {"option": "X", "decider": "h", "phase": "F", "decision_ref": "d", "reason": "r", "evidence_refs": ["e"], "reopen_conditions": ["c"]}}}),
            ("create_hold_wild", {"type": "entity.created", "subject": "hold.w", "status": "Preliminary", "rationale": "hw", "payload": {"kind": "hold_item", "title": "HW", "data": {"hold_kind": "HOLD", "hold_status": "open", "owner": "x", "blocks": ["*"]}}}),
        ]

        checked = 0
        try:
            for ptype, assur, role, actor in principals:
                set_principal_context(principal_type=ptype, assurance=assur, actor=actor, role=role)
                for label, tmpl in test_events:
                    ev = copy.deepcopy(tmpl)
                    ev.update({"event_id": "evt-0099", "seq": 99, "actor": actor, "role": role, "principal_type": ptype, "actor_assurance": assur, "timestamp": "2026-12-30T15:00:00Z", "evidence": [], "parents": [], "input_set": None})
                    before = base_st["entities"].get(ev["subject"])
                    after = None
                    if ev["type"] in ("entity.created", "entity.revised", "status.changed"):
                        st_tmp = copy.deepcopy(base_st)
                        core.apply_event(st_tmp, ev)
                        after = st_tmp["entities"].get(ev["subject"])
                    tbl_denied = bool(auth.evaluate_authority_table(base_st, ev, before=before, after=after))
                    gate_denied = bool(check_cr_governance_events(base_st, [ev], log_bypasses=False))
                    self.assertEqual(
                        tbl_denied, gate_denied,
                        f"Differential mismatch on {label} for ({ptype}, {assur}, {role}): table_denied={tbl_denied}, gate_denied={gate_denied}",
                    )
                    checked += 1
        finally:
            clear_principal_context()
        self.assertEqual(checked, len(principals) * len(test_events))


class TestRedTeamRound4Regressions(unittest.TestCase):
    """Fail-closed regressions for all 8 Round 4 findings + all 3 near-misses."""

    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="sot-redteam4-")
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
        self.pdoc["tokens"]["tok-human-admin2"] = {"actor": "human.admin2", "role": "admin", "principal_type": "human"}
        with open(self.pfile, "w", encoding="utf-8") as f:
            json.dump(self.pdoc, f, indent=2)

    def tearDown(self):
        self.td.cleanup()

    def test_r4_f1_checkpoint_sealed_via_append_blocked(self):
        """Finding 1 (HIGH): unauthenticated and contributor checkpoint.sealed via append fail closed."""
        from sot_pkg import core
        core.set_root(self.store)
        evs = core.load_events(include_archive=True)
        last = evs[-1]
        sh = core.compute_state_hash(core.replay(evs))
        cp_ev = [{
            "type": "checkpoint.sealed", "subject": f"checkpoint.{last['seq']:04d}",
            "actor": "unauth.attacker", "role": "contributor",
            "timestamp": "2026-12-30T15:38:01-06:00", "rationale": "unauth checkpoint via append",
            "evidence": [{"kind": "event", "ref": last["event_id"]}], "parents": [last["event_id"]],
            "input_set": None, "status": "Verified",
            "payload": {
                "sealed_through_event": last["event_id"], "sealed_through_seq": last["seq"],
                "sealed_through_hash": last["hash"], "state_hash": sh, "event_count": len(evs),
            },
        }]
        r1 = run_cli(self.store, "append", "-", stdin_text=json.dumps(cp_ev))
        assert_rejected_result(self, r1, "FR-22.authority_role_denied")

        cp_ev[0]["actor"] = "agent.worker"
        r2 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps(cp_ev))
        assert_rejected_result(self, r2, "FR-22.authority_role_denied")

        # Agent reviewer appending a rotated checkpoint (archive_segment) also fails closed
        cp_rot = copy.deepcopy(cp_ev)
        cp_rot[0]["actor"] = "agent.reviewer"
        cp_rot[0]["role"] = "reviewer"
        cp_rot[0]["payload"]["archive_segment"] = "events/archive/segment-0001-0014.jsonl"
        r3 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-reviewer", stdin_text=json.dumps(cp_rot))
        assert_rejected_result(self, r3, "FR-22.human_principal_required")
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r4_f2a_and_f2b_irreversible_governed_mode_and_tag_tier_protection(self):
        """Finding 2a & 2b (HIGH): governed mode is hash-chained & irreversible; tag-based safety tiers cannot be stripped."""
        fresh = Path(self.td.name) / "fresh_policy_store"
        r_init = run_cli(fresh, "init", str(fresh), "--name", "pol-test", "--title", "Pol Test")
        self.assertEqual(r_init.returncode, 0, r_init.stderr)

        # Token-bound policy.updated latches irreversible governance_enabled=True in state
        setup = [
            {
                "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
                "timestamp": "2026-12-30T15:10:00-06:00", "rationale": "enable policy", "evidence": [], "parents": [],
                "input_set": None, "status": "Verified",
                "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": {"policy_update": True}}},
            },
            {
                "type": "entity.created", "subject": "spec.tagged_safety", "actor": "human.admin", "role": "admin",
                "timestamp": "2026-12-30T15:10:01-06:00", "rationale": "create tag-protected", "evidence": [], "parents": [],
                "input_set": None, "status": "Preliminary",
                "payload": {"kind": "system", "title": "Safety System", "tags": ["safety_critical"], "data": {"setpoint": 100}},
            },
        ]
        r_s = run_cli(fresh, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps(setup))
        self.assertEqual(r_s.returncode, 0, r_s.stdout + r_s.stderr)

        # 2a: Unauthenticated attacker omitting --principals-file and --principal-token CANNOT forge policy approval
        r_unauth = run_cli(fresh, "append", "-", stdin_text=json.dumps([{
            "type": "approval.recorded", "subject": "policy.authority", "actor": "fake.admin2", "role": "admin",
            "timestamp": "2026-12-30T15:10:02-06:00", "rationale": "forged", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified", "payload": {"decision": "approved"},
        }]))
        assert_rejected_result(self, r_unauth, "FR-22.human_principal_required")

        # 2b: Agent cannot strip tags=["safety_critical"] on Preliminary entity
        r_strip = run_cli(fresh, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "entity.revised", "subject": "spec.tagged_safety", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:10:03-06:00", "rationale": "strip tag", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary", "payload": {"tags": [], "data": {"setpoint": 999}},
        }]))
        assert_rejected_result(self, r_strip, "FR-22.human_principal_required")
        self.assertIn("FR-22.human_principal_required", r_strip.stderr)

    def test_r4_f3_policy_updated_cr_sod_requires_target_and_authentic_approval(self):
        """Finding 3 (HIGH): policy.updated change_request_ref must target policy.authority with authentic distinct human admin approval."""
        r_pol = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:15:01-06:00", "rationale": "install strict policy", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"policy": {"mode": "enforce", "policy_admins": ["admin"], "separation_of_duties": {"policy_update": True}}},
        }]))
        self.assertEqual(r_pol.returncode, 0, r_pol.stderr)

        # Agent creates dummy CR targeting dummy.target
        r_cr = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "cr.dummy_sod", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:15:02-06:00", "rationale": "dummy CR", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "change_request", "title": "Dummy", "data": {"cr_status": "approved", "targets": ["dummy.target"]}},
        }]))
        self.assertEqual(r_cr.returncode, 0, r_cr.stderr)

        # Single human admin cannot bypass SoD via cr.dummy_sod
        r_byp = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:15:03-06:00", "rationale": "bypass SoD", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"change_request_ref": "cr.dummy_sod", "policy": {"mode": "off", "policy_admins": ["admin"], "separation_of_duties": False}},
        }]))
        assert_rejected_result(self, r_byp, "RULE.change_request_must_target_found_targets")

        # CR targeting policy.authority WITHOUT authentic distinct human admin approval also fails
        r_cr2 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "cr.pol_no_app", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:15:04-06:00", "rationale": "policy CR without approval", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "change_request", "title": "Policy CR", "data": {"cr_status": "approved", "targets": ["policy.authority"]}},
        }]))
        self.assertEqual(r_cr2.returncode, 0, r_cr2.stderr)
        r_byp2 = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "policy.updated", "subject": "policy.authority", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:15:05-06:00", "rationale": "bypass SoD no approval", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"change_request_ref": "cr.pol_no_app", "policy": {"mode": "off", "policy_admins": ["admin"], "separation_of_duties": False}},
        }]))
        assert_rejected_result(self, r_byp2, "RULE.change_request_requires_authentic_token_bound_human")

    def test_r4_f4_rejected_alternative_verified_create_and_approval_require_human(self):
        """Finding 4 (MEDIUM): agent cannot create Verified rejected_alternative or approve rejected_alternative."""
        r_mk = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "alt.test1", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:10:00-06:00", "rationale": "create verified ra", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"kind": "rejected_alternative", "title": "Test Alt", "data": {
                "option": "Option X", "decider": "agent", "phase": "FEED", "decision_ref": "dec.1",
                "reason": "Too expensive", "evidence_refs": ["doc.1"], "reopen_conditions": ["cost drops"],
            }},
        }]))
        assert_rejected_result(self, r_mk, "FR-22.human_principal_required")

        # Create Preliminary rejected_alternative, then agent tries approval.recorded -> must fail
        r_mk_p = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "alt.test1", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:10:01-06:00", "rationale": "seed ra", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "rejected_alternative", "title": "Test Alt", "data": {
                "option": "Option X", "decider": "human.admin", "phase": "FEED", "decision_ref": "dec.1",
                "reason": "Too expensive", "evidence_refs": ["doc.1"], "reopen_conditions": ["cost drops"],
            }},
        }]))
        self.assertEqual(r_mk_p.returncode, 0, r_mk_p.stderr)
        r_app = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "approval.recorded", "subject": "alt.test1", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:10:02-06:00", "rationale": "agent approve ra", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified", "payload": {"decision": "approved"},
        }]))
        assert_rejected_result(self, r_app, "FR-22.human_principal_required")

    def test_r4_f5_metadata_keys_respect_holds_dual_party_and_human_only(self):
        """Finding 5 (MEDIUM): maturity_level/completed_gates/aliases no longer bypass holds, dual-party, or human-only."""
        for subj, st_val in (("spec.hipps_trip", "Verified"), ("spec.export_pressure", "Preliminary"), ("system.methanol_injection", "Preliminary")):
            r = run_cli(self.store, "append", "-", stdin_text=json.dumps([{
                "type": "entity.revised", "subject": subj, "actor": "unauth.attacker", "role": "contributor",
                "timestamp": "2026-12-30T15:10:02-06:00", "rationale": "stamp fake gates", "evidence": [], "parents": [],
                "input_set": None, "status": st_val,
                "payload": {"data": {"maturity_level": "commissioned", "completed_gates": [{"gate": "HAZOP", "by": "human.admin"}], "aliases": ["spoofed"]}},
            }]))
            expected = {"spec.hipps_trip": "FR-22.human_principal_required", "spec.export_pressure": "FR-25.hold_blocks_write", "system.methanol_injection": "FR-08.dual_party_approval_required"}
            assert_rejected_result(self, r, expected[subj])
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r4_f6_no_can_control_holds_override_on_policy_authority(self):
        """Finding 6 (MEDIUM): human reviewer cannot approve policy.authority (strict AUTHORITY_TABLE roles)."""
        r = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-party-a", stdin_text=json.dumps([{
            "type": "approval.recorded", "subject": "policy.authority", "actor": "alice.party_a", "role": "reviewer",
            "timestamp": "2026-12-30T15:10:04-06:00", "rationale": "reviewer approve policy", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified", "payload": {"decision": "approved"},
        }]))
        assert_rejected_result(self, r, "FR-22.authority_role_denied")
        self.assertIn("FR-22.authority_role_denied", r.stderr)
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r4_f7_and_f8_wildcard_hold_ghost_interface_and_hold_tags_blocked(self):
        """Findings 7 & 8 (MEDIUM & LOW): wildcard hold/interface creation blocked, ghost parties blocked, hold top-level tags blocked."""
        # Finding 7a: agent cannot create wildcard hold_item
        r_hw = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "hold.dos_all", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:15:04-06:00", "rationale": "wildcard hold", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"kind": "hold_item", "title": "Wildcard Hold", "data": {"hold_kind": "HOLD", "hold_status": "open", "owner": "agent.worker", "blocks": ["*"]}},
        }]))
        assert_rejected_result(self, r_hw, "FR-22.authority_role_denied")

        # Finding 7b: even human admin cannot create interface_boundary with nonexistent ghost parties
        r_if_ghost = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "if.dos_all", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:15:05-06:00", "rationale": "ghost party interface", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "interface_boundary", "title": "Ghost IF", "data": {"parties": ["Ghost_A", "Ghost_B"], "controlled_targets": ["*"]}},
        }]))
        assert_rejected_result(self, r_if_ghost, "FR-08.unknown_interface_party")
        self.assertIn("FR-08.unknown_interface_party", r_if_ghost.stderr)

        # Finding 8: unauthenticated/agent cannot overwrite top-level tags on open hold_item
        r_htag = run_cli(self.store, "append", "-", stdin_text=json.dumps([{
            "type": "entity.revised", "subject": "hold.thermal_relief", "actor": "unauth.attacker", "role": "contributor",
            "timestamp": "2026-12-30T15:10:03-06:00", "rationale": "overwrite tags on open hold", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary", "payload": {"tags": ["tampered-tag"], "data": {}},
        }]))
        assert_rejected_result(self, r_htag, "FR-25.hold_scope_protected")
        # Positive control: a legitimate write succeeds in the same store.
        assert_legitimate_write(self, self.store, self.pfile)

    def test_r4_nearmisses_wildcard_if_on_create_and_candidate_author_overwrite(self):
        """Near-misses #2 & #4: Verified entity.created matching wildcard interface needs dual-party; candidate author cannot be spoofed."""
        # Create valid wildcard interface with real parties Party_A, Party_B as human admin
        r_if = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "if.wild_sys", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:20:00-06:00", "rationale": "wildcard sys interface", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "interface_boundary", "title": "Wild Sys IF", "data": {"parties": ["Party_A", "Party_B"], "controlled_targets": ["system.wild_*"]}},
        }]))
        self.assertEqual(r_if.returncode, 0, r_if.stderr)

        # Single human creating Verified system.wild_1 without dual-party sign-off is blocked
        r_w = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-human-admin", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "system.wild_1", "actor": "human.admin", "role": "admin",
            "timestamp": "2026-12-30T15:20:01-06:00", "rationale": "create verified matching wildcard if", "evidence": [], "parents": [],
            "input_set": None, "status": "Verified",
            "payload": {"kind": "system", "title": "Wild 1", "data": {"p": 1}},
        }]))
        assert_rejected_result(self, r_w, "FR-08.dual_party_approval_required")
        self.assertIn("FR-08.dual_party_approval_required", r_w.stderr)

        # Near-miss #4: candidate author spoofing is overwritten by authenticated event actor/role
        r_cand = run_cli(self.store, "append", "-", principals_file=self.pfile, token="tok-agent-active", stdin_text=json.dumps([{
            "type": "entity.created", "subject": "system.cand_auth", "actor": "agent.worker", "role": "contributor",
            "timestamp": "2026-12-30T15:20:02-06:00", "rationale": "spoof candidate author", "evidence": [], "parents": [],
            "input_set": None, "status": "Preliminary",
            "payload": {"kind": "system", "title": "Cand Auth", "data": {
                "p": {"posture": "candidate", "value": 42, "author": {"actor": "human.admin", "role": "admin"}},
            }},
        }]))
        self.assertEqual(r_cand.returncode, 0, r_cand.stderr)
        rd = json.loads(run_cli(self.store, "read", "system.cand_auth", "--json").stdout)
        ent_p = rd["result"]["data"]["p"]
        self.assertEqual(ent_p["author"]["actor"], "agent.worker")
        self.assertEqual(ent_p["author"]["role"], "contributor")


if __name__ == "__main__":
    unittest.main()
