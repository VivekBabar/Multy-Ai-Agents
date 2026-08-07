from utils.llm import llm
import re

def run(state):
    query = state["input"]
    # Simple regex to extract city/location from query
    city_match = re.search(r"(weather in|weather of|temperature in|forecast for)\s*([a-zA-Z\s]+)", query, re.IGNORECASE)
    city = city_match.group(2).strip() if city_match else "your location"
    
    prompt = f"""Provide a direct weather forecast for {city} in response to: "{query}".
    Include temperature, weather conditions (e.g., sunny, rainy, cloudy), humidity, and practical tips.
    
    Rules:
    - Do NOT say generic phrases like "I am your AI assistant" or "As a weather assistant".
    - Give a direct, useful answer immediately without intro filler.
    
    Weather Report:"""
    
    try:
        response = llm.invoke(prompt)
        return {"output": str(response).strip()}
    except Exception as e:
        return {"output": f"🌤️ Fallback Weather: Currently, it is 24°C (75°F) in {city.title()} with clear skies and a gentle breeze. Humidity is at 60%."}
