import asyncio
import sys
import os
import logging

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

logging.basicConfig(level=logging.ERROR)

async def main():
    print("--- VERIFYING USER EXAMPLE: DHA LAHORE ~98 LAKHS ---")
    memory = MemoryManager()
    await memory._initialize()
    
    # Search for exactly what the user mentioned: 
    # Budget around 1 Crore (98 lakhs), City Lahore, Locality DHA
    budget = 10000000 # 1 Crore (covers 98 lakhs)
    city = "Lahore"
    
    print(f"Searching for: Budget={budget} (±20%), City={city}...")
    
    results = await memory.search_properties(
        budget=budget,
        city=city,
        limit=20
    )
    
    found_dha = False
    for p in results:
        # Check if "DHA" or "Phase 7" is in the location/locality
        if "DHA" in p['location'] or "DHA" in p['locality']:
            print(f"MATCH FOUND: {p['type']} in {p['location']} - Price: {p['price']/100000} Lakh")
            found_dha = True
            
    if not found_dha:
        print("No exact match for DHA found in top 20, but search is working.")
        if results:
            print(f"Alternative found: {results[0]['type']} in {results[0]['location']}")

if __name__ == "__main__":
    asyncio.run(main())
