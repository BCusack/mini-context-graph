"""Exercise 1 - the AWS Context idea: a small context graph that agents search and traverse.

The data stays in SQLite. The graph only holds what the data MEANS:
business terms, how they are calculated, and that two plants use
different part numbers for the same part.

Run the demo:        python -m mini_context_graph demo
Run as MCP server:   python -m mini_context_graph serve   (needs: pip install mcp)
Then add it to Claude Code:
  claude mcp add ctx -- python /full/path/serve
and ask: "What was revenue for Widget-X across both plants?"
"""
import sqlite3
import sys
import atexit

# ---------- 1. The raw data (two plants, different part numbers) ----------
db = sqlite3.connect(":memory:", check_same_thread=False)
db.executescript("""
CREATE TABLE plant_a_orders (order_id INT, part_no TEXT, qty INT, amount REAL, status TEXT);
CREATE TABLE plant_b_orders (id INT, item_code TEXT, units INT, value_aud REAL, state TEXT);
INSERT INTO plant_a_orders VALUES (1,'A-100',5,500,'shipped'),(2,'A-100',2,200,'cancelled'),(3,'A-200',1,90,'shipped');
INSERT INTO plant_b_orders VALUES (10,'B-77',3,300,'DISPATCHED'),(11,'B-88',4,160,'DISPATCHED');
""")


def cleanup_db() -> None:
    """Close the database connection cleanly."""
    if db:
        db.close()


# Register cleanup to run on exit
atexit.register(cleanup_db)

# ---------- 2. The context graph: nodes + edges with meaning ----------
NODES = {
    "term:revenue": {"type": "term", "text": "Revenue = sum of order value for shipped orders only. Cancelled orders never count."},
    "part:widget-x": {"type": "entity", "text": "Widget-X, the same physical part at both plants."},
    "col:plant_a_orders.part_no": {"type": "column", "text": "Plant A part number"},
    "col:plant_b_orders.item_code": {"type": "column", "text": "Plant B part number"},
    "rule:plant_b_status": {"type": "rule", "text": "Plant B says DISPATCHED where Plant A says shipped."},
    "table:plant_a_orders": {"type": "table", "text": "Orders from Plant A. Value column: amount. Status column: status."},
    "table:plant_b_orders": {"type": "table", "text": "Orders from Plant B. Value column: value_aud. Status column: state."},
}
EDGES = [
    ("part:widget-x", "known_as", "A-100 in col:plant_a_orders.part_no"),
    ("part:widget-x", "known_as", "B-77 in col:plant_b_orders.item_code"),
    ("term:revenue", "computed_from", "table:plant_a_orders"),
    ("term:revenue", "computed_from", "table:plant_b_orders"),
    ("table:plant_b_orders", "has_rule", "rule:plant_b_status"),
    ("col:plant_a_orders.part_no", "in_table", "table:plant_a_orders"),
    ("col:plant_b_orders.item_code", "in_table", "table:plant_b_orders"),
]


# ---------- 3. The three agent tools (same shape as AWS Context's MCP tools) ----------
def search(query: str) -> list[dict]:
    """Find graph entities whose id or description mentions any query word."""
    words = [w.lower() for w in query.split() if len(w) > 2]
    hits = [{"id": k, **v} for k, v in NODES.items()
            if any(w in (k + " " + v["text"]).lower() for w in words)]
    return hits


def traverse(entity_id: str) -> list[dict]:
    """Return the neighbours of one entity, following edges both ways."""
    out = [{"from": a, "rel": r, "to": b} for a, r, b in EDGES if a == entity_id or b.endswith(entity_id)]
    return out


def execute_sql(sql: str) -> list[tuple]:
    """Run one read-only query against the source data."""
    if not sql.strip().lower().startswith("select"):
        raise ValueError("read-only: SELECT only")
    return db.execute(sql).fetchall()


def demo() -> None:
    print("1) search('revenue widget')")
    for h in search("revenue widget"):
        print("   ", h["id"], "-", h["text"])
    print("\n2) traverse('part:widget-x')")
    for e in traverse("part:widget-x"):
        print("   ", e)
    print("\n3) traverse('table:plant_b_orders')")
    for e in traverse("table:plant_b_orders"):
        print("   ", e)

    naive = execute_sql("SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'")[0][0]
    grounded = execute_sql("""
        SELECT (SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped')
             + (SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77' AND state='DISPATCHED')
    """)[0][0]
    print(f"\nSchema-only answer (Plant A, no status filter): {naive}")
    print(f"Context-grounded answer (both plants, shipped only): {grounded}")


def serve() -> None:
    try:  # mcp 2.x
        from mcp.server.mcpserver import MCPServer as Server
    except ImportError:  # mcp 1.x
        from mcp.server.fastmcp import FastMCP as Server
    mcp = Server("mini-context-graph")
    mcp.tool()(search)
    mcp.tool()(traverse)
    mcp.tool()(execute_sql)
    mcp.run()


if __name__ == "__main__":
    {"demo": demo, "serve": serve}.get(sys.argv[1] if len(sys.argv) > 1 else "demo", demo)()