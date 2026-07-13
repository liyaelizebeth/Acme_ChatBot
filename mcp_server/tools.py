from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models import Customer, Issue
from mcp_server.database import create_session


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