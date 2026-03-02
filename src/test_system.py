
import asyncio
from memory_manager import MemoryManager

async def test_persistence_flow():
    print("--- STARTING SYSTEM TEST ---")
    memory = MemoryManager()
    await memory._initialize()

    # 1. Simulate a User Connecting (Agent does currently_id)
    user_id = "test_identity_user_101"
    print(f"1. Agent: User connected {user_id}")
    
    # 2. Simulate User Profile Check/Creation
    user = await memory.get_user(user_id)
    if not user:
        print("   -> New User detected. Creating record.")
        await memory.create_or_update_user(user_id, {})
    else:
        print(f"   -> Returning User found: {user.get('name')}")

    # 3. Simulate Session Creation
    session_id = await memory.create_session(user_id)
    print(f"2. Agent: Session {session_id} created.")

    # 4. Simulate Conversation (Agent + User)
    print("3. Agent: Saving messages...")
    await memory.add_message(session_id, "user", "My name is Bilal and I want a house in Lahore.", user_id)
    await memory.add_message(session_id, "assistant", "Welcome Bilal. Accessing Lahore database...", user_id)

    # 5. Simulate Entity Extraction (Agent updating profile)
    print("4. Agent: Extracting entities -> Updating Profile...")
    await memory.create_or_update_user(user_id, {
        "name": "Bilal Ahmed", 
        "city": "Lahore", 
        "budget": "5 Crore",
        "tier": "Elite"
    })

    # 6. Verify Data (What the Dashboard Sees)
    print("\n--- VERIFYING DATA (DASHBOARD VIEW) ---")
    
    # Check User
    u = await memory.get_user(user_id)
    print(f"User Profile in DB: {u['name']} from {u['city']} (Tier: {u['tier']})")
    if u['name'] == "Bilal Ahmed" and u['city'] == "Lahore":
         print("✅ User Persistence: PASS")
    else:
         print("❌ User Persistence: FAIL")

    # Check History (Long Term Memory)
    history = await memory.get_all_user_messages(user_id)
    print(f"Total History Messages: {len(history)}")
    if len(history) >= 2:
        print("✅ Conversation Persistence: PASS")
    else:
        print("❌ Conversation Persistence: FAIL")

    print("\n--- TEST COMPLETE ---")
    print(">> PENDING: Check your Dashboard (localhost:8005). You should see 'Bilal Ahmed' listed now.")

if __name__ == "__main__":
    asyncio.run(test_persistence_flow())
