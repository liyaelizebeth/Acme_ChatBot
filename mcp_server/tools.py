from sqlalchemy import select
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone


from app.models import Customer, Issue, IssueUpdate
from app.models import Issue, NextAction
from mcp_server.database import create_session
from app.models import Issue, NextAction

def list_customers() -> dict:
    with create_session() as database:
        customers = database.scalars(
            select(Customer).order_by(Customer.name)
        ).all()

        return {
            "customers": [
                {
                    "id": customer.id,
                    "name": customer.name,
                    "industry": customer.industry,
                    "tier": customer.tier,
                    "account_owner": customer.account_owner,
                }
                for customer in customers
            ]
        }


def get_customer_profile(customer_name: str) -> dict:
    with create_session() as database:
        customer = database.scalar(
            select(Customer).where(
                Customer.name.ilike(customer_name)
            )
        )

        if customer is None:
            return {
                "found": False,
                "message": f"Customer '{customer_name}' was not found.",
            }

        return {
            "found": True,
            "customer": {
                "id": customer.id,
                "name": customer.name,
                "industry": customer.industry,
                "tier": customer.tier,
                "account_owner": customer.account_owner,
            },
        }


def get_open_issues(customer_name: str) -> dict:
    with create_session() as database:
        customer = database.scalar(
            select(Customer).where(
                Customer.name.ilike(customer_name)
            )
        )

        if customer is None:
            return {
                "found": False,
                "issues": [],
            }

        issues = database.scalars(
            select(Issue)
            .where(
                Issue.customer_id == customer.id,
                Issue.status == "open",
            )
            .order_by(Issue.created_at.desc())
        ).all()

        return {
            "found": True,
            "customer": customer.name,
            "issues": [
                {
                    "id": issue.id,
                    "title": issue.title,
                    "description": issue.description,
                    "status": issue.status,
                    "priority": issue.priority,
                    "created_at": issue.created_at.isoformat(),
                }
                for issue in issues
            ],
        }


def get_issue_history(issue_title: str) -> dict:
    with create_session() as database:
        issue = database.scalar(
            select(Issue)
            .options(selectinload(Issue.updates))
            .where(Issue.title.ilike(issue_title))
        )

        if issue is None:
            return {
                "found": False,
                "updates": [],
            }

        return {
            "found": True,
            "issue": issue.title,
            "updates": [
                {
                    "updated_by": update.updated_by,
                    "comment": update.comment,
                    "created_at": update.created_at.isoformat(),
                }
                for update in issue.updates
            ],
        }
    
def update_issue(
    issue_id: int,
    updated_by: str,
    status: str | None = None,
    priority: str | None = None,
    comment: str | None = None,
) -> dict:
    with create_session() as database:
        issue = database.scalar(
            select(Issue).where(
                Issue.id == issue_id
            )
        )

        if issue is None:
            return {
                "updated": False,
                "message": (
                    f"Issue {issue_id} was not found."
                ),
            }

        changed_fields: list[str] = []

        if status is not None:
            issue.status = status
            changed_fields.append("status")

        if priority is not None:
            issue.priority = priority
            changed_fields.append("priority")

        if comment:
            database.add(
                IssueUpdate(
                    issue_id=issue.id,
                    updated_by=updated_by,
                    comment=comment,
                )
            )
            changed_fields.append("comment")

        if not changed_fields:
            return {
                "updated": False,
                "message": "No update values were supplied.",
            }

        issue.updated_at = datetime.now(
            timezone.utc
        )

        database.commit()
        database.refresh(issue)

        return {
            "updated": True,
            "changed_fields": changed_fields,
            "updated_by": updated_by,
            "issue": {
                "id": issue.id,
                "title": issue.title,
                "status": issue.status,
                "priority": issue.priority,
                "updated_at": (
                    issue.updated_at.isoformat()
                ),
            },
        }
    
def create_next_action(
    issue_id: int,
    action: str,
    owner: str | None,
    created_by: str,
) -> dict:
    with create_session() as database:
        issue = database.get(
            Issue,
            issue_id,
        )

        if issue is None:
            return {
                "created": False,
                "message": (
                    f"Issue {issue_id} was not found."
                ),
            }

        next_action = NextAction(
            issue_id=issue_id,
            action=action,
            owner=owner,
            status="pending",
            created_by=created_by,
        )

        database.add(next_action)
        database.commit()
        database.refresh(next_action)

        return {
            "created": True,
            "next_action": {
                "id": next_action.id,
                "issue_id": next_action.issue_id,
                "action": next_action.action,
                "owner": next_action.owner,
                "status": next_action.status,
                "created_by": next_action.created_by,
            },
        }

def update_next_action(
    next_action_id: int,
    action: str | None = None,
    owner: str | None = None,
    status: str | None = None,
) -> dict:
    with create_session() as database:
        next_action = database.get(
            NextAction,
            next_action_id,
        )

        if next_action is None:
            return {
                "updated": False,
                "message": (
                    f"Next action {next_action_id} "
                    "was not found."
                ),
            }

        changed_fields: list[str] = []

        if action is not None:
            next_action.action = action
            changed_fields.append("action")

        if owner is not None:
            next_action.owner = owner
            changed_fields.append("owner")

        if status is not None:
            next_action.status = status
            changed_fields.append("status")

        if not changed_fields:
            return {
                "updated": False,
                "message": "No update values were supplied.",
            }

        next_action.updated_at = datetime.now(
            timezone.utc
        )

        database.commit()
        database.refresh(next_action)

        return {
            "updated": True,
            "changed_fields": changed_fields,
            "next_action": {
                "id": next_action.id,
                "issue_id": next_action.issue_id,
                "action": next_action.action,
                "owner": next_action.owner,
                "status": next_action.status,
            },
        }