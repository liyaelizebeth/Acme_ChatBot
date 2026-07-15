import uuid
import time
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
)

from app.agent.graph import ask_agent
from app.auth import require_roles

from app.audit import record_audit_event
from sqlalchemy import select
from app.database import SessionLocal

from app.models import AuditEvent

from app.redis_client import (
    check_redis_connection,
    clear_conversation,
    get_messages,
    save_message,
)
from app.schemas import (
    ChatRequest,
    ChatResponse,
    ClearConversationResponse,
    CustomerRequest,
    IssueUpdateRequest,
    NextActionCreateRequest,
    NextActionUpdateRequest,
)
from mcp_server.tools import (
    create_next_action,
    get_customer_profile,
    get_open_issues,
    update_issue,
    update_next_action,
)


router = APIRouter()


read_access = require_roles(
    "sales_user",
    "support_user",
    "admin",
)


@router.get("/health")
def health() -> dict[str, str]:
    redis_status = (
        "connected"
        if check_redis_connection()
        else "unavailable"
    )

    return {
        "status": "ok",
        "redis": redis_status,
    }




@router.get("/me")
def me(
    current_user: dict[str, Any] = Depends(
        read_access
    ),
) -> dict:
    return {
        "username": current_user[
            "preferred_username"
        ],
        "roles": current_user[
            "app_roles"
        ],
    }

@router.post("/customers/profile")
def customer_profile(
    request: CustomerRequest,
    current_user: dict[str, Any] = Depends(
        read_access
    ),
) -> dict:
    result = get_customer_profile(
        request.customer_name
    )

    record_audit_event(
        username=current_user[
            "preferred_username"
        ],
        roles=set(
            current_user["app_roles"]
        ),
        action="customer.profile_read",
        resource_type="customer",
        resource_identifier=request.customer_name,
        success=True,
    )

    return result


@router.post("/customers/issues")
def customer_issues(
    request: CustomerRequest,
    current_user: dict[str, Any] = Depends(
        read_access
    ),
) -> dict:
    result = get_open_issues(
        request.customer_name
    )

    record_audit_event(
        username=current_user[
            "preferred_username"
        ],
        roles=set(
            current_user["app_roles"]
        ),
        action="customer.issues_read",
        resource_type="customer",
        resource_identifier=(
            request.customer_name
        ),
        success=True,
    )

    return result


@router.post(
    "/chat",
    response_model=ChatResponse,
)
async def chat(
    request: ChatRequest,
    current_user: dict[str, Any] = Depends(
        read_access
    ),
) -> ChatResponse:
    request_id = str(uuid.uuid4())
    started_at = time.perf_counter()

    username = current_user[
        "preferred_username"
    ]

    user_roles = set(
        current_user["app_roles"]
    )

    conversation_id = (
        request.conversation_id
        or str(uuid.uuid4())
    )

    try:
        history = get_messages(
            username=username,
            conversation_id=conversation_id,
        )

        agent_result = await ask_agent(
            message=request.message,
            history=history,
            roles=user_roles,
        )

        answer = agent_result["answer"]
        tools_used = agent_result["tools_used"]

        save_message(
            username=username,
            conversation_id=conversation_id,
            role="user",
            content=request.message,
        )

        save_message(
            username=username,
            conversation_id=conversation_id,
            role="assistant",
            content=answer,
        )

        duration_ms = round(
            (
                time.perf_counter()
                - started_at
            )
            * 1000,
            2,
        )

        if tools_used:
            for tool_name in tools_used:
                record_audit_event(
                    request_id=request_id,
                    username=username,
                    roles=user_roles,
                    action="agent.tool_called",
                    resource_type="customer_data",
                    conversation_id=conversation_id,
                    tool_name=tool_name,
                    success=True,
                    duration_ms=duration_ms,
                )
        else:
            record_audit_event(
                request_id=request_id,
                username=username,
                roles=user_roles,
                action="agent.response",
                resource_type="conversation",
                conversation_id=conversation_id,
                success=True,
                duration_ms=duration_ms,
            )

        return ChatResponse(
            answer=answer,
            conversation_id=conversation_id,
            tools_used=tools_used,
        )

    except Exception as exc:
        duration_ms = round(
            (
                time.perf_counter()
                - started_at
            )
            * 1000,
            2,
        )

        record_audit_event(
            request_id=request_id,
            username=username,
            roles=user_roles,
            action="agent.request_failed",
            resource_type="conversation",
            conversation_id=conversation_id,
            success=False,
            duration_ms=duration_ms,
            error_message=type(exc).__name__,
        )

        raise

@router.get("/audit-events")
def audit_events(
    limit: int = 100,
    current_user: dict[str, Any] = Depends(
        require_roles("admin")
    ),
) -> list[dict]:
    safe_limit = min(
        max(limit, 1),
        500,
    )

    with SessionLocal() as database:
        events = database.scalars(
            select(AuditEvent)
            .order_by(
                AuditEvent.created_at.desc()
            )
            .limit(safe_limit)
        ).all()

        return [
            {
                "id": event.id,
                "request_id": event.request_id,
                "username": event.username,
                "roles": event.roles,
                "action": event.action,
                "resource_type": event.resource_type,
                "resource_identifier": (
                    event.resource_identifier
                ),
                "conversation_id": (
                    event.conversation_id
                ),
                "tool_name": event.tool_name,
                "success": event.success,
                "duration_ms": (
                    float(event.duration_ms)
                    if event.duration_ms is not None
                    else None
                ),
                "created_at": (
                    event.created_at.isoformat()
                ),
            }
            for event in events
        ]


@router.delete(
    "/conversations/{conversation_id}",
    response_model=ClearConversationResponse,
)
def delete_conversation(
    conversation_id: str,
    current_user: dict[str, Any] = Depends(
        read_access
    ),
) -> ClearConversationResponse:
    username = current_user[
        "preferred_username"
    ]

    cleared = clear_conversation(
        username=username,
        conversation_id=conversation_id,
    )

    return ClearConversationResponse(
        conversation_id=conversation_id,
        cleared=cleared,
    )


@router.patch("/issues/{issue_id}")
def patch_issue(
    issue_id: int,
    request: IssueUpdateRequest,
    current_user: dict[str, Any] = Depends(
        require_roles(
            "support_user",
            "admin",
        )
    ),
) -> dict:
    username = current_user["preferred_username"]
    roles = set(current_user["app_roles"])

    try:
        result = update_issue(
            issue_id=issue_id,
            updated_by=username,
            status=request.status,
            priority=request.priority,
            comment=request.comment,
        )

        record_audit_event(
            username=username,
            roles=roles,
            action="issue.updated",
            resource_type="issue",
            resource_identifier=str(issue_id),
            success=bool(result.get("updated")),
        )

        return result

    except Exception as exc:
        record_audit_event(
            username=username,
            roles=roles,
            action="issue.updated",
            resource_type="issue",
            resource_identifier=str(issue_id),
            success=False,
            error_message=type(exc).__name__,
        )
        raise


@router.post("/next-actions")
def post_next_action(
    request: NextActionCreateRequest,
    current_user: dict[str, Any] = Depends(
        require_roles("admin")
    ),
) -> dict:
    username = current_user["preferred_username"]
    roles = set(current_user["app_roles"])

    try:
        result = create_next_action(
            issue_id=request.issue_id,
            action=request.action,
            owner=request.owner,
            created_by=username,
        )

        next_action = result.get(
            "next_action",
            {},
        )

        record_audit_event(
            username=username,
            roles=roles,
            action="next_action.created",
            resource_type="next_action",
            resource_identifier=(
                str(next_action.get("id"))
                if next_action.get("id") is not None
                else None
            ),
            success=bool(result.get("created")),
        )

        return result

    except Exception as exc:
        record_audit_event(
            username=username,
            roles=roles,
            action="next_action.created",
            resource_type="next_action",
            success=False,
            error_message=type(exc).__name__,
        )
        raise

@router.patch(
    "/next-actions/{next_action_id}"
)
def patch_next_action(
    next_action_id: int,
    request: NextActionUpdateRequest,
    current_user: dict[str, Any] = Depends(
        require_roles("admin")
    ),
) -> dict:
    username = current_user["preferred_username"]
    roles = set(current_user["app_roles"])

    try:
        result = update_next_action(
            next_action_id=next_action_id,
            action=request.action,
            owner=request.owner,
            status=request.status,
        )

        record_audit_event(
            username=username,
            roles=roles,
            action="next_action.updated",
            resource_type="next_action",
            resource_identifier=str(next_action_id),
            success=bool(result.get("updated")),
        )

        return result

    except Exception as exc:
        record_audit_event(
            username=username,
            roles=roles,
            action="next_action.updated",
            resource_type="next_action",
            resource_identifier=str(next_action_id),
            success=False,
            error_message=type(exc).__name__,
        )
        raise