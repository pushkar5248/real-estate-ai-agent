from pydantic import BaseModel, Field

class ChatRequest(BaseModel):
    api_key: str = Field(..., description="Client public API key embedded in the widget")
    message: str = Field(..., min_length=1, max_length=2000)
    history: list[dict[str, str]] = Field(
        default_factory=list,
        description="Previous turns [{'role': 'user'|'assistant', 'content': '...'}]",
    )
    session_id: str | None = Field(
        default=None,
        description="Unique browser tab session ID for conversation isolation",
    )

class ChatResponse(BaseModel):
    reply: str
    sources: list[str]