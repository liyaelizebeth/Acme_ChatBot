from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
)
from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import (
    MultiServerMCPClient,
)
from langchain_openai import ChatOpenAI
from langgraph.graph import (
    END,
    START,
    StateGraph,
)
from langgraph.prebuilt import (
    ToolNode,
    tools_condition,
)

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.state import AgentState
from app.agent.tools import tools_for_roles
from app.config import get_settings


settings = get_settings()


model = ChatOpenAI(
    model=settings.openai_model,
    api_key=settings.openai_api_key,
    temperature=0,
)


def create_mcp_client() -> MultiServerMCPClient:
    """
    Create a client configured to connect to the
    ACME MCP server over Streamable HTTP.
    """

    return MultiServerMCPClient(
        {
            "acme_operations": {
                "transport": "http",
                "url": settings.mcp_url,
            }
        }
    )


def build_agent_graph(
    selected_tools: list[BaseTool],
):
    """
    Build a LangGraph workflow using tools loaded
    from the MCP server.
    """

    model_with_tools = model.bind_tools(
        selected_tools
    )

    async def call_model(
        state: AgentState,
    ) -> dict:
        messages = [
            SystemMessage(
                content=SYSTEM_PROMPT
            ),
            *state["messages"],
        ]

        response = await (
            model_with_tools.ainvoke(
                messages
            )
        )

        return {
            "messages": [response],
        }

    workflow = StateGraph(
        AgentState
    )

    workflow.add_node(
        "assistant",
        call_model,
    )

    workflow.add_node(
        "tools",
        ToolNode(selected_tools),
    )

    workflow.add_edge(
        START,
        "assistant",
    )

    workflow.add_conditional_edges(
        "assistant",
        tools_condition,
        {
            "tools": "tools",
            END: END,
        },
    )

    workflow.add_edge(
        "tools",
        "assistant",
    )

    return workflow.compile()


async def ask_agent(
    message: str,
    history: list[dict[str, str]] | None = None,
    roles: set[str] | None = None,
) -> dict:
    """
    Load tools from the MCP server, filter them
    according to the authenticated user's roles,
    execute the graph and return the final answer
    and the names of tools used.
    """

    user_roles = roles or set()

    mcp_client = create_mcp_client()

    available_tools = (
        await mcp_client.get_tools()
    )

    selected_tools = tools_for_roles(
        available_tools=available_tools,
        roles=user_roles,
    )

    if not selected_tools:
        return {
            "answer": (
                "You do not have an application "
                "role that permits access to "
                "customer information."
            ),
            "tools_used": [],
        }

    agent_graph = build_agent_graph(
        selected_tools
    )

    graph_messages: list[BaseMessage] = []

    for item in history or []:
        role = item.get("role")
        content = item.get(
            "content",
            "",
        )

        if role == "user":
            graph_messages.append(
                HumanMessage(
                    content=content
                )
            )

        elif role == "assistant":
            graph_messages.append(
                AIMessage(
                    content=content
                )
            )

    graph_messages.append(
        HumanMessage(
            content=message
        )
    )

    result = await agent_graph.ainvoke(
        {
            "messages": graph_messages,
        }
    )

    final_message = result[
        "messages"
    ][-1]

    tools_used: list[str] = []

    for returned_message in result["messages"]:
        if not isinstance(
            returned_message,
            AIMessage,
        ):
            continue

        for tool_call in (
            returned_message.tool_calls
        ):
            tool_name = tool_call.get(
                "name"
            )

            if (
                tool_name
                and tool_name
                not in tools_used
            ):
                tools_used.append(
                    tool_name
                )

    return {
        "answer": str(
            final_message.content
        ),
        "tools_used": tools_used,
    }