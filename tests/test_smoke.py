import os

import psycopg

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://reliable:reliable@localhost:5433/reliable"
)


def test_postgres_is_reachable() -> None:
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        assert conn.execute("SELECT 1").fetchone() == (1,)
