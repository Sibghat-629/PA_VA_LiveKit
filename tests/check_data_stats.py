import asyncio
import os
import sys
import aiosqlite

async def check():
    db_path = "agent_memory.db"
    if not os.path.exists(db_path):
        print(f"❌ Database {db_path} not found")
        return

    async with aiosqlite.connect(db_path) as db:
        async with db.execute("SELECT COUNT(*) FROM properties") as cursor:
            count = await cursor.fetchone()
            print(f"📊 Total Properties: {count[0]}")
        
        async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            count = await cursor.fetchone()
            print(f"👥 Total Users:      {count[0]}")
            
        async with db.execute("SELECT COUNT(*) FROM sessions") as cursor:
            count = await cursor.fetchone()
            print(f"🕒 Total Sessions:   {count[0]}")

        async with db.execute("SELECT city, COUNT(*) FROM properties GROUP BY city ORDER BY COUNT(*) DESC LIMIT 5") as cursor:
            print("\n📍 Top Cities in DB:")
            rows = await cursor.fetchall()
            for row in rows:
                print(f"   - {row[0]}: {row[1]} listings")

if __name__ == "__main__":
    asyncio.run(check())
