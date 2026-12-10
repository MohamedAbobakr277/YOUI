from pydantic import BaseModel, Field


class SimilarSpecCandidate(BaseModel):
    score: float
    project_name: str
    fingerprint: str


class SimilarityJudgment(BaseModel):
    is_duplicate: bool
    colliding_pillars: list[str] = Field(default_factory=list)
    overlap_reason: str
    differentiation_hint: str = ""
