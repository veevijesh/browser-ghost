import json
import sys
from pathlib import Path
from checker import check

# 📝 The answer key
TASKS = {t["id"]: t for t in json.loads(Path("tasks.json").read_text(encoding="utf-8"))}

# 📂 Use the report given in the command, or the newest one
report_path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(Path("evals").glob("report_*.json"))[-1]
report = json.loads(report_path.read_text(encoding="utf-8"))
print(f"🔁 Re-grading {report_path}\n")

passed, total, by_skill = 0, 0, {}
for r in report["results"]:
    t = TASKS.get(r["id"])
    if not t:
        continue  # question not in the current answer key
    new = check(r["answer"], t["expected"], t["type"])
    changed = "  🔁 CHANGED" if new != r["passed"] else ""
    print(f"{'✅' if new else '❌'} {r['id']}: answer={r['answer']!r} expected={t['expected']!r}{changed}")

    total += 1
    passed += new
    s = by_skill.setdefault(t["skill"], {"passed": 0, "total": 0})
    s["total"] += 1
    s["passed"] += new

print("\n" + "=" * 50)
print(f"🎓 NEW SCORE: {passed}/{total} ({round(100 * passed / total, 1)}%)  (was {report['passed']}/{len(report['results'])})")
for skill, s in by_skill.items():
    print(f"   🧩 {skill}: {s['passed']}/{s['total']}")