from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents.critique import critique_node, should_retry
from app.agents.extraction import extraction_node
from app.agents.intake import intake_node
from app.agents.output import output_node
from app.agents.state import ExtractionState
from app.agents.structuring import structuring_node


def _switch_to_fallback(state: ExtractionState) -> ExtractionState:
    return {"used_fallback": True}


def _noop(state: ExtractionState) -> ExtractionState:
    return {}


def build_graph():
    graph = StateGraph(ExtractionState)

    graph.add_node("intake", intake_node)
    graph.add_node("extraction", extraction_node)
    graph.add_node("critique", critique_node)
    graph.add_node("switch_to_fallback", _switch_to_fallback)
    graph.add_node("retry_same_server", _noop)
    graph.add_node("structuring", structuring_node)
    graph.add_node("output", output_node)

    graph.set_entry_point("intake")

    def route_after_intake(state: ExtractionState) -> str:
        return "extraction" if state.get("intake_ok") else "output"

    graph.add_conditional_edges(
        "intake", route_after_intake, {"extraction": "extraction", "output": "output"}
    )
    graph.add_edge("extraction", "critique")

    graph.add_conditional_edges(
        "critique",
        should_retry,
        {
            "structure": "structuring",
            "retry_with_fallback": "switch_to_fallback",
            "retry_same_server": "retry_same_server",
        },
    )
    graph.add_edge("switch_to_fallback", "extraction")
    graph.add_edge("retry_same_server", "extraction")

    graph.add_edge("structuring", "output")
    graph.add_edge("output", END)

    return graph.compile()


extraction_graph = build_graph()
