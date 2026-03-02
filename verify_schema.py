import sqlite3
import os

db_path = "agent_memory.db"
if not os.path.exists(db_path):
    print(f"Error: {db_path} not found.")
else:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("Checking 'users' table columns...")
    cursor.execute("PRAGMA table_info(users)")
    columns = [row[1] for row in cursor.fetchall()]
    print(f"Columns found: {columns}")
    
    expected = ['property_type', 'area_marla', 'bedrooms', 'tier']
    missing = [col for col in expected if col not in columns]
    
    if not missing:
        print("✅ SUCCESS: All new columns found in 'users' table.")
    else:
        print(f"❌ FAILURE: Missing columns: {missing}")
    
    conn.close()
