from livekit.agents.voice import Agent
import livekit.agents.llm as llm

agent = Agent(stt=None, tts=None, llm=None, instructions="test")
print(f"Agent type: {type(agent)}")
print(f"Agent members: {dir(agent)}")

# Check for event registration methods
for m in dir(agent):
    if "listener" in m.lower() or "event" in m.lower() or "connect" in m.lower() or "on" == m:
        print(f"Found potential event member: {m}")
