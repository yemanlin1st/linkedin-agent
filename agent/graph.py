from langgraph.graph import StateGraph, END
from agent.state import AgentState
from agent.nodes import (
    scrape_node, filter_node, generate_node,
    verify_node, human_approval_node, post_node, end_node,
)
from agent.edges import after_verify, after_approval

def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("scrape",         scrape_node)
    graph.add_node("filter",         filter_node)
    graph.add_node("generate",       generate_node)
    graph.add_node("verify",         verify_node)
    graph.add_node("human_approval", human_approval_node)
    graph.add_node("post",           post_node)
    graph.add_node("end",            end_node)

    graph.set_entry_point("scrape")

    graph.add_edge("scrape",   "filter")
    graph.add_edge("filter",   "generate")
    graph.add_edge("generate", "verify")
    graph.add_edge("post",     "end")
    graph.add_edge("end",      END)

    graph.add_conditional_edges("verify", after_verify, {
        "human_approval": "human_approval",
        "generate":       "generate",
        "end":            "end",
    })

    graph.add_conditional_edges("human_approval", after_approval, {
        "post":     "post",
        "generate": "generate",
        "end":      "end",
    })

    return graph.compile()

agent_graph = build_graph()