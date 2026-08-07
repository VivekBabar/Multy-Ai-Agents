import yt_dlp
import json

def search_youtube(query):
    """Searches YouTube using yt_dlp and returns clean details including video IDs."""
    ydl_opts = {
        "quiet": True,
        "extract_flat": True,
        "skip_download": True
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(f"ytsearch5:{query}", download=False)
            
        videos = []
        if result and "entries" in result:
            for entry in result["entries"]:
                if entry and "id" in entry:
                    videos.append({
                        "id": entry["id"],
                        "title": entry.get("title", "No Title"),
                        "link": f"https://www.youtube.com/watch?v={entry['id']}",
                        "thumbnail": f"https://img.youtube.com/vi/{entry['id']}/mqdefault.jpg"
                    })
        return videos
    except Exception as e:
        print(f"[YouTube Search Error]: {e}")
        return []

def run(state):
    query = state["input"].strip()
    query_lower = query.lower()
    
    # Get previous results stored in LangGraph state memory
    prev_results = state.get("youtube_results") or []
    
    is_play_command = False
    video_index = -1
    
    # Detect play command (e.g. "play 1", "play number 3")
    if "play" in query_lower:
        # Extract numeric index
        digits = [int(s) for s in query_lower.split() if s.isdigit()]
        if digits:
            video_index = digits[0] - 1
            is_play_command = True
        elif "first" in query_lower or "play 1" in query_lower:
            video_index = 0
            is_play_command = True
        elif "second" in query_lower:
            video_index = 1
            is_play_command = True
            
    if is_play_command:
        if 0 <= video_index < len(prev_results):
            selected = prev_results[video_index]
            return {
                "output": f"▶️ Now playing: **{selected['title']}**\n\nPLAY_VIDEO_ID:{selected['id']}",
                "youtube_results": prev_results  # persist results in memory
            }
        else:
            return {
                "output": f"❌ Invalid choice. I have {len(prev_results)} videos in search history. Try 'play 1' to 'play {len(prev_results)}'.",
                "youtube_results": prev_results
            }
            
    # Clean the search term
    clean_query = query_lower.replace("youtube", "").replace("search", "").replace("find", "").replace("play", "").strip()
    if not clean_query:
        clean_query = "trending coding music"
        
    results = search_youtube(clean_query)
    if not results:
        return {
            "output": f"❌ I couldn't find any videos on YouTube for '{clean_query}'.",
            "youtube_results": []
        }
        
    formatted = "📺 **YouTube Search Results**:\n\n"
    for i, v in enumerate(results):
        formatted += f"{i+1}. **{v['title']}**\n"
        
    formatted += "\n👉 *Type **'play 1'** or click a video below to watch it!*"
    
    # Serialize results to structured marker for Web frontend
    structured = f"\n\nYOUTUBE_RESULTS_JSON:{json.dumps(results)}"
    
    return {
        "output": formatted + structured,
        "youtube_results": results  # Save results to graph state memory
    }