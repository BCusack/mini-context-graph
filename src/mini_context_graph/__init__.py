"""Mini context graph - AWS Context idea exercise."""
from mini_context_graph.main import search, traverse, execute_sql, demo, serve

__all__ = ["search", "traverse", "execute_sql", "demo", "serve"]


def main() -> None:
    """Entry point for CLI."""
    demo()
