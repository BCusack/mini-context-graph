#!/usr/bin/env python
"""End-to-end test of the MCP server: starts it over stdio and calls its tools.

Usage:
    uv run --extra mcp scripts/test_mcp.py
    uv run --extra dev --extra mcp pytest scripts/test_mcp.py
"""
import asyncio
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
TIMEOUT_SECONDS = 30

COMBINED_REVENUE_SQL = """
    SELECT (SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped')
         + (SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77' AND state='DISPATCHED')
"""


async def check_server() -> None:
    """Start `mini-context-graph serve` and check each tool through an MCP client."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    # Same entry point as the `mini-context-graph` console script.
    server = StdioServerParameters(
        command=sys.executable,
        args=["-c", "from mini_context_graph import main; main()", "serve"],
        cwd=str(REPO_ROOT),
    )

    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()

        async def call(name: str, arguments: dict[str, Any]) -> tuple[bool, str]:
            result = await session.call_tool(name, arguments)
            return bool(result.is_error), result.content[0].text

        tools = {tool.name for tool in (await session.list_tools()).tools}
        assert tools == {"search", "traverse", "execute_sql"}
        print("✓ list_tools")

        is_error, text = await call("search", {"query": "revenue widget"})
        assert not is_error, text
        assert "term:revenue" in text and "part:widget-x" in text
        print("✓ search")

        is_error, text = await call("traverse", {"entity_id": "part:widget-x"})
        assert not is_error, text
        assert "A-100" in text and "B-77" in text
        print("✓ traverse")

        is_error, text = await call("execute_sql", {"sql": COMBINED_REVENUE_SQL})
        assert not is_error, text
        assert "800.0" in text
        print("✓ execute_sql")

        is_error, text = await call("execute_sql", {"sql": "DELETE FROM plant_a_orders"})
        assert is_error, text
        assert "read-only" in text
        print("✓ execute_sql rejects writes")

        is_error, text = await call("no_such_tool", {})
        assert is_error, text
        print("✓ unknown tool is an error")


def test_mcp_server() -> None:
    import pytest

    pytest.importorskip("mcp", reason="needs the mcp extra")
    asyncio.run(asyncio.wait_for(check_server(), TIMEOUT_SECONDS))


if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(check_server(), TIMEOUT_SECONDS))
    print("\nAll checks passed. To add the server to Claude Code:")
    print(f"  claude mcp add ctx -- uv run --directory {REPO_ROOT} --extra mcp mini-context-graph serve")
