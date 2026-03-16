import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.schemas import HistoryItem, VerificationResponse


class HistoryService:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS verification_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add_record(self, result: VerificationResponse) -> str:
        created_at = datetime.now(timezone.utc).isoformat()
        payload = result.model_dump()
        payload["created_at"] = created_at
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO verification_history (created_at, payload_json) VALUES (?, ?)",
                (created_at, json.dumps(payload)),
            )
            conn.commit()
        return created_at

    def list_records(self, limit: int = 50) -> list[HistoryItem]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT id, payload_json FROM verification_history ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()

        items: list[HistoryItem] = []
        for row in rows:
            payload = json.loads(row["payload_json"])
            payload["id"] = row["id"]
            items.append(HistoryItem(**payload))
        return items

    def clear(self) -> int:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM verification_history")
            conn.commit()
            return int(cursor.rowcount or 0)
