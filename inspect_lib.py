import livekit.agents.voice as voice
from livekit.agents import llm

# Check AgentSession events
print(f"AgentSession members: {dir(voice.AgentSession)}")

# Check Agent events
agent = voice.Agent(stt=None, tts=None, llm=None, instructions="test")
print(f"Agent events: {dir(agent)}")

# Try to see what events it emits or what the event names are
# Usually events are on the class or discovered via .on
