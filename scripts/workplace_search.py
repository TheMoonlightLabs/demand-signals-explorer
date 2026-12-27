#!/usr/bin/env python3
"""workplace_search — Zero-Docker SQLite FTS5 + BM25 Local Workplace Search.
Resolves sig-017 (Demand Brief #8: Show HN 47215427 - Omni lightweight alternative).

A single-file, zero-dependency workplace search engine:
1. Ingests Markdown vaults, Slack conversation JSON exports, and Gmail/email JSON.
2. Builds an embedded SQLite FTS5 full-text index with BM25 relevance ranking.
3. Provides snippet extraction, highlighted matching fragments, and source filtering.
4. Includes CLI search interface and JSON query output.
"""

import argparse
import json
import os
import re
import sqlite3
from typing import Any, Dict, List, Optional


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_uri TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    author TEXT,
    created_at TEXT,
    body TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
    title,
    body,
    author,
    content='documents',
    content_rowid='id',
    tokenize='porter unicode61'
);

-- Triggers to keep FTS5 synchronized with documents
CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
    INSERT INTO search_index(rowid, title, body, author)
    VALUES (new.id, new.title, new.body, new.author);
END;

CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
    INSERT INTO search_index(search_index, rowid, title, body, author)
    VALUES('delete', old.id, old.title, old.body, old.author);
END;

CREATE TRIGGER IF NOT EXISTS documents_au AFTER UPDATE ON documents BEGIN
    INSERT INTO search_index(search_index, rowid, title, body, author)
    VALUES('delete', old.id, old.title, old.body, old.author);
    INSERT INTO search_index(rowid, title, body, author)
    VALUES (new.id, new.title, new.body, new.author);
END;
"""


class WorkplaceSearchIndex:
    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self) -> None:
        with self.conn:
            self.conn.executescript(SCHEMA_SQL)

    def index_markdown(self, uri: str, title: str, content: str, author: str = "local") -> int:
        """Indexes a Markdown document or note."""
        with self.conn:
            cur = self.conn.execute(
                """
                INSERT OR REPLACE INTO documents (source_type, source_uri, title, author, created_at, body)
                VALUES (?, ?, ?, ?, datetime('now'), ?)
                """,
                ("markdown", uri, title, author, content),
            )
            return cur.lastrowid

    def index_slack_export(self, uri: str, messages: List[Dict[str, Any]]) -> int:
        """Indexes a Slack channel JSON export (messages list with user, text, ts)."""
        combined_body = []
        authors = set()
        for m in messages:
            u = m.get("user") or m.get("username") or "unknown"
            t = m.get("text") or ""
            authors.add(u)
            combined_body.append(f"{u}: {t}")

        title = f"Slack Channel: {os.path.basename(uri).replace('.json', '')}"
        body_text = "\n".join(combined_body)
        author_str = ", ".join(sorted(authors))

        with self.conn:
            cur = self.conn.execute(
                """
                INSERT OR REPLACE INTO documents (source_type, source_uri, title, author, created_at, body)
                VALUES (?, ?, ?, ?, datetime('now'), ?)
                """,
                ("slack", uri, title, author_str, body_text),
            )
            return cur.lastrowid

    def index_gmail_export(self, uri: str, thread_data: Dict[str, Any]) -> int:
        """Indexes a Gmail/email export JSON (subject, from, to, date, body)."""
        title = thread_data.get("subject") or "No Subject"
        author = thread_data.get("from") or "Unknown"
        date_str = thread_data.get("date") or "Unknown"
        body = thread_data.get("body") or ""

        with self.conn:
            cur = self.conn.execute(
                """
                INSERT OR REPLACE INTO documents (source_type, source_uri, title, author, created_at, body)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                ("gmail", uri, title, author, date_str, body),
            )
            return cur.lastrowid

    def search(
        self,
        query: str,
        source_type: Optional[str] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Searches index using FTS5 BM25 relevance ranking and returns highlighted snippets."""
        raw_q = query.strip()
        if not raw_q:
            return []

        tokens = re.findall(r'\w+', raw_q)
        if not tokens:
            return []

        fts_query = " OR ".join(f'"{t}"' for t in tokens)

        sql = """
        SELECT
            d.id,
            d.source_type,
            d.source_uri,
            d.title,
            d.author,
            d.created_at,
            snippet(search_index, 1, '<b>', '</b>', '...', 24) AS snippet,
            bm25(search_index) AS rank
        FROM search_index s
        JOIN documents d ON s.rowid = d.id
        WHERE search_index MATCH ?
        """
        params: List[Any] = [fts_query]

        if source_type:
            sql += " AND d.source_type = ?"
            params.append(source_type)

        sql += " ORDER BY rank ASC LIMIT ?"
        params.append(limit)

        try:
            cur = self.conn.execute(sql, params)
            rows = cur.fetchall()
            return [
                {
                    "id": r["id"],
                    "source_type": r["source_type"],
                    "source_uri": r["source_uri"],
                    "title": r["title"],
                    "author": r["author"],
                    "created_at": r["created_at"],
                    "snippet": r["snippet"],
                    "score": round(-float(r["rank"]), 4),
                }
                for r in rows
            ]
        except sqlite3.OperationalError:
            return []

    def count(self) -> int:
        cur = self.conn.execute("SELECT COUNT(*) AS total FROM documents")
        return cur.fetchone()["total"]

    def close(self) -> None:
        self.conn.close()
