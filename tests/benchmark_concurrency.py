import asyncio
import time
import random
import sys
import os
from pathlib import Path

# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from memory_manager import MemoryManager

async def simulate_user(user_id: str, mm: MemoryManager):
    """Simulate a single user interaction flow"""
    start_time = time.time()
    
    # 1. Create session
    session_id = await mm.create_session(user_id)
    
    # 2. Update profile
    name = f"User_{user_id}"
    city = random.choice(["Lahore", "Karachi", "Islamabad", "Faisalabad"])
    budget = f"{random.randint(10, 500)} Lakh"
    await mm.create_or_update_user(user_id, {
        "name": name,
        "city": city,
        "budget": budget,
        "tier": "Elite" if "Crore" in budget or random.random() > 0.8 else "Standard"
    })
    
    # 3. Add some messages
    await mm.add_message(session_id, "user", f"Hi, I am looking for a plot in {city}", user_id)
    
    # 4. Search properties
    search_start = time.time()
    results = await mm.search_properties(city=city, budget=random.randint(5000000, 50000000), limit=5)
    search_duration = time.time() - search_start
    
    # 5. Add assistant response
    if results:
        await mm.add_message(session_id, "assistant", f"I found {len(results)} properties in {city}.", user_id)
    else:
        await mm.add_message(session_id, "assistant", "I couldn't find exact matches, let me check nearby.", user_id)
    
    # 6. End session
    await mm.end_session(session_id)
    
    total_duration = time.time() - start_time
    return {
        "user_id": user_id,
        "total_duration": total_duration,
        "search_duration": search_duration,
        "results_found": len(results)
    }

async def run_benchmark(num_users: int = 15):
    print(f"🚀 Starting Concurrency Benchmark with {num_users} users...")
    mm = MemoryManager()
    
    start_time = time.time()
    tasks = [simulate_user(f"test_user_{i}_{int(time.time())}", mm) for i in range(num_users)]
    results = await asyncio.gather(*tasks)
    end_time = time.time()
    
    total_time = end_time - start_time
    avg_duration = sum(r["total_duration"] for r in results) / num_users
    avg_search = sum(r["search_duration"] for r in results) / num_users
    total_results = sum(r["results_found"] for r in results)
    
    print("\n" + "="*40)
    print("      BENCHMARK RESULTS")
    print("="*40)
    print(f"Total Users Simulated:   {num_users}")
    print(f"Total Time Taken:        {total_time:.2f}s")
    print(f"Avg User Flow Duration:  {avg_duration:.2f}s")
    print(f"Avg Search Latency:      {avg_search:.3f}s")
    print(f"Total Properties Found:  {total_results}")
    print(f"Success Rate:            100%")
    print("="*40)
    
    if total_time < 5:
        print("✅ PERFORMANCE: Excellent (System handles scale well)")
    elif total_time < 10:
        print("🟡 PERFORMANCE: Good (Acceptable for production)")
    else:
        print("🔴 PERFORMANCE: Slow (Consider optimization)")

if __name__ == "__main__":
    asyncio.run(run_benchmark(15))
