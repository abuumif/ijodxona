import asyncio
import os
import uvicorn
from dotenv import load_dotenv

load_dotenv()

async def run_web():
    port = int(os.getenv("PORT", "8000"))
    config = uvicorn.Config("server:app", host="0.0.0.0", port=port, log_level="info")
    server = uvicorn.Server(config)
    await server.serve()

async def run_bot():
    token = os.getenv("BOT_TOKEN", "")
    if not token or token == "BU_YERGA_BOT_TOKEN_YOZING":
        print("BOT_TOKEN kiritilmagan.")
        return
    from bot.bot import main as bot_main
    await bot_main()

async def main():
    await asyncio.gather(run_web(), run_bot())

if __name__ == "__main__":
    asyncio.run(main())
