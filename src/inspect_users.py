
import sqlite3
import os

# Connect to database in the parent directory
db_path = os.path.join(os.path.dirname(__file__), "..", "agent_memory.db")
print(f"Connecting to {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT user_id, name, city, budget FROM users")
    rows = cursor.fetchall()

    print(f"Found {len(rows)} users:")
    for row in rows:
        print(f"ID: {row[0]}")
        print(f"  Name:   {row[1]}")
        print(f"  City:   {row[2]}")
        print(f"  Budget: {row[3]}")
        print("-" * 30)

    conn.close()
except Exception as e:
    print(f"Error: {e}")
