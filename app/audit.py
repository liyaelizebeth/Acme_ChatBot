from app.database import SessionLocal
from app.models import AuditEvent


def record_audit_event(
    *,
    username: str,
    roles: set[str],
    action: str,
    resource_type: str,
    success: bool,
    request_id: str | None = None,
    resource_identifier: str | None = None,
    conversation_id: str | None = None,
    tool_name: str | None = None,
    duration_ms: float | None = None,
    error_message: str | None = None,
) -> None:
    with SessionLocal() as database:
        event = AuditEvent(
            request_id=request_id,
            username=username,
            roles=sorted(roles),
            action=action,
            resource_type=resource_type,
            resource_identifier=resource_identifier,
            conversation_id=conversation_id,
            tool_name=tool_name,
            success=success,
            duration_ms=duration_ms,
            error_message=error_message,
        )

        database.add(event)
        database.commit()