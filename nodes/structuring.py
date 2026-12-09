import secrets
import time
from typing import Any
from langchain_google_genai import ChatGoogleGenerativeAI
from config import get_settings
from prompts import SPEC_STRUCTURER_PROMPT_TEMPLATE
from schemas import DesignSpec
from state import YouIState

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
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing in environment variables.")

    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_structurer_model,
        google_api_key=settings.google_api_key,
        timeout=settings.gemini_timeout_seconds,
        max_retries=settings.gemini_max_retries,
    ).with_structured_output(DesignSpec)

    prompt = SPEC_STRUCTURER_PROMPT_TEMPLATE.format(
        draft_spec_text=state.get("draft_spec_text", ""),
        attempt=state.get("attempt", 0),
        differentiation_hint=state.get("differentiation_hint", ""),
    )

    result = llm.invoke(prompt)
    spec_dict = result.model_dump() if isinstance(result, DesignSpec) else dict(result)
    return {"spec": spec_dict}


def build_fingerprint_node(state: YouIState) -> dict[str, Any]:
    spec = state["spec"]
    pillars = spec["pillars"]

    pages_summary = "; ".join(
        f"{page['name']} ({', '.join(page.get('sections', []))})"
        for page in pillars.get("desired_pages", [])
    )

    brand_identity = pillars["brand_identity"]
    target_audience = pillars["target_audience"]
    color_palette = pillars["color_palette"]
    typography = pillars["typography"]
    call_to_action = pillars["call_to_action"]

    fingerprint_text = ". ".join(
        [
            f"Industry: {spec['industry']}",
            f"Vibe: {', '.join(brand_identity.get('vibe_keywords', []))}, {brand_identity['visual_archetype']}",
            f"Audience: {target_audience['primary_persona']} ({target_audience['device_priority']})",
            f"Palette: {color_palette['theme_mode']} theme, {color_palette['mood']}",
            f"Typography: {typography['pairing_style']} ({typography['heading_font']} / {typography['body_font']})",
            f"CTA: {call_to_action['cta_style']}, {call_to_action['placement_strategy']}",
            f"Pages: {pages_summary}",
        ]
    )

    spec_id = f"youi_{int(time.time() * 1000)}_{secrets.token_hex(2)}"

    return {
        "spec_id": spec_id,
        "fingerprint_text": fingerprint_text,
    }
