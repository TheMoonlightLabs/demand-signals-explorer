# Agent SKILL: Zero-Docker Local Workplace Search (`sig-017`)

Resolves `sig-017` (Demand Brief #8: Show HN 47215427 - Omni/Glean lightweight alternative).

## Overview
A lightweight, zero-dependency workplace search engine built on embedded SQLite FTS5 with BM25 relevance ranking:
- **Zero Docker/Postgres Dependency**: Operates entirely in-process via standard Python SQLite.
- **Multi-Source Ingestion**: Ingests Markdown notes/vaults, Slack conversation JSON exports, and Gmail thread JSON.
- **Full-Text BM25 Search**: Returns ranked results with highlighted snippet matches and source filtering.

## Verification & Usage

```python
from workplace_search import WorkplaceSearchIndex

idx = WorkplaceSearchIndex("workplace.db")
idx.index_markdown("docs/arch.md", "Architecture", "Kafka migration notes...")
idx.index_slack_export("slack/dev.json", [{"user": "alice", "text": "OAuth fixed"}])

results = idx.search("OAuth Kafka", source_type="slack")
for r in results:
    print(r["title"], r["snippet"])
```
