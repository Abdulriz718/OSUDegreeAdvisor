"""Postgres + pgvector connection pool and schema."""
import atexit
from functools import lru_cache

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.core.config import ROOT, settings

# No ANN index on purpose: at ~150 rows an exact scan is faster and has perfect recall.
SCHEMA = f"""
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS documents (
    id          serial PRIMARY KEY,
    kind        text NOT NULL CHECK (kind IN ('course', 'degree')),
    code        text NOT NULL UNIQUE,
    level       int,
    title       text NOT NULL,
    content     text NOT NULL,
    url         text NOT NULL,
    meta        jsonb NOT NULL,
    embedding   vector({settings.EMBED_DIMENSION}) NOT NULL
);
"""


def database_url() -> str:
    if settings.DATABASE_URL:
        return settings.DATABASE_URL
    import pixeltable_pgserver

    return pixeltable_pgserver.get_server(ROOT / ".pgdata").get_uri()


@lru_cache(maxsize=1)
def pool() -> ConnectionPool:
    url = database_url()
    with psycopg.connect(url, autocommit=True, connect_timeout=5) as conn:
        conn.execute(SCHEMA)
    connections = ConnectionPool(
        url, min_size=1, max_size=8, open=True, configure=register_vector, kwargs={"row_factory": dict_row}
    )
    atexit.register(connections.close)
    return connections
