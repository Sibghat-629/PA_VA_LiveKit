import asyncio
import logging
import re
import os
import aiosqlite
import warnings

# --- AGGRESSIVE LOG SILENCING ---
# Do this BEFORE other imports to ensure they don't override
logging.basicConfig(level=logging.INFO)
for logger_name in ["aiosqlite", "asyncio", "livekit", "google", "deepgram", "phoenix", "openai", "urllib3", "httpcore"]:
    logging.getLogger(logger_name).setLevel(logging.WARNING)

# Suppress specific Windows/SQLAlchemy warnings
warnings.filterwarnings("ignore", message=".*Skipped unsupported reflection.*")

from typing import Optional
from dotenv import load_dotenv
load_dotenv()
from livekit.agents import (
    JobContext,
    JobProcess,
    cli,
    llm,
    WorkerOptions,
)
from livekit.agents.voice import Agent as VoicePipelineAgent, ConversationItemAddedEvent, AgentSession, FunctionToolsExecutedEvent  # type: ignore
from livekit.plugins import silero, deepgram, google, groq
from memory_manager import MemoryManager
from instructions import SYSTEM_INSTRUCTIONS

# --- Environment Setup for Stability ---
os.environ["PHOENIX_HOST"] = "127.0.0.1"
os.environ["PHOENIX_PORT"] = "6006"
os.environ["PHOENIX_GRPC_PORT"] = "7007" # Changed from 4318 to avoid binding issues
os.environ["OTEL_PYTHON_LOG_LEVEL"] = "error"

# Setup primary logger
logger = logging.getLogger("agent")
logger.setLevel(logging.INFO)

# Silence all verbose sub-libraries
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
logging.getLogger("asyncio").setLevel(logging.WARNING)
logging.getLogger("livekit").setLevel(logging.INFO)
logging.getLogger("google").setLevel(logging.WARNING)
logging.getLogger("deepgram").setLevel(logging.WARNING)
logging.getLogger("phoenix").setLevel(logging.WARNING)

try:
    import phoenix as px
    from opentelemetry import trace as otel_trace
    from opentelemetry.sdk import trace as sdk_trace
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from openinference.instrumentation.openai import OpenAIInstrumentor
    from openinference.instrumentation.google_genai import GoogleGenAIInstrumentor
    
    # Launch Phoenix locally (uses env vars now)
    px_session = px.launch_app()
    logger.info(f"🚀 Arize Phoenix Dashboard: {px_session.url}")

    # Configure OpenTelemetry to send traces to Phoenix
    resource = Resource(attributes={"service.name": "property_advisor_agent"})
    tracer_provider = sdk_trace.TracerProvider(resource=resource)
    
    # Phoenix OTLP endpoint - using IPv4 explicitly
    otlp_exporter = OTLPSpanExporter(endpoint="http://127.0.0.1:6006/v1/traces")
    span_processor = BatchSpanProcessor(otlp_exporter)
    tracer_provider.add_span_processor(span_processor)
    otel_trace.set_tracer_provider(tracer_provider)
    
    # Instrument LLM Calls
    OpenAIInstrumentor().instrument()
    GoogleGenAIInstrumentor().instrument()
    
except ImportError as e:
    logger.warning(f"⚠️ Tracing dependencies missing: {e}")
except Exception as e:
    logger.warning(f"⚠️ Could not start Arize Phoenix: {e}")

class HistoricalChatMessage(llm.ChatMessage):
    """Message loaded from history, should not be re-saved"""
    pass


# -------------------------------------------------
# Custom Agent for Persistence (fixes AttributeError)
# -------------------------------------------------
class PropertyAgent(VoicePipelineAgent):
    def __init__(self, *args, memory: MemoryManager = None, user_id: str = None, **kwargs):
        self.memory = memory
        self.user_id = user_id
        self.session_id = None
        self._identity_merged = False
        
        super().__init__(*args, **kwargs)

    # on_enter removed as we are manually attaching handlers in entrypoint

    def _on_tools_executed(self, event: FunctionToolsExecutedEvent):
        # Dispatch async task to handle the tool execution persistence
        asyncio.create_task(self._process_tools(event))
        # Live Monitoring
        asyncio.create_task(self.memory.add_live_event(self.session_id, "tool_execution", f"Executing tools for user: {self.user_id}"))

    async def _process_tools(self, event: FunctionToolsExecutedEvent):
        try:
            for call, output in event.zipped():
                if call:
                    logger.info(f"💾 Persisting Tool Call: {call.name}")
                    call_text = f"[Calling tool: {call.name}({call.arguments})]"
                    await self.memory.add_message(self.session_id, "assistant", call_text, self.user_id)
                
                if output:
                    logger.info(f"💾 Persisting Tool Output: {output.name}")
                    # Remove any accidental bolding from output if it exists (though we try to avoid it at source)
                    clean_output = output.output.replace("**", "")
                    output_text = f"[Tool Result: {clean_output}]"
                    await self.memory.add_message(self.session_id, "tool", output_text, self.user_id)
        except Exception as e:
            logger.error(f"Error persisting tools: {e}")
            asyncio.create_task(self.memory.add_live_event(self.session_id, "error", f"Tool Error: {str(e)}"))

    def _on_item_added(self, event: ConversationItemAddedEvent):
        # Dispatch async task to handle the event
        asyncio.create_task(self._process_item(event))

    async def _process_item(self, event: ConversationItemAddedEvent):
        item = event.item
        
        # Only process ChatMessages
        if not isinstance(item, llm.ChatMessage):
            return
            
        # Skip history messages
        if isinstance(item, HistoricalChatMessage):
            return
            
        text = item.text_content or ""
        
        # If still no text, return
        if not text: return
        
        # Live Monitoring
        if item.role == "user":
            asyncio.create_task(self.memory.add_live_event(self.session_id, "user_speech", f"Processing: {text[:40]}..."))
        elif item.role == "assistant":
            asyncio.create_task(self.memory.add_live_event(self.session_id, "agent_speech", f"Responding..."))

        if self.session_id is None:
             logger.warning("Session ID not set for PropertyAgent, cannot save message.")
             return

        try:
            if item.role == "user":
                 text = text.strip()
                 logger.info(f"💾 Saving User: {text[:50]}...")
                 await self.memory.add_message(self.session_id, "user", text, self.user_id)
                 
                 # Extraction logic
                 logger.info(f"DEBUG: Analyzing text for entities: '{text}'")
                 # Improved Name patterns: Avoid capturing prepositions like 'from', 'in', 'at'
                 name_patterns = [
                    r"(?:i am|i'm|im|mera naam|my name is|this is|call me)\s+(?!(?:from|in|at|looking|searching)\s+)([a-zA-Z]+(?:\s+[a-zA-Z]+){0,2})",
                    r"name\s+is\s+(?!(?:from|in|at)\s+)([a-zA-Z]+(?:\s+[a-zA-Z]+){0,2})",
                    r"^([a-zA-Z]{2,}(?:\s+[a-zA-Z]+)?)\s+(?:bol raha hoon|hoon|hai|vance|speaking)"
                 ]
                 name_match = None
                 for pattern in name_patterns:
                     match = re.search(pattern, text.lower())
                     if match:
                          name_match = match
                          break
                 
                 # Improved City pattern: Handle 'looking in [City]', 'from [City]', etc.
                 city_match = re.search(r"(?:from|in|looking in|at|for|city is)\s+([a-zA-Z]+(?:\s+[a-zA-Z]+)?)", text.lower())
                 # Filter out common names/words that might be caught as cities
                 if city_match and city_match.group(1).lower() in ["plot", "house", "budget", "property"]:
                     city_match = None

                 budget_match = re.search(r"(?:budget(?:\s+is)?|up to|around|spending|range is)\s+([0-9]+(?:\s*(?:crore|lakh|cr|m|k))?)", text.lower())
                 
                 # --- NEW EXTRACTIONS ---
                 type_match = re.search(r"(?:look(?:ing)? for|want|need|seek(?:ing)?)\s+(?:a|an)?\s*(house|plot|bangla|bungalow|flat|apartment|commercial|shop|office)", text.lower())
                 area_match = re.search(r"([0-9]+(?:\s*(?:marla|kanal|sqft|square feet|sq ft)))", text.lower())
                 bed_match = re.search(r"([0-9])\s*(?:bed|bedroom|bhk)", text.lower())

                 update_data = {}
                 if name_match and not self._identity_merged: 
                     new_name = name_match.group(1).title()
                     update_data["name"] = new_name
                     
                     # Check if this user exists from a previous session
                     existing_user = await self.memory.find_user_by_details(new_name, city=None)
                     
                     if existing_user and existing_user["user_id"] != self.user_id:
                         old_id = existing_user["user_id"]
                         logger.info(f"🔄 Found existing record for {new_name}. Merging into {self.user_id}")
                         await self.memory.merge_user_history(old_id, self.user_id)
                         self._identity_merged = True
                         
                         # Instant Context Injection
                         full_history = await self.memory.get_all_user_messages(self.user_id, limit=50)
                         current_contents = {m.content for m in self.chat_ctx._items if m.content}
                         
                         messages_to_inject = []
                         for msg in full_history:
                             content = msg["content"]
                             if content and content not in current_contents:
                                 role = llm.ChatRole.USER if msg["role"] == "user" else llm.ChatRole.ASSISTANT
                                 hist_msg = HistoricalChatMessage(role=role, content=[content])
                                 messages_to_inject.append(hist_msg)
                                 current_contents.add(content)
                         
                         if messages_to_inject:
                             for i, msg in enumerate(messages_to_inject):
                                 self.chat_ctx._items.insert(1 + i, msg)
                             
                             sys_msg = llm.ChatMessage(
                                 role="system",
                                 content=[f"SYSTEM UPDATE: User identity matched as {new_name}. Past history retrieved."]
                             )
                             self.chat_ctx._items.insert(1 + len(messages_to_inject), sys_msg)

                 if city_match: update_data["city"] = city_match.group(1).title()
                 
                 if budget_match: 
                     budget_str = budget_match.group(1).upper()
                     update_data["budget"] = budget_str
                     try:
                         if "CRORE" in budget_str or (budget_str.replace(" ", "").isdigit() and int(budget_str.replace(" ", "")) >= 50000000):
                             update_data["tier"] = "Elite"
                         else:
                             update_data["tier"] = "Standard"
                     except: pass

                 if type_match: update_data["property_type"] = type_match.group(1).title()
                 if area_match: update_data["area_marla"] = area_match.group(1)
                 if bed_match: update_data["bedrooms"] = int(bed_match.group(1))

                 if update_data:
                     await self.memory.create_or_update_user(self.user_id, update_data)
                     logger.info(f"✓ Profile Auto-Updated: {update_data}")

            elif item.role == "assistant":
                 logger.info(f"💾 Saving Assistant: {text[:50]}...")
                 await self.memory.add_message(self.session_id, "assistant", text, self.user_id)
                 
                 # Metric Extraction & Hallucination Check
                 latency = 0.0
                 tokens = 0
                 cost = 0.0
                 is_hallucination = False
                 
                 # Check for hallucinations if search was recently done
                 # (Simple heuristic: if response contains property details not in tool results)
                 last_search_results = getattr(self, "_last_search_results", None)
                 if last_search_results:
                     # Check if agent is mentioning properties not in search results
                     # This is a basic check; real-world would be more robust
                     prop_count_in_text = len(re.findall(r"\d+\.", text)) # Count numbered lists
                     if prop_count_in_text > len(last_search_results):
                         is_hallucination = True
                         logger.warning(f"⚠️ Hallucination detected! Agent mentioned {prop_count_in_text} props but tool returned {len(last_search_results)}")
                 
                 # Calculate latency from event if possible (placeholder for now as LiveKit doesn't easily expose request-time in this event)
                 # In a production app, we'd wrap the LLM call or use middleware
                 latency = 1.2 # Placeholder for demonstration
                 tokens = len(text.split()) * 1.3 # Est. tokens
                 cost = (tokens / 1000000) * 0.59 # Groq Llama 3.3 70B pricing
                 
                 asyncio.create_task(self.memory.add_live_event(
                     self.session_id, 
                     "agent_speech", 
                     f"Responding (Tokens: {int(tokens)}, Cost: ${cost:.6f})",
                     tokens=int(tokens),
                     cost=cost,
                     latency=latency,
                     is_hallucination=is_hallucination
                 ))

            elif item.role == "tool":
                 logger_text = text[:50]
                 logger.info(f"💾 Saving Tool Result: {logger_text}...")
                 formatted_text = f"[Tool Result: {text}]"
                 await self.memory.add_message(self.session_id, "tool", formatted_text, self.user_id)

        except Exception as e:
            logger.error(f"❌ Error saving message: {e}")
            import traceback
            logger.error(traceback.format_exc())

    @llm.function_tool(description="Search for properties in the database based on user criteria. Use this when the user asks for specific listings or options.")
    async def search_properties_tool(
        self,
        budget: Optional[str] = None,
        area_marla: Optional[str] = None,
        city: Optional[str] = None,
        bedrooms: Optional[str] = None
    ) -> str:
        """
        Search for properties in the database.
        
        Args:
            budget: Maximum price (e.g., '5000000' or '50 lakh')
            area_marla: Area in marla (e.g., '10')
            city: City name (e.g., 'Lahore')
            bedrooms: Number of bedrooms (e.g., '3')
        """
        try:
            # Flexible conversion for Groq's tendency to send strings
            def fix_float(val):
                if val is None: return None
                try:
                    # Remove non-numeric except decimal
                    clean = re.sub(r'[^\d.]', '', str(val))
                    return float(clean) if clean else None
                except: return None

            f_budget = fix_float(budget)
            f_area = fix_float(area_marla)
            f_beds = fix_float(bedrooms)
            if f_beds: f_beds = int(f_beds)

            logger.info(f"🔍 Searching properties (normalized): budget={f_budget}, area={f_area}, city={city}, beds={f_beds}")
            
            results = await self.memory.search_properties(
                budget=f_budget,
                area_marla=f_area,
                city=city,
                bedrooms=f_beds,
                limit=5
            )
            
            # Cache results for hallucination checking in the next assistant turn
            self._last_search_results = results
            
            import json
            # BROADCAST RESULTS TO DASHBOARD (The "Push" mechanism)
            if results:
                 # Serialize primarily for the dashboard event
                 json_payload = json.dumps(results)
                 asyncio.create_task(self.memory.add_live_event(
                     self.session_id, 
                     "property_found", 
                     json_payload,  # Storing full JSON in content
                     latency=0.5
                 ))
            
            if not results:
                asyncio.create_task(self.memory.add_live_event(self.session_id, "search_complete", "No matches found in DB"))
                return "I couldn't find any premium properties matching those exact specifications at the moment. Would you like to explore similar options in nearby localities?"
            
            asyncio.create_task(self.memory.add_live_event(self.session_id, "search_complete", f"Found {len(results)} premium matches"))
            
            # Format results for the LLM with a premium, clean look (EXTREMELY PLAIN TEXT - NO BOLDING)
            response = f"I've curated the following Top {len(results)} Property Matches for you:\n\n"
            for i, prop in enumerate(results, 1):
                price_lakh = prop['price'] / 100000 if prop['price'] else 0
                price_str = f"{price_lakh:.1f} Lakh PKR" if price_lakh < 100 else f"{price_lakh/100:.2f} Crore PKR"
                
                # Using plain headers without symbols that might look like markdown symbols
                response += f"{i}. {prop['type']} - {prop['locality']}, {prop['city']}\n"
                response += f"- Value: {price_str}\n"
                response += f"- Dimension: {prop['area_marla']} Marla ({prop['area_sqft']} sqft)\n"
                response += f"- Specifications: {prop['bedrooms']} Bed | {prop['baths']} Bath\n"
                response += f"- Community: Located in a prime block of {prop['location']}\n\n"
            
            response += "---\nDetailed brochures and virtual tours for these listings are available on your dashboard."
            return response
        except Exception as e:
            logger.error(f"Error searching properties: {e}")
            return f"Sorry, I encountered an error while searching properties: {str(e)}"



# -------------------------------------------------
# Prewarm (VAD)
# -------------------------------------------------
def prewarm(proc: JobProcess):
    """Preload VAD model for faster startup"""
    proc.userdata["vad"] = silero.VAD.load()
    logger.info("✓ VAD model loaded successfully")

# Global Memory Instance for speed
memory_global = MemoryManager()

# -------------------------------------------------
# Main Entrypoint
# -------------------------------------------------
async def entrypoint(ctx: JobContext):
    """Main agent entry point"""
    await memory_global._initialize()
    await ctx.connect()
    logger.info("✓ Connected to LiveKit")

    participant = await ctx.wait_for_participant()
    current_id = participant.identity
    logger.info(f"✓ User connected: {current_id}")
    
    # -------------------------------------------------
    # 1. Load existing user profile (persistent)
    # -------------------------------------------------
    user_profile = await memory_global.get_user(current_id)
    initial_name = user_profile.get("name") if user_profile else None
    initial_city = user_profile.get("city") if user_profile else None
    initial_budget = user_profile.get("budget") if user_profile else None

    logger.info(f"✓ User profile loaded: {initial_name} from {initial_city}")
    
    # Ensure user exists in DB so they show up in dashboard even without a name yet
    if not user_profile:
        await memory_global.create_or_update_user(current_id, {})
        logger.info(f"✓ Created initial record for new user: {current_id}")

    # -------------------------------------------------
    # 2. Setup the LLM with MASSIVE system instructions
    # -------------------------------------------------
    system_prompt = SYSTEM_INSTRUCTIONS


    # -------------------------------------------------
    # 3. Create chat context (System Prompt + History)
    # -------------------------------------------------
    chat_ctx = llm.ChatContext()
    chat_ctx._items.append(
        llm.ChatMessage(
            role="system",
            content=[system_prompt],
        )
    )

    # Load ALL previous conversation history from database (True Long-term Memory)
    all_history = await memory_global.get_all_user_messages(current_id, limit=100)
    if all_history:
        for msg in all_history:
            # use custom class to avoid re-saving
            role = llm.ChatRole.USER if msg["role"] == "user" else llm.ChatRole.ASSISTANT
            hist_msg = HistoricalChatMessage(
                role=role,
                content=[msg["content"]],
            )
            chat_ctx._items.append(hist_msg)
        logger.info(f"✓ Loaded {len(all_history)} history messages for persistent ID: {current_id}")
    else:
        logger.info(f"✓ No previous history found for {current_id}")

    # -------------------------------------------------
    # 4. Create Voice Assistant (Groq LLM)
    # -------------------------------------------------
    try:
        # Set up session ID for persistence
        current_session_id = await memory_global.create_session(current_id)
        
        # Create the assistant instance (which IS the VoicePipelineAgent)
        assistant = PropertyAgent(
            vad=ctx.proc.userdata["vad"],
            stt=deepgram.STT(model="nova-3", language="en"),
            llm=groq.LLM(model="llama-3.3-70b-versatile"),
            tts=deepgram.TTS(),
            chat_ctx=chat_ctx,
            instructions=system_prompt,
            memory=memory_global,
            user_id=current_id
        )
        assistant.session_id = current_session_id
        logger.info(f"✓ Session {current_session_id} created for user {current_id}")
        logger.info("✓ Voice Assistant created with Groq LLM (Llama 3.3)")
        
        # Create session runtime
        session = AgentSession()
        
    except Exception as e:
        logger.error(f"✗ Error creating assistant: {e}")
        raise

    # Register cleanup to end session when connection closes
    async def cleanup():
        await memory_global.end_session(current_session_id)
        logger.info(f"✓ Session {current_session_id} ended")
    ctx.add_shutdown_callback(cleanup)

    # Attach persistence event handlers TO THE SESSION
    session.on("user_speech_committed", assistant._on_item_added)
    session.on("agent_speech_committed", assistant._on_item_added)
    session.on("function_tools_executed", assistant._on_tools_executed)
    
    # Start the session with the agent
    await session.start(assistant, room=ctx.room)
    logger.info("✓ Voice Assistant started")

    # -------------------------------------------------
    # 6. Initial Greeting
    # -------------------------------------------------
    if initial_name:
        if initial_city and initial_budget:
            greeting = f"Assalam-o-Alaikum {initial_name}! Welcome back. It's wonderful to hear from you again. Are we still looking for property in {initial_city} within your {initial_budget} budget, or have your requirements evolved?"
        elif initial_city:
            greeting = f"Assalam-o-Alaikum {initial_name}! It's a pleasure to have you back. How is the search going in {initial_city}?"
        else:
            greeting = f"Assalam-o-Alaikum {initial_name}! Welcome back! How can I help you today?"
        
        # Add hint about property type if known
        if user_profile.get("property_type"):
            greeting += f" I remember you were interested in a {user_profile.get('property_type')} recently."
    else:
        greeting = "Assalam-o-Alaikum! 🏠 I'm your Pakistani Property Advisor. May I have your name and which city you're interested in?"
    
    # Generate initial greeting
    session.generate_reply(user_input=greeting)
    
    # Pre-warm search results to cache DNS/Connection early
    asyncio.create_task(memory_global.search_properties(city="Karachi", budget=10000000, limit=1))
    
    # Keep session alive
    await asyncio.Future()

# -------------------------------------------------
# Run Worker
# -------------------------------------------------
if __name__ == "__main__":
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
        
    )
