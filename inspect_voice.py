import livekit.agents.voice as voice
import inspect

print("Attributes of livekit.agents.voice:")
for attr in dir(voice):
    print(attr)

print("\nChecking Agent signature:")
try:
    print(inspect.signature(voice.Agent.__init__))
except Exception as e:
    print("Could not get signature:", e)
