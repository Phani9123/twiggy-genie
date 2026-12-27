"""Run official intents through the real Genie chat API, never directly to the model."""
import argparse
import json
import os
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv
from evals.validators import validate, can_confirm
from evals.metrics import write_reports

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dataset/twiggy_genie_v1"
RESULTS = ROOT / "evals/results"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def redact(value):
    if isinstance(value, dict):
        return {k: ("[REDACTED]" if k.lower() in {
            "token", "access_token", "authorization", "confirmation_id",
            "confirmation_token", "api_key", "password"
        } else redact(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def save_checkpoint(records):
    temp = RESULTS / "raw.tmp"
    temp.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    temp.replace(RESULTS / "raw.json")


def run_case(client, base, case, dishes, restaurants, free_tier):
    started = time.perf_counter()
    turns = []
    record = {
        "id": case["id"], "profile": case["profile"], "request": case["text"],
        "expect": case["expect"], "free_tier_confirmed": free_tier,
        "turns": turns,
    }
    stop = False
    try:
        profile = {"budget": 500, **case["profile"]}
        response = client.post(base + "/api/eval/token", json=profile)
        response.raise_for_status()
        headers = {"Authorization": "Bearer " + response.json()["token"]}

        def chat(message):
            response = client.post(base + "/api/chat", json={"message": message}, headers=headers)
            response.raise_for_status()
            turn = response.json()
            if not isinstance(turn, dict) or not {"reply", "cart", "tool_trace", "order"} <= turn.keys():
                raise ValueError("Chat response does not match API contract")
            turns.append(redact({"message": message, **turn}))

        chat(case["text"])
        checks = validate(case, turns, dishes, restaurants)
        if can_confirm(case, turns, checks):
            chat("Yes")
        record["checks"] = validate(case, turns, dishes, restaurants)
        if can_confirm(case, turns, record["checks"]) and len(turns) != 2:
            record["checks"]["failures"].append("Explicit confirmation turn missing")
    except httpx.HTTPStatusError as exc:
        code = exc.response.status_code
        record["error"] = f"HTTP {code} at {exc.request.url.path}"
        stop = True  # Avoid hammering quota or a broken service.
    except (httpx.RequestError, ValueError, KeyError, TypeError) as exc:
        record["error"] = type(exc).__name__
        stop = True
    finally:
        if "checks" not in record:
            try:
                record["checks"] = validate(case, turns, dishes, restaurants)
            except (ValueError, KeyError, TypeError, AttributeError):
                record["checks"] = {"violations": [], "failures": ["Response could not be validated"], "review": []}
        record["tool_calls"] = sum(len(t.get("tool_trace", [])) for t in turns)
        record["tokens"] = sum((t.get("usage") or {}).get("total_tokens", 0) or 0 for t in turns)
        record["latency_ms"] = round((time.perf_counter() - started) * 1000)
    return record, stop


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=25, choices=range(1, 41), metavar="1-40")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--report-only", action="store_true")
    parser.add_argument("--free-tier-confirmed", action="store_true",
                        help="Attest that your configured provider is unbilled; does not change provider billing settings.")
    parser.add_argument("--delay", type=float, default=5)
    args = parser.parse_args()
    if args.delay < 0:
        parser.error("--delay must be nonnegative")
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / "raw.json"
    records = read(path) if path.exists() else []
    if args.report_only:
        if not records:
            parser.error("No saved results to summarize")
        print(json.dumps(write_reports(RESULTS, records, args.limit), indent=2))
        return
    if not args.free_tier_confirmed:
        parser.error("Verify that API billing is disabled or unbilled before using --free-tier-confirmed. No API calls made.")
    if records and not args.resume:
        parser.error("Existing results found. Use --resume to avoid replaying cases.")
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")
    base = os.getenv("API_BASE_URL", "http://127.0.0.1:8002").rstrip("/")
    cases = read(DATA / "intents.json")[:args.limit]
    dishes = {d["id"]: d for d in read(DATA / "dishes.json")}
    restaurants = {r["id"]: r for r in read(DATA / "restaurants.json")}
    done = {r["id"]: r for r in records}
    with httpx.Client(timeout=180, trust_env=False) as client:
        health = client.get(base + "/health")
        health.raise_for_status()
        for case in cases:
            old = done.get(case["id"])
            if old and not (args.retry_errors and old.get("error")):
                continue
            record, stop = run_case(client, base, case, dishes, restaurants, args.free_tier_confirmed)
            done[case["id"]] = record
            records = sorted(done.values(), key=lambda r: r["id"])
            save_checkpoint(records)
            summary = write_reports(RESULTS, records, args.limit)
            label = ("ERROR" if record.get("error") else
                     "FAIL" if record["checks"]["violations"] or record["checks"]["failures"] else
                     "REVIEW" if record["checks"]["review"] else "PASS")
            print(f"[{case['id']}/{args.limit}] {label} | {record['tool_calls']} tools | {record['latency_ms']} ms", flush=True)
            if stop:
                print("Stopped after service error. Fix connectivity/quota; then resume with --retry-errors.", flush=True)
                break
            time.sleep(args.delay)
    print(json.dumps(write_reports(RESULTS, records, args.limit), indent=2))


if __name__ == "__main__":
    main()
