"""AI output schemas. AIInsightOutput is shared with the API layer."""

from pydantic import BaseModel, Field

from app.schemas.schemas import AIInsightOutput

__all__ = ["AIInsightOutput", "BriefingOutput", "OllamaResponse"]


class OllamaResponse(BaseModel):
    """The `response` field of Ollama's /api/generate reply."""

    response: str = ""


class BriefingOutput(BaseModel):
    summary: str = ""
    key_developments: list[str] = Field(default_factory=list)
