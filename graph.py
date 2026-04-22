from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from nodes.notifier_node import notifier_node
from nodes.scanner_node import scanner_node
from nodes.summarizer_node import summarizer_node
from state import AgentState


def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("scanner", scanner_node)
    workflow.add_node("summarizer", summarizer_node)
    workflow.add_node("notifier", notifier_node)
    workflow.add_edge(START, "scanner")
    workflow.add_edge("scanner", "summarizer")
    workflow.add_edge("summarizer", "notifier")
    workflow.add_edge("notifier", END)
    return workflow.compile()


app = build_graph()

