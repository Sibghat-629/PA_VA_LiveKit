import asyncio
import os
import sys

# Add src to path
sys.path.append(os.path.join(os.getcwd(), "src"))

from memory_manager import MemoryManager

async def verify():
    memory = MemoryManager()
    print("Initializing MemoryManager...")
    await memory._initialize()
    
    import sqlite3
    conn = sqlite3.connect(memory.db_path)
    cursor = conn.cursor()
    cursor.execute("PRAGMA table_info(users)")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"Columns in 'users': {columns}")
    
    expected = ['property_type', 'area_marla', 'bedrooms', 'tier']
    missing = [col for col in expected if col not in columns]
    if not missing:
        print("✅ SUCCESS: Schema is correct.")
    else:
        print(f"❌ FAILURE: Missing {missing}")
    conn.close()

if __name__ == "__main__":
    asyncio.run(verify())
