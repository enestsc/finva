import asyncio
import asyncpg
import os
from app.core.config import settings

async def test():
    try:
        url = settings.DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")
        print("Testing connection to:", url.split("@")[-1])
        conn = await asyncpg.connect(url)
        print("Connected!")
        await conn.execute("SELECT 1")
        print("DB CONNECTION SUCCESSFUL")
        await conn.close()
    except Exception as e:
        print("DB ERROR:", e)

if __name__ == "__main__":
    asyncio.run(test())
