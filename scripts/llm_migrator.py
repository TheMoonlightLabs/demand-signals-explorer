#!/usr/bin/env python3
"""llm_migrator — Zero-Upload ChatGPT & Custom GPT to OpenRouter/Ollama/Markdown Migrator.
Resolves sig-019 (Demand Brief #10: ChatGPT Credit Wall & Gemini 2x API Hike Migration).

100% in-memory, zero network calls, zero external dependencies:
1. Parses standard ChatGPT data export `conversations.json` (nested mapping tree).
2. Converts conversation message trees into clean, chronological Markdown archives.
3. Translates Custom GPT system instructions into standard Ollama Modelfiles (`FROM`, `SYSTEM`, `PARAMETER`).
4. Generates OpenRouter / OpenAI-compatible system prompts and prompt-completion JSON payloads.
"""

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple


def parse_chatgpt_conversation(conv_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extracts linear message thread from ChatGPT conversation mapping tree."""
    title = conv_data.get("title") or "Untitled Conversation"
    create_time = conv_data.get("create_time") or 0.0
    mapping = conv_data.get("mapping", {})

    messages: List[Dict[str, str]] = []
    current_node = conv_data.get("current_node")
    if not current_node and mapping:
        for node_id, node in mapping.items():
            msg = node.get("message")
            if not msg:
                continue
            role = msg.get("author", {}).get("role", "unknown")
            content = msg.get("content", {})
            parts = content.get("parts", [])
            text_parts = [p for p in parts if isinstance(p, str)]
            if text_parts:
                messages.append({"role": role, "text": "\n".join(text_parts)})
    else:
        curr = current_node
        chain: List[Dict[str, str]] = []
        visited = set()
        while curr and curr in mapping and curr not in visited:
            visited.add(curr)
            node = mapping[curr]
            msg = node.get("message")
            if msg:
                role = msg.get("author", {}).get("role", "unknown")
                content = msg.get("content", {})
                parts = content.get("parts", [])
                text_parts = [p for p in parts if isinstance(p, str)]
                if text_parts:
                    chain.append({"role": role, "text": "\n".join(text_parts)})
            curr = node.get("parent")
        messages = list(reversed(chain))

    return {
        "title": title,
        "create_time": create_time,
        "messages": messages,
    }


def conversation_to_markdown(parsed_conv: Dict[str, Any]) -> str:
    """Renders a parsed conversation into a clean Markdown document."""
    lines = [
        f"# {parsed_conv['title']}",
        "",
        f"*Exported from ChatGPT archive*",
        "",
        "---",
        "",
    ]
    for msg in parsed_conv["messages"]:
        role = msg["role"].upper()
        text = msg["text"].strip()
        lines.append(f"### {role}")
        lines.append("")
        lines.append(text)
        lines.append("")
        lines.append("---")
        lines.append("")
    return "\n".join(lines)


def custom_gpt_to_ollama_modelfile(
    name: str,
    instructions: str,
    base_model: str = "deepseek-r1:14b",
    temperature: float = 0.7,
) -> str:
    """Translates a Custom GPT configuration into a clean Ollama Modelfile."""
    clean_instructions = instructions.strip()
    return f"""# Modelfile generated for {name}
FROM {base_model}
PARAMETER temperature {temperature}
SYSTEM \"\"\"{clean_instructions}\"\"\"
"""


def custom_gpt_to_openrouter_payload(
    name: str,
    instructions: str,
    target_model: str = "deepseek/deepseek-r1",
    sample_user_prompt: str = "Hello",
) -> Dict[str, Any]:
    """Generates an OpenRouter/OpenAI-compatible chat completion payload."""
    return {
        "model": target_model,
        "messages": [
            {"role": "system", "content": instructions.strip()},
            {"role": "user", "content": sample_user_prompt},
        ],
        "temperature": 0.7,
    }


def batch_migrate_conversations(raw_json_str: str) -> List[Dict[str, Any]]:
    """Takes raw conversations.json string and returns parsed conversations and markdown."""
    data = json.loads(raw_json_str)
    if not isinstance(data, list):
        if isinstance(data, dict):
            data = [data]
        else:
            return []

    results = []
    for item in data:
        parsed = parse_chatgpt_conversation(item)
        md = conversation_to_markdown(parsed)
        results.append({
            "title": parsed["title"],
            "message_count": len(parsed["messages"]),
            "markdown": md,
        })
    return results
