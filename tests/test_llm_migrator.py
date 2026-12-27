import json
import unittest
from llm_migrator import (
    batch_migrate_conversations,
    conversation_to_markdown,
    custom_gpt_to_ollama_modelfile,
    custom_gpt_to_openrouter_payload,
    parse_chatgpt_conversation,
)


SAMPLE_CHATGPT_TREE = {
    "title": "Debugging Python Memory Leak",
    "create_time": 1700000000.0,
    "current_node": "node-3",
    "mapping": {
        "node-1": {
            "id": "node-1",
            "parent": None,
            "message": {
                "author": {"role": "system"},
                "content": {"parts": ["You are a helpful coding assistant."]},
            },
        },
        "node-2": {
            "id": "node-2",
            "parent": "node-1",
            "message": {
                "author": {"role": "user"},
                "content": {"parts": ["How do I profile memory leaks in asyncio?"]},
            },
        },
        "node-3": {
            "id": "node-3",
            "parent": "node-2",
            "message": {
                "author": {"role": "assistant"},
                "content": {"parts": ["You can use tracemalloc and objgraph to track heap allocations."]},
            },
        },
    },
}


class TestLLMMigrator(unittest.TestCase):
    def test_parse_chatgpt_tree_linear_order(self):
        parsed = parse_chatgpt_conversation(SAMPLE_CHATGPT_TREE)
        self.assertEqual(parsed["title"], "Debugging Python Memory Leak")
        msgs = parsed["messages"]
        self.assertEqual(len(msgs), 3)
        self.assertEqual(msgs[0]["role"], "system")
        self.assertEqual(msgs[1]["role"], "user")
        self.assertEqual(msgs[2]["role"], "assistant")
        self.assertIn("tracemalloc", msgs[2]["text"])

    def test_conversation_to_markdown(self):
        parsed = parse_chatgpt_conversation(SAMPLE_CHATGPT_TREE)
        md = conversation_to_markdown(parsed)
        self.assertIn("# Debugging Python Memory Leak", md)
        self.assertIn("### USER", md)
        self.assertIn("How do I profile memory leaks in asyncio?", md)
        self.assertIn("### ASSISTANT", md)

    def test_custom_gpt_to_ollama_modelfile(self):
        name = "CodeReviewer"
        instructions = "Review code for security vulnerabilities, OWASP Top 10, and memory leaks."
        modelfile = custom_gpt_to_ollama_modelfile(name, instructions, base_model="deepseek-r1:14b")
        
        self.assertIn("FROM deepseek-r1:14b", modelfile)
        self.assertIn("PARAMETER temperature 0.7", modelfile)
        self.assertIn("SYSTEM \"\"\"Review code for security vulnerabilities", modelfile)

    def test_custom_gpt_to_openrouter_payload(self):
        instructions = "You are an expert financial modeling analyst."
        payload = custom_gpt_to_openrouter_payload("FinanceBot", instructions, target_model="deepseek/deepseek-r1")
        
        self.assertEqual(payload["model"], "deepseek/deepseek-r1")
        self.assertEqual(len(payload["messages"]), 2)
        self.assertEqual(payload["messages"][0]["role"], "system")
        self.assertEqual(payload["messages"][0]["content"], instructions)

    def test_batch_migrate_conversations(self):
        raw_json = json.dumps([SAMPLE_CHATGPT_TREE])
        results = batch_migrate_conversations(raw_json)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Debugging Python Memory Leak")
        self.assertEqual(results[0]["message_count"], 3)
        self.assertIn("# Debugging Python Memory Leak", results[0]["markdown"])


if __name__ == "__main__":
    unittest.main()
