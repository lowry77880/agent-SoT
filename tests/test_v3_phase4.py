"""Tests for v3 Phase 4: external-system principals (INV-04/INV-17), bound external models (INV-18),
Role (b) 3D CAD / plot-plan adapter, multi-root provisional propagation, PDF/prose roundtrip diff with excluded count,
strict validation manifest-key invariant, friction fixes, MCP/CLI, and full E2E lifecycle."""
import ast
import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fixtures.v3.toy.build_toy_phase3_store import init_toy_phase3_store, run_sot  # noqa: E402
from sot_pkg import authority, core, mcp_server, schema_check  # noqa: E402
from sot_pkg.commit_gate import commit_events_locked  # noqa: E402
from sot_pkg.external_models_v3 import FakeProcessSimulator  # noqa: E402
from sot_pkg.gov_principals import clear_principal_context, set_principal_context  # noqa: E402
from sot_pkg.policy_actions import ANY_PRINCIPAL_REASONS, EVENT_POLICY_ACTIONS  # noqa: E402

SOT = str(ROOT / "sot.py")


try:  # noqa: E402
    from tests.rejection_helpers import assertRejected, assert_rejected_result
except ModuleNotFoundError as _test_import_error:
    if _test_import_error.name not in ('tests', 'tests.rejection_helpers'):
        raise
    from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def _cli(store_dir, *args, principals_file=None, token=None):
    cmd = [sys.executable, SOT, "--root", str(store_dir)]
    if principals_file:
        cmd += ["--principals-file", str(principals_file)]
    if token:
        cmd += ["--principal-token", token]
    cmd += list(args)
    return subprocess.run(cmd, capture_output=True, text=True)


def _add_ext_principal(pfile, token, actor, role, ext_sys_id):
    doc = json.loads(Path(pfile).read_text(encoding="utf-8"))
    doc["tokens"][token] = {
        "actor": actor,
        "role": role,
        "principal_type": "agent",
        "party": "contractor",
        "external_system": ext_sys_id,
    }
    Path(pfile).write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    return token


def _write_minimal_pdf(path, lines):
    """Write a valid minimal single-page PDF containing the given text lines (extractable by pdftotext)."""
    esc = lambda s: s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    ops = ["BT", "/F1 11 Tf", "50 750 Td", "15 TL"]
    for i, ln in enumerate(lines):
        ops.append(f"({esc(ln)}) Tj" if i == 0 else f"T* ({esc(ln)}) Tj")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        b"5 0 obj\n<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offs = []
    for o in objs:
        offs.append(len(out))
        out.extend(o)
    xref = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offs:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    Path(path).write_bytes(bytes(out))


def _as_agent(ext_sys=None):
    set_principal_context(
        principal_type="agent", assurance="token_bound", party="contractor",
        actor="design-agent", role="contributor", external_system=ext_sys,
    )


class TestV3Phase4(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.store_dir, self.pfile, self.tokens, self.proj_id = init_toy_phase3_store(
            Path(self.td.name) / "store", initial_stage="design"
        )
        core.set_root(str(self.store_dir))

    def tearDown(self):
        clear_principal_context()
        self.td.cleanup()

    def _commit(self, ev):
        core.set_root(str(self.store_dir))
        ev.setdefault("status", "Preliminary")
        return commit_events_locked([ev])

    def test_structural_external_system_principal_enforcement_across_all_write_commands(self):
        """Item 1 structural test: external systems are token-bound principals; Role (a) blocked on all write paths, Role (c) blocked from design edits on all write paths, payload spoofing rejected."""
        # Registering without a role is rejected
        bad_reg = _cli(
            self.store_dir, "ext-system", "register", "sys.norole",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Missing role",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        assert_rejected_result(self, bad_reg, "GATE.invalid_arguments")

        # Register Role (a), Role (b), Role (c) systems and bind token principals
        for sid, srole in (("sys.view_a", "a"), ("sys.cad_b", "b"), ("sys.hist_c", "c")):
            run_sot(
                self.store_dir, "ext-system", "register", sid, "--system-role", srole,
                "--role", "admin", "--actor", "alice.owner", "--rationale", f"Register {sid}",
                principals_file=self.pfile, token=self.tokens["owner"],
            )
        tok_a = _add_ext_principal(self.pfile, "tok-ext-a", "view-bot", "contributor", "sys.view_a")
        tok_b = _add_ext_principal(self.pfile, "tok-ext-b", "cad-bot", "contributor", "sys.cad_b")
        tok_c = _add_ext_principal(self.pfile, "tok-ext-c", "hist-bot", "contributor", "sys.hist_c")
        tok_u = _add_ext_principal(self.pfile, "tok-ext-u", "rogue-bot", "contributor", "sys.undeclared")

        # Seed an equipment item via legitimate human/agent
        run_sot(
            self.store_dir, "propose", "--type", "entity.created", "--subject", "equipment.p430",
            "--kind", "equipment", "--title", "P-430", "--data", '{"tag":"P-430","design_pressure_barg":12}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Create P-430",
            principals_file=self.pfile, token=self.tokens["agent"],
        )

        # 1. Undeclared external-system principal is read-only -> rejected on propose
        ru = _cli(
            self.store_dir, "propose", "--type", "entity.revised", "--subject", "equipment.p430",
            "--data", '{"design_pressure_barg":99}', "--role", "contributor", "--actor", "rogue-bot",
            "--rationale", "Undeclared write", principals_file=self.pfile, token=tok_u,
        )
        assert_rejected_result(self, ru, "INV-04.undeclared_external_system")
        self.assertIn("INV-04.undeclared_external_system", ru.stderr + ru.stdout)

        # 2. Payload claiming non-matching external_system is rejected (both for agent & ext principal)
        r_spoof1 = _cli(
            self.store_dir, "cad", "write", "equipment.p430", "--external-system", "sys.cad_b",
            "--geometry", '{"origin":[1,2,0]}', "--role", "contributor", "--actor", "design-agent",
            "--rationale", "Agent spoofing CAD system", principals_file=self.pfile, token=self.tokens["agent"],
        )
        assert_rejected_result(self, r_spoof1, "INV-04.external_system_principal_mismatch")
        self.assertIn("INV-04.external_system_principal_mismatch", r_spoof1.stderr + r_spoof1.stdout)

        r_spoof2 = _cli(
            self.store_dir, "cad", "write", "equipment.p430", "--external-system", "sys.cad_b",
            "--geometry", '{"origin":[1,2,0]}', "--role", "contributor", "--actor", "view-bot",
            "--rationale", "Role (a) spoofing Role (b)", principals_file=self.pfile, token=tok_a,
        )
        assert_rejected_result(self, r_spoof2, "INV-04.external_system_principal_mismatch")
        self.assertIn("INV-04.external_system_principal_mismatch", r_spoof2.stderr + r_spoof2.stdout)

        # 3. Structural sweep: Role (a) principal CANNOT write through ANY write CLI command
        write_cmds_a = [
            ["propose", "--type", "entity.revised", "--subject", "equipment.p430", "--data", '{"design_pressure_barg":15}', "--role", "contributor", "--actor", "view-bot", "--rationale", "a-rev"],
            ["propose", "--type", "entity.created", "--subject", "equipment.new1", "--kind", "equipment", "--data", '{"tag":"N-1"}', "--role", "contributor", "--actor", "view-bot", "--rationale", "a-new"],
            ["pid", "add", "equipment.pid1", "--kind", "equipment", "--tag", "P-99", "--sheet", "PID-1", "--role", "contributor", "--actor", "view-bot"],
            ["pid", "edit", "equipment.p430", "--tag", "P-430X", "--role", "contributor", "--actor", "view-bot", "--rationale", "a-pid-edit"],
            ["cad", "write", "equipment.p430", "--geometry", '{"origin":[1,1,0]}', "--role", "contributor", "--actor", "view-bot", "--rationale", "a-cad"],
            ["import-debt", "open", "import_debt.a1", "--doc-id", "doc.x", "--span-text", "x", "--reason", "r", "--role", "contributor", "--actor", "view-bot", "--rationale", "a-debt"],
            ["finding", "open", "finding.a1", "--target", "equipment.p430", "--claim", "c", "--evidence-artifact", '{"sha256":"aaa"}', "--role", "contributor", "--actor", "view-bot", "--rationale", "a-find"],
            ["bind-calc", "--id", "calc.a1", "-s", "baseline-v1", "--tool", "t", "--tool-version", "1", "--input", "id:equipment.p430", "--result", '{"ok":1}', "--role", "contributor", "--actor", "view-bot", "--rationale", "a-calc"],
        ]
        for argv in write_cmds_a:
            res = _cli(self.store_dir, *argv, principals_file=self.pfile, token=tok_a)
            assert_rejected_result(self, res, "INV-04.role_a_read_only")
            self.assertIn("INV-04.role_a_read_only", res.stderr + res.stdout, f"Expected role_a_read_only on {argv[:2]}")

        # 4. Structural sweep: Role (c) principal CANNOT overwrite design values through ANY write command
        design_cmds_c = [
            ["propose", "--type", "entity.revised", "--subject", "equipment.p430", "--payload", '{"data":{"design_pressure_barg":17},"source_pointer":{"system_id":"sys.hist_c","record_ref":"Q1"}}', "--role", "contributor", "--actor", "hist-bot", "--rationale", "c-rev"],
            ["pid", "edit", "equipment.p430", "--tag", "P-430C", "--role", "contributor", "--actor", "hist-bot", "--rationale", "c-pid-edit"],
            ["cad", "write", "equipment.p430", "--geometry", '{"origin":[1,1,0]}', "--role", "contributor", "--actor", "hist-bot", "--rationale", "c-cad"],
            ["bind-calc", "--id", "calc.c1", "-s", "baseline-v1", "--tool", "t", "--tool-version", "1", "--input", "id:equipment.p430", "--result", '{"ok":1}', "--role", "contributor", "--actor", "hist-bot", "--rationale", "c-calc"],
        ]
        for argv in design_cmds_c:
            res = _cli(self.store_dir, *argv, principals_file=self.pfile, token=tok_c)
            assert_rejected_result(self, res, "INV-04.role_c_pointer_only")
            self.assertIn("INV-04.role_c_pointer_only", res.stderr + res.stdout, f"Expected role_c_pointer_only on {argv[:2]}")

        # 5. Role (c) legitimate as_operated write WITH source_pointer via propose SUCCEEDS!
        run_sot(
            self.store_dir, "propose", "--type", "entity.revised", "--subject", "equipment.p430",
            "--payload", json.dumps({
                "data": {"operating_temp_c": {"governing": "as_operated", "stages": {"as_operated": {"value": 17}}}},
                "source_pointer": {"system_id": "sys.hist_c", "record_ref": "hist://Q-881"},
            }),
            "--role", "contributor", "--actor", "hist-bot", "--rationale", "Historian operating reading",
            principals_file=self.pfile, token=tok_c,
        )
        # Verify P-430 design_pressure_barg remained 12!
        core.set_root(str(self.store_dir))
        self.assertEqual(core.cached_state()["entities"]["equipment.p430"]["data"]["design_pressure_barg"], 12)

        # 6. Role (b) CAD principal writes cleanly without even needing --external-system flag (derived from principal!)
        run_sot(
            self.store_dir, "cad", "write", "equipment.p430",
            "--geometry", '{"origin":[12.5,8.0,0.0],"bounds":{"min":[10,6.5,0],"max":[15,9.5,4.2]},"unit":"m"}',
            "--role", "contributor", "--actor", "cad-bot", "--rationale", "Place P-430",
            principals_file=self.pfile, token=tok_b,
        )
        shown = json.loads(run_sot(self.store_dir, "cad", "show", "equipment.p430").stdout)
        self.assertEqual(shown["geometry_3d"]["authored_by_system"], "sys.cad_b")
        # 7. Structural MCP tools/call sweep: Role (a) blocked on write MCP tools, Role (c) blocked from design writes
        mcp_writes_a = [
            ("propose", {"type": "entity.revised", "subject": "equipment.p430", "data": {"design_pressure_barg": 15}, "role": "contributor", "actor": "view-bot", "rationale": "mcp-a"}),
            ("cad_write", {"entity_id": "equipment.p430", "external_system": "sys.view_a", "geometry": {"origin": [1, 1, 0]}, "role": "contributor", "actor": "view-bot", "rationale": "mcp-a"}),
            ("import_debt_open", {"debt_id": "import_debt.ma1", "doc_id": "doc.x", "span_text": "x", "reason": "r", "role": "contributor", "actor": "view-bot", "rationale": "mcp-a"}),
            ("finding_open", {"finding_id": "finding.ma1", "target": "equipment.p430", "claim": "c", "evidence_artifact": {"sha256": "aaa"}, "role": "contributor", "actor": "view-bot", "rationale": "mcp-a"}),
            ("pid_edit", {"id": "equipment.p430", "tag": "P-430M", "role": "contributor", "actor": "view-bot", "rationale": "mcp-a"}),
        ]
        core.set_root(str(self.store_dir))
        for tname, targs in mcp_writes_a:
            set_principal_context(principal_type="agent", assurance="token_bound", party="contractor", actor="view-bot", role="contributor", external_system="sys.view_a")
            resp = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 99, "method": "tools/call", "params": {"name": tname, "arguments": targs}})
            clear_principal_context()
            err_txt = json.dumps(resp)
            assert_rejected_result(self, resp, "INV-04.role_a_read_only")
            self.assertIn("INV-04.role_a_read_only", err_txt, f"Role (a) MCP {tname} expected role_a_read_only")

        for tname, targs in [
            ("propose", {"type": "entity.revised", "subject": "equipment.p430", "data": {"design_pressure_barg": 22}, "role": "contributor", "actor": "hist-bot", "rationale": "mcp-c"}),
            ("pid_edit", {"id": "equipment.p430", "tag": "P-430MC", "role": "contributor", "actor": "hist-bot", "rationale": "mcp-c"}),
        ]:
            set_principal_context(principal_type="agent", assurance="token_bound", party="contractor", actor="hist-bot", role="contributor", external_system="sys.hist_c")
            resp = mcp_server.handle_mcp_message({"jsonrpc": "2.0", "id": 100, "method": "tools/call", "params": {"name": tname, "arguments": targs}})
            clear_principal_context()
            assert_rejected_result(self, resp, "INV-04.role_c_pointer_only")
            self.assertIn("INV-04.role_c_pointer_only", json.dumps(resp))


    def test_multi_root_provisional_propagation_and_model_hash_cascade(self):
        """Items 2 & 6 + Orchestrator decisions (1) & (2): multi-root provisional propagation (import_debt + suspect external_model + model-hash change) and stamped-value drift check (§2.4.4)."""
        run_sot(
            self.store_dir, "ext-system", "register", "sim.hx", "--system-role", "b",
            "--bound-external-model", "--deliverable-classes", "process_simulation",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register simulator",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        # Seed HX-101, downstream calc binding, and deliverable document
        run_sot(
            self.store_dir, "propose", "--type", "entity.created", "--subject", "equipment.hx101",
            "--kind", "equipment", "--title", "HX-101",
            "--data", '{"tag":"HX-101","mass_flow_kg_s":10.0,"t_in_c":20.0,"t_out_c":80.0,"p_in_bar":12.0}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Add HX-101",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "bind-calc", "--id", "cal.util", "-s", "baseline-v1",
            "--tool", "util-calc", "--tool-version", "1.0",
            "--input", "id:equipment.hx101", "--result", '{"hot_oil_mw": 1.6}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind utility calc",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "propose", "--type", "entity.created", "--subject", "document.del_heat",
            "--kind", "document", "--title", "Heat Balance", "--data", '{"bindings":["cal.util"]}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Create deliverable",
            principals_file=self.pfile, token=self.tokens["agent"],
        )

        # Register external model + push stamp S1 (mass_flow=10.0)
        sim1 = FakeProcessSimulator(case_name="hx1", cp_kj_kg_k=2.4)
        imap = {k: {"entity": "equipment.hx101", "field": k} for k in ("mass_flow_kg_s", "t_in_c", "t_out_c", "p_in_bar")}
        omap = {"duty_kw": {"entity": "equipment.hx101", "field": "duty_kw"}}
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.hx101",
            "--system", "sim.hx", "--model-sha256", sim1.model_sha256(),
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind HX-101",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        push1 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.hx101",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push S1",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)

        # §2.4.4 stamped-value check: revise store to mass_flow=12.0 AFTER push S1, then pull S1 with readback=10.0
        # Must NOT drift-reject (matches stamped value 10.0), and MUST mark suspect=True because live store moved!
        run_sot(
            self.store_dir, "propose", "--type", "entity.revised", "--subject", "equipment.hx101",
            "--data", '{"mass_flow_kg_s": 12.0}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Edit flow after push S1",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        r1 = sim1.run(push1["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(push1["stamp"]), "--model-sha256", r1["model_sha256"],
            "--readback", json.dumps(r1["readback_inputs"]), "--outputs", json.dumps(r1["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Pull S1 after store edit",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        # Suspect model propagates provisional to cal.util and document.del_heat!
        pstat1 = json.loads(run_sot(self.store_dir, "provisional", "status").stdout)
        self.assertTrue(pstat1["has_provisional"])
        self.assertIn("cal.util", pstat1["provisional_items"])
        self.assertIn("document.del_heat", pstat1["provisional_items"])

        # Add a SECOND root (open import_debt) on equipment.hx101 -> multi-root provisional!
        run_sot(
            self.store_dir, "import-debt", "open", "import_debt.hx_f7",
            "--doc-id", "doc.legacy", "--span-text", "Nozzle N2 rating TBD",
            "--reason", "Legacy nozzle note", "--target-schema-item", "nozzle_n2",
            "--affected-entities", "equipment.hx101",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Open debt F7",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        pstat2 = json.loads(run_sot(self.store_dir, "provisional", "status").stdout)
        del_roots = {r["root_id"] for r in pstat2["provisional_items"]["document.del_heat"]["provisional_roots"]}
        self.assertEqual(del_roots, {"external_model.hx101", "import_debt.hx_f7"})

        # Re-run simulator cleanly -> clears external_model root, but del_heat STAYS provisional due to import_debt.hx_f7!
        push2 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.hx101",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push S2",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        r2 = sim1.run(push2["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.hx101",
            "--stamp", json.dumps(push2["stamp"]), "--model-sha256", r2["model_sha256"],
            "--readback", json.dumps(r2["readback_inputs"]), "--outputs", json.dumps(r2["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean pull S2",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        pstat3 = json.loads(run_sot(self.store_dir, "provisional", "status").stdout)
        del_roots3 = {r["root_id"] for r in pstat3["provisional_items"]["document.del_heat"]["provisional_roots"]}
        self.assertEqual(del_roots3, {"import_debt.hx_f7"})

        # Reconcile import_debt.hx_f7 -> provisional clears completely!
        run_sot(
            self.store_dir, "import-debt", "reconcile", "import_debt.hx_f7",
            "--status", "modeled", "--resolution-note", "Modeled nozzle N2",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Reconcile F7",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        pstat4 = json.loads(run_sot(self.store_dir, "provisional", "status").stdout)
        self.assertFalse(pstat4["has_provisional"])

        # Model-hash re-registration propagates provisional/suspect downstream just like mapped-input edit!
        sim2 = FakeProcessSimulator(case_name="hx2", thermo_package="SRK", cp_kj_kg_k=2.6)
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.hx101",
            "--system", "sim.hx", "--model-sha256", sim2.model_sha256(),
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Re-register SRK model hash",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        pstat5 = json.loads(run_sot(self.store_dir, "provisional", "status").stdout)
        self.assertTrue(pstat5["has_provisional"])
        self.assertIn("cal.util", pstat5["provisional_items"])
        self.assertIn("document.del_heat", pstat5["provisional_items"])

    def test_roundtrip_diff_pdf_mixed_kv_prose_and_excluded_count(self):
        """Item 3 + Orchestrator decision (3): PDF extraction via pdftotext, prose clauses never dropped, separate modeled/debt_held/excluded/lost counts."""
        run_sot(
            self.store_dir, "propose", "--type", "entity.created", "--subject", "equipment.v405",
            "--kind", "equipment", "--title", "V-405", "--data", '{"tag":"V-405","design_pressure_barg":18}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Create V-405",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        pdf_path = Path(self.td.name) / "legacy_v405.pdf"
        reg_path = Path(self.td.name) / "regen_v405.md"
        _write_minimal_pdf(pdf_path, [
            "tag: V-405",
            "design_pressure_barg: 18",
            "Vessel shall include a vortex breaker on bottom outlet nozzle N3.",
            "Internal baffle plate material is 316L stainless steel.",
            "Document printed on legacy company letterhead with blue logo.",
        ])
        reg_path.write_text("tag: V-405\ndesign_pressure_barg: 18\n", encoding="utf-8")

        # Open debt for 2 prose clauses (F7 vortex breaker, F9 letterhead), leaving F8 baffle plate unaccounted (lost!)
        run_sot(
            self.store_dir, "import-debt", "open", "import_debt.f7",
            "--doc-id", "doc.v405", "--span-text", "Vessel shall include a vortex breaker on bottom outlet nozzle N3.",
            "--reason", "Vortex breaker not yet modeled", "--affected-entities", "equipment.v405",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Open F7",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "import-debt", "open", "import_debt.f9",
            "--doc-id", "doc.v405", "--span-text", "Document printed on legacy company letterhead with blue logo.",
            "--reason", "Non-engineering letterhead styling", "--affected-entities", "equipment.v405",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Open F9",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        d1 = json.loads(run_sot(self.store_dir, "roundtrip", "diff", str(pdf_path), str(reg_path)).stdout)
        self.assertEqual(d1["source_field_count"], 5)
        self.assertEqual(d1["modeled_count"], 2)
        self.assertEqual(d1["debt_held_count"], 2)
        self.assertEqual(d1["excluded_count"], 0)
        self.assertEqual(d1["lost_count"], 1)  # F8 unaccounted prose MUST be counted as lost!

        # Reconcile F9 as excluded_non_engineering -> moves to excluded_count (not lost, not debt)
        run_sot(
            self.store_dir, "import-debt", "reconcile", "import_debt.f9",
            "--status", "excluded_non_engineering", "--resolution-note", "Cosmetic letterhead only",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Exclude F9",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        d2 = json.loads(run_sot(self.store_dir, "roundtrip", "diff", str(pdf_path), str(reg_path)).stdout)
        self.assertEqual((d2["modeled_count"], d2["debt_held_count"], d2["excluded_count"], d2["lost_count"]), (2, 1, 1, 1))
        excl_item = [x for x in d2["fields"] if x["category"] == "excluded"][0]
        self.assertEqual(excl_item["excluded_reason"], "Cosmetic letterhead only")

        # Model F7 and F8 in regenerated doc & reconcile F7 -> 100% lossless (modeled=4, debt_held=0, excluded=1, lost=0)
        run_sot(
            self.store_dir, "import-debt", "reconcile", "import_debt.f7",
            "--status", "modeled", "--resolution-note", "Modeled vortex breaker on N3",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Model F7",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        reg_path.write_text(
            "tag: V-405\ndesign_pressure_barg: 18\n"
            "Vessel shall include a vortex breaker on bottom outlet nozzle N3.\n"
            "Internal baffle plate material is 316L stainless steel.\n",
            encoding="utf-8",
        )
        d3 = json.loads(run_sot(self.store_dir, "roundtrip", "diff", str(pdf_path), str(reg_path)).stdout)
        self.assertTrue(d3["all_lossless"])
        self.assertEqual((d3["modeled_count"], d3["debt_held_count"], d3["excluded_count"], d3["lost_count"]), (4, 0, 1, 0))
        self.assertAlmostEqual(d3["recovery_rate"], 1.0)

    def test_structural_every_manifest_key_written_is_in_known_manifest_keys(self):
        """Item 4 structural test: every manifest key written anywhere in sot_pkg/ is in KNOWN_MANIFEST_KEYS, and validate --strict passes with external_systems."""
        self.assertIn("external_systems", schema_check.KNOWN_MANIFEST_KEYS)
        written_keys = set()
        pat = re.compile(r"\b(?:mdoc|man_doc)\[\s*['\"]([a-z0-9_]+)['\"]\s*\]\s*=")
        for py in sorted((ROOT / "sot_pkg").glob("*.py")):
            for m in pat.finditer(py.read_text(encoding="utf-8")):
                written_keys.add(m.group(1))
        missing = sorted(k for k in written_keys if k not in schema_check.KNOWN_MANIFEST_KEYS)
        self.assertEqual(missing, [], f"Manifest keys written in sot_pkg/ missing from KNOWN_MANIFEST_KEYS: {missing}")

        # Register external system & verify validate --strict passes with 0 warnings!
        run_sot(
            self.store_dir, "ext-system", "register", "sys.strict_ok", "--system-role", "b",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register system",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        vdoc = json.loads(run_sot(self.store_dir, "validate", "--strict", "--json").stdout)
        self.assertEqual(vdoc["errors"], [])
        self.assertEqual(vdoc["warnings"], [])

    def test_phase4_friction_fixes_policy_admins_custom_sections_empty_output_map_and_help(self):
        """Item 5: approve policy.authority honors policy_admins; policy show keeps custom sections; empty output_map allowed; cad/bind-calc help text clear."""
        # 1. Update policy with policy_admins=["admin","reviewer"] + custom sections (deliverable_policy, import_schemas)
        pol_doc = {
            "mode": "enforce",
            "policy_admins": ["admin", "reviewer"],
            "separation_of_duties": {"enabled": True, "policy_sod": True},
            "deliverable_policy": {"client_cad": "bound_external_model"},
            "import_schemas": {"datasheet_v1": ["tag", "design_pressure_barg"]},
            "rules": [{"role": "*", "effect": "allow", "actions": ["*"]}],
        }
        run_sot(
            self.store_dir, "policy", "update", "--policy", json.dumps(pol_doc),
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Set policy with custom sections & reviewer admin",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        pshow = json.loads(run_sot(self.store_dir, "policy", "show").stdout)
        pol_shown = pshow.get("policy") or pshow
        self.assertEqual(pol_shown.get("deliverable_policy"), {"client_cad": "bound_external_model"})
        self.assertEqual(pol_shown.get("import_schemas"), {"datasheet_v1": ["tag", "design_pressure_barg"]})

        # 2. Reviewer (in policy_admins) can now approve policy.authority!
        run_sot(
            self.store_dir, "approve", "policy.authority",
            "--role", "reviewer", "--actor", "bob.reviewer", "--rationale", "Co-approve policy update",
            principals_file=self.pfile, token=self.tokens["reviewer"],
        )

        # 3. ext-model register allows empty output_map (verification-only binding)
        run_sot(
            self.store_dir, "ext-system", "register", "cad.client", "--system-role", "b",
            "--bound-external-model", "--role", "admin", "--actor", "alice.owner",
            "--rationale", "Register client CAD", principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "propose", "--type", "entity.created", "--subject", "equipment.c1",
            "--kind", "equipment", "--data", '{"tag":"C-1"}',
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Add C-1",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.cad_verify",
            "--system", "cad.client", "--model-sha256", "b" * 64,
            "--input-map", '{"tag":{"entity":"equipment.c1","field":"tag"}}',
            "--output-map", "{}",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Verification-only CAD binding",
            principals_file=self.pfile, token=self.tokens["agent"],
        )

        # 4. cad write --help lists allowed geometry keys; bind-calc --help clarifies --expect checks input keys
        cad_h = _cli(self.store_dir, "cad", "write", "--help").stdout
        for gk in ("origin", "bounds", "envelope", "orientation", "nozzles", "ports", "centerline", "coord_frame"):
            self.assertIn(gk, cad_h)
        bc_h = _cli(self.store_dir, "bind-calc", "--help").stdout
        self.assertIn("input", bc_h.lower())
        self.assertIn("not output", bc_h.lower())

    def test_structural_phase4_policy_mapping_gate_only_writes_and_history_immutability(self):
        """Structural: all Phase 4 events mapped in policy_actions; no Phase 4 module bypasses commit_events_locked; version history stays immutable."""
        p4_events = [
            "external_system.registered", "external_model.registered", "external_model.pushed",
            "external_model.pulled", "cad.geometry_updated", "import_debt.opened", "import_debt.reconciled",
        ]
        ev_schema = json.loads((ROOT / "schemas" / "event.schema.json").read_text(encoding="utf-8"))
        for et in p4_events:
            self.assertIn(et, ev_schema["properties"]["type"]["enum"])
            self.assertIn(et, EVENT_POLICY_ACTIONS)
            rule = authority.AUTHORITY_TABLE.get((et, "store"))
            self.assertIsNotNone(rule, f"missing authority rule for {et}")
            if rule.get("principal") == "any":
                self.assertTrue(str(ANY_PRINCIPAL_REASONS.get(et) or "").strip(), f"missing reason for {et}")

        for rel in ("sot_pkg/external_systems_v3.py", "sot_pkg/external_models_v3.py", "sot_pkg/roundtrip_v3.py", "sot_pkg/cli_phase4.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("events.jsonl", src, f"{rel} must not touch events.jsonl directly")
            tree = ast.parse(src)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open":
                    self.assertNotIn("entities", ast.unparse(node))

        # History immutability via Role (b) CAD principal
        run_sot(
            self.store_dir, "ext-system", "register", "cad.immut", "--system-role", "b",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register CAD",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        tok_cad = _add_ext_principal(self.pfile, "tok-cad-immut", "cad-immut", "contributor", "cad.immut")
        run_sot(
            self.store_dir, "cad", "write", "plot_object.p1", "--kind", "plot_object",
            "--geometry", '{"origin":[1,2,0]}',
            "--role", "contributor", "--actor", "cad-immut", "--rationale", "v1 geometry",
            principals_file=self.pfile, token=tok_cad,
        )
        core.set_root(str(self.store_dir))
        v1_before = copy.deepcopy(core.cached_state()["entities"]["plot_object.p1"]["versions"]["1"])
        run_sot(
            self.store_dir, "cad", "write", "plot_object.p1",
            "--geometry", '{"origin":[9,9,1]}',
            "--role", "contributor", "--actor", "cad-immut", "--rationale", "v2 geometry",
            principals_file=self.pfile, token=tok_cad,
        )
        v1_after = core.cached_state()["entities"]["plot_object.p1"]["versions"]["1"]
        self.assertEqual(v1_before, v1_after)


    def test_e2e_phase4_binding_lifecycle_cad_brownfield_and_strict_validate(self):
        """E2E toy test: binding lifecycle (register/push/pull/drift-reject/suspect/rerun), Role (b) CAD principal, brownfield PDF+debt reconciled, validate --strict clean."""
        run_sot(
            self.store_dir, "ext-system", "register", "sim.e2e", "--system-role", "b",
            "--bound-external-model", "--deliverable-classes", "process_simulation",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register E2E simulator",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        run_sot(
            self.store_dir, "ext-system", "register", "cad.e2e", "--system-role", "b",
            "--role", "admin", "--actor", "alice.owner", "--rationale", "Register E2E CAD",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        tok_cad = _add_ext_principal(self.pfile, "tok-cad-e2e", "cad-e2e", "contributor", "cad.e2e")
        run_sot(
            self.store_dir, "cad", "write", "equipment.e201",
            "--kind", "equipment", "--title", "E-201 Cooler",
            "--geometry", '{"origin":[20.0,10.0,0.0],"bounds":{"min":[18,9,0],"max":[22,11,3]},"unit":"m"}',
            "--attributes", '{"tag":"E-201","mass_flow_kg_s":8.0,"t_in_c":90.0,"t_out_c":40.0,"p_in_bar":10.0}',
            "--role", "contributor", "--actor", "cad-e2e", "--rationale", "Author E-201 in 3D plot plan",
            principals_file=self.pfile, token=tok_cad,
        )
        sim = FakeProcessSimulator(case_name="e201_case", cp_kj_kg_k=2.0)
        imap = {k: {"entity": "equipment.e201", "field": k} for k in ("mass_flow_kg_s", "t_in_c", "t_out_c", "p_in_bar")}
        omap = {"duty_kw": {"entity": "equipment.e201", "field": "duty_kw"}}
        run_sot(
            self.store_dir, "ext-model", "register", "external_model.e201",
            "--system", "sim.e2e", "--model-sha256", sim.model_sha256(),
            "--input-map", json.dumps(imap), "--output-map", json.dumps(omap),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Bind E-201 simulator",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        p1 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.e201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Push E-201",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        drift_run = sim.run(p1["pushed_inputs"], override_inputs={"t_in_c": 99.0})
        assert_rejected_result(self, _cli(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p1["stamp"]), "--model-sha256", drift_run["model_sha256"],
            "--readback", json.dumps(drift_run["readback_inputs"]), "--outputs", json.dumps(drift_run["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Drifted pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        ), "INV-18.input_drift_detected")
        ok_run = sim.run(p1["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p1["stamp"]), "--model-sha256", ok_run["model_sha256"],
            "--readback", json.dumps(ok_run["readback_inputs"]), "--outputs", json.dumps(ok_run["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        run_sot(
            self.store_dir, "cad", "write", "equipment.e201",
            "--geometry", '{"origin":[20.0,10.0,0.0],"bounds":{"min":[18,9,0],"max":[22,11,3]},"unit":"m"}',
            "--attributes", '{"mass_flow_kg_s":10.0}',
            "--role", "contributor", "--actor", "cad-e2e", "--rationale", "Revise flow to 10 kg/s",
            principals_file=self.pfile, token=tok_cad,
        )
        self.assertTrue(json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.e201").stdout)["data"]["suspect"])
        p2 = json.loads(run_sot(
            self.store_dir, "ext-model", "push", "external_model.e201",
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Re-push E-201",
            principals_file=self.pfile, token=self.tokens["agent"],
        ).stdout)
        ok_run2 = sim.run(p2["pushed_inputs"])
        run_sot(
            self.store_dir, "ext-model", "pull", "external_model.e201",
            "--stamp", json.dumps(p2["stamp"]), "--model-sha256", ok_run2["model_sha256"],
            "--readback", json.dumps(ok_run2["readback_inputs"]), "--outputs", json.dumps(ok_run2["outputs"]),
            "--role", "contributor", "--actor", "design-agent", "--rationale", "Clean re-pull",
            principals_file=self.pfile, token=self.tokens["agent"],
        )
        self.assertFalse(json.loads(run_sot(self.store_dir, "ext-model", "status", "external_model.e201").stdout)["data"]["suspect"])
        vdoc = json.loads(run_sot(self.store_dir, "validate", "--strict", "--json").stdout)
        self.assertEqual(vdoc["errors"], [])
        self.assertEqual(vdoc["warnings"], [])




    def _ev(self, etype, subject, payload, role="admin", actor="alice.owner"):
        pl = dict(payload)
        ev = {
            "type": etype, "subject": subject, "actor": actor, "role": role,
            "timestamp": core.now_iso(), "rationale": "phase4 hardening test", "parents": [], "evidence": [],
            "payload": pl,
        }
        if "input_set" in pl:
            ev["input_set"] = pl.pop("input_set")
        return self._commit(ev)

    def test_structural_field_scoped_provisional_roots_and_selective_clearing(self):
        """Item 1: field-scoped provisional roots propagate only to consumers reading that field, and clear selectively."""
        from sot_pkg.provisional import compute_provisional_status

        self._ev("entity.created", "equipment.tk245", {
            "kind": "equipment", "title": "TK-245 Brine Feed Tank",
            "data": {"working_capacity_m3": 120.0, "material": "CS-rubber-lined", "service": "brine"},
        })
        self._ev("import_debt.opened", "import_debt.tk_cap", {
            "title": "Crust softening on working_capacity_m3",
            "reason": "capacity needs verification",
            "source_passage": {"doc_id": "OLD.pdf", "field": "working_capacity_m3", "span_text": "120 m3"},
            "affected_entities": ["equipment.tk245"],
        })
        self._ev("import_debt.opened", "import_debt.tk_mat", {
            "title": "Roof curtain on material",
            "reason": "lining check",
            "source_passage": {"doc_id": "OLD.pdf", "field": "material", "span_text": "rubber lined"},
            "affected_entities": ["equipment.tk245"],
        })
        self._ev("calc.bound", "calc.hold_time", {
            "input_set": "@head",
            "tool": "hold_calc", "engine": {"name": "hold", "version": "1.0"}, "input_hash": "h1",
            "inputs": [{"selector": "id:equipment.tk245", "fields": ["working_capacity_m3"]}],
            "expects": ["equipment.tk245:working_capacity_m3"],
        })
        self._ev("entity.created", "doc.tank_sheet", {
            "kind": "document", "title": "Tank Material Datasheet",
            "data": {"source_fields": ["equipment.tk245.material"]},
        })
        self._ev("entity.created", "doc.feed_summary", {
            "kind": "document", "title": "Feed Summary",
            "data": {"sources": ["calc.hold_time"]},
        })
        self._ev("entity.created", "doc.whole_tank", {
            "kind": "document", "title": "Whole Tank Ref",
            "data": {"sources": ["equipment.tk245"]},
        })

        st = core.replay(core.load_events())
        rep = compute_provisional_status(st)
        self.assertEqual({r["root_id"] for r in rep["provisional_items"]["calc.hold_time"]["provisional_roots"]}, {"import_debt.tk_cap"})
        self.assertEqual({r["root_id"] for r in rep["provisional_items"]["doc.feed_summary"]["provisional_roots"]}, {"import_debt.tk_cap"})
        self.assertEqual({r["root_id"] for r in rep["provisional_items"]["doc.tank_sheet"]["provisional_roots"]}, {"import_debt.tk_mat"})
        self.assertEqual({r["root_id"] for r in rep["provisional_items"]["doc.whole_tank"]["provisional_roots"]}, {"import_debt.tk_cap", "import_debt.tk_mat"})

        self._ev("import_debt.reconciled", "import_debt.tk_cap", {
            "status": "modeled",
            "resolution_note": "capacity verified and modeled",
        })
        rep2 = compute_provisional_status(core.replay(core.load_events()))
        self.assertNotIn("calc.hold_time", rep2["provisional_items"])
        self.assertNotIn("doc.feed_summary", rep2["provisional_items"])
        self.assertIn("doc.tank_sheet", rep2["provisional_items"])
        self.assertEqual({r["root_id"] for r in rep2["provisional_items"]["doc.tank_sheet"]["provisional_roots"]}, {"import_debt.tk_mat"})

    def test_roundtrip_diff_two_page_pdf_wrapped_prose_and_title_block(self):
        """Item 2: two-page PDF with wrapped prose sentences and repeated per-page title block."""
        import shutil
        if not shutil.which("pdftotext"):
            self.skipTest("pdftotext not installed")

        def _esc(s):
            return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

        def _page_stream(lines):
            parts = ["BT", "/F1 11 Tf", "50 750 Td", "15 TL"]
            for i, ln in enumerate(lines):
                parts.append(f"({_esc(ln)}) Tj" if i == 0 else f"T* ({_esc(ln)}) Tj")
            parts.append("ET")
            return "\n".join(parts).encode("latin-1")

        p1 = _page_stream([
            "Alder Quay Minerals",
            "Document: AQ-OLD-32 Rev B",
            "Tag: TK-245",
            "Working Capacity: 120 m3",
            "Inspection hatch on roof must remain accessible for",
            "annual ultrasonic thickness gauging.",
        ])
        p2 = _page_stream([
            "Alder Quay Minerals",
            "Document: AQ-OLD-32 Rev B",
            "Material: CS-rubber-lined",
            "Blue cabinet near pump bay holds spare gaskets and",
            "is non-engineering site housekeeping.",
        ])
        objs = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R 4 0 R] /Count 2 >> endobj\n",
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >> endobj\n",
            b"4 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >> endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
            f"6 0 obj << /Length {len(p1)} >> stream\n".encode("latin-1") + p1 + b"\nendstream endobj\n",
            f"7 0 obj << /Length {len(p2)} >> stream\n".encode("latin-1") + p2 + b"\nendstream endobj\n",
        ]
        pdf = bytearray(b"%PDF-1.4\n")
        offs = []
        for o in objs:
            offs.append(len(pdf))
            pdf.extend(o)
        xref_off = len(pdf)
        pdf.extend(f"xref\n0 {len(objs)+1}\n0000000000 65535 f \n".encode("latin-1"))
        for off in offs:
            pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
        pdf.extend(f"trailer << /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref_off}\n%%EOF\n".encode("latin-1"))
        pdf_path = Path(self.td.name) / "two_page.pdf"
        pdf_path.write_bytes(bytes(pdf))

        reg_path = Path(self.td.name) / "regen.md"
        reg_path.write_text("Tag: TK-245\nWorking Capacity: 120 m3\nMaterial: CS-rubber-lined\n", encoding="utf-8")

        self._ev("import_debt.opened", "import_debt.blue_cab", {
            "title": "Blue cabinet housekeeping",
            "reason": "housekeeping",
            "source_passage": {"doc_id": "two_page.pdf", "span_text": "Blue cabinet near pump bay holds spare gaskets and is non-engineering site housekeeping."},
            "affected_entities": [],
        })
        self._ev("import_debt.reconciled", "import_debt.blue_cab", {
            "status": "excluded_non_engineering",
            "resolution_note": "site housekeeping only",
        })

        from sot_pkg.roundtrip_v3 import roundtrip_diff
        res = roundtrip_diff(str(pdf_path), str(reg_path), st=core.replay(core.load_events()))
        self.assertEqual(res["title_block_count"], 2)
        self.assertEqual(res["source_field_count"], 5)
        self.assertEqual(res["modeled_count"], 3)
        self.assertEqual(res["excluded_count"], 1)
        self.assertEqual(res["lost_count"], 1)

    def test_no_silent_nulls_on_push_head_bind_calc_and_check_stale(self):
        """Item 3: ext-model push rejects missing/null mapped inputs; bind-calc --input-set @head works; check-stale doesn't hash {}."""
        from sot_pkg.external_models_v3 import extract_mapped_inputs
        from sot_pkg.calcs_dag import binding_state

        self._ev("input_set.defined", "is.early", {"kind": "baseline", "title": "Early", "members": {}, "overrides": {}})
        self._ev("entity.created", "equipment.p1", {"kind": "equipment", "title": "P-1", "data": {"flow_m3h": 42.0}})
        st = core.replay(core.load_events())

        with assertRejected(self, "INV-18.missing_mapped_input") as ctx:
            extract_mapped_inputs(st, {"Q": {"entity": "equipment.p1", "field": "flow_m3h"}}, input_set="is.early", strict=True)
        self.assertIn("INV-18.missing_mapped_input", str(ctx.exception))
        self.assertIn("equipment.p1.flow_m3h", str(ctx.exception))

        snap_head = core.resolve(st, "@head")
        self.assertIn("equipment.p1", snap_head["entities"])

        self._ev("calc.bound", "calc.head_calc", {
            "input_set": "@head", "tool": "test_calc", "engine": {"name": "t", "version": "1"}, "input_hash": "h2",
            "inputs": [{"selector": "id:equipment.p1", "fields": ["flow_m3h"]}],
        })
        self._ev("calc.bound", "calc.early_calc", {
            "input_set": "is.early", "tool": "test_calc", "engine": {"name": "t", "version": "1"}, "input_hash": "h2",
            "inputs": [{"selector": "id:equipment.p1", "fields": ["flow_m3h"]}],
        })
        st2 = core.replay(core.load_events())
        bs_early = binding_state(st2, st2["bindings"]["calc.early_calc"])
        self.assertNotEqual(bs_early["current_input_hash"], core.sha({}))

    def test_role_c_stage_write_source_pointer_simulate_actor_geometry_view_and_status_alerts_as_of(self):
        """Items 4, 5, 6: stage-write --source-pointer, simulate principal actor, geometry_layout view, view.defined calc select, status alerts --as-of."""
        from sot_pkg.views_v3 import render_geometry_layout

        set_principal_context(principal_type="human", assurance="token_bound", party="owner", actor="alice.owner", role="admin")
        self._ev("external_system.registered", "ext.hist", {
            "system_id": "ext.hist", "system_role": "c", "name": "Plant Historian",
        })
        self._ev("external_system.registered", "ext.cad", {
            "system_id": "ext.cad", "system_role": "b", "name": "Plot CAD",
        })
        self._ev("entity.created", "equipment.hx1", {
            "kind": "equipment", "title": "HX-1",
            "data": {
                "temp_c": 80.0,
                "geometry_3d": {"origin": [10.0, 20.0, 0.0], "bounds": [2.0, 1.0, 1.5], "unit": "m", "sheet": "PP-01", "authored_by_system": "ext.cad"},
            },
        })
        clear_principal_context()
        tok_hist = _add_ext_principal(self.pfile, "tok-hist-c", "hist.svc", "contributor", "ext.hist")

        # Item 4a: Role (c) stage-write as_operated WITH --source-pointer succeeds!
        r_sw = _cli(
            self.store_dir, "stage-write", "equipment.hx1", "temp_c", "--stage", "as_operated",
            "--value", "82.5", "--source-pointer", '{"system":"ext.hist","record_ref":"PI:HX1.TI"}',
            "--role", "contributor", "--rationale", "historian reading",
            principals_file=self.pfile, token=tok_hist,
        )
        self.assertEqual(r_sw.returncode, 0, r_sw.stdout + r_sw.stderr)

        # Item 4b: simulate --commit takes actor from --principal-token when patch omits actor
        patch_p = Path(self.td.name) / "sim_patch.json"
        patch_p.write_text(json.dumps({
            "role": "admin", "rationale": "sim commit test",
            "entities": [{"subject": "equipment.sim1", "kind": "equipment", "title": "SIM-1", "data": {"p": 1}}],
        }), encoding="utf-8")
        r_sim = _cli(
            self.store_dir, "simulate", "--patch", str(patch_p), "--commit", "--allow-warnings",
            principals_file=self.pfile, token=self.tokens["owner"],
        )
        self.assertEqual(r_sim.returncode, 0, r_sim.stdout + r_sim.stderr)
        ev_sim = [e for e in core.load_events() if e.get("subject") == "equipment.sim1"][-1]
        self.assertEqual(ev_sim["actor"], "alice.owner")

        # Item 5a: render geometry_layout with v3 stamp + CLI --help lists geometry_layout
        st = core.replay(core.load_events())
        md_text, payload = render_geometry_layout(st, fmt="markdown")
        self.assertEqual(payload["count"], 1)
        self.assertIn("equipment.hx1", md_text)
        self.assertIn("SOT_STAMP_JSON", md_text)
        r_help = _cli(self.store_dir, "view", "render-v3", "--help")
        self.assertIn("geometry_layout", r_help.stdout)

        # Item 5b: view.defined select accepts calc IDs cleanly under validate --strict!
        self._ev("calc.bound", "calc.hx_duty", {
            "input_set": "@head", "tool": "hx_calc", "engine": {"name": "hx", "version": "1"}, "input_hash": "h3",
            "inputs": [{"selector": "id:equipment.hx1"}],
        })
        self._ev("view.defined", "view.hx_bundle", {
            "input_set": "default", "renderer": "agent_brief", "title": "HX Bundle", "select": ["equipment.hx1", "calc.hx_duty"], "format": "json",
        })
        r_val = _cli(self.store_dir, "validate")
        self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)
        self.assertIn("0 errors", r_val.stdout)

        # Item 6: status alerts honors global --as-of
        r_al = _cli(self.store_dir, "--as-of", "2028-06-15", "status", "alerts")
        self.assertEqual(r_al.returncode, 0, r_al.stdout + r_al.stderr)
        al_out = json.loads(r_al.stdout)
        self.assertTrue(al_out["as_of"].startswith("2028-06-15"), al_out["as_of"])


if __name__ == "__main__":
    unittest.main()
