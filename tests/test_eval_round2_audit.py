
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EVAL = REPO / "eval" / "store-vs-docs" / "round2"


import os as _rh_os, sys as _rh_sys
if _rh_os.path.dirname(_rh_os.path.abspath(__file__)) not in _rh_sys.path:
    _rh_sys.path.insert(0, _rh_os.path.dirname(_rh_os.path.abspath(__file__)))
from rejection_helpers import assertRejected, assert_rejected_result  # noqa: E402

def load_scorer():
    sys.path.insert(0, str(EVAL))
    spec = importlib.util.spec_from_file_location("eval_round2_score", EVAL / "score_results.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestRound2Audit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.scorer = load_scorer()

    def tearDown(self):
        self.tmp.cleanup()

    def sandbox(self, arm="docs"):
        p = subprocess.run(
            [sys.executable, str(EVAL / "setup_sandbox.py"), "--arm", arm,
             "--run-id", "test-" + arm, "--base-tmp", str(self.base)],
            capture_output=True, text=True, check=True,
        )
        return Path(json.loads(p.stdout)["sandbox"])

    def run_logged(self, sb, *args, input=None):
        return subprocess.run(
            [sys.executable, str(sb / "run_cmd.py"), *args],
            cwd=sb, input=input, capture_output=True, text=True,
        )

    def submit(self, sb, citations=None):
        data = json.dumps({"answers": [{"id": "Q01", "answer": "test", "citations": citations or []}]})
        return self.run_logged(sb, "--save-answers", input=data)

    def test_logged_reads_and_submission_are_valid(self):
        sb = self.sandbox()
        read = self.run_logged(sb, "--read", "questions.json", "wave_tasks.json", "docs")
        self.assertEqual(read.returncode, 0, read.stderr)
        self.assertIn("===== docs/", read.stdout)
        grep = self.run_logged(sb, "--", "grep -l TRANSMITTAL docs/*")
        self.assertEqual(grep.returncode, 0, grep.stderr)
        self.assertEqual(self.submit(sb).returncode, 0)
        audit = self.scorer.protocol_checks(sb)
        self.assertEqual(audit["protocol_violations"], [])
        self.assertTrue(audit["cost_valid"])
        entries = [json.loads(l) for l in (sb / "audit.jsonl").read_text().splitlines()]
        self.assertEqual(entries[0]["stdout_bytes"], len(read.stdout.encode()))
        self.assertIn("questions.json", entries[0]["files_accessed"])
        self.assertTrue(any(f.startswith("docs/") for f in entries[1]["files_accessed"]))

    def test_direct_reads_before_and_after_logged_commands_are_flagged(self):
        sb = self.sandbox()
        docs = sorted((sb / "docs").glob("*.txt"))
        docs[0].read_text()
        self.run_logged(sb, "--read", "questions.json", "wave_tasks.json", "docs")
        docs[1].read_text()
        self.run_logged(sb, "--read", "questions.json")
        docs[2].read_text()
        self.submit(sb)
        docs[3].read_text()

        audit = self.scorer.protocol_checks(sb)
        v = next(x for x in audit["protocol_violations"] if x["code"] == "unlogged_file_access")
        self.assertEqual(set(v["paths"]), {"docs/" + d.name for d in docs[:4]})
        self.assertFalse(audit["cost_valid"])
        # Scoring is repeatable and does not clear earlier evidence.
        self.assertEqual(self.scorer.protocol_checks(sb), audit)

    def test_store_commands_are_tracked_and_direct_store_read_flagged(self):
        sb = self.sandbox("store")
        self.run_logged(sb, "--read", "questions.json", "wave_tasks.json")
        p = self.run_logged(sb, "--", "python3", "sot.py", "--root", "store",
                            "query", "--kind", "entity", "--summary", "--compact")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.submit(sb).returncode, 0)
        audit = self.scorer.protocol_checks(sb)
        self.assertEqual(audit["protocol_violations"], [])

        (sb / "store" / "entities" / "pipe.offshore_trunk.json").read_text()
        audit = self.scorer.protocol_checks(sb)
        self.assertIn("unlogged_file_access", [v["code"] for v in audit["protocol_violations"]])

    def test_missing_reads_escape_and_strict_scoring(self):
        sb = self.sandbox()
        denied = self.run_logged(sb, "--read", str(REPO / "README.md"))
        assert_rejected_result(self, denied, "GATE.sandbox_path_escape")
        (sb / "answers.json").write_text(json.dumps({"answers": []}))
        grades = self.base / "grades.json"
        grades.write_text(json.dumps({"submissions": {"submission-A": {
            "Q01": {"correctness": 2, "citation": 1}
        }}}))
        mapping = self.base / "map.json"
        mapping.write_text(json.dumps({"submission-A": {
            "run_id": "test-docs", "arm": "docs", "sandbox": str(sb)
        }}))
        out = self.base / "out.json"
        p = subprocess.run(
            [sys.executable, str(EVAL / "score_results.py"), "--grades", str(grades),
             "--map", str(mapping), "--out", str(out), "--strict"],
            capture_output=True, text=True,
        )
        self.assertEqual(p.returncode, 1, p.stderr)
        result = json.loads(out.read_text())
        self.assertFalse(result["cost_comparison_valid"])
        self.assertEqual(result["arm_summary"]["docs"]["mean_correctness_pct"], 100.0)
        self.assertIsNone(result["arm_summary"]["docs"]["mean_est_tokens_per_full_correct"])
        self.assertIn("PROTOCOL VIOLATIONS", p.stderr)

    def test_legacy_docs_run_and_external_report_are_flagged(self):
        sb = self.base / "legacy"
        (sb / "docs").mkdir(parents=True)
        (sb / "docs" / "TR-001.txt").write_text("source")
        (sb / "meta.json").write_text(json.dumps({"arm": "docs"}))
        (sb / "audit.jsonl").write_text(json.dumps({"seq": 1, "cmd": "ls docs"}) + "\n")
        audit = self.scorer.protocol_checks(sb, [{"path": "docs/TR-001.txt", "bytes": 6}])
        codes = {v["code"] for v in audit["protocol_violations"]}
        self.assertIn("unlogged_source_reads", codes)
        self.assertIn("reported_unlogged_reads", codes)
        self.assertFalse(audit["cost_valid"])


if __name__ == "__main__":
    unittest.main()
