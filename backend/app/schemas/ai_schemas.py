
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User prompt for the AI model",
    )


class ChatResponse(BaseModel):
    response: str = Field(
        ...,
        description="Generated response from the AI model",
    )
