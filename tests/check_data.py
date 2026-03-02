import asyncio
import sys
import os
import logging
from pprint import pprint

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

logging.basicConfig(level=logging.INFO)

async def main():
    print("--- DATABASE INSPECTION ---")
    memory = MemoryManager(db_path="agent_memory.db")
    
    print("\n1. All Users:")
    users = await memory.get_all_users()
    for u in users:
        print(f"   - [{u['user_id']}] Name: {u['name']}, City: {u['city']}, Updated: {u.get('created_at')}")

    print("\n2. Recent Sessions (last 5):")
    # We need to manually query sessions as get_user_sessions requires user_id
    import aiosqlite
    async with aiosqlite.connect("agent_memory.db") as db:
        async with db.execute("SELECT session_id, user_id, created_at, duration FROM sessions ORDER BY session_id DESC LIMIT 5") as cursor:
            rows = await cursor.fetchall()
            for r in rows:
                print(f"   - Session {r[0]} | User: {r[1]} | Time: {r[2]}")
                
    print("\n3. Recent Messages (last 10):")
    async with aiosqlite.connect("agent_memory.db") as db:
        async with db.execute("SELECT session_id, role, content FROM messages ORDER BY id DESC LIMIT 10") as cursor:
            rows = await cursor.fetchall()
            for r in rows:
                print(f"   - [Sess {r[0]}] {r[1]}: {r[2][:50]}...")

if __name__ == "__main__":
    asyncio.run(main())
