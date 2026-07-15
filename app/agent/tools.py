from langchain_core.tools import BaseTool


APPLICATION_ROLES = {
    "sales_user",
    "support_user",
    "admin",
}


READ_TOOL_NAMES = {
    "list_all_customers",
    "customer_profile",
    "customer_open_issues",
    "customer_escalation",
}


def tools_for_roles(
    available_tools: list[BaseTool],
    roles: set[str],
) -> list[BaseTool]:
    """
    Filter MCP tools according to the authenticated user's roles.

    All currently exposed MCP tools are read-only customer and issue tools.

    Write operations such as updating issues and creating or updating
    next actions are handled through RBAC-protected FastAPI endpoints,
    not through the LLM.
    """

    application_roles = roles.intersection(
        APPLICATION_ROLES
    )

    if not application_roles:
        return []

    return [
        available_tool
        for available_tool in available_tools
        if available_tool.name in READ_TOOL_NAMES
    ]