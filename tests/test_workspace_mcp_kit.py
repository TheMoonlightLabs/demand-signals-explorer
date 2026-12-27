import unittest
from workspace_mcp_kit import (
    WORKSPACE_MCP_TOOLS,
    audit_oauth_scopes,
    estimate_fleet_quota,
    handle_mcp_jsonrpc,
)


class TestWorkspaceMCPKit(unittest.TestCase):
    def test_tools_catalog_schema(self):
        self.assertGreaterEqual(len(WORKSPACE_MCP_TOOLS), 4)
        for t in WORKSPACE_MCP_TOOLS:
            self.assertIn("name", t)
            self.assertIn("description", t)
            self.assertIn("required_scope", t)
            self.assertIn("inputSchema", t)

    def test_oauth_scope_audit_clean(self):
        clean_scopes = [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/calendar.events.readonly",
            "https://www.googleapis.com/auth/drive.metadata.readonly",
        ]
        res = audit_oauth_scopes(clean_scopes)
        self.assertTrue(res["compliant"])
        self.assertEqual(res["flagged_count"], 0)
        self.assertEqual(res["verdict"], "READY_FOR_MCP_VERIFICATION")

    def test_oauth_scope_audit_overbroad_and_bypasses(self):
        dirty_scopes = [
            "https://mail.google.com",
            "HTTPS://MAIL.GOOGLE.COM/",
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/admin.directory.user",
            "https://www.googleapis.com/auth/drive",
        ]
        res = audit_oauth_scopes(dirty_scopes)
        self.assertFalse(res["compliant"])
        self.assertEqual(res["flagged_count"], 5)
        self.assertEqual(res["verdict"], "SCOPES_REQUIRE_REMEDIATION")

    def test_fleet_quota_estimation(self):
        res = estimate_fleet_quota(agent_count=10, calls_per_agent_per_minute=2.0)
        self.assertEqual(res["agent_count"], 10)
        self.assertEqual(res["total_calls_per_min"], 20.0)
        self.assertAlmostEqual(res["total_qps"], 0.333, places=2)
        self.assertEqual(res["qps_status"], "PASS")
        self.assertGreater(res["estimated_daily_quota_units"], 0)

    def test_mcp_jsonrpc_tools_list(self):
        req = {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
        resp = handle_mcp_jsonrpc(req)
        self.assertEqual(resp["jsonrpc"], "2.0")
        self.assertEqual(resp["id"], 1)
        self.assertEqual(len(resp["result"]["tools"]), len(WORKSPACE_MCP_TOOLS))

    def test_mcp_jsonrpc_params_null_safe(self):
        req = {"jsonrpc": "2.0", "id": 99, "method": "tools/call", "params": None}
        resp = handle_mcp_jsonrpc(req)
        self.assertEqual(resp["error"]["code"], -32602)

    def test_mcp_jsonrpc_required_args_validation(self):
        call_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "gmail_send_message",
                "arguments": {"to": "user@example.com"},
            },
        }
        resp = handle_mcp_jsonrpc(call_req)
        self.assertEqual(resp["id"], 2)
        self.assertIn("error", resp)
        self.assertEqual(resp["error"]["code"], -32602)
        self.assertIn("Missing required arguments", resp["error"]["message"])

    def test_mcp_jsonrpc_scope_enforcement(self):
        call_req = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {
                "name": "gmail_send_message",
                "arguments": {"to": "a@b.com", "subject": "Test", "body": "Hi"},
                "caller_scopes": ["https://www.googleapis.com/auth/gmail.readonly"],
            },
        }
        resp = handle_mcp_jsonrpc(call_req)
        self.assertEqual(resp["error"]["code"], -32003)

        call_req["params"]["caller_scopes"] = ["https://www.googleapis.com/auth/gmail.send"]
        ok_resp = handle_mcp_jsonrpc(call_req)
        self.assertIn("result", ok_resp)


if __name__ == "__main__":
    unittest.main()
