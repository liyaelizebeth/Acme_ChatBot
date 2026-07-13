from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str


class CustomerRequest(BaseModel):
    customer_name: str = Field(min_length=1, max_length=150)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    answer: str
    conversation_id: str