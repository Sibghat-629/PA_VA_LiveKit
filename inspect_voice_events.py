import livekit.agents.voice as voice
print("Check for FunctionToolsExecutedEvent:", hasattr(voice, 'FunctionToolsExecutedEvent'))
print("Check for ConversationItemAddedEvent:", hasattr(voice, 'ConversationItemAddedEvent'))
print("Check for AgentSession:", hasattr(voice, 'AgentSession'))
