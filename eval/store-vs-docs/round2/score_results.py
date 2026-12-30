#!/usr/bin/env python3
"""Unblind Round 2 grades, combine with audit logs, and compute accuracy & cost per correct answer."""
import argparse
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import access_audit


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


def protocol_checks(sandbox: Path, external: list | None = None) -> dict:
    """Flag missing or bypassed read logging without changing correctness scores."""
    meta_path = sandbox / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    log_path = sandbox / "audit.jsonl"
    entries = []
    violations = []
    if log_path.exists():
        entries = [json.loads(l) for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    else:
        violations.append({"code": "missing_audit_log", "detail": "No audit.jsonl was recorded."})

    arm = meta.get("arm")
    protocol = int(meta.get("audit_protocol", 1))
    direct = []

    if protocol >= 2:
        if not meta.get("access_time_monitor", False):
            violations.append({"code": "access_monitor_unavailable",
                               "detail": "Filesystem access-time monitoring was unavailable."})
        if not (sandbox / access_audit.STATE).exists():
            violations.append({"code": "missing_access_audit",
                               "detail": "The filesystem access audit state is missing."})
        direct = access_audit.all_violations(sandbox)
        accessed = {f for e in entries for f in e.get("files_accessed", [])}
        for name in ("questions.json", "wave_tasks.json"):
            if (sandbox / name).exists() and name not in accessed:
                violations.append({"code": "missing_logged_read", "path": name,
                                   "detail": f"{name} was not read through the logged wrapper."})
        prefix = "docs/" if arm == "docs" else "store/"
        if arm in ("docs", "store") and not any(f.startswith(prefix) for f in accessed):
            violations.append({"code": "missing_logged_source_read",
                               "detail": f"No logged command accessed {prefix}."})

        answers_path = sandbox / "answers.json"
        if arm == "docs" and answers_path.exists():
            answers = json.loads(answers_path.read_text(encoding="utf-8"))
            cited = json.dumps([a.get("citations", []) for a in answers.get("answers", [])]
                               if isinstance(answers, dict) and isinstance(answers.get("answers"), list)
                               else answers, ensure_ascii=False)
            docs_dir = sandbox / "docs"
            if docs_dir.exists():
                missing = sorted(
                    p.relative_to(sandbox).as_posix()
                    for p in docs_dir.rglob("*")
                    if p.is_file() and p.name in cited and p.relative_to(sandbox).as_posix() not in accessed
                )
                if missing:
                    violations.append({"code": "cited_files_without_logged_read", "paths": missing,
                                       "detail": "The submission cites source files with no logged access."})
        if answers_path.exists() and not any(
            e.get("mode") == "save_answers" and e.get("exit_code") == 0 for e in entries
        ):
            violations.append({"code": "missing_logged_submission",
                               "detail": "Answers were not submitted through run_cmd.py --save-answers."})
    else:
        # Historical runs predate filesystem monitoring. Treat obvious gaps as
        # protocol violations, and never treat a legacy cost comparison as valid.
        def logged_reference(pattern: str) -> bool:
            return any(
                re.search(pattern, e.get("cmd", ""), re.I)
                for e in entries
                if not re.match(r"\s*(ls|find)\b", e.get("cmd", ""))
                and '"answers"' not in e.get("cmd", "")
            )

        for name in ("questions.json", "wave_tasks.json"):
            if (sandbox / name).exists() and not logged_reference(re.escape(name)):
                violations.append({"code": "missing_logged_read", "path": name,
                                   "detail": f"Legacy log contains no recorded read of {name}."})
        if arm == "docs":
            docs_dir = sandbox / "docs"
            names = [q.name for q in docs_dir.glob("*") if q.is_file()] if docs_dir.exists() else []
            # A filename copied into notes or an answer citation is not evidence
            # that the command read that source file.
            read_output = 0
            target = "|".join([r"\bdocs\b", *[re.escape(n) for n in names]])
            reader = r"\b(cat|head|tail|sed|awk|grep|rg|egrep|less|more|pdftotext|open|read_text|read_bytes|glob|rglob|iterdir|walk|listdir|scandir)\b"
            for e in entries:
                cmd = e.get("cmd", "")
                cmd = "\n".join(line for line in cmd.splitlines() if not line.lstrip().startswith("#"))
                if re.search(reader, cmd) and re.search(target, cmd, re.I):
                    # Ignore output from commands that only embed citation names
                    # while writing notes or answers: require the reader and the
                    # document reference to occur on the same line.
                    lines = cmd.splitlines()
                    if any(re.search(reader, line) and re.search(target, line, re.I) for line in lines):
                        read_output += int(e.get("stdout_bytes", 0))
            if read_output == 0:
                violations.append({
                    "code": "unlogged_source_reads",
                    "detail": "The legacy docs log contains no recorded output from reading the source documents.",
                })

    if direct:
        unique = {}
        for item in direct:
            unique[item["path"]] = max(unique.get(item["path"], 0), int(item.get("file_bytes", 0)))
        violations.append({
            "code": "unlogged_file_access",
            "detail": "Filesystem metadata shows data accessed between logged commands.",
            "paths": sorted(unique),
            "file_bytes_lower_bound": sum(unique.values()),
        })

    if external:
        violations.append({
            "code": "reported_unlogged_reads",
            "detail": "The evaluation coordinator recorded reads outside the logged wrapper.",
            "paths": sorted({str(x.get("path", "")) for x in external}),
            "file_bytes_lower_bound": sum(int(x.get("bytes", 0)) for x in external),
        })

    return {
        "audit_protocol": protocol,
        "protocol_violations": violations,
        "protocol_violation_count": len(violations),
        "cost_valid": not violations and protocol >= 2,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--grades", type=Path, required=True)
    ap.add_argument("--map", type=Path, default=Path("/home/box/eval-keys/round2-blind-map.json"))
    ap.add_argument("--questions", type=Path, default=Path(__file__).resolve().parent / "questions.json")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results.json")
    ap.add_argument("--external-audit", type=Path,
                    help='coordinator transcript audit: {"runs": {"<run-id>": [{"path": "...", "bytes": 123}]}}')
    ap.add_argument("--strict", action="store_true", help="exit nonzero if any run has a protocol violation")
    args = ap.parse_args()

    grades = json.loads(args.grades.read_text(encoding="utf-8"))
    bmap = json.loads(args.map.read_text(encoding="utf-8"))
    external = json.loads(args.external_audit.read_text(encoding="utf-8")).get("runs", {}) if args.external_audit else {}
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
        sandbox = Path(info["sandbox"])
        audit = summarize_audit(sandbox)
        audit.update(protocol_checks(sandbox, external.get(info["run_id"])))
        est_tok = audit.get("est_tokens_read", 0)
        tok_per_full = round(est_tok / full_correct, 1) if full_correct > 0 and audit["cost_valid"] else None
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
            "total_protocol_violations": sum(x["audit"]["protocol_violation_count"] for x in items),
            "cost_valid": all(x["audit"]["cost_valid"] for x in items),
        }

    valid = bool(runs) and all(x["audit"]["cost_valid"] for x in runs)
    out = {"arm_summary": arm_summary, "runs": runs, "blinding_check": grades.get("blinding_check"),
           "cost_comparison_valid": valid}
    args.out.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    print("| Arm | Runs | Correctness % | Citation % | Crit Errs | Mean Logged Cmds | Mean Logged Bytes | Est Tok/Correct | Escape Flags | Protocol Violations |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for arm_name, summary in arm_summary.items():
        print(f"| {arm_name} | {summary['runs']} | {summary['mean_correctness_pct']}% | {summary['mean_citation_pct']}% | {summary['total_critical_errors']} | {summary['mean_commands']} | {summary['mean_stdout_bytes']:,} | {summary['mean_est_tokens_per_full_correct']} | {summary['total_escape_flags']} | {summary['total_protocol_violations']} |")
    count = sum(x["audit"]["protocol_violation_count"] for x in runs)
    if count:
        print("PROTOCOL VIOLATIONS: logged costs are incomplete or invalid; do not compare costs across arms.", file=sys.stderr)
        for run in runs:
            for v in run["audit"]["protocol_violations"]:
                print(f"- {run['run_id']}: {v['code']}: {v['detail']}", file=sys.stderr)
    elif not valid:
        print("Cost comparison unavailable: one or more runs used a legacy audit protocol.", file=sys.stderr)
    return 1 if args.strict and count else 0


if __name__ == "__main__":
    raise SystemExit(main())
