from mcp.server.fastmcp import FastMCP

from mcp_server.tools import (
    get_customer_profile,
    get_open_issues,
    list_customers,
)
from app.skills.customer_escalation import (
    run_customer_escalation,
)


mcp = FastMCP(
    name="ACME Operations MCP Server",
    host="0.0.0.0",
    port=9000,
    stateless_http=True,
)


@mcp.tool()
def list_all_customers() -> dict:
    """Return all customers available in the ACME system."""
    return list_customers()

@mcp.tool()
def customer_escalation(
    customer_name: str,
) -> dict:
    """
    Run the reusable customer-escalation workflow.

    Use this when the user asks whether a customer
    should be escalated, requests an escalation
    summary, or asks for urgent customer issues.
    """
    return run_customer_escalation(
        customer_name
    )


@mcp.tool()
def customer_profile(
    customer_name: str,
) -> dict:
    """Return the profile of a customer using its name."""
    return get_customer_profile(
        customer_name
    )


@mcp.tool()
def customer_open_issues(
    customer_name: str,
) -> dict:
    """Return all currently open issues for a customer."""
    return get_open_issues(
        customer_name
    )


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http"
    )