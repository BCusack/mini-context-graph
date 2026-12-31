"""MCP server for mini-context-graph."""
import sys
from typing import Any

from mini_context_graph.main import search, traverse, execute_sql


async def serve() -> None:
    """Run the mini-context-graph as an MCP server."""
    try:
        from mcp.server.stdio import stdio_server
        from mcp.server import Server
        from mcp.types import CallToolResult, ListToolsResult, TextContent, Tool
    except ImportError:
        print("Error: MCP not installed. Install with: uv sync --extra mcp", file=sys.stderr)
        sys.exit(1)

    async def list_tools(ctx: Any, params: Any) -> ListToolsResult:
        """List available tools."""
        return ListToolsResult(tools=[
            Tool(
                name="search",
                description="Search the context graph for entities by keyword. Finds graph nodes whose ID or description mentions any query word.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Space-separated search keywords (words < 3 chars ignored)"
                        }
                    },
                    "required": ["query"]
                }
            ),
            Tool(
                name="traverse",
                description="Traverse the context graph from an entity. Returns all connected edges showing relationships to other entities.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "entity_id": {
                            "type": "string",
                            "description": "Node ID to explore (e.g., 'part:widget-x', 'term:revenue', 'table:plant_a_orders')"
                        }
                    },
                    "required": ["entity_id"]
                }
            ),
            Tool(
                name="execute_sql",
                description="Execute a read-only SQL query against the database. Only SELECT queries allowed for security.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "sql": {
                            "type": "string",
                            "description": "SQL SELECT query to execute"
                        }
                    },
                    "required": ["sql"]
                }
            ),
        ])

    async def call_tool(ctx: Any, params: Any) -> CallToolResult:
        """Execute a tool call."""
        name = params.name
        arguments = params.arguments or {}
        try:
            if name == "search":
                query = arguments.get("query", "")
                results = search(query)
                text = f"Found {len(results)} results:\n" + "\n".join(
                    f"  • {r['id']} ({r['type']}): {r['text']}"
                    for r in results
                ) if results else "No results found"
                return CallToolResult(content=[TextContent(type="text", text=text)])

            elif name == "traverse":
                entity_id = arguments.get("entity_id", "")
                edges = traverse(entity_id)
                text = f"Found {len(edges)} connections for {entity_id}:\n" + "\n".join(
                    f"  • {e['from']} --[{e['rel']}]--> {e['to']}"
                    for e in edges
                ) if edges else f"No connections found for {entity_id}"
                return CallToolResult(content=[TextContent(type="text", text=text)])

            elif name == "execute_sql":
                sql = arguments.get("sql", "")
                results = execute_sql(sql)
                rows_text = "\n".join(str(row) for row in results)
                text = f"Query returned {len(results)} row(s):\n{rows_text}" if results else "Query returned no rows"
                return CallToolResult(content=[TextContent(type="text", text=text)])

            else:
                return CallToolResult(content=[TextContent(type="text", text=f"Unknown tool: {name}")], is_error=True)

        except Exception as e:
            return CallToolResult(content=[TextContent(type="text", text=f"Error: {str(e)}")], is_error=True)

    server = Server("mini-context-graph", on_list_tools=list_tools, on_call_tool=call_tool)

    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(serve())
