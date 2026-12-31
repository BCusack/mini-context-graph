"""Mini context graph - AWS Context idea exercise."""
import sys

from mini_context_graph.main import search, traverse, execute_sql, demo, serve

__all__ = ["search", "traverse", "execute_sql", "demo", "serve"]


def main() -> None:
    """Entry point for CLI."""
    if sys.argv[1:2] == ["serve"]:
        serve()
    else:
        demo()
