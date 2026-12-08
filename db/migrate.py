"""Apply the db/migrations files an existing database does not have yet.

PostgreSQL's initdb hook only runs db/migrations on a new data volume, so the ingest service
calls migrate() at start: after a git pull, `docker compose up -d --build` brings an existing
lab database up to date. Each file records itself in schema_migrations inside its own
transaction, so a file that fails leaves nothing half-applied.
"""

from __future__ import annotations

from pathlib import Path

import psycopg

MIGRATIONS = Path(__file__).resolve().parent / "migrations"


def migrate(conn: psycopg.Connection, directory: Path = MIGRATIONS) -> list[str]:
    """Apply missing files in name order on an autocommit connection; return their versions."""
    exists = conn.execute("SELECT to_regclass('schema_migrations')").fetchone()[0]
    done = (
        {v for (v,) in conn.execute("SELECT version FROM schema_migrations")} if exists else set()
    )
    applied = []
    for path in sorted(directory.glob("*.sql")):
        if path.stem not in done:
            conn.execute(path.read_text(encoding="utf-8"))
            applied.append(path.stem)
    return applied
