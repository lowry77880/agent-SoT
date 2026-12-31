"""Automated enforcement of the repository invariants listed in AGENTS.md.

Regenerate the v1 compatibility goldens only after an intentional output change:
    python3 tests/test_repo_invariants.py --update-goldens
"""
import ast
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GOLDENS = ROOT / "tests" / "golden_v1_compat.json"
UPDATE_CMD = "python3 tests/test_repo_invariants.py --update-goldens"
LOCAL_MODULES = {"sot", "sot_pkg"}

V1_COMMANDS = []
for _fx, _subj in (
    ("fixtures/brenham-house", "assembly.roof.cz2a"),
    ("fixtures/microgrid", "project.microgrid"),
):
    # The alpha releases verified 0 B delta with default `discover` and
    # `context-pack <subject> --budget 2000`; also pin the JSON discovery output.
    for _args in (
        ("discover",),
        ("discover", "--json"),
        ("context-pack", _subj, "--budget", "2000"),
    ):
        V1_COMMANDS.append((_fx, _args))


def run_sot(store, args):
    return subprocess.run(
        [sys.executable, str(ROOT / "sot.py"), "--root", str(store), *args],
        cwd=ROOT,
        capture_output=True,
    )


def external_imports(tree, local_modules=LOCAL_MODULES):
    """Yield (line, name) for every static or literal dynamic import outside stdlib/local code."""
    found = []
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names = [node.module]
        elif isinstance(node, ast.Call) and node.args:
            func = node.func
            fname = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else ""
            arg = node.args[0]
            if fname in ("__import__", "import_module") and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                if not arg.value.startswith("."):
                    names = [arg.value]
        for name in names:
            top = name.split(".", 1)[0]
            if top not in sys.stdlib_module_names and top not in local_modules:
                found.append((node.lineno, name))
    return sorted(found)


def capture_goldens():
    result = {}
    for fx, args in V1_COMMANDS:
        key = f"{fx}: {' '.join(args)}"
        p = run_sot(ROOT / fx, args)
        if p.returncode != 0:
            raise AssertionError(
                f"{key} failed with exit code {p.returncode}: {p.stderr.decode('utf-8', 'replace')}\n"
                "Fix the command for this v1 fixture before comparing or regenerating goldens."
            )
        # These outputs are deterministic; hash the raw bytes without normalization.
        result[key] = {"sha256": hashlib.sha256(p.stdout).hexdigest(), "bytes": len(p.stdout)}
    return result


def fixture_stores(base):
    return sorted(
        p.parent for p in base.rglob("manifest.json")
        if (p.parent / "events").is_dir() or p.parent.parent == base
    )


def validate_fixture(store):
    p = run_sot(store, ("validate", "--json", "--verify-artifacts"))
    try:
        report = json.loads(p.stdout.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        report = {}
    ok = (
        p.returncode == 0
        and report.get("ok") is True
        and report.get("hash_chain_intact") is True
        and report.get("errors") == []
    )
    details = report.get("errors") or (p.stderr.decode("utf-8", "replace") or p.stdout.decode("utf-8", "replace"))
    return ok, details


def fixture_error(path, details):
    return (
        f"{path} failed ledger integrity validation: {details}\n"
        f"Restore the committed files with `git checkout -- {path}`, then make changes through "
        f"`python3 sot.py --root {path} <command>` instead of hand-editing events, hash chains, "
        "checkpoints, anchors, or artifacts."
    )


class TestRepoInvariants(unittest.TestCase):
    def test_stdlib_only_imports(self):
        files = sorted((ROOT / "sot_pkg").rglob("*.py")) + [ROOT / "sot.py"]
        violations = []
        for path in files:
            rel = path.relative_to(ROOT).as_posix()
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=rel)
            for line, name in external_imports(tree):
                violations.append(
                    f"{rel}:{line} imports non-stdlib module '{name}'. "
                    "Remove this import and implement the feature with the Python standard library "
                    "or an existing local module in sot_pkg/."
                )
        if violations:
            self.fail("\n".join(violations))

    def test_stdlib_check_detects_external_imports(self):
        tree = ast.parse(
            "import os.path, numpy\n"
            "from . import claims\n"
            "from sot_pkg import core\n"
            "def f():\n"
            "    from yaml import safe_load\n"
            "    import importlib\n"
            "    importlib.import_module('requests')\n"
        )
        self.assertEqual(
            [name for _, name in external_imports(tree)],
            ["numpy", "yaml", "requests"],
            "The stdlib-only import checker must detect static, nested, and literal dynamic external imports.",
        )

    def test_v1_golden_outputs(self):
        self.assertTrue(
            GOLDENS.is_file(),
            f"Missing {GOLDENS.relative_to(ROOT)}; restore it from git.",
        )
        expected = json.loads(GOLDENS.read_text(encoding="utf-8"))
        actual = capture_goldens()
        message = f"v1 output changed; if intentional, regenerate goldens with `{UPDATE_CMD}` and note it in CHANGELOG."
        mismatches = [
            f"{key}: expected {expected.get(key)}, got {actual.get(key)}"
            for key in sorted(set(expected) | set(actual))
            if expected.get(key) != actual.get(key)
        ]
        if mismatches:
            self.fail(message + "\n" + "\n".join(mismatches))

    def test_fixture_stores_integrity(self):
        base = ROOT / "fixtures"
        stores = fixture_stores(base)
        self.assertTrue(stores, "No fixture stores found under fixtures/; restore the fixture directories from git.")
        # Every directory directly under fixtures/ is expected to be a store.
        missing = [p for p in sorted(base.iterdir()) if p.is_dir() and p.name != "v3" and p not in stores]
        for p in missing:
            with self.subTest(fixture=p.name):
                self.fail(fixture_error(p.relative_to(ROOT).as_posix(), "store is missing manifest.json"))
        # Non-strict validation: some fixtures intentionally carry legacy or modeling warnings.
        for store in stores:
            rel = store.relative_to(ROOT).as_posix()
            with self.subTest(fixture=rel):
                ok, details = validate_fixture(store)
                self.assertTrue(ok, fixture_error(rel, details))



    def test_no_event_log_writes_outside_commit_gate(self):
        """Every write or replace targeting events/events.jsonl must live inside sot_pkg/commit_gate.py."""
        import re
        offenders = []
        write_patterns = [
            re.compile(r'open\([^)]*\b(core\.LOG|_core\.LOG|LOG|lp|log_path)\b[^)]*,\s*["\'][wa]'),
            re.compile(r'os\.replace\([^,]+,\s*(core\.LOG|_core\.LOG|LOG|lp|log_path)\b'),
            re.compile(r'events\.jsonl["\'][^)]*,\s*["\'][wa]'),
        ]
        for p in sorted((Path(__file__).resolve().parent.parent / "sot_pkg").glob("*.py")):
            if p.name == "commit_gate.py":
                continue
            text = p.read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), 1):
                stripped = line.strip()
                if stripped.startswith("#"):
                    continue
                for pat in write_patterns:
                    if pat.search(line):
                        offenders.append(f"{p.name}:{idx}: {stripped}")
        self.assertEqual(offenders, [], "Direct event log write/replace outside commit_gate.py:\n" + "\n".join(offenders))

if __name__ == "__main__":
    if sys.argv[1:] == ["--update-goldens"]:
        data = capture_goldens()
        GOLDENS.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Wrote {GOLDENS.relative_to(ROOT)}")
    else:
        unittest.main()
