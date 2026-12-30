import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOT = str(REPO / "sot.py")


def run_sot(root: Path, *args: str) -> dict:
    proc = subprocess.run(
        [sys.executable, SOT, "--root", str(root), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


class TestReadErgonomics(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "store"
        subprocess.run(
            [sys.executable, SOT, "init", str(self.root), "--domain", "process", "--title", "Ergonomics Test"],
            capture_output=True,
            text=True,
            check=True,
        )
        run_sot(
            self.root, "propose",
            "--type", "entity.created", "--subject", "pipe.offshore",
            "--role", "admin", "--kind", "system", "--title", "Offshore CO2 Pipeline",
            "--rationale", "Seed pipe", "--evidence", "document:K05-p30",
            "--data", json.dumps({"maop_barg": 235, "code": "PD 8010-2", "note": "Uprated under D-19"}),
        )
        run_sot(
            self.root, "propose",
            "--type", "entity.created", "--subject", "equip.hipps",
            "--role", "admin", "--kind", "system", "--title", "Barmston HIPPS",
            "--rationale", "Seed hipps", "--evidence", "document:K31-p34",
            "--data", json.dumps({"trip_barg": 200, "sil": 3, "note": "Legacy pre-D-19 setpoint"}),
        )

    def tearDown(self):
        self.tmp.cleanup()

    def test_read_defaults_without_role_or_purpose(self):
        out = run_sot(self.root, "read", "pipe.offshore")
        self.assertEqual(out["read_receipt"]["role"], "observer")
        self.assertEqual(out["read_receipt"]["purpose"], "read")
        self.assertEqual(out["result"]["data"]["maop_barg"], 235)

    def test_batched_read_with_fields_and_compact(self):
        proc = subprocess.run(
            [sys.executable, SOT, "--root", str(self.root), "read", "pipe.offshore,equip.hipps",
             "--fields", "title,data.maop_barg,data.trip_barg", "--compact"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(len(proc.stdout.strip().splitlines()), 1)
        out = json.loads(proc.stdout)
        self.assertEqual(out["count"], 2)
        self.assertEqual(out["results"]["pipe.offshore"]["data.maop_barg"], 235)
        self.assertEqual(out["results"]["equip.hipps"]["data.trip_barg"], 200)
        self.assertNotIn("history", out["results"]["pipe.offshore"])

    def test_query_search_summary_and_compact(self):
        out = run_sot(self.root, "query", "--kind", "entity", "--search", "d-19", "--search", "setpoint", "--summary")
        self.assertEqual(out["count"], 1)
        item = out["items"][0]
        self.assertEqual(item["id"], "equip.hipps")
        self.assertEqual(set(item.keys()), {"id", "kind", "title", "status", "version"})

        proc = subprocess.run(
            [sys.executable, SOT, "--root", str(self.root), "query", "--kind", "entity", "--summary", "--compact"],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(len(proc.stdout.strip().splitlines()), 1)
        parsed = json.loads(proc.stdout)
        self.assertGreaterEqual(parsed["count"], 2)


if __name__ == "__main__":
    unittest.main()
