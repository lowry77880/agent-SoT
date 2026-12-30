#!/usr/bin/env python3
"""Create a fresh isolated sandbox directory for one Round 2 evaluation run."""
import argparse
import json
import os
import secrets
import shutil
import sys
import time
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVAL_DIR.parent.parent.parent
DEFAULT_STORE = EVAL_DIR / "fixtures" / "store"
DEFAULT_DOCS = EVAL_DIR / "fixtures" / "docs"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["store", "docs"], required=True)
    ap.add_argument("--run-id", required=True, help="e.g. arm-a-run1")
    ap.add_argument("--base-tmp", type=Path, default=Path("/tmp"))
    args = ap.parse_args()

    nonce = secrets.token_hex(4)
    sandbox = args.base_tmp / f"sot-eval-r2-{args.run_id}-{nonce}"
    sandbox.mkdir(parents=True, exist_ok=False)

    shutil.copy2(EVAL_DIR / "questions.json", sandbox / "questions.json")
    shutil.copy2(EVAL_DIR / "wave_tasks.json", sandbox / "wave_tasks.json")
    shutil.copy2(EVAL_DIR / "run_cmd.py", sandbox / "run_cmd.py")
    shutil.copy2(EVAL_DIR / "access_audit.py", sandbox / "access_audit.py")
    os.chmod(sandbox / "run_cmd.py", 0o755)

    if args.arm == "store":
        shutil.copytree(DEFAULT_STORE, sandbox / "store")
        shutil.copy2(REPO_ROOT / "sot.py", sandbox / "sot.py")
        shutil.copytree(
            REPO_ROOT / "sot_pkg",
            sandbox / "sot_pkg",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    else:
        shutil.copytree(DEFAULT_DOCS, sandbox / "docs")
        (sandbox / "notes").mkdir()

    sys.dont_write_bytecode = True
    sys.path.insert(0, str(EVAL_DIR))
    import access_audit
    supported = access_audit.initialize(sandbox)

    meta = {
        "audit_protocol": 2,
        "access_time_monitor": supported,
        "round": 2,
        "run_id": args.run_id,
        "arm": args.arm,
        "sandbox": str(sandbox),
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    (sandbox / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
