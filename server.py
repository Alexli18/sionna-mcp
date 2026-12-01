"""Run the server from a source checkout: ``python server.py``.

Same as the ``sionna-mcp`` command or ``python -m sionna_mcp``; kept for existing MCP client configs.
"""
from sionna_mcp.server import main

if __name__ == "__main__":
    main()
