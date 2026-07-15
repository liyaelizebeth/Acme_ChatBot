from typing import Any

from mcp_server.tools import (
    get_customer_profile,
    get_open_issues,
)


URGENT_PRIORITIES = {
    "high",
    "critical",
}


def run_customer_escalation(
    customer_name: str,
) -> dict[str, Any]:
    """
    Run the reusable customer-escalation workflow.

    The skill:
    1. Retrieves the customer profile.
    2. Retrieves the customer's open issues.
    3. Identifies high- and critical-priority issues.
    4. Produces a structured escalation result.
    """

    profile_result = get_customer_profile(
        customer_name
    )

    if not profile_result.get("found"):
        return {
            "skill": "customer_escalation",
            "success": False,
            "customer_name": customer_name,
            "requires_escalation": False,
            "message": (
                f"Customer '{customer_name}' "
                "was not found."
            ),
            "customer": None,
            "open_issue_count": 0,
            "urgent_issues": [],
        }

    issues_result = get_open_issues(
        customer_name
    )

    open_issues = issues_result.get(
        "issues",
        [],
    )

    urgent_issues = [
        issue
        for issue in open_issues
        if str(
            issue.get(
                "priority",
                "",
            )
        ).lower()
        in URGENT_PRIORITIES
    ]

    customer = profile_result.get(
        "customer",
        {},
    )

    requires_escalation = bool(
        urgent_issues
    )

    if requires_escalation:
        recommendation = (
            "Escalate the urgent issues to the "
            "account owner and support leadership."
        )
    elif open_issues:
        recommendation = (
            "Continue normal support monitoring."
        )
    else:
        recommendation = (
            "No open issues require action."
        )

    return {
        "skill": "customer_escalation",
        "success": True,
        "customer_name": customer.get(
            "name",
            customer_name,
        ),
        "customer": customer,
        "open_issue_count": len(
            open_issues
        ),
        "urgent_issue_count": len(
            urgent_issues
        ),
        "urgent_issues": urgent_issues,
        "requires_escalation": (
            requires_escalation
        ),
        "recommendation": recommendation,
    }