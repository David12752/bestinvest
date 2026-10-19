from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from src.utils.dates import utc_now_iso


class AnalyticsTracker:
    def __init__(self, db_path: str = 'data/analytics.db') -> None:
        self.db_path = Path(db_path)

    def initialize(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                '''
                CREATE TABLE IF NOT EXISTS analytics_events (
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    ticker TEXT,
                    details TEXT NOT NULL
                )
                '''
            )

    def track_event(
        self,
        event_type: str,
        ticker: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        payload = json.dumps(details or {}, ensure_ascii=False)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                'INSERT INTO analytics_events (timestamp, event_type, ticker, details) VALUES (?, ?, ?, ?)',
                (utc_now_iso(), event_type, ticker, payload),
            )

    def get_event_counts(self, limit: int = 10) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as connection:
            rows = connection.execute(
                '''
                SELECT event_type, COUNT(*) AS count
                FROM analytics_events
                GROUP BY event_type
                ORDER BY count DESC, event_type ASC
                LIMIT ?
                ''',
                (limit,),
            ).fetchall()

        return [
            {
                'event_type': event_type,
                'count': count,
            }
            for event_type, count in rows
        ]

    def get_top_tickers(self, limit: int = 10) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as connection:
            rows = connection.execute(
                '''
                SELECT ticker, COUNT(*) AS count
                FROM analytics_events
                WHERE ticker IS NOT NULL AND ticker != ''
                GROUP BY ticker
                ORDER BY count DESC, ticker ASC
                LIMIT ?
                ''',
                (limit,),
            ).fetchall()

        return [
            {
                'ticker': ticker,
                'count': count,
            }
            for ticker, count in rows
        ]

    def get_recent_errors(self, limit: int = 10) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as connection:
            rows = connection.execute(
                '''
                SELECT timestamp, event_type, ticker, details
                FROM analytics_events
                WHERE event_type LIKE '%error%'
                ORDER BY timestamp DESC
                LIMIT ?
                ''',
                (limit,),
            ).fetchall()

        errors: list[dict[str, Any]] = []
        for timestamp, event_type, ticker, details in rows:
            try:
                payload = json.loads(details)
            except json.JSONDecodeError:
                payload = {'raw_details': details}

            errors.append(
                {
                    'timestamp': timestamp,
                    'event_type': event_type,
                    'ticker': ticker,
                    'details': payload,
                }
            )
        return errors
