#!/usr/bin/env python
"""Test client for mini-context-graph MCP server.

Usage:
    uv run scripts/test_mcp.py
"""
import asyncio
import subprocess
import sys
import json
from pathlib import Path


async def test_mcp_client() -> None:
    """Test the MCP server by running commands and capturing output."""
    repo_root = Path(__file__).parent.parent
    server_module = repo_root / "src" / "mini_context_graph" / "server.py"

    print("🚀 Starting MCP server and testing tools...\n")
    
    # Test the actual functions directly (simulating what an MCP client would do)
    sys.path.insert(0, str(repo_root / "src"))
    from mini_context_graph import search, traverse, execute_sql
    
    # Test 1: Search
    print("=" * 60)
    print("Test 1: search('revenue widget')")
    print("=" * 60)
    results = search("revenue widget")
    for r in results:
        print(f"  ✓ {r['id']} ({r['type']}): {r['text']}")
    assert len(results) == 2, f"Expected 2 results, got {len(results)}"
    print("✓ PASSED\n")

    # Test 2: Traverse widget-x
    print("=" * 60)
    print("Test 2: traverse('part:widget-x')")
    print("=" * 60)
    edges = traverse("part:widget-x")
    for e in edges:
        print(f"  ✓ {e['from']} --[{e['rel']}]--> {e['to']}")
    assert len(edges) == 2, f"Expected 2 edges, got {len(edges)}"
    print("✓ PASSED\n")

    # Test 3: Traverse revenue
    print("=" * 60)
    print("Test 3: traverse('term:revenue')")
    print("=" * 60)
    edges = traverse("term:revenue")
    for e in edges:
        print(f"  ✓ {e['from']} --[{e['rel']}]--> {e['to']}")
    assert len(edges) >= 2, f"Expected at least 2 edges, got {len(edges)}"
    print("✓ PASSED\n")

    # Test 4: SQL Query - Plant A
    print("=" * 60)
    print("Test 4: execute_sql (Plant A shipped revenue)")
    print("=" * 60)
    sql = "SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped'"
    result = execute_sql(sql)
    plant_a_revenue = result[0][0]
    print(f"  ✓ Plant A revenue (Widget-X, shipped): ${plant_a_revenue}")
    assert plant_a_revenue == 500.0, f"Expected 500.0, got {plant_a_revenue}"
    print("✓ PASSED\n")

    # Test 5: SQL Query - Plant B
    print("=" * 60)
    print("Test 5: execute_sql (Plant B dispatched revenue)")
    print("=" * 60)
    sql = "SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77' AND state='DISPATCHED'"
    result = execute_sql(sql)
    plant_b_revenue = result[0][0]
    print(f"  ✓ Plant B revenue (Widget-X, dispatched): ${plant_b_revenue}")
    assert plant_b_revenue == 300.0, f"Expected 300.0, got {plant_b_revenue}"
    print("✓ PASSED\n")

    # Test 6: Combined
    print("=" * 60)
    print("Test 6: execute_sql (Combined revenue)")
    print("=" * 60)
    sql = """
        SELECT (SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped')
             + (SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77' AND state='DISPATCHED')
    """
    result = execute_sql(sql)
    total_revenue = result[0][0]
    print(f"  ✓ Total revenue (Widget-X, both plants, shipped): ${total_revenue}")
    assert total_revenue == 800.0, f"Expected 800.0, got {total_revenue}"
    print("✓ PASSED\n")

    # Test 7: Security - Block write operations
    print("=" * 60)
    print("Test 7: execute_sql (Security - block INSERT)")
    print("=" * 60)
    try:
        execute_sql("INSERT INTO plant_a_orders VALUES (99, 'TEST', 1, 100, 'shipped')")
        print("✗ FAILED - Should have blocked INSERT")
        sys.exit(1)
    except ValueError as e:
        if "read-only" in str(e):
            print(f"  ✓ Correctly blocked: {e}")
            print("✓ PASSED\n")
        else:
            raise

    print("=" * 70)
    print("✓✓✓ All tests passed! ✓✓✓")
    print("=" * 70)
    print("\n🎉 The mini-context-graph is working correctly!")
    print("\nTo use as an MCP server in Claude Code:")
    print(f"  claude mcp add ctx -- python {server_module} serve")
    print("\nThen ask Claude:")
    print('  "What was revenue for Widget-X across both plants?"')


if __name__ == "__main__":
    try:
        asyncio.run(test_mcp_client())
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrupted by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)
