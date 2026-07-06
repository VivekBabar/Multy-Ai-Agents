import os
import random
import requests
from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda

# Load environment variables
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

def call_gemini(prompt: str) -> str:
    """Invokes Gemini API via standard REST endpoint."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }]
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        if response.status_code == 200:
            res_json = response.json()
            return res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            print(f"[Gemini Error]: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[Gemini Exception]: {e}")
    return ""

def call_openai(prompt: str) -> str:
    """Invokes OpenAI API via standard REST endpoint."""
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {OPENAI_API_KEY}"
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2
    }
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=15)
        if response.status_code == 200:
            res_json = response.json()
            return res_json["choices"][0]["message"]["content"].strip()
        else:
            print(f"[OpenAI Error]: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"[OpenAI Exception]: {e}")
    return ""

def smart_mock_logic(prompt: str) -> str:
    """
    Intelligent mock LLM fallback logic to handle agent routing and basic conversation.
    Enables zero-setup execution.
    """
    prompt_lower = prompt.lower()
    
    # 1. Routing classification
    if "you are an ai router" in prompt_lower or "available agents:" in prompt_lower:
        user_input = ""
        if "input:" in prompt_lower:
            user_input = prompt.split("Input:")[-1].strip().lower()
        else:
            user_input = prompt_lower
            
        print(f"[Smart Router Input Extraction]: '{user_input}'")

        # Routing Rules:
        if any(w in user_input for w in ["generate image", "create image", "draw", "make an image", "paint", "generate an image", "show me a picture of"]):
            return "image_agent"
        elif any(w in user_input for w in ["calculate", "solve", "math", "evaluate", "plus", "minus", "divided by", "multiplied by"]) or (
            any(char.isdigit() for char in user_input) and any(op in user_input for op in ["+", "-", "*", "/", "%"])
        ):
            return "calculator_agent"
        elif any(w in user_input for w in ["music", "song", "lofi", "track", "play music", "play song", "playlist"]):
            return "music_agent"
        elif any(w in user_input for w in ["youtube", "video", "watch", "clip", "tutorial", "yt"]):
            return "youtube_agent"
        elif any(w in user_input for w in ["search", "web", "news", "weather", "stock", "who is", "what is", "info on", "google", "find out"]):
            return "web_agent"
        elif any(w in user_input for w in ["shut down", "shutdown", "restart", "lock screen", "lock laptop", "lock pc", "open file", "open chrome", "open notepad", "open paint", "open calculator", "mute", "unmute", "volume", "system action"]):
            return "system_agent"
        else:
            return "general_agent"

    # 2. General Conversation response generator
    clean_prompt = prompt
    if "input:" in prompt_lower:
        clean_prompt = prompt.split("Input:")[-1].strip()
    elif "human:" in prompt_lower:
        clean_prompt = prompt.split("Human:")[-1].strip()
    
    clean_lower = clean_prompt.lower()
    
    # Greetings
    if any(w in clean_lower for w in ["hello", "hi", "hey", "greetings", "good morning", "good afternoon"]):
        if "vivek" in clean_lower:
            return "Hii Vivek, hello! How can I assist you today? Ask me to open YouTube, solve equations, search the web, or draw pictures."
        return "Hello! I am your AI assistant. How can I help you today? You can ask me to search the web, play YouTube videos/music, perform math calculations, generate AI images, or control your laptop applications and files!"
    
    # Who are you / Identity
    if any(w in clean_lower for w in ["who are you", "what is your name", "your identity"]):
        return "I am an Advanced Multi-Agent Assistant powered by LangGraph! I coordinate specialized agents for web search, video playing, music, calculations, image generation, and local system actions."

    # Tell me a joke
    if "joke" in clean_lower:
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "Why did the computer go to the doctor? Because it had a virus!",
            "How many programmers does it take to change a light bulb? None, that's a hardware problem!",
            "Why do Java programmers have to wear glasses? Because they don't C#!",
            "What do you call a fly without wings? A walk!"
        ]
        return random.choice(jokes)

    # Thank you
    if any(w in clean_lower for w in ["thank you", "thanks"]):
        return "You're very welcome! Let me know if there's anything else I can do for you."

    # Default general chatbot response fallback
    return f"I processed your query: '{clean_prompt}'. I can search the web, play music, calculate math, or generate images. Try asking 'calculate 50 * 25' or 'generate image of space'!"

def llm_logic(prompt) -> str:
    # Convert LangChain PromptValue structures or lists to standard string
    if hasattr(prompt, "to_string"):
        prompt_str = prompt.to_string()
    elif isinstance(prompt, list):
        prompt_str = "\n".join([str(m) for m in prompt])
    else:
        prompt_str = str(prompt)
        
    print("\n[LLM Input/Prompt]:\n", prompt_str)

    # 1. Try Gemini
    if GEMINI_API_KEY:
        response = call_gemini(prompt_str)
        if response:
            print("[Gemini Response Success]")
            return response
            
    # 2. Try OpenAI
    if OPENAI_API_KEY:
        response = call_openai(prompt_str)
        if response:
            print("[OpenAI Response Success]")
            return response

    # 3. Fallback to Smart Mock Logic
    print("[Using Smart Mock LLM Fallback]")
    return smart_mock_logic(prompt_str)

# LangChain-compatible runnable LLM
llm = RunnableLambda(llm_logic)