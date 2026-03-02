from livekit.agents.voice import Agent
import json

agent = Agent(stt=None, tts=None, llm=None, instructions="test")
members = dir(agent)
with open("agent_members.txt", "w") as f:
    for m in members:
        f.write(m + "\n")

# Also check for add_listener
print(f"Has add_listener: {hasattr(agent, 'add_listener')}")
print(f"Has on: {hasattr(agent, 'on')}")
