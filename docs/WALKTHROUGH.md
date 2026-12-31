# Guided Walkthrough

A step-by-step guide to understanding how the context graph solves a real business problem.

## The Problem

You have two plants:
- **Plant A** uses part number "A-100" for Widget-X
- **Plant B** uses part number "B-77" for the same Widget-X
- They use different database schemas and terminology

**Business Question:** *"What was total revenue for Widget-X across both plants?"*

**Naive SQL** (wrong):
```sql
SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'
```
Result: 700 ❌

**Problems:**
1. Only queries Plant A (missing Plant B)
2. Includes cancelled orders (Plant A: order 2 for $200 is cancelled)
3. Doesn't know Plant B uses "B-77" for Widget-X
4. Doesn't know Plant B uses "DISPATCHED" instead of "shipped"

---

## Step 1: Search for Concepts

The agent starts by searching for relevant terms and entities.

```python
from mini_context_graph import search

# What do we know about "revenue"?
revenue_results = search("revenue")
print(revenue_results)
```

**Output:**
```python
[{
    'id': 'term:revenue',
    'type': 'term',
    'text': 'Revenue = sum of order value for shipped orders only. Cancelled orders never count.'
}]
```

**Key insight:** Revenue must only count *shipped* orders, not cancelled ones.

```python
# What do we know about "Widget-X"?
widget_results = search("widget")
print(widget_results)
```

**Output:**
```python
[{
    'id': 'part:widget-x',
    'type': 'entity',
    'text': 'Widget-X, the same physical part at both plants.'
}]
```

**Key insight:** Widget-X appears at both plants (different part numbers).

---

## Step 2: Traverse Relationships

Now explore the graph to find connections.

```python
from mini_context_graph import traverse

# What tables contribute to revenue?
revenue_edges = traverse("term:revenue")
print(revenue_edges)
```

**Output:**
```python
[
    {
        'from': 'term:revenue',
        'rel': 'computed_from',
        'to': 'table:plant_a_orders'
    },
    {
        'from': 'term:revenue',
        'rel': 'computed_from',
        'to': 'table:plant_b_orders'
    }
]
```

**Key insight:** Revenue must be computed from BOTH plants.

```python
# How do we find Widget-X in both plants?
widget_edges = traverse("part:widget-x")
print(widget_edges)
```

**Output:**
```python
[
    {
        'from': 'part:widget-x',
        'rel': 'known_as',
        'to': 'A-100 in col:plant_a_orders.part_no'
    },
    {
        'from': 'part:widget-x',
        'rel': 'known_as',
        'to': 'B-77 in col:plant_b_orders.item_code'
    }
]
```

**Key insights:**
- Plant A: search for `part_no='A-100'`
- Plant B: search for `item_code='B-77'`

```python
# What special rules apply to Plant B?
plantb_edges = traverse("table:plant_b_orders")
print(plantb_edges)
```

**Output:**
```python
[
    {
        'from': 'table:plant_b_orders',
        'rel': 'has_rule',
        'to': 'rule:plant_b_status'
    },
    # ... other edges ...
]
```

```python
# What is the Plant B status rule?
plantb_rule = search("plant_b_status")
print(plantb_rule[0]['text'])
```

**Output:**
```
"Plant B says DISPATCHED where Plant A says shipped."
```

**Key insight:** Plant B uses `state='DISPATCHED'`, not `status='shipped'`.

---

## Step 3: Construct Grounded Query

The agent now has all the information needed:

1. ✓ Revenue means shipped orders only
2. ✓ Both tables have Widget-X (A-100 and B-77)
3. ✓ Both tables must be included
4. ✓ Plant A filters by `status='shipped'`
5. ✓ Plant B filters by `state='DISPATCHED'`

```python
from mini_context_graph import execute_sql

# Build the correct query
grounded_query = """
    SELECT 
        (SELECT SUM(amount) FROM plant_a_orders 
         WHERE part_no='A-100' AND status='shipped')
        +
        (SELECT SUM(value_aud) FROM plant_b_orders 
         WHERE item_code='B-77' AND state='DISPATCHED')
"""

result = execute_sql(grounded_query)
print(result[0][0])
```

**Output:**
```
800.0
```

**Breakdown:**
- Plant A, A-100, shipped: $500
- Plant B, B-77, dispatched: $300
- Total: **$800** ✓

---

## Comparison

### Without Context Graph (Naive Agent)
```
Agent sees schema:
  plant_a_orders: order_id, part_no, qty, amount, status
  plant_b_orders: id, item_code, units, value_aud, state

Writes: SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'
Result: 700 (incomplete + wrong)
```

### With Context Graph (Smart Agent)
```
Agent searches: "revenue widget"
  → Finds definition (shipped orders only)
  → Finds entity (Widget-X)

Agent traverses relationships:
  → Discovers both tables matter
  → Finds part number mappings (A-100 ↔ B-77)
  → Discovers status terminology differences

Agent constructs grounded query:
  → Both plants included
  → Correct filters applied
  → Shipped/DISPATCHED distinction honored

Result: 800 (complete + correct)
```

---

## Key Takeaway

The context graph is a **semantic layer** between raw schema and business logic.

It captures:
- **What terms mean** (revenue = shipped only)
- **Where to find things** (Widget-X = A-100 in Plant A, B-77 in Plant B)
- **Which rules apply** (Plant B terminology differs)

This allows agents to construct correct, grounded queries instead of naive SQL based on column names alone.

---

## Try It Yourself

```bash
# Run the demo to see this exact flow
python -m mini_context_graph.main demo

# Or use as MCP server and ask Claude:
# "What was revenue for Widget-X across both plants?"
```
