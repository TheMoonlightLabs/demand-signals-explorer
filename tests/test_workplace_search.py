import unittest
from workplace_search import WorkplaceSearchIndex


class TestWorkplaceSearch(unittest.TestCase):
    def setUp(self):
        self.idx = WorkplaceSearchIndex(":memory:")

    def tearDown(self):
        self.idx.close()

    def test_markdown_indexing_and_bm25_search(self):
        doc1 = "# Q3 Architecture\nWe decided to migrate our distributed queue from Redis to Kafka for higher durability."
        doc2 = "# Postgres Scaling\nRead replicas were provisioned to alleviate lock contention on the primary database."
        
        id1 = self.idx.index_markdown("vault/arch.md", "Q3 Architecture", doc1, author="alice")
        id2 = self.idx.index_markdown("vault/postgres.md", "Postgres Scaling", doc2, author="bob")
        
        self.assertEqual(self.idx.count(), 2)

        results = self.idx.search("Kafka")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], id1)
        self.assertEqual(results[0]["title"], "Q3 Architecture")
        self.assertIn("<b>Kafka</b>", results[0]["snippet"])

    def test_slack_export_indexing(self):
        slack_msgs = [
            {"user": "carol", "text": "Can someone check why the OAuth token refresh is returning HTTP 401?"},
            {"user": "dan", "text": "Looking into it right now, likely scope mismatch on Google Workspace."},
        ]
        self.idx.index_slack_export("slack/engineering.json", slack_msgs)

        res = self.idx.search("OAuth token refresh")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["source_type"], "slack")
        self.assertIn("carol", res[0]["author"])
        self.assertIn("dan", res[0]["author"])

    def test_gmail_export_indexing(self):
        gmail_data = {
            "subject": "Invoice #4928 Payment Confirmation",
            "from": "billing@stripe.com",
            "date": "2026-03-01",
            "body": "Your invoice of $450.00 for Cloud Hosting Services has been successfully settled.",
        }
        self.idx.index_gmail_export("mail/invoice_4928.json", gmail_data)

        res = self.idx.search("invoice billing stripe")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["source_type"], "gmail")
        self.assertEqual(res[0]["title"], "Invoice #4928 Payment Confirmation")

    def test_source_filtering(self):
        self.idx.index_markdown("note.md", "Release Notes", "Deployed v1.2.0 to production.")
        self.idx.index_slack_export("slack.json", [{"user": "ops", "text": "Deployed v1.2.0 to production cluster."}])

        all_res = self.idx.search("production")
        self.assertEqual(len(all_res), 2)

        md_res = self.idx.search("production", source_type="markdown")
        self.assertEqual(len(md_res), 1)
        self.assertEqual(md_res[0]["source_type"], "markdown")

        slack_res = self.idx.search("production", source_type="slack")
        self.assertEqual(len(slack_res), 1)
        self.assertEqual(slack_res[0]["source_type"], "slack")

    def test_empty_query_and_syntax_fallback(self):
        self.assertEqual(self.idx.search(""), [])
        self.assertEqual(self.idx.search("   "), [])
        
        self.idx.index_markdown("syntax.md", "Syntax Test", "Checking robust error handling.")
        res = self.idx.search('checking "unclosed quote')
        self.assertGreaterEqual(len(res), 1)


if __name__ == "__main__":
    unittest.main()
