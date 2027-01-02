"""Contract tests for the v3.3.1 patch release."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def write_pdf(path, lines):
    def esc(s):
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = "BT /F1 11 Tf 40 750 Td 16 TL\n" + "\n".join("(" + esc(line) + ") Tj T*" for line in lines) + "\nET"
    data = content.encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(data)).encode() + b" >>\nstream\n" + data + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out.extend(str(i).encode() + b" 0 obj\n" + obj + b"\nendobj\n")
    xref = len(out)
    out.extend(b"xref\n0 " + str(len(objects) + 1).encode() + b"\n0000000000 65535 f \n")
    for off in offsets:
        out.extend((f"{off:010d} 00000 n \n").encode())
    out.extend(("trailer\n<< /Size " + str(len(objects) + 1) + " /Root 1 0 R >>\nstartxref\n" + str(xref) + "\n%%EOF\n").encode())
    with open(path, "wb") as f:
        f.write(out)


class TestV331Contract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "store"
        self.env = dict(os.environ)
        self.env.pop("SOT_ROOT", None)
        self.pfile = self.base / "principals.json"
        self.pfile.write_text(json.dumps({
            "tok-admin": {"actor": "nadia.admin", "role": "admin", "principal_type": "human", "party": "owner"}
        }), encoding="utf-8")
        p = self.run_args("init", "--v3", str(self.root))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def run_args(self, *args, auth=False, stdin=None):
        cmd = [sys.executable, str(ROOT / "sot.py")]
        cmd += ["--root", str(self.root)]
        if auth:
            cmd += ["--principals-file", str(self.pfile), "--principal-token", "tok-admin"]
        return subprocess.run(cmd + list(args), input=stdin, capture_output=True, text=True, cwd=str(self.base), env=self.env)

    def cli(self, *args, auth=False):
        p = self.run_args(*args, auth=auth)
        self.assertEqual(p.returncode, 0, f"{args}\nSTDOUT: {p.stdout}\nSTDERR: {p.stderr}")
        return json.loads(p.stdout)

    def mcp(self, tool, arguments):
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": tool, "arguments": arguments}},
        ]
        p = self.run_args("mcp", stdin="\n".join(json.dumps(r) for r in reqs) + "\n")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        responses = [json.loads(line) for line in p.stdout.splitlines() if line.strip()]
        response = next(r for r in responses if r.get("id") == 2)
        self.assertFalse(response.get("error"), response)
        result = response.get("result") or {}
        self.assertFalse(result.get("isError"), result)
        text = (result.get("content") or [{}])[0].get("text") or "{}"
        data = json.loads(text)
        self.assertNotEqual(data.get("ok"), False, data)
        return data

    def events(self):
        return [json.loads(line) for line in (self.root / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]

    def last_event(self, subject, event_type):
        return [e for e in self.events() if e.get("subject") == subject and e.get("type") == event_type][-1]

    def json_file(self, name, value):
        path = self.base / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return "@" + str(path)

    def write(self, *args, auth=False):
        return self.cli(*args, "--role", "admin", "--rationale", "synthetic contract test", auth=auth)

    def propose(self, event_type, subject, flag, value, auth=False):
        return self.write("propose", "--type", event_type, "--subject", subject, flag,
                          value if isinstance(value, str) else json.dumps(value), "--evidence", "basis", auth=auth)

    def test_packaging_declares_stdlib_package_and_console_entry_point(self):
        if sys.version_info >= (3, 11):
            import tomllib
            with open(ROOT / "pyproject.toml", "rb") as f:
                config = tomllib.load(f)
            self.assertEqual(config["project"]["dependencies"], [])
            self.assertIn("sot_pkg", config["tool"]["setuptools"]["packages"])
            self.assertEqual(config["project"]["scripts"]["sot"], "sot_pkg.console:main")
            self.assertRegex(config["project"]["version"], r"^3\.\d+\.\d+$")
        else:
            text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
            self.assertIn("dependencies = []", text)
            self.assertIn('"sot_pkg"', text)
            self.assertIn('sot = "sot_pkg.console:main"', text)
        installed = subprocess.run(
            [sys.executable, "-c", "from sot_pkg.console import main; raise SystemExit(main())", "--help"],
            capture_output=True, text=True, cwd=str(self.base),
            env=dict(self.env, PYTHONPATH=str(ROOT)),
        )
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertIn("source", installed.stdout)
        legacy = self.run_args("source", "--help")
        self.assertEqual(legacy.returncode, 0, legacy.stderr)

    def test_source_help_documents_legacy_and_controlled_subcommands(self):
        p = self.run_args("source", "--help")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("legacy form:", p.stdout)
        self.assertIn("sot.py source <entity-or-document>", p.stdout)
        self.assertIn("--page", p.stdout)
        for sub in ("register", "diff", "disposition"):
            self.assertIn(f"sot.py source {sub} <doc_id>", p.stdout)
            detail = self.run_args("source", sub, "--help")
            self.assertEqual(detail.returncode, 0, detail.stderr)

    @unittest.skipUnless(shutil.which("pdftotext"), "pdftotext is required to read PDFs")
    def test_source_register_pdf_recognizes_symbolic_and_uppercase_headings(self):
        sections = [
            ("1. Introduction", "1 Introduction", "This generic procedure defines the sample checks."),
            ("5. What energy is required for testing (< 10 kg)?", "5 What energy is required for testing (< 10 kg)?", "The laboratory shall record the measured energy."),
            ("SAFETY REQUIREMENTS", "SAFETY REQUIREMENTS", "Operators shall wear protective equipment."),
            ("6) Pressure / temperature [A & B] + limits", "6 Pressure / temperature [A & B] + limits", "The instrument shall be checked before each use."),
            ("7. What are the minimum and maximum limits for the test samples (< 10 kg) and the control samples (> 20 kg)?",
             "7 What are the minimum and maximum limits for the test samples (< 10 kg) and the control samples (> 20 kg)?",
             "Each sample shall be weighed before testing."),
            ("8. (Optional) Additional checks", "8 (Optional) Additional checks", "Additional checks may be performed on request."),
            ("GENERAL REQUIREMENTS FOR TESTING AND VERIFYING THE OPERATION OF ALL CONTROL EQUIPMENT",
             "GENERAL REQUIREMENTS FOR TESTING AND VERIFYING THE OPERATION OF ALL CONTROL EQUIPMENT",
             "All equipment shall be inspected monthly."),
            ("RECORDS & RETENTION (< 5 YEARS)", "RECORDS & RETENTION (< 5 YEARS)", "Records shall be retained for the review period."),
        ]
        lines = []
        for heading, _, clause in sections:
            lines.extend([heading, clause])
        pdf = self.base / "generic.pdf"
        write_pdf(pdf, lines)
        out = self.cli("source", "register", "document.generic", "--file", str(pdf), "--rev", "A", "--role", "admin")
        self.assertEqual(out["sections"], [expected for _, expected, _ in sections])
        event = self.last_event("document.generic", "entity.created")
        clauses = event["payload"]["data"]["revisions"]["A"]["clauses"]
        self.assertEqual([(c["section"], c["quote"]) for c in clauses], [(expected, clause) for _, expected, clause in sections])

        # Existing exclusions remain: contents entries, page numbers, and pipe tables are not headings.
        from sot_pkg.source_parser import _is_heading_line
        for line in ("SAFETY REQUIREMENTS ...... 4", "12", "| ITEM | VALUE | UNIT |", "ITEM        VALUE        UNIT"):
            self.assertIsNone(_is_heading_line(line, False, set()), line)

    def test_shared_json_argument_loader_accepts_inline_and_files(self):
        options = [{"id": "opt-a", "name": "Option A"}, {"id": "opt-b", "name": "Option B"}]
        self.write("option-set", "create", "options.inline", "--options", json.dumps(options))
        self.write("option-set", "create", "options.file", "--options", self.json_file("options.json", options))
        for subject in ("options.inline", "options.file"):
            self.assertEqual(self.last_event(subject, "entity.created")["payload"]["data"]["options"], options)

        entity = {"kind": "equipment", "title": "Sample", "data": {"count": 10}}
        self.propose("entity.created", "eq.sample", "--payload", self.json_file("payload.json", entity))
        self.propose("entity.created", "eq.other", "--payload", entity)
        self.propose("entity.revised", "eq.sample", "--data", self.json_file("data.json", {"count": 20}))
        self.assertEqual(self.last_event("eq.sample", "entity.revised")["payload"]["data"], {"count": 20})
        self.propose("input_set.defined", "set-v1", "--payload", {"title": "Set", "members": {"eq.sample": 2, "eq.other": 1}})

        self.write("bind-calc", "--id", "calc.inline", "--input-set", "set-v1", "--tool", "manual",
                   "--tool-version", "1.0", "--input", "id:eq.sample", "--result", json.dumps({"value": 3}))
        self.write("bind-calc", "--id", "calc.file", "--input-set", "set-v1", "--tool", "manual",
                   "--tool-version", "1.0", "--input", "id:eq.sample",
                   "--calc-inputs", self.json_file("calc-inputs.json", {"factor": 2}),
                   "--result", self.json_file("result.json", {"value": 3}))
        self.assertEqual(self.last_event("calc.inline", "calc.bound")["payload"]["result"], {"value": 3})
        result_event = self.last_event("calc.file", "calc.bound")["payload"]
        self.assertEqual(result_event["result"], {"value": 3})
        self.assertEqual(result_event["calc_inputs"], {"factor": 2})

        bad = self.run_args("option-set", "create", "options.bad", "--options",
                            self.json_file("bad.json", {"id": "not-an-array"}),
                            "--role", "admin", "--rationale", "invalid options")
        from tests.rejection_helpers import assert_rejected_result
        assert_rejected_result(self, bad, "RULE.options_must_non_empty_json_array_strings")
        malformed = self.base / "malformed.json"
        malformed.write_text("[", encoding="utf-8")
        bad = self.run_args("option-set", "create", "options.malformed", "--options", "@" + str(malformed),
                            "--role", "admin", "--rationale", "invalid options")
        self.assertEqual(bad.returncode, 6)
        self.assertEqual(json.loads(bad.stderr)["rule_code"], "INFRA.parse_error")

        # All three commands call the same loader.
        import ast
        for module, functions in (
            ("cli_write.py", {"cmd_propose", "cmd_bind_calc"}),
            ("cli_phase3.py", {"cmd_option_set_create", "_parse_json_arg"}),
        ):
            tree = ast.parse((ROOT / "sot_pkg" / module).read_text(encoding="utf-8"))
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and node.name in functions:
                    names = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
                    if node.name == "cmd_option_set_create":
                        self.assertIn("_parse_json_arg", names)
                    else:
                        self.assertIn("load_json_arg", names, node.name)

    def test_recompute_uses_pinned_read_mode_cli_and_mcp(self):
        calc = self.root / "calcs" / "echo_value.py"
        calc.write_text(
            "import json, sys\n"
            "snapshot = json.load(sys.stdin)\n"
            "entity = snapshot.get('entities', {}).get('eq.sample', {})\n"
            "print(json.dumps({'observed': entity.get('data', {}).get('count')}))\n",
            encoding="utf-8",
        )
        self.propose("entity.created", "eq.sample", "--payload",
                     {"kind": "equipment", "title": "Sample", "data": {"count": 10}})
        self.write("governed-reads", "accept", "eq.sample", "--field", "count", "--value", "10", auth=True)
        self.propose("entity.revised", "eq.sample", "--data", {"count": 20})
        self.propose("input_set.defined", "set-v1", "--payload", {"title": "Set", "members": {"eq.sample": 2}})

        modes = {"head": "head", "gov": "governing"}
        expected = {"head": 20, "gov": 10}
        for name, mode in modes.items():
            self.write("bind-calc", "--id", f"calc.{name}", "--input-set", "set-v1", "--tool", "echo-value",
                       "--tool-version", "1.0", "--input", "id:eq.sample", "--read-mode", mode)
        downstream = self.root / "calcs" / "downstream.py"
        downstream.write_text(calc.read_text(encoding="utf-8"), encoding="utf-8")
        self.write("bind-calc", "--id", "calc.downstream", "--input-set", "set-v1", "--tool", "downstream",
                   "--tool-version", "1.0", "--input", "id:eq.sample", "--input", "calc:calc.head",
                   "--read-mode", "head")

        def check():
            for name, mode in {**modes, "downstream": "head"}.items():
                event = self.last_event(f"calc.{name}", "calc.run_recorded")["payload"]
                self.assertEqual(event["result"]["observed"], expected.get(name, expected["head"]), name)
                self.assertEqual(event["read_mode"], mode, name)
                if mode == "head":
                    self.assertTrue(event["provisional"], name)

        self.write("recompute", "--input-set", "set-v1", "--force")
        check()
        expected["head"] = 30
        self.propose("entity.revised", "eq.sample", "--data", {"count": 30})
        self.propose("input_set.defined", "set-v2", "--payload", {"title": "Set 2", "members": {"eq.sample": 3}})

        # A second input set gives MCP its own pinned bindings over the revised values.
        for name, mode in modes.items():
            self.write("bind-calc", "--id", f"calc.mcp_{name}", "--input-set", "set-v2", "--tool", "echo-value",
                       "--tool-version", "1.0", "--input", "id:eq.sample", "--read-mode", mode)
        self.mcp("recompute", {"input_set": "set-v2", "role": "admin", "rationale": "MCP recompute", "force": True})
        for name, mode in modes.items():
            event = self.last_event(f"calc.mcp_{name}", "calc.run_recorded")["payload"]
            self.assertEqual(event["result"]["observed"], expected[name], name)
            self.assertEqual(event["read_mode"], mode, name)

        # Explicit override remains available.
        self.write("recompute", "--input-set", "set-v2", "--binding", "calc.mcp_head", "--read-mode", "governing", "--force")
        event = self.last_event("calc.mcp_head", "calc.run_recorded")["payload"]
        self.assertEqual(event["result"]["observed"], 10)
        self.assertEqual(event["read_mode"], "governing")


if __name__ == "__main__":
    unittest.main()
