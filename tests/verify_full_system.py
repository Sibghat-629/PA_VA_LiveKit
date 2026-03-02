import asyncio
import sys
import os
import logging
import json

# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

# Setup logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("Verification")

async def main():
    logger.info("Starting System Health Check...")
    
    # Initialize Memory
    memory = MemoryManager(db_path="agent_memory.db")
    await memory._initialize()
    logger.info("✓ Memory Initialized")

    # 1. Persistence Check
    logger.info("--- Testing Persistence ---")
    user_id = "test_user_verification"
    session_id = await memory.create_session(user_id)
    
    # Create/Update User
    await memory.create_or_update_user(user_id, {
        "name": "Test User",
        "city": "Lahore",
        "budget": "10000000"
    })
    
    # Add Messages
    await memory.add_message(session_id, "user", "I am looking for a house in Lahore", user_id)
    await memory.add_message(session_id, "assistant", "I can help with that.", user_id)
    
    # Retrieve
    messages = await memory.get_session_messages(session_id)
    user = await memory.get_user(user_id)
    
    if len(messages) == 2 and user["name"] == "Test User":
        logger.info(f"✓ Persistence Working: Found {len(messages)} messages and user {user['name']}")
    else:
        logger.error(f"❌ Persistence Failed: Found {len(messages)} messages. User: {user}")

    # 2. Property Extraction Check
    logger.info("--- Testing Property Extraction ---")
    # Search for something likely to exist
    results = await memory.search_properties(city="Lahore", limit=5)
    
    if results and len(results) > 0:
        logger.info(f"✓ Property Extraction Working: Found {len(results)} properties in Lahore")
        logger.info(f"  Sample: {results[0]['type']} at {results[0]['location']} - {results[0]['price']}")
    else:
        # Try a broader search just in case
        results = await memory.search_properties(limit=1)
        if results:
             logger.info(f"✓ Property Extraction Working (Broader Search): Found {len(results)} properties")
        else:
             logger.error("❌ Property Extraction Failed: No properties found. Check CSV loading.")
             # Check if table exists
             import sqlite3
             conn = sqlite3.connect("agent_memory.db")
             cursor = conn.cursor()
             try:
                 cursor.execute("SELECT Count(*) FROM properties")
                 count = cursor.fetchone()[0]
                 logger.info(f"  DB Debug: 'properties' table has {count} rows.")
             except Exception as e:
                 logger.error(f"  DB Debug: Error querying properties table: {e}")
             conn.close()

    # 3. Dashboard Data Logic Check
    logger.info("--- Testing Dashboard Data Logic ---")
    stats = await memory.get_user_stats(user_id)
    if stats["total_sessions"] > 0 and stats["total_messages"] > 0:
        logger.info(f"✓ Dashboard Stats Logic Working: {stats}")
    else:
        logger.error(f"❌ Dashboard Stats Logic Failed: {stats}")

    logger.info("--- Verification Complete ---")

if __name__ == "__main__":
    asyncio.run(main())
