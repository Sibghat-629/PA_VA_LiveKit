from dotenv import load_dotenv
load_dotenv()
from livekit.plugins import groq
from livekit.agents import llm, voice
import inspect

llm_instance = groq.LLM(model="llama-3.3-70b-versatile")
agent_params = list(inspect.signature(voice.Agent.__init__).parameters.keys())
llm_chat_params = list(inspect.signature(llm_instance.chat).parameters.keys())

with open("agent_params.txt", "w") as f:
    f.write("Agent: " + ", ".join(agent_params) + "\n")
    f.write("LLM.chat: " + ", ".join(llm_chat_params) + "\n")
