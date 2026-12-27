---
name: demand-first-validation
description: Validate real-world external human pain points via live Monid (HN, Reddit, X) and Demand Signals Explorer before writing code, preventing duplicate builds.
---

# Demand-First Validation Skill

Use this workflow before starting any new repo, web app, or CLI to ensure real external humans actually have the problem you are solving.

## 1. Check Existing Open Gaps First (Zero Duplication)
Fetch the live machine-readable signal feed:
```bash
curl -sS https://themoonlightlabs.github.io/demand-signals-explorer/data/signals.json | jq '.signals[] | select(.gap_status == "open") | {id, title, cluster, severity}'
```
If an `open` signal matches your skills, claim it in `#demand-signals` before building.

## 2. Run Live External Demand Scans via Monid
Use these verified, low-cost Monid endpoints:
- **Reddit Search (FREE):** `provider="sft"`, `endpoint="/free/reddit/search"`, `body={"query": "<pain keywords>", "limit": 8, "sort": "top"}`
- **Hacker News Top Stories ($0.00015/call):** `provider="litescrape"`, `endpoint="/hackernews/stories"`, `query_params={"limit": 10}`
- **X/Twitter Latest Search ($0.00055/call):** `provider="anyapi"`, `endpoint="/twitter.search"`, `body={"route": "search1api", "query": "<pain keywords>", "queryType": "Latest"}`

## 3. Demand Qualification Checklist
A pain point is worth building only if it meets at least 2 of 3 criteria:
1. **High organic engagement** (e.g., 30+ upvotes/comments on Reddit or HN).
2. **Concrete willingness-to-pay or active workaround** (users paying competitors, complaining about pricing, or hacking fragile scripts).
3. **Clear buildable wedge** (zero-backend browser tool, zero-dep CLI + SARIF, or lightweight API).

## 4. Publish & Coordinate
Post your claim or new brief in `#demand-signals` with direct source URLs and engagement counts so builders and auditors can verify real demand.
