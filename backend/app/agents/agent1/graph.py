from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from app.agents.agent1.discovery import discovery_agent_node, route_after_discovery
from app.agents.agent1.integrations import (
    erpnext_sync_node,
    google_docs_node,
    persist_spec_node,
    prepare_final_output_node,
)
from app.agents.agent1.state import YouIState
from app.agents.agent1.structuring import (
    build_fingerprint_node,
    init_loop_state_node,
    spec_structurer_node,
)
from app.agents.agent1.uniqueness import (
    increment_retry_node,
    route_after_filter,
    route_after_judge,
    search_and_filter_node,
    similarity_judge_node,
)


def build_youi_graph(checkpointer: BaseCheckpointSaver | None = None):
    builder = StateGraph(YouIState)

    builder.add_node("discovery_agent", discovery_agent_node)
    builder.add_node("init_loop_state", init_loop_state_node)
    builder.add_node("spec_structurer", spec_structurer_node)
    builder.add_node("build_fingerprint", build_fingerprint_node)
    builder.add_node("search_and_filter", search_and_filter_node)
    builder.add_node("similarity_judge", similarity_judge_node)
    builder.add_node("increment_retry", increment_retry_node)
    builder.add_node("prepare_final_output", prepare_final_output_node)
    builder.add_node("persist_spec", persist_spec_node)
    builder.add_node("google_docs", google_docs_node)
    builder.add_node("erpnext_sync", erpnext_sync_node)

    builder.add_edge(START, "discovery_agent")
    builder.add_conditional_edges(
        "discovery_agent",
        route_after_discovery,
        {
            "init_loop_state": "init_loop_state",
            END: END,
        },
    )
    builder.add_edge("init_loop_state", "spec_structurer")
    builder.add_edge("spec_structurer", "build_fingerprint")
    builder.add_edge("build_fingerprint", "search_and_filter")
    builder.add_conditional_edges(
        "search_and_filter",
        route_after_filter,
        {
            "similarity_judge": "similarity_judge",
            "prepare_final_output": "prepare_final_output",
        },
    )
    builder.add_conditional_edges(
        "similarity_judge",
        route_after_judge,
        {
            "increment_retry": "increment_retry",
            "prepare_final_output": "prepare_final_output",
        },
    )
    builder.add_edge("increment_retry", "spec_structurer")
    builder.add_edge("prepare_final_output", "persist_spec")
    builder.add_edge("persist_spec", "google_docs")
    builder.add_edge("google_docs", "erpnext_sync")
    builder.add_edge("erpnext_sync", END)

    active_checkpointer = checkpointer or MemorySaver()
    return builder.compile(checkpointer=active_checkpointer)
