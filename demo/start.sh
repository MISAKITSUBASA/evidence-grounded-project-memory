#!/usr/bin/env bash
# Start the live demo: an interactive Claude Code session whose only tools are the project-memory MCP server
# (no file, shell or web tools, so every answer comes from the memory). Nothing is written to your Claude Code config.
#   bash demo/start.sh                      # default model
#   bash demo/start.sh --model sonnet       # any extra claude flags pass through
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f data/memory/python-sdk.sqlite ] || { echo "missing data/memory/python-sdk.sqlite: see docs/demo.md, Setup"; exit 1; }
[ -f data/events/python-sdk.sqlite ] || { echo "missing data/events/python-sdk.sqlite: see docs/demo.md, Setup"; exit 1; }
exec "${CLAUDE_BIN:-claude}" --mcp-config demo/mcp.json --strict-mcp-config --tools "" \
  --allowedTools "mcp__project-memory__*" "$@"
