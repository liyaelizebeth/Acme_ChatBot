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
    tools_used: list[str] = Field(
        default_factory=list
    )

class ClearConversationResponse(BaseModel):
    conversation_id: str
    cleared: bool

class IssueUpdateRequest(BaseModel):
    status: str | None = Field(
        default=None,
        max_length=30,
    )

    priority: str | None = Field(
        default=None,
        max_length=30,
    )

    comment: str | None = Field(
        default=None,
        max_length=5000,
    )

class NextActionCreateRequest(BaseModel):
    issue_id: int = Field(gt=0)
    action: str = Field(
        min_length=1,
        max_length=5000,
    )
    owner: str | None = Field(
        default=None,
        max_length=120,
    )


class NextActionUpdateRequest(BaseModel):
    action: str | None = Field(
        default=None,
        min_length=1,
        max_length=5000,
    )
    owner: str | None = Field(
        default=None,
        max_length=120,
    )
    status: str | None = Field(
        default=None,
        max_length=30,
    )