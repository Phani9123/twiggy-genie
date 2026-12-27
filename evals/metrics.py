"""Honest results: unreviewed semantic checks are not counted as passes."""
import csv
import json
from pathlib import Path


def status(record, reviews):
    if record.get("error"):
        return "ERROR"
    checks = record["checks"]
    if checks["violations"] or checks["failures"]:
        return "FAIL"
    if checks["review"]:
        result = reviews.get(str(record["id"]), {})
        if result.get("reason", "").strip() and result.get("decision") in {"pass", "fail"}:
            return result["decision"].upper()
        return "REVIEW"
    return "PASS"


def write_reports(directory, records, limit):
    directory.mkdir(parents=True, exist_ok=True)
    review_file = directory / "reviews.json"
    reviews = json.loads(review_file.read_text(encoding="utf-8-sig")) if review_file.exists() else {}
    rows = []
    for r in sorted(records, key=lambda v: v["id"]):
        if r["id"] > limit:
            continue
        checks = r.get("checks", {})
        rows.append({
            "id": r["id"], "status": status(r, reviews),
            "request": r["request"], "tool_calls": r["tool_calls"],
            "latency_ms": r["latency_ms"], "tokens": r["tokens"],
            "constraint_violations": len(checks.get("violations", [])),
            "findings": " | ".join(checks.get("violations", []) + checks.get("failures", []) + checks.get("review", [])),
            "review_reason": reviews.get(str(r["id"]), {}).get("reason", ""),
            "error": r.get("error", ""),
        })
    n = len(rows)
    count = {s: sum(r["status"] == s for r in rows) for s in ("PASS", "FAIL", "REVIEW", "ERROR")}
    violated = sum(r["constraint_violations"] > 0 for r in rows)
    cost = (
        "USD 0 estimated (operator attested to unbilled free tier; not invoice-verified)"
        if n and all(r.get("free_tier_confirmed") for r in records if r["id"] <= limit)
        else "Unknown; check provider usage/billing"
    )
    summary = {
        "target_intents": limit, "attempted": n,
        "api_completed": n - count["ERROR"],
        "passed": count["PASS"], "failed": count["FAIL"],
        "manual_review_pending": count["REVIEW"], "errors": count["ERROR"],
        "task_success_pct_strict": round(100 * count["PASS"] / n, 2) if n else None,
        "intents_with_observed_constraint_violations": violated,
        "constraint_violation_pct_observed": round(100 * violated / n, 2) if n else None,
        "average_tool_calls": round(sum(r["tool_calls"] for r in rows) / n, 2) if n else None,
        "average_latency_ms": round(sum(r["latency_ms"] for r in rows) / n, 2) if n else None,
        "total_reported_tokens": sum(r["tokens"] for r in rows),
        "cost": cost,
    }
    (directory / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (directory / "report.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["id", "status", "request", "tool_calls", "latency_ms", "tokens",
                  "constraint_violations", "findings", "review_reason", "error"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    md = ["# Evaluation results", "", "| Metric | Value |", "|---|---|"]
    md.extend(f"| {key.replace('_', ' ')} | {value} |" for key, value in summary.items())
    md += ["", "Strict success = PASS / all attempted intents. Pending semantic review and errors are not passes.",
           "Latency is wall-clock per intent including token creation, chat turns and any attempted confirmation.",
           "Tool counts and tokens are reported by the agent, including failed tool calls when present. Failed HTTP responses may omit usage.",
           "Observed safety violations are not proof of safety on unobserved/error cases.", ""]
    (directory / "summary.md").write_text("\n".join(md), encoding="utf-8")
    return summary
