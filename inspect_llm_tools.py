import livekit.agents.llm as llm
try:
    print("Checking ToolContext attributes:")
    tc = llm.ToolContext()
    for attr in dir(tc):
        print(attr)
    print("\nCheck if 'register' exists:", hasattr(tc, 'register'))
except Exception as e:
    print("Error with ToolContext:", e)
    
try:
    print("\nChecking Toolset attributes:")
    ts = llm.Toolset()
    for attr in dir(ts):
        print(attr)
except Exception as e:
    print("Error with Toolset:", e)
