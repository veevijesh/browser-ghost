import asyncio
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel
from browser_use import Agent, Browser, ChatGoogle

load_dotenv()

class Book(BaseModel):
    title: str
    price: float
    rating: int
    url: str

class BookList(BaseModel):
    books: list[Book]

async def main():
    # Make a new folder for this run, like runs/2026-12-08_10-05-30
    run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir = Path("runs") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    agent = Agent(
        task=(
            "Go to books.toscrape.com, open the Travel category, "
            "and find the 3 cheapest books. For each, give the title, "
            "price as a number in pounds, star rating from 1 to 5, "
            "and the full URL of the book's page."
        ),
        llm=ChatGoogle(model="gemini-3-flash-preview"),
        browser=Browser(
            headless=False,
            executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        ),
        output_model_schema=BookList,
        generate_gif=str(run_dir / "replay.gif"),  # 🎥 video of the run
    )
    history = await agent.run()

    # 📔 Save the full diary
    history.save_to_file(str(run_dir / "history.json"))

    # 📊 Save a short summary
    result = history.structured_output
    summary = {
        "run_id": run_id,
        "success": result is not None,
        "steps": history.number_of_steps(),
        "seconds": round(history.total_duration_seconds(), 1),
        "errors": [e for e in history.errors() if e],
        "answer": result.model_dump() if result else None,
    }
    with open(run_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\n📁 Saved everything to {run_dir}")
    print(f"Steps: {summary['steps']} | Time: {summary['seconds']}s | Errors: {len(summary['errors'])}")

asyncio.run(main())