"""Comprehensive tests for agent-SoT v2.0.0-alpha.4 (S5 artifacts, S9 set bindings & ordering, M11 tx_id)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOT_PY = os.path.join(REPO, "sot.py")
sys.path.insert(0, REPO)

import sot_pkg
from sot_pkg import (
    QuantityError,
    SotError,
    cached_state,
    compute_suspect_items,
    entity_claims,
    evaluate_set_aggregate,
    hash_file,
    load_events,
    replay,
    resolve_set_members,
    set_root,
    validate,
)
from sot_pkg.mcp_profiles import dispatch_lean_tool
from sot_pkg.mcp_server import _invoke_tool


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _run_sot(root, argv):
    cmd = [sys.executable, SOT_PY, "--root", root] + list(argv)
    return subprocess.run(cmd, capture_output=True, text=True, cwd=REPO)


def _run_sot_json(root, argv):
    p = _run_sot(root, argv)
    data = None
    if p.stdout.strip():
        try:
            data = json.loads(p.stdout)
        except json.JSONDecodeError:
            data = None
    return p, data


def _init_store(tmp_dir, name="alpha4-test"):
    root = os.path.join(tmp_dir, name)
    p = _run_sot(tmp_dir, ["init", root, "--name", name])
    assert p.returncode == 0, f"init failed: {p.stderr}"
    mp = os.path.join(root, "manifest.json")
    with open(mp, encoding="utf-8") as f:
        mdoc = json.load(f)
    kinds = list(mdoc.get("entity_kinds") or [])
    for k in ("document", "component", "motor", "transformer", "instrument", "equipment", "valve", "bus"):
        if k not in kinds:
            kinds.append(k)
    mdoc["entity_kinds"] = kinds
    mdoc["floor_layers"] = ["code"]
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(mdoc, f, indent=2)
    return root


class TestV20Alpha4(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="sot_a4_")
        self.root = _init_store(self.tmp)
        set_root(self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _create_entity(self, eid, kind, data, role="admin", title=None, refs=None, tx_id=None):
        payload = {"kind": kind, "title": title or eid, "data": data}
        if refs:
            payload["refs"] = refs
        argv = [
            "propose", "--type", "entity.created", "--subject", eid,
            "--role", role, "--rationale", f"Create {eid}",
            "--evidence", "note:test-fixture",
            "--payload", json.dumps(payload),
        ]
        if tx_id:
            argv.extend(["--tx-id", tx_id])
        p, out = _run_sot_json(self.root, argv)
        self.assertEqual(p.returncode, 0, f"create {eid} failed: {p.stderr} {p.stdout}")
        return out

    # ================================================================ S5: Artifacts

    def test_01_artifact_ref_field_claim_normalization(self):
        ref = sot_pkg.make_artifact_ref("a" * 64, "artifacts/" + "a" * 64 + ".pdf", "application/pdf", 1024, role="pid_scan")
        ent = {"id": "doc.k31_p23", "data": {"scan": ref}, "field_provenance": {"scan": {"basis": "cited"}}}
        claims = entity_claims(ent, include_candidates=True)
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0].value_type, "artifact_ref")
        self.assertEqual(claims[0].basis, "cited")
        self.assertEqual(claims[0].posture, "governing")

    def test_02_artifact_add_stages_as_candidate_by_default(self):
        self._create_entity("doc.k31_p23", "document", {"title_no": "GD110-0001"})
        pdf = os.path.join(self.tmp, "K31_p23.pdf")
        with open(pdf, "wb") as f:
            f.write(b"%PDF-1.4 White Rose K31 page 23 scan content\n")

        p, out = _run_sot_json(self.root, [
            "artifact", "add", pdf,
            "--subject", "doc.k31_p23", "--field", "scan_pdf",
            "--role", "admin", "--actor", "ocr.agent",
            "--artifact-role", "pid_scan",
            "--rationale", "Ingest K31 p23 scan",
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(out["posture"], "candidate")
        self.assertTrue(out["artifact"]["$artifact"]["uri"].startswith("artifacts/"))
        self.assertTrue(os.path.isfile(os.path.join(self.root, out["artifact"]["$artifact"]["uri"])))

        # Candidate does not govern yet
        set_root(self.root)
        st = replay(load_events())
        gov_claims = entity_claims(st["entities"]["doc.k31_p23"], include_candidates=False)
        self.assertFalse(any(c.attribute == "scan_pdf" for c in gov_claims))
        all_claims = entity_claims(st["entities"]["doc.k31_p23"], include_candidates=True)
        scan_c = [c for c in all_claims if c.attribute == "scan_pdf"]
        self.assertEqual(len(scan_c), 1)
        self.assertEqual(scan_c[0].value_type, "artifact_ref")
        self.assertEqual(scan_c[0].posture, "candidate")

        # Promote by independent reviewer
        p2, _ = _run_sot_json(self.root, [
            "confirm-candidate", "doc.k31_p23", "scan_pdf",
            "--role", "admin", "--actor", "lead.reviewer",
            "--rationale", "Verified scan matches K31 rev C",
        ])
        self.assertEqual(p2.returncode, 0, p2.stderr)
        st2 = replay(load_events())
        gov2 = [c for c in entity_claims(st2["entities"]["doc.k31_p23"], include_candidates=False) if c.attribute == "scan_pdf"]
        self.assertEqual(len(gov2), 1)
        self.assertEqual(gov2[0].value_type, "artifact_ref")

    def test_03_artifact_add_confirm_and_verify_passes(self):
        self._create_entity("doc.mtc_01", "document", {})
        blob = os.path.join(self.tmp, "mtc_01.pdf")
        with open(blob, "wb") as f:
            f.write(b"%PDF-1.4 Material Test Certificate EN 10204 3.2\n")

        p, out = _run_sot_json(self.root, [
            "artifact", "add", blob, "--subject", "doc.mtc_01", "--field", "cert",
            "--role", "admin", "--rationale", "Attach verified MTC", "--confirm",
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(out["posture"], "governing")

        pv, vout = _run_sot_json(self.root, ["validate", "--strict", "--verify-artifacts", "--json"])
        self.assertEqual(pv.returncode, 0, pv.stdout)
        self.assertTrue(vout["ok"])

    def test_04_artifact_tamper_detection_tc09(self):
        self._create_entity("doc.k31_p23", "document", {})
        blob = os.path.join(self.tmp, "K31_p23_GD110-0001.pdf")
        with open(blob, "wb") as f:
            f.write(b"%PDF-1.4 Original K31 P&ID bytes 1234567890\n")

        p, out = _run_sot_json(self.root, [
            "artifact", "add", blob, "--subject", "doc.k31_p23", "--field", "file",
            "--role", "admin", "--rationale", "Attach K31 PDF", "--confirm",
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        expected_sha = out["artifact"]["$artifact"]["sha256"]
        stored_path = os.path.join(self.root, out["artifact"]["$artifact"]["uri"])

        # Confirm clean before tampering
        pv1, v1 = _run_sot_json(self.root, ["validate", "--strict", "--verify-artifacts", "--json"])
        self.assertEqual(pv1.returncode, 0, pv1.stdout)
        self.assertTrue(v1["ok"])

        # Tamper 1 byte in stored blob
        with open(stored_path, "r+b") as f:
            f.seek(10)
            f.write(b"X")

        pv2, v2 = _run_sot_json(self.root, ["validate", "--strict", "--verify-artifacts", "--json"])
        self.assertEqual(pv2.returncode, 1)  # diagnostic findings
        self.assertFalse(v2["ok"])
        joined = "\n".join(v2["errors"])
        self.assertIn("artifact_hash_mismatch", joined)
        self.assertIn("doc.k31_p23", joined)
        self.assertIn(expected_sha, joined)

    def test_05_artifact_swap_detection(self):
        self._create_entity("doc.a", "document", {})
        self._create_entity("doc.b", "document", {})
        fa = os.path.join(self.tmp, "a.bin")
        fb = os.path.join(self.tmp, "b.bin")
        with open(fa, "wb") as f:
            f.write(b"ARTIFACT_A_CONTENT")
        with open(fb, "wb") as f:
            f.write(b"ARTIFACT_B_CONTENT_DIFFERENT")

        _, oa = _run_sot_json(self.root, [
            "artifact", "add", fa, "--subject", "doc.a", "--field", "blob",
            "--role", "admin", "--rationale", "Attach A", "--confirm",
        ])
        _, ob = _run_sot_json(self.root, [
            "artifact", "add", fb, "--subject", "doc.b", "--field", "blob",
            "--role", "admin", "--rationale", "Attach B", "--confirm",
        ])
        path_a = os.path.join(self.root, oa["artifact"]["$artifact"]["uri"])
        path_b = os.path.join(self.root, ob["artifact"]["$artifact"]["uri"])
        shutil.copyfile(path_b, path_a)

        pv, vout = _run_sot_json(self.root, ["validate", "--verify-artifacts", "--json"])
        self.assertEqual(pv.returncode, 1)  # diagnostic findings
        joined = "\n".join(vout["errors"])
        self.assertIn("artifact_hash_mismatch", joined)
        self.assertIn("artifact_swapped", joined)
        self.assertIn("doc.b.blob", joined)

    def test_06_artifact_missing_blob_offline_vs_verify_tc10(self):
        self._create_entity("doc.mesh", "document", {})
        mesh = os.path.join(self.tmp, "mesh_fine.bin")
        with open(mesh, "wb") as f:
            f.write(b"CFD_MESH_BINARY_PAYLOAD_V1")

        _, out = _run_sot_json(self.root, [
            "artifact", "add", mesh, "--subject", "doc.mesh", "--field", "mesh_file",
            "--role", "admin", "--rationale", "Attach CFD mesh", "--confirm",
        ])
        os.remove(os.path.join(self.root, out["artifact"]["$artifact"]["uri"]))

        # Metadata-only offline replay passes --strict with artifact_unverified notice
        p_off, v_off = _run_sot_json(self.root, ["validate", "--strict", "--json"])
        self.assertEqual(p_off.returncode, 0, p_off.stdout)
        self.assertTrue(v_off["ok"])
        self.assertTrue(any("artifact_unverified" in w for w in v_off["warnings"]))

        # --verify-artifacts fails loudly with artifact_missing
        p_ver, v_ver = _run_sot_json(self.root, ["validate", "--strict", "--verify-artifacts", "--json"])
        self.assertEqual(p_ver.returncode, 1)  # diagnostic findings
        self.assertFalse(v_ver["ok"])
        self.assertTrue(any("artifact_missing" in e for e in v_ver["errors"]))

    def test_07_artifact_changed_flags_dependents_suspect(self):
        self._create_entity("doc.k31_p23", "document", {})
        f1 = os.path.join(self.tmp, "rev1.pdf")
        f2 = os.path.join(self.tmp, "rev2.pdf")
        with open(f1, "wb") as f:
            f.write(b"K31 REV 1")
        with open(f2, "wb") as f:
            f.write(b"K31 REV 2 UPDATED")

        _run_sot_json(self.root, [
            "artifact", "add", f1, "--subject", "doc.k31_p23", "--field", "scan",
            "--role", "admin", "--rationale", "Rev 1 scan", "--confirm",
        ])
        self._create_entity("line.p_101", "component", {"size_mm": 300}, refs=["doc.k31_p23"])

        # Revise doc.k31_p23 with new artifact content
        p2, _ = _run_sot_json(self.root, [
            "artifact", "add", f2, "--subject", "doc.k31_p23", "--field", "scan",
            "--role", "admin", "--rationale", "Rev 2 scan", "--confirm",
        ])
        self.assertEqual(p2.returncode, 0, p2.stderr)

        set_root(self.root)
        st = replay(load_events())
        suspects = compute_suspect_items(st)
        art_s = [s for s in suspects if s.get("kind") == "artifact_changed" and s.get("subject") == "line.p_101"]
        self.assertEqual(len(art_s), 1)
        self.assertEqual(art_s[0]["source"], "doc.k31_p23")

    def test_08_artifact_identical_content_no_invalidation(self):
        self._create_entity("doc.spec", "document", {})
        f1 = os.path.join(self.tmp, "spec_copy1.pdf")
        f2 = os.path.join(self.tmp, "spec_copy2.pdf")
        with open(f1, "wb") as f:
            f.write(b"IDENTICAL_BYTES_FOR_SPEC")
        with open(f2, "wb") as f:
            f.write(b"IDENTICAL_BYTES_FOR_SPEC")

        _, o1 = _run_sot_json(self.root, [
            "artifact", "add", f1, "--subject", "doc.spec", "--field", "pdf",
            "--role", "admin", "--rationale", "Initial spec", "--confirm",
        ])
        self._create_entity("eq.v101", "component", {"maop": 25}, refs=["doc.spec"])

        set_root(self.root)
        ev_count_before = len(load_events())
        ver_before = replay(load_events())["entities"]["doc.spec"]["version"]

        # Re-add identical content from different path
        p2, o2 = _run_sot_json(self.root, [
            "artifact", "add", f2, "--subject", "doc.spec", "--field", "pdf",
            "--role", "admin", "--rationale", "Re-ingest identical spec", "--confirm",
        ])
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertFalse(o2["appended"])
        self.assertTrue(o2["unchanged"])

        st_after = replay(load_events())
        self.assertEqual(len(st_after["events"]), ev_count_before)
        self.assertEqual(st_after["entities"]["doc.spec"]["version"], ver_before)
        art_s = [s for s in compute_suspect_items(st_after) if s.get("kind") == "artifact_changed"]
        self.assertEqual(art_s, [])

    def test_09_artifact_external_uri_and_shape_validation(self):
        self._create_entity("doc.ext", "document", {})
        f1 = os.path.join(self.tmp, "ext.step")
        with open(f1, "wb") as f:
            f.write(b"ISO-10303-21;STEP_CAD_EXPORT;")
        p, out = _run_sot_json(self.root, [
            "artifact", "add", f1, "--subject", "doc.ext", "--field", "cad",
            "--uri", "https://vault.example.com/models/v101.step",
            "--role", "admin", "--rationale", "Register external STEP", "--confirm",
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(out["artifact"]["$artifact"]["uri"], "https://vault.example.com/models/v101.step")

        pv, vout = _run_sot_json(self.root, ["validate", "--verify-artifacts", "--json"])
        self.assertEqual(pv.returncode, 0)
        self.assertTrue(any("artifact_unverified" in w for w in vout["warnings"]))

        # Bad sha256 shape rejected on propose
        p_bad, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "doc.ext",
            "--role", "admin", "--rationale", "Bad hash",
            "--data", json.dumps({"bad_art": {"$artifact": {"sha256": "not-hex", "uri": "a", "mime": "x/y", "bytes": 1}}}),
        ])
        assert_rejected_result(self, p_bad, "RULE.artifact_sha256_must_character_lowercase_hex_sha")

    def test_10_artifact_mcp_lean_and_full_profiles(self):
        self._create_entity("doc.mcp", "document", {})
        f1 = os.path.join(self.tmp, "mcp_art.bin")
        with open(f1, "wb") as f:
            f.write(b"MCP_ARTIFACT_CONTENT")

        def run_cli(argv):
            p, data = _run_sot_json(self.root, argv)
            if p.returncode != 0:
                raise SotError(p.stderr or p.stdout)
            return data

        # Lean profile: sot_commit op=artifact_add + sot_validate verify_artifacts=True
        res = dispatch_lean_tool("sot_commit", {
            "op": "artifact_add",
            "file": f1,
            "subject": "doc.mcp",
            "field": "blob",
            "role": "admin",
            "rationale": "Lean MCP artifact add",
            "confirm": True,
        }, run_cli)
        self.assertTrue(res["ok"])
        self.assertEqual(res["posture"], "governing")

        vres = dispatch_lean_tool("sot_validate", {"verify_artifacts": True}, run_cli)
        self.assertTrue(vres["ok"])

        # Full profile: artifact_add + validate(verify_artifacts=True)
        set_root(self.root)
        f2 = os.path.join(self.tmp, "mcp_full.bin")
        with open(f2, "wb") as f:
            f.write(b"FULL_MCP_ARTIFACT_CONTENT")
        add_txt, add_err = _invoke_tool("artifact_add", {
            "file": f2, "subject": "doc.mcp", "field": "blob2",
            "role": "admin", "rationale": "Full MCP add", "confirm": True,
        })
        self.assertFalse(add_err, add_txt)
        add_raw = add_txt["content"][0]["text"] if isinstance(add_txt, dict) and "content" in add_txt else add_txt
        add_obj = json.loads(add_raw) if isinstance(add_raw, str) else add_raw
        self.assertTrue(add_obj["ok"])
        val_txt, val_err = _invoke_tool("validate", {"verify_artifacts": True, "json": True})
        self.assertFalse(val_err, val_txt)
        val_raw = val_txt["content"][0]["text"] if isinstance(val_txt, dict) and "content" in val_txt else val_txt
        val_obj = json.loads(val_raw) if isinstance(val_raw, str) else val_raw
        self.assertTrue(val_obj["ok"])

    # ================================================================ S9: Set Bindings & Ordering

    def _setup_load_list_store(self):
        self._create_entity("tx.101", "transformer", {"rating": {"v": 1000, "unit": "kVA"}, "max_util_pct": 80})
        for i, kva in enumerate((180, 180, 180, 180), start=1):
            self._create_entity(
                f"motor.p_10{i}", "motor",
                {"bus_id": "bus.mcc_01", "status": "active", "load_kva": {"v": kva, "unit": "kVA"}},
            )
        p_is, _ = _run_sot_json(self.root, [
            "propose", "--type", "input_set.defined", "--subject", "is.base",
            "--role", "admin", "--rationale", "Base electrical load list",
            "--payload", json.dumps({"description": "Base MCC-01 load list", "members": {}}),
        ])
        self.assertEqual(p_is.returncode, 0, p_is.stderr)

        sel = json.dumps({
            "selector": "set:motor",
            "where": {"bus_id": "bus.mcc_01", "status": "active"},
            "field": "load_kva",
            "op": "sum",
            "unit": "kVA",
        })
        p_bc, _ = _run_sot_json(self.root, [
            "bind-calc", "--id", "calc.load_sum", "-s", "is.base",
            "--tool", "load_list_sum", "--tool-version", "1.0",
            "--role", "admin", "--rationale", "Sum MCC-01 motor loads",
            "--input", sel,
            "--result", json.dumps({"total_kva": 720, "utilization_pct": 72.0}),
        ])
        self.assertEqual(p_bc.returncode, 0, p_bc.stderr)

        # Requirement referencing calc.load_sum.utilization_pct <= 80
        p_req, _ = _run_sot_json(self.root, [
            "propose", "--type", "requirement.defined", "--subject", "req.tx_margin",
            "--role", "admin", "--rationale", "Transformer utilization <= 80%",
            "--payload", json.dumps({
                "kind": "requirement",
                "title": "Transformer margin",
                "data": {
                    "layer": "code",
                    "target": "tx.101",
                    "constraints": [{
                        "field": "max_util_pct",
                        "op": "gte_ref",
                        "ref_binding": "calc.load_sum",
                        "ref_output": "utilization_pct",
                    }],
                },
            }),
        ])
        self.assertEqual(p_req.returncode, 0, p_req.stderr)

    def test_11_set_aggregate_field_claim_normalization(self):
        self._create_entity("motor.m1", "motor", {"bus_id": "b1", "load": {"v": 10, "unit": "kW"}})
        set_root(self.root)
        st = replay(load_events())
        agg = evaluate_set_aggregate(st["entities"], {"kind": "motor", "where": {"bus_id": "b1"}, "field": "load"}, op="sum")
        ent = {"id": "bus.b1", "data": {"total_load": agg}, "field_provenance": {"total_load": {"basis": "derived"}}}
        claims = entity_claims(ent)
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0].value_type, "set_aggregate")
        self.assertEqual(claims[0].basis, "derived")

    def test_12_load_list_adding_motor_marks_calc_stale_tc17(self):
        self._setup_load_list_store()

        # Initially fresh and passing
        _, cs1 = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs1["flagged"], 0)
        self.assertFalse(cs1["bindings"][0]["stale_set_membership"])

        # Add brand-new motor.p_105 without touching calc.load_sum
        self._create_entity(
            "motor.p_105", "motor",
            {"bus_id": "bus.mcc_01", "status": "active", "load_kva": {"v": 150, "unit": "kVA"}},
        )

        # Immediately marked stale_set_membership!
        _, cs2 = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs2["flagged"], 1)
        b0 = cs2["bindings"][0]
        self.assertEqual(b0["freshness"], "stale")
        self.assertTrue(b0["stale_set_membership"])
        self.assertEqual(b0["stale_reason"], "stale_set_membership")

        # Validate flags stale_set_membership AND req.tx_margin refuses false pass (unverified)
        _, vout = _run_sot_json(self.root, ["validate", "--json"])
        warns = "\n".join(vout["warnings"])
        all_msgs = "\n".join(vout["warnings"] + vout["errors"])
        self.assertIn("stale_set_membership", warns)
        self.assertIn("unverified (calc stale)", all_msgs)

    def test_13_set_member_removal_marks_calc_stale(self):
        self._setup_load_list_store()
        # Decommission motor.p_104 so it no longer matches where.status == "active"
        p, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "motor.p_104",
            "--role", "admin", "--rationale", "Decommission motor 104",
            "--data", json.dumps({"status": "decommissioned"}),
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        _, cs = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs["bindings"][0]["freshness"], "stale")
        self.assertTrue(cs["bindings"][0]["stale_set_membership"])

    def test_14_set_member_revision_marks_calc_stale(self):
        self._setup_load_list_store()
        p, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "motor.p_102",
            "--role", "admin", "--rationale", "Upsize motor 102",
            "--data", json.dumps({"load_kva": {"v": 220, "unit": "kVA"}}),
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        _, cs = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs["bindings"][0]["freshness"], "stale")
        self.assertTrue(cs["bindings"][0]["stale_set_membership"])

    def test_15_set_candidates_excluded_until_promoted(self):
        self._setup_load_list_store()
        # Add motor.p_106 with candidate-only load_kva
        self._create_entity("motor.p_106", "motor", {"bus_id": "bus.mcc_01", "status": "active"})
        p_sw, _ = _run_sot_json(self.root, [
            "stage-write", "motor.p_106", "load_kva",
            "--stage", "design", "--posture", "candidate",
            "--value", json.dumps({"v": 150, "unit": "kVA"}),
            "--role", "admin", "--actor", "ocr.agent",
            "--rationale", "OCR-extracted candidate motor load",
        ])
        self.assertEqual(p_sw.returncode, 0, p_sw.stderr)

        # Calc must STILL be fresh because candidate is excluded from set!
        _, cs1 = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs1["flagged"], 0)
        self.assertEqual(cs1["bindings"][0]["freshness"], "fresh")

        # Confirm candidate by independent reviewer -> enters set -> calc becomes stale!
        p_cf, _ = _run_sot_json(self.root, [
            "confirm-candidate", "motor.p_106", "load_kva",
            "--stage", "design", "--role", "admin", "--actor", "lead.eng",
            "--rationale", "Confirmed motor 106 nameplate",
        ])
        self.assertEqual(p_cf.returncode, 0, p_cf.stderr)

        _, cs2 = _run_sot_json(self.root, ["check-stale", "--json"])
        self.assertEqual(cs2["flagged"], 1)
        self.assertTrue(cs2["bindings"][0]["stale_set_membership"])

    def test_16_set_aggregate_mixed_units_kw_and_hp(self):
        self._create_entity("motor.m1", "motor", {"bus": "mcc1", "power": {"v": 10, "unit": "kW"}})
        self._create_entity("motor.m2", "motor", {"bus": "mcc1", "power": {"v": 25, "unit": "kW"}})
        self._create_entity("motor.m3", "motor", {"bus": "mcc1", "power": {"v": 20, "unit": "hp"}})

        set_root(self.root)
        st = replay(load_events())
        agg = evaluate_set_aggregate(
            st["entities"],
            {"kind": "motor", "where": {"bus": "mcc1"}, "field": "power"},
            op="sum",
            target_unit="kW",
            st=st,
        )
        val = agg["$set_aggregate"]["value"]
        # 10 + 25 + 20 * 0.74569987158227 = 49.913997432 kW
        self.assertEqual(val["unit"], "kW")
        self.assertAlmostEqual(val["v"], 49.913997432, places=4)
        self.assertEqual(agg["$set_aggregate"]["member_count"], 3)

    def test_17_set_aggregate_incompatible_dimension_rejected(self):
        self._create_entity("motor.m1", "motor", {"bus": "mcc1", "power": {"v": 10, "unit": "kW"}})
        self._create_entity("motor.m2", "motor", {"bus": "mcc1", "power": {"v": 50, "unit": "mm"}})
        set_root(self.root)
        st = replay(load_events())
        with assertRejected(self, "RULE.set_aggregate_incompatible_dimensions_has_expected", exc_type=QuantityError):
            evaluate_set_aggregate(
                st["entities"],
                {"kind": "motor", "where": {"bus": "mcc1"}, "field": "power"},
                op="sum",
                st=st,
            )

    def test_18_set_aggregate_stage_composition(self):
        self._create_entity("motor.m1", "motor", {"bus": "mcc2"})
        _run_sot_json(self.root, [
            "stage-write", "motor.m1", "power", "--stage", "design",
            "--value", json.dumps({"v": 10, "unit": "kW"}),
            "--role", "admin", "--rationale", "Design power",
        ])
        _run_sot_json(self.root, [
            "stage-write", "motor.m1", "power", "--stage", "as_built",
            "--value", json.dumps({"v": 12, "unit": "kW"}),
            "--role", "admin", "--rationale", "As-built power",
        ])
        set_root(self.root)
        st = replay(load_events())
        agg_gov = evaluate_set_aggregate(st["entities"], {"kind": "motor", "where": {"bus": "mcc2"}, "field": "power"}, op="sum", st=st)
        agg_ab = evaluate_set_aggregate(st["entities"], {"kind": "motor", "where": {"bus": "mcc2"}, "field": "power", "stage": "as_built"}, op="sum", st=st)
        self.assertAlmostEqual(agg_gov["$set_aggregate"]["value"]["v"], 10.0)
        self.assertAlmostEqual(agg_ab["$set_aggregate"]["value"]["v"], 12.0)

    def test_19_stored_set_aggregate_field_staleness(self):
        self._create_entity("motor.m1", "motor", {"bus": "b9", "load": {"v": 50, "unit": "kW"}})
        set_root(self.root)
        st = replay(load_events())
        agg = evaluate_set_aggregate(st["entities"], {"kind": "motor", "where": {"bus": "b9"}, "field": "load"}, op="sum", st=st)
        self._create_entity("bus.b9", "bus", {"total_load": agg})

        _, v1 = _run_sot_json(self.root, ["validate", "--json"])
        self.assertFalse(any("stale_set_membership" in w for w in v1["warnings"]))

        # Add second motor -> stored $set_aggregate field flagged stale_set_membership
        self._create_entity("motor.m2", "motor", {"bus": "b9", "load": {"v": 30, "unit": "kW"}})
        _, v2 = _run_sot_json(self.root, ["validate", "--json"])
        self.assertTrue(any("stale_set_membership" in w for w in v2["warnings"]))

    def test_20_ordering_predicate_alarm_hierarchy_tc18(self):
        self._create_entity("inst.pt_101", "instrument", {
            "alarm_ll": {"v": 2.0, "unit": "barg"},
            "alarm_l": {"v": 4.0, "unit": "barg"},
            "alarm_h": {"v": 16.0, "unit": "barg"},
            "alarm_hh": {"v": 18.0, "unit": "barg"},
        })
        p_req, _ = _run_sot_json(self.root, [
            "propose", "--type", "requirement.defined", "--subject", "req.alarm_order", "--evidence", "note:test-req",
            "--role", "admin", "--rationale", "Enforce LL < L < H < HH",
            "--payload", json.dumps({
                "kind": "requirement",
                "title": "Alarm setpoint hierarchy",
                "data": {
                    "layer": "code",
                    "target": "inst.pt_101",
                    "constraints": [{
                        "op": "ordered",
                        "fields": ["alarm_ll", "alarm_l", "alarm_h", "alarm_hh"],
                        "strict": True,
                    }],
                },
            }),
        ])
        self.assertEqual(p_req.returncode, 0, p_req.stderr)

        # Clean initially
        pv, vout = _run_sot_json(self.root, ["validate", "--strict", "--json"])
        self.assertEqual(pv.returncode, 0, pv.stdout)

        # Setpoint inversion: H = 19 barg > HH = 18 barg -> blocked at pre-commit!
        p_bad, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "inst.pt_101",
            "--role", "admin", "--rationale", "Invert H above HH",
            "--data", json.dumps({"alarm_h": {"v": 19.0, "unit": "barg"}}),
        ])
        assert_rejected_result(self, p_bad, "RULE.ordering_invariant_failed")
        self.assertIn("ordering invariant", p_bad.stderr + p_bad.stdout)

    def test_21_ordering_predicate_mixed_units_and_deadband(self):
        # 10 barg = 145.0377 psig; 200 psig = 13.7895 barg -> ordered with > 1 bar deadband
        self._create_entity("inst.pt_202", "instrument", {
            "alarm_l": {"v": 10.0, "unit": "barg"},
            "alarm_h": {"v": 200.0, "unit": "psig"},
        })
        p_req, _ = _run_sot_json(self.root, [
            "propose", "--type", "requirement.defined", "--subject", "req.deadband", "--evidence", "note:test-req",
            "--role", "admin", "--rationale", "Enforce 1 bar deadband",
            "--payload", json.dumps({
                "kind": "requirement",
                "title": "Alarm deadband",
                "data": {
                    "layer": "code",
                    "target": "inst.pt_202",
                    "constraints": [{
                        "op": "ordered",
                        "fields": ["alarm_l", "alarm_h"],
                        "min_gap": {"v": 1.0, "unit": "bar"},
                    }],
                },
            }),
        ])
        self.assertEqual(p_req.returncode, 0, p_req.stderr)

        # Move alarm_h to 150 psig (~10.34 barg): strictly > 10 barg, but violates 1 bar deadband!
        p_bad, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "inst.pt_202",
            "--role", "admin", "--rationale", "Tighten H inside deadband",
            "--data", json.dumps({"alarm_h": {"v": 150.0, "unit": "psig"}}),
        ])
        assert_rejected_result(self, p_bad, "RULE.ordering_invariant_failed")
        self.assertIn("deadband", p_bad.stderr + p_bad.stdout)

    def test_22_ordering_predicate_cross_entity_and_candidates_excluded(self):
        self._create_entity("vessel.v101", "equipment", {"maop": {"v": 25.0, "unit": "barg"}})
        self._create_entity("psv.101", "valve", {"set_pressure": {"v": 25.0, "unit": "barg"}})
        self._create_entity("inst.pt_303", "instrument", {"alarm_hh": {"v": 22.0, "unit": "barg"}})

        p_req, _ = _run_sot_json(self.root, [
            "propose", "--type", "requirement.defined", "--subject", "req.safety_chain", "--evidence", "note:test-req",
            "--role", "admin", "--rationale", "HH < PSV <= MAOP",
            "--payload", json.dumps({
                "kind": "requirement",
                "title": "Overpressure hierarchy",
                "data": {
                    "layer": "code",
                    "target": "inst.pt_303",
                    "constraints": [{
                        "op": "ordered",
                        "fields": ["alarm_hh", "psv.101.set_pressure", "vessel.v101.maop"],
                        "operators": ["<", "<="],
                    }],
                },
            }),
        ])
        self.assertEqual(p_req.returncode, 0, p_req.stderr)
        pv, _ = _run_sot_json(self.root, ["validate", "--strict", "--json"])
        self.assertEqual(pv.returncode, 0, pv.stdout)

        # Raising PSV above MAOP fails
        p_bad, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.revised", "--subject", "psv.101",
            "--role", "admin", "--rationale", "PSV above MAOP",
            "--data", json.dumps({"set_pressure": {"v": 26.0, "unit": "barg"}}),
        ])
        assert_rejected_result(self, p_bad, "RULE.ordering_invariant_failed")

    # ================================================================ M11: tx_id Idempotency

    def test_23_propose_tx_id_idempotent_retry(self):
        out1 = self._create_entity("motor.p_200", "motor", {"power_kw": 45}, tx_id="tx-create-200")
        set_root(self.root)
        count1 = len(load_events())

        # Exact retry with same tx_id
        out2 = self._create_entity("motor.p_200", "motor", {"power_kw": 45}, tx_id="tx-create-200")
        self.assertFalse(out2["appended"])
        self.assertTrue(out2["idempotent_replay"])
        self.assertEqual(out2["event"]["event_id"], out1["event"]["event_id"])
        self.assertEqual(len(load_events()), count1)

    def test_24_propose_tx_id_retry_with_expected_version_guard(self):
        self._create_entity("motor.p_201", "motor", {"power_kw": 30})
        argv = [
            "propose", "--type", "entity.revised", "--subject", "motor.p_201",
            "--role", "admin", "--rationale", "Update power",
            "--expected-version", "1", "--tx-id", "tx-rev-201",
            "--data", json.dumps({"power_kw": 37}),
        ]
        p1, o1 = _run_sot_json(self.root, argv)
        self.assertEqual(p1.returncode, 0, p1.stderr)
        self.assertTrue(o1["appended"])

        # Retry after entity is already at version 2 — succeeds idempotently!
        p2, o2 = _run_sot_json(self.root, argv)
        self.assertEqual(p2.returncode, 0, p2.stderr)
        self.assertFalse(o2["appended"])
        self.assertTrue(o2["idempotent_replay"])
        self.assertEqual(o2["event"]["event_id"], o1["event"]["event_id"])

    def test_25_tx_id_reuse_different_subject_rejected(self):
        self._create_entity("motor.p_202", "motor", {"power_kw": 15}, tx_id="tx-shared-key")
        p_bad, _ = _run_sot_json(self.root, [
            "propose", "--type", "entity.created", "--subject", "motor.p_203",
            "--role", "admin", "--rationale", "Accidental key reuse",
            "--tx-id", "tx-shared-key",
            "--payload", json.dumps({"kind": "motor", "title": "m203", "data": {}}),
        ])
        assert_rejected_result(self, p_bad, "GATE.idempotency_conflict")
        self.assertIn("tx_id", p_bad.stderr + p_bad.stdout)

    def test_26_mcp_sot_commit_tx_id_idempotency(self):
        def run_cli(argv):
            p, data = _run_sot_json(self.root, argv)
            if p.returncode != 0:
                raise SotError(p.stderr or p.stdout)
            return data

        args = {
            "op": "propose",
            "type": "entity.created",
            "subject": "motor.p_204",
            "role": "admin",
            "rationale": "MCP idempotent create",
            "tx_id": "mcp-tx-204",
            "payload": {"kind": "motor", "title": "M204", "data": {"power_kw": 55}},
        }
        r1 = dispatch_lean_tool("sot_commit", args, run_cli)
        self.assertTrue(r1["appended"])
        set_root(self.root)
        n1 = len(load_events())

        r2 = dispatch_lean_tool("sot_commit", args, run_cli)
        self.assertFalse(r2["appended"])
        self.assertTrue(r2["idempotent_replay"])
        self.assertEqual(r2["event"]["event_id"], r1["event"]["event_id"])
        self.assertEqual(len(load_events()), n1)

    # ================================================================ v1 Compat

    def test_27_v1_fixtures_unchanged(self):
        for fx in ("brenham-house", "microgrid"):
            fx_root = os.path.join(REPO, "fixtures", fx)
            if not os.path.isdir(fx_root):
                continue
            p_val, vout = _run_sot_json(fx_root, ["validate", "--json"])
            self.assertEqual(p_val.returncode, 0, f"{fx} validate failed: {p_val.stdout}")
            self.assertTrue(vout["ok"])
            p_disc = _run_sot(fx_root, ["discover", "--json"])
            self.assertEqual(p_disc.returncode, 0, f"{fx} discover failed: {p_disc.stderr}")


if __name__ == "__main__":
    unittest.main()
