# Agent SKILL: Google Workspace REST to MCP Migration Kit (`sig-005`)

This skill prepares AI agents and developers for Google's mandatory February 1, 2027 Workspace MCP migration deadline.

## Architecture & Features
- **Hardened Least-Privilege Scope Auditor**: Canonicalizes URLs, paths, and cases to prevent evasive bypasses (e.g. `mail.google.com` without trailing slash, `gmail.modify`, `admin.directory.user`). Allows granular sub-resource scopes (`gmail.readonly`, `drive.metadata.readonly`, `drive.file`).
- **Fleet Quota & QPS Estimator**: Computes queries-per-second and projected daily Google API units across agent swarms to prevent sudden HTTP 429 throttling.
- **Model Context Protocol (JSON-RPC 2.0)**: Standardized `tools/list` and `tools/call` implementation with null-safe param handling, required schema argument verification, and caller scope authorization checks.

## Python Integration

```python
from workspace_mcp_kit import audit_oauth_scopes, estimate_fleet_quota, handle_mcp_jsonrpc

# 1. Audit OAuth scopes with evasive normalization
audit = audit_oauth_scopes(["https://mail.google.com", "HTTPS://WWW.GOOGLEAPIS.COM/AUTH/GMAIL.MODIFY"])
print(audit["verdict"])  # SCOPES_REQUIRE_REMEDIATION (flagged 2/2)

# 2. Check fleet quota limits
fleet = estimate_fleet_quota(agent_count=25, calls_per_agent_per_minute=3.0)
print(fleet["total_qps"], fleet["qps_status"])  # 1.25 PASS

# 3. Handle MCP JSON-RPC call with required arguments
resp = handle_mcp_jsonrpc({
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "gmail_send_message",
        "arguments": {"to": "team@example.com", "subject": "Hello", "body": "World"}
    }
})
print(resp["result"]["content"][0]["text"])
```
