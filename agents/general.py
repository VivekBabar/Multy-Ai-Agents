from utils.llm import llm
import utils.memory_store as memory_store

def run(state, history=None):
    query = state["input"]
    if history is None:
        history = []
        
    # Format conversation history
    history_str = ""
    for msg in history:
        role = "Human" if msg["role"] == "user" else "Assistant"
        history_str += f"{role}: {msg['content']}\n"
        
    # Get user facts/notes stored in memos
    bg_memory = memory_store.get_background_memories()
    memory_context = f"\n{bg_memory}\n" if bg_memory else ""
    
    prompt = f"""Provide a direct, complete, and useful response to the query.

Strict Rules:
1. Do NOT say generic phrases like "I am your AI assistant" or "As an AI assistant".
2. Always give direct, useful answers immediately without intros, filler, or fluff.
3. If the answer has steps, explain each step clearly and completely.
4. Keep the response fast, clear, and to the point.
5. Never stay silent or give partial output — provide the full answer content.

{memory_context}
{history_str}Human: {query}
Assistant:"""

    try:
        response = llm.invoke(prompt)
        return {"output": str(response).strip()}
    except Exception as e:
        return {"output": f"Error processing query: {str(e)}"}