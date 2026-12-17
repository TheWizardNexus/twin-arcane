"""Launch the TWiN Arcane OS SDK MCP standalone CLI."""

from __future__ import annotations

import sys

from twin_arcane_mcp.cli import main

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
