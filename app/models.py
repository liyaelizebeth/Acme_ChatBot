from datetime import datetime
from sqlalchemy import DateTime, Boolean, Numeric, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base

class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    industry: Mapped[str] = mapped_column(String(100))
    tier: Mapped[str] = mapped_column(String(30))
    account_owner: Mapped[str] = mapped_column(String(120))

    issues: Mapped[list["Issue"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
    )


class Issue(Base):
    __tablename__ = "issues"

    id: Mapped[int] = mapped_column(primary_key=True)

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id", ondelete="CASCADE")
    )
    title: Mapped[str] = mapped_column(String(250))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30))
    priority: Mapped[str] = mapped_column(String(30))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    customer: Mapped[Customer] = relationship(
        back_populates="issues"
    )

    updates: Mapped[list["IssueUpdate"]] = relationship(
        back_populates="issue",
        cascade="all, delete-orphan",
    )


class IssueUpdate(Base):
    __tablename__ = "issue_updates"

    id: Mapped[int] = mapped_column(primary_key=True)

    issue_id: Mapped[int] = mapped_column(
        ForeignKey("issues.id", ondelete="CASCADE")
    )

    updated_by: Mapped[str] = mapped_column(String(120))
    comment: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    issue: Mapped[Issue] = relationship(
        back_populates="updates"
    )

class NextAction(Base):
    __tablename__ = "next_actions"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    issue_id: Mapped[int] = mapped_column(
        ForeignKey(
            "issues.id",
            ondelete="CASCADE",
        )
    )

    action: Mapped[str] = mapped_column(
        Text
    )

    owner: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
    )

    created_by: Mapped[str] = mapped_column(
        String(120)
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(
        primary_key=True
    )

    request_id: Mapped[str | None] = mapped_column(
        String(64),
        nullable=True,
    )

    username: Mapped[str] = mapped_column(
        String(120)
    )

    roles: Mapped[list[str]] = mapped_column(
        ARRAY(String),
        default=list,
    )

    action: Mapped[str] = mapped_column(
        String(120)
    )

    resource_type: Mapped[str] = mapped_column(
        String(80)
    )

    resource_identifier: Mapped[str | None] = mapped_column(
        String(250),
        nullable=True,
    )

    conversation_id: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    tool_name: Mapped[str | None] = mapped_column(
        String(120),
        nullable=True,
    )

    success: Mapped[bool] = mapped_column(
        Boolean
    )

    duration_ms: Mapped[float | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )