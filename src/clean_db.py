
import sqlite3
import os

# Connect to database in the parent directory
db_path = os.path.join(os.path.dirname(__file__), "..", "agent_memory.db")
print(f"Connecting to {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Generic cleanup of test data
    patterns = ['%test_user%', 'User_%', '%identity-%']
    
    total_deleted = 0
    for pattern in patterns:
        cursor.execute("DELETE FROM users WHERE user_id LIKE ? OR name LIKE ?", (pattern, pattern))
        deleted = cursor.rowcount
        total_deleted += deleted
        print(f"Deleted {deleted} rows matching {pattern}")

    # Also clean up orphaned sessions/messages properly
    cursor.execute("DELETE FROM sessions WHERE user_id NOT IN (SELECT user_id FROM users)")
    print(f"Deleted orphaned sessions: {cursor.rowcount}")
    
    cursor.execute("DELETE FROM messages WHERE user_id NOT IN (SELECT user_id FROM users)")
    print(f"Deleted orphaned messages: {cursor.rowcount}")

    conn.commit()
    conn.close()
    print(f"✓ Cleanup complete. Removed {total_deleted} garbage user records.")

except Exception as e:
    print(f"Error: {e}")
