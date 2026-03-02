import asyncio
import sys
import os
import logging
import time

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))
from memory_manager import MemoryManager

logging.basicConfig(level=logging.ERROR)

async def main():
    print("--- VERIFYING 'WHAT DID I BUY?' MEMORY ---")
    memory = MemoryManager()
    await memory._initialize()
    
    test_user_id = "buyer_user_123"
    
    # 1. Simulate a past conversation where user buys something
    print(f"1. Simulating purchase conversation for {test_user_id}...")
    await memory.create_or_update_user(test_user_id, {"name": "Buyer"})
    sess_id = await memory.create_session(test_user_id)
    
    await memory.add_message(sess_id, "user", "I want to buy the 10 Marla house in DHA Phase 6 for 2 Crores.", test_user_id)
    await memory.add_message(sess_id, "assistant", "Excellent choice! I have marked that property as sold to you.", test_user_id)
    await memory.end_session(sess_id)
    
    # 2. Simulate a NEW session (Agent Restart)
    print("2. Starting NEW session and checking memory retrieval...")
    
    # Agent fetches history...
    history = await memory.get_all_user_messages(test_user_id, limit=20)
    
    # Check if the purchase info is in the retrieved history
    found_purchase = False
    for msg in history:
        if "10 Marla house in DHA Phase 6" in msg['content']:
            found_purchase = True
            print(f"   MATCH FOUND in history: '{msg['content']}'")
            break
            
    if found_purchase:
        print("✅ SUCCESS: Agent successfully recalled the purchase details from the database.")
    else:
        print("❌ FAIL: Purchase details not found in history.")

if __name__ == "__main__":
    asyncio.run(main())
