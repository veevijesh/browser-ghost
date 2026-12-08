import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel
from browser_use import Agent, Browser, ChatGoogle
from checker import check
from rating_tool import tools as rating_tools

load_dotenv()

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.1-flash-lite"

# 🔬 Experiment switch: True = robot gets the rating tool, False = baseline
USE_RATING_TOOL = True
EXPERIMENT = "rating_tool" if USE_RATING_TOOL else "baseline"

# 📝 Load the exam questions made by ground_truth.py
TASKS = json.loads(Path("tasks.json").read_text(encoding="utf-8"))

# The robot's answer sheet: just one box
class Answer(BaseModel):
    answer: str

# 🤖 Give the robot one question
async def run_task(t):
    extra = {"tools": rating_tools} if USE_RATING_TOOL else {}
    agent = Agent(
        task=t["task"] + " Reply with only the answer value.",
        llm=ChatGoogle(model=MODEL),
        fallback_llm=ChatGoogle(model=FALLBACK_MODEL),
        browser=Browser(headless=True, executable_path=EDGE),
        output_model_schema=Answer,
        **extra,
    )
    start = time.time()
    answer, steps, errors = None, 0, 0
    crashed, crash_reason = False, None
    try:
        history = await agent.run(max_steps=15)
        out = history.structured_output
        answer = out.answer if out else None
        steps = history.number_of_steps()
        errors = len([e for e in history.errors() if e])
    except Exception as e:
        crashed = True
        crash_reason = f"{type(e).__name__}: {str(e)[:200]}"
        print(f"   💥 Crashed: {crash_reason}")
    return {
        "id": t["id"],
        "skill": t["skill"],
        "expected": t["expected"],
        "answer": answer,
        "passed": check(answer, t["expected"], t["type"]),
        "crashed": crashed,
        "crash_reason": crash_reason,
        "steps": steps,
        "seconds": round(time.time() - start, 1),
        "errors": errors,
    }

async def main():
    print(f"🔬 Experiment: {EXPERIMENT}")
    results = []
    for i, t in enumerate(TASKS, 1):
        print(f"\n📝 [{i}/{len(TASKS)}] {t['id']}")
        r = await run_task(t)
        mark = "💥" if r["crashed"] else ("✅" if r["passed"] else "❌")
        print(f"   {mark} answer={r['answer']!r} expected={r['expected']!r} "
              f"steps={r['steps']} time={r['seconds']}s")
        results.append(r)
        await asyncio.sleep(15)  # let Edge fully close + stay under the per-minute limit

    # 📊 The report card
    n = len(results)
    passed = sum(r["passed"] for r in results)
    crashed = sum(r["crashed"] for r in results)
    wrong = n - passed - crashed
    ran = [r for r in results if not r["crashed"]]  # only count real attempts

    # 🧩 Score per skill
    by_skill = {}
    for r in results:
        s = by_skill.setdefault(r["skill"], {"passed": 0, "total": 0})
        s["total"] += 1
        s["passed"] += r["passed"]

    report = {
        "date": datetime.now().isoformat(timespec="seconds"),
        "experiment": EXPERIMENT,
        "model": MODEL,
        "fallback_model": FALLBACK_MODEL,
        "pass_rate": round(100 * passed / n, 1),
        "passed": passed,
        "wrong_answers": wrong,
        "crashes": crashed,
        "avg_steps": round(sum(r["steps"] for r in ran) / len(ran), 1) if ran else 0,
        "avg_seconds": round(sum(r["seconds"] for r in ran) / len(ran), 1) if ran else 0,
        "by_skill": by_skill,
        "results": results,
    }
    Path("evals").mkdir(exist_ok=True)
    out_file = Path("evals") / f"report_{datetime.now():%Y-%m-%d_%H-%M-%S}_{EXPERIMENT}.json"
    out_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n" + "=" * 50)
    print(f"🔬 Experiment: {EXPERIMENT}")
    print(f"🎓 SCORE: {passed}/{n} ({report['pass_rate']}%) | ❌ wrong: {wrong} | 💥 crashed: {crashed}")
    print(f"👣 Avg steps: {report['avg_steps']} | ⏱️ Avg time: {report['avg_seconds']}s")
    for skill, s in by_skill.items():
        print(f"   🧩 {skill}: {s['passed']}/{s['total']}")
    print(f"📁 Report saved to {out_file}")

asyncio.run(main())