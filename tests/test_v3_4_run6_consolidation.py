"""Blind Run 6 Consolidation tests (Parts A, B, C, D).

A. Single 7-stage gate pipeline with fixed stage order + generated test over every event type.
B. Governance by event family + generated family-consistency test + case_set.updated parity.
C. Pure-function envelope (N/A drop, existing bindings without envelope_rules, fresh completeness) & fact.accepted --operating-case.
D. Reference model + seeded random-sequence model-based test (220 sequences).
"""
import copy
import json
import os
import random
import tempfile
import unittest
from pathlib import Path

from sot_pkg import core
from sot_pkg.cases import compute_binding_envelope, effective_binding_membership_hash, resolve_case_set_members
from sot_pkg.cases_dag import execute_multicase_binding, multicase_binding_state
from sot_pkg.commit_gate import prepare_and_gate_events
from sot_pkg.core import SotError, clone_and_apply
from sot_pkg.gate_pipeline import PIPELINE_STAGES, run_gate_pipeline
from sot_pkg.gov_principals import clear_principal_context, set_principal_context
from sot_pkg.mcp_server import handle_mcp_message
from sot_pkg.signoff_registry import (
    EVENT_FAMILY_CLASSES,
    EVENT_FAMILY_OVERRIDES,
    SIGNOFF_REGISTRY,
    event_family,
)
from tests import test_v3_4_run4_fixes as h
import re
from tests.rejection_helpers import assertRejected, assert_rejected_result

def extract_rule_codes(text):
    return re.findall(r"\[([A-Z]+-\d+\.[A-Za-z0-9_]+|GATE\.[A-Za-z0-9_]+)\]", str(text or ""))


def _base_governed_state(*, test_mode=False):
    st = core.replay([])
    st["project"] = "proj.gate"
    st["governance_enabled"] = True
    st["test_mode"] = bool(test_mode)
    st["cases"] = {
        "migrated": True,
        "cases": {},
        "case_sets": {},
        "aliases": {},
        "na_dispositions": {},
    }
    st["reviews"] = {
        "rev.1": {"originator": "alice.orig", "checker": "bob.chk", "status": "checked"},
    }
    st["review_assumptions"] = {
        "assump.1": {"originator": "alice.orig", "review_id": "rev.1"},
    }
    st["calc_qual"] = {
        "migrated": True,
        "calculators": {
            "calc.q1": {
                "authors": ["alice.orig"],
                "versions": {
                    "1.0.0": {"author": "alice.orig", "status": "qualified"},
                },
            }
        },
    }
    return st


def _mk_ev(ev_type, *, subject="sub.1", actor="alice.orig", role="contributor", payload=None,
           principal_type=None, actor_assurance=None):
    ev = {
        "type": ev_type,
        "subject": subject,
        "actor": actor,
        "role": role,
        "rationale": f"test {ev_type}",
        "evidence": [{"kind": "statement", "ref": "test"}],
        "parents": [],
        "status": "Preliminary",
        "payload": copy.deepcopy(payload) if payload is not None else {},
    }
    if principal_type is not None:
        ev["principal_type"] = principal_type
    if actor_assurance is not None:
        ev["actor_assurance"] = actor_assurance
    return ev


class TestPartAGatePipeline(unittest.TestCase):
    def tearDown(self):
        clear_principal_context()

    def test_pipeline_stage_order_constant(self):
        self.assertEqual(
            PIPELINE_STAGES,
            (
                "identity_binding",
                "protected_keys",
                "event_family_authority",
                "separation_of_duties",
                "role_denial",
                "change_control",
                "domain_and_subject_validation",
            ),
        )

    def test_generated_every_event_type_stage_order(self):
        """For EVERY registered event type, verify Stage 1, 2, 3, 4, 5 fire in fixed order."""
        st_prod = _base_governed_state(test_mode=False)
        st_tm = _base_governed_state(test_mode=True)
        mdoc = {"v3_enabled": True}

        for et in sorted(core.EVENT_TYPES):
            entry = SIGNOFF_REGISTRY[et]
            cls = entry["class"]

            # Stage 1: identity/token binding mismatch -> FR-22.identity_binding
            set_principal_context(assurance="token_bound", **{
                "actor": "bot.agent",
                "role": "contributor",
                "principal_type": "agent",
                "token_id": "tok-bot",
            })
            ev_s1 = _mk_ev(et, actor="someone.else", role="contributor", payload={"test_mode": True})
            with assertRejected(self, "FR-22.identity_binding", msg=f"Stage 1 failed for {et}"):
                run_gate_pipeline(st_prod, [ev_s1], mdoc)

            # Stage 2: protected payload key 'test_mode' on every non-dedicated event -> INV-26.test_mode_irreversible
            if et not in ("store.test_mode_declared", "view.exported_external"):
                set_principal_context(assurance="token_bound", **{
                    "actor": "bot.agent",
                    "role": "contributor",
                    "principal_type": "agent",
                        "token_id": "tok-bot",
                })
                ev_s2 = _mk_ev(et, actor="bot.agent", role="contributor", payload={"test_mode": True})
                with assertRejected(self, "INV-26.test_mode_irreversible", msg=f"Stage 2 failed for {et}"):
                    run_gate_pipeline(st_prod, [ev_s2], mdoc)

            # Stage 3: event-family principal authority with test_mode resolved ONCE for every event type
            if cls in ("signoff", "human_only"):
                set_principal_context(assurance="token_bound", **{
                    "actor": "bot.agent",
                    "role": "admin",
                    "principal_type": "agent",
                        "token_id": "tok-bot-admin",
                })
                ev_s3 = _mk_ev(et, actor="bot.agent", role="admin", payload={})
                with assertRejected(
                    self,
                    "FR-22.human_principal_required",
                    "INV-26.test_mode_requires_human_admin",
                    "INV-26.external_export_requires_human",
                    msg=f"Stage 3 prod failed for {et}",
                ):
                    run_gate_pipeline(st_prod, [ev_s3], mdoc)

                # In test_mode: human_only STILL fails Stage 3; signoff PASSES Stage 3 (calculator.deprecated included!)
                if cls == "human_only":
                    with assertRejected(self, "FR-22.human_principal_required", msg=f"Stage 3 test_mode human_only failed for {et}"):
                        run_gate_pipeline(st_tm, [ev_s3], mdoc)
                else:
                    # Must NOT fail with FR-22.human_principal_required in test_mode
                    try:
                        run_gate_pipeline(st_tm, [ev_s3], mdoc)
                    except Exception as exc_tm:
                        self.assertNotIn(
                            "FR-22.human_principal_required",
                            extract_rule_codes(str(exc_tm)),
                            f"Stage 3 test_mode wrongly rejected signoff event {et} as non-human: {exc_tm}",
                        )

            # Stage 5: generic role denial for restricted signoff/human_only gates (human contributor)
            if cls in ("signoff", "human_only") and entry.get("gate") not in (None, "any_authorized"):
                set_principal_context(assurance="token_bound", **{
                    "actor": "bob.contrib",
                    "role": "contributor",
                    "principal_type": "human",
                        "token_id": "tok-bob",
                })
                ev_s5 = _mk_ev(et, subject="other.sub", actor="bob.contrib", role="contributor", payload={})
                with assertRejected(self, "FR-22.authority_role_denied", msg=f"Stage 5 role denial failed for {et}"):
                    run_gate_pipeline(st_prod, [ev_s5], mdoc)

        # Stage 4: separation of duties MUST fire BEFORE Stage 5 generic role denial
        sod_cases = [
            ("review.checked", "rev.1", "alice.orig", "contributor", "human", st_prod, {}, "FR-29.self_check_denied"),
            ("review.approved", "rev.1", "alice.orig", "contributor", "human", st_prod, {}, "FR-29.originator_approval_denied"),
            ("review.approved", "rev.1", "bob.chk", "contributor", "human", st_prod, {}, "FR-29.same_checker_and_approver"),
            ("review.assumption_dispositioned", "assump.1", "alice.orig", "contributor", "human", st_prod, {}, "FR-29.originator_assumption_denied"),
            ("calculator.qualified", "calc.q1", "alice.orig", "contributor", "human", st_prod, {"version": "1.0.0"}, "INV-24.self_qualification_forbidden"),
            ("calculator.deprecated", "calc.q1", "alice.orig", "contributor", "agent", st_tm, {"version": "1.0.0"}, "INV-24.self_deprecation_forbidden"),
        ]
        for et, subj, actor, role, ptype, st_use, payload, expected_code in sod_cases:
            set_principal_context(assurance="token_bound", **{
                "actor": actor,
                "role": role,
                "principal_type": ptype,
                "token_id": f"tok-{actor}",
            })
            ev = _mk_ev(et, subject=subj, actor=actor, role=role, payload=payload)
            with assertRejected(self, expected_code, msg=f"Stage 4 failed for {et}") as ctx4:
                run_gate_pipeline(st_use, [ev], mdoc)
            codes4 = extract_rule_codes(str(ctx4.exception))
            self.assertNotIn("FR-22.authority_role_denied", codes4, f"Stage 5 preempted Stage 4 for {et}")
            self.assertNotIn("FR-22.human_principal_required", codes4, f"Stage 3 preempted Stage 4 for {et}")


class TestPartBEventFamilyGovernance(unittest.TestCase):
    def test_generated_event_family_consistency(self):
        """Every event family shares one registry class unless whitelisted with a reason in EVENT_FAMILY_OVERRIDES."""
        all_events = set(core.EVENT_TYPES)
        self.assertEqual(set(SIGNOFF_REGISTRY.keys()), all_events, "SIGNOFF_REGISTRY must match core.EVENT_TYPES exactly")
        self.assertTrue(set(EVENT_FAMILY_OVERRIDES.keys()).issubset(all_events), "Stale override in EVENT_FAMILY_OVERRIDES")

        # Group every event type by family and verify consistency
        families = {}
        for et in sorted(all_events):
            fam = event_family(et)
            families.setdefault(fam, []).append(et)
            self.assertIn(fam, EVENT_FAMILY_CLASSES, f"Missing family '{fam}' in EVENT_FAMILY_CLASSES")

        for fam, members in sorted(families.items()):
            fam_cls = EVENT_FAMILY_CLASSES[fam]["class"]
            for et in members:
                reg_cls = SIGNOFF_REGISTRY[et]["class"]
                if reg_cls != fam_cls:
                    self.assertIn(et, EVENT_FAMILY_OVERRIDES, f"Unwhitelisted divergence in family '{fam}': {et} ({reg_cls} != {fam_cls})")
                    reason = str(EVENT_FAMILY_OVERRIDES[et].get("reason") or "").strip()
                    self.assertTrue(len(reason) >= 10, f"Override for {et} must include a non-empty reason")
                elif et in EVENT_FAMILY_OVERRIDES:
                    # Override with same class must still justify a distinct gate/role_code
                    reason = str(EVENT_FAMILY_OVERRIDES[et].get("reason") or "").strip()
                    self.assertTrue(len(reason) >= 10, f"Override for {et} must include a non-empty reason")

        # Specifically verify case_set.defined and case_set.updated share standard class
        self.assertEqual(SIGNOFF_REGISTRY["case_set.defined"]["class"], "standard")
        self.assertEqual(SIGNOFF_REGISTRY["case_set.updated"]["class"], "standard")

    def test_case_set_defined_and_updated_allow_agent_contributor_cli_and_mcp(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "proj"
            pf = h.write_principals(td)
            h.init_v3_store(self, proj, pf, with_cases=True)

            # Define two active cases as human admin
            for cid in ("case.a", "case.b"):
                h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                       "case", "define", cid, "--category", "operating", "--activate",
                       "--role", "admin", "--actor", "claire.admin", "--rationale", f"define {cid}")

            # Agent contributor defines case_set via CLI
            r_def = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                              "case-set", "define", "cset.agent", "--cases", "case.a",
                              "--role", "contributor", "--actor", "alder", "--rationale", "define set")
            self.assertEqual(r_def.returncode, 0, r_def.stdout + r_def.stderr)

            # Agent contributor updates case_set via CLI
            r_upd = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
                              "case-set", "update", "cset.agent", "--cases", "case.a,case.b",
                              "--role", "contributor", "--actor", "alder", "--rationale", "add case.b")
            self.assertEqual(r_upd.returncode, 0, r_upd.stdout + r_upd.stderr)

            # Agent contributor updates case_set via MCP
            is_err, parsed = h.mcp_call(
                proj,
                "case_set_update",
                {
                    "case_set_id": "cset.agent",
                    "cases": ["case.a"],
                    "role": "contributor",
                    "actor": "alder",
                    "rationale": "mcp keep case.a",
                },
                pfile=pf,
                token="tok-alder",
            )
            self.assertFalse(is_err, parsed)


def _make_historical_binding(proj, subject, rules):
    """Rewrite a test store's binding event as one recorded before explicit envelope rules were required."""
    log_path = Path(proj) / "events" / "events.jsonl"
    events = [json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    changed = False
    for ev in events:
        if ev.get("type") == "calc.bound" and ev.get("subject") == subject:
            ev["payload"]["envelope_rules"] = copy.deepcopy(rules)
            changed = True
    if not changed:
        raise AssertionError(f"binding event not found: {subject}")
    prev_hash = None
    for ev in events:
        ev["prev_hash"] = prev_hash
        ev.pop("hash", None)
        ev["hash"] = core.sha(ev)
        prev_hash = ev["hash"]
    log_path.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")


class TestPartCPureFunctionEnvelope(unittest.TestCase):
    def _setup_multicase(self, proj, pf, *, empty_rules=False):
        h.init_v3_store(self, proj, pf, with_cases=True)
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "propose", "--type", "entity.created", "--subject", "stream.feed", "--kind", "equipment",
               "--data", json.dumps({"rate": 10.0}),
               "--role", "admin", "--actor", "claire.admin", "--rationale", "feed")
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "governed-reads", "accept", "stream.feed", "--field", "rate",
               "--role", "admin", "--actor", "claire.admin", "--rationale", "accept feed")
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "propose", "--type", "input_set.defined", "--subject", "is.base",
               "--payload", json.dumps({"members": {"stream.feed": 1}}),
               "--rationale", "base", "--role", "admin", "--actor", "claire.admin")
        for cid, rate in (("case.a", 10.0), ("case.b", 25.0), ("case.c", 40.0)):
            h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                   "case", "define", cid, "--category", "operating", "--activate",
                   "--overrides", json.dumps({"stream.feed": {"rate": rate}}),
                   "--role", "admin", "--actor", "claire.admin", "--rationale", f"def {cid}")
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "case-set", "define", "cset.ops", "--cases", "case.a,case.b,case.c",
               "--role", "admin", "--actor", "claire.admin", "--rationale", "ops")
        calc_code = (
            "import json, sys\n"
            "inp = json.load(sys.stdin)\n"
            "r = float(list(inp['inputs'].values())[0]['data']['rate'])\n"
            "print(json.dumps({'duty': r * 2.0}))\n"
        )
        _, csha = h.write_calc_script(proj, "env_calc", calc_code)
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
               "calc-qual", "register", "calculator:env_calc", "--title", "Env Calc", "--role", "contributor", "--actor", "alder")
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-alder",
               "calc-qual", "publish", "calculator:env_calc", "--version", "1.0.0", "--code-sha256", csha,
               "--method-basis", "linear",
               "--validity-envelope", json.dumps({"rate": {"min": 0.0, "max": 100.0}}),
               "--reference-cases", json.dumps([{"id": "r1", "inputs": {"rate": 10.0}, "expected": {"duty": 20.0}, "passed": True}]),
               "--role", "contributor", "--actor", "alder")
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "calc-qual", "qualify", "calculator:env_calc", "--version", "1.0.0",
               "--role", "qualifier", "--actor", "claire.admin")
        rules = {"duty": {"op": "max"}}
        h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
               "bind-calc", "--id", "calc.env", "--input-set", "is.base", "--case-set", "cset.ops",
               "--tool", "env_calc", "--tool-version", "1.0.0", "--calculator-id", "calculator:env_calc", "--calculator-version", "1.0.0",
               "--code-sha256", csha, "--input", "stream.feed",
               "--envelope-rules", json.dumps(rules),
               "--purpose", "env test", "--role", "admin", "--actor", "claire.admin", "--rationale", "bind")
        if empty_rules:
            _make_historical_binding(proj, "calc.env", {})

    def test_na_drops_case_and_preserves_other_outputs_including_empty_rules(self):
        for empty_rules in (False, True):
            with self.subTest(empty_rules=empty_rules), tempfile.TemporaryDirectory() as td:
                proj = Path(td) / "proj"
                pf = h.write_principals(td)
                self._setup_multicase(proj, pf, empty_rules=empty_rules)

                r1 = h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "cases", "run", "calc.env", "--role", "admin", "--actor", "claire.admin", "--rationale", "run1")
                self.assertIn("duty", r1["envelope"]["outputs"])
                if empty_rules:
                    out1 = r1["envelope"]["outputs"]["duty"]
                    self.assertFalse(r1["envelope"]["complete"])
                    self.assertIsNone(out1["aggregate"])
                    self.assertIsNone(out1["value"])
                    self.assertEqual(out1["reason"], "no_envelope_rule")
                    self.assertEqual(out1["per_case_values"], {"case.a": 20.0, "case.b": 50.0, "case.c": 80.0})
                else:
                    self.assertTrue(r1["envelope"]["complete"])
                    self.assertEqual(r1["envelope"]["outputs"]["duty"]["value"], 80.0)
                    self.assertEqual(r1["envelope"]["outputs"]["duty"]["governing_cases"], ["case.c"])

                # Declare case.c N/A and recompute (0 cases executed, membership refreshed)
                h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                       "case", "mark-na", "calc.env", "case.c", "--reason", "not applicable",
                       "--role", "admin", "--actor", "claire.admin", "--rationale", "na c")
                r2 = h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                            "cases", "run", "calc.env", "--role", "admin", "--actor", "claire.admin", "--rationale", "recompute")
                self.assertEqual(r2["executed"], [])
                self.assertEqual(sorted(r2["skipped_fresh"]), ["case.a", "case.b"])
                env = r2["envelope"]
                self.assertIn("duty", env["outputs"], "outputs must not collapse to {} after N/A recompute")
                if empty_rules:
                    out2 = env["outputs"]["duty"]
                    self.assertFalse(env["complete"])
                    self.assertIsNone(out2["aggregate"])
                    self.assertIsNone(out2["value"])
                    self.assertEqual(out2["reason"], "no_envelope_rule")
                    self.assertEqual(out2["per_case_values"], {"case.a": 20.0, "case.b": 50.0})
                    self.assertEqual(out2["governing_cases"], [])
                else:
                    self.assertTrue(env["complete"])
                    self.assertEqual(env["outputs"]["duty"]["value"], 50.0)
                    self.assertEqual(env["outputs"]["duty"]["governing_cases"], ["case.b"])
                self.assertEqual(env["na_cases"], ["case.c"])

    def test_fact_accepted_operating_case_rejects_unknown_na_retired_and_unrun(self):
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "proj"
            pf = h.write_principals(td)
            self._setup_multicase(proj, pf, empty_rules=False)

            # Define an extra case NOT in cset.ops
            h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                   "case", "define", "case.outside", "--category", "operating", "--activate",
                   "--role", "admin", "--actor", "claire.admin", "--rationale", "outside")

            # 1. Unrun case in cset.ops -> INV-25.envelope_incomplete
            r_unrun = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                                "governed-reads", "accept", "calc.env", "--field", "duty", "--operating-case", "case.a",
                                "--role", "admin", "--actor", "claire.admin", "--rationale", "accept unrun")
            assert_rejected_result(self, r_unrun, "INV-25.envelope_incomplete")

            # 2. Case not in case_set -> INV-25.unknown_case
            r_out = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                              "governed-reads", "accept", "calc.env", "--field", "duty", "--operating-case", "case.outside",
                              "--role", "admin", "--actor", "claire.admin", "--rationale", "accept outside")
            assert_rejected_result(self, r_out, "INV-25.unknown_case")

            # Run all cases, then N/A case.b and retire case.c
            h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                   "cases", "run", "calc.env", "--role", "admin", "--actor", "claire.admin", "--rationale", "run all")
            h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                   "case", "mark-na", "calc.env", "case.b", "--reason", "na",
                   "--role", "admin", "--actor", "claire.admin", "--rationale", "na b")
            h.jrun(self, "--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                   "case", "retire", "case.c", "--reason", "retired",
                   "--role", "admin", "--actor", "claire.admin", "--rationale", "retire c")

            # 3. N/A case -> INV-25.unknown_case
            r_na = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                             "governed-reads", "accept", "calc.env", "--field", "duty", "--operating-case", "case.b",
                             "--role", "admin", "--actor", "claire.admin", "--rationale", "accept na")
            assert_rejected_result(self, r_na, "INV-25.unknown_case")

            # 4. Retired case -> INV-25.unknown_case
            r_ret = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                              "governed-reads", "accept", "calc.env", "--field", "duty", "--operating-case", "case.c",
                              "--role", "admin", "--actor", "claire.admin", "--rationale", "accept retired")
            assert_rejected_result(self, r_ret, "INV-25.unknown_case")

            # 5. Active, applicable, run case -> succeeds
            r_ok = h.run_sot("--root", str(proj), "--principals-file", pf, "--principal-token", "tok-admin",
                             "governed-reads", "accept", "calc.env", "--field", "duty", "--operating-case", "case.a",
                             "--role", "admin", "--actor", "claire.admin", "--rationale", "accept a")
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)


class _MulticaseReferenceModel:
    """Small pure-Python reference model of case-set / per-case-run / acceptance / envelope semantics."""

    def __init__(self, base_rate=10.0):
        self.base_rate = float(base_rate)
        self.cases = {}          # cid -> {"active": bool, "rate": float}
        self.cset = []           # explicit case_set members
        self.na = set()          # N/A cases on binding
        self.runs = {}           # cid -> {"rate": float, "duty": float, "event_id": str}
        self.accepted_run_eid = {}   # cid -> accepted run event_id
        self.last_case_acc_eid = {}  # cid -> last fact.accepted event_id
        self.last_env_acc_eid = None # last envelope fact.accepted event_id
        self.last_mhash = None

    def active_members(self):
        return sorted(c for c in self.cset if c in self.cases and self.cases[c]["active"])

    def applicable_members(self):
        return [c for c in self.active_members() if c not in self.na]

    def current_mhash(self):
        return core.sha({"case_set": "cset.ops", "participating_members": self.applicable_members()})

    def case_freshness(self):
        out = {}
        for c in self.active_members():
            if c in self.na:
                out[c] = "na"
            elif c not in self.runs:
                out[c] = "missing"
            elif self.runs[c]["rate"] != self.cases[c]["rate"]:
                out[c] = "stale"
            else:
                out[c] = "fresh"
        return out

    def expected_envelope(self):
        app = self.applicable_members()
        cf = self.case_freshness()
        participating = [c for c in app if c in self.runs]
        missing = [c for c in app if c not in self.runs]
        stale = [c for c in app if cf.get(c) == "stale"]
        na_list = [c for c in self.active_members() if c in self.na]
        m_stale = bool(self.last_mhash and self.last_mhash != self.current_mhash())
        complete = bool(self.active_members() and not m_stale and not missing and not stale and len(participating) > 0)
        if participating:
            max_duty = max(self.runs[c]["duty"] for c in participating)
            gov = sorted(c for c in participating if abs(self.runs[c]["duty"] - max_duty) <= 1e-9 * max(abs(max_duty), 1.0))
        else:
            max_duty, gov = None, []
        return {
            "participating": participating,
            "missing": missing,
            "stale": stale,
            "na": na_list,
            "membership_stale": m_stale,
            "complete": complete,
            "duty": max_duty,
            "gov": gov,
        }

    def can_accept_case(self, cid):
        return cid in self.applicable_members() and cid in self.runs

    def can_accept_envelope(self):
        env = self.expected_envelope()
        return env["complete"] and all(
            c in self.runs and self.accepted_run_eid.get(c) == self.runs[c]["event_id"]
            for c in env["participating"]
        )


class TestPartDModelBasedMulticase(unittest.TestCase):
    def tearDown(self):
        clear_principal_context()

    def _init_inproc_state(self, calcs_dir):
        cpath = Path(calcs_dir) / "mcalc.py"
        cpath.write_text(
            "import json, sys\n"
            "inp = json.load(sys.stdin)\n"
            "r = float(list(inp['inputs'].values())[0]['data']['rate'])\n"
            "json.dump({'duty': r * 2.0, 'npsh': {'v': 100.0 - r, 'unit': 'm'}}, sys.stdout)\n",
            encoding="utf-8",
        )
        st = core.replay([])
        st["project"] = "proj.mbt"
        st["governance_enabled"] = False
        set_principal_context(assurance="token_bound", **{
            "actor": "claire.admin",
            "role": "admin",
            "principal_type": "human",
            "token_id": "tok-admin",
        })
        mdoc = {"v3_enabled": True}
        init_evs = [
            _mk_ev("governed_reads.migrated", subject="proj.mbt", actor="claire.admin", role="admin",
                   payload={"mode": "init"}),
            _mk_ev("store.experimental_enabled", subject="proj.mbt", actor="claire.admin", role="admin",
                   payload={"feature": "multicase", "enabled": True}),
            _mk_ev("cases.migrated", subject="proj.mbt", actor="claire.admin", role="admin",
                   payload={"mode": "init"}),
            _mk_ev("entity.created", subject="stream.feed", actor="claire.admin", role="admin",
                   payload={"kind": "equipment", "title": "Feed", "data": {"rate": 10.0}}),
            _mk_ev("fact.accepted", subject="stream.feed", actor="claire.admin", role="admin",
                   payload={"field": "rate"}),
            _mk_ev("input_set.defined", subject="is.base", actor="claire.admin", role="admin",
                   payload={"kind": "baseline", "members": {"stream.feed": 1}}),
            _mk_ev("case.defined", subject="case.0", actor="claire.admin", role="admin",
                   payload={"category": "operating", "lifecycle_state": "active", "overrides": {"stream.feed": {"rate": 10.0}}}),
            _mk_ev("case.defined", subject="case.1", actor="claire.admin", role="admin",
                   payload={"category": "operating", "lifecycle_state": "active", "overrides": {"stream.feed": {"rate": 20.0}}}),
            _mk_ev("case_set.defined", subject="cset.ops", actor="claire.admin", role="admin",
                   payload={"mode": "explicit", "case_ids": ["case.0", "case.1"], "rationale": "initial explicit set"}),
            {**_mk_ev("calc.bound", subject="calc.m", actor="claire.admin", role="admin",
                   payload={
                       "binding_id": "calc.m",
                       "input_set": "is.base",
                       "case_set": "cset.ops",
                       "engine": {"name": "mcalc", "version": "1.0.0"},
                       "inputs": ["stream.feed"],
                       "envelope_rules": {"duty": {"op": "max"}},
                       "purpose": "model-based test",
                   }), "input_set": "is.base"},
        ]
        for _ev in init_evs:
            _, st = run_gate_pipeline(st, [_ev], mdoc)
        return st, mdoc

    def test_seeded_220_random_sequences_match_reference_model(self):
        rng = random.Random(20270101)
        old_root = core.ROOT
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "proj"
            (proj / "calcs").mkdir(parents=True, exist_ok=True)
            (proj / "manifest.json").write_text(json.dumps({"v3_enabled": True, "default_input_set": "is.base"}), encoding="utf-8")
            core.ROOT = str(proj)
            try:
                base_st, mdoc = self._init_inproc_state(proj / "calcs")

                def _commit(st, ev):
                    sealed, new_st = run_gate_pipeline(st, [ev], mdoc)
                    return sealed[0], new_st

                for seq_idx in range(220):
                    st = copy.deepcopy(base_st)
                    model = _MulticaseReferenceModel(base_rate=10.0)
                    model.cases["case.0"] = {"active": True, "rate": 10.0}
                    model.cases["case.1"] = {"active": True, "rate": 20.0}
                    model.cset = ["case.0", "case.1"]
                    next_cid = 2

                    bad_rules = [{}, {"duty": {}, "npsh": {"op": "min"}}, {"duty": {"op": "max"}, "npsh": None}, {"duty": ""}][seq_idx % 4]
                    bad = _mk_ev("calc.bound", subject=f"calc.bad.{seq_idx}", actor="claire.admin", role="admin",
                                 payload={
                                     "input_set": "is.base", "case_set": "cset.ops",
                                     "engine": {"name": "mcalc", "version": "1.0.0"}, "inputs": ["stream.feed"],
                                     "output_contract": {"duty": {"dimension": "dimensionless"}, "npsh": {"unit": "m"}},
                                     "envelope_rules": bad_rules,
                                 })
                    bad["input_set"] = "is.base"
                    with assertRejected(self, "INV-25.envelope_rule_required", msg=f"seq={seq_idx}") as rejected:
                        _commit(st, bad)
                    expected_missing = [["duty", "npsh"], ["duty"], ["npsh"], ["duty"]][seq_idx % 4]
                    self.assertIn("missing fields: " + ", ".join(expected_missing), str(rejected.exception))

                    ops = ["define", "add", "remove", "retire", "na", "edit_override", "run", "accept", "recompute"]
                    for step in range(10):
                        op = rng.choice(ops)
                        if op == "define" and next_cid < 6:
                            cid = f"case.{next_cid}"
                            next_cid += 1
                            rate = float(rng.choice([5, 15, 25, 35, 45]))
                            _, st = _commit(st, _mk_ev(
                                "case.defined", subject=cid, actor="claire.admin", role="admin",
                                payload={"category": "operating", "lifecycle_state": "active",
                                         "overrides": {"stream.feed": {"rate": rate}}},
                            ))
                            model.cases[cid] = {"active": True, "rate": rate}

                        elif op == "add":
                            cands = [c for c in model.cases if c not in model.cset and model.cases[c]["active"]]
                            if cands:
                                cid = rng.choice(cands)
                                new_list = sorted(set([c for c in model.cset if model.cases[c]["active"]] + [cid]))
                                _, st = _commit(st, _mk_ev(
                                    "case_set.updated", subject="cset.ops", actor="claire.admin", role="admin",
                                    payload={"mode": "explicit", "case_ids": new_list, "rationale": "update explicit set"},
                                ))
                                model.cset = new_list

                        elif op == "remove":
                            if len(model.cset) > 1:
                                cid = rng.choice(model.cset)
                                new_list = [c for c in model.cset if c != cid and model.cases[c]["active"]]
                                _, st = _commit(st, _mk_ev(
                                    "case_set.updated", subject="cset.ops", actor="claire.admin", role="admin",
                                    payload={"mode": "explicit", "case_ids": new_list, "rationale": "update explicit set"},
                                ))
                                model.cset = new_list

                        elif op == "retire":
                            cands = [c for c, v in model.cases.items() if v["active"]]
                            if len(cands) > 1:
                                cid = rng.choice(cands)
                                _, st = _commit(st, _mk_ev(
                                    "case.retired", subject=cid, actor="claire.admin", role="admin",
                                    payload={"reason": "retire"},
                                ))
                                model.cases[cid]["active"] = False

                        elif op == "na":
                            cands = [c for c in model.applicable_members()]
                            if cands:
                                cid = rng.choice(cands)
                                _, st = _commit(st, _mk_ev(
                                    "case.not_applicable_declared", subject="calc.m", actor="claire.admin", role="admin",
                                    payload={"case_id": cid, "reason": "na"},
                                ))
                                model.na.add(cid)

                        elif op == "edit_override":
                            cands = [c for c, v in model.cases.items() if v["active"]]
                            if cands:
                                cid = rng.choice(cands)
                                new_rate = float(rng.choice([12, 18, 28, 38, 48]))
                                _, st = _commit(st, _mk_ev(
                                    "case.override_updated", subject=cid, actor="claire.admin", role="admin",
                                    payload={"overrides": {"stream.feed": {"rate": new_rate}}},
                                ))
                                model.cases[cid]["rate"] = new_rate

                        elif op in ("run", "recompute"):
                            b = st["bindings"]["calc.m"]
                            only = None
                            if op == "run" and model.applicable_members() and rng.random() < 0.5:
                                only = [rng.choice(model.applicable_members())]
                            runs, skipped = execute_multicase_binding(st, b, only_cases=only)

                            # Verify executed vs skipped_fresh counts against model
                            cf = model.case_freshness()
                            if only:
                                exp_exec = sorted(c for c in only if c in model.applicable_members())
                                exp_skip = []
                            else:
                                exp_exec = sorted(c for c in model.applicable_members() if cf.get(c) in ("missing", "stale"))
                                exp_skip = sorted(c for c in model.applicable_members() if cf.get(c) == "fresh")
                            self.assertEqual(sorted(r["case_id"] for r in runs), exp_exec, f"seq={seq_idx} step={step}")
                            self.assertEqual(sorted(skipped), exp_skip, f"seq={seq_idx} step={step}")

                            mhash = effective_binding_membership_hash(st, b)
                            if runs or (model.last_mhash and model.last_mhash != model.current_mhash()):
                                ev_rec, st = _commit(st, _mk_ev(
                                    "calc.case_run_recorded", subject="calc.m", actor="claire.admin", role="admin",
                                    payload={"runs": runs, "membership_hash": mhash},
                                ))
                                for r in runs:
                                    cid = r["case_id"]
                                    model.runs[cid] = {
                                        "rate": model.cases[cid]["rate"],
                                        "duty": model.cases[cid]["rate"] * 2.0,
                                        "event_id": ev_rec["event_id"],
                                    }
                                model.last_mhash = model.current_mhash()

                        elif op == "accept":
                            # Test both per-case acceptance and envelope acceptance validity
                            probe_cid = rng.choice(list(model.cases.keys()))
                            ca_payload = {"field": "duty", "operating_case": probe_cid}
                            if probe_cid in model.last_case_acc_eid:
                                ca_payload["supersedes_event_id"] = model.last_case_acc_eid[probe_cid]
                            ev_ca = _mk_ev(
                                "fact.accepted", subject="calc.m", actor="claire.admin", role="admin",
                                payload=ca_payload,
                            )
                            if model.can_accept_case(probe_cid):
                                acc_ev, st = _commit(st, ev_ca)
                                model.accepted_run_eid[probe_cid] = model.runs[probe_cid]["event_id"]
                                model.last_case_acc_eid[probe_cid] = acc_ev["event_id"]
                            else:
                                with assertRejected(self, "INV-25.unknown_case", "INV-25.envelope_incomplete",
                                                    msg=f"seq={seq_idx} step={step} should reject case accept {probe_cid}"):
                                    _commit(st, ev_ca)

                            env_payload = {"field": "envelope"}
                            if model.last_env_acc_eid:
                                env_payload["supersedes_event_id"] = model.last_env_acc_eid
                            ev_env = _mk_ev(
                                "fact.accepted", subject="calc.m", actor="claire.admin", role="admin",
                                payload=env_payload,
                            )
                            if model.can_accept_envelope():
                                env_acc_ev, st = _commit(st, ev_env)
                                model.last_env_acc_eid = env_acc_ev["event_id"]
                            else:
                                with assertRejected(self, "INV-25.envelope_incomplete",
                                                    msg=f"seq={seq_idx} step={step} should reject envelope accept"):
                                    _commit(st, ev_env)

                        # Assert product state matches reference model after EVERY step
                        b = st["bindings"]["calc.m"]
                        mst = multicase_binding_state(st, b)
                        env = mst["envelope"]
                        exp = model.expected_envelope()

                        self.assertEqual(env["participating_cases"], exp["participating"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(env["missing_cases"], exp["missing"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(env["stale_cases"], exp["stale"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(env["na_cases"], exp["na"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(env["membership_stale"], exp["membership_stale"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(env["complete"], exp["complete"], f"seq={seq_idx} step={step} op={op}")
                        duty_out = env["outputs"]["duty"]
                        self.assertEqual(duty_out["value"], exp["duty"], f"seq={seq_idx} step={step} op={op}")
                        self.assertEqual(duty_out["governing_cases"], exp["gov"], f"seq={seq_idx} step={step} op={op}")

                        # Alternate between legacy and migrated bindings without explicit rules,
                        # and new bindings that explicitly aggregate a minimum-governed quantity.
                        ctx = f"seq={seq_idx} step={step} op={op}"
                        variant = copy.deepcopy(b)
                        mode = seq_idx % 4
                        variant["output_contract"] = {
                            "duty": {"dimension": "dimensionless"},
                            "npsh": {"unit": "m"},
                        }
                        if mode == 0:
                            variant["envelope_rules"] = {}
                            unruled = ["duty", "npsh"]
                        elif mode == 1:
                            variant["envelope_rules"] = {"duty": {"op": "max"}, "npsh": {}}
                            unruled = ["npsh"]
                        elif mode == 2:
                            variant["cases_migration"] = {"legacy_binding_ids": []}
                            variant["envelope_rule_gap"] = {"status": "open", "reason": "no_envelope_rule", "fields": ["duty", "npsh"]}
                            variant["envelope_rules"] = {}
                            unruled = ["duty", "npsh"]
                        else:
                            variant["envelope_rules"] = {"duty": {"op": "max"}, "npsh": {"op": "min", "unit": "m"}}
                            unruled = []
                        before = copy.deepcopy(variant)
                        venv = compute_binding_envelope(st, variant, case_freshness=model.case_freshness())
                        self.assertEqual(variant, before, ctx)
                        self.assertEqual(sorted(venv["outputs"]), ["duty", "npsh"], ctx)
                        for field in unruled:
                            fo = venv["outputs"][field]
                            self.assertIn("aggregate", fo, ctx)
                            self.assertIsNone(fo["aggregate"], ctx)
                            self.assertIsNone(fo["value"], ctx)
                            self.assertEqual(fo["reason"], "no_envelope_rule", ctx)
                            expected_values = {
                                c: (model.runs[c]["duty"] if field == "duty" else {"v": 100.0 - model.runs[c]["rate"], "unit": "m"})
                                for c in exp["participating"]
                            }
                            self.assertEqual(fo["per_case_values"], expected_values, ctx)
                            self.assertEqual(fo["governing_cases"], [], ctx)
                        self.assertEqual(venv["complete"], bool(exp["complete"] and not unruled), ctx)
                        if mode in (1, 3):
                            self.assertEqual(venv["outputs"]["duty"]["value"], exp["duty"], ctx)
                        if mode == 3 and exp["participating"]:
                            expected_npsh = min(100.0 - model.runs[c]["rate"] for c in exp["participating"])
                            self.assertEqual(venv["outputs"]["npsh"]["value"]["v"], expected_npsh, ctx)
            finally:
                core.ROOT = old_root


    def test_regression_whole_envelope_acceptance_honors_output_field_acceptances(self):
        """Regression for model-test bug #1: whole-envelope acceptance recognizes per-case output-field acceptances."""
        old_root = core.ROOT
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "proj"
            (proj / "calcs").mkdir(parents=True, exist_ok=True)
            (proj / "manifest.json").write_text(json.dumps({"v3_enabled": True, "default_input_set": "is.base"}), encoding="utf-8")
            core.ROOT = str(proj)
            try:
                st, mdoc = self._init_inproc_state(proj / "calcs")
                b = st["bindings"]["calc.m"]
                runs, _ = execute_multicase_binding(st, b)
                _, st = run_gate_pipeline(st, [_mk_ev(
                    "calc.case_run_recorded", subject="calc.m", actor="claire.admin", role="admin",
                    payload={"runs": runs, "membership_hash": effective_binding_membership_hash(st, b)},
                )], mdoc)
                # Accept per-case output field by name ('duty', not literally 'result')
                for cid in ("case.0", "case.1"):
                    _, st = run_gate_pipeline(st, [_mk_ev(
                        "fact.accepted", subject="calc.m", actor="claire.admin", role="admin",
                        payload={"field": "duty", "operating_case": cid},
                    )], mdoc)
                # Whole-envelope acceptance must succeed
                env_acc, st = run_gate_pipeline(st, [_mk_ev(
                    "fact.accepted", subject="calc.m", actor="claire.admin", role="admin",
                    payload={"field": "envelope"},
                )], mdoc)
                # Editing case.0 override and re-running invalidates old acceptance until re-accepted
                _, st = run_gate_pipeline(st, [_mk_ev(
                    "case.override_updated", subject="case.0", actor="claire.admin", role="admin",
                    payload={"overrides": {"stream.feed": {"rate": 55.0}}},
                )], mdoc)
                b2 = st["bindings"]["calc.m"]
                runs2, _ = execute_multicase_binding(st, b2)
                self.assertEqual([r["case_id"] for r in runs2], ["case.0"])
                _, st = run_gate_pipeline(st, [_mk_ev(
                    "calc.case_run_recorded", subject="calc.m", actor="claire.admin", role="admin",
                    payload={"runs": runs2, "membership_hash": effective_binding_membership_hash(st, b2)},
                )], mdoc)
                with assertRejected(self, "INV-25.envelope_incomplete"):
                    run_gate_pipeline(st, [_mk_ev(
                        "fact.accepted", subject="calc.m", actor="claire.admin", role="admin",
                        payload={"field": "envelope", "supersedes_event_id": env_acc[0]["event_id"]},
                    )], mdoc)
            finally:
                core.ROOT = old_root

    def test_regression_gr_mode_cache_invalidated_on_new_case_defined(self):
        """Regression for model-test bug #2: defining a new case after _gr_mode_cache is warm validates cleanly."""
        old_root = core.ROOT
        with tempfile.TemporaryDirectory() as td:
            proj = Path(td) / "proj"
            (proj / "calcs").mkdir(parents=True, exist_ok=True)
            (proj / "manifest.json").write_text(json.dumps({"v3_enabled": True, "default_input_set": "is.base"}), encoding="utf-8")
            core.ROOT = str(proj)
            try:
                st, mdoc = self._init_inproc_state(proj / "calcs")
                # Warm _gr_mode_cache on base state via multicase_binding_state
                _ = multicase_binding_state(st, st["bindings"]["calc.m"])
                self.assertIn("_gr_mode_cache", st)
                # Define a new active case: clone_and_apply must not trip INV-25.unknown_case from stale cache
                _, st2 = run_gate_pipeline(st, [_mk_ev(
                    "case.defined", subject="case.new", actor="claire.admin", role="admin",
                    payload={"category": "operating", "lifecycle_state": "active",
                             "overrides": {"stream.feed": {"rate": 33.0}}},
                )], mdoc)
                from sot_pkg.cases import ensure_cases_state
                self.assertIn("case.new", ensure_cases_state(st2)["cases"])
            finally:
                core.ROOT = old_root

if __name__ == "__main__":
    unittest.main()
