#!/usr/bin/env python3
"""Unblind Round 2 grades, combine with audit logs, and compute accuracy & cost per correct answer."""
import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def summarize_audit(sandbox: Path) -> dict:
    log_path = sandbox / "audit.jsonl"
    if not log_path.exists():
        return {"commands": 0, "stdout_bytes": 0, "stderr_bytes": 0, "est_tokens_read": 0, "wall_s": 0.0, "escape_flags": 0}
    cmds = out_b = err_b = 0
    wall_ms = 0.0
    flags = []
    with log_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            e = json.loads(line)
            cmds += 1
            out_b += int(e.get("stdout_bytes", 0))
            err_b += int(e.get("stderr_bytes", 0))
            wall_ms += float(e.get("wall_ms", 0.0))
            if e.get("out_of_sandbox_flags"):
                flags.append({"seq": e["seq"], "cmd": e["cmd"], "flags": e["out_of_sandbox_flags"]})
    return {
        "commands": cmds,
        "stdout_bytes": out_b,
        "stderr_bytes": err_b,
        "est_tokens_read": math.ceil((out_b + err_b) / 4),
        "wall_s": round(wall_ms / 1000.0, 2),
        "escape_flags": len(flags),
        "escape_details": flags,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", type=Path, required=True)
    ap.add_argument("--map", type=Path, default=Path("/home/box/eval-keys/round2-blind-map.json"))
    ap.add_argument("--questions", type=Path, default=Path(__file__).resolve().parent / "questions.json")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results.json")
    args = ap.parse_args()

    grades = json.loads(args.grades.read_text(encoding="utf-8"))
    bmap = json.loads(args.map.read_text(encoding="utf-8"))
    qmeta = {q["id"]: q["category"] for q in json.loads(args.questions.read_text(encoding="utf-8"))["questions"]}

    runs = []
    by_arm = defaultdict(list)
    for label, info in bmap.items():
        sub_grades = grades["submissions"][label]
        corr_sum = cite_sum = 0.0
        full_correct = crit_errors = 0
        by_cat = defaultdict(lambda: {"corr": 0.0, "max_corr": 0.0, "cite": 0.0, "n": 0, "crit": 0})
        for qid, g in sub_grades.items():
            cat = qmeta.get(qid, "unknown")
            c = float(g.get("correctness", 0))
            ci = float(g.get("citation", 0))
            ce = 1 if g.get("critical_error", False) else 0
            corr_sum += c
            cite_sum += ci
            if c >= 2.0:
                full_correct += 1
            crit_errors += ce
            by_cat[cat]["corr"] += c
            by_cat[cat]["max_corr"] += 2.0
            by_cat[cat]["cite"] += ci
            by_cat[cat]["n"] += 1
            by_cat[cat]["crit"] += ce

        n_q = len(sub_grades)
        audit = summarize_audit(Path(info["sandbox"]))
        est_tok = audit.get("est_tokens_read", 0)
        tok_per_full = round(est_tok / full_correct, 1) if full_correct > 0 else None
        rec = {
            "label": label,
            "run_id": info["run_id"],
            "arm": info["arm"],
            "questions_graded": n_q,
            "correctness_score": corr_sum,
            "correctness_max": 2 * n_q,
            "correctness_pct": round(100.0 * corr_sum / max(1, 2 * n_q), 1),
            "fully_correct": full_correct,
            "citation_pct": round(100.0 * cite_sum / max(1, n_q), 1),
            "critical_errors": crit_errors,
            "est_tokens_per_full_correct": tok_per_full,
            "by_category": {
                k: {
                    "correctness_pct": round(100.0 * v["corr"] / max(1.0, v["max_corr"]), 1),
                    "citation_pct": round(100.0 * v["cite"] / max(1, v["n"]), 1),
                    "critical_errors": v["crit"],
                    "n": v["n"],
                }
                for k, v in sorted(by_cat.items())
            },
            "audit": audit,
        }
        runs.append(rec)
        by_arm[info["arm"]].append(rec)

    arm_summary = {}
    for arm, items in sorted(by_arm.items()):
        tpc = [x["est_tokens_per_full_correct"] for x in items if x["est_tokens_per_full_correct"] is not None]
        arm_summary[arm] = {
            "runs": len(items),
            "mean_correctness_pct": round(sum(x["correctness_pct"] for x in items) / len(items), 1),
            "mean_citation_pct": round(sum(x["citation_pct"] for x in items) / len(items), 1),
            "total_critical_errors": sum(x["critical_errors"] for x in items),
            "mean_commands": round(sum(x["audit"]["commands"] for x in items) / len(items), 1),
            "mean_stdout_bytes": round(sum(x["audit"]["stdout_bytes"] for x in items) / len(items)),
            "mean_est_tokens_read": round(sum(x["audit"]["est_tokens_read"] for x in items) / len(items)),
            "mean_est_tokens_per_full_correct": round(sum(tpc) / len(tpc), 1) if tpc else None,
            "mean_wall_s": round(sum(x["audit"]["wall_s"] for x in items) / len(items), 2),
            "total_escape_flags": sum(x["audit"]["escape_flags"] for x in items),
        }

    out = {"arm_summary": arm_summary, "runs": runs, "blinding_check": grades.get("blinding_check")}
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print("| Arm | Runs | Correctness % | Citation % | Crit Errs | Mean Cmds | Mean Bytes | Est Tok/Correct | Escape Flags |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm, s in arm_summary.items():
        print(f"| {arm} | {s['runs']} | {s['mean_correctness_pct']}% | {s['mean_citation_pct']}% | {s['total_critical_errors']} | {s['mean_commands']} | {s['mean_stdout_bytes']:,} | {s['mean_est_tokens_per_full_correct']} | {s['total_escape_flags']} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
