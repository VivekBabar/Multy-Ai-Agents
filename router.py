from utils.llm import llm
from langchain_core.prompts import PromptTemplate

router_prompt = PromptTemplate.from_template("""
You are an AI router.

Available agents:
- web_agent -> web search, news, searches
- youtube_agent -> youtube videos, tutorials, watch online
- music_agent -> music playing, listening to songs, lofi, play music
- calculator_agent -> math operations, calculations, equations, solving math
- image_agent -> generate AI images, drawing, sketching, painting, displaying pictures
- system_agent -> operating system controls, computer control, opening applications, opening files, shutting down, locking, volume controls
- general_agent -> general conversation, greetings, jokes, other things

Rules:
- Return ONLY agent name (web_agent, youtube_agent, music_agent, calculator_agent, image_agent, system_agent, general_agent)
- No explanation
- Return exactly the matching name

Input: {input}
""")

def route_query(user_input: str) -> str:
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
    else:
        return "general_agent"