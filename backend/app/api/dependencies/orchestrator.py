from functools import lru_cache
from app.services.orchestrator import YouIOrchestrator


@lru_cache(maxsize=1)
def get_orchestrator() -> YouIOrchestrator:
    return YouIOrchestrator()
