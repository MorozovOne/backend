import asyncio

from dotenv import load_dotenv

from app.db.init_db import init_db

load_dotenv()

async def main() -> None:
    await init_db()


if __name__ == "__main__":
    asyncio.run(main())
