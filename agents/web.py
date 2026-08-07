import json
import requests
from bs4 import BeautifulSoup

def search_web(query: str):
    """Searches the web using duckduckgo_search, falling back to BeautifulSoup scraper."""
    # 1. Try duckduckgo_search library
    try:
        from duckduckgo_search import DDGS
        with DDGS() as ddgs:
            raw_results = ddgs.text(query, max_results=5)
            results = []
            for r in raw_results:
                results.append({
                    "title": r.get("title", ""),
                    "link": r.get("href", ""),
                    "snippet": r.get("body", "")
                })
            if results:
                return results
    except Exception as e:
        print(f"[DDGS Error]: {e}, falling back to BeautifulSoup scraping.")

    # 2. BeautifulSoup Scraper Fallback
    url = "https://html.duckduckgo.com/html/"
    params = {"q": query}
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        response = requests.post(url, data=params, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")
        results = []
        for result in soup.find_all("a", class_="result__a", limit=5):
            title = result.get_text()
            link = result.get("href")
            
            # Find snippet
            snippet_elem = result.find_next("td", class_="result-snippet")
            snippet = snippet_elem.get_text().strip() if snippet_elem else ""
            
            results.append({
                "title": title.strip(),
                "link": link,
                "snippet": snippet
            })
        return results
    except Exception as e:
        print(f"[Scraper Fallback Error]: {e}")
        return []

def scrape_url_text(url: str) -> str:
    """Crawls a URL and extracts readable text paragraphs."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=5)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")
            # Remove scripts, styles, navigation, headers, footers
            for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
                element.decompose()
            # Extract paragraphs
            paragraphs = [p.get_text().strip() for p in soup.find_all("p")]
            # Filter empty paragraphs
            paragraphs = [p for p in paragraphs if len(p) > 20]
            # Take top paragraphs (up to 5)
            content = "\n\n".join(paragraphs[:5])
            if len(content.strip()) > 100:
                return content.strip()[:4000]
    except Exception as e:
        print(f"[Crawl Error for {url}]: {e}")
    return ""

def run(state, history=None):
    query = state["input"]
    try:
        results = search_web(query)
        if not results:
            return {"output": "❌ No web search results could be retrieved at this moment."}
            
        # Format text-only representation
        formatted_txt = "🌐 **Sources Found**:\n\n"
        for i, r in enumerate(results):
            snippet_txt = f"\n   *\"{r['snippet']}\"*" if r['snippet'] else ""
            formatted_txt += f"{i+1}. [{r['title']}]({r['link']}){snippet_txt}\n\n"
            
        # Add structured payload marker for frontend parsing
        structured_data = f"\n\nWEB_RESULTS_JSON:{json.dumps(results)}"
        
        # Try to crawl the top link for deep analysis
        crawled_text = ""
        crawled_source = ""
        if results:
            top_link = results[0]["link"]
            top_title = results[0]["title"]
            crawled_text = scrape_url_text(top_link)
            if crawled_text:
                crawled_source = f" (Scraped content from: [{top_title}]({top_link}))"
        
        # Summarize snippets or scraped text using the LLM
        from utils.llm import llm
        from langchain_core.prompts import PromptTemplate
        import utils.memory_store as memory_store
        
        bg_memory = memory_store.get_background_memories()
        memory_context_val = f"Stored User Memos/Facts for context:\n{bg_memory}\n" if bg_memory else ""
        
        summary_prompt = PromptTemplate.from_template("""
        Synthesize a direct, useful, and comprehensive answer for the query: "{query}".
        
        {memory_context}
        {crawl_info}
        {crawl_content}
        
        Search Snippets:
        {snippets}
        
        Rules:
        - Do NOT say generic phrases like "I am your AI assistant" or "As an AI assistant".
        - Always give direct, useful answers immediately without filler, intro lines, or fluff.
        - Explain each step or key point clearly and completely.
        - Cite or reference facts from the sources.
        """)
        
        snippets_text = "\n".join([f"- {r['title']}: {r['snippet']}" for r in results if r['snippet']])
        
        crawl_content = f"Scraped Page Content:\n{crawled_text}" if crawled_text else ""
        crawl_info = "We fetched and crawled the full web page of the top search result." if crawled_text else ""
        
        try:
            summary = (summary_prompt | llm).invoke({
                "query": query,
                "snippets": snippets_text,
                "crawl_info": crawl_info,
                "crawl_content": crawl_content,
                "memory_context": memory_context_val
            })
            summary_str = str(summary).strip()
            return {
                "output": f"💡 **Deep Synthesis Report**{crawled_source}:\n\n{summary_str}\n\n" + formatted_txt + structured_data
            }
        except Exception as summary_err:
            print(f"[Synthesis Prompt Error]: {summary_err}")
            return {
                "output": formatted_txt + structured_data
            }
            
    except Exception as e:
        return {"output": f"❌ Error: {str(e)}"}