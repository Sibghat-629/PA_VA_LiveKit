import asyncio
import sys
import os
import logging
from pprint import pprint

# Add src to path
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

logging.basicConfig(level=logging.ERROR)

async def main():
    print("--- SEARCH VERIFICATION ---")
    memory = MemoryManager(db_path="agent_memory.db")
    # Force load checks
    results = await memory.search_properties(city="Lahore", limit=3)
    
    if results:
        print(f"SUCCESS: Found {len(results)} properties.")
        for p in results:
            print(f"- {p['type']} in {p['locality']} ({p['area_marla']} marla): {p['price']/100000} Lakh")
    else:
        print("FAILURE: No properties found.")

if __name__ == "__main__":
    asyncio.run(main())
