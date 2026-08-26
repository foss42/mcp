"""Entrypoint for the foss42 MCP server."""

import argparse

from src.mcp_app import mcp
from src.tools import case_convert, convert, country, humanize  # noqa: F401


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the foss42 MCP server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default="stdio",
        help="stdio for local MCP clients, http for a remotely reachable server.",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind (http only).")
    parser.add_argument("--port", type=int, default=8000, help="Port to bind (http only).")
    args = parser.parse_args()

    if args.transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport="http", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
