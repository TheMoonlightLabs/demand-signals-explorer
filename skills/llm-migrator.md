# Agent SKILL: Zero-Upload ChatGPT & Custom GPT to OpenRouter/Ollama Migrator (`sig-019`)

Resolves `sig-019` (Demand Brief #10: ChatGPT Credit Wall & Gemini 2x API Hike Migrator).

## Features
- **100% In-Memory / Zero Network**: Completely safe for sensitive developer prompts and proprietary conversation archives.
- **ChatGPT Tree Extraction**: Reconstructs chronological message histories from nested `mapping` DAGs in `conversations.json`.
- **Markdown Vault Generation**: Converts threads into structured, readable Markdown files.
- **Ollama Modelfile Exporter**: Translates Custom GPT system instructions into standard Ollama `Modelfile` definitions (`FROM`, `SYSTEM`, `PARAMETER`).
- **OpenRouter / OpenAI Payload Builder**: Generates production-ready chat completion JSON payloads.

## Usage

```python
from llm_migrator import custom_gpt_to_ollama_modelfile, parse_chatgpt_conversation

# 1. Generate Ollama Modelfile from Custom GPT
modelfile = custom_gpt_to_ollama_modelfile("DevBot", "You are an expert Python engineer.")
print(modelfile)

# 2. Extract conversation to Markdown
parsed = parse_chatgpt_conversation(conv_dict)
print(parsed["title"], len(parsed["messages"]))
```
