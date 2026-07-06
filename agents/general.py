from utils.llm import llm
from langchain_core.prompts import PromptTemplate

general_prompt = PromptTemplate.from_template("""
You are a helpful, creative, and polite AI assistant. Provide a concise, engaging, and friendly response.

Human: {input}
""")

def run(state):
    query = state["input"]
    try:
        chain = general_prompt | llm
        response = chain.invoke({"input": query})
        return {"output": str(response).strip()}
    except Exception as e:
        return {"output": f"🤖 Assistant: I ran into an error processing your query: {str(e)}"}