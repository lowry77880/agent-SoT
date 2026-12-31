"""Tests for agent-SoT v2.0.0-alpha.3: Foundation Consolidation (5 clean-room adoptions)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT_PY = os.path.join(ROOT, "sot.py")
sys.path.insert(0, ROOT)

from sot_pkg import core
from sot_pkg.acl import build_truncation_envelope, paginate_items, scoped_state
from sot_pkg.claims import (
    BASIS_ENUM,
    BASIS_MAPPING_TABLE,
    ClaimError,
    basis_to_legacy_kind,
    entity_claims,
    is_absent_sentinel,
    make_absent,
    make_candidate_entry,
    map_legacy_basis,
    normalize_field_claims,
    resolve_claim,
    resolve_value,
)
from sot_pkg.mcp_profiles import (
    DEFAULT_MCP_PROFILE,
    LEAN_TOOLS,
    measure_profile_schema_bytes,
    resolve_mcp_profile,
)
from sot_pkg.mcp_server import build_mcp_tools, handle_mcp_message
from sot_pkg.provenance import normalize_field_provenance


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def run_cli(store_dir, *args, env_extra=None):
    env = dict(os.environ)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run(
        [sys.executable, SOT_PY, "--root", store_dir, *args],
        capture_output=True,
        text=True,
        env=env,
    )
    return p.returncode, p.stdout, p.stderr


def make_temp_store(name="alpha3-test"):
    d = tempfile.mkdtemp(prefix="sot_a3_")
    rc, out, err = run_cli(d, "init", d, "--name", name, "--role", "admin", "--json")
    assert rc == 0, f"init failed: {out} {err}"
    return d


class TestItem1UnifiedClaimsAndBasis(unittest.TestCase):
    def test_normalizer_equivalence_bare_quantity_stage(self):
        bare = normalize_field_claims("eq.p1", "pressure", 235.0, field_provenance={"basis": "cited"})
        self.assertEqual(len(bare), 1)
        self.assertEqual(bare[0].value, 235.0)
        self.assertEqual(bare[0].value_type, "scalar")
        self.assertEqual(bare[0].basis, "cited")
        self.assertEqual(bare[0].posture, "governing")
        self.assertTrue(bare[0].is_governing)

        qty = normalize_field_claims(
            "eq.p1", "pressure", {"v": 235.0, "unit": "barg", "case": "design"},
            field_provenance={"basis": "measured"},
        )
        self.assertEqual(len(qty), 1)
        self.assertEqual(qty[0].value_type, "quantity")
        self.assertEqual(qty[0].coord, {"stage": None, "case": "design"})
        self.assertEqual(qty[0].basis, "measured")

        staged = normalize_field_claims("eq.p1", "pressure", {
            "governing": "purchased",
            "stages": {
                "design": {"v": 200.0, "unit": "barg", "provenance": {"basis": "decided"}},
                "purchased": {"v": 235.0, "unit": "barg", "provenance": {"basis": "cited"}},
            },
        })
        self.assertEqual(len(staged), 2)
        by_stage = {c.coord["stage"]: c for c in staged}
        self.assertTrue(by_stage["purchased"].is_governing)
        self.assertEqual(by_stage["purchased"].posture, "governing")
        self.assertEqual(by_stage["purchased"].basis, "cited")
        self.assertFalse(by_stage["design"].is_governing)
        self.assertEqual(by_stage["design"].posture, "historical")
        self.assertEqual(by_stage["design"].basis, "decided")

    def test_all_canonical_basis_enum_values_accepted(self):
        for b in BASIS_ENUM:
            mapped, deps = map_legacy_basis({"basis": b})
            self.assertEqual(mapped, b)
            self.assertEqual(deps, [])
            norm, errs, warns = normalize_field_provenance({"p": {"basis": b}})
            self.assertEqual(errs, [], f"errors for basis={b}: {errs}")
            self.assertEqual(norm["p"]["basis"], b)
            self.assertEqual(norm["p"]["kind"], basis_to_legacy_kind(b))
            self.assertEqual(warns, [])

    def test_invalid_basis_rejected(self):
        with assertRejected(self, "RULE.invalid_provenance_basis_must_one", exc_type=ClaimError):
            map_legacy_basis({"basis": "made_up_basis"})
        _, errs, _ = normalize_field_provenance({"p": {"basis": "bogus"}})
        self.assertTrue(any("basis" in e for e in errs))

    def test_legacy_kind_and_origin_map_deterministically_with_deprecations(self):
        cases = [
            ({"kind": "sourced", "origin": "specified"}, "cited"),
            ({"kind": "sourced", "origin": "measured"}, "measured"),
            ({"kind": "sourced", "origin": "designed"}, "decided"),
            ({"kind": "derived", "origin": "calculated"}, "derived"),
            ({"kind": "derived", "origin": "inferred"}, "derived"),
            ({"kind": "assumed"}, "assumed"),
            ({"kind": "conflicted", "competing": [{"value": 1, "source": "A"}]}, "cited"),
            ({"kind": "conflicted", "decision_ref": "dec.1"}, "decided"),
            ({"kind": "sourced", "decision_ref": "dec.1"}, "decided"),
            ({"kind": "sourced", "sources": [{"document": "K24"}]}, "cited"),
        ]
        for prov, expected in cases:
            b, deps = map_legacy_basis(prov)
            self.assertEqual(b, expected, f"failed for {prov}")
            self.assertTrue(len(deps) >= 1, f"expected deprecation hint for {prov}")
        self.assertGreaterEqual(len(BASIS_MAPPING_TABLE), 8)

    def test_legacy_calc_handoff_basis_dict_still_supported(self):
        entry = {"kind": "derived", "origin": "calculated", "basis": {"binding": "calc.h1", "output": "duty_kw"}}
        norm, errs, warns = normalize_field_provenance({"duty": entry})
        self.assertEqual(errs, [])
        self.assertEqual(norm["duty"]["basis"]["binding"], "calc.h1")
        b, _ = map_legacy_basis(entry)
        self.assertEqual(b, "derived")

    def test_cli_claims_command(self):
        d = make_temp_store()
        try:
            rc, out, err = run_cli(
                d, "propose", "--type", "entity.created", "--subject", "eq.v101",
                "--kind", "system", "--role", "admin", "--rationale", "seed",
                "--data", json.dumps({"pressure": {"v": 150.0, "unit": "barg"}}),
                "--field-provenance", json.dumps({"pressure": {"basis": "cited", "sources": [{"document": "K24"}]}}),
            )
            self.assertEqual(rc, 0, out + err)
            rc, out, err = run_cli(d, "claims", "eq.v101")
            self.assertEqual(rc, 0, out + err)
            res = json.loads(out)
            self.assertEqual(res["subject"], "eq.v101")
            self.assertEqual(res["claims"][0]["basis"], "cited")
            self.assertEqual(res["claims"][0]["value_type"], "quantity")
        finally:
            shutil.rmtree(d, ignore_errors=True)


class TestItem2InLogGovernancePolicy(unittest.TestCase):
    def setUp(self):
        self.d = make_temp_store("policy-test")
        # Write legacy manifest authority_policy
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m["authority_policy"] = {
            "mode": "enforce",
            "rules": [{"role": "admin", "actions": ["*"], "kinds": ["*"], "effect": "allow"}, {"role": "contributor", "actions": ["propose"], "kinds": ["*"], "effect": "allow"}],
            "separation_of_duties": {"change_approval": True, "policy_update": True},
        }
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_legacy_manifest_policy_works_and_migrates_to_log(self):
        rc, out, err = run_cli(self.d, "policy", "show")
        self.assertEqual(rc, 0, out + err)
        res = json.loads(out)
        self.assertEqual(res["source"], "manifest")
        self.assertEqual(res["policy"]["mode"], "enforce")

        rc, out, err = run_cli(self.d, "migrate-policy", "--role", "admin", "--actor", "alice")
        self.assertEqual(rc, 0, out + err)
        mres = json.loads(out)
        self.assertTrue(mres["appended"])
        self.assertEqual(mres["event"]["type"], "policy.updated")

        # Now remove authority_policy from manifest.json — in-log policy MUST still govern!
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m.pop("authority_policy", None)
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)

        rc, out, err = run_cli(self.d, "policy", "show", "--history")
        self.assertEqual(rc, 0, out + err)
        res2 = json.loads(out)
        self.assertEqual(res2["source"], "log")
        self.assertEqual(res2["policy"]["mode"], "enforce")
        self.assertEqual(len(res2["history"]), 1)

    def test_policy_update_authority_and_sod_and_as_of_history(self):
        rc, out, err = run_cli(self.d, "migrate-policy", "--role", "admin", "--actor", "alice")
        self.assertEqual(rc, 0, out + err)
        ev1 = json.loads(out)["event"]
        t1 = ev1["event_id"]

        new_pol = {"mode": "warn", "separation_of_duties": {"policy_update": True}, "rules": []}

        # 1. Non-admin role denied
        rc, out, err = run_cli(
            self.d, "policy", "update", "--policy", json.dumps(new_pol),
            "--role", "contributor", "--actor", "bob", "--rationale", "try non-admin",
        )
        assert_rejected_result(self, err, "RULE.role_not_authorized_update_governance_policy_allowed", returncode=rc)

        # 2. Unapproved update by admin denied (SoD required)
        rc, out, err = run_cli(
            self.d, "policy", "update", "--policy", json.dumps(new_pol),
            "--role", "admin", "--actor", "alice", "--rationale", "unapproved",
        )
        assert_rejected_result(self, err, "RULE.updating_active_governance_policy_requires_approval_ref_from", returncode=rc)

        # 3. Self-approval denied
        rc, out, err = run_cli(
            self.d, "approve", "policy.authority", "--role", "admin", "--actor", "alice",
            "--rationale", "self approve",
        )
        self.assertEqual(rc, 0, out + err)
        self_ap_id = json.loads(out)["event"]["event_id"]
        rc, out, err = run_cli(
            self.d, "policy", "update", "--policy", json.dumps(new_pol),
            "--role", "admin", "--actor", "alice", "--approval-ref", self_ap_id,
            "--rationale", "try self approve",
        )
        assert_rejected_result(self, err, "RULE.separation_duties_violation_actor_cannot_self_approve", returncode=rc)

        # 4. Approval by DIFFERENT admin actor succeeds
        rc, out, err = run_cli(
            self.d, "approve", "policy.authority", "--role", "admin", "--actor", "bob",
            "--rationale", "independent policy review",
        )
        self.assertEqual(rc, 0, out + err)
        bob_ap_id = json.loads(out)["event"]["event_id"]
        rc, out, err = run_cli(
            self.d, "policy", "update", "--policy", json.dumps(new_pol),
            "--role", "admin", "--actor", "alice", "--approval-ref", bob_ap_id,
            "--rationale", "relax mode to warn for migration",
        )
        self.assertEqual(rc, 0, out + err)

        # 5. Time-travel --as-of returns historical policy (mode=enforce at ev1, mode=warn at head)
        rc, out_past, err = run_cli(self.d, "policy", "show", "--as-of", t1)
        self.assertEqual(rc, 0, out_past + err)
        self.assertEqual(json.loads(out_past)["policy"]["mode"], "enforce")

        rc, out_now, err = run_cli(self.d, "policy", "show", "--history")
        self.assertEqual(rc, 0, out_now + err)
        now_j = json.loads(out_now)
        self.assertEqual(now_j["policy"]["mode"], "warn")
        self.assertEqual(len(now_j["history"]), 2)


class TestItem3SinglePointAclAndTruncation(unittest.TestCase):
    def setUp(self):
        self.d = make_temp_store("acl-test")
        # Create one public entity with a secret field and one completely restricted entity
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.pump1",
            "--kind", "system", "--role", "admin", "--rationale", "create pump",
            "--data", json.dumps({"flow_m3h": 42.0, "vendor_secret_cost": 999999}),
            "--field-provenance", json.dumps({
                "flow_m3h": {"basis": "cited", "sources": [{"document": "PFD-1"}]},
                "vendor_secret_cost": {"basis": "cited", "sources": [{"document": "QUOTE-CONF"}]},
            }),
        )
        self.assertEqual(rc, 0, out + err)
        self.evt_before = json.loads(out)["event"]["event_id"]

        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "secret.licensor_core",
            "--kind", "assembly", "--role", "admin", "--rationale", "create secret",
            "--data", json.dumps({"proprietary_k": 1.23456}),
        )
        self.assertEqual(rc, 0, out + err)

        rc, out, err = run_cli(
            self.d, "propose", "--type", "issue.raised", "--subject", "issue.secret_1",
            "--role", "admin", "--rationale", "raise secret issue",
            "--payload", json.dumps({"summary": "Secret core check", "severity": "warning", "affects": ["secret.licensor_core"]}),
        )
        self.assertEqual(rc, 0, out + err)

        # Install in-log read_scopes denying secret.* and vendor_secret_* to observer
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m["authority_policy"] = {
            "mode": "enforce",
            "read_scopes": {
                "observer": {
                    "deny_subjects": ["secret.*"],
                    "deny_fields": ["vendor_secret_*"],
                }
            },
        }
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)
        rc, out, err = run_cli(self.d, "migrate-policy", "--role", "admin", "--actor", "alice")
        self.assertEqual(rc, 0, out + err)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_no_read_path_leaks_restricted_entity_or_field(self):
        # 1. read denied entity -> error
        rc, out, err = run_cli(self.d, "read", "secret.licensor_core", "--role", "observer", "--purpose", "audit")
        assert_rejected_result(self, err, "RULE.role_not_authorized_read", returncode=rc)
        self.assertNotIn("proprietary_k", out + err)

        # 2. read public entity -> vendor_secret_cost & its provenance stripped
        rc, out, err = run_cli(self.d, "read", "eq.pump1", "--role", "observer", "--purpose", "audit")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("vendor_secret_cost", out)
        self.assertNotIn("999999", out)
        self.assertNotIn("QUOTE-CONF", out)
        self.assertIn("flow_m3h", out)

        # 3. query
        rc, out, err = run_cli(self.d, "query", "--kind", "entity", "--role", "observer")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("secret.licensor_core", out)
        self.assertNotIn("vendor_secret_cost", out)

        # 4. discover --json
        rc, out, err = run_cli(self.d, "discover", "--role", "observer", "--json")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("secret.licensor_core", out)

        # 5. delta
        rc, out, err = run_cli(self.d, "delta", "--since", "evt-0001", "--role", "observer")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("secret.licensor_core", out)
        self.assertNotIn("vendor_secret_cost", out)

        # 6. context-pack
        rc, out, err = run_cli(self.d, "context-pack", "eq.pump1", "--role", "observer", "--budget", "2000")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("vendor_secret_cost", out)
        self.assertNotIn("secret.licensor_core", out)

        # 7. view
        rc, out, err = run_cli(self.d, "view", "agent_brief", "--role", "observer", "--no-write")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("secret.licensor_core", out)
        self.assertNotIn("vendor_secret_cost", out)

        # 8. issues
        rc, out, err = run_cli(self.d, "issues", "--role", "observer")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("issue.secret_1", out)

        # 9. claims
        rc, out, err = run_cli(self.d, "claims", "eq.pump1", "--role", "observer")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("vendor_secret_cost", out)

        # 10. as-of historical slice
        rc, out, err = run_cli(
            self.d, "read", "eq.pump1", "--role", "observer", "--purpose", "audit",
            "--as-of", "2099-01-01T00:00:00Z",
        )
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("vendor_secret_cost", out)

        # 11. MCP resources & lean tool
        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            resp = handle_mcp_message({
                "jsonrpc": "2.0", "id": 1, "method": "resources/read",
                "params": {"uri": "sot://entities/secret.licensor_core?role=observer"},
            })
            self.assertIn("error", resp)
            resp2 = handle_mcp_message({
                "jsonrpc": "2.0", "id": 2, "method": "resources/read",
                "params": {"uri": "sot://entities/eq.pump1?role=observer"},
            })
            txt2 = resp2["result"]["contents"][0]["text"]
            self.assertNotIn("vendor_secret_cost", txt2)
        finally:
            core.set_root(prev_root)

    def test_standard_truncation_envelope_query_delta_and_context_pack(self):
        # Query pagination with standard envelope
        rc, out, err = run_cli(self.d, "query", "--kind", "entity", "--limit", "1")
        self.assertEqual(rc, 0, out + err)
        q1 = json.loads(out)
        tr = q1["truncation"]
        for k in ("truncated", "returned_count", "total_count", "next_cursor", "omitted_summary"):
            self.assertIn(k, tr)
        self.assertTrue(tr["truncated"])
        self.assertEqual(tr["returned_count"], 1)
        self.assertGreaterEqual(tr["total_count"], 2)
        self.assertEqual(tr["next_cursor"], "offset:1")

        # Follow cursor
        rc, out2, err2 = run_cli(self.d, "query", "--kind", "entity", "--limit", "1", "--cursor", tr["next_cursor"])
        self.assertEqual(rc, 0, out2 + err2)
        q2 = json.loads(out2)
        self.assertEqual(q2["truncation"]["returned_count"], 1)

        # Delta pagination
        rc, outd, errd = run_cli(self.d, "delta", "--since", "evt-0001", "--limit", "1")
        self.assertEqual(rc, 0, outd + errd)
        dj = json.loads(outd)
        self.assertIn("truncation", dj)
        self.assertEqual(dj["truncation"]["returned_count"], 1)

        # Context-pack on v2 store emits standard truncation envelope keys & keeps provenance
        rc, outcp, errcp = run_cli(self.d, "context-pack", "eq.pump1", "--budget", "2000")
        self.assertEqual(rc, 0, outcp + errcp)
        cp = json.loads(outcp)
        for k in ("truncated", "returned_count", "total_count", "next_cursor", "omitted_summary"):
            self.assertIn(k, cp["truncation"])
        self.assertIn("provenance_tags", cp["subject_record"])

    def test_v1_fixtures_zero_byte_delta(self):
        for fx, subj, exp_d, exp_cp in (
            ("fixtures/brenham-house", "assembly.roof.cz2a", 3059, 7202),
            ("fixtures/microgrid", "project.microgrid", 1203, 2138),
        ):
            p = os.path.join(ROOT, fx)
            rc1, out1, _ = run_cli(p, "discover")
            rc2, out2, _ = run_cli(p, "context-pack", subj, "--budget", "2000")
            self.assertEqual(rc1, 0)
            self.assertEqual(rc2, 0)
            self.assertEqual(len(out1.encode("utf-8")), exp_d, f"{fx} discover byte delta!")
            self.assertEqual(len(out2.encode("utf-8")), exp_cp, f"{fx} context-pack byte delta!")


class TestItem4CandidatesAbsentAndNonDeadlockingRules(unittest.TestCase):
    def setUp(self):
        self.d = make_temp_store("cand-test")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_candidate_never_governs_or_feeds_calcs_and_requires_sod_to_confirm(self):
        # Create entity with governing pressure=235 and a candidate-only length
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.fil32003",
            "--kind", "system", "--role", "contributor", "--actor", "ocr_agent",
            "--rationale", "seed filter with governing pressure and OCR candidate length",
            "--data", json.dumps({
                "design_pressure_barg": 235.0,
                "length_m": {"posture": "candidate", "value": {"v": 3.48, "unit": "m"}, "confidence": 0.82},
            }),
        )
        self.assertEqual(rc, 0, out + err)

        # Write a candidate pressure=200 from K31 scan -> must NOT overwrite governing 235!
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "eq.fil32003",
            "--role", "contributor", "--actor", "ocr_agent",
            "--rationale", "OCR extracted 200 barg from K31",
            "--data", json.dumps({
                "design_pressure_barg": {"posture": "candidate", "value": 200.0, "provenance": {"basis": "cited", "sources": [{"document": "K31"}]}},
            }),
        )
        self.assertEqual(rc, 0, out + err)

        # Check via claims.resolve_value & core._get_path & predicates.get_dotted
        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            st = core.cached_state()
            ent = st["entities"]["eq.fil32003"]
            # Governing pressure is STILL 235.0!
            ok_p, val_p, _ = resolve_value(ent, "design_pressure_barg", include_candidates=False)
            self.assertTrue(ok_p)
            self.assertEqual(val_p, 235.0)
            self.assertEqual(core._get_path(ent["data"], "design_pressure_barg"), 235.0)
            # Candidate-only length_m does NOT feed calcs or predicates!
            ok_l, val_l, _ = resolve_value(ent, "length_m", include_candidates=False)
            self.assertFalse(ok_l)
            self.assertIsNone(val_l)
            self.assertIsNone(core._get_path(ent["data"], "length_m"))
        finally:
            core.set_root(prev_root)

        # Self-confirmation by ocr_agent is DENIED
        rc, out, err = run_cli(
            self.d, "confirm-candidate", "eq.fil32003", "length_m",
            "--role", "reviewer", "--actor", "ocr_agent", "--rationale", "self confirm attempt",
        )
        assert_rejected_result(self, err, "RULE.separation_duties_violation_actor_cannot_confirm_their", returncode=rc)

        # Confirmation by a DIFFERENT actor (eng_reviewer) succeeds and promotes to governing
        rc, out, err = run_cli(
            self.d, "confirm-candidate", "eq.fil32003", "length_m",
            "--role", "reviewer", "--actor", "eng_reviewer", "--rationale", "verified against datasheet",
        )
        self.assertEqual(rc, 0, out + err)

        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            st = core.cached_state()
            ent = st["entities"]["eq.fil32003"]
            ok_l, val_l, cl_l = resolve_value(ent, "length_m", include_candidates=False)
            self.assertTrue(ok_l)
            self.assertEqual(val_l["v"], 3.48)
            self.assertEqual(cl_l.posture, "governing")
        finally:
            core.set_root(prev_root)

        # Reject candidate on design_pressure_barg leaves governing 235.0 untouched
        rc, out, err = run_cli(
            self.d, "reject-candidate", "eq.fil32003", "design_pressure_barg",
            "--role", "reviewer", "--actor", "eng_reviewer", "--rationale", "superseded by WR-17 235 barg",
        )
        self.assertEqual(rc, 0, out + err)

    def test_explicit_absent_sentinel_unambiguous_unset(self):
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.hx1",
            "--kind", "system", "--role", "admin", "--rationale", "seed hx",
            "--data", json.dumps({"insulation_mm": 50.0, "jacket_pressure": None}),
        )
        self.assertEqual(rc, 0, out + err)

        # Explicitly unset insulation_mm with $absent + reason
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "eq.hx1",
            "--role", "admin", "--rationale", "no insulation on bare finned tube",
            "--data", json.dumps({"insulation_mm": make_absent("bare finned tube — no insulation")}),
        )
        self.assertEqual(rc, 0, out + err)

        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            st = core.cached_state()
            ent = st["entities"]["eq.hx1"]
            self.assertTrue(is_absent_sentinel(ent["data"]["insulation_mm"]))
            ok, val, cl = resolve_value(ent, "insulation_mm")
            self.assertFalse(ok)
            self.assertIsNone(val)
            self.assertEqual(cl.posture, "absent")
            self.assertEqual(cl.absent_reason, "bare finned tube — no insulation")
            self.assertIsNone(core._get_path(ent["data"], "insulation_mm"))
        finally:
            core.set_root(prev_root)

    def test_non_deadlocking_multi_entity_floor_rule_f01(self):
        # Reproduce White Rose F-01: 3 legacy entities + 1 unrelated entity + multi-entity floor requirement
        for eid, val in (
            ("pipe.barm_land", 182),
            ("pipe.land_plat", 182),
            ("eq.fil32003", 200),
            ("eq.opp_lox_storage", 15),
        ):
            rc, out, err = run_cli(
                self.d, "propose", "--type", "entity.created", "--subject", eid,
                "--kind", "system", "--role", "admin", "--rationale", f"seed {eid}", "--evidence", "document:WR-17",
                "--data", json.dumps({"design_pressure_barg": val}),
            )
            self.assertEqual(rc, 0, out + err)

        # Define multi-entity floor requirement (layer: policy) targeting the 3 offshore entities
        rc, out, err = run_cli(
            self.d, "propose", "--type", "requirement.defined", "--subject", "req.offshore_pressure",
            "--kind", "requirement", "--role", "admin", "--rationale", "WR-17 offshore 235 barg", "--evidence", "document:WR-17",
            "--data", json.dumps({
                "layer": "policy",
                "applies_to": ["pipe.barm_land", "pipe.land_plat", "eq.fil32003"],
                "constraints": [{"field": "design_pressure_barg", "op": "==", "value": 235}],
            }),
        )
        self.assertEqual(rc, 0, out + err)

        # 1. Updating UNRELATED entity MUST NOT deadlock!
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "eq.opp_lox_storage",
            "--role", "contributor", "--rationale", "update unrelated LOX storage", "--evidence", "document:WR-54",
            "--data", json.dumps({"design_pressure_barg": 18}),
        )
        self.assertEqual(rc, 0, f"Unrelated write deadlocked: {out} {err}")

        # 2. Fixing 1st of 3 violating entities MUST succeed while other 2 remain non-compliant
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "pipe.barm_land",
            "--role", "contributor", "--rationale", "repair barm_land to 235", "--evidence", "document:WR-17",
            "--data", json.dumps({"design_pressure_barg": 235}),
        )
        self.assertEqual(rc, 0, f"Partial repair deadlocked: {out} {err}")

        # 3. Validate --strict still flags the remaining 2 non-compliant entities
        rc, out, err = run_cli(self.d, "validate", "--strict", "--json")
        self.assertEqual(rc, 1)  # diagnostic findings

        # 4. Fix remaining 2 entities one by one -> validate --strict passes
        for eid in ("pipe.land_plat", "eq.fil32003"):
            rc, out, err = run_cli(
                self.d, "propose", "--type", "entity.revised", "--subject", eid,
                "--role", "contributor", "--rationale", f"repair {eid} to 235", "--evidence", "document:WR-17",
                "--data", json.dumps({"design_pressure_barg": 235}),
            )
            self.assertEqual(rc, 0, out + err)

        rc, out, err = run_cli(self.d, "validate", "--strict", "--json")
        self.assertEqual(rc, 0, out + err)


class TestItem5LeanMcpProfile(unittest.TestCase):
    def setUp(self):
        self.d = make_temp_store("mcp-profile-test")
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.k101",
            "--kind", "system", "--role", "admin", "--rationale", "seed compressor",
            "--data", json.dumps({"power_kw": {"v": 450.0, "unit": "kW"}}),
            "--field-provenance", json.dumps({"power_kw": {"basis": "derived"}}),
        )
        self.assertEqual(rc, 0, out + err)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_profile_resolution_and_schema_bytes(self):
        self.assertEqual(DEFAULT_MCP_PROFILE, "full")
        self.assertEqual(resolve_mcp_profile(None), "full")
        self.assertEqual(resolve_mcp_profile("lean"), "lean")
        prev = os.environ.get("SOT_MCP_PROFILE")
        try:
            os.environ["SOT_MCP_PROFILE"] = "lean"
            self.assertEqual(resolve_mcp_profile(None), "lean")
            self.assertEqual(resolve_mcp_profile("full"), "full")
        finally:
            if prev is None:
                os.environ.pop("SOT_MCP_PROFILE", None)
            else:
                os.environ["SOT_MCP_PROFILE"] = prev

        m = measure_profile_schema_bytes(build_mcp_tools())
        self.assertGreaterEqual(m["full"]["tool_count"], 28)
        self.assertEqual(m["lean"]["tool_count"], len(LEAN_TOOLS))
        self.assertTrue(9 <= m["lean"]["tool_count"] <= 12)
        self.assertLess(m["lean"]["schema_bytes"], m["full"]["schema_bytes"] // 4)

    def test_lean_profile_jsonrpc_end_to_end(self):
        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            # tools/list default (full) vs lean
            r_full = handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            r_lean = handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, profile="lean")
            self.assertGreaterEqual(len(r_full["result"]["tools"]), 28)
            self.assertEqual(len(r_lean["result"]["tools"]), 10)

            # sot_brief
            r_b = handle_mcp_message({
                "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "sot_brief", "arguments": {"role": "admin"}},
            }, profile="lean")
            self.assertFalse(r_b["result"]["isError"])

            # sot_subject
            r_s = handle_mcp_message({
                "jsonrpc": "2.0", "id": 4, "method": "tools/call",
                "params": {"name": "sot_subject", "arguments": {"subject": "eq.k101"}},
            }, profile="lean")
            self.assertFalse(r_s["result"]["isError"])
            subj_data = json.loads(r_s["result"]["content"][0]["text"])
            self.assertEqual(subj_data["claims"][0]["basis"], "derived")

            # sot_preflight
            r_p = handle_mcp_message({
                "jsonrpc": "2.0", "id": 5, "method": "tools/call",
                "params": {"name": "sot_preflight", "arguments": {"subject": "eq.k101", "role": "admin"}},
            }, profile="lean")
            self.assertFalse(r_p["result"]["isError"])

            # sot_commit op=propose (candidate) + op=confirm_candidate
            r_c1 = handle_mcp_message({
                "jsonrpc": "2.0", "id": 6, "method": "tools/call",
                "params": {
                    "name": "sot_commit",
                    "arguments": {
                        "op": "propose", "type": "entity.revised", "subject": "eq.k101",
                        "role": "contributor", "actor": "agent_a", "rationale": "candidate speed",
                        "payload": {"data": {"rpm": {"posture": "candidate", "value": 3600}}},
                    },
                },
            }, profile="lean")
            self.assertFalse(r_c1["result"]["isError"], r_c1)

            r_c2 = handle_mcp_message({
                "jsonrpc": "2.0", "id": 7, "method": "tools/call",
                "params": {
                    "name": "sot_commit",
                    "arguments": {
                        "op": "confirm_candidate", "subject": "eq.k101", "field": "rpm",
                        "role": "reviewer", "actor": "agent_b", "rationale": "verified nameplate",
                    },
                },
            }, profile="lean")
            self.assertFalse(r_c2["result"]["isError"], r_c2)

            # sot_validate
            r_v = handle_mcp_message({
                "jsonrpc": "2.0", "id": 8, "method": "tools/call",
                "params": {"name": "sot_validate", "arguments": {"strict": False}},
            }, profile="lean")
            self.assertFalse(r_v["result"]["isError"], r_v)
        finally:
            core.set_root(prev_root)




class TestAlpha3AdditionalCoverage(unittest.TestCase):
    def setUp(self):
        self.d = make_temp_store("alpha3-extra")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_stage_level_absent_preserves_sibling_stages(self):
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.v2",
            "--kind", "system", "--role", "admin", "--rationale", "seed",
            "--data", json.dumps({
                "wall_mm": {
                    "governing": "design",
                    "stages": {
                        "design": {"v": 12.0, "unit": "mm"},
                        "as_built": {"$absent": True, "reason": "not yet fabricated"},
                    },
                }
            }),
        )
        self.assertEqual(rc, 0, out + err)
        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            ent = core.cached_state()["entities"]["eq.v2"]
            ok_d, val_d, _ = resolve_value(ent, "wall_mm@design")
            self.assertTrue(ok_d)
            self.assertEqual(val_d["v"], 12.0)
            ok_ab, val_ab, cl_ab = resolve_value(ent, "wall_mm@as_built")
            self.assertFalse(ok_ab)
            self.assertIsNone(val_ab)
            self.assertEqual(cl_ab.posture, "absent")
            self.assertEqual(cl_ab.absent_reason, "not yet fabricated")
        finally:
            core.set_root(prev_root)

    def test_stage_write_candidate_and_confirm_stage(self):
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.v3",
            "--kind", "system", "--role", "admin", "--rationale", "seed",
            "--data", json.dumps({"temp_c": {"governing": "design", "stages": {"design": {"v": 40.0, "unit": "degC"}}}}),
        )
        self.assertEqual(rc, 0, out + err)
        rc, out, err = run_cli(
            self.d, "stage-write", "eq.v3", "temp_c", "--stage", "as_built",
            "--value", json.dumps({"v": 42.5, "unit": "degC"}),
            "--posture", "candidate", "--role", "contributor", "--actor", "field_ocr",
            "--rationale", "candidate field reading",
        )
        self.assertEqual(rc, 0, out + err)
        # Self-confirm denied
        rc, _, err = run_cli(
            self.d, "confirm-candidate", "eq.v3", "temp_c", "--stage", "as_built",
            "--role", "reviewer", "--actor", "field_ocr", "--rationale", "self",
        )
        assert_rejected_result(self, err, "RULE.separation_duties_violation_actor_cannot_confirm_their", returncode=rc)
        # Second actor confirms
        rc, out, err = run_cli(
            self.d, "confirm-candidate", "eq.v3", "temp_c", "--stage", "as_built",
            "--role", "reviewer", "--actor", "qa_lead", "--rationale", "verified",
        )
        self.assertEqual(rc, 0, out + err)

    def test_canonical_basis_compatible_with_protect_sourced_fields(self):
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m["protect_sourced_fields"] = "require_decision_ref"
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.p9",
            "--kind", "system", "--role", "admin", "--rationale", "seed",
            "--data", json.dumps({"maop": 235}),
            "--field-provenance", json.dumps({"maop": {"basis": "cited", "sources": [{"document": "K24"}]}}),
        )
        self.assertEqual(rc, 0, out + err)
        # Overwriting without decision_ref is blocked because basis='cited' maps to legacy kind='sourced'
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "eq.p9",
            "--role", "admin", "--rationale", "overwrite without decision",
            "--data", json.dumps({"maop": 200}),
            "--field-provenance", json.dumps({"maop": {"basis": "assumed"}}),
        )
        assert_rejected_result(self, err, "RULE.cannot_sourced_field_without_non_empty_decision_ref", returncode=rc)

    def test_policy_updated_passes_strict_validation_and_hash_chain(self):
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m["authority_policy"] = {"mode": "warn", "rules": []}
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)
        rc, out, err = run_cli(self.d, "migrate-policy", "--role", "admin", "--actor", "alice")
        self.assertEqual(rc, 0, out + err)
        rc, out, err = run_cli(self.d, "validate", "--json")
        self.assertEqual(rc, 0, out + err)
        vj = json.loads(out)
        self.assertTrue(vj["ok"])
        self.assertTrue(vj["hash_chain_intact"])

    def test_migrate_policy_errors_when_no_manifest_policy_unless_allow_empty(self):
        rc, _, err = run_cli(self.d, "migrate-policy", "--role", "admin")
        assert_rejected_result(self, err, "RULE.no_authority_policy_authority_policy_file_configured_manifest_json_pass", returncode=rc)
        rc, out, err = run_cli(self.d, "migrate-policy", "--role", "admin", "--allow-empty")
        self.assertEqual(rc, 0, out + err)
        self.assertEqual(json.loads(out)["event"]["type"], "policy.updated")

    def test_build_truncation_envelope_and_paginate_items(self):
        env = build_truncation_envelope(3, 10, next_cursor="offset:3", omitted_summary="7 omitted")
        self.assertEqual(
            set(env.keys()),
            {"truncated", "returned_count", "total_count", "next_cursor", "omitted_summary"},
        )
        self.assertTrue(env["truncated"])
        page, penv = paginate_items(["a", "b", "c", "d", "e"], limit=2, cursor="offset:2")
        self.assertEqual(page, ["c", "d"])
        self.assertEqual(penv["next_cursor"], "offset:4")
        self.assertEqual(penv["returned_count"], 2)
        self.assertEqual(penv["total_count"], 5)
        with assertRejected(self, "RULE.invalid_pagination_cursor_expected_offset_int"):
            paginate_items(["a"], limit=1, cursor="not-a-number")

    def test_compare_honors_role_acl(self):
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "secret.x1",
            "--kind", "system", "--role", "admin", "--rationale", "seed",
            "--data", json.dumps({"k": 1}),
        )
        self.assertEqual(rc, 0, out + err)
        rc, out, err = run_cli(
            self.d, "propose", "--type", "input_set.defined", "--subject", "alt-v1",
            "--role", "admin", "--rationale", "alt set",
            "--payload", json.dumps({"extends": "baseline-v1", "overrides": {"secret.x1": {"k": 2}}}),
        )
        self.assertEqual(rc, 0, out + err)
        mp = os.path.join(self.d, "manifest.json")
        with open(mp) as f:
            m = json.load(f)
        m["authority_policy"] = {"mode": "enforce", "read_scopes": {"observer": {"deny_subjects": ["secret.*"]}}}
        with open(mp, "w") as f:
            json.dump(m, f, indent=2)
        rc, out, err = run_cli(self.d, "compare", "baseline-v1", "alt-v1", "--role", "observer", "--format", "json")
        self.assertEqual(rc, 0, out + err)
        self.assertNotIn("secret.x1", out)

    def test_cross_entity_ref_rule_with_cr_does_not_deadlock(self):
        for eid, p in (("pipe.a", 180), ("pipe.b", 180)):
            rc, out, err = run_cli(
                self.d, "propose", "--type", "entity.created", "--subject", eid,
                "--kind", "system", "--role", "admin", "--rationale", "seed",
                "--data", json.dumps({"p_barg": p}),
            )
            self.assertEqual(rc, 0, out + err)
        rc, out, err = run_cli(
            self.d, "propose", "--type", "requirement.defined", "--subject", "req.match_ab",
            "--kind", "requirement", "--role", "admin", "--rationale", "pipes must match",
            "--data", json.dumps({
                "layer": "policy",
                "applies_to": ["pipe.a"],
                "constraints": [{"field": "p_barg", "op": "eq_ref", "value": "pipe.b.p_barg"}],
            }),
        )
        self.assertEqual(rc, 0, out + err)
        # Create an approved CR and migrate pipe.a first -> does not deadlock!
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "cr.mig1",
            "--kind", "change_request", "--role", "admin", "--rationale", "migration CR",
            "--data", json.dumps({"cr_status": "approved", "targets": ["pipe.a", "pipe.b"]}),
        )
        self.assertEqual(rc, 0, out + err)
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "pipe.a",
            "--role", "admin", "--rationale", "step 1 of 2-entity migration",
            "--change-request", "cr.mig1",
            "--data", json.dumps({"p_barg": 235}),
        )
        self.assertEqual(rc, 0, out + err)
        # Complete step 2
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.revised", "--subject", "pipe.b",
            "--role", "admin", "--rationale", "step 2 of 2-entity migration",
            "--change-request", "cr.mig1",
            "--data", json.dumps({"p_barg": 235}),
        )
        self.assertEqual(rc, 0, out + err)

    def test_lean_mcp_query_diff_impact_and_lease(self):
        rc, out, err = run_cli(
            self.d, "propose", "--type", "entity.created", "--subject", "eq.m1",
            "--kind", "system", "--role", "admin", "--rationale", "seed",
            "--data", json.dumps({"rpm": 1800}),
        )
        self.assertEqual(rc, 0, out + err)
        prev_root = core.ROOT
        try:
            core.set_root(self.d)
            r_q = handle_mcp_message({
                "jsonrpc": "2.0", "id": 10, "method": "tools/call",
                "params": {"name": "sot_query", "arguments": {"mode": "query", "kind": "entity", "limit": 1}},
            }, profile="lean")
            self.assertFalse(r_q["result"]["isError"], r_q)
            qj = json.loads(r_q["result"]["content"][0]["text"])
            self.assertIn("truncation", qj)

            r_d = handle_mcp_message({
                "jsonrpc": "2.0", "id": 11, "method": "tools/call",
                "params": {"name": "sot_diff", "arguments": {"mode": "delta", "since": "evt-0001"}},
            }, profile="lean")
            self.assertFalse(r_d["result"]["isError"], r_d)

            r_i = handle_mcp_message({
                "jsonrpc": "2.0", "id": 12, "method": "tools/call",
                "params": {"name": "sot_impact", "arguments": {"mode": "lineage", "subject": "eq.m1"}},
            }, profile="lean")
            self.assertFalse(r_i["result"]["isError"], r_i)

            r_l = handle_mcp_message({
                "jsonrpc": "2.0", "id": 13, "method": "tools/call",
                "params": {"name": "sot_lease", "arguments": {"action": "list"}},
            }, profile="lean")
            self.assertFalse(r_l["result"]["isError"], r_l)
        finally:
            core.set_root(prev_root)

    def test_mcp_profile_invalid_value_rejected(self):
        with assertRejected(self, "RULE.invalid_mcp_profile_must_one"):
            resolve_mcp_profile("nonexistent")

    def test_claims_resolve_case_selector(self):
        ent = {
            "id": "eq.hx",
            "data": {"temp": {"v": 85.0, "unit": "degC", "case": "max_operating"}},
            "field_provenance": {"temp": {"basis": "measured"}},
        }
        cl = resolve_claim(ent, "temp", case="max_operating")
        self.assertIsNotNone(cl)
        self.assertEqual(cl.basis, "measured")
        self.assertEqual(cl.coord["case"], "max_operating")
        self.assertIsNone(resolve_claim(ent, "temp", case="startup"))

    def test_entity_claims_include_vs_exclude_candidates(self):
        ent = {
            "id": "eq.c1",
            "data": {
                "a": 10,
                "b": make_candidate_entry(20, provenance={"basis": "cited"}),
            },
        }
        with_c = entity_claims(ent, include_candidates=True)
        without_c = entity_claims(ent, include_candidates=False)
        self.assertEqual(len(with_c), 2)
        self.assertEqual(len(without_c), 1)
        self.assertEqual(without_c[0].attribute, "a")


if __name__ == "__main__":
    unittest.main()
