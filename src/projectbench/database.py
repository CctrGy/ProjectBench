from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

from .errors import DomainError

SCHEMA_VERSION = 1


def now():
    return datetime.now(UTC).isoformat()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Database:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir).resolve()
        self.path = self.data_dir / "projectbench.sqlite3"

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=15000")
        return connection

    def initialize(self):
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as connection:
            connection.execute("PRAGMA journal_mode=WAL")
        with self.transaction() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise DomainError(
                    "schema_newer", "La base de datos pertenece a una versión más reciente.", 409
                )
            connection.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations(version INTEGER PRIMARY KEY,applied_at TEXT NOT NULL)"
            )
            if version == 0:
                sql = (Path(__file__).parent / "migrations/001_initial.sql").read_text(encoding="utf-8")
                statement = ""
                for line in sql.splitlines(keepends=True):
                    statement += line
                    if sqlite3.complete_statement(statement):
                        connection.execute(statement)
                        statement = ""
                if statement.strip():
                    raise RuntimeError("Migración SQL incompleta.")
                connection.execute("INSERT INTO schema_migrations VALUES(?,?)", (1, now()))
                connection.execute("PRAGMA user_version=1")

    @contextmanager
    def transaction(self, write=True):
        connection = self.connect()
        try:
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            connection.commit()
        except sqlite3.IntegrityError as exc:
            connection.rollback()
            raise DomainError(
                "integrity_conflict", "La operación viola una relación, unicidad o restricción de datos.", 409
            ) from exc
        except sqlite3.OperationalError as exc:
            connection.rollback()
            if "locked" in str(exc).lower():
                raise DomainError(
                    "database_busy", "La base está ocupada; reintenta la misma operación.", 503
                ) from exc
            raise
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    def snapshot(self, destination: Path):
        with closing(self.connect()) as source, closing(sqlite3.connect(destination)) as target:
            source.backup(target)

    def flush_events(self):
        """Exportación reintentable. Un fallo tras escribir puede repetir IDs, nunca movimientos."""
        try:
            with self.transaction() as connection:
                rows = connection.execute(
                    "SELECT * FROM events WHERE exported=0 ORDER BY sequence LIMIT 1000"
                ).fetchall()
                if not rows:
                    return
                folder = self.data_dir / "logs"
                folder.mkdir(exist_ok=True)
                with (folder / "events.log").open("a", encoding="utf-8") as stream:
                    for row in rows:
                        event = dict(row)
                        event.pop("exported")
                        event["payload"] = json.loads(event["payload"])
                        stream.write(encode(event) + "\n")
                    stream.flush()
                    os.fsync(stream.fileno())
                connection.executemany(
                    "UPDATE events SET exported=1 WHERE sequence=?", [(r["sequence"],) for r in rows]
                )
        except (OSError, sqlite3.Error, DomainError):
            # SQLite conserva el evento pendiente; la siguiente escritura volverá a intentarlo.
            return
