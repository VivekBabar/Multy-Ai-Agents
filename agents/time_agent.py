import datetime
from utils.llm import llm

def run(state):
    query = state["input"]
    now = datetime.datetime.now()
    time_str = now.strftime("%I:%M %p")
    date_str = now.strftime("%A, %B %d, %Y")
    
    prompt = f"""The current local time is {time_str} and the date is {date_str}.
    The user asked: "{query}".
    Provide a direct response answering their question using the actual current time and date.
    Do NOT say generic phrases like "I am your AI assistant".
    
    Response:"""
    
    try:
        response = llm.invoke(prompt)
        return {"output": str(response).strip()}
    except Exception as e:
        return {"output": f"⏰ Current Local Time: **{time_str}**\n📅 Date: **{date_str}**"}
