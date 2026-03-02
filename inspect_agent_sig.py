import livekit.agents.voice as voice
import inspect

try:
    sig = inspect.signature(voice.Agent.__init__)
    print("Agent.__init__ signature:")
    print(str(sig))
    
    print("\nParameters:")
    for name, param in sig.parameters.items():
        print(f"- {name}: {param.kind} (default: {param.default})")
        
except Exception as e:
    print("Error:", e)
