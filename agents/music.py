import yt_dlp
import json

def search_music(query):
    """Searches YouTube for music tracks specifically."""
    search_query = f"{query} music song audio"
    ydl_opts = {
        "quiet": True,
        "extract_flat": True,
        "skip_download": True
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            result = ydl.extract_info(f"ytsearch5:{search_query}", download=False)
            
        tracks = []
        if result and "entries" in result:
            for entry in result["entries"]:
                if entry and "id" in entry:
                    tracks.append({
                        "id": entry["id"],
                        "title": entry.get("title", "Unknown Track"),
                        "link": f"https://www.youtube.com/watch?v={entry['id']}",
                        "thumbnail": f"https://img.youtube.com/vi/{entry['id']}/mqdefault.jpg"
                    })
        return tracks
    except Exception as e:
        print(f"[Music Search Error]: {e}")
        return []

def run(state):
    query = state["input"].strip()
    query_lower = query.lower()
    
    # Retrieve previous results stored in memory
    prev_results = state.get("music_results") or []
    
    is_play_command = False
    track_index = -1
    
    # Handle "play 2" command from suggestion list
    if "play" in query_lower:
        digits = [int(s) for s in query_lower.split() if s.isdigit()]
        if digits:
            track_index = digits[0] - 1
            is_play_command = True
            
    if is_play_command and prev_results:
        if 0 <= track_index < len(prev_results):
            selected = prev_results[track_index]
            return {
                "output": f"🎵 Now playing track: **{selected['title']}**\n\nPLAY_MUSIC_ID:{selected['id']}",
                "music_results": prev_results
            }
            
    # Perform a new music search
    clean_query = query_lower.replace("play", "").replace("music", "").replace("song", "").replace("track", "").strip()
    if not clean_query:
        clean_query = "chill lofi beats for coding"
        
    results = search_music(clean_query)
    if not results:
        return {
            "output": f"❌ No tracks found for '{clean_query}'.",
            "music_results": []
        }
        
    # Autoplay the top suggestion and show other options
    top_track = results[0]
    suggestions = results[1:]
    
    formatted = f"🎵 Playing: **{top_track['title']}**\n\nPLAY_MUSIC_ID:{top_track['id']}\n\n"
    if suggestions:
        formatted += "📻 **Alternative Tracks**:\n"
        for i, track in enumerate(suggestions):
            formatted += f"{i+2}. {track['title']}\n"
        formatted += "\n👉 *Type 'play [number]' to play any other track!*"
        
    # Serialize tracks metadata
    structured = f"\n\nMUSIC_RESULTS_JSON:{json.dumps(results)}"
    
    return {
        "output": formatted + structured,
        "music_results": results
    }