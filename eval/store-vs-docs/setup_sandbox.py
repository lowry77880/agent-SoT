#!/usr/bin/env python3
"""Create a fresh, isolated temporary sandbox for Arm A (store) or Arm B (raw docs)."""
import argparse
import json
import os
import secrets
import shutil
import sys
import time
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVAL_DIR.parent.parent
DEFAULT_STORE = Path("/workspace/white-rose-c2/experiments/white-rose-ccs/store")
DEFAULT_PDFS = Path("/workspace/white-rose-eval-pdfs")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["store", "docs"], required=True)
    ap.add_argument("--run-id", required=True, help="e.g. arm-a-run1")
    ap.add_argument("--store-src", type=Path, default=DEFAULT_STORE)
    ap.add_argument("--pdfs-src", type=Path, default=DEFAULT_PDFS)
    ap.add_argument("--base-tmp", type=Path, default=Path("/tmp"))
    args = ap.parse_args()

    nonce = secrets.token_hex(4)
    sandbox = args.base_tmp / f"sot-eval-{args.run_id}-{nonce}"
    sandbox.mkdir(parents=True, exist_ok=False)

    shutil.copy2(EVAL_DIR / "questions.json", sandbox / "questions.json")
    shutil.copy2(EVAL_DIR / "run_cmd.py", sandbox / "run_cmd.py")
    os.chmod(sandbox / "run_cmd.py", 0o755)

    if args.arm == "store":
        if not args.store_src.is_dir():
            print(f"ERROR: store source not found: {args.store_src}", file=sys.stderr)
            return 1
        shutil.copytree(args.store_src, sandbox / "store")
        shutil.copy2(REPO_ROOT / "sot.py", sandbox / "sot.py")
        shutil.copytree(
            REPO_ROOT / "sot_pkg",
            sandbox / "sot_pkg",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
    else:
        if not args.pdfs_src.is_dir():
            print(f"ERROR: PDFs source not found: {args.pdfs_src}", file=sys.stderr)
            return 1
        pdf_dst = sandbox / "pdfs"
        pdf_dst.mkdir()
        pdfs = sorted(args.pdfs_src.glob("K*.pdf"))
        if not pdfs:
            print(f"ERROR: no K*.pdf files found in {args.pdfs_src}", file=sys.stderr)
            return 1
        for p in pdfs:
            shutil.copy2(p, pdf_dst / p.name)

    meta = {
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
