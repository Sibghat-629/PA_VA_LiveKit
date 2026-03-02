import asyncio
import sys
import os
import logging

# Ensure we can import from src
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PersistenceTest")

async def main():
    logger.info("--- VERIFYING LONG-TERM MEMORY ---")
    
    # 1. Connect to DB
    memory = MemoryManager()
    await memory._initialize()
    
    # 2. Simulate User Connection & Interaction
    test_user_id = "verify_persistence_user"
    
    # Update Name (Simulate extraction)
    await memory.create_or_update_user(test_user_id, {
        "name": "Osman",
        "city": "Lahore"
    })
    
    # Create Session
    session_id = await memory.create_session(test_user_id)
    
    # Add Conversation
    await memory.add_message(session_id, "user", "My name is Osman.", test_user_id)
    await memory.add_message(session_id, "assistant", "Hello Osman!", test_user_id)
    
    logger.info("✓ Written data to database.")
    
    # 3. VERIFY: Read it back purely from DB (like a fresh restart)
    logger.info("--- READING BACK FROM DB ---")
    
    # Check User Profile
    user = await memory.get_user(test_user_id)
    if user and user["name"] == "Osman":
        logger.info(f"PASS: User Name Remembered: {user['name']}")
    else:
        logger.error(f"FAIL: User Name NOT Found. Got: {user}")
        
    # Check Conversation History
    history = await memory.get_all_user_messages(test_user_id)
    if len(history) >= 2:
        logger.info(f"PASS: Conversation History Remembered ({len(history)} msgs)")
        for msg in history[:2]:
            logger.info(f"  - [{msg['role']}] {msg['content']}")
    else:
        logger.error(f"FAIL: History NOT Found. Got: {history}")

if __name__ == "__main__":
    asyncio.run(main())
