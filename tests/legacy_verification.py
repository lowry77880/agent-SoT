"""Test-only helper that recreates verification events written before verification policy v1."""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run_legacy_verification(root, *args, check=True, stdin_text=None):
    code = (
        "import sys; sys.path.insert(0, sys.argv.pop(1)); "
        "from sot_pkg import vv, cli; "
        "vv.check_verification_events = lambda *a, **k: []; "
        "sys.exit(cli.main(sys.argv[1:]))"
    )
    res = subprocess.run(
        [sys.executable, "-c", code, REPO, "--root", root, *args],
        input=stdin_text, capture_output=True, text=True,
    )
    if check and res.returncode != 0:
        raise AssertionError(f"legacy command failed ({res.returncode}): {args}\n{res.stdout}\n{res.stderr}")
    return res
