from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os
import uvicorn
import re
import json

from main import app as agent_app

server = FastAPI(
    title="Advanced Multi-Agent Assistant",
    description="Backend API serving the LangGraph multi-agent workspace"
)

# Enable CORS for local testing
server.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default_web_session"

class KeyUpdateRequest(BaseModel):
    gemini_key: str = None
    openai_key: str = None

def parse_agent_response(text: str):
    """
    Parses structured tokens out of the raw response output string.
    This separates the conversational replies from the rich metadata.
    """
    data = {
        "text": text,
        "web_results": None,
        "youtube_results": None,
        "music_results": None,
        "play_video_id": None,
        "play_music_id": None,
        "image_url": None
    }
    
    # 1. Parse Web Results JSON
    web_match = re.search(r"WEB_RESULTS_JSON:(.*)$", text, re.MULTILINE)
    if web_match:
        try:
            data["web_results"] = json.loads(web_match.group(1).strip())
            text = text.replace(web_match.group(0), "")
        except Exception as e:
            print(f"[Parse Web JSON Error]: {e}")
            
    # 2. Parse YouTube Results JSON
    yt_match = re.search(r"YOUTUBE_RESULTS_JSON:(.*)$", text, re.MULTILINE)
    if yt_match:
        try:
            data["youtube_results"] = json.loads(yt_match.group(1).strip())
            text = text.replace(yt_match.group(0), "")
        except Exception as e:
            print(f"[Parse YouTube JSON Error]: {e}")
            
    # 3. Parse Music Results JSON
    music_match = re.search(r"MUSIC_RESULTS_JSON:(.*)$", text, re.MULTILINE)
    if music_match:
        try:
            data["music_results"] = json.loads(music_match.group(1).strip())
            text = text.replace(music_match.group(0), "")
        except Exception as e:
            print(f"[Parse Music JSON Error]: {e}")
            
    # 4. Parse Inline Video ID Play
    play_vid_match = re.search(r"PLAY_VIDEO_ID:([a-zA-Z0-9_-]+)", text)
    if play_vid_match:
        data["play_video_id"] = play_vid_match.group(1).strip()
        text = text.replace(play_vid_match.group(0), "")
        
    # 5. Parse Inline Music ID Play
    play_mus_match = re.search(r"PLAY_MUSIC_ID:([a-zA-Z0-9_-]+)", text)
    if play_mus_match:
        data["play_music_id"] = play_mus_match.group(1).strip()
        text = text.replace(play_mus_match.group(0), "")
        
    # 6. Parse Generated Image URL
    img_match = re.search(r"IMAGE_URL:([^\s\n\r]+)", text)
    if img_match:
        data["image_url"] = img_match.group(1).strip()
        text = text.replace(img_match.group(0), "")
        
    data["text"] = text.strip()
    return data

# Mount static folder
os.makedirs("static", exist_ok=True)
server.mount("/static", StaticFiles(directory="static"), name="static")

@server.get("/")
def read_root():
    return FileResponse("static/index.html")

@server.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
        
    config = {"configurable": {"thread_id": req.session_id}}
    
    import utils.memory_store as memory_store
    try:
        current_state = agent_app.get_state(config)
        if not current_state.values.get("chat_history"):
            persisted_history = memory_store.load_history(req.session_id)
            if persisted_history:
                agent_app.update_state(config, {"chat_history": persisted_history})
    except Exception as state_err:
        print(f"[State Update Error]: {state_err}")
    
    try:
        # Run graph execution loop
        result = agent_app.invoke(
            {"input": req.message, "trace": []},
            config=config
        )
        
        # Save updated history
        updated_history = result.get("chat_history", [])
        if updated_history:
            try:
                memory_store.save_history(req.session_id, updated_history)
            except Exception as save_err:
                print(f"[Save History Error]: {save_err}")
        
        raw_output = result.get("output", "")
        parsed = parse_agent_response(raw_output)
        
        return {
            "text": parsed["text"],
            "trace": result.get("trace", []),
            "web_results": parsed["web_results"],
            "youtube_results": parsed["youtube_results"],
            "music_results": parsed["music_results"],
            "play_video_id": parsed["play_video_id"],
            "play_music_id": parsed["play_music_id"],
            "image_url": parsed["image_url"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent Graph error: {str(e)}")

@server.get("/api/status")
def status_endpoint():
    import utils.llm
    active_prov = "Smart Mock LLM"
    if utils.llm.GEMINI_API_KEY:
        active_prov = "Gemini API"
    elif utils.llm.OPENAI_API_KEY:
        active_prov = "OpenAI API"
        
    return {
        "gemini_api_key_configured": bool(utils.llm.GEMINI_API_KEY),
        "openai_api_key_configured": bool(utils.llm.OPENAI_API_KEY),
        "active_provider": active_prov
    }

@server.post("/api/keys")
def keys_endpoint(req: KeyUpdateRequest):
    import utils.llm
    if req.gemini_key is not None:
        key_stripped = req.gemini_key.strip()
        os.environ["GEMINI_API_KEY"] = key_stripped
        utils.llm.GEMINI_API_KEY = key_stripped if key_stripped else None
        
    if req.openai_key is not None:
        key_stripped = req.openai_key.strip()
        os.environ["OPENAI_API_KEY"] = key_stripped
        utils.llm.OPENAI_API_KEY = key_stripped if key_stripped else None
        
    import utils.llm
    active_prov = "Smart Mock LLM"
    if utils.llm.GEMINI_API_KEY:
        active_prov = "Gemini API"
    elif utils.llm.OPENAI_API_KEY:
        active_prov = "OpenAI API"
        
    return {
        "status": "success", 
        "active_provider": active_prov
    }

@server.get("/api/history/{session_id}")
def get_history_endpoint(session_id: str):
    import utils.memory_store as memory_store
    history = memory_store.load_history(session_id)
    return {"history": history}

if __name__ == "__main__":
    print("Starting FastAPI Server on http://localhost:8000 ...")
    uvicorn.run(server, host="0.0.0.0", port=9008)
