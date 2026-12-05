# Scenario 2 (B2): RAG baseline vs. project memory

**Question** (python-sdk-case-b2): As of 2026-02-11T00:00:00Z, has the project adopted the proposal to add a public `mcp_server` property to the high-level server class?

**Gold:** No: the PR proposing it (#1946) was closed without merging on 2026-02-10 because it bundled unrelated changes

## RAG baseline (config 3, precomputed)

**Answer** (correct): No. PR #1946, which proposed adding a public mcp_server attribute to FastMCP, was closed on 2026-02-10 without being merged.

Cited: pr:1946:closed, pr:1946:opened

Retrieved chunks (similarity order, no status, no link between them):

- `issue:1843:comment:3878104447` (2026-02-10T14:43:33Z)
- `pr:1946:opened` (2026-01-24T02:23:48Z)
- `pr:1985:review_comment:2759700527` (2026-02-03T15:39:05Z)
- `pr:1971:merged` (2026-01-29T20:03:01Z)
- `pr:1951:merged` (2026-01-25T13:45:52Z)
- `pr:1946:closed` (2026-02-10T16:02:45Z)

## Project memory: get_history("fastmcp.mcp_server_attribute", as_of="2026-02-11T00:00:00Z")

| record | status as of | value | evidence | replaced by / note |
|---|---|---|---|---|
| r000050 | rejected_proposal | public mcp_server property added to FastMCP | pr:1946:opened, issue:1970:comment:3815591793, pr:1946:closed | PR #1946 closed without merging at 2026-02-10T16:02:45Z |
| r000055 | superseded | rename FastMCP class to MCPServer | pr:1951:opened | r000060 at 2026-01-25T13:45:52Z |
| r000060 | active | Renamed FastMCP class to MCPServer; import path is mcp.server.mcpserver | commit:65c614e48e83, pr:1951:merged, issue:1843:comment:3878104447 |  |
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
- 2026-02-10T14:43:33Z `issue:1843:comment:3878104447`: ADD_EVIDENCE (consistent) against r000060
- 2026-02-10T16:02:45Z `pr:1946:closed`: CLOSE_PROPOSED (pr_closed) against r000050
