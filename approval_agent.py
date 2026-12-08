import asyncio
from dotenv import load_dotenv
from browser_use import Agent, Browser, ChatGoogle, Tools

load_dotenv()

tools = Tools()

# 🛑 Safety lock 1: a "permission button" the robot can press
@tools.action(description=(
    "Ask the human for permission before submitting a form or doing anything "
    "that cannot be undone. Give a short summary of what you are about to do."
))
async def ask_human_approval(summary: str) -> str:
    print("\n" + "=" * 50)
    print("🤖 The robot wants to do this:")
    print(summary)
    print("=" * 50)
    answer = await asyncio.to_thread(input, "Allow it? (yes/no): ")
    if answer.strip().lower() in ("yes", "y"):
        return "Human APPROVED. You may continue."
    return "Human DENIED. Do NOT submit. Stop and report that it was denied."

async def main():
    agent = Agent(
        task=(
            "Go to https://httpbin.org/forms/post and fill in the pizza order form: "
            "customer name 'Test User', telephone '9999999999', email 'test@example.com', "
            "size Medium, toppings Bacon and Extra Cheese, "
            "delivery instructions 'Ring the bell twice'. "
            "Before clicking the submit button, you MUST call ask_human_approval "
            "with a summary of the filled form. Only submit if approved."
        ),
                llm=ChatGoogle(model="gemini-3.5-flash-lite"),
        fallback_llm=ChatGoogle(model="gemini-3.1-flash-lite"),
        browser=Browser(
            headless=False,
            executable_path=r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                       allowed_domains=["httpbin.org"],  # 🚧 Safety lock 2: the fence
        ),
        tools=tools,
    )
    history = await agent.run()
    print("\n📝 Final result:", history.final_result())

asyncio.run(main())