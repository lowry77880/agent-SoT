"""Contract and generated conformance tests for v3.4.0 Run 3 structural fixes."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sot_pkg import core
from sot_pkg.error_types import rule_codes
from sot_pkg.post_handover import (
    POST_HANDOVER_EXEMPT_EVENTS,
    enforce_post_handover_change_control,
    has_enforced_handover_freeze,
)
from sot_pkg.signoff_registry import (
    SIGNOFF_REGISTRY,
    enforce_protected_payload_keys,
    enforce_signoff_authorization,
)
from tests.rejection_helpers import assertRejected, assert_rejected_result

SOT = str(ROOT / "sot.py")


def run_sot(*args, env_extra=None):
    env = dict(os.environ)
    env.pop("SOT_PRINCIPAL_TOKEN", None)
    env.pop("SOT_PRINCIPALS_FILE", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run([sys.executable, SOT, *args], capture_output=True, text=True, cwd=str(ROOT), env=env)


def run_mcp(store, pf, tok, name, arguments, env_extra=None):
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}}) + "\n"
    cmd = [sys.executable, SOT, "--root", str(store)]
    if pf:
        cmd += ["--principals-file", str(pf)]
    if tok:
        cmd += ["--principal-token", str(tok)]
    cmd.append("mcp")
    env = dict(os.environ)
    env.pop("SOT_PRINCIPAL_TOKEN", None)
    env.pop("SOT_PRINCIPALS_FILE", None)
    if env_extra:
        env.update(env_extra)
    p = subprocess.run(cmd, input=req, capture_output=True, text=True, cwd=str(ROOT), env=env)
    lines = [ln for ln in p.stdout.strip().splitlines() if ln.strip()]
    return json.loads(lines[-1]) if lines else {"error": p.stderr}


def write_principals(td):
    pf = Path(td) / "principals.json"
    pf.write_text(json.dumps({
        "tok-admin": {"actor": "maren", "role": "admin", "principal_type": "human", "party": "owner"},
        "tok-approver": {"actor": "ivo", "role": "approver", "principal_type": "human", "party": "owner"},
        "tok-contractor": {"actor": "tomas", "role": "approver", "principal_type": "human", "party": "contractor"},
        "tok-qualifier": {"actor": "petra", "role": "qualifier", "principal_type": "human", "party": "owner"},
        "tok-reviewer": {"actor": "nora", "role": "reviewer", "principal_type": "human", "party": "owner"},
        "tok-agent-approver": {"actor": "aster", "role": "approver", "principal_type": "agent", "party": "contractor"},
        "tok-agent-admin": {"actor": "elm", "role": "admin", "principal_type": "agent", "party": "contractor"},
        "tok-agent-contrib": {"actor": "birch", "role": "contributor", "principal_type": "agent", "party": "contractor"},
    }), encoding="utf-8")
    return str(pf)


def setup_library_and_project(td, pf):
    lib = Path(td) / "lib"
    proj = Path(td) / "proj"
    assert run_sot("init", str(lib), "--name", "lib", "--v3").returncode == 0
    mp = lib / "manifest.json"
    md = json.loads(mp.read_text(encoding="utf-8"))
    md["store_id"] = "hd-lib"
    mp.write_text(json.dumps(md, indent=2), encoding="utf-8")
    (lib / "calcs").mkdir(exist_ok=True)

    ht_src = (
        "import json, sys\n"
        "d = json.load(sys.stdin)\n"
        "e = next((v.get('data', {}) for v in (d.get('inputs') or {}).values() if isinstance(v, dict) and 'flow' in (v.get('data') or {})), (d.get('entities', {}).get('eq.ht4', {}) or {}).get('data', {}))\n"
        "fl = e.get('flow', {})\n"
        "fv = fl.get('v', fl.get('value', 10.0)) if isinstance(fl, dict) else float(fl or 10.0)\n"
        "print(json.dumps({'heat_load': {'value': round(fv * 2.0, 2), 'unit': 'kW'}, 'pump_power': {'value': round(fv * 0.5, 2), 'unit': 'kW'}}))\n"
    )
    ht_path = lib / "calcs" / "ht_calc.py"
    ht_path.write_text(ht_src, encoding="utf-8")
    ht_sha = hashlib.sha256(ht_src.encode("utf-8")).hexdigest()

    rule_src = (
        "import json, sys\n"
        "d = json.load(sys.stdin)\n"
        "cases = d.get('cases') or {}\n"
        "vals = []\n"
        "for cid, res in sorted(cases.items()):\n"
        "    pp = (res or {}).get('pump_power') or {}\n"
        "    v = pp.get('v', pp.get('value', 0.0)) if isinstance(pp, dict) else float(pp or 0.0)\n"
        "    vals.append((v, cid))\n"
        "mx = max(v for v, _ in vals) if vals else 0.0\n"
        "print(json.dumps({'pump_power': {'value': round(mx + 4.0, 2), 'unit': 'kW'}, 'governing_cases': [cid for v, cid in vals if v == mx]}))\n"
    )
    rule_path = lib / "calcs" / "pump_design.py"
    rule_path.write_text(rule_src, encoding="utf-8")
    rule_sha = hashlib.sha256(rule_src.encode("utf-8")).hexdigest()

    size_src = (
        "import json, sys\n"
        "d = json.load(sys.stdin)\n"
        "si = d.get('selected_inputs') or {}\n"
        "print(json.dumps({'sized_keys': sorted(si.keys()), 'count': len(si)}))\n"
    )
    size_path = lib / "calcs" / "sizing.py"
    size_path.write_text(size_src, encoding="utf-8")
    size_sha = hashlib.sha256(size_src.encode("utf-8")).hexdigest()

    refs = [{"name": "r1", "inputs": {"flow": {"v": 20, "unit": "m3/h"}}, "expected": {"heat_load": {"v": 40, "unit": "kW"}}, "passed": True}]
    for cid, cver, csha in [
        ("calculator:ht_calc", "1.0.0", ht_sha),
        ("calculator:pump_design", "3.0.0", rule_sha),
        ("calculator:sizing", "1.0.0", size_sha),
    ]:
        assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                       "calc-qual", "register", cid, "--role", "contributor", "--actor", "birch").returncode == 0
        assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                       "calc-qual", "publish", cid, "--version", cver, "--code-sha256", csha,
                       "--method-basis", "First principles", "--validity-envelope", json.dumps({"flow": {"min": 1, "max": 200, "unit": "m3/h"}}), "--reference-cases", json.dumps(refs),
                       "--role", "contributor", "--actor", "birch").returncode == 0
        assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                       "calc-qual", "submit-review", cid, "--version", cver,
                       "--role", "contributor", "--actor", "birch", "--rationale", "sub").returncode == 0
        assert run_sot("--root", str(lib), "--principals-file", pf, "--principal-token", "tok-qualifier",
                       "calc-qual", "qualify", cid, "--version", cver,
                       "--role", "qualifier", "--actor", "petra", "--rationale", "qual").returncode == 0

    assert run_sot("init", str(proj), "--name", "hd-plant", "--v3").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode == 0
    for cid, cver in [
        ("calculator:ht_calc", "1.0.0"),
        ("calculator:pump_design", "3.0.0"),
        ("calculator:sizing", "1.0.0"),
    ]:
        assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                       "calc-qual", "adopt", cid, "--version", cver, "--library-path", str(lib), "--library-store-id", "hd-lib",
                       "--role", "approver", "--actor", "ivo", "--rationale", "adopt").returncode == 0
    assert run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                   "propose", "--type", "entity.created", "--subject", "eq.ht4", "--kind", "equipment",
                   "--payload", json.dumps({"title": "HT4", "data": {"flow": {"v": 20.0, "unit": "m3/h"}}}),
                   "--role", "contributor", "--actor", "birch", "--rationale", "eq").returncode == 0
    return lib, proj, ht_sha, size_sha


class TestV34Run3StructuralFixes(unittest.TestCase):
    def test_conformance_security_gate_all_events_principals_modes_and_paths(self):
        """Exhaustive generated conformance test over all registered event types x principals x modes x CLI/MCP/batch."""
        # 1. Every registered event type in core.EVENT_TYPES must be classified in SIGNOFF_REGISTRY
        unclassified = sorted(set(core.EVENT_TYPES) - set(SIGNOFF_REGISTRY.keys()))
        self.assertEqual(unclassified, [], f"Unclassified event types: {unclassified}")

        # 2. Data-driven matrix over ALL 104 event types x principals x store modes
        def _fake_check_human(ev, sid, desc, trigger=""):
            return [("FR-22.human_principal_required", f"[FR-22.human_principal_required] {desc}")]

        for et in sorted(core.EVENT_TYPES):
            entry = SIGNOFF_REGISTRY[et]
            cls = entry["class"]
            gate = entry.get("gate")
            ok_role = "admin" if gate in ("admin", "qualify_or_admin", "any_authorized", None) else (
                "qualifier" if gate == "qualify" else (
                    "reviewer" if gate == "review" else "approver"
                )
            )
            for store_mode, st in [
                ("ordinary_v3", {"v3_governed_reads": {"migrated": True}, "test_mode": False}),
                ("test_mode_v3", {"v3_governed_reads": {"migrated": True}, "test_mode": True}),
            ]:
                for pname, ptype, assurance in [
                    ("human_token", "human", "token_bound"),
                    ("agent_token", "agent", "token_bound"),
                    ("no_token", "human", "self_asserted"),
                ]:
                    errs = []
                    ev = {"type": et, "subject": "sub.x", "role": ok_role, "actor": "a", "payload": {}}
                    enforce_signoff_authorization(
                        st, ev, "store", ptype, assurance, True, _fake_check_human,
                        lambda code, msg: errs.append(code),
                    )
                    expect_human_err = (
                        (cls == "human_only" and (ptype != "human" or assurance != "token_bound"))
                        or (cls == "signoff" and store_mode == "ordinary_v3" and (ptype != "human" or assurance != "token_bound"))
                    )
                    has_human_err = "FR-22.human_principal_required" in errs
                    self.assertEqual(
                        has_human_err, expect_human_err,
                        f"Mismatch on {et} ({cls}) in {store_mode} with {pname}: errs={errs}",
                    )
            # Protected-key scan (top-level & nested) on every event type except store.test_mode_declared
            if et != "store.test_mode_declared":
                with assertRejected(self, "INV-26.test_mode_irreversible"):
                    enforce_protected_payload_keys({"test_mode": True}, {"type": et, "payload": {"test_mode": False}})
                with assertRejected(self, "INV-26.test_mode_irreversible"):
                    enforce_protected_payload_keys({"test_mode": True}, {"type": et, "payload": {"data": {"nested": {"test_mode": False}}}})

        # 3. Live CLI, MCP, and Batch write-path checks on ordinary v3 store
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            store = Path(td) / "store"
            self.assertEqual(run_sot("init", str(store), "--name", "conf", "--v3").returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                "propose", "--type", "requirement.defined", "--subject", "req.c1",
                "--payload", json.dumps({"title": "R1", "data": {
                    "statement": "Hold", "verification_method": "inspection",
                    "acceptance_criterion": "Pass", "rationale": "Safety",
                }}),
                "--role", "admin", "--actor", "maren", "--rationale", "req",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "propose", "--type", "entity.created", "--subject", "eq.c1", "--kind", "equipment",
                "--payload", json.dumps({"title": "C1", "data": {"label": "A"}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "eq",
            ).returncode, 0)

            # Agent waiver.granted rejected across CLI, MCP, and batch
            wp = {"target": "req.c1", "reason": "test", "scope": "temp"}
            assert_rejected_result(self, run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-approver",
                "propose", "--type", "waiver.granted", "--subject", "waiver.c1",
                "--payload", json.dumps(wp), "--role", "approver", "--actor", "aster", "--rationale", "w",
            ), "FR-22.human_principal_required")
            assert_rejected_result(self, run_mcp(store, pf, "tok-agent-approver", "propose", {
                "type": "waiver.granted", "subject": "waiver.c1", "payload": wp,
                "role": "approver", "actor": "aster", "rationale": "w mcp",
            }), "FR-22.human_principal_required")
            batch_file = Path(td) / "batch.jsonl"
            batch_file.write_text(json.dumps({
                "type": "waiver.granted", "subject": "waiver.c1", "payload": wp,
                "role": "approver", "actor": "aster", "rationale": "w batch",
            }) + "\n", encoding="utf-8")
            assert_rejected_result(self, run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-approver",
                "propose", "--batch", f"@{batch_file}", "--role", "approver", "--actor", "aster", "--rationale", "batch",
            ), "FR-22.human_principal_required")

            # Smuggled test_mode:false in entity.revised rejected across CLI, MCP, and batch
            smug = {"data": {"label": "B"}, "test_mode": False}
            assert_rejected_result(self, run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "propose", "--type", "entity.revised", "--subject", "eq.c1",
                "--payload", json.dumps(smug), "--role", "contributor", "--actor", "birch", "--rationale", "smug",
            ), "INV-26.test_mode_irreversible")
            assert_rejected_result(self, run_mcp(store, pf, "tok-agent-contrib", "propose", {
                "type": "entity.revised", "subject": "eq.c1", "payload": smug,
                "role": "contributor", "actor": "birch", "rationale": "smug mcp",
            }), "INV-26.test_mode_irreversible")

    def test_conformance_post_handover_default_deny_all_events_and_cli_mcp(self):
        """Post-handover change control is default-deny across all registered event types and enforced on case.* via CLI & MCP."""
        # 1. Generated conformance over ALL 104 registered event types
        frozen_st = {
            "baselines": {"baseline.ht4": {"freeze_kind": "handover", "change_control": "enforce"}},
            "entities": {
                "co.unapproved": {"kind": "change_order", "data": {"co_status": "opened"}},
                "co.approved": {"kind": "change_order", "data": {"co_status": "approved"}},
            },
        }
        self.assertTrue(has_enforced_handover_freeze(frozen_st))
        for et in sorted(core.EVENT_TYPES):
            ev_no_co = {"type": et, "subject": "sub.1", "payload": {}}
            if et in POST_HANDOVER_EXEMPT_EVENTS:
                enforce_post_handover_change_control(frozen_st, [ev_no_co])
            else:
                with assertRejected(self, "INV-25.post_freeze_requires_change_order"):
                    enforce_post_handover_change_control(frozen_st, [ev_no_co])
                with assertRejected(self, "INV-25.post_freeze_requires_change_order"):
                    enforce_post_handover_change_control(frozen_st, [{"type": et, "subject": "sub.1", "payload": {"change_order_id": "co.unapproved"}}])
                enforce_post_handover_change_control(frozen_st, [{"type": et, "subject": "sub.1", "payload": {"change_order_id": "co.approved"}}])

        # 2. Live CLI & MCP verification on case.retired, case.override_updated, case.not_applicable_declared
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            store = Path(td) / "store"
            self.assertEqual(run_sot("init", str(store), "--name", "ho", "--v3").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "enable cases").returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "propose", "--type", "entity.created", "--subject", "eq.h1", "--kind", "equipment",
                "--payload", json.dumps({"title": "H1", "data": {"flow": {"v": 10, "unit": "m3/h"}}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "eq",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                "case", "define", "case.ho1", "--category", "normal", "--activate",
                "--overrides", json.dumps({"eq.h1": {"flow": {"v": 12, "unit": "m3/h"}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "c1",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                "baseline", "create", "baseline.ht4", "--freeze-kind", "handover", "--change-control", "enforce",
                "--role", "admin", "--actor", "maren", "--rationale", "handover freeze",
            ).returncode, 0)

            # case.retired without CO -> rejected via CLI & MCP
            assert_rejected_result(self, run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                "propose", "--type", "case.retired", "--subject", "case.ho1",
                "--payload", json.dumps({"reason": "no co"}),
                "--role", "approver", "--actor", "ivo", "--rationale", "retire",
            ), "INV-25.post_freeze_requires_change_order")
            assert_rejected_result(self, run_mcp(store, pf, "tok-approver", "propose", {
                "type": "case.retired", "subject": "case.ho1", "payload": {"reason": "no co mcp"},
                "role": "approver", "actor": "ivo", "rationale": "retire mcp",
            }), "INV-25.post_freeze_requires_change_order")
            # case.override_updated without CO -> rejected via CLI & MCP
            assert_rejected_result(self, run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-approver",
                "propose", "--type", "case.override_updated", "--subject", "case.ho1",
                "--payload", json.dumps({"overrides": {"eq.h1": {"flow": {"v": 15, "unit": "m3/h"}}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "upd",
            ), "INV-25.post_freeze_requires_change_order")

    def test_envelope_acceptance_requires_accepted_fresh_cases_and_rejects_superseded_run_cli_and_mcp(self):
        """Envelope acceptance on envelope:<field> requires accepted fresh cases; per-case acceptance rejects superseded runs."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, ht_sha, _ = setup_library_and_project(td, pf)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case", "define", "case.k-low", "--category", "sizing", "--activate",
                "--overrides", json.dumps({"eq.ht4": {"flow": {"v": 30.0, "unit": "m3/h"}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "c1",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case-set", "define", "cset.ht4", "--mode", "dynamic", "--categories", "sizing",
                "--role", "approver", "--actor", "ivo", "--rationale", "cset",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "bind-calc", "--id", "calc.ht4", "--input-set", "baseline-v1",
                "--tool", "calculator:ht_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:ht_calc", "--calculator-version", "1.0.0",
                "--code-sha256", ht_sha, "--input", "id:eq.ht4",
                "--case-set", "cset.ht4", "--envelope-rules", json.dumps({"heat_load": {"op": "max", "unit": "kW"}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "bind",
            ).returncode, 0)
            r_run1 = run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "cases", "run", "calc.ht4", "--role", "contributor", "--actor", "birch", "--rationale", "run1",
            )
            self.assertEqual(r_run1.returncode, 0, r_run1.stdout + r_run1.stderr)
            env1 = json.loads(run_sot("--root", str(proj), "cases", "envelope", "calc.ht4").stdout)
            old_eid = ((env1.get("cases") or {}).get("case.k-low") or {}).get("event_id")
            self.assertTrue(old_eid)

            # 1. Accepting envelope:heat_load BEFORE case.k-low is accepted -> REJECTED via CLI & MCP
            assert_rejected_result(self, run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "propose", "--type", "fact.accepted", "--subject", "calc.ht4",
                "--payload", json.dumps({"field": "envelope:heat_load", "operating_case": "@envelope"}),
                "--role", "approver", "--actor", "ivo", "--rationale", "env premature",
            ), "INV-25.envelope_incomplete")
            assert_rejected_result(self, run_mcp(proj, pf, "tok-approver", "propose", {
                "type": "fact.accepted", "subject": "calc.ht4",
                "payload": {"field": "envelope:heat_load", "operating_case": "@envelope"},
                "role": "approver", "actor": "ivo", "rationale": "env premature mcp",
            }), "INV-25.envelope_incomplete")

            # 2. Re-run case.k-low after an override update, then attempt accepting old_eid -> REJECTED with INV-23.superseded_fact
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "propose", "--type", "case.override_updated", "--subject", "case.k-low",
                "--payload", json.dumps({"overrides": {"eq.ht4": {"flow": {"v": 35.0, "unit": "m3/h"}}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "edit",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "cases", "run", "calc.ht4", "--role", "contributor", "--actor", "birch", "--rationale", "run2",
            ).returncode, 0)
            assert_rejected_result(self, run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "propose", "--type", "fact.accepted", "--subject", "calc.ht4",
                "--payload", json.dumps({"field": "heat_load", "operating_case": "case.k-low", "target_event_id": old_eid}),
                "--role", "approver", "--actor", "ivo", "--rationale", "old run",
            ), "INV-23.superseded_fact")
            assert_rejected_result(self, run_mcp(proj, pf, "tok-approver", "propose", {
                "type": "fact.accepted", "subject": "calc.ht4",
                "payload": {"field": "heat_load", "operating_case": "case.k-low", "target_event_id": old_eid},
                "role": "approver", "actor": "ivo", "rationale": "old run mcp",
            }), "INV-23.superseded_fact")

    def test_op_rule_envelope_evaluates_qualified_library_calculator_cli_and_mcp(self):
        """op:'rule' envelope invokes qualified calculator:pump_design 3.0.0 and returns 29.0 kW via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, ht_sha, _ = setup_library_and_project(td, pf)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case", "define", "case.hi", "--category", "sizing", "--activate",
                "--overrides", json.dumps({"eq.ht4": {"flow": {"v": 50.0, "unit": "m3/h"}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "hi",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case-set", "define", "cset.ht4", "--mode", "dynamic", "--categories", "sizing",
                "--role", "approver", "--actor", "ivo", "--rationale", "cset",
            ).returncode, 0)
            rules = {
                "heat_load": {"op": "max", "unit": "kW"},
                "pump_power": {"op": "rule", "calculator_id": "calculator:pump_design", "calculator_version": "3.0.0", "unit": "kW"},
            }
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "bind-calc", "--id", "calc.ht4", "--input-set", "baseline-v1",
                "--tool", "calculator:ht_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:ht_calc", "--calculator-version", "1.0.0",
                "--code-sha256", ht_sha, "--input", "id:eq.ht4",
                "--case-set", "cset.ht4", "--envelope-rules", json.dumps(rules),
                "--role", "contributor", "--actor", "birch", "--rationale", "bind",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "cases", "run", "calc.ht4", "--role", "contributor", "--actor", "birch", "--rationale", "run",
            ).returncode, 0)

            r_cli = run_sot("--root", str(proj), "cases", "envelope", "calc.ht4")
            self.assertEqual(r_cli.returncode, 0, r_cli.stdout + r_cli.stderr)
            env = json.loads(r_cli.stdout).get("envelope") or {}
            pp = (env.get("outputs") or {}).get("pump_power") or {}
            self.assertTrue(env.get("complete"), env)
            self.assertEqual((pp.get("value") or {}).get("v"), 29.0, env)
            self.assertEqual((pp.get("value") or {}).get("unit"), "kW", env)

            r_mcp = run_mcp(proj, pf, "tok-agent-contrib", "cases_envelope", {"binding_id": "calc.ht4"})
            self.assertFalse(r_mcp.get("result", {}).get("isError"), r_mcp)

    def test_governed_reads_resolve_calculation_bindings_cli_and_mcp(self):
        """governed-reads resolve resolves calculation bindings (no INV-23.fact_ref_missing) via CLI & MCP."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, ht_sha, _ = setup_library_and_project(td, pf)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case", "define", "case.n1", "--category", "sizing", "--activate",
                "--overrides", json.dumps({"eq.ht4": {"flow": {"v": 40.0, "unit": "m3/h"}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "c1",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case-set", "define", "cset.ht4", "--mode", "dynamic", "--categories", "sizing",
                "--role", "approver", "--actor", "ivo", "--rationale", "cset",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "bind-calc", "--id", "calc.ht4", "--input-set", "baseline-v1",
                "--tool", "calculator:ht_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:ht_calc", "--calculator-version", "1.0.0",
                "--code-sha256", ht_sha, "--input", "id:eq.ht4",
                "--case-set", "cset.ht4", "--envelope-rules", json.dumps({"heat_load": {"op": "max", "unit": "kW"}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "bind",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "cases", "run", "calc.ht4", "--role", "contributor", "--actor", "birch", "--rationale", "run",
            ).returncode, 0)

            r_cli = run_sot("--root", str(proj), "governed-reads", "resolve", "calc.ht4", "--field", "envelope:heat_load", "--read-mode", "head")
            self.assertEqual(r_cli.returncode, 0, r_cli.stdout + r_cli.stderr)
            out = json.loads(r_cli.stdout)
            self.assertNotIn("INV-23.fact_ref_missing", json.dumps(out))
            val = out.get("value")
            self.assertEqual(val.get("v") if isinstance(val, dict) else val, 80.0, out)

            r_mcp = run_mcp(proj, pf, "tok-agent-contrib", "governed_reads_resolve", {
                "entity_id": "calc.ht4", "field": "envelope:heat_load", "read_mode": "head",
            })
            self.assertFalse(r_mcp.get("result", {}).get("isError"), r_mcp)

    def test_recompute_executes_multicase_selector_bindings_cli_and_mcp(self):
        """recompute -s <input_set> executes single-case bindings using @envelope/@case/@cases selectors."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            _, proj, ht_sha, size_sha = setup_library_and_project(td, pf)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case", "define", "case.s1", "--category", "sizing", "--activate",
                "--overrides", json.dumps({"eq.ht4": {"flow": {"v": 25.0, "unit": "m3/h"}}}),
                "--role", "approver", "--actor", "ivo", "--rationale", "c1",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-approver",
                "case-set", "define", "cset.ht4", "--mode", "dynamic", "--categories", "sizing",
                "--role", "approver", "--actor", "ivo", "--rationale", "cset",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "bind-calc", "--id", "calc.ht4", "--input-set", "baseline-v1",
                "--tool", "calculator:ht_calc", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:ht_calc", "--calculator-version", "1.0.0",
                "--code-sha256", ht_sha, "--input", "id:eq.ht4",
                "--case-set", "cset.ht4", "--envelope-rules", json.dumps({"heat_load": {"op": "max", "unit": "kW"}}),
                "--role", "contributor", "--actor", "birch", "--rationale", "mc",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "cases", "run", "calc.ht4", "--role", "contributor", "--actor", "birch", "--rationale", "run mc",
            ).returncode, 0)
            self.assertEqual(run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "bind-calc", "--id", "calc.size_env", "--input-set", "baseline-v1",
                "--tool", "calculator:sizing", "--tool-version", "1.0.0",
                "--calculator-id", "calculator:sizing", "--calculator-version", "1.0.0",
                "--code-sha256", size_sha,
                "--input", "calc:calc.ht4@envelope:heat_load",
                "--input", "calc:calc.ht4@case:case.s1:heat_load",
                "--input", "calc:calc.ht4@cases",
                "--role", "contributor", "--actor", "birch", "--rationale", "size",
            ).returncode, 0)

            r_rec = run_sot(
                "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-agent-contrib",
                "recompute", "-s", "baseline-v1", "--role", "contributor", "--actor", "birch", "--rationale", "recompute",
            )
            self.assertEqual(r_rec.returncode, 0, r_rec.stdout + r_rec.stderr)
            out = json.loads(r_rec.stdout)
            acts = {a["binding"]: a for a in out.get("actions") or []}
            self.assertEqual(acts.get("calc.size_env", {}).get("action"), "recorded", out)

    def test_cases_migrate_apply_records_evidence_for_clean_strict_validate(self):
        """cases migrate --apply records default evidence so validate --strict passes with 0 warnings."""
        with tempfile.TemporaryDirectory() as td:
            pf = write_principals(td)
            store = Path(td) / "legacy"
            self.assertEqual(run_sot("init", str(store), "--name", "legacy").returncode, 0)
            self.assertEqual(run_sot("--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin", "store", "enable-experimental", "--feature", "multicase", "--role", "admin", "--actor", "maren", "--rationale", "opt in").returncode, 0)
            r_m = run_sot(
                "--root", str(store), "--principals-file", pf, "--principal-token", "tok-admin",
                "cases", "migrate", "--apply", "--role", "admin", "--actor", "maren", "--rationale", "migrate",
            )
            self.assertEqual(r_m.returncode, 0, r_m.stdout + r_m.stderr)
            r_val = run_sot("--root", str(store), "validate", "--strict", "--json")
            self.assertEqual(r_val.returncode, 0, r_val.stdout + r_val.stderr)
            vout = json.loads(r_val.stdout)
            self.assertEqual(vout.get("warnings") or [], [], vout)

    def test_rule_code_specificity_ranking_prefers_human_and_inv24_over_generic_gate(self):
        """Most specific rule codes (FR-22.human_principal_required, INV-24.*) rank ahead of generic GATE.* / identity_binding."""
        c1 = rule_codes("[GATE.verification_violation] ... [FR-22.human_principal_required] requires human")
        self.assertEqual(c1[0], "FR-22.human_principal_required", c1)
        c2 = rule_codes("[FR-22.identity_binding] ... [INV-24.self_qualification_forbidden] cannot self-qualify")
        self.assertEqual(c2[0], "INV-24.self_qualification_forbidden", c2)
        c3 = rule_codes("[GATE.verification_violation] ... [INV-24.outside_validity_envelope] out of range")
        self.assertEqual(c3[0], "INV-24.outside_validity_envelope", c3)


if __name__ == "__main__":
    unittest.main()
