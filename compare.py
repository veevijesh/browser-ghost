import json
from collections import defaultdict
from pathlib import Path
from checker import check

# 📝 The current answer key
TASKS = {t["id"]: t for t in json.loads(Path("tasks.json").read_text(encoding="utf-8"))}

def grade(r):
    t = TASKS[r["id"]]
    return check(r["answer"], t["expected"], t["type"])

# 📂 Read every report and group runs by experiment
runs = defaultdict(list)
for path in sorted(Path("evals").glob("report_*.json")):
    report = json.loads(path.read_text(encoding="utf-8"))
    results = [r for r in report["results"] if r["id"] in TASKS]
    if len(results) != len(TASKS):
        continue  # skip old exams that used different questions
    visual = [r for r in results if TASKS[r["id"]]["skill"] == "visual"]
    ran = [r for r in results if not r.get("crashed")]
    runs[report.get("experiment", "baseline")].append({
        "pass_rate": 100 * sum(grade(r) for r in results) / len(results),
        "visual_passed": sum(grade(r) for r in visual),
        "visual_total": len(visual),
        "avg_seconds": sum(r["seconds"] for r in ran) / len(ran) if ran else 0,
        "crashes": sum(bool(r.get("crashed")) for r in results),
    })

# 📊 Build the markdown table
lines = [
    "| Setup | Runs | Pass rate per run | Mean pass rate | Visual correct | Avg time per task | Crashes |",
    "|---|---|---|---|---|---|---|",
]
for name, rs in runs.items():
    per_run = ", ".join(f"{r['pass_rate']:.0f}%" for r in rs)
    mean = sum(r["pass_rate"] for r in rs) / len(rs)
    vis = f"{sum(r['visual_passed'] for r in rs)}/{sum(r['visual_total'] for r in rs)}"
    secs = sum(r["avg_seconds"] for r in rs) / len(rs)
    crashes = sum(r["crashes"] for r in rs)
    lines.append(f"| {name} | {len(rs)} | {per_run} | {mean:.1f}% | {vis} | {secs:.1f}s | {crashes} |")

table = "\n".join(lines)
print(table)
Path("evals/RESULTS.md").write_text(table + "\n", encoding="utf-8")
print("\n📁 Saved to evals/RESULTS.md")