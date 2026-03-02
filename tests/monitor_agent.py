import asyncio
import os
import sys
import time
from datetime import datetime
import aiosqlite

# Colors for terminal
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

async def monitor():
    db_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agent_memory.db")
    
    print(f"{Colors.HEADER}{Colors.BOLD}🔍 Property Advisor - Real-time Agent Monitor{Colors.ENDC}")
    print(f"Monitoring: {db_path}")
    print(f"Waiting for activity... (CTRL+C to stop)\n")
    
    last_msg_id = 0
    last_user_update = time.time()
    
    # Initialize last_msg_id to current max
    try:
        async with aiosqlite.connect(db_path) as db:
            async with db.execute("SELECT MAX(id) FROM messages") as cursor:
                row = await cursor.fetchone()
                if row and row[0]:
                    last_msg_id = row[0]
    except Exception:
        pass

    while True:
        try:
            async with aiosqlite.connect(db_path) as db:
                db.row_factory = aiosqlite.Row
                
                # Check for new messages
                async with db.execute("SELECT * FROM messages WHERE id > ? ORDER BY id ASC", (last_msg_id,)) as cursor:
                    rows = await cursor.fetchall()
                    for row in rows:
                        timestamp = datetime.fromtimestamp(row['timestamp']).strftime('%H:%M:%S')
                        role = row['role'].upper()
                        content = row['content']
                        
                        color = Colors.OKBLUE if role == "USER" else Colors.OKGREEN
                        if role == "TOOL": color = Colors.WARNING
                        
                        print(f"[{timestamp}] {color}{Colors.BOLD}{role}:{Colors.ENDC} {content}")
                        last_msg_id = row['id']
                
                # Check for profile updates (simplified: just showing most recent 5 updated users)
                async with db.execute("SELECT * FROM users ORDER BY updated_at DESC LIMIT 5") as cursor:
                    users = await cursor.fetchall()
                    # We could implement a logic to only show if changed, but for now just poll
                    # (In a real system we'd compare with a local cache)
                    pass
                
        except Exception as e:
            # Table might not exist yet if it's a fresh start
            if "no such table" not in str(e).lower():
                print(f"{Colors.FAIL}Error: {e}{Colors.ENDC}")
        
        await asyncio.sleep(1)

if __name__ == "__main__":
    try:
        asyncio.run(monitor())
    except KeyboardInterrupt:
        print(f"\n{Colors.OKCYAN}Monitoring stopped.{Colors.ENDC}")
