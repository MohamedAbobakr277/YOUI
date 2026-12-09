from typing import Any
from langchain_core.messages import AIMessage, SystemMessage, trim_messages
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END
from config import get_settings
from prompts import YOUI_DISCOVERY_SYSTEM_PROMPT
from state import YouIState

DISCOVERY_COMPLETION_MARKER = "YouI Complete Design Specification"
MEMORY_WINDOW_SIZE = 15


def _extract_text_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and "text" in item:
                parts.append(str(item["text"]))
        return "\n".join(parts)
    return str(content)


def discovery_agent_node(state: YouIState) -> dict[str, Any]:
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_chat_model,
        google_api_key=settings.google_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    )

    windowed_messages = trim_messages(
        state["messages"],
        max_tokens=MEMORY_WINDOW_SIZE,
        token_counter=len,
        strategy="last",
        start_on="human",
        include_system=False,
        allow_partial=False,
    )

    prompt_messages = [SystemMessage(content=YOUI_DISCOVERY_SYSTEM_PROMPT), *windowed_messages]
    response = llm.invoke(prompt_messages)
    agent_output = _extract_text_content(response.content).strip()
    is_complete = DISCOVERY_COMPLETION_MARKER in agent_output

    return {
        "messages": [AIMessage(content=agent_output)],
        "agent_output": agent_output,
        "is_spec_complete": is_complete,
    }


def route_after_discovery(state: YouIState) -> str:
    if state.get("is_spec_complete"):
        return "init_loop_state"
    return END
