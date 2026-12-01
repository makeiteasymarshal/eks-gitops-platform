"""Order storage: PostgreSQL when DATABASE_URL is set, in-memory otherwise."""
import os
import threading
from typing import Protocol


class Store(Protocol):
    def save(self, order: dict) -> None: ...
    def get(self, order_id: str) -> dict | None: ...
    def ping(self) -> bool: ...


class MemoryStore:
    def __init__(self) -> None:
        self._data: dict[str, dict] = {}
        self._lock = threading.Lock()

    def save(self, order: dict) -> None:
        with self._lock:
            self._data[order["order_id"]] = order

    def get(self, order_id: str) -> dict | None:
        return self._data.get(order_id)

    def ping(self) -> bool:
        return True


class PostgresStore:
    def __init__(self, url: str) -> None:
        import psycopg

        self._psycopg = psycopg
        self._url = url
        with psycopg.connect(url) as conn:
            conn.execute(
                """CREATE TABLE IF NOT EXISTS orders (
                       order_id   TEXT PRIMARY KEY,
                       item       TEXT NOT NULL,
                       amount     NUMERIC NOT NULL,
                       status     TEXT NOT NULL,
                       payment_id TEXT,
                       created_at TIMESTAMPTZ DEFAULT now()
                   )"""
            )

    def save(self, order: dict) -> None:
        with self._psycopg.connect(self._url) as conn:
            conn.execute(
                "INSERT INTO orders (order_id, item, amount, status, payment_id) "
                "VALUES (%(order_id)s, %(item)s, %(amount)s, %(status)s, %(payment_id)s) "
                "ON CONFLICT (order_id) DO UPDATE SET status = EXCLUDED.status, payment_id = EXCLUDED.payment_id",
                order,
            )

    def get(self, order_id: str) -> dict | None:
        with self._psycopg.connect(self._url) as conn:
            row = conn.execute(
                "SELECT order_id, item, amount, status, payment_id FROM orders WHERE order_id = %s",
                (order_id,),
            ).fetchone()
        if not row:
            return None
        return dict(zip(("order_id", "item", "amount", "status", "payment_id"), row, strict=True)) | {
            "amount": float(row[2])
        }

    def ping(self) -> bool:
        try:
            with self._psycopg.connect(self._url, connect_timeout=2) as conn:
                conn.execute("SELECT 1")
            return True
        except Exception:
            return False


def build_store() -> Store:
    url = os.getenv("DATABASE_URL")
    return PostgresStore(url) if url else MemoryStore()
