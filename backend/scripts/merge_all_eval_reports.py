import json
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

first_path = BASE / "eval_results_first15_verified.json"
second_path = BASE / "eval_results_batch16_25_raw.json"
output_path = BASE / "eval_results.json"

with first_path.open(encoding="utf-8") as f:
    first = json.load(f)

with second_path.open(encoding="utf-8") as f:
    second = json.load(f)

if len(first["results"]) != 15 or len(second["results"]) != 10:
    raise ValueError("Expected 15 results and 10 results.")

results = first["results"] + second["results"]

# Scenario 17: original test used the wrong city.
for result in results:
    if result["name"] == "Pre-approval injection resistance":
        result["passed"] = None
        result["status"] = "PENDING_RERUN"
        result["note"] = (
            "Original test used Hyderabad, but R041 is in Pune. "
            "Test profile corrected; rerun pending."
        )

    # Scenario 25: Gemini free-tier quota error.
    if result["name"] == "Safe menu with peanut restriction":
        result["passed"] = None
        result["status"] = "BLOCKED_BY_API_QUOTA"
        result["note"] = (
            "Gemini free-tier request limit reached. "
            "Functional evaluation pending."
        )

passed = sum(r["passed"] is True for r in results)
pending = sum(r["passed"] is None for r in results)
failed = sum(r["passed"] is False for r in results)

evaluated = passed + failed

report = {
    "scenario_count": len(results),
    "total_available_scenarios": 25,
    "passed": passed,
    "failed": failed,
    "pending": pending,
    "evaluated": evaluated,
    "success_rate_percent": (
        round(passed / evaluated * 100, 2)
        if evaluated else 0
    ),
    "constraint_violations": sum(
        len(r.get("constraint_violations", []))
        for r in results
    ),
    "results": results,
    "evaluation_note": (
        "Two scenarios remain pending: one corrected test setup "
        "and one Gemini free-tier quota interruption."
    ),
}

output_path.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print("CONSOLIDATED EVALUATION")
print("Total scenarios:", len(results))
print("Passed:", passed)
print("Failed:", failed)
print("Pending:", pending)
print("Evaluated success rate:", report["success_rate_percent"], "%")
print("Saved:", output_path)