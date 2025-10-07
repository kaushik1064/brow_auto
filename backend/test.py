from browser_use.llm import ChatGoogle
from browser_use import Agent
from dotenv import load_dotenv
import os
os.environ["GOOGLE_API_KEY"] = "AIzaSyC6gio_uYbwPit9og_VcH9zVDH9eZpthHQ"
load_dotenv()

import asyncio

llm = ChatGoogle(model="gemini-2.0-flash-exp")

async def main():
    agent = Agent(
        task="go to ajio website and login with number 9381880485 and ask me for the otp once you clicked continue after entering number",
        llm=llm,
    )
    result = await agent.run()
    print(result)

asyncio.run(main())