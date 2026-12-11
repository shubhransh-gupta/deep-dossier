"""
Persistent SQLite research cache for search results and scraped documents.
Reduces redundant web crawling and protects against search rate limits.
"""

import json
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional


DEFAULT_CACHE_PATH = Path.home() / ".cache" / "deep-dossier" / "cache.sqlite"


class ResearchCache:
    """Thread-safe SQLite cache for search queries and crawled URLs."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        ttl_seconds: int = 86400,
    ):
        self.db_path = Path(db_path) if db_path else DEFAULT_CACHE_PATH
        self.ttl_seconds = ttl_seconds
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path), timeout=10)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS doc_cache (
                    url TEXT PRIMARY KEY,
                    payload TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.commit()

    def get_search(self, query: str, source_mode: str, max_results: int) -> Optional[List[Dict[str, Any]]]:
        key = f"{source_mode}::{max_results}::{query.strip().lower()}"
        now = time.time()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload, created_at FROM search_cache WHERE cache_key = ?",
                (key,),
            ).fetchone()
            if not row:
                return None
            payload, created_at = row
            if now - created_at > self.ttl_seconds:
                conn.execute("DELETE FROM search_cache WHERE cache_key = ?", (key,))
                conn.commit()
                return None
            return json.loads(payload)

    def set_search(
        self,
        query: str,
        source_mode: str,
        max_results: int,
        results: List[Dict[str, Any]],
    ) -> None:
        key = f"{source_mode}::{max_results}::{query.strip().lower()}"
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO search_cache (cache_key, payload, created_at) VALUES (?, ?, ?)",
                (key, json.dumps(results, ensure_ascii=False), time.time()),
            )
            conn.commit()

    def get_document(self, url: str) -> Optional[Dict[str, Any]]:
        now = time.time()
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload, created_at FROM doc_cache WHERE url = ?",
                (url,),
            ).fetchone()
            if not row:
                return None
            payload, created_at = row
            if now - created_at > self.ttl_seconds:
                conn.execute("DELETE FROM doc_cache WHERE url = ?", (url,))
                conn.commit()
                return None
            return json.loads(payload)

    def set_document(self, url: str, doc_dict: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO doc_cache (url, payload, created_at) VALUES (?, ?, ?)",
                (url, json.dumps(doc_dict, ensure_ascii=False), time.time()),
            )
            conn.commit()

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM search_cache")
            conn.execute("DELETE FROM doc_cache")
            conn.commit()
