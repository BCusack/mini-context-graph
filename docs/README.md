# Mini Context Graph - Documentation

A small context graph that agents search and traverse to understand business relationships and terminology. The data stays in SQLite; the graph holds what the data *means*.

## Quick Links
- [Architecture](#architecture)
- [Graph Structure](#graph-structure)
- [How It Works](#how-it-works)
- [Usage](#usage)

## Architecture

```
┌─────────────────────────────────────────┐
│   Three Agent Tools                     │
├─────────────────────────────────────────┤
│ 1. search(query)     → find entities    │
│ 2. traverse(id)      → navigate edges   │
│ 3. execute_sql(sql)  → query raw data   │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│   Context Graph (Nodes + Edges)         │
├─────────────────────────────────────────┤
│ • Business terms & definitions          │
│ • Physical parts (across plants)        │
│ • Column mappings & synonyms            │
│ • Transformation rules                  │
│ • Table metadata                        │
└────────┬────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│   SQLite Database                       │
├─────────────────────────────────────────┤
│ plant_a_orders:                         │
│   order_id, part_no, qty, amount, ...   │
│                                         │
│ plant_b_orders:                         │
│   id, item_code, units, value_aud, ...  │
└─────────────────────────────────────────┘
```

## Graph Structure

The context graph models the relationships between business concepts:

```
Node Types:
  • term      → business definition (e.g., "revenue")
  • entity    → real-world thing (e.g., "Widget-X")
  • column    → database column reference
  • rule      → transformation logic
  • table     → data source metadata

Edge Types:
  • known_as   → entity synonyms (Widget-X → A-100, B-77)
  • computed_from → term derivation (revenue ← tables)
  • has_rule   → table rules (Plant B dispatched = shipped)
  • in_table   → column location
```

### Example: Widget-X Across Plants

```
        [part:widget-x]
       /             \
   known_as        known_as
     /                 \
    /                   \
 [A-100]              [B-77]
  (Plant A)           (Plant B)
```

## How It Works

### Step 1: Search
Agent asks: *"What was revenue for Widget-X?"*

```
search("revenue widget")
  ↓
returns: 
  - term:revenue (definition: sum of shipped orders)
  - part:widget-x (the physical part)
```

### Step 2: Traverse
Agent explores graph connections:

```
traverse("part:widget-x")
  ↓
returns:
  - known_as: A-100 in plant_a_orders.part_no
  - known_as: B-77 in plant_b_orders.item_code
  
traverse("term:revenue")
  ↓
returns:
  - computed_from: plant_a_orders
  - computed_from: plant_b_orders
  - has_rule: plant_b_status (DISPATCHED = shipped)
```

### Step 3: Execute SQL
Agent constructs grounded query:

```sql
-- Without context (naive):
SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'
Result: 700 (includes cancelled orders!)

-- With context (grounded):
SELECT SUM(amount) FROM plant_a_orders 
       WHERE part_no='A-100' AND status='shipped'  -- rule 1
UNION ALL
SELECT SUM(value_aud) FROM plant_b_orders 
       WHERE item_code='B-77' AND state='DISPATCHED'  -- rule 2
Result: 800 (only shipped, both plants!)
```

## Usage

### Run Demo
```bash
uv run mini-context-graph
```

Output shows search, traverse, and SQL execution examples.

### As MCP Server
```bash
uv run --extra mcp mini-context-graph serve
```

Add to Claude Code:
```bash
claude mcp add ctx -- uv run --directory /path/to/mini-context-graph --extra mcp mini-context-graph serve
```

Then ask Claude: *"What was revenue for Widget-X across both plants?"*

### In Python
```python
from mini_context_graph import search, traverse, execute_sql

results = search("revenue widget")
edges = traverse("part:widget-x")
data = execute_sql("SELECT * FROM plant_a_orders WHERE status='shipped'")
```

## Key Insight

Without the context graph, an agent can only see column names and types. The graph adds *semantic meaning*:
- **What** terms mean (revenue = shipped orders only)
- **How** to find synonyms (Widget-X = A-100 in Plant A, B-77 in Plant B)
- **Which** rules apply (Plant B uses different status codes)

This allows agents to construct correct, grounded queries instead of naive SQL based on schema alone.
