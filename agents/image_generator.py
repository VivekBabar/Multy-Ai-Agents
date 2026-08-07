import urllib.parse
import random

def run(state):
    query = state["input"]
    clean_query = query.lower()
    
    # Strip common query prefixes to isolate the core image description
    prefixes = [
        "generate image of", 
        "generate an image of", 
        "create image of", 
        "create an image of", 
        "draw a picture of", 
        "draw a", 
        "draw", 
        "make an image of", 
        "paint a picture of", 
        "show me a picture of", 
        "image of",
        "generate"
    ]
    for word in prefixes:
        clean_query = clean_query.replace(word, "")
        
    clean_query = clean_query.strip()
    if not clean_query:
        clean_query = "a futuristic holographic artificial intelligence core"
        
    # URL encode the clean prompt
    encoded_prompt = urllib.parse.quote(clean_query)
    
    # Generate random seed to ensure unique generations on repeat queries
    seed = random.randint(1, 999999)
    
    # Construct Pollinations.ai URL
    image_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=768&nologo=true&seed={seed}"
    
    return {
        "output": f"🎨 Generated Image for: *{clean_query.capitalize()}*\n\nIMAGE_URL:{image_url}"
    }
