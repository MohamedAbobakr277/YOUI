from typing import Any
from langchain_core.messages import HumanMessage
from app.agents.agent1.graph import build_youi_graph
from app.schemas.chat import ChatResponse


def _describe_step(node_name: str, update: dict[str, Any]) -> str | None:
    if node_name == "init_loop_state":
        return "Structured design specification"
    if node_name == "build_fingerprint":
        return "Generated design fingerprint"
    if node_name == "search_and_filter":
        count = update.get("candidate_count", 0)
        candidates = update.get("candidates", [])
        if count > 0 and candidates:
            top = candidates[0]
            pct = round(float(top.get("score", 0)) * 100, 1)
            return f"Uniqueness check: found {count} similar design(s) (closest: {top.get('project_name')} at {pct}%)"
        return "Uniqueness check: no close matches found"
    if node_name == "similarity_judge":
        if update.get("judgment", {}).get("is_duplicate"):
            return "Design review: too similar to existing spec \u2014 regenerating"
        return "Design review: unique design verified"
    if node_name == "increment_retry":
        return f"Regenerating variation (attempt {update.get('attempt', 1)})"
    if node_name == "persist_spec":
        return "Saved specification & embeddings to MongoDB"
    if node_name == "google_docs" and update.get("google_doc_id"):
        return f"Created Google Doc ({update['google_doc_id']})"
    if node_name == "erpnext_sync" and update.get("erpnext_project_name"):
        return f"Synced to ERPNext ({update['erpnext_project_name']})"
    return None


class YouIOrchestrator:
    def __init__(self) -> None:
        self._graph = build_youi_graph()

    def run_chat_turn(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
        conversation_id: str | None = None,
        user_override: bool = False,
    ) -> ChatResponse:
        config = {"configurable": {"thread_id": session_id}}
        process_steps: list[str] = []
        payload: dict[str, Any] = {
            "messages": [HumanMessage(content=message)],
            "user_override": user_override,
        }
        if user_id:
            payload["user_id"] = user_id
        if conversation_id:
            payload["conversation_id"] = conversation_id

        for event in self._graph.stream(
            payload,
            config=config,
            stream_mode="updates",
        ):
            for node_name, update in event.items():
                if isinstance(update, dict):
                    step = _describe_step(node_name, update)
                    if step:
                        process_steps.append(step)

        result = self._graph.get_state(config).values
        is_spec_complete = bool(result.get("is_spec_complete", False))
        final_output = result.get("final_output") if is_spec_complete else None
        reply = final_output or result.get("agent_output", "")
        google_doc_id = result.get("google_doc_id") if is_spec_complete else None
        google_doc_url = (
            f"https://docs.google.com/document/d/{google_doc_id}/edit"
            if google_doc_id
            else None
        )

        return ChatResponse(
            reply=reply,
            agent_output=reply,
            final_output=final_output,
            is_spec_complete=is_spec_complete,
            spec_id=result.get("spec_id") if is_spec_complete else None,
            status=result.get("status") if is_spec_complete else None,
            attempts=result.get("attempt", 0) if is_spec_complete else 0,
            process_steps=process_steps,
            google_doc_id=google_doc_id,
            google_doc_url=google_doc_url,
            erpnext_project_name=result.get("erpnext_project_name") if is_spec_complete else None,
        )
