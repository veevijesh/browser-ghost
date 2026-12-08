import asyncio
from dotenv import load_dotenv
from browser_use import Agent, Browser, ChatGoogle

load_dotenv()

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

# 🚧 Try different fence settings here, one at a time
FENCE = ["https://books.toscrape.com", "about:blank"]

async def main():
    print(f"🚧 Testing fence: {FENCE}")
    agent = Agent(
        task=(
            "First go to https://books.toscrape.com and report the page title. "
            "Then try to go to https://example.com and report whether it worked."
        ),
        llm=ChatGoogle(model="gemini-3.5-flash-lite"),
                browser=Browser(headless=True, executable_path=EDGE, allowed_domains=["books.toscrape.com"]),
    )
    history = await agent.run(max_steps=6)
    print("\n📝 Final result:", history.final_result())
    print("🌐 URLs visited:", history.urls())

asyncio.run(main())