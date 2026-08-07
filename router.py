from utils.llm import llm
from langchain_core.prompts import PromptTemplate

router_prompt = PromptTemplate.from_template("""
You are an AI router.

Available agents:
- web_agent -> web search, news, searches,search,web
- youtube_agent -> youtube videos, tutorials, watch online
- music_agent -> music playing, listening to songs, lofi, play music
- calculator_agent -> math operations, calculations, equations, solving math
- image_agent -> generate AI images, drawing, sketching, painting, displaying pictures
- system_agent -> operating system controls, computer control, opening applications, opening files, shutting down, locking, volume controls
- notes_agent -> notes, memos, reminders, remember to, note down, write down, list notes, show notes, delete memo
- weather_agent -> weather conditions, forecast, temperature, rain, snow, weather forecast
- time_agent -> current time, today's date, current day, timezone
- general_agent -> general conversation, greetings, jokes, other things

Rules:
- Return ONLY agent name (web_agent, youtube_agent, music_agent, calculator_agent, image_agent, system_agent, notes_agent, weather_agent, time_agent, general_agent)
- No explanation
- Return exactly the matching name

Input: {input}
""")

def route_query(user_input: str) -> str:
    # Quick manual bypass for common phrases to save LLM tokens and latency
    ui_lower = user_input.lower().strip()
    if any(w in ui_lower for w in ["list notes", "show notes", "what are my notes", "list memos", "show memos", "view reminders"]):
        return "notes_agent"
    if ui_lower.startswith(("remember to", "remind me to", "save note", "save memo", "add note", "add memo")):
        return "notes_agent"
    if any(w in ui_lower for w in ["weather in", "weather of", "forecast for", "temperature in", "climate in"]):
        return "weather_agent"
    if any(w in ui_lower for w in ["what time is it", "current time", "what is the time", "what day is it", "today's date", "current date", "what is the date"]):
        return "time_agent"
    if any(w in ui_lower for w in ["open calculator", "launch calculator", "start calculator", "open calc"]):
        return "calculator_agent"
    if ui_lower.startswith(("calculate ", "solve ", "math ")) or "sqrt(" in ui_lower:
        return "calculator_agent"

        
    chain = router_prompt | llm
    decision = chain.invoke({"input": user_input})
    decision = str(decision).strip().lower()
    
    if "youtube" in decision:
        return "youtube_agent"
    elif "web" in decision:
        return "web_agent"
    elif "music" in decision:
        return "music_agent"
    elif "calculator" in decision:
        return "calculator_agent"
    elif "image" in decision:
        return "image_agent"
    elif "system" in decision:
        return "system_agent"
    elif "notes" in decision or "memo" in decision:
        return "notes_agent"
    elif "weather" in decision:
        return "weather_agent"
    elif "time" in decision or "date" in decision:
        return "time_agent"
    else:
        return "general_agent"
