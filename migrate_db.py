import sqlite3
import os

db_path = "agent_memory.db"
if not os.path.exists(db_path):
    print(f"Database {db_path} not found.")
else:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        print("Adding columns to live_events table...")
        cursor.execute("ALTER TABLE live_events ADD COLUMN tokens INTEGER")
    except sqlite3.OperationalError:
        print("Column 'tokens' already exists or error occurred.")
        
    try:
        cursor.execute("ALTER TABLE live_events ADD COLUMN cost REAL")
    except sqlite3.OperationalError:
        print("Column 'cost' already exists or error occurred.")
        
    try:
        cursor.execute("ALTER TABLE live_events ADD COLUMN latency REAL")
    except sqlite3.OperationalError:
        print("Column 'latency' already exists or error occurred.")
        
    try:
        cursor.execute("ALTER TABLE live_events ADD COLUMN is_hallucination INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        print("Column 'is_hallucination' already exists or error occurred.")
        
    conn.commit()
    conn.close()
    print("Migration complete!")
