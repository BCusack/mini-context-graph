# 🌐 Mini Context Graph

> A small context graph that agents search and traverse to understand business relationships and terminology. The data stays in SQLite; the graph holds what the data *means*.

## The Problem 🤔

You ask an AI agent: *"What was revenue for Widget-X across both plants?"*

The agent sees your database schema and writes:
```sql
SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'
-- Result: 700 ❌
```

**What went wrong?**
- 🏭 Only checked Plant A (Plant B has Widget-X too!)
- ❌ Included cancelled orders ($200 cancelled order snuck in)
- 🤷 Didn't know Widget-X = "A-100" in Plant A, "B-77" in Plant B
- 📋 Didn't know Plant B calls it "DISPATCHED" not "shipped"

The agent had the data but lacked the **context** to understand what it means.

## The Solution ✨

Enter the **context graph** — a semantic layer that teaches agents the business meaning:

```
Agent: "What was revenue for Widget-X?"
         ↓
    1. SEARCH: Find "revenue" → "shipped orders only"
    2. SEARCH: Find "Widget-X" → maps to both plants
    3. TRAVERSE: Widget-X connections → A-100, B-77
    4. TRAVERSE: Table rules → DISPATCHED = shipped
    5. EXECUTE: Build grounded query with all rules
         ↓
Result: 800 ✓ (both plants, only shipped)
```

## Quick Start 🚀

### Install
```bash
git clone https://github.com/BCusack/mini-context-graph.git
cd mini-context-graph
uv sync
```

### Run the Demo
```bash
uv run mini-context-graph
```

Watch it search for concepts, traverse relationships, and execute the correct query:
```
1) search('revenue widget')
    ✓ term:revenue - Revenue = sum of order value for shipped orders only
    ✓ part:widget-x - Widget-X, the same physical part at both plants

2) traverse('part:widget-x')
    ✓ known_as: A-100 in Plant A
    ✓ known_as: B-77 in Plant B

Schema-only answer: 700 ❌
Context-grounded answer: 800 ✓
```

### Use as Library
```python
from mini_context_graph import search, traverse, execute_sql

# Find what revenue means
revenue = search("revenue")
# → term:revenue: "shipped orders only"

# Find where Widget-X lives
locations = traverse("part:widget-x")
# → A-100 in Plant A, B-77 in Plant B

# Query with context
data = execute_sql("""
    SELECT SUM(amount) FROM plant_a_orders 
    WHERE part_no='A-100' AND status='shipped'
""")
# → 500 (Plant A correct)
```

### Use as MCP Server 🤖
```bash
uv run mini-context-graph serve
```

Add to Claude Code:
```bash
claude mcp add ctx -- python /path/to/mini-context-graph serve
```

Then ask Claude: *"What was revenue for Widget-X across both plants?"*

Claude will:
1. Search the graph for "revenue" and "widget"
2. Traverse relationships to find part numbers and rules
3. Build the correct SQL query across both plants
4. Get the right answer: **$800**

## The Aha Moment 💡

**Without context graph:**
```
Agent sees:    part_no, item_code, status, state
Agent thinks:  "Pick a table, sum it up"
Agent writes:  Incomplete, wrong query ❌
```

**With context graph:**
```
Agent finds:   "revenue" = shipped only (term:revenue)
Agent finds:   Widget-X = A-100, B-77 (part:widget-x mappings)
Agent finds:   Both plants contribute (computed_from edges)
Agent finds:   DISPATCHED = shipped (rule:plant_b_status)
Agent writes:  Complete, correct query ✓
```

The difference? **Understanding vs. Guessing**

## Three Powerful Tools

### 🔍 `search(query)`
Find anything by keyword.
```python
search("revenue widget")
# → [term:revenue, part:widget-x]
```

### 🧭 `traverse(entity_id)`
Navigate the graph, discover relationships.
```python
traverse("part:widget-x")
# → [
#   {'from': part:widget-x, 'rel': known_as, 'to': A-100},
#   {'from': part:widget-x, 'rel': known_as, 'to': B-77}
# ]
```

### 📊 `execute_sql(sql)`
Query the data with confidence.
```python
execute_sql("""
    SELECT SUM(amount) FROM plant_a_orders 
    WHERE part_no='A-100' AND status='shipped'
""")
# → (500.0,)
```

## 📚 Learn More

| Document | What You'll Learn |
|----------|-------------------|
| **[docs/GRAPH_STRUCTURE.md](docs/GRAPH_STRUCTURE.md)** | Visual diagrams (Mermaid), node types, edge types |
| **[docs/API.md](docs/API.md)** | Complete API reference with 20+ code examples |
| **[docs/WALKTHROUGH.md](docs/WALKTHROUGH.md)** | Step-by-step: how agents solve the Widget-X problem |
| **[docs/README.md](docs/README.md)** | Deep dive: system architecture and design |

## 🏗️ How It Works

```
                    Agent Tools
                       ↓↑↓
        ┌──────────────────────────┐
        │   Context Graph          │
        │  • Terms & Definitions   │
        │  • Entity Mappings       │
        │  • Transformation Rules  │
        │  • Table Metadata        │
        └──────────────────────────┘
                       ↓↑↓
        ┌──────────────────────────┐
        │   SQLite Database        │
        │  • plant_a_orders        │
        │  • plant_b_orders        │
        └──────────────────────────┘
```

## 📋 Project Layout

```
mini-context-graph/
├── src/mini_context_graph/
│   ├── __init__.py              # CLI entry point
│   └── main.py                  # search() traverse() execute_sql()
├── docs/                        # 📚 Detailed documentation
│   ├── README.md                # Architecture deep-dive
│   ├── GRAPH_STRUCTURE.md       # Visual diagrams
│   ├── API.md                   # Complete API reference
│   └── WALKTHROUGH.md           # Problem-solving guide
├── test_main.py                 # 31 tests (all passing ✓)
├── pyproject.toml               # Package config
└── README.md                    # You are here
```

## 🧪 Testing

All **31 tests passing** ✓

```bash
uv run pytest test_main.py -v
```

Coverage:
- 🔍 **Search** (6 tests): term lookup, entity discovery, multi-word queries
- 🧭 **Traverse** (5 tests): graph traversal, edge relationships
- 📊 **SQL** (13 tests): aggregation, filtering, security (write ops blocked)
- 🌐 **Graph** (7 tests): node types, edges, relationships

## Key Insights 🎯

| Insight | Impact |
|---------|--------|
| Agents need *meaning*, not just schema | Better understanding → correct queries |
| Parts have synonyms across plants | Discover A-100 ↔ B-77 mapping automatically |
| Rules transform terminology | Learn DISPATCHED = shipped |
| Revenue has a definition | Filter to shipped, exclude cancelled |
| Multiple sources matter | Combine Plant A + Plant B results |

## Real-World Use Cases 🌍

✓ **Multi-plant inventory systems** — navigate different part numbering schemes  
✓ **Cross-database queries** — handle terminology differences across systems  
✓ **Business glossaries** — teach agents what "revenue," "shipped," etc. really mean  
✓ **Data governance** — document relationships and transformation rules  
✓ **AI grounding** — help LLMs reason over data accurately  

## Contributing

Found an issue? Have an idea? Open a PR! 

```bash
git checkout -b your-feature
# Make changes
git commit -m "Add your feature"
git push origin your-feature
# Open PR on GitHub
```

## License

MIT — build on this, make it better, share your improvements!

## References

Inspired by the **AWS Context Graph** idea: agents search and traverse a knowledge graph to ground their understanding of data *before* querying. This enables correct, complete, grounded responses.

---

**Ready to try it?** 🚀
```bash
git clone https://github.com/BCusack/mini-context-graph.git
cd mini-context-graph
uv sync
uv run mini-context-graph
```
