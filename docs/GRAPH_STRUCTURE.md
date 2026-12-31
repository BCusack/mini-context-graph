# Context Graph Visual

## Full Graph Structure

```mermaid
graph TB
    Revenue["<b>term:revenue</b><br/>Sum of shipped orders only<br/>Cancelled never count"]
    
    WidgetX["<b>part:widget-x</b><br/>Widget-X<br/>Same part at both plants"]
    
    PlantA["<b>table:plant_a_orders</b><br/>Plant A orders<br/>Value: amount<br/>Status: status"]
    PlantB["<b>table:plant_b_orders</b><br/>Plant B orders<br/>Value: value_aud<br/>Status: state"]
    
    ColA["<b>col:plant_a_orders.part_no</b><br/>Plant A part number"]
    ColB["<b>col:plant_b_orders.item_code</b><br/>Plant B part number"]
    
    RuleB["<b>rule:plant_b_status</b><br/>DISPATCHED = shipped"]
    
    Revenue -->|computed_from| PlantA
    Revenue -->|computed_from| PlantB
    
    WidgetX -->|known_as| ColA
    WidgetX -->|known_as| ColB
    
    PlantB -->|has_rule| RuleB
    
    ColA -->|in_table| PlantA
    ColB -->|in_table| PlantB
    
    style Revenue fill:#e1f5ff
    style WidgetX fill:#f3e5f5
    style PlantA fill:#e8f5e9
    style PlantB fill:#e8f5e9
    style ColA fill:#fff3e0
    style ColB fill:#fff3e0
    style RuleB fill:#fce4ec
```

## Data Flow: Answering "What was revenue for Widget-X?"

```mermaid
sequenceDiagram
    actor Agent
    participant Graph as Context Graph
    participant DB as SQLite Database
    
    Agent->>Graph: search("revenue widget")
    Graph-->>Agent: term:revenue, part:widget-x
    
    Agent->>Graph: traverse("part:widget-x")
    Graph-->>Agent: known_as A-100, known_as B-77
    
    Agent->>Graph: traverse("table:plant_a_orders")
    Graph-->>Agent: table metadata, columns
    
    Agent->>Graph: traverse("rule:plant_b_status")
    Graph-->>Agent: DISPATCHED = shipped
    
    Agent->>DB: SELECT... WHERE part_no='A-100' AND status='shipped'
    DB-->>Agent: 500 (Plant A shipped only)
    
    Agent->>DB: SELECT... WHERE item_code='B-77' AND state='DISPATCHED'
    DB-->>Agent: 300 (Plant B dispatched)
    
    Agent-->>Agent: 500 + 300 = 800 (correct revenue)
```

## Node Categories

### Term Nodes
Business concepts with definitions
```
term:revenue
  → "Revenue = sum of order value for shipped orders only"
  → Computed from both plants
  → Must filter by shipped/DISPATCHED status
```

### Entity Nodes
Real-world objects
```
part:widget-x
  → Same physical part
  → Known as A-100 in Plant A
  → Known as B-77 in Plant B
```

### Column Nodes
Database structure
```
col:plant_a_orders.part_no    → in table: plant_a_orders
col:plant_b_orders.item_code  → in table: plant_b_orders
```

### Table Nodes
Data sources
```
table:plant_a_orders
  value_column: amount
  status_column: status
  
table:plant_b_orders
  value_column: value_aud
  status_column: state
```

### Rule Nodes
Transformations
```
rule:plant_b_status
  → Plant B terminology differs
  → DISPATCHED in Plant B = shipped in Plant A
  → Must apply when querying revenue
```

## Query Examples

### Query 1: Naive (Wrong)
```sql
SELECT SUM(amount) FROM plant_a_orders 
WHERE part_no='A-100'
-- Result: 700 ❌ (includes cancelled order!)
```

### Query 2: Grounded (Correct)
```sql
SELECT 
  COALESCE((SELECT SUM(amount) 
            FROM plant_a_orders 
            WHERE part_no='A-100' AND status='shipped'), 0)
  +
  COALESCE((SELECT SUM(value_aud) 
            FROM plant_b_orders 
            WHERE item_code='B-77' AND state='DISPATCHED'), 0)
-- Result: 800 ✓ (shipped across both plants)
```

The graph enabled the agent to:
1. Find the right term (revenue)
2. Find the right entity (Widget-X)
3. Find the right mappings (A-100, B-77)
4. Find the right rules (DISPATCHED = shipped)
5. Construct the grounded query
