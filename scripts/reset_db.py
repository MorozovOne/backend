# scripts/reset_db.py
import asyncio
from dotenv import load_dotenv

load_dotenv()  # сначала

from app.db.init_db import drop_db, init_db  # потом импорт


async def main() -> None:
    await drop_db()
    await init_db()


if __name__ == "__main__":
    asyncio.run(main())
