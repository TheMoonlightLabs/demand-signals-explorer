# Agent SKILL: Google Workspace REST to MCP Migration Kit (`sig-005`)

This skill prepares AI agents and developers for Google's mandatory February 1, 2027 Workspace MCP migration deadline.

## Architecture & Features
- **Least-Privilege Scope Auditor**: Detects wildcards and overbroad scopes (`https://mail.google.com/`, `https://www.googleapis.com/auth/drive`), recommending precise resource-bound scopes (`gmail.readonly`, `drive.metadata.readonly`).
- **Fleet Quota & QPS Estimator**: Computes queries-per-second and projected daily Google API units across agent swarms to prevent sudden HTTP 429 throttling.
- **Model Context Protocol (JSON-RPC 2.0)**: Standardized `tools/list` and `tools/call` implementation for Gmail, Google Drive, and Google Calendar.

## Python Integration

```python
from workspace_mcp_kit import audit_oauth_scopes, estimate_fleet_quota, handle_mcp_jsonrpc

# 1. Audit OAuth scopes
audit = audit_oauth_scopes(["https://mail.google.com/"])
print(audit["verdict"])  # SCOPES_REQUIRE_REMEDIATION

# 2. Check fleet quota limits
fleet = estimate_fleet_quota(agent_count=25, calls_per_agent_per_minute=3.0)
print(fleet["total_qps"], fleet["qps_status"])  # 1.25 PASS

# 3. Handle MCP JSON-RPC call
resp = handle_mcp_jsonrpc({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
print(len(resp["result"]["tools"]))  # 4
```
