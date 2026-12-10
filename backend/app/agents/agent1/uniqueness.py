import json
import logging
import traceback
from typing import Any
from app.agents.agent1.prompts.uniqueness import SIMILARITY_JUDGE_PROMPT_TEMPLATE
from app.agents.agent1.state import YouIState
from app.config.settings import get_settings
from app.llm.client import get_structured_model
from app.repositories.specs import get_vector_store
from app.schemas.uniqueness import SimilarityJudgment

SIMILARITY_THRESHOLD = 0.80
logger = logging.getLogger("youi.uniqueness")


def search_and_filter_node(state: YouIState) -> dict[str, Any]:
    fingerprint_text = state.get("fingerprint_text", "")
    if not fingerprint_text:
        logger.debug("[Uniqueness] No fingerprint text — skipping similarity search.")
        return {"candidates": [], "candidate_count": 0}

    logger.debug("[Uniqueness] Searching for similar specs (threshold=%s)...", SIMILARITY_THRESHOLD)

    try:
        vector_store = get_vector_store()
        results = vector_store.similarity_search_with_score(query=fingerprint_text, k=3)
        for doc, score in results:
            logger.debug(
                "  Score: %.4f | Project: %s | Spec: %s",
                score,
                doc.metadata.get("project_name"),
                doc.metadata.get("spec_id"),
            )

        candidates = [
            {
                "score": round(float(score), 3),
                "project_name": doc.metadata.get("project_name", "Unknown"),
                "fingerprint": doc.page_content or "",
            }
            for doc, score in results
            if float(score) >= SIMILARITY_THRESHOLD
        ]

        logger.debug("[Uniqueness] Candidates above threshold: %d", len(candidates))
        return {
            "candidates": candidates,
            "candidate_count": len(candidates),
        }

    except Exception as exc:
        logger.warning("[Uniqueness] Vector similarity search failed: %s", exc)
        logger.debug(traceback.format_exc())
        return {"candidates": [], "candidate_count": 0}


def route_after_filter(state: YouIState) -> str:
    count = state.get("candidate_count", 0)
    logger.debug("[Uniqueness] route_after_filter: candidate_count=%d", count)
    if count > 0:
        return "similarity_judge"
    return "prepare_final_output"


def similarity_judge_node(state: YouIState) -> dict[str, Any]:
    settings = get_settings()
    candidates = state.get("candidates", [])
    logger.debug("[Judge] Running similarity judge on %d candidates...", len(candidates))

    if not settings.google_api_key:
        return {
            "judgment": {
                "is_duplicate": False,
                "colliding_pillars": [],
                "overlap_reason": "",
                "differentiation_hint": "",
            }
        }

    try:
        llm = get_structured_model(SimilarityJudgment, model_name=settings.gemini_judge_model)
        prompt = SIMILARITY_JUDGE_PROMPT_TEMPLATE.format(
            new_spec_json=json.dumps(state.get("spec", {}), indent=2),
            historical_specs_json=json.dumps(candidates, indent=2),
        )

        result = llm.invoke(prompt)
        judgment_dict = result.model_dump() if isinstance(result, SimilarityJudgment) else dict(result)
        logger.debug(
            "[Judge] is_duplicate=%s | hint=%s",
            judgment_dict.get("is_duplicate"),
            judgment_dict.get("differentiation_hint", "")[:80],
        )
        return {"judgment": judgment_dict}

    except Exception as exc:
        logger.warning("[Judge] Similarity judge failed: %s", exc)
        logger.debug(traceback.format_exc())
        return {
            "judgment": {
                "is_duplicate": False,
                "colliding_pillars": [],
                "overlap_reason": "",
                "differentiation_hint": "",
            }
        }


def route_after_judge(state: YouIState) -> str:
    judgment = state.get("judgment", {})
    is_duplicate = bool(judgment.get("is_duplicate", False))
    attempt = state.get("attempt", 0)
    max_attempts = state.get("max_attempts", 3)

    logger.debug("[Judge] route_after_judge: is_duplicate=%s, attempt=%d/%d", is_duplicate, attempt, max_attempts)

    if is_duplicate and attempt < max_attempts:
        return "increment_retry"
    return "prepare_final_output"


def increment_retry_node(state: YouIState) -> dict[str, Any]:
    judgment = state.get("judgment", {})
    new_attempt = state.get("attempt", 0) + 1
    hint = judgment.get("differentiation_hint", "")
    logger.debug("[Retry] Incrementing attempt to %d. Hint: %s", new_attempt, hint[:100])
    return {
        "attempt": new_attempt,
        "differentiation_hint": hint,
    }
