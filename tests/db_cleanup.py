import asyncio
import sys
import os
import logging
import aiosqlite

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from memory_manager import MemoryManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DBCleanup")

async def main():
    logger.info("--- CLEANING DATABASE & CONSOLIDATING HISTORY ---")
    memory = MemoryManager()
    await memory._initialize()
    
    target_name = "Osman"
    target_user_id = "user_osman_main"
    
    async with aiosqlite.connect(memory.db_path) as db:
        # 1. Ensure Target User Exists
        await db.execute("""
            INSERT OR IGNORE INTO users (user_id, name, city, budget, created_at, updated_at)
            VALUES (?, ?, 'Lahore', '1 Crore', 0, 0)
        """, (target_user_id, target_name))
        
        # 2. Find all "Unknown" users (Name is NULL or 'Unknown')
        async with db.execute("SELECT user_id FROM users WHERE name IS NULL OR name = 'Unknown'") as cursor:
            unknown_users = await cursor.fetchall()
            
        logger.info(f"Found {len(unknown_users)} unknown/temporary profiles.")
        
        merge_count = 0
        for (uid,) in unknown_users:
            if uid == target_user_id: continue
            
            # Check if they have messages
            async with db.execute("SELECT COUNT(*) FROM messages WHERE user_id = ?", (uid,)) as cur:
                msg_count = (await cur.fetchone())[0]
            
            if msg_count > 0:
                # MERGE content to Osman
                logger.info(f"Merging history from {uid} ({msg_count} msgs) -> {target_name}")
                await db.execute("UPDATE sessions SET user_id = ? WHERE user_id = ?", (target_user_id, uid))
                await db.execute("UPDATE messages SET user_id = ? WHERE user_id = ?", (target_user_id, uid))
                merge_count += 1
            
            # Delete the unknown user record
            await db.execute("DELETE FROM users WHERE user_id = ?", (uid,))
            
        await db.commit()
    
    logger.info("------------------------------------------------")
    logger.info(f"✓ Consolidated {merge_count} user histories into '{target_name}'.")
    logger.info("✓ Deleted empty/temporary profiles.")
    logger.info("✓ Dashboard should now look clean.")

if __name__ == "__main__":
    asyncio.run(main())
