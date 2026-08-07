import os
import json

HISTORY_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "chat_history.json")
MEMOS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "memos.json")

def load_history(session_id: str):
    """Loads chat history for a session from the persistent JSON file."""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get(session_id, [])
    except Exception as e:
        print(f"[Memory Store Error Loading History]: {e}")
        return []

def save_history(session_id: str, history: list):
    """Saves chat history for a session to the persistent JSON file."""
    try:
        data = {}
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except Exception:
                    data = {}
        
        data[session_id] = history
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[Memory Store Error Saving History]: {e}")

def get_background_memories():
    """Loads saved notes and memos from memos.json to use as background context."""
    if not os.path.exists(MEMOS_FILE):
        return ""
    try:
        with open(MEMOS_FILE, "r", encoding="utf-8") as f:
            memos = json.load(f)
            if not memos:
                return ""
            formatted = "Background Memory (User Facts & Memos):\n"
            for i, memo in enumerate(memos):
                formatted += f"- {memo}\n"
            return formatted
    except Exception as e:
        print(f"[Memory Store Error Reading Memos]: {e}")
        return ""
