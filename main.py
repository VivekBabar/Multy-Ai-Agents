from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from typing import TypedDict, List, Optional

from router import route_query

# Import agent modules
from agents import web, youtube, general, music, calculator, image_generator, system, notes, weather, time_agent

# ===============================
# 🔹 STATE DEFINITION
# ===============================
class AgentState(TypedDict):
    input: str
    agent: str
    output: str
    youtube_results: Optional[List[dict]]
    music_results: Optional[List[dict]]
    trace: Optional[List[str]]
    chat_history: Optional[List[dict]]


def update_history(state: AgentState, output: str):
    history = state.get("chat_history") or []
    new_history = list(history)
    new_history.append({"role": "user", "content": state["input"]})
    new_history.append({"role": "assistant", "content": output})
    return new_history


# ===============================
# 🔹 NODE WRAPPERS (Trace Tracking)
# ===============================
def router_node(state: AgentState):
    agent_name = route_query(state["input"])
    trace = state.get("trace") or []
    new_trace = trace + ["router"]
    return {"agent": agent_name, "trace": new_trace}


def web_agent_node(state: AgentState):
    history = state.get("chat_history") or []
    res = web.run(state, history)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["web_agent"]
    return res


def youtube_agent_node(state: AgentState):
    res = youtube.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["youtube_agent"]
    return res


def music_agent_node(state: AgentState):
    res = music.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["music_agent"]
    return res


def general_agent_node(state: AgentState):
    history = state.get("chat_history") or []
    res = general.run(state, history)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["general_agent"]
    return res


def calculator_agent_node(state: AgentState):
    res = calculator.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["calculator_agent"]
    return res


def image_agent_node(state: AgentState):
    res = image_generator.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["image_agent"]
    return res


def system_agent_node(state: AgentState):
    res = system.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["system_agent"]
    return res


def notes_agent_node(state: AgentState):
    history = state.get("chat_history") or []
    res = notes.run(state, history)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["notes_agent"]
    return res


def weather_agent_node(state: AgentState):
    res = weather.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["weather_agent"]
    return res


def time_agent_node(state: AgentState):
    res = time_agent.run(state)
    res["chat_history"] = update_history(state, res.get("output", ""))
    trace = state.get("trace") or []
    res["trace"] = trace + ["time_agent"]
    return res


# ===============================
# 🔹 AGENT SELECTOR
# ===============================
def agent_selector(state: AgentState):
    return state["agent"]


# ===============================
# 🔹 STATE GRAPH COMPILATION
# ===============================
graph = StateGraph(AgentState)

# Add Nodes
graph.add_node("router", router_node)
graph.add_node("web_agent", web_agent_node)
graph.add_node("youtube_agent", youtube_agent_node)
graph.add_node("general_agent", general_agent_node)
graph.add_node("music_agent", music_agent_node)
graph.add_node("calculator_agent", calculator_agent_node)
graph.add_node("image_agent", image_agent_node)
graph.add_node("system_agent", system_agent_node)
graph.add_node("notes_agent", notes_agent_node)
graph.add_node("weather_agent", weather_agent_node)
graph.add_node("time_agent", time_agent_node)

# Set Entry
graph.set_entry_point("router")

# Set Conditional Edges
graph.add_conditional_edges(
    "router",
    agent_selector,
    {
        "web_agent": "web_agent",
        "youtube_agent": "youtube_agent",
        "general_agent": "general_agent",
        "music_agent": "music_agent",
        "calculator_agent": "calculator_agent",
        "image_agent": "image_agent",
        "system_agent": "system_agent",
        "notes_agent": "notes_agent",
        "weather_agent": "weather_agent",
        "time_agent": "time_agent",
    },
)

# Set End Edges
graph.add_edge("web_agent", END)
graph.add_edge("youtube_agent", END)
graph.add_edge("general_agent", END)
graph.add_edge("music_agent", END)
graph.add_edge("calculator_agent", END)
graph.add_edge("image_agent", END)
graph.add_edge("system_agent", END)
graph.add_edge("notes_agent", END)
graph.add_edge("weather_agent", END)
graph.add_edge("time_agent", END)

# Use memory checkpointing for context persistence across turns
memory = MemorySaver()
app = graph.compile(checkpointer=memory)


#CLI RUN LOOP

if __name__ == "__main__":
    print("Starting LangGraph CLI (Type 'exit' to quit)...")
    config = {"configurable": {"thread_id": "cli_session"}}
    while True:
        try:
            user_input = input("\n🧠 You: ")
            if user_input.lower() in ["exit", "quit"]:
                break
            
            result = app.invoke(
                {"input": user_input, "trace": []},
                config=config
            )
            
            print(f"🧬 Path taken: {' -> '.join(result.get('trace', []))}")
            print("🤖 AI:", result["output"])
        except KeyboardInterrupt:
            break
        except Exception as e:
            print("❌ CLI Error:", str(e))