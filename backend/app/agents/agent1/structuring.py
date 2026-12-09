from typing import Any
from app.agents.agent1.prompts.discovery import SPEC_STRUCTURER_PROMPT_TEMPLATE
from app.agents.agent1.state import YouIState
from app.config.settings import get_settings
from app.domain.fingerprint import build_fingerprint_text, generate_spec_id
from app.domain.validation import ALLOWED_WEB_FONTS, validate_spec
from app.llm.client import get_structured_model
from app.schemas.spec import DesignSpec

DEFAULT_MAX_ATTEMPTS = 3


def init_loop_state_node(state: YouIState) -> dict[str, Any]:
    return {
        "draft_spec_text": state.get("agent_output", ""),
        "attempt": 0,
        "max_attempts": DEFAULT_MAX_ATTEMPTS,
        "differentiation_hint": "",
    }


def spec_structurer_node(state: YouIState) -> dict[str, Any]:
    settings = get_settings()
    llm = get_structured_model(DesignSpec, model_name=settings.gemini_structurer_model)

    prompt = SPEC_STRUCTURER_PROMPT_TEMPLATE.format(
        draft_spec_text=state.get("draft_spec_text", ""),
        attempt=state.get("attempt", 0),
        differentiation_hint=state.get("differentiation_hint", ""),
    )

    prompt += "\nAllowed heading and body fonts: " + ", ".join(ALLOWED_WEB_FONTS)
    result = llm.invoke(prompt)
    spec_dict = result.model_dump() if isinstance(result, DesignSpec) else dict(result)
    spec_dict.update(approval_status="pending", approved_at=None)
    validation = validate_spec(spec_dict, user_override=bool(state.get("user_override", False)))
    return {
        "spec": spec_dict,
        "validation_reasons": validation.reasons,
    }


def build_fingerprint_node(state: YouIState) -> dict[str, Any]:
    spec = state["spec"]
    return {
        "spec_id": generate_spec_id(),
        "fingerprint_text": build_fingerprint_text(spec),
    }
