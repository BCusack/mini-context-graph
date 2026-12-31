# API Reference

## Three Core Tools

### 1. `search(query: str) -> List[Dict]`

Find graph nodes whose ID or description mentions any query word.

**Parameters:**
- `query` (str): Search string with space-separated keywords
  - Ignores words shorter than 3 characters (noise filtering)
  - Case-insensitive
  - Searches both node ID and text description

**Returns:** 
- List of matching nodes, each containing:
  - `id`: node identifier (e.g., "term:revenue")
  - `type`: node type (term, entity, column, rule, table)
  - `text`: node description

**Examples:**

```python
from mini_context_graph import search

# Find revenue-related nodes
results = search("revenue")
# [{'id': 'term:revenue', 'type': 'term', 'text': 'Revenue = ...'}]

# Find Widget-X
results = search("widget")
# [{'id': 'part:widget-x', 'type': 'entity', 'text': 'Widget-X, ...'}]

# Multi-word search (finds either)
results = search("revenue widget")
# [term:revenue node, part:widget-x node]

# No matches
results = search("nonexistent")
# []
```

---

### 2. `traverse(entity_id: str) -> List[Dict]`

Return neighbors of an entity, following edges both directions.

**Parameters:**
- `entity_id` (str): Node ID to explore (e.g., "part:widget-x")

**Returns:**
- List of edges connected to the entity, each containing:
  - `from`: source node ID
  - `rel`: edge type/relationship name
  - `to`: target node ID

**Edge Types:**
- `known_as`: entity synonyms (Widget-X → A-100, B-77)
- `computed_from`: term derivation (revenue ← tables)
- `has_rule`: table transformation rules
- `in_table`: column location in table

**Examples:**

```python
from mini_context_graph import traverse

# Find mappings for Widget-X
edges = traverse("part:widget-x")
# [
#   {'from': 'part:widget-x', 'rel': 'known_as', 'to': 'A-100 in col:plant_a_orders.part_no'},
#   {'from': 'part:widget-x', 'rel': 'known_as', 'to': 'B-77 in col:plant_b_orders.item_code'}
# ]

# Find what tables define revenue
edges = traverse("term:revenue")
# [
#   {'from': 'term:revenue', 'rel': 'computed_from', 'to': 'table:plant_a_orders'},
#   {'from': 'term:revenue', 'rel': 'computed_from', 'to': 'table:plant_b_orders'}
# ]

# Find rules applied to Plant B
edges = traverse("table:plant_b_orders")
# [
#   {'from': 'term:revenue', 'rel': 'computed_from', 'to': 'table:plant_b_orders'},
#   {'from': 'table:plant_b_orders', 'rel': 'has_rule', 'to': 'rule:plant_b_status'},
#   {'from': 'col:plant_b_orders.item_code', 'rel': 'in_table', 'to': 'table:plant_b_orders'}
# ]

# Non-existent node
edges = traverse("nonexistent:id")
# []
```

---

### 3. `execute_sql(sql: str) -> List[Tuple]`

Execute read-only SQL queries against the source data.

**Parameters:**
- `sql` (str): SELECT query only (write operations rejected)

**Returns:**
- List of rows returned by the query, each row is a tuple

**Security:**
- Only SELECT queries allowed
- Rejects INSERT, UPDATE, DELETE, CREATE, etc.
- Raises `ValueError` with message "read-only: SELECT only"

**Available Tables:**

#### `plant_a_orders`
| Column | Type | Notes |
|--------|------|-------|
| order_id | INT | Primary key |
| part_no | TEXT | Plant A part number |
| qty | INT | Quantity ordered |
| amount | REAL | Order value |
| status | TEXT | "shipped" or "cancelled" |

#### `plant_b_orders`
| Column | Type | Notes |
|--------|------|-------|
| id | INT | Primary key |
| item_code | TEXT | Plant B part number |
| units | INT | Units ordered |
| value_aud | REAL | Order value (AUD) |
| state | TEXT | "DISPATCHED" (not shipped/cancelled) |

**Examples:**

```python
from mini_context_graph import execute_sql

# Sum all orders from Plant A
result = execute_sql("SELECT SUM(amount) FROM plant_a_orders")
# [(790.0,)]

# Filter by part number
result = execute_sql("SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'")
# [(700.0,)]

# Apply status filter
result = execute_sql("""
    SELECT SUM(amount) FROM plant_a_orders 
    WHERE part_no='A-100' AND status='shipped'
""")
# [(500.0,)]

# Cross-plant aggregation with rules
result = execute_sql("""
    SELECT 
      (SELECT SUM(amount) FROM plant_a_orders 
       WHERE part_no='A-100' AND status='shipped')
      +
      (SELECT SUM(value_aud) FROM plant_b_orders 
       WHERE item_code='B-77' AND state='DISPATCHED')
""")
# [(800.0,)]

# Multi-row result
result = execute_sql("""
    SELECT part_no, qty, amount FROM plant_a_orders 
    WHERE status='shipped'
    ORDER BY amount DESC
""")
# [('A-100', 5, 500.0), ('A-200', 1, 90.0)]

# Write operations rejected
execute_sql("INSERT INTO plant_a_orders VALUES (99, 'TEST', 1, 100, 'shipped')")
# ValueError: read-only: SELECT only
```

---

## Usage Patterns

### Pattern 1: Answer Business Questions
```python
def answer_question(question):
    # 1. Search for relevant concepts
    concepts = search(question)
    
    # 2. Explore relationships
    for concept in concepts:
        edges = traverse(concept['id'])
        # Analyze edges to find data sources and rules
    
    # 3. Execute grounded query
    sql = build_query_from_graph_insights()
    results = execute_sql(sql)
    return results
```

### Pattern 2: Discover Synonyms
```python
def find_all_names(entity_id):
    edges = traverse(entity_id)
    synonyms = [e['to'] for e in edges if e['rel'] == 'known_as']
    return synonyms

# widget_names = find_all_names("part:widget-x")
# → ["A-100 in col:plant_a_orders.part_no", "B-77 in col:plant_b_orders.item_code"]
```

### Pattern 3: Find Data Sources
```python
def find_sources_for_term(term_id):
    edges = traverse(term_id)
    sources = [e['to'] for e in edges if e['rel'] == 'computed_from']
    return sources

# sources = find_sources_for_term("term:revenue")
# → ["table:plant_a_orders", "table:plant_b_orders"]
```

### Pattern 4: Get Table Metadata
```python
def get_table_info(table_id):
    node = next(n for n in search(table_id) if n['id'] == table_id)
    edges = traverse(table_id)
    rules = [e['to'] for e in edges if e['rel'] == 'has_rule']
    columns = [e['from'] for e in edges if e['rel'] == 'in_table']
    return {'metadata': node, 'rules': rules, 'columns': columns}
```
