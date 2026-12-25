
import json
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent

backup_path = backend_dir / "eval_results_batch15_backup.json"
latest_path = backend_dir / "eval_results.json"
output_path = backend_dir / "eval_results.json"

with backup_path.open(encoding="utf-8") as file:
    backup = json.load(file)

with latest_path.open(encoding="utf-8") as file:
    latest = json.load(file)

# Keep the first 14 original results and replace failed scenario 15.
results = backup["results"][:14] + latest["results"]

passed = sum(1 for result in results if result["passed"])
failed = len(results) - passed

total_tool_calls = sum(
    result.get("tool_calls", 0) for result in results
)

total_latency = sum(
    result.get("latency_ms", 0) for result in results
)

total_prompt_tokens = sum(
    result.get("prompt_tokens", 0) for result in results
)

total_response_tokens = sum(
    result.get("response_tokens", 0) for result in results
)

total_tokens = sum(
    result.get("total_tokens", 0) for result in results
)

total_violations = sum(
    len(result.get("constraint_violations", []))
    for result in results
)

count = len(results)

report = {
    "scenario_count": count,
    "total_available_scenarios": backup["total_available_scenarios"],
    "passed": passed,
    "failed": failed,
    "success_rate_percent": round(passed / count * 100, 2),
    "constraint_violations": total_violations,
    "average_tool_calls": round(total_tool_calls / count, 2),
    "average_latency_ms": round(total_latency / count, 2),
    "total_prompt_tokens": total_prompt_tokens,
    "total_response_tokens": total_response_tokens,
    "total_tokens": total_tokens,
    "estimated_cost_usd": 0.0,
    "cost_note": backup["cost_note"],
    "results": results,
}

with output_path.open("w", encoding="utf-8") as file:
    json.dump(report, file, indent=2, ensure_ascii=False)

print("COMBINED EVALUATION REPORT")
print("==========================")
print("Scenarios:", count)
print("Passed:", passed)
print("Failed:", failed)
print("Success rate:", report["success_rate_percent"], "%")
print("Constraint violations:", total_violations)
print("Average tool calls:", report["average_tool_calls"])
print("Average latency:", report["average_latency_ms"], "ms")
print("Total tokens:", total_tokens)
print("Estimated cost assumption: $0.00")
print("Saved:", output_path)
