import asyncio
import os
import sys
import sqlite3

# Add src to path
sys.path.append(os.path.join(os.getcwd(), "src"))

from memory_manager import MemoryManager

async def test_search():
    memory = MemoryManager()
    await memory._initialize()
    
    conn = sqlite3.connect(memory.db_path)
    cursor = conn.cursor()
    
    # Check properties count
    cursor.execute("SELECT COUNT(*) FROM properties")
    count = cursor.fetchone()[0]
    print(f"Total properties in DB: {count}")
    
    if count == 0:
        print("❌ FAILURE: Properties table is empty!")
        return

    # Check some random properties
    cursor.execute("SELECT city, price, locality FROM properties LIMIT 5")
    rows = cursor.fetchall()
    print("\nSample properties:")
    for row in rows:
        print(f"City: {row[0]}, Price: {row[1]}, Locality: {row[2]}")

    # Test MemoryManager search
    print("\nTesting MemoryManager.search_properties(city='Lahore', budget=15000000)...")
    results = await memory.search_properties(city="Lahore", budget=15000000, limit=3)
    print(f"Found {len(results)} matches.")
    for i, res in enumerate(results, 1):
        print(f"{i}. {res['type']} in {res['city']}, Price: {res['price']}")
    
    conn.close()

if __name__ == "__main__":
    asyncio.run(test_search())
