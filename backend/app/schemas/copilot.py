from pydantic import BaseModel, Field

from app.schemas.review import ReviewOut


class CopilotChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    product: str | None = Field(default=None, max_length=100)


class CopilotChatResponse(BaseModel):
    answer: str
    key_findings: list[str]
    evidence: list[ReviewOut]
    sources: list[str]
    limitations: list[str]
    tools_used: list[str] = []
    ai_used: bool = False
    insufficient_evidence: bool = False
    request_id: str | None = None