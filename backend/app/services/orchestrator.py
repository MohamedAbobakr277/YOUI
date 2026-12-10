import json
import logging
import re
from time import monotonic
from typing import Any, Iterator

from langchain_core.callbacks import get_usage_metadata_callback
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.agent1.graph import build_youi_graph
from app.agents.agent2.build_graph import approved_spec, build_graph
from app.agents.agent2.edit_graph import edit_graph
from app.agents.agent2.project import build_archive
from app.repositories import builds
from app.repositories import conversations as conv_repo
from app.schemas.chat import ChatResponse
from app.schemas.spec import DesignSpec

logger = logging.getLogger(__name__)

PILLAR_KEYWORDS = [
    ("brand", "identity", "vibe", "archetype"),
    ("audience", "persona", "use case", "users"),
    ("color", "palette", "font", "typography"),
    ("page", "screen", "wireframe", "layout"),
    ("cta", "call-to-action", "call to action", "feature", "interactive"),
]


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


def _extract_suggestions(reply_text: str) -> list[str]:
    match = re.search(r"(?:for example|e\.g\.,?|examples?:)\s*([^\n)]+)", reply_text, re.IGNORECASE)
    if not match:
        return []
    raw = match.group(1).strip().rstrip(".)")
    parts = [p.strip(" \"'•-") for p in re.split(r",|\bor\b", raw) if p.strip()]
    cleaned = [p for p in parts if 2 <= len(p) <= 48]
    return cleaned[:4]


def _infer_pillars_progress(
    prior: list[bool],
    user_message: str,
    reply_text: str,
    is_complete: bool,
) -> list[bool]:
    if is_complete:
        return [True, True, True, True, True]
    combined = f"{user_message} {reply_text}".lower()
    progress = list(prior) if len(prior) == 5 else [False, False, False, False, False]
    for idx, keywords in enumerate(PILLAR_KEYWORDS):
        if any(kw in combined for kw in keywords):
            progress[idx] = True
    return progress


def _ndjson(event_type: str, data: Any) -> str:
    return json.dumps({"type": event_type, "data": data}, ensure_ascii=False) + "\n"


class YouIOrchestrator:
    def __init__(self) -> None:
        self._graph = build_youi_graph()
        self._build_graph = build_graph()
        self._edit_graph = edit_graph()

    def run_chat_turn(
        self,
        session_id: str,
        message: str,
        user_id: str | None = None,
        conversation_id: str | None = None,
        user_override: bool = False,
        authenticated: bool = False,
    ) -> ChatResponse:
        config = {"configurable": {"thread_id": session_id}}
        process_steps: list[str] = []
        payload: dict[str, Any] = {
            "messages": [HumanMessage(content=message)],
            "user_override": user_override,
            "authenticated": authenticated,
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

    def stream_chat_turn(
        self,
        conversation_id: str,
        user_id: str,
        message: str,
        user_override: bool = False,
    ) -> Iterator[str]:
        conv = conv_repo.get_conversation(conversation_id, user_id)
        if not conv:
            yield _ndjson("error", {"code": "CONVERSATION_NOT_FOUND", "message": "Conversation not found."})
            yield _ndjson("done", {})
            return

        config = {"configurable": {"thread_id": conversation_id}}
        existing_state = self._graph.get_state(config).values or {}
        history_messages = []
        if not existing_state.get("messages"):
            for m in conv_repo.list_messages(conversation_id, user_id):
                if m.get("role") == "user":
                    history_messages.append(HumanMessage(content=m.get("content", "")))
                elif m.get("role") == "assistant":
                    history_messages.append(AIMessage(content=m.get("content", "")))

        conv_repo.append_message(conversation_id, user_id, role="user", content=message)
        if conv.get("title") == "New Design Chat":
            short_title = message.strip().splitlines()[0][:42]
            if short_title:
                conv_repo.update_conversation(conversation_id, user_id, {"title": short_title})

        yield _ndjson("status", {"phase": "asking", "label": "Thinking through your brand..."})

        payload: dict[str, Any] = {
            "messages": [*history_messages, HumanMessage(content=message)],
            "authenticated": True,
            "user_id": user_id,
            "conversation_id": conversation_id,
            "user_override": user_override,
        }

        try:
            is_complete = False
            for event in self._graph.stream(payload, config=config, stream_mode="updates"):
                for node_name, update in event.items():
                    if not isinstance(update, dict):
                        continue
                    if node_name == "discovery_agent":
                        is_complete = bool(update.get("is_spec_complete", False))
                        if is_complete:
                            yield _ndjson(
                                "status",
                                {"phase": "preparing_spec", "label": "Preparing your UI Design Specification..."},
                            )
                    else:
                        step_label = _describe_step(node_name, update)
                        if step_label:
                            yield _ndjson("status", {"phase": "preparing_spec", "label": step_label})

            result = self._graph.get_state(config).values
            is_spec_complete = bool(result.get("is_spec_complete", False))
            final_output = result.get("final_output") if is_spec_complete else None
            if is_spec_complete:
                spec_obj = result.get("spec") or {}
                project_label = spec_obj.get("project_name", "your brand")
                reply = (
                    f"Your UI Design Specification for {project_label} is ready! "
                    "I've opened it in the specification panel on the right — you can copy it, "
                    "export as Markdown or PDF, open it in Google Docs, or ask me for changes."
                )
            else:
                reply = result.get("agent_output", "")

            words = reply.split(" ")
            chunk_size = 6
            for i in range(0, len(words), chunk_size):
                piece = " ".join(words[i : i + chunk_size])
                if i + chunk_size < len(words):
                    piece += " "
                yield _ndjson("token", {"text": piece})

            suggestions = [] if is_spec_complete else _extract_suggestions(reply)
            if suggestions:
                yield _ndjson("suggestions", {"items": suggestions})

            pillars_progress = _infer_pillars_progress(
                prior=conv.get("pillars_progress", []),
                user_message=message,
                reply_text=reply,
                is_complete=is_spec_complete,
            )
            yield _ndjson("pillars", {"progress": pillars_progress})

            conv_repo.append_message(
                conversation_id,
                user_id,
                role="assistant",
                content=reply,
                suggestions=suggestions,
            )

            updates: dict[str, Any] = {
                "phase": "ready" if is_spec_complete else "asking",
                "pillars_progress": pillars_progress,
                "pillars_completed": sum(1 for done in pillars_progress if done),
                "is_spec_complete": is_spec_complete,
            }

            if is_spec_complete:
                google_doc_id = result.get("google_doc_id") or None
                google_doc_url = (
                    f"https://docs.google.com/document/d/{google_doc_id}/edit"
                    if google_doc_id
                    else None
                )
                updates.update(
                    {
                        "spec_id": result.get("spec_id"),
                        "spec": result.get("spec"),
                        "formatted_doc_text": final_output,
                        "spec_status": result.get("status"),
                        "google_doc_id": google_doc_id,
                        "google_doc_url": google_doc_url,
                        "erpnext_project_name": result.get("erpnext_project_name") or None,
                    }
                )
                yield _ndjson(
                    "spec_ready",
                    {
                        "spec_id": result.get("spec_id"),
                        "status": result.get("status"),
                        "spec": result.get("spec"),
                        "formatted_doc_text": final_output,
                        "google_doc_id": google_doc_id,
                        "google_doc_url": google_doc_url,
                        "erpnext_project_name": result.get("erpnext_project_name") or None,
                    },
                )

            conv_repo.update_conversation(conversation_id, user_id, updates)
            yield _ndjson("status", {"phase": "ready" if is_spec_complete else "asking", "label": "Ready"})

        except Exception as exc:
            yield _ndjson("error", {"code": "CHAT_STREAM_ERROR", "message": str(exc)})

        yield _ndjson("done", {})

    def _invoke_agent2(self, graph, state, operation):
        started = monotonic()
        with get_usage_metadata_callback() as usage:
            try:
                result = graph.invoke(state)
                return {key: result[key] for key in ("build_id", "version", "files", "review_report")}
            except Exception:
                logger.exception("Agent 2 %s failed for conversation %s", operation, state["conversation_id"])
                raise
            finally:
                logger.info("operation=%s conversation=%s latency_ms=%d tokens=%s", operation,
                            state["conversation_id"], (monotonic() - started) * 1000, usage.usage_metadata)

    def run_build(self, conversation_id: str, user_id: str):
        conversation = builds.owned_conversation(conversation_id, user_id)
        record = builds.current_spec(conversation, user_id)
        spec = approved_spec(record)
        attempt_id = builds.reserve_attempt(user_id, conversation_id)
        try:
            return self._invoke_agent2(self._build_graph, {
                "conversation_id": conversation_id, "user_id": user_id, "spec_id": record["spec_id"],
                "spec": spec.model_dump(mode="json"), "revision": conversation.get("revision", 0),
                "expected_head": conversation.get("build_id"), "parent_version": None, "version": 1,
            }, "build")
        except Exception:
            builds.release_attempt(attempt_id)
            raise

    def run_edit(self, conversation_id: str, user_id: str, edit_instruction: str):
        conversation = builds.owned_conversation(conversation_id, user_id)
        parent = builds.get_build(conversation_id, user_id, conversation.get("build_id"))
        return self._invoke_agent2(self._edit_graph, {
            "conversation_id": conversation_id, "user_id": user_id, "spec_id": parent["spec_id"],
            "spec": parent["spec"], "files": parent["files"], "expected_head": parent["build_id"],
            "parent_version": parent["build_id"], "revision": conversation.get("revision", 0),
            "version": parent["version"] + 1, "edit_instruction": edit_instruction,
        }, "edit")

    def revert_last_edit(self, conversation_id: str, user_id: str):
        conversation = builds.owned_conversation(conversation_id, user_id)
        latest = builds.get_build(conversation_id, user_id, conversation.get("build_id"))
        if not latest["parent_version"]:
            raise builds.BuildError(409, "The current build has no edit to revert.")
        parent = builds.get_build(conversation_id, user_id, latest["parent_version"])
        builds.move_head(conversation_id, user_id, latest["build_id"], conversation.get("revision", 0), parent["build_id"])
        return {key: parent[key] for key in ("build_id", "version", "files", "review_report")}

    def build_zip_archive(self, conversation_id: str, user_id: str):
        conversation = builds.owned_conversation(conversation_id, user_id)
        latest = builds.get_build(conversation_id, user_id, conversation.get("build_id"))
        return build_archive(DesignSpec.model_validate(latest["spec"]), latest["files"])
