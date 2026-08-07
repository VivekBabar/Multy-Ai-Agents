import os
import json
import re

MEMOS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "memos.json")

def load_memos():
    if not os.path.exists(MEMOS_FILE):
        return []
    try:
        with open(MEMOS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[Notes Error Loading]: {e}")
        return []

def save_memos(memos):
    try:
        with open(MEMOS_FILE, "w", encoding="utf-8") as f:
            json.dump(memos, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[Notes Error Saving]: {e}")

def run(state, history=None):
    query = state["input"].strip()
    query_lower = query.lower()
    
    memos = load_memos()
    
    # 1. Check for deletion
    delete_match = re.search(r"(delete|remove|clear) (note|memo|reminder)\s*(\d+)", query_lower)
    if not delete_match:
        # Check if the query is just "delete 1" or "remove 2" when listing notes is the context
        delete_match = re.search(r"^(delete|remove|clear)\s*(\d+)$", query_lower)
        
    if delete_match:
        try:
            index = int(delete_match.group(delete_match.lastindex)) - 1
            if 0 <= index < len(memos):
                removed = memos.pop(index)
                save_memos(memos)
                return {"output": f"🗑️ Memo removed: \"{removed}\""}
            else:
                return {"output": f"❌ Invalid index. You have {len(memos)} active memos."}
        except Exception as e:
            return {"output": f"❌ Error deleting memo: {str(e)}"}
            
    # 2. Check for listing
    if any(w in query_lower for w in ["list notes", "show notes", "what are my notes", "list memos", "show memos", "view reminders", "what are my reminders"]):
        if not memos:
            return {"output": "📝 You have no memos saved yet. You can say 'remember to water plants' or 'save memo buy groceries' to add one!"}
        
        output = "📝 **Your Memos & Reminders**:\n\n"
        for i, memo in enumerate(memos):
            output += f"{i+1}. {memo}\n"
        output += "\n👉 *Type 'delete [number]' to delete a memo.*"
        return {"output": output}
        
    # 3. Check for adding a memo
    # Extract memo content by stripping prefixes
    memo_content = query
    prefixes = [
        r"^remind me to", r"^remember to", r"^save note", r"^save memo", r"^add note", r"^add memo", 
        r"^write down", r"^note down", r"^make a note that"
    ]
    for pattern in prefixes:
        matched = re.match(pattern, query_lower)
        if matched:
            memo_content = query[matched.end():].strip()
            break
            
    # Clean capitalization
    memo_content = memo_content.strip()
    if memo_content.lower().startswith("that "):
        memo_content = memo_content[5:].strip()
        
    # Capitalize first letter
    if memo_content:
        memo_content = memo_content[0].upper() + memo_content[1:]
        
    if not memo_content or len(memo_content) < 2:
        return {"output": "📝 Memo content is too short. Try: 'remember to write the report tonight'."}
        
    memos.append(memo_content)
    save_memos(memos)
    
    return {"output": f"✅ Saved to memory: \"{memo_content}\"\n\nSay 'show notes' to see all list items."}
