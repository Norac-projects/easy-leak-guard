import csv
import sqlite3
import threading
import time

from .config import config_dir


def fmt_ts(ts: float | None) -> str:
    if ts is None:
        return ""
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))


class History:
    def __init__(self):
        self._lock = threading.Lock()
        self.db = sqlite3.connect(config_dir() / "history.db", check_same_thread=False)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS events ("
            "id INTEGER PRIMARY KEY, kind TEXT, detail TEXT, "
            "started REAL, ended REAL)"
        )
        self.db.commit()

    def open_event(self, kind: str, detail: str) -> int:
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO events (kind, detail, started) VALUES (?, ?, ?)",
                (kind, detail, time.time()),
            )
            self.db.commit()
            return cur.lastrowid

    def close_event(self, event_id: int):
        with self._lock:
            self.db.execute(
                "UPDATE events SET ended = ? WHERE id = ? AND ended IS NULL",
                (time.time(), event_id),
            )
            self.db.commit()

    def log(self, kind: str, detail: str):
        now = time.time()
        with self._lock:
            self.db.execute(
                "INSERT INTO events (kind, detail, started, ended) VALUES (?, ?, ?, ?)",
                (kind, detail, now, now),
            )
            self.db.commit()

    def recent(self, limit: int = 300):
        with self._lock:
            return self.db.execute(
                "SELECT kind, detail, started, ended FROM events "
                "ORDER BY started DESC LIMIT ?",
                (limit,),
            ).fetchall()

    def protected_ratio(self, window: float = 86400) -> float:
        now = time.time()
        since = now - window
        with self._lock:
            rows = self.db.execute(
                "SELECT started, ended FROM events "
                "WHERE kind = 'leak' AND (ended IS NULL OR ended > ?)",
                (since,),
            ).fetchall()
        leaked = 0.0
        for started, ended in rows:
            start = max(started, since)
            end = ended if ended is not None else now
            if end > start:
                leaked += end - start
        return max(0.0, 1.0 - leaked / window)

    def export_csv(self, path: str):
        with self._lock:
            rows = self.db.execute(
                "SELECT kind, detail, started, ended FROM events ORDER BY started"
            ).fetchall()
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["kind", "detail", "started", "ended", "duration_s"])
            for kind, detail, started, ended in rows:
                dur = round(ended - started, 1) if ended else ""
                w.writerow([kind, detail, fmt_ts(started), fmt_ts(ended), dur])
