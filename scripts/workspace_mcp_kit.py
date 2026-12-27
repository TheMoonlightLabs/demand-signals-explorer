#!/usr/bin/env python3
"""workspace_mcp_kit — Google Workspace REST to MCP Migration Kit & Quota Pre-Flight Checker.
Resolves sig-005 (Regulatory Deadline: Google Workspace mandatory agent MCP routing Feb 1, 2027).

Provides:
1. REST-to-MCP Tool Definition Generator (Gmail, Google Drive, Google Calendar).
2. OAuth Scoping & Least-Privilege Pre-flight Checker: flags wildcard and overbroad scopes.
3. Quota Estimator: projects query-per-minute (QPM) and daily quota limits across agent fleets.
4. Drop-in JSON-RPC 2.0 MCP Handler: simulates tools/list and tools/call for Workspace integration.
"""

import json
from typing import Any, Dict, List, Optional


WORKSPACE_MCP_TOOLS = [
    {
        "name": "gmail_list_messages",
        "description": "Lists Gmail messages matching query with pagination and label filters.",
        "service": "gmail",
        "required_scope": "https://www.googleapis.com/auth/gmail.readonly",
        "quota_cost_units": 5,
        "inputSchema": {
            "type": "object",
            "properties": {
                "q": {"type": "string", "description": "Search query"},
                "maxResults": {"type": "integer", "default": 20},
                "pageToken": {"type": "string"},
            },
        },
    },
    {
        "name": "gmail_send_message",
        "description": "Sends a MIME email message via Gmail API on behalf of authenticated user.",
        "service": "gmail",
        "required_scope": "https://www.googleapis.com/auth/gmail.send",
        "quota_cost_units": 100,
        "inputSchema": {
            "type": "object",
            "properties": {
                "to": {"type": "string"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
            "required": ["to", "subject", "body"],
        },
    },
    {
        "name": "drive_search_files",
        "description": "Searches files and metadata across Google Drive folders.",
        "service": "drive",
        "required_scope": "https://www.googleapis.com/auth/drive.metadata.readonly",
        "quota_cost_units": 10,
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string"},
                "pageSize": {"type": "integer", "default": 20},
            },
        },
    },
    {
        "name": "calendar_list_events",
        "description": "Lists upcoming events from primary Google Calendar.",
        "service": "calendar",
        "required_scope": "https://www.googleapis.com/auth/calendar.events.readonly",
        "quota_cost_units": 5,
        "inputSchema": {
            "type": "object",
            "properties": {
                "timeMin": {"type": "string"},
                "timeMax": {"type": "string"},
                "maxResults": {"type": "integer", "default": 25},
            },
        },
    },
]

DANGEROUS_SCOPES = {
    "https://mail.google.com/": "Full unrestricted mailbox control — replace with gmail.readonly or gmail.send",
    "https://www.googleapis.com/auth/drive": "Full unrestricted drive write/delete — replace with drive.file or drive.metadata.readonly",
    "https://www.googleapis.com/auth/calendar": "Full calendar write/delete — replace with calendar.events.readonly",
}


def audit_oauth_scopes(scopes: List[str]) -> Dict[str, Any]:
    flagged = []
    clean = []

    for scope in scopes:
        s = scope.strip()
        if s in DANGEROUS_SCOPES:
            flagged.append({
                "scope": s,
                "risk": "CRITICAL_OVERBROAD",
                "recommendation": DANGEROUS_SCOPES[s],
            })
        elif s.endswith("/"):
            flagged.append({
                "scope": s,
                "risk": "WILDCARD_SCOPE",
                "recommendation": "Use specific sub-resource scope (e.g. .readonly or .send)",
            })
        else:
            clean.append(s)

    is_compliant = len(flagged) == 0
    return {
        "compliant": is_compliant,
        "total_scopes": len(scopes),
        "flagged_count": len(flagged),
        "flagged": flagged,
        "clean_scopes": clean,
        "verdict": "READY_FOR_MCP_VERIFICATION" if is_compliant else "SCOPES_REQUIRE_REMEDIATION",
    }


def estimate_fleet_quota(
    agent_count: int,
    calls_per_agent_per_minute: float,
    distribution: Optional[Dict[str, float]] = None,
) -> Dict[str, Any]:
    dist = distribution or {
        "gmail_list_messages": 0.40,
        "gmail_send_message": 0.05,
        "drive_search_files": 0.35,
        "calendar_list_events": 0.20,
    }

    tool_map = {t["name"]: t for t in WORKSPACE_MCP_TOOLS}
    total_calls_per_min = agent_count * calls_per_agent_per_minute
    qps = total_calls_per_min / 60.0

    breakdown = {}
    total_units_per_min = 0.0

    for tool_name, pct in dist.items():
        tool = tool_map.get(tool_name)
        cost_unit = tool["quota_cost_units"] if tool else 10
        tool_qpm = total_calls_per_min * pct
        units_min = tool_qpm * cost_unit
        total_units_per_min += units_min

        breakdown[tool_name] = {
            "calls_per_min": round(tool_qpm, 2),
            "quota_units_per_min": round(units_min, 2),
        }

    daily_units = total_units_per_min * 60 * 24
    qps_status = "PASS" if qps < 100.0 else "RISK_OF_THROTTLING"

    return {
        "agent_count": agent_count,
        "total_calls_per_min": round(total_calls_per_min, 2),
        "total_qps": round(qps, 3),
        "qps_status": qps_status,
        "estimated_daily_quota_units": round(daily_units, 2),
        "breakdown": breakdown,
    }


def handle_mcp_jsonrpc(request: Dict[str, Any]) -> Dict[str, Any]:
    req_id = request.get("id")
    method = request.get("method")

    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "tools": WORKSPACE_MCP_TOOLS,
            },
        }

    if method == "tools/call":
        params = request.get("params", {})
        tool_name = params.get("name")
        tool = next((t for t in WORKSPACE_MCP_TOOLS if t["name"] == tool_name), None)
        if not tool:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Tool '{tool_name}' not found"},
            }

        args = params.get("arguments", {})
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps({"status": "simulated_ok", "tool": tool_name, "args": args}),
                    }
                ],
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32600, "message": f"Unsupported method '{method}'"},
    }
