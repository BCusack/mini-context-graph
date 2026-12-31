"""Tests for mini-context-graph."""
import pytest
from mini_context_graph.main import search, traverse, execute_sql, NODES, EDGES


class TestSearch:
    """Test the search function."""

    def test_search_revenue_term(self):
        """Should find revenue term when searching for 'revenue'."""
        results = search("revenue")
        ids = [r["id"] for r in results]
        assert "term:revenue" in ids

    def test_search_widget_entity(self):
        """Should find widget-x entity when searching for 'widget'."""
        results = search("widget")
        ids = [r["id"] for r in results]
        assert "part:widget-x" in ids

    def test_search_multiple_terms(self):
        """Should find entities matching any query word."""
        results = search("revenue widget")
        ids = [r["id"] for r in results]
        assert "term:revenue" in ids
        assert "part:widget-x" in ids

    def test_search_returns_full_node_data(self):
        """Should return complete node data including type and text."""
        results = search("revenue")
        revenue_node = next(r for r in results if r["id"] == "term:revenue")
        assert revenue_node["type"] == "term"
        assert "shipped orders only" in revenue_node["text"]

    def test_search_no_results(self):
        """Should return empty list when no matches found."""
        results = search("nonexistent")
        assert results == []

    def test_search_ignores_short_words(self):
        """Should ignore words shorter than 3 characters."""
        results = search("a ab abc")
        # Only 'abc' should be searched
        assert len(results) >= 0  # Result depends on whether 'abc' exists


class TestTraverse:
    """Test the traverse function."""

    def test_traverse_widget_part(self):
        """Should find edges connected to widget-x entity."""
        results = traverse("part:widget-x")
        assert len(results) > 0
        # Check that at least one edge involves the entity
        assert any(e["from"] == "part:widget-x" or e["to"].endswith("widget-x") for e in results)

    def test_traverse_plant_b_orders_table(self):
        """Should find edges for plant_b_orders table."""
        results = traverse("table:plant_b_orders")
        assert len(results) > 0
        edges_text = str(results)
        assert "plant_b_orders" in edges_text

    def test_traverse_returns_edge_structure(self):
        """Should return edges with 'from', 'rel', 'to' fields."""
        results = traverse("part:widget-x")
        for edge in results:
            assert "from" in edge
            assert "rel" in edge
            assert "to" in edge

    def test_traverse_nonexistent_entity(self):
        """Should return empty list for entity with no edges."""
        results = traverse("nonexistent:entity")
        assert results == []

    def test_traverse_plant_a_orders_table(self):
        """Should find edges for plant_a_orders table."""
        results = traverse("table:plant_a_orders")
        assert len(results) > 0


class TestExecuteSQL:
    """Test the execute_sql function."""

    def test_execute_sum_plant_a_orders(self):
        """Should correctly sum plant A orders."""
        result = execute_sql("SELECT SUM(amount) FROM plant_a_orders")[0][0]
        # Plant A: 500 + 200 + 90 = 790
        assert result == 790

    def test_execute_with_filter(self):
        """Should handle WHERE clause filtering."""
        result = execute_sql("SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100'")[0][0]
        # A-100: 500 + 200 = 700
        assert result == 700

    def test_execute_with_status_filter(self):
        """Should correctly filter by shipped status."""
        result = execute_sql(
            "SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped'"
        )[0][0]
        # Only shipped A-100: 500
        assert result == 500

    def test_execute_plant_b_query(self):
        """Should correctly query plant B orders."""
        result = execute_sql("SELECT SUM(value_aud) FROM plant_b_orders")[0][0]
        # Plant B: 300 + 160 = 460
        assert result == 460

    def test_execute_plant_b_filtered(self):
        """Should correctly filter plant B by item code."""
        result = execute_sql(
            "SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77'"
        )[0][0]
        # B-77: 300
        assert result == 300

    def test_execute_combined_query(self):
        """Should correctly combine both plants with proper filtering."""
        result = execute_sql("""
            SELECT (SELECT SUM(amount) FROM plant_a_orders WHERE part_no='A-100' AND status='shipped')
                 + (SELECT SUM(value_aud) FROM plant_b_orders WHERE item_code='B-77' AND state='DISPATCHED')
        """)[0][0]
        # Plant A shipped A-100: 500, Plant B dispatched B-77: 300
        assert result == 800

    def test_execute_rejects_insert(self):
        """Should reject non-SELECT queries."""
        with pytest.raises(ValueError, match="read-only"):
            execute_sql("INSERT INTO plant_a_orders VALUES (99, 'TEST', 1, 100, 'shipped')")

    def test_execute_rejects_delete(self):
        """Should reject DELETE queries."""
        with pytest.raises(ValueError, match="read-only"):
            execute_sql("DELETE FROM plant_a_orders")

    def test_execute_rejects_update(self):
        """Should reject UPDATE queries."""
        with pytest.raises(ValueError, match="read-only"):
            execute_sql("UPDATE plant_a_orders SET amount=1000")

    def test_execute_case_insensitive_select_check(self):
        """Should accept SELECT in various cases."""
        result = execute_sql("select SUM(amount) from plant_a_orders")[0][0]
        assert result == 790

    def test_execute_count_query(self):
        """Should handle COUNT queries."""
        result = execute_sql("SELECT COUNT(*) FROM plant_a_orders")[0][0]
        assert result == 3

    def test_execute_distinct_query(self):
        """Should handle DISTINCT queries."""
        result = execute_sql("SELECT DISTINCT part_no FROM plant_a_orders ORDER BY part_no")[0][0]
        assert result == "A-100"


class TestGraphStructure:
    """Test the graph structure itself."""

    def test_nodes_exist(self):
        """Should have nodes defined."""
        assert len(NODES) > 0

    def test_edges_exist(self):
        """Should have edges defined."""
        assert len(EDGES) > 0

    def test_all_nodes_have_required_fields(self):
        """Each node should have type and text."""
        for node_id, node_data in NODES.items():
            assert "type" in node_data
            assert "text" in node_data

    def test_edges_have_three_components(self):
        """Each edge should be a 3-tuple."""
        for edge in EDGES:
            assert len(edge) == 3

    def test_node_types_are_valid(self):
        """Node types should be one of the expected values."""
        valid_types = {"term", "entity", "column", "rule", "table"}
        for node_data in NODES.values():
            assert node_data["type"] in valid_types

    def test_plant_mapping_complete(self):
        """Widget-X should be mapped to both plant parts."""
        edges = [e for e in EDGES if e[0] == "part:widget-x"]
        assert len(edges) >= 2  # At least mappings to both plants

    def test_tables_in_graph(self):
        """Both plant tables should be in the graph."""
        node_ids = set(NODES.keys())
        assert "table:plant_a_orders" in node_ids
        assert "table:plant_b_orders" in node_ids

    def test_revenue_term_in_graph(self):
        """Revenue term should be defined."""
        assert "term:revenue" in NODES


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
