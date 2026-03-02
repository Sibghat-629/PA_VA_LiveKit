from livekit.agents.voice import AgentSession

print(f"AgentSession members: {dir(AgentSession)}")
print(f"AgentSession has 'on': {hasattr(AgentSession, 'on')}")

# Create a dummy instance if possible
try:
    session = AgentSession()
    print(f"Instance members: {dir(session)}")
    print(f"Instance has 'on': {hasattr(session, 'on')}")
except Exception as e:
    print(f"Error creating instance: {e}")
