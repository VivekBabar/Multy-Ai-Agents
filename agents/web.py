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

def run(state):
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
        
        # Summarize snippets using the LLM
        from utils.llm import llm
        from langchain_core.prompts import PromptTemplate
        
        summary_prompt = PromptTemplate.from_template("""
        You are a research summarizer assistant. Please synthesize a concise summary of the search results for the query: "{query}".
        
        Search Snippets:
        {results}
        
        Rules:
        - Summarize the key findings in 2-4 sentences.
        - Be objective and clear.
        - If the query is about current time or year, state it based on the snippets.
        """)
        
        snippets_text = "\n".join([f"- {r['title']}: {r['snippet']}" for r in results if r['snippet']])
        
        try:
            summary = (summary_prompt | llm).invoke({"query": query, "results": snippets_text})
            summary_str = str(summary).strip()
            return {
                "output": f"💡 **Synthesis**:\n{summary_str}\n\n" + formatted_txt + structured_data
            }
        except Exception as summary_err:
            print(f"[Synthesis Prompt Error]: {summary_err}")
            return {
                "output": formatted_txt + structured_data
            }
            
    except Exception as e:
        return {"output": f"❌ Error: {str(e)}"}