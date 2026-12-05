# Scenario 2 (A2): RAG baseline vs. project memory

**Question** (python-sdk-case-a2): As of 2026-02-01T00:00:00Z, on the main branch, what is the high-level server class called and from which module is it imported?

**Gold:** MCPServer, imported from mcp.server.mcpserver (renamed from FastMCP / mcp.server.fastmcp in PR #1951, merged 2026-01-25)

## RAG baseline (config 3, precomputed)

**Answer** (correct): MCPServer, imported from mcp.server.mcpserver (renamed from FastMCP, which was imported from mcp.server.fastmcp)

Cited: pr:1951:merged, commit:21822053df54

Retrieved chunks (similarity order, no status, no link between them):

- `pr:1951:merged` (2026-01-25T13:45:52Z)
- `commit:21822053df54` (2026-01-30T12:11:27Z)
- `pr:1968:opened` (2026-01-28T13:39:01Z)
- `pr:1972:merged` (2026-01-30T12:11:27Z)

## Project memory: get_history("fastmcp.mcp_server_attribute", as_of="2026-02-01T00:00:00Z")

| record | status as of | value | evidence | replaced by / note |
|---|---|---|---|---|
| r000050 | proposed | public mcp_server property added to FastMCP | pr:1946:opened, issue:1970:comment:3815591793 | proposed in PR #1946, not merged as of 2026-02-01T00:00:00Z |
| r000055 | superseded | rename FastMCP class to MCPServer | pr:1951:opened | r000060 at 2026-01-25T13:45:52Z |
| r000060 | active | Renamed FastMCP class to MCPServer; import path is mcp.server.mcpserver | commit:65c614e48e83, pr:1951:merged |  |
| r000061 | active | Rename of FastMCP to MCPServer applied across docs, examples, and src/mcp/server/mcpserver package | commit:65c614e48e83 |  |
| r000062 | active | rename of FastMCP to MCPServer merged across docs, examples, and src | pr:1951:merged |  |
| r000110 | proposed | FastMCP is the latest API in released PyPI package; MCPServer rename exists only on GitHub main, not yet released | issue:1970:comment:3816953331 |  |

Decisions that changed these records:

- 2026-01-24T02:23:48Z `pr:1946:opened`: ADD_NEW (unrelated) against r000002
- 2026-01-24T13:55:39Z `pr:1951:opened`: ADD_NEW (unrelated) against r000002
- 2026-01-25T13:45:52Z `commit:65c614e48e83`: SUPERSEDE (all_conditions_met) against r000055
- 2026-01-25T13:45:52Z `commit:65c614e48e83`: ADD_NEW (other_pr_proposal) against r000050
- 2026-01-25T13:45:52Z `pr:1951:merged`: ADD_EVIDENCE (consistent) against r000060
- 2026-01-25T13:45:52Z `pr:1951:merged`: ADD_NEW (other_pr_proposal) against r000050
- 2026-01-29T05:39:47Z `issue:1970:comment:3815591793`: ADD_EVIDENCE (consistent) against r000050
- 2026-01-29T11:03:48Z `issue:1970:comment:3816953331`: ADD_PROPOSED (not_merged) against r000061
