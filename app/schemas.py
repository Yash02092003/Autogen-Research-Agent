from typing import Literal
from pydantic import BaseModel , Field, field_validator

class ResearchPlan(BaseModel):
    topic : str
    questions: list[str] = Field(min_length=3, max_length=6)

    @field_validator("questions", mode="before")
    @classmethod
    def tidy(cls, value):
        if isinstance(value, list):
            return list(dict.fromkeys(str(q).strip() for q in value if str(q).strip()))[:6]
        return value


class Evidence(BaseModel):
    source_id: str
    file_name: str
    excerpt: str

class Claim(BaseModel):
    text: str
    source_ids: list[str]

class Findings(BaseModel):
    claims: list[Claim]
    gaps: list[str]

class SupportCheck(BaseModel):
    reason: str
    supported: bool

class ReviewVerdict(BaseModel):
    verdict: Literal['APPROVED' , "NEEDS_MORE_EVIDENCE"]
    unsupported_claims: list[str] = []
    follow_up_questions: list[str] = []
    rationale: str