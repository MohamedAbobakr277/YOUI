from typing import Any
from state import YouIState


def search_and_filter_node(state: YouIState) -> dict[str, Any]:
    return {
        "candidates": [],
        "candidate_count": 0,
    }


def route_after_filter(state: YouIState) -> str:
    if state.get("candidate_count", 0) > 0:
        return "similarity_judge"
    return "prepare_final_output"


def similarity_judge_node(state: YouIState) -> dict[str, Any]:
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

    if is_duplicate and attempt < max_attempts:
        return "increment_retry"
    return "prepare_final_output"


def increment_retry_node(state: YouIState) -> dict[str, Any]:
    judgment = state.get("judgment", {})
    return {
        "attempt": state.get("attempt", 0) + 1,
        "differentiation_hint": judgment.get("differentiation_hint", ""),
    }
