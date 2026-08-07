"""
llm_router.py
-------------
Multi-agent LLM routing layer with graceful fallback:
Gemini -> OpenAI -> Smart Mock Logic.

Structure:
    1. Configuration
    2. External API callers (Gemini, OpenAI)
    3. Smart mock fallback (intent routing + general conversation)
    4. Public entry point (llm_logic) + LangChain-compatible runnable
"""

import os
import random
import requests
from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda

# --------------------------------------------------------------------------- #
# 1. Configuration
# --------------------------------------------------------------------------- #

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  # NOTE: fixed the wrong/leaked var name + hardcoded fallback
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"

REQUEST_TIMEOUT = 15  # seconds

AGENT_KEYWORDS = {
    "image_agent": [
        "generate image", "create image", "draw", "paint", "sketch",
        "illustration", "photo", "picture", "wallpaper", "art",
        "design", "logo", "banner", "poster", "thumbnail",
        "avatar", "portrait", "render", "3d", "anime",
        "cartoon", "edit image", "edit photo", "remove background",
        "enhance image", "upscale image", "show me a picture",
        "make an image", "create artwork", "visualize",
    ],
    "calculator_agent": [
        "calculate", "solve", "math", "evaluate", "equation",
        "formula", "percentage", "percent", "square root",
        "cube", "power", "factorial", "log", "sin", "cos",
        "tan", "integral", "derivative", "plus", "minus",
        "multiply", "multiplied by", "divide", "divided by",
        "addition", "subtraction", "multiplication", "division",
        "average", "mean", "median", "mode",
    ],
    "music_agent": [
        "music", "song", "songs", "playlist", "album",
        "artist", "singer", "band", "track", "play music",
        "play song", "lofi", "spotify", "apple music",
        "gaana", "jiosaavn", "wynk", "radio",
        "listen", "audio", "mp3",
    ],
    "youtube_agent": [
        "youtube", "yt", "video", "videos", "watch",
        "clip", "shorts", "tutorial", "livestream",
        "stream", "subscribe", "channel", "vlog",
        "reel", "how to video",
    ],
    "system_agent": [
        "shutdown", "shut down", "restart", "reboot",
        "sleep", "hibernate", "lock", "lock pc",
        "lock laptop", "sign out", "logout",
        "open file", "open folder", "open chrome",
        "open edge", "open firefox", "open vscode",
        "open terminal", "open cmd", "open powershell",
        "open calculator", "open paint", "open notepad",
        "open task manager", "open settings",
        "volume", "mute", "unmute", "brightness",
        "wifi", "bluetooth", "battery",
        "cpu", "ram", "memory", "disk",
        "system info", "system status", "diagnostics",
        "performance", "task manager", "processes",
    ],
    "notes_agent": [
        "note", "notes", "memo", "notepad",
        "remember", "remind me", "reminder",
        "write down", "save this", "save note",
        "journal", "todo", "to-do", "task",
        "checklist", "shopping list",
    ],
    "weather_agent": [
        "weather", "forecast", "temperature", "rain", "snow", "climate", "hot", "cold", "humidity", "weather report"
    ],
    "time_agent": [
        "time", "date", "clock", "timezone", "day is it", "today's day", "current date", "current time"
    ],
    "web_agent": [
        "web", "website", "websites", "internet",
        "online", "browser", "browse",
        "search", "google", "bing", "duckduckgo",
        "find", "lookup", "look up",
        "news", "latest", "recent", "current",
        "live", "update", "updates",
        "webscraping", "scraping", "crawl",
        "crawler", "extract", "scrape website",
        "api", "rest api", "endpoint",
        "http", "https", "url", "link",
        "map", "maps", "google maps",
        "location", "nearby", "directions",
        "stock", "share price", "crypto",
        "exchange rate", "currency",
        "wikipedia", "wiki",
        "github", "gitlab", "stackoverflow",
        "reddit", "quora",
        "documentation", "docs", "official website",
        "blog", "article", "forum",
        "review", "reviews",
        "download", "download file",
        "search the web", "search online",
        "open website", "visit website",
    ],
}

CALC_OPERATORS = ["+", "-", "*", "/", "%", "^"]

JOKES = [
    "Why don't scientists trust atoms? Because they make up everything!",
    "Why did the computer go to the doctor? Because it had a virus!",
    "How many programmers does it take to change a light bulb? None, that's a hardware problem!",
    "Why do Java programmers have to wear glasses? Because they don't C#!",
    "What do you call a fly without wings? A walk!",
]

ROUTER_MARKERS = ["you are an ai router", "available agents:"]
GREETING_WORDS = ["hello", "hi", "hey", "greetings", "good morning", "good afternoon"]
IDENTITY_WORDS = ["who are you", "what is your name", "your identity"]
THANKS_WORDS = ["thank you", "thanks"]


# --------------------------------------------------------------------------- #
# 2. External API callers
# --------------------------------------------------------------------------- #

def call_gemini(prompt: str) -> str:
    """Invoke Gemini API via standard REST endpoint."""
    url = f"{GEMINI_URL}?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        print(f"[Gemini Error]: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[Gemini Exception]: {e}")
    return ""


def call_openai(prompt: str) -> str:
    """Invoke OpenAI API via standard REST endpoint."""
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENAI_API_KEY}",
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }

    try:
        response = requests.post(OPENAI_URL, headers=headers, json=payload, timeout=REQUEST_TIMEOUT)
        if response.status_code == 200:
            data = response.json()
            return data["choices"][0]["message"]["content"].strip()
        print(f"[OpenAI Error]: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[OpenAI Exception]: {e}")
    return ""


# --------------------------------------------------------------------------- #
# 3. Smart mock fallback
# --------------------------------------------------------------------------- #

def _extract_user_input(prompt_lower: str, original_prompt: str) -> str:
    """Pull out the actual user input from a router-style templated prompt."""
    if "input:" in prompt_lower:
        return original_prompt.split("Input:")[-1].strip().lower()
    return prompt_lower


def classify_agent(user_input: str) -> str:
    """Classify user_input into one of the known agent names."""
    for agent, keywords in AGENT_KEYWORDS.items():
        if agent == "calculator_agent":
            has_math_word = any(w in user_input for w in keywords)
            has_math_expr = (
                any(ch.isdigit() for ch in user_input)
                and any(op in user_input for op in CALC_OPERATORS)
            )
            if has_math_word or has_math_expr:
                return agent
        elif any(w in user_input for w in keywords):
            return agent
    return "general_agent"


def _extract_clean_prompt(prompt: str, prompt_lower: str) -> str:
    """Strip router scaffolding (Input:/Human:) to get the raw conversational text."""
    if "input:" in prompt_lower:
        return prompt.split("Input:")[-1].strip()
    if "human:" in prompt_lower:
        return prompt.split("Human:")[-1].strip()
    return prompt


def general_conversation(prompt: str) -> str:
    """Generate a friendly canned response for non-routing, conversational prompts."""
    prompt_lower = prompt.lower()
    clean_prompt = _extract_clean_prompt(prompt, prompt_lower)
    clean_lower = clean_prompt.lower()

    if any(w in clean_lower for w in GREETING_WORDS):
        if "vivek" in clean_lower:
            return (
                "Hii Vivek, hello! How can I assist you today? "
                "Ask me to open YouTube, solve equations, search the web, or draw pictures."
            )
        return (
            "Hello! How can I help you today? "
            "You can ask me to search the web, play YouTube videos/music, perform math "
            "calculations, generate AI images, or control your laptop applications and files!"
        )

    if any(w in clean_lower for w in IDENTITY_WORDS):
        return (
            "I coordinate specialized agents for web search, video playing, music, calculations, "
            "image generation, and local system actions to assist you directly."
        )

    if "joke" in clean_lower:
        return random.choice(JOKES)

    if any(w in clean_lower for w in THANKS_WORDS):
        return "You're very welcome! Let me know if there's anything else I can do for you."

    return (
        f"I processed your query: '{clean_prompt}'. I can search the web, play music, "
        f"calculate math, or generate images. Try asking 'calculate 50 * 25' or "
        f"'generate image of space'!"
    )


def smart_mock_logic(prompt: str) -> str:
    """
    Intelligent mock LLM fallback logic.

    - If the prompt looks like an agent-router template, classify and return an agent name.
    - Otherwise, treat it as normal conversation and return a friendly reply.
    """
    prompt_lower = prompt.lower()
    
    if "weather assistant" in prompt_lower:
        import re
        city_match = re.search(r"weather forecast for\s+([a-zA-Z\s\n\r\.\?]+)", prompt_lower)
        city = city_match.group(1).strip() if city_match else "your location"
        city = city.split("\n")[0].split(".")[0].strip()
        return f"🌤️ Weather Forecast for {city.title()}: Currently 22°C (72°F) with light clouds. Expect sunny intervals later in the day with 5% chance of rain."

    if "time and date assistant" in prompt_lower:
        import datetime
        now = datetime.datetime.now()
        time_str = now.strftime("%I:%M %p")
        date_str = now.strftime("%A, %B %d, %Y")
        return f"⏰ Current Local Time is **{time_str}** and the date is **{date_str}**."

    is_router_prompt = any(marker in prompt_lower for marker in ROUTER_MARKERS)

    if is_router_prompt:
        user_input = _extract_user_input(prompt_lower, prompt)
        print(f"[Smart Router Input Extraction]: '{user_input}'")
        return classify_agent(user_input)

    return general_conversation(prompt)


# --------------------------------------------------------------------------- #
# 4. Public entry point
# --------------------------------------------------------------------------- #

def _prompt_to_string(prompt) -> str:
    """Normalize LangChain PromptValue / list / str inputs into a plain string."""
    if hasattr(prompt, "to_string"):
        return prompt.to_string()
    if isinstance(prompt, list):
        return "\n".join(str(m) for m in prompt)
    return str(prompt)


def llm_logic(prompt) -> str:
    """Try Gemini -> OpenAI -> Smart Mock, in that order."""
    prompt_str = _prompt_to_string(prompt)
    print("\n[LLM Input/Prompt]:\n", prompt_str)

    if GEMINI_API_KEY:
        response = call_gemini(prompt_str)
        if response:
            print("[Gemini Response Success]")
            return response

    if OPENAI_API_KEY:
        response = call_openai(prompt_str)
        if response:
            print("[OpenAI Response Success]")
            return response

    print("[Using Smart Mock LLM Fallback]")
    return smart_mock_logic(prompt_str)


# LangChain-compatible runnable LLM
llm = RunnableLambda(llm_logic)