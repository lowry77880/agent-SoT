"""Final Phase 3 hardening tests & structural governance-bypass tests (Items 1-6)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "fixtures" / "v3" / "toy") not in sys.path:
    sys.path.insert(0, str(ROOT / "fixtures" / "v3" / "toy"))

from build_toy_phase3_store import init_toy_phase3_store, run_sot, sha256_text  # noqa: E402
from sot_pkg import core  # noqa: E402
from sot_pkg.approvals_v3 import unsettled_approvals  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.core import SotError  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.v3_gate import HUMAN_ONLY_CONTROLLED_FIELDS  # noqa: E402


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _as_human(actor="alice.owner", role="admin", party="owner"):
    set_principal_context(principal_type="human", assurance="token_bound", party=party, actor=actor, role=role)


def _as_agent(actor="design-agent", role="contributor", party="contractor"):
    set_principal_context(principal_type="agent", assurance="token_bound", party=party, actor=actor, role=role)


def _cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, str(ROOT / "sot.py"), "--root", str(store_dir)]
    if principals_file:
        cmd.extend(["--principals-file", str(principals_file)])
    if token:
        cmd.extend(["--principal-token", str(token)])
    cmd.extend(args)
    return subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)


class TestV3Phase3Hardening(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(prefix="sot_p3_hard_")
        self.store_dir, self.pfile, self.tokens, self.proj_id = init_toy_phase3_store(
            Path(self.td.name) / "store", initial_stage="concept"
        )
        core.set_root(self.store_dir)
        clear_principal_context()

    def tearDown(self):
        clear_principal_context()
        core.set_root(str(ROOT / "fixtures" / "house"))
        self.td.cleanup()

    def _commit(self, ev):
        ev = dict(ev)
        ev.setdefault("status", "Preliminary")
        return commit_events_locked([ev])

    def _to_design(self):
        _as_human()
        self._commit({
            "type": "stage.transitioned", "subject": self.proj_id,
            "actor": "alice.owner", "role": "admin", "rationale": "Enter design",
            "evidence": [], "payload": {"to_stage": "design"},
        })

    def test_superseded_and_revoked_approvals_settled_and_supersedes_unblocks_freeze(self):
        """Item 1: superseded/revoked approvals are settled; replacement approval with supersedes settles amend_required & unblocks freeze."""
        self._to_design()
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.v1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add vessel",
            "evidence": [], "payload": {"kind": "equipment", "title": "V-1", "data": {"asset_id": "asset.v1", "tag": "V-1"}},
        })
        # Create permit A (marked superseded directly) and permit B (dispositioned amend_required)
        self._commit({
            "type": "entity.created", "subject": "approval.a",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit A",
            "evidence": [{"kind": "statement", "ref": "A"}],
            "payload": {"kind": "approval", "title": "Permit A", "data": {"bound_entities": ["equipment.v1"], "state": "superseded"}},
        })
        self._commit({
            "type": "entity.created", "subject": "approval.b",
            "actor": "design-agent", "role": "contributor", "rationale": "Permit B",
            "evidence": [{"kind": "statement", "ref": "B"}],
            "payload": {"kind": "approval", "title": "Permit B", "data": {"bound_entities": ["equipment.v1"], "state": "active"}},
        })
        _as_human()
        self._commit({
            "type": "approval.dispositioned", "subject": "approval.b",
            "actor": "alice.owner", "role": "admin", "rationale": "Needs amendment",
            "evidence": [], "payload": {"disposition": "amend", "rationale": "Amend B"},
        })
        st_mid = core.cached_state()
        # Permit A (superseded) is settled; Permit B (amend_required) is unsettled
        ua = unsettled_approvals(st_mid)
        self.assertEqual([x["approval_id"] for x in ua], ["approval.b"])

        # Register replacement Permit B1 with supersedes=approval.b via CLI approval create
        run_sot(
            self.store_dir, "approval", "create", "approval.b1",
            "--title", "Amended Permit B1", "--bound-entities", "equipment.v1",
            "--supersedes", "approval.b", "--role", "contributor", "--actor", "design-agent",
            "--rationale", "Amended permit issued",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st_after = core.cached_state()
        self.assertEqual(st_after["entities"]["approval.b"]["data"]["state"], "superseded")
        self.assertEqual(st_after["entities"]["approval.b"]["data"]["superseded_by"], "approval.b1")
        self.assertEqual(unsettled_approvals(st_after), [])

        # Handover freeze now succeeds & validate --strict has 0 warnings!
        run_sot(
            self.store_dir, "baseline", "create", "baseline.ho_ok",
            "--freeze-kind", "handover_freeze", "--required-parties", "owner",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Freeze after superseding permits",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        vdoc = json.loads(_cli(self.store_dir, "validate", "--strict", "--json").stdout)
        self.assertEqual(vdoc["errors"], [])
        self.assertEqual(vdoc["warnings"], [])

    def test_rerate_calc_suspect_visible_in_query_and_check_stale_and_selector_validation(self):
        """Item 2: rerate suspect surfaces in query --kind binding & check-stale; unresolved bind-calc --input selector is rejected."""
        self._to_design()
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.tk1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add tank",
            "evidence": [], "payload": {"kind": "equipment", "title": "TK-1", "data": {"asset_id": "asset.tk1", "tag": "TK-1", "capacity": 100}},
        })
        # Bad selector (does not resolve) must be rejected instead of hashing empty dict!
        bad = _cli(
            self.store_dir, "bind-calc", "--id", "calc.bad", "-s", "baseline-v1",
            "--tool", "tank-calc", "--tool-version", "1.0",
            "--input", "equipment.tk1.data.capacity",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bad selector",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, bad, "RULE.bind_calc_input_selector_resolved_items_valid")
        self.assertIn("resolved to 0 items", bad.stderr + bad.stdout)

        # Pin equipment.tk1 into input_set baseline-v2 before binding
        self._commit({
            "type": "input_set.defined", "subject": "baseline-v2",
            "actor": "design-agent", "role": "contributor", "rationale": "Pin baseline-v2 with tk1",
            "evidence": [], "payload": {"kind": "baseline", "title": "Baseline v2", "members": {"equipment.tk1": 1}, "overrides": {}},
        })
        # Valid selector id:equipment.tk1 succeeds
        run_sot(
            self.store_dir, "bind-calc", "--id", "calc.tk1", "-s", "baseline-v2",
            "--tool", "tank-calc", "--tool-version", "1.0",
            "--input", "id:equipment.tk1", "--result", '{"wall_mm": 12}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind tank calc",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self._commit({
            "type": "entity.created", "subject": "cr.tk1",
            "actor": "design-agent", "role": "contributor", "rationale": "CR for rerate",
            "evidence": [{"kind": "statement", "ref": "MOC-TK1"}],
            "payload": {"kind": "change_request", "title": "MOC-TK1", "data": {"cr_status": "proposed", "targets": ["equipment.tk1"]}},
        })
        run_sot(
            self.store_dir, "asset", "rerate", "equipment.tk1",
            "--updates", '{"capacity": 125}', "--change-request", "cr.tk1",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Rerate tank",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # query --kind binding --full surfaces suspect + suspect_reason + freshness
        qdoc = json.loads(run_sot(self.store_dir, "query", "--kind", "binding", "--full").stdout)
        rec = [x for x in qdoc["items"] if x["id"] == "calc.tk1"][0]
        self.assertTrue(rec["suspect"])
        self.assertIn("equipment.tk1", rec["suspect_reason"])
        self.assertEqual(rec["freshness"], "suspect")
        # check-stale --json also surfaces suspect + suspect_reason
        sdoc = json.loads(_cli(self.store_dir, "check-stale", "--json").stdout)
        srec = [x for x in sdoc["bindings"] if x["binding"] == "calc.tk1"][0]
        self.assertTrue(srec["suspect"])
        self.assertEqual(srec["freshness"], "suspect")

    def test_approval_create_and_option_set_create_strict_unknown_key_rejection(self):
        """Item 3: approval create & option-set create CLI work; unknown keys (entity_id / option_id) are rejected."""
        # Reject unknown key 'option_id' in option-set create
        bad_opt = _cli(
            self.store_dir, "option-set", "create", "option_set.bad",
            "--options", json.dumps([{"option_id": "a", "name": "Bad"}]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bad option key",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, bad_opt, "INV-07.invalid_option_item")
        self.assertIn("INV-07.invalid_option_item", bad_opt.stderr + bad_opt.stdout)

        # Valid option-set create succeeds
        run_sot(
            self.store_dir, "option-set", "create", "option_set.good",
            "--title", "Good Options", "--options", json.dumps([{"id": "opt_1", "name": "A"}, {"id": "opt_2", "name": "B"}]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Valid options",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        _as_human()
        self._commit({
            "type": "option_set.down_selected", "subject": "option_set.good",
            "actor": "alice.owner", "role": "admin", "rationale": "Pick opt_1",
            "evidence": [], "payload": {"selected_option": "opt_1", "rejected_reasons": {"opt_2": "Higher capex"}},
        })
        self._to_design()
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.e1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add equipment",
            "evidence": [], "payload": {"kind": "equipment", "title": "E-1", "data": {"asset_id": "asset.e1", "tag": "E-1", "temp": {"v": 80, "unit": "degC"}}},
        })
        # Reject unknown key 'entity_id' in inline approval_conditions[]
        bad_app = _cli(
            self.store_dir, "approval", "create", "approval.bad",
            "--bound-entities", "equipment.e1",
            "--conditions", json.dumps([{"entity_id": "equipment.e1", "field": "temp", "op": "<=", "value": 100, "unit": "degC"}]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bad condition key",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, bad_app, "INV-09.unknown_condition_key")
        self.assertIn("INV-09.unknown_condition_key", bad_app.stderr + bad_app.stdout)

        # Valid inline condition with 'target' succeeds
        run_sot(
            self.store_dir, "approval", "create", "approval.good",
            "--title", "Air Permit", "--bound-entities", "equipment.e1",
            "--conditions", json.dumps([{"target": "equipment.e1", "field": "temp", "op": "<=", "value": 100, "unit": "degC"}]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Valid permit",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertIn("approval.good", core.cached_state()["entities"])

    def test_as_operated_stage_divergence_reported_in_status_alerts_not_strict_warning(self):
        """Item 4: as_operated outside design tolerance is reported in status alerts, NOT as a validate --strict warning."""
        self._to_design()
        _as_agent()
        self._commit({
            "type": "entity.created", "subject": "equipment.c720",
            "actor": "design-agent", "role": "contributor", "rationale": "Add absorber",
            "evidence": [],
            "payload": {
                "kind": "equipment", "title": "Absorber C-720",
                "data": {
                    "asset_id": "asset.c720", "tag": "C-720",
                    "feed_flow": {
                        "governing": "design",
                        "stages": {
                            "design": {"value": {"v": 120, "unit": "m3/h", "tol": {"plus": 5, "minus": 5}}},
                            "as_operated": {"value": {"v": 113, "unit": "m3/h"}},
                        },
                    },
                },
            },
        })
        # status alerts surfaces operational_divergences
        alerts = json.loads(run_sot(self.store_dir, "status", "alerts").stdout)
        self.assertTrue(any(d.get("subject") == "equipment.c720" for d in alerts["operational_divergences"]))
        # validate --strict is CLEAN (0 errors, 0 warnings)
        vdoc = json.loads(_cli(self.store_dir, "validate", "--strict", "--json").stdout)
        self.assertEqual(vdoc["errors"], [])
        self.assertEqual(vdoc["warnings"], [])

    def test_structural_human_only_controlled_fields_cannot_be_bypassed_via_generic_edit(self):
        """Item 5 structural test: every field in HUMAN_ONLY_CONTROLLED_FIELDS is blocked on generic entity.revised & pid edit."""
        self._to_design()
        _as_agent()
        # Also verify instrument measuring_range {min, max, unit} is allowed in design stage
        self._commit({
            "type": "entity.created", "subject": "instrument.pt1",
            "actor": "design-agent", "role": "contributor", "rationale": "Add pressure transmitter",
            "evidence": [],
            "payload": {
                "kind": "instrument", "title": "PT-1",
                "data": {"asset_id": "asset.pt1", "tag": "PT-1", "measuring_range": {"min": 0, "max": 25, "unit": "bar"}},
            },
        })
        # Create one entity of each kind covered by HUMAN_ONLY_CONTROLLED_FIELDS
        self._commit({
            "type": "entity.created", "subject": "equipment.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "Eq",
            "evidence": [], "payload": {"kind": "equipment", "title": "B-1", "data": {"asset_id": "asset.b1", "tag": "B-1"}},
        })
        self._commit({
            "type": "entity.created", "subject": "option_set.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "Opt",
            "evidence": [{"kind": "statement", "ref": "s"}],
            "payload": {"kind": "option_set", "title": "Opt", "data": {"state": "open", "options": [{"id": "a"}, {"id": "b"}]}},
        })
        self._commit({
            "type": "finding.opened", "subject": "finding.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "F",
            "evidence": [], "payload": {"target_entity": "equipment.bypass1", "claim": "Check", "evidence_artifact": {"sha256": sha256_text("f")}},
        })
        self._commit({
            "type": "entity.created", "subject": "approval.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "A",
            "evidence": [{"kind": "statement", "ref": "a"}],
            "payload": {"kind": "approval", "title": "A", "data": {"bound_entities": ["equipment.bypass1"], "state": "active"}},
        })
        self._commit({
            "type": "change_order.opened", "subject": "change_order.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "CO",
            "evidence": [], "payload": {"title": "CO"},
        })
        self._commit({
            "type": "entity.created", "subject": "requirement.bypass1",
            "actor": "design-agent", "role": "contributor", "rationale": "R",
            "evidence": [{"kind": "statement", "ref": "r"}],
            "payload": {
                "kind": "requirement", "title": "R",
                "data": {"statement": "Pressure shall be <= 10 bar.", "req_level": "L2", "req_status": "draft", "verification_method": "analysis", "acceptance_criterion": "P<=10"},
            },
        })

        kind_to_subject = {
            "*": "equipment.bypass1",
            "option_set": "option_set.bypass1",
            "finding": "finding.bypass1",
            "approval": "approval.bypass1",
            "change_order": "change_order.bypass1",
            "requirement": "requirement.bypass1",
        }
        for rule in HUMAN_ONLY_CONTROLLED_FIELDS:
            subj = kind_to_subject[rule["kind"]]
            val = rule["values"][0] if rule["values"] else "forged_value"
            expected = "INV-09.use_finding_accepted" if (rule["kind"], rule["field"]) == ("finding", "state") else "INV-17.human_event_bypass"
            with assertRejected(self, expected, msg=f"Bypass allowed for {rule}") as ctx:
                self._commit({
                    "type": "entity.revised", "subject": subj,
                    "actor": "design-agent", "role": "contributor", "rationale": "Attempt bypass",
                    "evidence": [{"kind": "statement", "ref": "bypass"}],
                    "payload": {"data": {rule["field"]: val}},
                })
            self.assertTrue(any(c in str(ctx.exception) for c in ("INV-17.human_event_bypass", "INV-09.use_finding_accepted")), str(ctx.exception))

        # Also verify pid edit --data '{"lifecycle_stage":"as_built"}' is blocked!
        r_pid = _cli(
            self.store_dir, "pid", "edit", "equipment.bypass1", "--data", '{"lifecycle_stage":"as_built"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bypass stage",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, r_pid, "INV-17.human_event_bypass")
        self.assertIn("INV-17.human_event_bypass", r_pid.stderr + r_pid.stdout)

    def test_operability_init_v3_query_entity_kind_csv_certs_multiparty_co_inline_signoff_policy_help_and_as_of(self):
        """Item 6: init --v3, query --kind <entity_kind>, CSV --required-certs, multi-party CO approve, inline signoff-evidence, policy help, --as-of."""
        # 1. init --v3
        v3_dir = Path(self.td.name) / "fresh_v3"
        r_init = subprocess.run(
            [sys.executable, str(ROOT / "sot.py"), "init", str(v3_dir), "--v3", "--json"],
            cwd=str(ROOT), capture_output=True, text=True, check=False,
        )
        self.assertEqual(r_init.returncode, 0, r_init.stderr)
        mdoc = json.loads((v3_dir / "manifest.json").read_text(encoding="utf-8"))
        self.assertTrue(str(mdoc.get("schema_version") or "").startswith("3."))
        self.assertTrue(mdoc.get("v3_enabled"))

        # 2. policy update --help documents policy_sod and policy_admins
        p_help = _cli(self.store_dir, "policy", "update", "--help")
        self.assertEqual(p_help.returncode, 0)
        self.assertIn("policy_sod", p_help.stdout)
        self.assertIn("policy_admins", p_help.stdout)

        # 3. query --kind <entity_kind> (e.g. project, equipment)
        q_proj = json.loads(run_sot(self.store_dir, "query", "--kind", "project").stdout)
        self.assertEqual(q_proj["count"], 1)
        self.assertEqual(q_proj["items"][0]["kind"], "project")

        # 4. Global --as-of overrides event timestamp
        self._to_design()
        run_sot(
            self.store_dir, "--as-of", "2027-06-15T10:00:00Z",
            "pid", "add", "equipment.op1", "--kind", "equipment", "--tag", "OP-1", "--sheet", "PID-1",
            "--data", '{"asset_id":"asset.op1","serial_number":"SN-1"}',
            "--role", "contributor", "--actor", "design-agent",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        st = core.cached_state()
        self.assertEqual(st["entities"]["equipment.op1"]["provenance"]["timestamp"], "2027-06-15T10:00:00Z")

        # 5. asset replace --required-certs accepts CSV
        run_sot(
            self.store_dir, "asset", "replace", "equipment.op1",
            "--old-serial", "SN-1", "--new-serial", "SN-2",
            "--required-certs", "vendor_test_cert,hydrotest_cert",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Replace with CSV certs",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertEqual(
            core.cached_state()["entities"]["equipment.op1"]["data"]["missing_serial_certs"],
            ["vendor_test_cert", "hydrotest_cert"],
        )

        # 6. Multi-party change-order approve (contractor + owner)
        run_sot(
            self.store_dir, "change-order", "open", "change_order.mp1",
            "--title", "Two-party CO", "--required-parties", "contractor,owner",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Open two-party CO",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "change-order", "approve", "change_order.mp1", "--party", "contractor",
            "--role", "contributor", "--actor", "carol.contractor", "--rationale", "Contractor approves",
            principals_file=self.pfile, token=self.tokens["contractor"],
        )
        self.assertEqual(core.cached_state()["entities"]["change_order.mp1"]["data"]["status"], "pending_approvals")
        run_sot(
            self.store_dir, "change-order", "approve", "change_order.mp1", "--party", "owner",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Owner approves",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        self.assertEqual(core.cached_state()["entities"]["change_order.mp1"]["data"]["status"], "approved")

        # 7. asset decommission --signoff-evidence accepts inline JSON artifact and auto-creates evidence entity
        run_sot(
            self.store_dir, "asset", "decommission", "equipment.op1",
            "--disposition", "left_in_place_inerted",
            "--residual-inventory", "0 kg", "--isolation-points", '["ISO-1"]',
            "--signoff-evidence", json.dumps({"sha256": sha256_text("inline-signoff"), "uri": "file://signoff.pdf"}),
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Inline signoff decommission",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        st_dec = core.cached_state()
        ev_id = st_dec["entities"]["equipment.op1"]["data"]["decommissioning"]["regulatory_signoff_evidence"]
        self.assertIn(ev_id, st_dec["entities"])
        self.assertEqual(st_dec["entities"][ev_id]["kind"], "evidence")


if __name__ == "__main__":
    unittest.main()
