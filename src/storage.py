import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional


class Storage:
    def __init__(self, path: str):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(str(self.path))
        self.connection.row_factory = sqlite3.Row
        self._create_tables()

    def _create_tables(self) -> None:
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                observed_at TEXT NOT NULL,
                indicator TEXT NOT NULL,
                status TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                observed_at TEXT NOT NULL,
                indicator TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                observed_at TEXT NOT NULL,
                indicator TEXT NOT NULL,
                payload TEXT NOT NULL
            )
            """
        )
        self.connection.execute(
            """
            CREATE TABLE IF NOT EXISTS row_update_state (
                row_key TEXT PRIMARY KEY,
                last_fingerprint TEXT NOT NULL,
                last_seen_at TEXT NOT NULL,
                last_alerted_fingerprint TEXT
            )
            """
        )
        self.connection.commit()

    def save_observation(self, observation: Any) -> None:
        self.connection.execute(
            "INSERT INTO observations (observed_at, indicator, status, payload) VALUES (?, ?, ?, ?)",
            (
                datetime.utcnow().isoformat(),
                observation.indicator,
                observation.status,
                json.dumps(observation.to_dict()),
            ),
        )
        self.connection.commit()

    def load_recent_observations(self, indicator: str, limit: int = 4) -> List[Dict[str, Any]]:
        rows = self.connection.execute(
            "SELECT observed_at, payload FROM observations WHERE indicator = ? ORDER BY id DESC LIMIT ?",
            (indicator, limit),
        ).fetchall()
        return [
            {
                "observed_at": row["observed_at"],
                "payload": json.loads(row["payload"]),
            }
            for row in rows
        ]

    def save_assessment(self, assessment: Any) -> None:
        self.connection.execute(
            "INSERT INTO assessments (observed_at, indicator, payload) VALUES (?, ?, ?)",
            (
                datetime.utcnow().isoformat(),
                assessment.indicator,
                json.dumps(assessment.to_dict()),
            ),
        )
        self.connection.commit()

    def save_decision(self, decision: Any) -> None:
        self.connection.execute(
            "INSERT INTO decisions (observed_at, indicator, payload) VALUES (?, ?, ?)",
            (
                datetime.utcnow().isoformat(),
                decision.indicator,
                json.dumps(decision.to_dict()),
            ),
        )
        self.connection.commit()

    def get_row_update_state(self, row_key: str) -> Optional[Dict[str, Any]]:
        row = self.connection.execute(
            "SELECT row_key, last_fingerprint, last_seen_at, last_alerted_fingerprint FROM row_update_state WHERE row_key = ?",
            (row_key,),
        ).fetchone()
        if row is None:
            return None
        return dict(row)

    def save_row_update_state(self, row_key: str, fingerprint: str) -> None:
        now = datetime.utcnow().isoformat()
        self.connection.execute(
            """
            INSERT INTO row_update_state (row_key, last_fingerprint, last_seen_at)
            VALUES (?, ?, ?)
            ON CONFLICT(row_key) DO UPDATE SET
                last_fingerprint = excluded.last_fingerprint,
                last_seen_at = excluded.last_seen_at
            """,
            (row_key, fingerprint, now),
        )
        self.connection.commit()

    def mark_row_alerted(self, row_key: str, fingerprint: str) -> None:
        now = datetime.utcnow().isoformat()
        self.connection.execute(
            """
            INSERT INTO row_update_state (row_key, last_fingerprint, last_seen_at, last_alerted_fingerprint)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(row_key) DO UPDATE SET
                last_fingerprint = excluded.last_fingerprint,
                last_seen_at = excluded.last_seen_at,
                last_alerted_fingerprint = excluded.last_alerted_fingerprint
            """,
            (row_key, fingerprint, now, fingerprint),
        )
        self.connection.commit()
