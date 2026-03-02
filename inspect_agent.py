import inspect
from livekit.agents.voice import Agent

print("Class:", Agent)
print("Methods:")
for name, member in inspect.getmembers(Agent):
    if not name.startswith("__"):
        print(f" - {name}")
