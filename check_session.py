from livekit.agents.voice import Agent

agent = Agent(stt=None, tts=None, llm=None, instructions="test")
# The session is only created after .start() or it might be None before
print(f"Agent session before start: {agent.session}")

# Let's see what methods PropertyAgent has that we can override
print(f"Agent members: {dir(agent)}")

# Check if there is an EventEmitter in livekit.agents.utils
try:
    from livekit.agents import utils
    print(f"Utils members: {dir(utils)}")
    if hasattr(utils, "EventEmitter"):
        print("EventEmitter exists in utils")
except ImportError:
    print("utils not found")

# Let's check how to handle user speech committed in 1.x
# often it is via transcriptions or room events
