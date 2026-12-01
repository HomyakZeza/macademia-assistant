import json
import sqlite3
from pathlib import Path
from typing import Any
from scores_dialog.history import HistoryStore

class SQLiteHistoryStore(HistoryStore):
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dialog_history (
                    conversation_key TEXT PRIMARY KEY,
                    messages TEXT NOT NULL
                )
            """)

    async def load(self, conversation_key: str) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT messages FROM dialog_history WHERE conversation_key = ?",
                (conversation_key,)
            ).fetchone()
            if row:
                return json.loads(row[0])
            return []

    async def save(self, conversation_key: str, messages: list[dict[str, Any]]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO dialog_history (conversation_key, messages) VALUES (?, ?)",
                (conversation_key, json.dumps(messages, ensure_ascii=False))
            )

    async def clear(self, conversation_key: str) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM dialog_history WHERE conversation_key = ?",
                (conversation_key,)
            )