
import asyncio
import os
import sys
import logging
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), "src"))

from memory_manager import MemoryManager

# --- MOCK CLASES ---
@dataclass
class FunctionCall:
    name: str
    arguments: str

@dataclass
class ChatToolCall:
    function: FunctionCall
    tool_call_id: str

@dataclass
class ChatMessage:
    role: str
    content: Optional[str] = None
    tool_calls: Optional[List[ChatToolCall]] = None
    tool_call_id: Optional[str] = None

@dataclass
class ConversationItemAddedEvent:
    item: Any

# Mock classes to avoid full Agent instantiation
class MockJobProcess:
    userdata = {}

class MockPropertyAgent:
    def __init__(self, memory: MemoryManager, user_id: str):
        self.memory = memory
        self.user_id = user_id
        self.session_id = None
        # self.chat_ctx = llm.ChatContext() # Removed dependency

    async def _process_item(self, event: ConversationItemAddedEvent):
        # COPY OF THE LOGIC FROM src/agent.py (Simulating current state)
        item = event.item
        
        # Only process ChatMessages (skip simple strings or other types if any)
        # CHANGED: Mock check 
        if not isinstance(item, ChatMessage):
            return
            
        # HistoricalChatMessage handling omitted for simplicity as it's just a class check
            
        text = item.content if isinstance(item.content, str) else ""
        
        # --- ENHANCED PERSISTENCE FOR TOOLS ---
        # If text is empty but has tool calls, serialize them
        if not text and item.tool_calls:
            try:
                # Serialize tool calls for display/storage
                calls_str = []
                for call in item.tool_calls:
                     args = call.function.arguments
                     calls_str.append(f"[Calling tool: {call.function.name}({args})]")
                text = "\n".join(calls_str)
            except Exception as e:
                print(f"Error serializing tool calls: {e}")

        if not text: return # <--- THIS IS THE PROBLEM LINE FOR TOOL CALLS

        if self.session_id is None:
             print("Session ID not set")
             return

        try:
            if item.role == "user":
                 text = text.strip()
                 await self.memory.add_message(self.session_id, "user", text, self.user_id)
                 # Extraction logic omitted
            elif item.role == "assistant":
                 await self.memory.add_message(self.session_id, "assistant", text, self.user_id)
            
            elif item.role == "tool":
                 # Save tool outputs
                 # Prefix to make it clear this is a tool output in history
                 formatted_text = f"[Tool Result: {text}]"
                 await self.memory.add_message(self.session_id, "tool", formatted_text, self.user_id)

        except Exception as e:
            print(f"Error: {e}")

async def run_test():
    # Setup
    db_path = "test_tool_persistence.db"
    if os.path.exists(db_path):
        os.remove(db_path)
        
    memory = MemoryManager(db_path=db_path)
    user_id = "test_user_tools"
    
    agent = MockPropertyAgent(memory, user_id)
    # Re-create session logic since we don't have full context
    session_id = await memory.create_session(user_id)
    agent.session_id = session_id
    
    print(f"Created session: {session_id}")

    # 1. Test Tool Call (Assistant Message with tool_calls)
    print("\n--- Testing Tool Call Persistence ---")
    tool_call_msg = ChatMessage(
        role="assistant",
        content="", # Empty content, has tool_calls
        tool_calls=[
            ChatToolCall(
                function=FunctionCall(
                    name="search_properties",
                    arguments='{"budget": 50000}'
                ),
                tool_call_id="call_123"
            )
        ]
    )
    
    await agent._process_item(ConversationItemAddedEvent(item=tool_call_msg))
    
    # Verify in DB
    messages = await memory.get_session_messages(session_id)
    found_tool_call = False
    for msg in messages:
        if "search_properties" in str(msg["content"]):
            found_tool_call = True
            break
            
    if found_tool_call:
        print("✅ PASS: Tool call saved to DB")
    else:
        print("❌ FAIL: Tool call NOT saved to DB")

    # 2. Test Tool Output (Tool Message)
    print("\n--- Testing Tool Output Persistence ---")
    tool_output_msg = ChatMessage(
        role="tool",
        content="Found 5 properties...",
        tool_call_id="call_123"
    )
    
    await agent._process_item(ConversationItemAddedEvent(item=tool_output_msg))
    
    # Verify in DB
    messages = await memory.get_session_messages(session_id)
    found_tool_output = False
    for msg in messages:
        if msg["role"] == "tool":
            found_tool_output = True
            break
        # Also check content
        if "Found 5 properties" in str(msg["content"]):
            found_tool_output = True
            break
            
    if found_tool_output:
        print("✅ PASS: Tool output saved to DB")
    else:
        print("❌ FAIL: Tool output NOT saved to DB")

    # Cleanup
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
            os.remove(db_path + "-wal")
            os.remove(db_path + "-shm")
        except:
            pass

if __name__ == "__main__":
    asyncio.run(run_test())
